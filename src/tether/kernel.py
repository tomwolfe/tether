"""Pure Tether decision kernel for property-based and Lean differential tests.

No function here performs I/O, reads configuration, spawns processes, or
mutates its inputs. The six decision families are re-exported or implemented
from the shipped review/verification logic so tests and QED Lean specs bind
the exact behavior used by the orchestrator and tools.
"""
from __future__ import annotations

from typing import Any, Dict, Mapping, Optional  # noqa: F401

from tether.review_policy import (  # noqa: F401
    _OscillationDetector as OscillationDetector,
    _budget_breach as budget_breach,
    _budget_message as budget_message,
    _parse_review_verdict as parse_review_verdict,
    _verdict_lines as verdict_lines,
)

OBJECTIVE_COMPONENT_KEYS = (
    "false_green_count",
    "semantic_mismatch_count",
    "unreproducible_gate_count",
    "surviving_non_equivalent_mutants",
    "stale_or_contradictory_claims",
    "sibling_repo_dependencies",
    "human_rescue_events",
    "utility_deficit",
    "median_sends_to_success",
    "core_lines_of_code",
)


def retry_allowed(attempt: int, max_attempts: int) -> bool:
    """Pure retry/recovery bound: True iff another attempt may run."""
    if attempt < 0 or max_attempts < 0:
        return False
    return attempt < max_attempts


def budget_remaining(spent: int, limit: int) -> int:
    """Pure budget accounting: remaining nonnegative budget (Nat semantics)."""
    if spent < 0 or limit < 0:
        raise ValueError("spent and limit must be nonnegative")
    return max(0, limit - spent)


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


def teeth_rate(killed: int, survived: int) -> float:
    """Generated-probe teeth rate (same denominator semantics as kill_rate)."""
    return kill_rate(killed, survived)


def objective_vector(components: Mapping[str, Any]) -> Dict[str, Any]:
    """Return objective components in frozen ledger order; fail closed."""
    missing = [key for key in OBJECTIVE_COMPONENT_KEYS if key not in components]
    if missing:
        raise ValueError(f"missing objective component(s): {missing!r}")
    return {key: components[key] for key in OBJECTIVE_COMPONENT_KEYS}
