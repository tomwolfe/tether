"""Pure decision helpers for review verdicts, recovery signatures, and budgets."""
from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, Optional

from tether.adapters.base import AgentAdapter
from tether.models import MutationSummary
from tether.verification import REPAIR_OUTPUT_BUDGET, clip_output


def _resolved_adapter_model(adapter: AgentAdapter) -> str | None:
    """Resolve the model pinned by an adapter's command or env settings."""
    settings = getattr(adapter, "settings", None) or {}
    command = settings.get("command")
    if isinstance(command, list):
        for i, part in enumerate(command):
            if part == "-m" and i + 1 < len(command):
                return str(command[i + 1])
        for part in command:
            if not isinstance(part, str):
                continue
            if part.startswith("{") or part.startswith("/"):
                continue
            if part.endswith((".py", ".yaml", ".yml", ".json", ".sh")):
                continue
            if "/" in part and " " not in part:
                return part
    env = settings.get("env")
    if isinstance(env, dict) and env.get("OPENCODE_MODEL"):
        return str(env["OPENCODE_MODEL"])
    return None


def _adapter_log_fields(adapter: AgentAdapter) -> Dict[str, Any]:
    return {
        "adapter": adapter.name,
        "model": _resolved_adapter_model(adapter),
    }

# Review gate (dogfood-15): bounded diff excerpt for the reviewer prompt and
# a bounded reason recorded with the verdict.
REVIEW_EXCERPT_BUDGET = REPAIR_OUTPUT_BUDGET // 2
REVIEW_REASON_BUDGET = 500
# Full-context review (dogfood-20): `review.context: "full"` embeds the ENTIRE
# captured artifact up to this larger cap instead of REVIEW_EXCERPT_BUDGET and
# asks the reviewer to cite specific hunks/lines. The default excerpt path is
# unchanged byte-for-byte.
REVIEW_FULL_CONTEXT_BUDGET = 64 * 1024
# Fail-safe verdict contract (case-insensitive scan of the reviewer's logs):
# only lines STARTING with a verdict marker count, and the LAST such line
# decides. Bare substring matching is unsafe twice over: command adapters
# echo the full prompt (which mentions both tokens) ahead of the verdict,
# and captured diffs may legitimately contain marker strings inside test
# fixtures — but echoed prompts and diff hunks never BEGIN a line with
# "REVIEW:". No qualifying line => request_changes.
REVIEW_APPROVE_TOKEN = "review: approve"
REVIEW_CHANGES_TOKEN = "review: request_changes"
# dogfood-40 v2: real reviewers colorize their output, so verdict scanning
# strips ANSI escape sequences BEFORE the line scan (stdlib regex covering
# CSI sequences and two-byte ESC codes). Escape-only lines become blank, and
# escape-prefixed marker lines still decide; clean output is untouched.
_ANSI_ESCAPE_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")


def _verdict_lines(logs: str) -> list[tuple[int, str]]:
    """Indices and case-preserved text of ANSI-stripped lines starting
    with a verdict marker."""
    out: list[tuple[int, str]] = []
    for idx, line in enumerate(_ANSI_ESCAPE_RE.sub("", logs).splitlines()):
        stripped = line.strip()
        lowered = stripped.lower()
        if lowered.startswith(REVIEW_APPROVE_TOKEN) or \
                lowered.startswith(REVIEW_CHANGES_TOKEN):
            out.append((idx, stripped))
    return out


def _parse_review_verdict(logs: str) -> tuple[str, str]:
    """Fail-safe verdict parse over raw reviewer output.

    Returns ``(verdict, reason)`` where verdict is ``"approve"`` or
    ``"request_changes"``. ANSI escape sequences are stripped first, so
    colorized output parses identically to clean output. The last line
    beginning with a verdict marker decides; output with no such line
    fails safe as request_changes. The reason prefers the decisive
    line's own remainder after the verdict token when it carries
    substance (e.g. ``REVIEW: REQUEST_CHANGES — patch.diff is empty``),
    otherwise it walks forward past blank/escape-only lines to the first
    substantive line; bounded. A short diagnostic is returned when no
    marker is present.
    """
    candidates = _verdict_lines(logs)
    if not candidates:
        return ("request_changes",
                "no valid review verdict found in reviewer output")
    idx, text = candidates[-1]
    approve = text.lower().startswith(REVIEW_APPROVE_TOKEN)
    verdict = "approve" if approve else "request_changes"
    token = REVIEW_APPROVE_TOKEN if approve else REVIEW_CHANGES_TOKEN
    remainder = text[len(token):].strip()
    if remainder:
        return verdict, clip_output(remainder, REVIEW_REASON_BUDGET)
    lines = _ANSI_ESCAPE_RE.sub("", logs).splitlines()
    for line in lines[idx + 1:]:
        substantive = line.strip()
        if substantive:
            return verdict, clip_output(substantive, REVIEW_REASON_BUDGET)
    return verdict, ""


# Oscillation detection (dogfood-24): a failed attempt whose normalized
# failing output plus changed-file set repeats is a fix-A-breaks-B /
# fix-B-breaks-A loop; repeated even under reset-to-checkpoint recovery it
# means the strategy cannot converge, so the loop aborts early instead of
# burning the remaining attempt budget.

def _failure_signature(reason: str, changed: list[str]) -> str:
    """Stable hash of one failed attempt: whitespace-normalized failing
    output plus the sorted distinct changed-file set."""
    normalized = "\n".join(
        line.strip() for line in reason.splitlines() if line.strip())
    digest_input = normalized + "\n\x00" + ",".join(sorted(set(changed)))
    return hashlib.sha256(digest_input.encode("utf-8")).hexdigest()


class _OscillationDetector:
    """Counts failure signatures across recovery attempts (O(attempts)
    memory). ``record`` returns True only for signatures already seen."""

    def __init__(self) -> None:
        self.counts: Dict[str, int] = {}

    def record(self, signature: str) -> bool:
        self.counts[signature] = self.counts.get(signature, 0) + 1
        return self.counts[signature] >= 2


def _budget_breach(budget: Any, cumulative: Dict[str, float],
                   wall_seconds: float, send_count: int,
                   include_sends: bool) -> Optional[Dict[str, Any]]:
    """First breached budget limit as a ``budget_exceeded`` payload, or None.

    Wall-clock and usage-metric ceilings are checked at every call site; the
    send-count cap is checked only where another send would be attempted
    (``include_sends``), so consuming exactly the allowed number of sends is
    not itself a breach. Usage-metric caps apply only once that metric has
    appeared in the cumulative totals: configured-but-never-reported metrics
    never false-trigger. No budget (None) means no breach, ever.
    """
    if budget is None:
        return None
    max_wall = getattr(budget, "max_wall_seconds", None)
    if max_wall is not None and wall_seconds >= float(max_wall):
        return {"limit": "max_wall_seconds", "threshold": max_wall,
                "observed": round(wall_seconds, 6)}
    max_sends = getattr(budget, "max_sends", None)
    if include_sends and max_sends is not None and send_count >= max_sends:
        return {"limit": "max_sends", "threshold": max_sends,
                "observed": send_count}
    for metric, ceiling in sorted((getattr(budget, "max_usage", None)
                                   or {}).items()):
        if metric in cumulative and cumulative[metric] >= ceiling:
            return {"limit": f"max_usage[{metric}]", "threshold": ceiling,
                    "observed": cumulative[metric]}
    return None


def _budget_message(breach: Dict[str, Any]) -> str:
    return (f"mission budget exceeded: {breach['limit']} "
            f"(threshold {breach['threshold']}, observed {breach['observed']})")


def _review_evidence(verification_results: list,
                     mutation_summary: Optional[MutationSummary],
                     changed: list[str]) -> str:
    """Bounded verification-evidence summary for the review prompt.

    Lists each verification command with its exit code and pass/fail,
    the mutation kill rate (or that no mutants ran), and the changed
    files. Verdict-marker lines (frozen-bar wording the mission gates
    on) are extracted verbatim FIRST: reviewers repeatedly rejected
    green runs claiming "no ALL TOLERANCES MET ..." because tail-only
    evidence plus block-level clipping dropped the verdict lines.
    Pure formatting; never raises on odd inputs.
    """
    # Lines the mission's frozen bars gate on. Matched case-insensitively
    # against every command's stdout; first-seen order, capped below so
    # the section stays bounded and the per-command tails still fit.
    _MARKERS = (
        "ALL TOLERANCES", "gate_pass", "EA GATE", "SEXT EVIDENCE",
        "rediscovery_exact_rate", "novel_scaffold_ratio", "score_gap",
        "MIN gating", "MIN across seeds", "worst seed",
        "axiom", "sorry", "Build completed", "verified by QED",
        "permutation p=", "TIMING", "wall_seconds",
        "HEAD", "FROZEN", "frozen-bar", "EA STYLE",
        "rho", "mae", "max_err", "p95_err", "commercial",
        "viscosity", "donor", "lumo", "solution_ea", "solution ea",
        "closed_loop", "closed-loop", "sabotage",
        "duplic", "trivial", "depth", "theorem",
        "cross_repo",
        "wall_s", "thr=", "CHANGED", "TOLERANCES", "NOV-MIN",
        "SORRY-FREE", "LEAN=", "HEADN",
        "FROZEN-BARS", "FROZEN-BAR SUMMARY",
        "- ORACLE", "- GATES", "- FORMAL", "- HEADS", "- TIMING",
        "- DISCOVERY", "- PER-SEED", "- CLOSED-LOOP", "- DUP",
        "- CROSS-REPO", "- AXIOMS",
    )
    _MARKER_LINE_CAP = 200
    _MARKER_LINES_CAP = 40
    # Priority markers: compact gate-verdict lines that must reach the
    # reviewer even when a verbose command (e.g. pytest -v, whose
    # per-test PASSED lines match low-signal markers like "mae"/"rho")
    # would otherwise exhaust the cap. Collected in a first pass over
    # ALL commands; the second pass backfills with remaining markers.
    _PRIORITY_MARKERS = (
        "ALL TOLERANCES", "EA GATE", "gate_pass", "SEXT EVIDENCE",
        "FROZEN", "frozen-bar", "SORRY-FREE", "NETWORK_LEAKAGE",
        "Build completed", "verified by QED", "axioms_pinned",
        "tolerances_met", "qed_build_ok", "sorry_free",
        "HEADN", "FROZEN-BARS",
    )
    # Per-test status lines (pytest -v etc.) carry no gate verdict but
    # match low-signal markers ("mae", "rho", "depth", ...); skipping
    # them keeps the cap for real verdict lines. A break_return-style
    # mutant deleting this skip re-admits noise and fails the new pin
    # test below instead of silently starving the reviewer.
    _NOISE_RE = re.compile(
        r"::.*\b(PASSED|FAILED|SKIPPED|XFAIL|XPASS|ERROR)\b")
    assert isinstance(_NOISE_RE.pattern, str)
    try:
        lines = []
        cmds = list(verification_results or [])
        passed = sum(1 for r in cmds
                     if getattr(r, "passed", False) is True)
        lines.append(f"- commands: {passed}/{len(cmds)} passed")
        marker_lines: list[str] = []

        def _collect(priority_only: bool) -> None:
            for r in cmds:
                if len(marker_lines) >= _MARKER_LINES_CAP:
                    return
                out = (str(getattr(r, "stdout", "") or "")
                       + "\n" + str(getattr(r, "stderr", "") or ""))
                if not out.strip():
                    continue
                for raw in out.splitlines():
                    if len(marker_lines) >= _MARKER_LINES_CAP:
                        return
                    if _NOISE_RE.search(raw):
                        continue
                    low = raw.lower()
                    if priority_only:
                        if not any(m.lower() in low
                                   for m in _PRIORITY_MARKERS):
                            continue
                    elif not any(m.lower() in low for m in _MARKERS):
                        continue
                    s = " ".join(raw.split())
                    if s and all(s != m for m in marker_lines):
                        marker_lines.append(s[:_MARKER_LINE_CAP])

        _collect(True)
        _collect(False)
        if marker_lines:
            # Prioritise the compact FROZEN-BAR digest: it carries every
            # frozen bar in a few lines, while per-seed detail lines would
            # otherwise exhaust the cap and truncate oracle/closed-loop /
            # axioms / HEADs / timing out of the review prompt.
            _frozen_first = [m for m in marker_lines
                             if "frozen" in m.lower()
                             or m.lstrip().startswith("- ")]
            _rest = [m for m in marker_lines if m not in _frozen_first]
            marker_lines = (_frozen_first + _rest)[:_MARKER_LINES_CAP]
            lines.append("- frozen-bar verdict lines (verbatim from runs):")
            lines.extend(f"  ! {m}" for m in marker_lines)
        else:
            lines.append("- frozen-bar verdict lines: (none matched)")
        for r in cmds:
            cmd = str(getattr(r, "command", "?"))[:160]
            code = getattr(r, "exit_code", None)
            ok = bool(getattr(r, "passed", False))
            lines.append(
                f"  - [{'PASS' if ok else 'FAIL'} exit={code}] {cmd}")
            # Bounded output tail: exit codes alone starve the reviewer
            # of substance (proofs, benchmark verdicts, Merkle roots).
            # Last 800 chars carry the verdict lines of these commands;
            # the block as a whole is still clipped to budget at embed.
            out = (str(getattr(r, "stdout", "") or "")
                   + "\n" + str(getattr(r, "stderr", "") or "")).strip()
            if out:
                tail = out[-800:].replace("\n", " | ")
                lines.append(f"    output tail: {tail}")
        if mutation_summary is None:
            lines.append("- mutation: not run (not enabled)")
        else:
            eff = (mutation_summary.killed
                   + mutation_summary.survived)
            lines.append(
                f"- mutation: source={mutation_summary.target_source} "
                f"total={mutation_summary.total} "
                f"killed={mutation_summary.killed} "
                f"survived={mutation_summary.survived} "
                f"skipped-equivalent={mutation_summary.skipped} "
                f"kill_rate={mutation_summary.kill_rate:.2f} "
                f"({mutation_summary.killed}/{eff} effective)")
        if changed:
            lines.append(f"- changed files ({len(changed)}): "
                         + ", ".join(changed[:20]))
        else:
            lines.append("- changed files: (none)")
        return "\n".join(lines)
    except Exception:
        return ""
