"""Behavioral survivor-closure tests, batch 3, for tether.orchestrator.

These tests drive helpers and Orchestrator entry points with deterministic
fakes and tmp_path, asserting observable reports, events, files, messages,
and command calls.  They do not read source text, ASTs, or mutation metadata.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import tether.git_safety as git_safety
import tether.orchestrator as orch_mod
from tether.adapters.base import AgentAdapter, SessionInfo
from tether.audit import AuditTrail
from tether.models import (
    AgentState,
    ArtifactResult,
    AssertionResult,
    AssertionSpec,
    AutoProbesSpec,
    CheckpointInfo,
    MissionContract,
    MutantResult,
    MutationSummary,
    ProbeSpec,
    RecoverySpec,
    ReviewSpec,
    TetherConfig,
    VerificationResult,
    VerificationSpec,
)
from tether.orchestrator import (
    Orchestrator,
    _submodule_shas,
    find_incomplete_sessions,
)
from tether.verification import ProbeResult

PASS_CMD = f"{sys.executable} -c 'pass'"


class _Adapter(AgentAdapter):
    name = "scripted"
    verified = True

    def __init__(self, handler=None, *, available: bool = True,
                 name: str | None = None, settings: dict | None = None):
        super().__init__(settings or {})
        self.handler = handler
        self._available = available
        if name is not None:
            self.name = name
        self.prompts: list[tuple[str, str]] = []
        self.sessions: list[SessionInfo] = []

    def is_available(self):
        return self._available, "" if self._available else "missing binary"

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        info = SessionInfo(session_id=session_id, project_dir=project_dir)
        self.sessions.append(info)
        return info

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        self.prompts.append((session.session_id, prompt))
        if self.handler is not None:
            return self.handler(prompt, session, self)
        return AgentState(status="completed", logs="ok")

    def cancel(self, session: SessionInfo) -> None:
        pass


def _mission(**kwargs) -> MissionContract:
    kwargs.setdefault("name", "m")
    kwargs.setdefault("goal", "g")
    if "verification" not in kwargs:
        kwargs["verification"] = VerificationSpec(commands=[PASS_CMD])
    return MissionContract(mission={}, **kwargs)


def _audit(project: Path, session_id: str = "sess12345678") -> AuditTrail:
    return AuditTrail(project, ".tether/sessions", "m", session_id)


def _events(audit: AuditTrail) -> list[dict]:
    path = audit.dir / "events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in
            path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _orch(project: Path, *, adapter: _Adapter | None = None,
          config: TetherConfig | None = None,
          session_id: str = "sess12345678",
          reviewer: AgentAdapter | None = None) -> Orchestrator:
    return Orchestrator(
        adapter or _Adapter(),
        config or TetherConfig(audit_dir=".tether/sessions"),
        project, session_id=session_id, reviewer=reviewer)


def _patch_checkpoint(monkeypatch, project: Path, *,
                      is_git_repo: bool = False) -> None:
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(project): CheckpointInfo(
            is_git_repo=is_git_repo)})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty",
                        lambda *a, **k: False)
    monkeypatch.setattr(orch_mod, "changed_files_since",
                        lambda *a, **k: [])
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")


# --------------------------------------------------------------------------
# helper metadata and lock/session discovery
# --------------------------------------------------------------------------


def test_accessible_public_and_helper_docstrings_are_present():
    assert orch_mod.__doc__ and orch_mod.__doc__.strip()
    top = [
        "_run_credibility_probe", "_SandboxViolationError",
        "_GitStateViolationError", "_BudgetExceededError", "_CleanRoomError",
        "_read_lock_payload", "_pid_alive", "_lock_age_seconds",
        "fresh_lock_holder", "acquire_writer_lock", "_git_patch_bytes",
        "_git_untracked_files", "_hook_file_digests", "_core_hooks_path",
        "_snapshot_hook_integrity", "_release_writer_lock",
        "find_incomplete_sessions",
    ]
    for name in top:
        doc = getattr(orch_mod, name).__doc__
        assert doc and doc.strip(), name
    methods = [
        "_effective_recovery_strategy", "_sandbox_violations",
        "_persist_change_artifact", "_git_state_violations",
        "_hook_integrity_violations", "_snapshot_sibling_baseline",
        "_sibling_state_violations", "_gate_and_capture",
        "_save_attempt_patch", "_forensic_context",
        "_drop_workspace_prefix_duplicates", "_mutation_targets",
        "_run_mutation_check", "_synthesize_auto_probes",
        "_consult_reviewer", "_run_review_gate", "_auto_rollback", "run",
    ]
    for name in methods:
        doc = getattr(Orchestrator, name).__doc__
        assert doc and doc.strip(), name


def test_incomplete_sessions_default_exclude_does_not_skip_mutated_suffix(
        tmp_path):
    root = tmp_path / ".tether" / "sessions"
    root.mkdir(parents=True)
    orphan = root / "orphan-mutated"
    orphan.mkdir()
    (orphan / "events.jsonl").write_text(
        '{"kind": "session_start"}\n', encoding="utf-8")
    done = root / "done-session"
    done.mkdir()
    (done / "events.jsonl").write_text(
        '{"kind": "session_start"}\n{"kind": "session_end"}\n',
        encoding="utf-8")
    assert find_incomplete_sessions(tmp_path, ".tether/sessions") == [
        "orphan-mutated"]


def test_submodule_status_parses_only_valid_two_field_lines(
        tmp_path, monkeypatch):
    seen = []

    def fake_run(argv, **kwargs):
        seen.append((argv, kwargs))
        return subprocess.CompletedProcess(
            argv, 0,
            "\n  abc123 path/one\n +def456 path two\nUbad missing\n",
            "")

    monkeypatch.setattr(orch_mod.subprocess, "run", fake_run)
    assert _submodule_shas(tmp_path) == {
        "path/one": "abc123", "path": "def456", "missing": "bad"}
    assert seen[0][0] == ["git", "-C", str(tmp_path), "submodule", "status"]


# --------------------------------------------------------------------------
# workspace text handling and final report ordering
# --------------------------------------------------------------------------


def test_workspace_gate_capture_and_final_report_fallbacks_text_and_sort(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    sib = tmp_path / "sib"
    main.mkdir()
    sib.mkdir()
    checkpoint = CheckpointInfo(is_git_repo=True, original_head="MAINHEAD")
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(main): checkpoint})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty",
                        lambda *a, **k: False)
    monkeypatch.setattr(
        git_safety, "resolve_workspace_repos",
        lambda *a, **k: [sib])

    def fake_changed(project_dir, base):
        if Path(project_dir) == main:
            return ["z.txt"]
        assert Path(project_dir) == sib
        assert isinstance(base, str) and base == "SIBHEAD"
        return ["a.txt"]

    monkeypatch.setattr(orch_mod, "changed_files_since", fake_changed)

    def fake_run(argv, **kwargs):
        assert "rev-parse" in argv
        if kwargs.get("text"):
            return subprocess.CompletedProcess(argv, 0, "SIBHEAD\n", "")
        return subprocess.CompletedProcess(argv, 0, b"SIBHEAD\n", b"")

    monkeypatch.setattr(orch_mod.subprocess, "run", fake_run)

    def fake_patch(project_dir, base):
        assert isinstance(base, str)
        return b"PATCH"

    monkeypatch.setattr(orch_mod, "_git_patch_bytes", fake_patch)
    monkeypatch.setattr(orch_mod, "_git_untracked_files", lambda p: [])

    mission = _mission(
        workspace_repos=["../sib"],
        verification=VerificationSpec(commands=[]),
        recovery=RecoverySpec(max_attempts=1))
    adapter = _Adapter(
        lambda p, s, a: AgentState(status="completed", logs="done"))
    orch = _orch(main, adapter=adapter, session_id="wsfallback01")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert report["changed_files"] == ["sib/a.txt", "z.txt"]
    events = _events(_audit_from_report(report))
    changed_event = [e for e in events if e["kind"] == "changed_files"][-1]
    assert changed_event["files"] == ["sib/a.txt", "z.txt"]
    assert (Path(report["audit_dir"]) / "patch_sib.diff").read_bytes() == \
        b"PATCH"
    assert (Path(report["audit_dir"]) / "untracked_sib.txt").read_text(
        encoding="utf-8") == ""


def _audit_from_report(report: dict) -> AuditTrail:
    # Rebuild a lightweight wrapper around the already-persisted session dir.
    wrapper = AuditTrail.__new__(AuditTrail)
    wrapper.dir = Path(report["audit_dir"])
    return wrapper


# --------------------------------------------------------------------------
# non-git backup path, review retry default, and duplicate target spelling
# --------------------------------------------------------------------------


def test_non_git_backup_root_stays_under_project_backup_dir(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    monkeypatch.setattr(orch_mod, "changed_files_since",
                        lambda *a, **k: [])
    calls = []

    def fake_backup(project_dir, backup_root, session_id):
        calls.append((Path(project_dir), Path(backup_root), session_id))
        return str(Path(backup_root) / f"{session_id}.tar.gz")

    monkeypatch.setattr(orch_mod, "make_file_backup", fake_backup)
    mission = _mission(
        verification=VerificationSpec(commands=[]),
        recovery=RecoverySpec(max_attempts=1))
    report = _orch(project, session_id="backuproot01").run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert calls == [
        (project, project / ".tether" / "backups", "backuproot01")]


def test_legacy_review_spec_without_retry_flag_fails_without_recovery(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    monkeypatch.setattr(
        Orchestrator, "_run_review_gate",
        lambda self, audit, mission, checkpoint, evidence=None: {
            "enabled": True, "adapter": "rev",
            "verdict": "request_changes", "reason": "bad change"})
    adapter = _Adapter()
    mission = _mission(
        verification=VerificationSpec(commands=[]),
        recovery=RecoverySpec(max_attempts=2)).model_copy(update={
            "review": SimpleNamespace(
                enabled=True, required=True, reviewers=None,
                consensus="all", context="excerpt",
                credibility_probe=None)})
    report = _orch(project, adapter=adapter, session_id="legacyrev01").run(
        mission)
    assert report["status"] == "failed"
    assert report["recovery_attempts"] == []
    assert "Review gate rejected the change: bad change" in \
        report["next_steps"]
    assert len(adapter.prompts) == 2


def test_drop_workspace_prefix_duplicates_relative_base_and_sibling_only(
        tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    main = tmp_path / "main"
    (main / "pkg").mkdir(parents=True)
    (main / "pkg" / "b.py").write_text("x", encoding="utf-8")
    (tmp_path / "only").mkdir()
    orch = _orch(Path("main"))
    assert orch._drop_workspace_prefix_duplicates(
        ["pkg/b.py", "repo/pkg/b.py"], ["../repo"]) == ["pkg/b.py"]
    assert orch._drop_workspace_prefix_duplicates(
        ["only"], ["../only"]) == ["only"]


# --------------------------------------------------------------------------
# review gate workspace fallback and sibling UTF-8 handling
# --------------------------------------------------------------------------


def test_review_gate_workspace_property_failure_and_invalid_utf8_sibling(
        tmp_path, monkeypatch):
    project = tmp_path / "main"
    project.mkdir()
    prompts = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        prompts.append(prompt)
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    orch = _orch(project)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")

    class _RaisingWorkspaceMission:
        goal = "GOAL"
        review = ReviewSpec(enabled=True)

        def __init__(self):
            self.calls = 0

        @property
        def workspace_repos(self):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("workspace probe failed")
            return []

    audit1 = _audit(project, "wsraising")
    info = orch._run_review_gate(
        audit1, _RaisingWorkspaceMission(), cp)
    assert info["verdict"] == "approve"
    assert prompts and "GOAL" in prompts[-1]

    audit2 = _audit(project, "utf8sib")
    (audit2.dir / "patch.diff").write_text("PRIMARY", encoding="utf-8")
    (audit2.dir / "patch_QED.diff").write_bytes(b"PATCH\xffEND")
    mission = _mission(
        goal="G2", review=ReviewSpec(enabled=True),
        workspace_repos=["../QED"])
    info2 = orch._run_review_gate(audit2, mission, cp)
    assert info2["verdict"] == "approve"
    assert "sibling patch: QED" in prompts[-1]
    assert "PATCH\ufffdEND" in prompts[-1]


# --------------------------------------------------------------------------
# auto-probe failure events, model pin gating, dry-run recovery
# --------------------------------------------------------------------------


def test_auto_probe_failure_paths_emit_failed_audit_events(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    spec = AutoProbesSpec(enabled=True)
    cp = CheckpointInfo(is_git_repo=False)

    broken = _Adapter(name="broken")
    broken.start_session = (
        lambda project_dir, session_id: (_ for _ in ()).throw(
            RuntimeError("spawn failed")))
    orch1 = _orch(project, session_id="probeS1", reviewer=broken)
    audit1 = _audit(project, "probeS1")
    specs1, info1 = orch1._synthesize_auto_probes(
        audit1, _mission(), cp, spec)
    assert specs1 == [] and info1["status"] == "failed"
    events1 = _events(audit1)
    assert events1[-1]["kind"] == "auto_probes"
    assert events1[-1]["status"] == "failed"
    assert events1[-1]["adapter"] == "broken"

    failed = _Adapter(
        lambda p, s, a: AgentState(status="failed", logs=""),
        name="badgen")
    orch2 = _orch(project, session_id="probeS2", reviewer=failed)
    audit2 = _audit(project, "probeS2")
    specs2, info2 = orch2._synthesize_auto_probes(
        audit2, _mission(), cp, spec)
    assert specs2 == []
    assert info2["reason"] == "synthesis send returned failed"
    events2 = _events(audit2)
    assert events2[-1]["kind"] == "auto_probes"
    assert events2[-1]["status"] == "failed"


def test_disabled_review_is_not_included_in_required_model_pin(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    primary = _Adapter(
        name="pinned", settings={"env": {"OPENCODE_MODEL": "expected/model"}})
    reviewer = _Adapter(
        name="rev", settings={"env": {"OPENCODE_MODEL": "other/model"}})

    class _LegacyReview:
        def __init__(self):
            self.calls = 0

        @property
        def enabled(self):
            self.calls += 1
            if self.calls == 1:
                raise AttributeError("legacy review has no enabled flag")
            return False

    mission = _mission(
        required_model="expected/model",
        verification=VerificationSpec(commands=[]),
        recovery=RecoverySpec(max_attempts=1)).model_copy(
            update={"review": _LegacyReview()})
    orch = _orch(project, adapter=primary, session_id="pincheck01",
                 reviewer=reviewer)
    report = orch.run(mission, dry_run=True)
    assert report["status"] == "success", report["next_steps"]
    checks = [e for e in _events(_audit_from_report(report))
              if e["kind"] == "model_pin_check"]
    assert checks[-1]["ok"] is True
    assert checks[-1]["actual_models"] == {
        "adapter:pinned": "expected/model"}


def test_dry_run_recovery_logs_marker_and_completed_state_reaches_success(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    calls = {"n": 0}

    def fake_verify(commands, target, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return [VerificationResult(
                command="vcmd", passed=False, exit_code=1, stderr="bad")]
        return [VerificationResult(
            command="vcmd", passed=True, exit_code=0)]

    monkeypatch.setattr(orch_mod, "run_verification", fake_verify)
    mission = _mission(
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=2))
    orch = _orch(project, session_id="dryrec0001")
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(mission, dry_run=True)
    assert report["status"] == "success", report["next_steps"]
    assert "[dry-run] would send repair prompt" in caplog.text
    assert len(report["recovery_attempts"]) == 1


# --------------------------------------------------------------------------
# recovery stale resets and reset warning message
# --------------------------------------------------------------------------


def _run_stale_recovery(tmp_path, monkeypatch, *, auto_fail,
                        trim_audit=False):
    label = "autofail" if auto_fail else "teethfail"
    project = tmp_path / label
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    if trim_audit:
        class _TrimVerificationAudit(AuditTrail):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                shutil.rmtree(self.dir / "verification")

        monkeypatch.setattr(orch_mod, "AuditTrail", _TrimVerificationAudit)
    monkeypatch.setattr(orch_mod, "changed_files_since",
                        lambda *a, **k: ["a.py"])
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda *a, **k: [VerificationResult(
            command="vcmd", passed=True, exit_code=0)])
    monkeypatch.setattr(
        orch_mod, "check_artifacts",
        lambda *a, **k: [ArtifactResult(
            pattern="a.txt", matched_files=["a.txt"], passed=True)])
    monkeypatch.setattr(
        orch_mod, "check_assertions",
        lambda *a, **k: [AssertionResult(
            path="a.txt", matched_files=["a.txt"], passed=True)])
    probes = []

    def fake_probes(specs, target, **kwargs):
        results = []
        for spec in specs:
            probes.append(spec.command)
            if auto_fail and spec.command == "apcmd":
                results.append(ProbeResult(
                    command=spec.command, passed=False,
                    detail="AUTO-STALE-MARKER"))
            else:
                results.append(ProbeResult(
                    command=spec.command, passed=True))
        return results

    monkeypatch.setattr(orch_mod, "run_probes", fake_probes)
    monkeypatch.setattr(
        orch_mod, "run_mutation_testing",
        lambda spec, targets, target, run_suite, timeout_seconds=600,
        collect_results=None, **kw: (
            collect_results.append(MutantResult(
                file="a.py", operator="flip_bool", site="1:0",
                status="survived")) if collect_results is not None else None
        ) or MutationSummary(total=1, survived=1, kill_rate=0.0))
    monkeypatch.setattr(
        orch_mod, "summarize_teeth",
        lambda summary, mutants, rate: (False, "TEETH-STALE-MARKER"))
    monkeypatch.setattr(
        Orchestrator, "_synthesize_auto_probes",
        lambda self, audit, mission, cp, spec: (
            [ProbeSpec(command="apcmd", contains="ok")],
            {"enabled": True, "adapter": "rev", "status": "synthesized",
             "count": 1, "probes": [
                 {"command": "apcmd", "contains": "ok",
                  "matches": None}]}))

    sent = {"n": 0}

    def handler(prompt, session, adapter):
        sent["n"] += 1
        if sent["n"] == 3:
            return AgentState(status="failed", logs="",
                              error="repair failed")
        return AgentState(status="completed", logs="ok")

    adapter = _Adapter(handler)
    mission = _mission(
        verification=VerificationSpec(
            commands=["vcmd"], artifacts=["a.txt"],
            assertions=[AssertionSpec(path="a.txt", contains="x")],
            probes=[ProbeSpec(command="pcmd", contains="ok")],
            auto_probes=AutoProbesSpec(
                enabled=True, max_mutants=1, min_teeth_rate=0.5)),
        recovery=RecoverySpec(max_attempts=2))
    orch = _orch(project, adapter=adapter, session_id=f"stale{label}1")
    report = orch.run(mission)
    return report, probes


def test_recovery_resets_stale_tier_results_and_teeth_output(
        tmp_path, monkeypatch):
    report, _ = _run_stale_recovery(tmp_path, monkeypatch, auto_fail=False)
    assert report["status"] == "failed"
    assert len(report["recovery_attempts"]) == 1
    assert [r.get("command") for r in report["verification_results"]] == [
        "vcmd"]
    assert all("TEETH-STALE-MARKER" not in s
               for s in report["next_steps"])
    assert "Verification failed after 2 attempts" in report["next_steps"][-1]


def test_recovery_resets_stale_auto_probe_results_and_output(
        tmp_path, monkeypatch):
    report, probes = _run_stale_recovery(tmp_path, monkeypatch, auto_fail=True)
    assert report["status"] == "failed"
    assert "pcmd" in probes and "apcmd" in probes
    assert [r.get("command") for r in report["verification_results"]] == [
        "vcmd"]
    assert all("AUTO-STALE-MARKER" not in s
               for s in report["next_steps"])
    assert "Verification failed after 2 attempts" in report["next_steps"][-1]


def test_teeth_detail_file_recreates_verification_directory(
        tmp_path, monkeypatch):
    report, _ = _run_stale_recovery(
        tmp_path, monkeypatch, auto_fail=False, trim_audit=True)
    teeth_file = Path(report["audit_dir"]) / "verification" / \
        "autoprobes-teeth.json"
    assert teeth_file.exists()
    saved = json.loads(teeth_file.read_text(encoding="utf-8"))
    assert saved == [MutantResult(
        file="a.py", operator="flip_bool", site="1:0",
        status="survived").model_dump()]


def test_recovery_reset_failure_with_empty_message_warns_exact_blank(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    _patch_checkpoint(monkeypatch, project)
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda *a, **k: [VerificationResult(
            command="vcmd", passed=False, exit_code=1, stderr="boom")])
    monkeypatch.setattr(
        orch_mod, "restore_from_backup", lambda *a, **k: (False, ""))
    mission = _mission(
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(
            max_attempts=2, strategy="reset_to_checkpoint"))
    orch = _orch(project, session_id="resetempty1")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["recovery_attempts"][0]["reset_error"] == ""
    reset_warnings = [
        r.getMessage() for r in caplog.records
        if "Recovery reset did not succeed" in r.getMessage()]
    assert reset_warnings == ["Recovery reset did not succeed: "]
