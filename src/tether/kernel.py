"""Pure Tether decision kernel for property-based and Lean differential tests.

No function here performs I/O, reads configuration, spawns processes, or
mutates its inputs. It is the single implementation of verdict parsing, budget breach, retry
bounds, oscillation detection, kill-rate arithmetic, and related pure helpers
called by shipped orchestrator, review, and verification logic so tests and
QED Lean specs bind the exact behavior used by shipped code.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, Optional

from tether.verification import REPAIR_OUTPUT_BUDGET, clip_output

# Review gate (dogfood-15): bounded diff excerpt for the reviewer prompt and
# a bounded reason recorded with the verdict.
REVIEW_EXCERPT_BUDGET = REPAIR_OUTPUT_BUDGET // 2
REVIEW_REASON_BUDGET = 500
# Full-context review (dogfood-20): `review.context: "full"` embeds the ENTIRE
# captured artifact up to this larger cap instead of REVIEW_EXCERPT_BUDGET and
# asks the reviewer to cite specific hunks/lines. The default excerpt path is
# unchanged byte-for-byte.
REVIEW_FULL_CONTEXT_BUDGET = 64 * 1024
# Fail-safe verdict contract (case-sensitive exact uppercase marker boundary):
# only lines STARTING with a verdict marker followed by end/non-word count, and
# the LAST such line decides. Bare substring matching is unsafe twice over: command adapters
# echo the full prompt (which mentions both tokens) ahead of the verdict,
# and captured diffs may legitimately contain marker strings inside test
# fixtures -- but echoed prompts and diff hunks never BEGIN a line with
# "REVIEW:". No qualifying line => request_changes.
REVIEW_APPROVE_TOKEN = "review: approve"
REVIEW_CHANGES_TOKEN = "review: request_changes"
# dogfood-40 v2: real reviewers colorize their output, so verdict scanning
# strips ANSI escape sequences BEFORE the line scan (stdlib regex covering
# CSI sequences and two-byte ESC codes). Escape-only lines become blank, and
# escape-prefixed marker lines still decide; clean output is untouched.
_ANSI_ESCAPE_RE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|[@-Z\\-_])")


def verdict_lines(logs: str) -> list[tuple[int, str]]:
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


def _exact_marker_line(text: str) -> bool:
    for marker in ("REVIEW: APPROVE", "REVIEW: REQUEST_CHANGES"):
        if text.startswith(marker):
            tail = text[len(marker):len(marker) + 1]
            if not tail or not (tail.isalnum() or tail == "_"):
                return True
    return False


def parse_review_verdict(logs: str) -> tuple[str, str]:
    """Fail-safe verdict parse over raw reviewer output.

    Returns ``(verdict, reason)`` where verdict is ``"approve"`` or
    ``"request_changes"``. ANSI escape sequences are stripped first, so
    colorized output parses identically to clean output. Only exact uppercase
    verdict markers at line start with a non-word boundary count; lowercase
    or suffixed lookalikes fail safe as request_changes. The last valid line
    decides; output with no such line fails safe as request_changes. The reason prefers the decisive
    line's own remainder after the verdict token when it carries
    substance (e.g. ``REVIEW: REQUEST_CHANGES - patch.diff is empty``),
    otherwise it walks forward past blank/escape-only lines to the first
    substantive line; bounded. A short diagnostic is returned when no
    marker is present.
    """
    candidates = [
        (idx, text) for idx, text in verdict_lines(logs)
        if _exact_marker_line(text)
    ]
    if not candidates:
        return ("request_changes",
                "no valid review verdict found in reviewer output")
    idx, text = candidates[-1]
    approve = text.startswith("REVIEW: APPROVE")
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

def failure_signature(reason: str, changed: list[str]) -> str:
    """Stable hash of one failed attempt: whitespace-normalized failing
    output plus the sorted distinct changed-file set."""
    normalized = "\n".join(
        line.strip() for line in reason.splitlines() if line.strip())
    digest_input = normalized + "\n\x00" + ",".join(sorted(set(changed)))
    return hashlib.sha256(digest_input.encode("utf-8")).hexdigest()


class OscillationDetector:
    """Counts failure signatures across recovery attempts (O(attempts)
    memory). ``record`` returns True only for signatures already seen."""

    def __init__(self) -> None:
        self.counts: Dict[str, int] = {}

    def record(self, signature: str) -> bool:
        self.counts[signature] = oscillation_count(
            self.counts.get(signature, 0), 1)
        return oscillation_repeated(self.counts[signature])


def budget_breach(budget: Any, cumulative: Dict[str, float],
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
    if wall_budget_breached(wall_seconds, max_wall):
        return {"limit": "max_wall_seconds", "threshold": max_wall,
                "observed": round(wall_seconds, 6)}
    max_sends = getattr(budget, "max_sends", None)
    if send_budget_breached(send_count, max_sends, include_sends):
        return {"limit": "max_sends", "threshold": max_sends,
                "observed": send_count}
    for metric, ceiling in sorted((getattr(budget, "max_usage", None)
                                   or {}).items()):
        if metric in cumulative and usage_budget_breached(
                cumulative[metric], ceiling):
            return {"limit": f"max_usage[{metric}]", "threshold": ceiling,
                    "observed": cumulative[metric]}
    return None


def budget_message(breach: Dict[str, Any]) -> str:
    return (f"mission budget exceeded: {breach['limit']} "
            f"(threshold {breach['threshold']}, observed {breach['observed']})")


def retry_allowed(attempt: int, max_attempts: int) -> bool:
    """Pure retry/recovery bound: True iff another attempt may run."""
    if attempt < 0 or max_attempts < 0:
        return False
    return attempt < max_attempts


def oscillation_count(previous: int, next: int) -> int:
    """Pure oscillation evidence count: monotone signature repetition count."""
    if previous < 0 or next < 0:
        raise ValueError("oscillation counts must be nonnegative")
    return previous + next


def wall_budget_breached(wall_seconds: float, max_wall: Any) -> bool:
    """True iff a wall-clock ceiling is configured and reached."""
    return max_wall is not None and wall_seconds >= float(max_wall)


def send_budget_breached(
    send_count: int, max_sends: Any, include_sends: bool
) -> bool:
    """True iff send counts are enforced, limited, and at/over the cap."""
    return (
        bool(include_sends)
        and max_sends is not None
        and send_count >= max_sends
    )


def usage_budget_breached(observed: float, ceiling: float) -> bool:
    """True iff an observed usage metric has reached its ceiling."""
    return observed >= ceiling


def oscillation_repeated(count: int) -> bool:
    """True iff a failure signature has repeated at least twice."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("oscillation count must be a nonnegative int")
    return count >= 2


def kill_rate_denominator(killed: int, survived: int) -> int:
    """Kill-rate denominator: timeouts are excluded, killed+survived only."""
    if killed < 0 or survived < 0:
        raise ValueError("killed and survived must be nonnegative")
    return killed + survived


def kill_rate(killed: int, survived: int) -> float:
    """Rounded behavioral kill rate over killed+survived (0.0 when empty)."""
    denominator = kill_rate_denominator(killed, survived)
    return round(killed / denominator, 4) if denominator else 0.0
