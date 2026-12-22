"""Pure review-policy helpers extracted from orchestrator (Phase 4)."""
from types import SimpleNamespace

import tether.orchestrator as orchestrator
import tether.review_policy as review_policy
from tether.review_policy import (
    _OscillationDetector,
    _budget_breach,
    _budget_message,
    _failure_signature,
    _parse_review_verdict,
    _verdict_lines,
)


def test_parse_review_verdict_approve():
    verdict, reason = _parse_review_verdict(
        "\x1b[1mREVIEW: APPROVE\x1b[0m\n\x1b[0m\nship it\n")
    assert verdict == "approve"
    assert reason == "ship it"


def test_parse_review_verdict_request_changes():
    verdict, reason = _parse_review_verdict(
        "REVIEW: REQUEST_CHANGES - patch.diff is empty\n")
    assert verdict == "request_changes"
    assert reason == "- patch.diff is empty"


def test_parse_review_verdict_missing_marker_fails_safe():
    assert _parse_review_verdict("nothing here\n") == (
        "request_changes",
        "no valid review verdict found in reviewer output",
    )


def test_parse_review_verdict_last_marker_wins_and_ignores_echoes():
    logs = (
        "prompt mentions REVIEW: APPROVE\n"
        "REVIEW: APPROVE\n"
        "REVIEW: REQUEST_CHANGES fix the test\n"
    )
    assert _parse_review_verdict(logs) == (
        "request_changes", "fix the test")


def test_verdict_lines_only_matches_line_start_markers():
    lines = _verdict_lines(
        "prefix REVIEW: APPROVE\n\x1b[0m  review: approve\n")
    assert lines == [(1, "review: approve")]


def test_failure_signature_stability():
    a = _failure_signature("a\nb", ["y", "x", "x"])
    assert a == _failure_signature(" a \n b \n", ["x", "y"])
    assert a != _failure_signature("different", ["x", "y"])
    assert a != _failure_signature("a\nb", ["x"])


def test_oscillation_detector_threshold():
    detector = _OscillationDetector()
    assert detector.record("sig-a") is False
    assert detector.record("sig-b") is False
    assert detector.record("sig-a") is True
    assert detector.record("sig-c") is False
    assert detector.record("sig-c") is True
    assert detector.counts == {"sig-a": 2, "sig-b": 1, "sig-c": 2}


def test_budget_breach_fields_and_no_budget():
    budget = SimpleNamespace(
        max_wall_seconds=10,
        max_sends=2,
        max_usage={"tokens": 100},
    )
    assert _budget_breach(None, {}, 999.0, 999, True) is None
    wall = _budget_breach(budget, {}, 10.5, 0, False)
    assert wall == {
        "limit": "max_wall_seconds",
        "threshold": 10,
        "observed": 10.5,
    }
    sends = _budget_breach(budget, {}, 1.0, 2, True)
    assert sends == {
        "limit": "max_sends",
        "threshold": 2,
        "observed": 2,
    }
    # Exactly consuming the allowed sends is not a breach when not sending.
    assert _budget_breach(budget, {}, 1.0, 2, False) is None
    usage = _budget_breach(budget, {"tokens": 100}, 1.0, 0, False)
    assert usage == {
        "limit": "max_usage[tokens]",
        "threshold": 100,
        "observed": 100,
    }
    # Unreported metrics never trigger.
    assert _budget_breach(budget, {}, 1.0, 0, False) is None
    assert _budget_message(usage) == (
        "mission budget exceeded: max_usage[tokens] "
        "(threshold 100, observed 100)")


def test_orchestrator_reexports_extracted_objects():
    names = (
        "_resolved_adapter_model",
        "_adapter_log_fields",
        "_verdict_lines",
        "_parse_review_verdict",
        "_failure_signature",
        "_OscillationDetector",
        "_budget_breach",
        "_budget_message",
        "_review_evidence",
    )
    for name in names:
        assert getattr(orchestrator, name) is getattr(review_policy, name)


def test_review_evidence_wrapper_reexports_and_patch_target(monkeypatch):
    from tether.models import MutationSummary, VerificationResult
    from tether.orchestrator import Orchestrator

    assert orchestrator._review_evidence is review_policy._review_evidence
    vr = [VerificationResult(command="gate", exit_code=0, passed=True,
                             stdout="ALL TOLERANCES MET", stderr="")]
    ms = MutationSummary(total=2, killed=2, survived=0, kill_rate=1.0)
    changed = ["a.py"]
    expected = review_policy._review_evidence(vr, ms, changed)
    assert Orchestrator._review_evidence(vr, ms, changed) == expected
    assert Orchestrator._review_evidence([], None, []) == \
        review_policy._review_evidence([], None, [])

    original = orchestrator._review_evidence
    monkeypatch.setattr(
        orchestrator, "_review_evidence",
        lambda verification_results, mutation_summary, changed: "patched")
    assert Orchestrator._review_evidence(vr, ms, changed) == "patched"
    monkeypatch.setattr(orchestrator, "_review_evidence", original)
    assert Orchestrator._review_evidence(vr, ms, changed) == expected
