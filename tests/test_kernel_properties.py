"""Deterministic property/differential tests for the pure Tether kernel."""
from __future__ import annotations

import random

import tether.review_policy as review_policy
from tether import kernel


def _assert_value_error(fn) -> None:
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_retry_allowed_matches_attempt_bound_and_lean_successor() -> None:
    for attempt in range(41):
        for max_attempts in range(41):
            expected = attempt < max_attempts
            actual = kernel.retry_allowed(attempt, max_attempts)
            assert actual is expected
            if actual:
                assert attempt + 1 <= max_attempts
    for attempt, max_attempts in (
        (-1, 0),
        (-1, 5),
        (0, -1),
        (5, -1),
        (-1, -1),
    ):
        assert kernel.retry_allowed(attempt, max_attempts) is False


def test_budget_remaining_matches_nonnegative_difference() -> None:
    for spent in range(41):
        for limit in range(41):
            remaining = kernel.budget_remaining(spent, limit)
            assert remaining == max(0, limit - spent)
            assert remaining >= 0
            if limit <= spent:
                assert remaining == 0


def test_oscillation_count_is_additive_and_monotone() -> None:
    for previous in range(41):
        for next_count in range(41):
            count = kernel.oscillation_count(previous, next_count)
            assert count == previous + next_count
            assert previous <= count
    rng = random.Random(20261224)
    for _ in range(128):
        previous = rng.randrange(0, 10**6)
        next_count = rng.randrange(0, 10**6)
        count = kernel.oscillation_count(previous, next_count)
        assert count == previous + next_count
        assert previous <= count


def test_kill_rate_denominator_and_rounded_rates() -> None:
    for killed in range(41):
        for survived in range(41):
            denominator = kernel.kill_rate_denominator(killed, survived)
            assert denominator == killed + survived
            assert killed <= denominator
            rate = kernel.kill_rate(killed, survived)
            expected = round(killed / denominator, 4) if denominator else 0.0
            assert rate == expected
            assert 0.0 <= rate <= 1.0
            assert kernel.teeth_rate(killed, survived) == rate
    rng = random.Random(20261224)
    for _ in range(128):
        killed = rng.randrange(0, 10**6)
        survived = rng.randrange(0, 10**6)
        denominator = kernel.kill_rate_denominator(killed, survived)
        assert denominator == killed + survived
        assert killed <= denominator
        rate = kernel.kill_rate(killed, survived)
        assert rate == round(killed / denominator, 4)
        assert 0.0 <= rate <= 1.0
        assert kernel.teeth_rate(killed, survived) == rate


def test_review_policy_aliases_and_verdict_parsing() -> None:
    assert kernel.budget_breach is review_policy._budget_breach
    assert kernel.budget_message is review_policy._budget_message
    assert kernel.OscillationDetector is review_policy._OscillationDetector
    assert kernel.parse_review_verdict is review_policy._parse_review_verdict
    assert kernel.verdict_lines is review_policy._verdict_lines

    detector = kernel.OscillationDetector()
    assert detector.record("signature-a") is False
    assert detector.record("signature-a") is True
    assert detector.record("signature-b") is False
    assert detector.counts["signature-a"] == 2

    approve_log = "\x1b[1mREVIEW: APPROVE\x1b[0m\nship it\n"
    assert kernel.verdict_lines(approve_log) == [(0, "REVIEW: APPROVE")]
    assert kernel.parse_review_verdict(approve_log) == ("approve", "ship it")

    changes_log = (
        "\x1b[31mREVIEW: REQUEST_CHANGES\x1b[0m "
        "- patch.diff is empty\n"
    )
    assert kernel.verdict_lines(changes_log) == [
        (0, "REVIEW: REQUEST_CHANGES - patch.diff is empty")
    ]
    assert kernel.parse_review_verdict(changes_log) == (
        "request_changes",
        "- patch.diff is empty",
    )


def test_objective_vector_order_values_and_missing_components() -> None:
    components = {
        key: index if index % 3 else None
        for index, key in enumerate(kernel.OBJECTIVE_COMPONENT_KEYS)
    }
    components["ignored_extra"] = "not part of the objective"
    vector = kernel.objective_vector(components)
    assert list(vector) == list(kernel.OBJECTIVE_COMPONENT_KEYS)
    assert vector == {
        key: components[key] for key in kernel.OBJECTIVE_COMPONENT_KEYS
    }
    assert any(value is None for value in vector.values())

    for missing_key in kernel.OBJECTIVE_COMPONENT_KEYS:
        incomplete = dict(components)
        del incomplete[missing_key]
        _assert_value_error(lambda: kernel.objective_vector(incomplete))
