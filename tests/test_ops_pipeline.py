"""Operational intelligence pipeline on realistic session data (dogfood-35).

Integration tests over a seeded ``.tether/sessions/`` tree whose sessions are
built with the real :class:`AuditTrail` helpers (auto-chained events, real
verification attempt files) and report payloads modeled on the dogfood-14..32
live runs: a first-try clean-room/mutation gauntlet success, a reviewed
success with nonlinear reset-to-checkpoint recovery plus usage/mutation
telemetry, an aborted oscillation failure, a budget-breach abort, a legacy
pre-dogfood-14 minimal session, and a corrupted mid-write crash (truncated
report.json plus an unparseable events.jsonl). Covers stats aggregation
resilience over the mixed-era tree — including the conditional Review gate /
Budgets / Mutation / Per-mission / Usage lines — scrub end-to-end with hash
-chain re-verification (including corrupted and legacy sessions), and clean
precision across the retention boundary with the ``retention_days`` config
fallback.
"""
import json

from typer.testing import CliRunner

from tether.audit import AuditTrail
from tether.models import VerificationResult

runner = CliRunner()

AUDIT_DIR = ".tether/sessions"
SID_SUCCESS = "aaa11111aaaa"
SID_OSCILLATION = "bbb22222bbbb"
SID_BUDGET = "ccc33333cccc"
SID_GAUNTLET = "fff66666ffff"
SID_APPROVED = "ddd44444dddd"
SID_REJECTED = "eee55555eeee"
FAIL_CMD = "pytest -q tests/test_feature.py"
SECRET = "sk-live-0123456789abcdef0123"
OSC_SECRET = "ghp_0123456789abcdefghijklmnopqrst"
PROMPT_BODY = f'roll out config with api_key = "{SECRET}" tonight\n'


def _new_session(tmp_path, *, stamp, sid, mission):
    """AuditTrail session under a deterministic chronological dir name.

    Directory order drives the stats pipeline (mission "latest" attempts),
    so the auto-generated wall-clock stamp is replaced by a fixed one.
    """
    audit = AuditTrail(tmp_path, AUDIT_DIR, mission, sid)
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in mission)
    target = tmp_path / AUDIT_DIR / f"{stamp}-{safe}-{sid[:8]}"
    if audit.dir != target:
        audit.dir.rename(target)
        audit.dir = target
    return audit


def _reviewed_success_session(tmp_path):
    """Reviewed success that needed one failed verification + nonlinear
    reset-to-checkpoint recovery, reporting mutation telemetry."""
    audit = _new_session(tmp_path, stamp="20260820-100000",
                         sid=SID_SUCCESS, mission="dogfood-real")
    audit.log_event("session_start", {"session_id": SID_SUCCESS})
    audit.log_event("plan", {"summary": "add feature, verify, review"})
    audit.save_response("execute", {
        "status": "failed", "logs": f"pytest failed: {FAIL_CMD}"})
    audit.save_verification(1, [
        VerificationResult(command=FAIL_CMD, exit_code=1,
                           stderr="1 failed", passed=False)])
    # Nonlinear recovery: the repair round escalates to reset_to_checkpoint,
    # restoring the checkpoint state before the resend (dogfood-24).
    audit.log_event("recovery_started", {
        "attempt": 2, "strategy": "reset_to_checkpoint"})
    audit.log_event("recovery_reset", {"attempt": 2})
    audit.save_prompt("recovery-plan", PROMPT_BODY)
    audit.save_response("execute-recovery", {
        "status": "completed",
        "logs": f"deployed using token {SECRET} successfully"})
    audit.save_verification(2, [
        VerificationResult(command=FAIL_CMD, exit_code=0, passed=True)])
    audit.log_event("review", {"verdict": "approve", "reason": "solid work"})
    report = {
        "session_id": SID_SUCCESS,
        "mission_name": "dogfood-real",
        "adapter": "mock",
        "status": "success",
        "verification_results": [
            {"command": FAIL_CMD, "exit_code": 0, "passed": True}],
        "recovery_attempts": [{
            "attempt": 1,
            "failure_class": "test_failure",
            "strategy": "reset_to_checkpoint",
            "failing_output": f"pytest failed: {FAIL_CMD}",
            "changed_files_at_attempt": ["src/feature.py"],
        }],
        "changed_files": ["src/feature.py"],
        "usage": {"tokens": 1600, "send_count": 4},
        "cumulative_usage": {"wall_seconds": 41.5, "send_count": 4},
        "mutation": {"total": 8, "killed": 6, "survived": 2,
                     "skipped": 0, "kill_rate": 0.75},
        "next_steps": [],
        "review": {"enabled": True, "adapter": "mock",
                   "verdict": "approve", "reason": "solid work"},
        "audit_dir": str(audit.dir),
    }
    audit.write_report(report)
    audit.log_event("session_end", {"status": "success"})
    return audit.dir


def _gauntlet_success_session(tmp_path):
    """First-try success from a clean-room + mutation gauntlet run
    (modeled on the dogfood-27 integrated gauntlet session)."""
    audit = _new_session(tmp_path, stamp="20260820-090000",
                         sid=SID_GAUNTLET, mission="dogfood-real")
    audit.log_event("session_start", {"session_id": SID_GAUNTLET})
    audit.log_event("plan", {"summary": "gauntlet: clean-room + mutation"})
    audit.save_response("execute", {
        "status": "completed", "logs": "all tiers green on attempt 1"})
    audit.save_verification(1, [
        VerificationResult(command=FAIL_CMD, exit_code=0, passed=True)])
    audit.log_event("mutation", {"killed": 7, "survived": 3,
                                 "kill_rate": 0.7})
    report = {
        "session_id": SID_GAUNTLET,
        "mission_name": "dogfood-real",
        "adapter": "mock",
        "status": "success",
        "verification_results": [
            {"command": FAIL_CMD, "exit_code": 0, "passed": True}],
        "recovery_attempts": [],
        "changed_files": ["src/gauntlet.py"],
        "usage": {"tokens": 2200, "send_count": 2},
        "cumulative_usage": {"wall_seconds": 15.5, "send_count": 2},
        "mutation": {"total": 10, "killed": 7, "survived": 3,
                     "skipped": 0, "kill_rate": 0.7},
        "next_steps": [],
        "audit_dir": str(audit.dir),
    }
    audit.write_report(report)
    audit.log_event("session_end", {"status": "success"})
    return audit.dir


def _oscillation_failure_session(tmp_path):
    """Aborted after the same failure recurred across reset-to-checkpoint."""
    audit = _new_session(tmp_path, stamp="20260821-100000",
                         sid=SID_OSCILLATION, mission="dogfood-real")
    signature = "exit=1|pytest -q tests/test_feature.py"
    audit.log_event("session_start", {"session_id": SID_OSCILLATION})
    audit.log_event("plan", {"summary": "fix the flaky feature test"})
    for attempt in (1, 2, 3):
        audit.save_response(f"execute-{attempt}", {
            "status": "failed",
            "logs": f"attempt {attempt}: {FAIL_CMD} still red"})
        audit.save_verification(attempt, [
            VerificationResult(command=FAIL_CMD, exit_code=1,
                               stderr="1 failed", passed=False)])
    audit.log_event("oscillation_detected", {
        "attempt": 3, "signature": signature,
        "occurrences": 3, "escalated": True})
    report = {
        "session_id": SID_OSCILLATION,
        "mission_name": "dogfood-real",
        "adapter": "mock",
        "status": "failed",
        "verification_results": [
            {"command": FAIL_CMD, "exit_code": 1, "passed": False}],
        "recovery_attempts": [
            {"attempt": 1, "failure_class": "test_failure",
             "failing_output": FAIL_CMD, "changed_files_at_attempt": []},
            {"attempt": 2, "failure_class": "test_failure",
             "failing_output": FAIL_CMD,
             "changed_files_at_attempt": ["src/feature.py"]},
            {"attempt": 3, "failure_class": "oscillation_detected",
             "failing_output": FAIL_CMD, "changed_files_at_attempt": [],
             "oscillation_signature": signature},
        ],
        "changed_files": ["src/feature.py"],
        "usage": {"tokens": 5400, "send_count": 9},
        "cumulative_usage": {"wall_seconds": 180.25, "send_count": 9},
        "next_steps": ["Oscillation detected: address the root cause "
                       "manually, then roll back."],
        "audit_dir": str(audit.dir),
    }
    audit.write_report(report)
    audit.log_event("session_end", {"status": "failed"})
    return audit.dir


def _budget_breach_session(tmp_path):
    """Aborted by max_sends before verification ever ran."""
    audit = _new_session(tmp_path, stamp="20260822-100000",
                         sid=SID_BUDGET, mission="dogfood-budgeted")
    breach = {"limit": "max_sends", "threshold": 2, "observed": 3}
    audit.log_event("session_start", {"session_id": SID_BUDGET})
    audit.log_event("budget_exceeded", breach)
    report = {
        "session_id": SID_BUDGET,
        "mission_name": "dogfood-budgeted",
        "adapter": "mock",
        "status": "failed",
        "verification_results": [],
        "recovery_attempts": [],
        "changed_files": [],
        "usage": {"tokens": 900, "send_count": 3},
        "cumulative_usage": {"wall_seconds": 12.0, "send_count": 3},
        "budget_exceeded": breach,
        "next_steps": [],
        "audit_dir": str(audit.dir),
    }
    audit.write_report(report)
    audit.log_event("session_end", {"status": "failed"})
    return audit.dir


def _seed_project(tmp_path):
    gauntlet = _gauntlet_success_session(tmp_path)
    success = _reviewed_success_session(tmp_path)
    osc = _oscillation_failure_session(tmp_path)
    budget = _budget_breach_session(tmp_path)
    # A file outside any session directory carrying the same secret.
    outside = tmp_path / ".tether" / "operator-notes.txt"
    outside.write_text(PROMPT_BODY, encoding="utf-8")
    return gauntlet, success, osc, budget, outside


def _snapshot(root):
    """path -> bytes for every file below root (tamper check helper)."""
    return {p: p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# ------------------------------------------------------------- stats
def _crashed_incomplete_dir(root):
    """Crashed run: events only, died before any report was written."""
    d = root / "20260815-000000-crashed-incomplete-9999abcd"
    d.mkdir()
    (d / "events.jsonl").write_text(json.dumps(
        {"ts": "2026-08-15T00:00:00+00:00", "kind": "session_start",
         "session_id": "9999abcd1234", "prev": ""}) + "\n",
        encoding="utf-8")
    return d


def _corrupted_session_dir(root):
    """Mid-write kill: report.json truncated AND events.jsonl left holding
    an unparseable tail line — the two damages a real crash leaves behind."""
    d = root / "20260816-000000-corrupt-report-8888abcd"
    d.mkdir()
    (d / "report.json").write_text('{"status": "succ', encoding="utf-8")
    (d / "events.jsonl").write_text(
        '{"ts": "not json at all",,,\n', encoding="utf-8")
    return d


def _legacy_success_dir(tmp_path):
    """dogfood-14-era layout: minimal report plus one verification file;
    predates review/usage/budget/mutation telemetry entirely. Built with the
    real AuditTrail helpers; no events are ever logged, so events.jsonl is
    absent exactly as in era backups."""
    audit = _new_session(tmp_path, stamp="20260817-000000",
                         sid="7777abcd1234", mission="dogfood-v13-legacy")
    audit.save_verification(1, [
        VerificationResult(command=FAIL_CMD, exit_code=0, passed=True)])
    audit.write_report({
        "session_id": "7777abcd1234",
        "mission_name": "dogfood-v13-legacy",
        "adapter": "codex-classic",
        "status": "success",
        "changed_files": [],
        "next_steps": [],
        "audit_dir": str(audit.dir),
    })
    return audit.dir
# ------------------------------------------------- scrub + event chain
# ---------------------------------------------------------------- clean
