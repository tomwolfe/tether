"""Pure decision helpers for review verdicts, recovery signatures, and budgets."""
from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, Optional

from tether.adapters.base import AgentAdapter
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
