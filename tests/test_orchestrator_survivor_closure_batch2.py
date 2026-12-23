"""Behavioral survivor-closure tests, batch 2, for tether.orchestrator.

Every test drives public helpers or Orchestrator methods with deterministic
fakes and tmp_path, asserting observable reports, exceptions, prompts, audit
events, artifacts, and filesystem side effects.  No source/AST/mutant metadata
inspection is used.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import tether.orchestrator as orch_mod
from tether.adapters.base import AgentAdapter, SessionInfo
from tether.audit import AuditTrail, find_session_dir
from tether.manifest import snapshot_manifest
from tether.models import (
    AgentState,
    AssertionResult,
    AssertionSpec,
    AutoProbesSpec,
    BudgetSpec,
    CheckpointInfo,
    MissionContract,
    MutantResult,
    MutationSpec,
    MutationSummary,
    ProbeSpec,
    RecoverySpec,
    RetriesSpec,
    ReviewSpec,
    TetherConfig,
    VerificationResult,
    VerificationSpec,
)
from tether.verification import ProbeResult
from tether.orchestrator import (
    REVIEWER_CREDIBILITY_FAILURE,
    REVIEW_RETRY_GUIDANCE,
    Orchestrator,
    _BudgetExceededError,
    _CleanRoomError,
    _GitStateViolationError,
    _SandboxViolationError,
    _core_hooks_path,
    _hook_file_digests,
    _lock_age_seconds,
    _read_lock_payload,
    _release_writer_lock,
    _run_credibility_probe,
    _snapshot_hook_integrity,
    _submodule_shas,
    acquire_writer_lock,
    find_incomplete_sessions,
    fresh_lock_holder,
    writer_lock_path,
)

PASS_CMD = f"{sys.executable} -c 'pass'"
FAIL_CMD = f"{sys.executable} -c 'import sys; sys.exit(1)'"


def _mission(**kwargs) -> MissionContract:
    kwargs.setdefault("name", "m")
    kwargs.setdefault("goal", "g")
    if "verification" not in kwargs:
        kwargs["verification"] = VerificationSpec(commands=[PASS_CMD])
    return MissionContract(mission={}, **kwargs)


def _audit(project: Path, session_id: str = "sess12345678") -> AuditTrail:
    return AuditTrail(project, ".tether/sessions", "m", session_id)


def _orch(project: Path, *, config: TetherConfig | None = None,
          session_id: str = "sess12345678", reviewer=None) -> Orchestrator:
    return Orchestrator(
        _ScriptedAdapter(),
        config or TetherConfig(audit_dir=".tether/sessions"),
        project, session_id=session_id, reviewer=reviewer)


def _events(project: Path, report: dict) -> list[dict]:
    d = find_session_dir(project, ".tether/sessions", report["session_id"])
    assert d is not None
    return [json.loads(line) for line in
            (d / "events.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]

def _git_repo(project: Path, files: dict[str, str] | None = None) -> str:
    project.mkdir(parents=True, exist_ok=True)
    for args in (["git", "init", "-q"],
                 ["git", "config", "user.email", "t@example.com"],
                 ["git", "config", "user.name", "t"]):
        subprocess.run(args, cwd=project, check=True, capture_output=True)
    for rel, content in (files or {"f.txt": "original\n"}).items():
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=project, check=True,
                   capture_output=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=project,
                   check=True, capture_output=True)
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=project,
                          check=True, capture_output=True, text=True)
    return proc.stdout.strip()


def _git(project: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(project), *args], check=True,
                          capture_output=True, text=True)
    return proc.stdout.strip()


class _ScriptedAdapter(AgentAdapter):
    name = "scripted"
    verified = True

    def __init__(self, handler=None, *, available: bool = True,
                 settings: dict | None = None, name: str | None = None):
        super().__init__(settings or {})
        self.handler = handler
        self._available = available
        if name is not None:
            self.name = name
        self.sessions: list[SessionInfo] = []
        self.prompts: list[tuple[str, str]] = []
        self.cancelled: list[SessionInfo] = []
        self.started_with: list[tuple[str, str]] = []

    def is_available(self):
        return self._available, "" if self._available else "missing binary"

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        self.started_with.append((project_dir, session_id))
        info = SessionInfo(session_id=session_id, project_dir=project_dir)
        self.sessions.append(info)
        return info

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        self.prompts.append((session.session_id, prompt))
        if self.handler is not None:
            return self.handler(prompt, session, self)
        if session.session_id.endswith("-review"):
            return AgentState(status="completed",
                              logs="REVIEW: APPROVE\nlooks good")
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs="")
        if len(self.prompts) == 1:
            return AgentState(status="completed", logs="plan text")
        return AgentState(status="completed", logs="done")

    def cancel(self, session: SessionInfo) -> None:
        self.cancelled.append(session)


# --------------------------------------------------------------------------
# credibility probe, constants and exception payloads
# --------------------------------------------------------------------------


def test_credibility_probe_real_process_capture_utf8_and_clip_budget(tmp_path):
    script = (
        "import sys; sys.stdin.buffer.read(); "
        "sys.stdout.buffer.write(b'\\xff' + b'A' * 150 + b'B' * 150); "
        "sys.stderr.buffer.write(b'ERR'); sys.exit(0)"
    )
    command = f"{sys.executable} -c {script!r}"
    ok, detail = _run_credibility_probe(command, "response-body", tmp_path, 7)
    assert ok is True
    assert "\ufffd" in detail
    assert "truncated 104 characters; full output in audit" in detail
    assert detail.startswith("\ufffd" + "A" * 99)
    assert detail.endswith("ERR")
    assert len(detail) < 260

    bad_script = "import sys; sys.stderr.write('bad'); sys.exit(3)"
    ok2, detail2 = _run_credibility_probe(
        f"{sys.executable} -c {bad_script!r}", "r", tmp_path, 7)
    assert (ok2, detail2) == (False, "bad")


def test_exported_constant_literals_and_exception_messages():
    assert REVIEWER_CREDIBILITY_FAILURE == "reviewer credibility check failed"
    assert REVIEW_RETRY_GUIDANCE == (
        "The adversarial review gate rejected the change; address the "
        "reviewer's objections while keeping the mission goal."
    )
    violations = [{"path": "x", "rule": "forbidden_paths: x"}]
    with pytest.raises(_SandboxViolationError) as e1:
        raise _SandboxViolationError("sandbox broken", violations)
    assert str(e1.value) == "sandbox broken"
    assert e1.value.args == ("sandbox broken",)
    assert e1.value.violations == violations

    with pytest.raises(_GitStateViolationError) as e2:
        raise _GitStateViolationError("git broken", ["drift"])
    assert str(e2.value) == "git broken"
    assert e2.value.args == ("git broken",)
    assert e2.value.violations == ["drift"]

    breach = {"limit": "max_sends", "threshold": 1, "observed": 2}
    with pytest.raises(_BudgetExceededError) as e3:
        raise _BudgetExceededError("budget broken", breach)
    assert str(e3.value) == "budget broken"
    assert e3.value.args == ("budget broken",)
    assert e3.value.breach == breach

    with pytest.raises(_CleanRoomError) as e4:
        raise _CleanRoomError("cleanroom broken")
    assert str(e4.value) == "cleanroom broken"


# --------------------------------------------------------------------------
# lock primitives
# --------------------------------------------------------------------------


def test_lock_constants_default_staleness_mode_attempts_and_message(
        tmp_path, monkeypatch):
    assert orch_mod.WRITER_LOCK_STALE_SECONDS == 43200
    assert orch_mod._WRITER_LOCK_ATTEMPTS == 5

    monkeypatch.setattr(orch_mod, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(orch_mod.time, "time", lambda: 1000.0)
    lock = tmp_path / "lock"
    lock.write_text(json.dumps({"session_id": "s", "pid": 1,
                                "created_at": 1000.0 - 43200}),
                    encoding="utf-8")
    assert fresh_lock_holder(lock) == "s"
    lock.write_text(json.dumps({"session_id": "s", "pid": 1,
                                "created_at": 1000.0 - 43200.5}),
                    encoding="utf-8")
    assert fresh_lock_holder(lock) is None

    future = tmp_path / "future"
    future.write_text("x", encoding="utf-8")
    os.utime(future, (2000.0, 2000.0))
    assert _lock_age_seconds(future, {"created_at": None}) == 0.0

    project = tmp_path / "proj"
    old_umask = os.umask(0)
    try:
        ok, holder = acquire_writer_lock(project, "owner")
    finally:
        os.umask(old_umask)
    assert (ok, holder) == (True, None)
    lock_path = writer_lock_path(project)
    raw = lock_path.read_text(encoding="utf-8")
    assert raw.startswith("{") and raw.endswith("\n")
    assert json.loads(raw)["session_id"] == "owner"
    assert stat.S_IMODE(lock_path.stat().st_mode) == 0o644

    calls = {"n": 0}

    def fresh_none(path, stale_seconds=0):
        calls["n"] += 1
        return None

    def exists(path, flags, mode):
        raise FileExistsError("busy")

    monkeypatch.setattr(orch_mod, "fresh_lock_holder", fresh_none)
    monkeypatch.setattr(orch_mod.os, "open", exists)
    project2 = tmp_path / "proj2"
    lock2 = writer_lock_path(project2)
    lock2.parent.mkdir(parents=True)
    lock2.write_text("old", encoding="utf-8")
    ok, holder = acquire_writer_lock(project2, "contender")
    assert (ok, holder) == (False, f"unknown holder at {lock2}")
    assert calls["n"] == 6

    seq = iter([None, None, None, None, None, "late"])

    def fresh_late(path, stale_seconds=0):
        return next(seq)

    monkeypatch.setattr(orch_mod, "fresh_lock_holder", fresh_late)
    ok, holder = acquire_writer_lock(project2, "contender")
    assert (ok, holder) == (False, "late")

    def denied(path, flags, mode):
        raise PermissionError("denied")

    monkeypatch.setattr(orch_mod.os, "open", denied)
    with pytest.raises(RuntimeError) as excinfo:
        acquire_writer_lock(project2, "contender")
    assert str(excinfo.value) == (
        f"Cannot create writer lock at {lock2}: denied")


def test_read_lock_payload_pid_boundary_and_release_missing_quiet(
        tmp_path, caplog):
    lock = tmp_path / "lock"
    lock.write_text(json.dumps({"session_id": "s", "pid": 1,
                                "created_at": 5}), encoding="utf-8")
    assert _read_lock_payload(lock) == {
        "session_id": "s", "pid": 1, "created_at": 5}
    lock.write_text(json.dumps({"session_id": "s", "pid": 0,
                                "created_at": 5}), encoding="utf-8")
    assert _read_lock_payload(lock)["pid"] is None

    project = tmp_path / "proj"
    with caplog.at_level("WARNING", logger="tether"):
        _release_writer_lock(project, "s")
    assert "Failed to remove writer lock" not in caplog.text


def test_git_helper_argv_output_and_snapshot_integrity_files(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((list(argv), kwargs))
        if "config" in argv:
            return subprocess.CompletedProcess(
                argv, 0, " custom-hooks \n", "")
        return subprocess.CompletedProcess(argv, 0, " abc path\n", "")

    monkeypatch.setattr(orch_mod.subprocess, "run", fake_run)
    assert _core_hooks_path(project) == "custom-hooks"
    assert calls[0][0] == ["git", "-C", str(project), "config", "--get",
                           "core.hooksPath"]
    assert calls[0][1].get("capture_output") is True
    assert calls[0][1].get("text") is True
    assert _submodule_shas(project) == {"path": "abc"}
    assert calls[1][0] == ["git", "-C", str(project), "submodule", "status"]
    assert calls[1][1].get("capture_output") is True
    assert calls[1][1].get("text") is True

    gitdir = tmp_path / "snap"
    (gitdir / ".git" / "hooks").mkdir(parents=True)
    (gitdir / ".git" / "hooks" / "pre-commit").write_text(
        "hook", encoding="utf-8")
    (gitdir / ".git" / "info").mkdir()
    files = {
        ".git/config": "[core]\n",
        ".git/info/exclude": "ignore\n",
        ".git/info/sparse-checkout": "src/\n",
    }
    for rel, body in files.items():
        (gitdir / rel).write_text(body, encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "hk")
    monkeypatch.setattr(orch_mod, "_submodule_shas", lambda p: {"sub": "sha"})
    digests, hooks_path, extra, subs = _snapshot_hook_integrity(gitdir)
    assert digests == {
        "pre-commit": hashlib.sha256(b"hook").hexdigest()}
    assert hooks_path == "hk"
    assert subs == {"sub": "sha"}
    assert extra == {
        rel: hashlib.sha256(body.encode()).hexdigest()
        for rel, body in files.items()
    }


def test_hook_file_digests_rglob_error_returns_empty_dict(
        tmp_path, monkeypatch):
    hooks = tmp_path / "hooks"
    hooks.mkdir()
    monkeypatch.setattr(
        orch_mod.Path, "rglob",
        lambda self, pat: (_ for _ in ()).throw(OSError("unreadable")))
    assert _hook_file_digests(hooks) == {}


def test_incomplete_sessions_hyphen_suffix_and_blank_exclude(tmp_path):
    root = tmp_path / ".tether" / "sessions"
    root.mkdir(parents=True)
    for name, body in [
        ("done-abcdef12", '{"kind": "session_start"}\n'
                           '{"kind": "session_end"}\n'),
        ("current-abcdef12", '{"kind": "session_start"}\n'),
        ("plainabcdef12", '{"kind": "session_start"}\n'),
        ("endsmutated", '{"kind": "session_start"}\n'),
    ]:
        d = root / name
        d.mkdir()
        (d / "events.jsonl").write_text(body, encoding="utf-8")
    assert find_incomplete_sessions(
        tmp_path, ".tether/sessions", exclude_session_id="abcdef123456") == [
            "endsmutated", "plainabcdef12"]
    assert find_incomplete_sessions(tmp_path, ".tether/sessions") == [
        "current-abcdef12", "endsmutated", "plainabcdef12"]


def test_mission_summary_constraints_separator():
    orch = _orch(Path("."))
    mission = _mission(name="N", goal="G",
                       constraints=["first", "second"])
    assert orch.mission_summary(mission) == (
        "# Mission: N\nGoal: G\nConstraints:\n- first\n- second")


def test_persist_change_artifact_newline_separator_and_write_error_logs(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    before = snapshot_manifest(project)
    (project / "a.txt").write_text("new\n", encoding="utf-8")
    (project / "b.txt").write_text("new\n", encoding="utf-8")
    audit = _audit(project)
    orch = _orch(project)
    orch._persist_change_artifact(audit, CheckpointInfo(), before)
    assert (audit.dir / "manifest_diff.json").exists()

    audit_git = _audit(project, "gitcase1")
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")

    monkeypatch.setattr(
        orch_mod, "_git_patch_bytes", lambda p, base: b"diff --git x\n")
    monkeypatch.setattr(
        orch_mod, "_git_untracked_files",
        lambda p: ["first.txt", "second.txt"])
    orch._persist_change_artifact(audit_git, cp, None)
    assert (audit_git.dir / "untracked.txt").read_text(
        encoding="utf-8") == "first.txt\nsecond.txt\n"

    def boom_bytes(self, data):
        raise OSError("disk full")

    audit_err = _audit(project, "giterr01")
    monkeypatch.setattr(orch_mod.Path, "write_bytes", boom_bytes)
    with caplog.at_level("DEBUG", logger="tether"):
        orch._persist_change_artifact(audit_err, cp, None)
    assert "Change capture failed: disk full" in caplog.text

    audit_err2 = _audit(project, "ngerr01")
    monkeypatch.undo()
    monkeypatch.setattr(
        orch_mod, "snapshot_manifest",
        lambda p: (_ for _ in ()).throw(OSError("snap broke")))
    caplog.clear()
    with caplog.at_level("DEBUG", logger="tether"):
        orch._persist_change_artifact(audit_err2, CheckpointInfo(), before)
    assert "Change capture failed: snap broke" in caplog.text


def test_git_state_violations_exact_messages_and_slices(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project, session_id="sess")
    expected = "a" * 40
    cp = CheckpointInfo(is_git_repo=True, original_head=expected)
    moved = "b" * 40
    ref = f"{orch_mod.REF_PREFIX}/sess"

    monkeypatch.setattr(orch_mod, "head_sha", lambda p: moved)
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 0, moved, ""))
    assert orch._git_state_violations(cp) == [
        "project HEAD drifted from the checkpointed commit "
        f"(expected {expected[:12]}, found {moved[:12]}): history was "
        "rewritten during the session",
        f"session checkpoint ref {ref} moved off the checkpointed commit "
        f"(expected {expected[:12]}, found {moved[:12]})",
    ]

    monkeypatch.setattr(orch_mod, "head_sha", lambda p: expected)
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", ""))
    assert orch._git_state_violations(cp) == [
        f"session checkpoint ref {ref} no longer resolves to the "
        f"checkpointed commit (deleted or rewritten); expected "
        f"{expected[:12]}",
    ]

    monkeypatch.setattr(
        orch_mod, "head_sha",
        lambda p: (_ for _ in ()).throw(OSError("no git")))
    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(
            argv, 0, expected, ""))
    assert orch._git_state_violations(cp) == [
        "project HEAD drifted from the checkpointed commit "
        f"(expected {expected[:12]}, found <unresolvable>): history was "
        "rewritten during the session",
    ]


def test_hook_integrity_exact_messages_clean_drift_and_default_label(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    hooks = project / ".git" / "hooks"
    hooks.mkdir(parents=True)
    (hooks / "gone.sh").write_text("gone", encoding="utf-8")
    (hooks / "keep.sh").write_text("keep", encoding="utf-8")
    (project / ".git" / "info").mkdir()
    (project / ".git" / "config").write_text("c1\n", encoding="utf-8")
    (project / ".git" / "info" / "exclude").write_text("ex1\n",
                                                       encoding="utf-8")
    (project / ".git" / "info" / "sparse-checkout").write_text(
        "sp1\n", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: None)
    monkeypatch.setattr(orch_mod, "_submodule_shas", lambda p: {"sub": "s1"})
    baseline = _snapshot_hook_integrity(project)
    orch = _orch(project, session_id="sess")
    assert orch._hook_integrity_violations(baseline) == []

    (hooks / "keep.sh").write_text("changed", encoding="utf-8")
    (hooks / "gone.sh").unlink()
    (hooks / "new.sh").write_text("new", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "moved-hooks")
    (project / ".git" / "config").write_text("c2\n", encoding="utf-8")
    (project / ".git" / "info" / "exclude").write_text("ex2\n",
                                                       encoding="utf-8")
    (project / ".git" / "info" / "sparse-checkout").write_text(
        "sp2\n", encoding="utf-8")
    monkeypatch.setattr(orch_mod, "_submodule_shas", lambda p: {"sub": "s2"})
    violations = orch._hook_integrity_violations(baseline)
    assert violations == [
        "existing git hook deleted during the session: .git/hooks/gone.sh "
        "was present at mission start",
        "existing git hook modified during the session: .git/hooks/keep.sh "
        "content differs from the mission-start baseline",
        "new git hook planted during the session: .git/hooks/new.sh did "
        "not exist at mission start",
        "git hooks redirect detected: core.hooksPath was unset at mission "
        "start and is now set to 'moved-hooks'",
        "git metadata drift: .git/config changed during session",
        "git metadata drift: .git/info/exclude changed during session",
        "git metadata drift: .git/info/sparse-checkout changed during session",
        "submodule pointer drift: sub changed during session",
    ]
    prefixed = orch._hook_integrity_violations(baseline, label="sib")
    assert all(v.startswith("sib: ") for v in prefixed)
    assert prefixed[0] == "sib: " + violations[0]

    monkeypatch.setattr(orch_mod, "_core_hooks_path", lambda p: "other-hooks")
    base_with_path = (baseline[0], "old-hooks", baseline[2], baseline[3])
    moved = orch._hook_integrity_violations(base_with_path, repo=project)
    assert "git hooks redirect detected: core.hooksPath moved from " \
        "'old-hooks' at mission start to 'other-hooks'" in moved


def test_snapshot_sibling_baseline_backslash_and_dot_segments(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    sib = tmp_path / "sib"
    sib.mkdir()
    orch = _orch(main)
    seen = []

    def fake_run(argv, **kwargs):
        seen.append(list(argv))
        return subprocess.CompletedProcess(argv, 0, "deadbeef\n", "")

    monkeypatch.setattr(orch_mod.subprocess, "run", fake_run)
    mission = _mission(verification=VerificationSpec(
        clean_room_copy=["..\\sib", ".././sib"]))
    assert orch._snapshot_sibling_baseline(mission) == {
        "..\\sib": "deadbeef", ".././sib": "deadbeef"}
    assert len(seen) == 2


def test_sibling_state_violations_exact_messages_and_unresolvable(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    orch = _orch(main)
    expected = "1" * 40
    moved = "2" * 40

    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 0, moved, ""))
    assert orch._sibling_state_violations({"../sib": expected}) == [
        "sibling ../sib HEAD drifted from the checkpointed commit "
        f"(expected {expected[:12]}, found {moved[:12]})"]

    monkeypatch.setattr(
        orch_mod.subprocess, "run",
        lambda argv, **kw: subprocess.CompletedProcess(argv, 1, "", ""))
    assert orch._sibling_state_violations({"../sib": expected}) == [
        "sibling ../sib HEAD drifted from the checkpointed commit "
        f"(expected {expected[:12]}, found <unresolvable>)"]


# --------------------------------------------------------------------------
# gate/capture workspace, sandbox, git guard, mutation helpers
# --------------------------------------------------------------------------


def test_gate_capture_workspace_heads_errors_patches_and_sandbox_messages(
        tmp_path, monkeypatch):
    import tether.git_safety as git_safety
    main, sib1, sib2 = (tmp_path / n for n in ("main", "sib1", "sib2"))
    for d in (main, sib1, sib2):
        d.mkdir()
    mission = _mission(workspace_repos=["../sib1", "../sib2"])
    cp = SimpleNamespace(
        is_git_repo=True, original_head="base",
        workspace_heads={str(sib1.resolve()): "b1",
                         str(sib2.resolve()): "b2"})
    orch = _orch(main)
    monkeypatch.setattr(git_safety, "resolve_workspace_repos",
                        lambda *a, **k: [sib1, sib2])

    def changed_by_repo(project, base):
        if project == main:
            return ["z.py", "a.py"]
        if project == sib1:
            return ["one.py"]
        return ["two.py"]

    monkeypatch.setattr(orch_mod, "changed_files_since", changed_by_repo)
    monkeypatch.setattr(
        orch_mod, "_git_patch_bytes",
        lambda p, base: f"PATCH:{p.name}:{base}".encode())
    monkeypatch.setattr(
        orch_mod, "_git_untracked_files",
        lambda p: [f"{p.name}-1.txt", f"{p.name}-2.txt"])
    audit = _audit(main)
    changed = orch._gate_and_capture(audit, mission, cp, None, dry_run=False)
    assert changed == ["a.py", "sib1/one.py", "sib2/two.py", "z.py"]
    assert (audit.dir / "patch.diff").read_bytes() == b"PATCH:main:base"
    assert (audit.dir / "patch_sib1.diff").read_bytes() == b"PATCH:sib1:b1"
    assert (audit.dir / "patch_sib2.diff").read_bytes() == b"PATCH:sib2:b2"
    assert (audit.dir / "untracked.txt").read_text(
        encoding="utf-8") == "main-1.txt\nmain-2.txt\n"
    assert (audit.dir / "untracked_sib1.txt").read_text(
        encoding="utf-8") == "sib1-1.txt\nsib1-2.txt\n"
    assert (audit.dir / "untracked_sib2.txt").read_text(
        encoding="utf-8") == "sib2-1.txt\nsib2-2.txt\n"

    # Workspace commit-base semantics: a committed sibling change counts.
    def committed_diff(project, base):
        if project == main:
            return []
        if project == sib1:
            return ["committed.py"]
        return []

    monkeypatch.setattr(orch_mod, "changed_files_since", committed_diff)
    monkeypatch.setattr(git_safety, "resolve_workspace_repos",
                        lambda *a, **k: [sib1, sib2])
    audit_committed = _audit(main, "committed01")
    assert orch._gate_and_capture(
        audit_committed, mission, cp, None, dry_run=False) == [
            "sib1/committed.py"]

    # An error in one workspace repo must not leak the previous repo's files.
    def blow_up_second(project, base):
        if project == main:
            return ["m.py"]
        if project == sib1:
            return ["a.py"]
        raise RuntimeError("bad repo")

    monkeypatch.setattr(orch_mod, "changed_files_since", blow_up_second)
    audit_err = _audit(main, "wserr00001")
    assert orch._gate_and_capture(
        audit_err, mission, cp, None, dry_run=False) == [
            "m.py", "sib1/a.py"]

    # Two sandbox violations use the exact "; " separator in the error.
    monkeypatch.setattr(orch_mod, "changed_files_since",
                        lambda project, base: ["bad1.txt", "bad2.txt"])
    monkeypatch.setattr(git_safety, "resolve_workspace_repos",
                        lambda *a, **k: [])
    audit_sb = _audit(main, "sandbox001")
    sandbox_mission = _mission(forbidden_paths=["bad1.txt", "bad2.txt"])
    with pytest.raises(_SandboxViolationError) as excinfo:
        orch._gate_and_capture(
            audit_sb, sandbox_mission, cp, None, dry_run=False)
    assert str(excinfo.value) == (
        "write sandbox violated: bad1.txt is forbidden by contract "
        "(matches forbidden_paths glob 'bad1.txt'); bad2.txt is forbidden "
        "by contract (matches forbidden_paths glob 'bad2.txt')")
    assert excinfo.value.violations == [
        {"path": "bad1.txt", "rule": "forbidden_paths: bad1.txt"},
        {"path": "bad2.txt", "rule": "forbidden_paths: bad2.txt"},
    ]

    # Git-state guard message joins all drifts with the exact separator.
    monkeypatch.setattr(Orchestrator, "_git_state_violations",
                        lambda self, checkpoint: ["d1"])
    monkeypatch.setattr(Orchestrator, "_hook_integrity_violations",
                        lambda self, baseline, repo=None, label="": ["d2"])
    monkeypatch.setattr(Orchestrator, "_sibling_state_violations",
                        lambda self, baseline: [])
    audit_git = _audit(main, "gitguard01")
    with pytest.raises(_GitStateViolationError) as gexcinfo:
        orch._gate_and_capture(
            audit_git, _mission(git_state_guard=True), cp, None,
            dry_run=False)
    assert str(gexcinfo.value) == "git state violated: d1; d2"


def test_drop_workspace_duplicates_two_segments_logs_and_target_warning(
        tmp_path, caplog, monkeypatch):
    main = tmp_path / "main"
    (main / "pkg").mkdir(parents=True)
    (main / "pkg" / "b.py").write_text("x", encoding="utf-8")
    sib = tmp_path / "sib"
    (sib / "pkg").mkdir(parents=True)
    (sib / "only.py").write_text("x", encoding="utf-8")
    orch = _orch(main)
    targets = ["pkg/b.py", "sib/pkg/b.py", "sib/only.py"]
    with caplog.at_level("DEBUG", logger="tether"):
        out = orch._drop_workspace_prefix_duplicates(
            targets, ["../sib"])
    assert out == ["pkg/b.py", "../sib/only.py"]
    assert "mutation: dropping sibling-prefixed duplicate" in caplog.text
    assert "mutation: respelling sibling-only target" in caplog.text

    caplog.clear()
    mission = _mission()
    with caplog.at_level("WARNING", logger="tether"):
        assert orch._mutation_targets(mission, ["pkg/b.py"]) == ["pkg/b.py"]
    assert "mutation targets fall back to baseline_targets" not in caplog.text


def test_run_mutation_check_failure_tuples_json_indent_and_debug_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project)
    mission = _mission(verification=VerificationSpec(
        commands=["vcmd"],
        assertions=[AssertionSpec(path="x.py")],
        probes=[ProbeSpec(command="pcmd")],
    ))
    spec = MutationSpec(enabled=True)
    mutant = MutantResult(file="calc.py", operator="flip_bool",
                          site="1:0", status="survived")

    def run_case(verify, assertions, probes, audit, *, write_fail=False):
        captured = {}

        def fake_mut(spec_arg, targets, target, run_suite,
                     timeout_seconds=600, collect_results=None, **kwargs):
            captured["suite"] = run_suite()
            if collect_results is not None:
                collect_results.append(mutant)
            return MutationSummary(total=1, survived=1)

        monkeypatch.setattr(orch_mod, "run_mutation_testing", fake_mut)
        monkeypatch.setattr(orch_mod, "run_verification", verify)
        monkeypatch.setattr(orch_mod, "check_assertions", assertions)
        monkeypatch.setattr(orch_mod, "run_probes", probes)
        if write_fail:
            monkeypatch.setattr(
                orch_mod.Path, "write_text",
                lambda self, *a, **k: (_ for _ in ()).throw(
                    OSError("mutation disk")))
        summary, mutants = orch._run_mutation_check(
            audit, mission, spec, ["notes.txt"], 5)
        return captured["suite"], summary, mutants

    def verify_fail(commands, target, **kw):
        return [VerificationResult(command="vcmd", passed=False,
                                   exit_code=1, stderr="boom")]

    def never_assert(specs, target):
        raise AssertionError("assertions should not run")

    def never_probe(specs, target, **kw):
        raise AssertionError("probes should not run")

    audit1 = _audit(project, "mutfail001")
    suite, summary, _ = run_case(
        verify_fail, never_assert, never_probe, audit1)
    assert suite[0] is False and "boom" in suite[1]
    assert summary.target_source == "none"
    events1 = [json.loads(line) for line in
               (audit1.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    event1 = [e for e in events1 if e["kind"] == "mutation"][-1]
    assert event1["target_source"] == "none"
    assert "" not in event1
    saved1 = (audit1.dir / "verification" / "mutation.json").read_text(
        encoding="utf-8")
    assert saved1 == json.dumps([mutant.model_dump()], indent=2, default=str)

    def verify_ok(commands, target, **kw):
        return [VerificationResult(command="vcmd", passed=True,
                                   exit_code=0)]

    def assert_fail(specs, target):
        return [AssertionResult(path="x.py", passed=False, detail="nope")]

    audit2 = _audit(project, "mutfail002")
    suite2, _, _ = run_case(
        verify_ok, assert_fail, never_probe, audit2)
    assert suite2[0] is False and "nope" in suite2[1]

    def assert_ok(specs, target):
        return [AssertionResult(path="x.py", passed=True)]

    def probe_fail(specs, target, **kw):
        return [ProbeResult(command="pcmd", passed=False,
                            detail="missing")]

    audit3 = _audit(project, "mutfail003")
    suite3, _, _ = run_case(
        verify_ok, assert_ok, probe_fail, audit3)
    assert suite3[0] is False and "missing" in suite3[1]

    audit4 = _audit(project, "mutfail004")
    monkeypatch.undo()
    monkeypatch.setattr(orch_mod, "run_mutation_testing",
                        lambda *a, **k: MutationSummary(total=0))
    def probe_ok(specs, target, **kw):
        return [ProbeResult(command="pcmd", passed=True)]

    caplog.clear()
    with caplog.at_level("DEBUG", logger="tether"):
        suite4, summary4, _ = run_case(
            verify_ok, assert_ok, probe_ok, audit4, write_fail=True)
    assert suite4 == (True, "")
    assert summary4.target_source == "none"
    assert "Mutation detail capture failed: mutation disk" in caplog.text


# --------------------------------------------------------------------------
# auto-probe synthesis, reviewer consultation, review gate prompts
# --------------------------------------------------------------------------


def _review_excerpt(prompt: str) -> str:
    prefix = "Captured change (patch.diff):\n"
    start = prompt.index(prefix) + len(prefix)
    end = prompt.index("\n\nWhen no change was captured", start)
    return prompt[start:end]


def test_synthesize_auto_probes_artifacts_prompt_failures_and_events(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    reviewer = _ScriptedAdapter(name="rev")

    def handler(prompt, session, adapter):
        return AgentState(status="completed", logs="YAML")

    reviewer.handler = handler
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=reviewer)
    captured = {}

    def fake_build(goal, artifact_name, excerpt, max_probes=6):
        captured.update(goal=goal, artifact=artifact_name,
                        excerpt=excerpt, max_probes=max_probes)
        return "SYNTH-PROMPT"

    monkeypatch.setattr(orch_mod, "build_synthesis_prompt", fake_build)
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [])
    mission = _mission(goal="GOAL-X")
    audit = _audit(project, "autoghA1")
    (audit.dir / "patch.diff").write_bytes(b"DIFF\xff")
    (audit.dir / "untracked.txt").write_bytes(b"UNTRACKED\xff")
    specs, info = orch._synthesize_auto_probes(
        audit, mission, CheckpointInfo(is_git_repo=True),
        AutoProbesSpec(enabled=True, max_probes=3))
    assert specs == []
    assert captured == {
        "goal": "GOAL-X", "artifact": "patch.diff",
        "excerpt": "--- patch.diff ---\nDIFF\ufffd\n\n"
                   "--- untracked.txt ---\nUNTRACKED\ufffd",
        "max_probes": 3,
    }
    assert info == {"enabled": True, "adapter": "rev",
                    "status": "synthesized", "count": 0, "probes": []}

    audit_missing = _audit(project, "autoghB2")
    captured.clear()
    specs2, _ = orch._synthesize_auto_probes(
        audit_missing, mission, CheckpointInfo(is_git_repo=True),
        AutoProbesSpec(enabled=True))
    assert specs2 == [] and captured["excerpt"] == ""

    # Unresolvable named generator logs a warning and records a failed event.
    monkeypatch.undo()

    def bad_resolve(*args, **kwargs):
        raise ValueError("unknown adapter")

    monkeypatch.setattr(orch_mod, "resolve_adapter", bad_resolve)
    caplog.clear()
    audit_resolve = _audit(project, "autofailA")
    with caplog.at_level("WARNING", logger="tether"):
        specs3, info3 = orch._synthesize_auto_probes(
            audit_resolve, mission, CheckpointInfo(is_git_repo=False),
            AutoProbesSpec(enabled=True, adapter="nope"))
    assert specs3 == [] and info3["status"] == "failed"
    assert "Probe generator 'nope' cannot be resolved:" in caplog.text
    events3 = [json.loads(line) for line in
               (audit_resolve.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert events3[-1]["kind"] == "auto_probes"
    assert events3[-1]["status"] == "failed"

    # Interaction failure logs and records failed status.
    broken = _ScriptedAdapter(name="rev")

    def no_start(project_dir, session_id):
        raise RuntimeError("spawn failed")

    broken.start_session = no_start
    orchid = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=broken)
    caplog.clear()
    audit_send = _audit(project, "autofailB")
    with caplog.at_level("WARNING", logger="tether"):
        specs4, info4 = orchid._synthesize_auto_probes(
            audit_send, mission, CheckpointInfo(is_git_repo=False),
            AutoProbesSpec(enabled=True))
    assert specs4 == [] and info4["status"] == "failed"
    assert "Probe-synthesis interaction failed (rev)" in caplog.text
    events4 = [json.loads(line) for line in
               (audit_send.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert events4[-1]["kind"] == "auto_probes"
    assert events4[-1]["status"] == "failed"

    # Malformed YAML output records a failed event too.
    malformed = _ScriptedAdapter(name="rev")
    malformed.handler = lambda p, s, a: AgentState(
        status="completed", logs="not valid yaml")
    orchbad = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sess",
        reviewer=malformed)
    audit_bad = _audit(project, "autofailC")
    specs5, info5 = orchbad._synthesize_auto_probes(
        audit_bad, mission, CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True))
    assert specs5 == [] and "probe synthesis failed" in info5["reason"]
    events5 = [json.loads(line) for line in
               (audit_bad.dir / "events.jsonl").read_text(
                   encoding="utf-8").splitlines()]
    assert events5[-1]["kind"] == "auto_probes"
    assert events5[-1]["status"] == "failed"


def test_consult_reviewer_logs_and_credibility_reason_literal(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project, session_id="sess")
    audit = _audit(project)
    raising = _ScriptedAdapter(
        lambda p, s, a: (_ for _ in ()).throw(RuntimeError("agent boom")),
        name="raising")
    with caplog.at_level("WARNING", logger="tether"):
        outcome, _ = orch._consult_reviewer(
            audit, ReviewSpec(enabled=True), raising, "review", "P")
    assert outcome["verdict"] == "request_changes"
    assert "Reviewer interaction failed (raising)" in caplog.text

    monkeypatch.setattr(orch_mod, "_run_credibility_probe",
                        lambda *a, **k: (False, "bad signature"))
    caller = _ScriptedAdapter(
        lambda p, s, a: AgentState(
            status="completed", logs="REVIEW: APPROVE\nfine"),
        name="caller")
    outcome2, _ = orch._consult_reviewer(
        audit, ReviewSpec(enabled=True, credibility_probe="checker"),
        caller, "review", "P")
    assert outcome2["reason"] == "reviewer credibility check failed"


def test_review_evidence_wrapper_returns_formatted_summary():
    results = [
        VerificationResult(command="ok", passed=True, exit_code=0,
                           stdout="ALL GOOD"),
        VerificationResult(command="bad", passed=False, exit_code=2,
                           stderr="ERR-TEXT"),
    ]
    text = Orchestrator._review_evidence(results, None, ["a.py"])
    assert isinstance(text, str)
    assert text.startswith("- commands: 1/2 passed")
    assert "  - [PASS exit=0] ok" in text
    assert "  - [FAIL exit=2] bad" in text
    assert "- changed files (1): a.py" in text


def test_review_gate_prompt_exact_base_full_context_and_scope(
        tmp_path, monkeypatch):
    project = tmp_path / "tether"
    project.mkdir()
    reviewer = _ScriptedAdapter(name="rev-x")
    orch = _orch(project, reviewer=reviewer)
    calls = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        calls.append(prompt)
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    audit = _audit(project, "reviewbase")
    (audit.dir / "patch.diff").write_bytes(b"DIFF\xff")
    orch._run_review_gate(
        audit, _mission(goal="GOAL", review=ReviewSpec(enabled=True)), cp)
    expected = (
        "You are acting as an adversarial code reviewer. Judge whether "
        "the captured change below actually accomplishes the mission "
        "goal. Verification passing is NOT proof of correctness.\n\n"
        "Mission goal:\nGOAL\n\n"
        "Captured change (patch.diff):\nDIFF\ufffd\n\n"
        "When no change was captured, judge whether the verification "
        "evidence above actually exercises the mission goal; approve "
        "only if named gates ran green with substantive evidence "
        "(passing commands, proofs, measured kill rates). A vacuous "
        "run with no evidence must be rejected.\n"
        "Review the change above as an adversarial reviewer and answer "
        "with exactly one verdict line — 'REVIEW: APPROVE' or "
        "'REVIEW: REQUEST_CHANGES' — followed by one line of reasoning."
    )
    assert calls[-1] == expected

    audit_full = _audit(project, "reviewfull")
    (audit_full.dir / "patch.diff").write_text("DIFF", encoding="utf-8")
    mission_full = _mission(
        goal="G2",
        review=ReviewSpec(enabled=True, context="full"))
    orch._run_review_gate(audit_full, mission_full, cp, evidence="EV")
    prompt_full = calls[-1]
    assert ("Verification evidence (what actually ran in isolation):\n"
            "EV\n\nWhen no change was captured") in prompt_full
    assert ("Cite specific hunks or lines from the captured change when "
            "raising concerns.\nReview the change above") in prompt_full
    assert prompt_full.index("Mission goal:\nG2\n\nCaptured change") < \
        prompt_full.index("Verification evidence") < \
        prompt_full.index("Cite specific hunks")

    audit_ws = _audit(project, "reviewscope")
    (audit_ws.dir / "patch.diff").write_text("P", encoding="utf-8")
    mission_ws = _mission(
        goal="G3",
        review=ReviewSpec(enabled=True),
        workspace_repos=["../QED", ".", "../VeriTrial"])
    orch._run_review_gate(audit_ws, mission_ws, cp)
    prompt_ws = calls[-1]
    scope = (
        f"You are running with cwd = the project root ({project}). "
        "The mission's sibling repositories are in scope and reachable "
        "as RELATIVE paths: ../QED, ../VeriTrial.\n"
        "- Inspect them with SHELL commands spelled relatively: "
        "`git -C ../QED log`, `ls ../VeriTrial`, "
        "`grep -n ... ../QED/path/to/file.lean`.\n"
        "- Do NOT `cd` to a parent directory, and do NOT read a "
        "sibling with the file-reading tool by absolute path: both "
        "are refused by the agent runtime, and a refusal costs you "
        "the verdict entirely.\n"
        "- The captured change and the verification evidence below "
        "are authoritative and are usually sufficient. If they "
        "already settle the mission goal, answer from them.\n\n"
    )
    expected_scope_prompt = (
        "You are acting as an adversarial code reviewer. Judge whether "
        "the captured change below actually accomplishes the mission "
        "goal. Verification passing is NOT proof of correctness.\n\n"
        "Mission goal:\nG3\n\n" + scope +
        "Captured change (patch.diff):\nP\n\n"
    )
    assert prompt_ws.startswith(expected_scope_prompt)


def test_review_gate_primary_untracked_budget_missing_and_utf8(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project, reviewer=_ScriptedAdapter(name="rev"))
    calls = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        calls.append(prompt)
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    budget = 2048
    header_a = "\n--- untracked: a.txt ---\n"
    header_b = "\n--- untracked: b.txt ---\n"
    header_c = "\n--- untracked: c.txt ---\n"
    content_a = "A" * (600 - len(header_a))
    content_b = "B" * (600 - len(header_b))
    content_c = "\ufffd" + "C" * 1000
    (project / "a.txt").write_text(content_a, encoding="utf-8")
    (project / "b.txt").write_text(content_b, encoding="utf-8")
    (project / "c.txt").write_bytes(b"\xff" + b"C" * 1000)
    audit = _audit(project, "reviewbud1")
    (audit.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    (audit.dir / "untracked.txt").write_text(
        " a.txt \nmissing.txt\nb.txt\nc.txt\n", encoding="utf-8")
    orch._run_review_gate(
        audit, _mission(review=ReviewSpec(enabled=True)), cp)
    chunks = [
        header_a + content_a,
        header_b + content_b,
        (header_c + content_c)[:budget - 1200],
    ]
    expected = ("BASE\n" + "\n".join(chunks)).strip()
    assert _review_excerpt(calls[-1]) == expected
    assert "missing.txt" not in _review_excerpt(calls[-1])
    assert "C" * 900 not in _review_excerpt(calls[-1])

    # Missing untracked.txt must not treat a file literally named "mutated"
    # as the list body.
    (project / "mutated").write_text("DECOY-CONTENT", encoding="utf-8")
    audit2 = _audit(project, "reviewmiss")
    (audit2.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    orch._run_review_gate(
        audit2, _mission(review=ReviewSpec(enabled=True)), cp)
    assert _review_excerpt(calls[-1]) == "BASE"
    assert "mutated" not in calls[-1]

    # Invalid UTF-8 in untracked.txt is decoded with replacement and the
    # replacement-named file is embedded.
    (project / "\ufffd").write_text("WEIRD-UNTRACKED", encoding="utf-8")
    audit3 = _audit(project, "reviewutf")
    (audit3.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    (audit3.dir / "untracked.txt").write_bytes(b"\xff\n")
    orch._run_review_gate(
        audit3, _mission(review=ReviewSpec(enabled=True)), cp)
    chunk_weird = "\n--- untracked: \ufffd ---\nWEIRD-UNTRACKED"
    assert _review_excerpt(calls[-1]) == (
        "BASE\n" + chunk_weird).strip()


def test_review_gate_sibling_untracked_security_labels_and_utf8(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    s1 = tmp_path / "S1"
    s2 = tmp_path / "S2"
    (s1 / "sub").mkdir(parents=True)
    (s1 / ".git").mkdir()
    (s1 / ".tether").mkdir()
    (s2).mkdir()
    (s1 / "f1.txt").write_text("ONE", encoding="utf-8")
    (s1 / "sub" / "f2.txt").write_bytes(b"\xffTWO")
    (s1 / "f.txt").write_text("DOTDOT-LEAK", encoding="utf-8")
    (s1 / ".git" / "config").write_text("GIT-LEAK", encoding="utf-8")
    (s1 / ".tether" / "secret.txt").write_text(
        "TETHER-LEAK", encoding="utf-8")
    (s1 / "\ufffdname.txt").write_text("LISTREPLACE", encoding="utf-8")
    (s2 / "f3.txt").write_text("THREE", encoding="utf-8")
    orch = _orch(main, reviewer=_ScriptedAdapter(name="rev"))
    calls = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        calls.append(prompt)
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    audit = _audit(main, "sibsec001")
    (audit.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    (audit.dir / "untracked_S1.txt").write_bytes(
        b" f1.txt \nsub\\f2.txt\nsub/../f.txt\n"
        b".git/config\n.tether/secret.txt\nmissing.txt\n\xffname.txt\n")
    (audit.dir / "untracked_S2.txt").write_text("f3.txt\n",
                                                encoding="utf-8")
    mission = _mission(review=ReviewSpec(enabled=True),
                       workspace_repos=["../S1", "../S2"])
    orch._run_review_gate(audit, mission, cp)
    excerpt = _review_excerpt(calls[-1])
    chunks = [
        "\n--- sibling untracked: S1/f1.txt ---\nONE",
        "\n--- sibling untracked: S1/sub/f2.txt ---\n\ufffdTWO",
        "\n--- sibling untracked: S1/\ufffdname.txt ---\nLISTREPLACE",
        "\n--- sibling untracked: S2/f3.txt ---\nTHREE",
    ]
    assert excerpt == ("BASE\n" + "\n".join(chunks)).strip()
    for secret in ("DOTDOT-LEAK", "GIT-LEAK", "TETHER-LEAK", "missing.txt"):
        assert secret not in excerpt


def test_review_gate_sibling_patch_and_untracked_budgets(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    main.mkdir()
    for name in ("P1", "P2", "P3"):
        (tmp_path / name).mkdir()
    u = tmp_path / "U"
    u.mkdir()
    orch = _orch(main, reviewer=_ScriptedAdapter(name="rev"))
    calls = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        calls.append(prompt)
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    budget = 2048
    audit = _audit(main, "sibpatch01")
    (audit.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    p1_header = "\n--- sibling patch: P1 ---\n"
    p2_header = "\n--- sibling patch: P2 ---\n"
    p3_header = "\n--- sibling patch: P3 ---\n"
    p1 = p1_header + "P" * (700 - len(p1_header))
    p2 = p2_header + "Q" * (700 - len(p2_header))
    p3_full = p3_header + "R" * 1000
    for name, body in (("P1", "P" * (700 - len(p1_header))),
                       ("P2", "Q" * (700 - len(p2_header))),
                       ("P3", "R" * 1000)):
        (audit.dir / f"patch_{name}.diff").write_text(body, encoding="utf-8")
    mission = _mission(review=ReviewSpec(enabled=True),
                       workspace_repos=["../P1", "../P2", "../P3"])
    orch._run_review_gate(audit, mission, cp)
    expected = ("BASE\n" + "\n".join(
        [p1, p2, p3_full[:budget - 1400]])).strip()
    assert _review_excerpt(calls[-1]) == expected

    audit2 = _audit(main, "sibutbud1")
    (audit2.dir / "patch.diff").write_text("BASE", encoding="utf-8")
    (audit2.dir / "untracked_U.txt").write_text(
        "u1.txt\nu2.txt\nu3.txt\n", encoding="utf-8")
    headers = [f"\n--- sibling untracked: U/u{i}.txt ---\n"
               for i in (1, 2, 3)]
    u1 = headers[0] + "1" * (600 - len(headers[0]))
    u2 = headers[1] + "2" * (600 - len(headers[1]))
    u3_full = headers[2] + "3" * 1000
    (u / "u1.txt").write_text(u1[len(headers[0]):], encoding="utf-8")
    (u / "u2.txt").write_text(u2[len(headers[1]):], encoding="utf-8")
    (u / "u3.txt").write_text(u3_full[len(headers[2]):], encoding="utf-8")
    orch._run_review_gate(
        audit2,
        _mission(review=ReviewSpec(enabled=True),
                 workspace_repos=["../U"]),
        cp)
    expected2 = ("BASE\n" + "\n".join(
        [u1, u2, u3_full[:budget - 1200]])).strip()
    assert _review_excerpt(calls[-1]) == expected2


def test_review_gate_multi_reviewer_default_consensus_unresolved_and_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project, session_id="sess")
    adapter_a = _ScriptedAdapter(name="a")
    monkeypatch.setattr(orch_mod, "resolve_adapter",
                        lambda name, adapters, default_timeout=None: adapter_a)
    consult_calls = []

    def fake_consult(self, audit, review_spec, adapter, label, prompt):
        consult_calls.append((adapter.name, label))
        return {"verdict": "approve", "reason": "ok"}, {
            "status": "completed", "logs": "approve"}

    monkeypatch.setattr(Orchestrator, "_consult_reviewer", fake_consult)
    cp = CheckpointInfo(is_git_repo=True, original_head="abc")
    review_spec = SimpleNamespace(enabled=True, required=True,
                                  reviewers=["a"])
    mission = SimpleNamespace(goal="G", review=review_spec)
    audit = _audit(project, "multiall1")
    info = orch._run_review_gate(audit, mission, cp)
    assert info == {
        "enabled": True,
        "adapter": "a",
        "verdict": "approve",
        "reason": "1/1 reviewers approved (consensus: all)",
        "consensus": "all",
        "reviewers": [{"adapter": "a", "verdict": "approve",
                       "reason": "ok"}],
    }
    assert info["enabled"] is True
    assert consult_calls == [("a", "review-a")]

    def reject_resolve(name, adapters, default_timeout=None):
        raise ValueError("missing reviewer")

    monkeypatch.setattr(orch_mod, "resolve_adapter", reject_resolve)
    audit2 = _audit(project, "multigh1")
    mission2 = SimpleNamespace(
        goal="G2",
        review=SimpleNamespace(enabled=True, required=True,
                               reviewers=["ghost"], consensus="all"))
    with caplog.at_level("WARNING", logger="tether"):
        info2 = orch._run_review_gate(audit2, mission2, cp)
    assert info2["reviewers"] == [{
        "adapter": "ghost",
        "verdict": "request_changes",
        "reason": "reviewer failed: ValueError('missing reviewer')",
    }]
    assert info2["verdict"] == "request_changes"
    assert info2["adapter"] == ""
    assert info2["consensus"] == "all"
    assert "Reviewer 'ghost' cannot be resolved:" in caplog.text


def test_auto_rollback_success_failure_logging_and_empty_messages(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    orch = _orch(project, session_id="sess", config=TetherConfig(
        audit_dir=".tether/sessions", backup_dir=".tether/backups"))
    cp_git = CheckpointInfo(is_git_repo=True, original_head="abc")

    monkeypatch.setattr(orch_mod, "workspace_rollback",
                        lambda *a, **k: (True, "first\nsecond"))
    caplog.clear()
    with caplog.at_level("INFO", logger="tether"):
        result = orch._auto_rollback(cp_git)
    assert result == {"attempted": True, "ok": True,
                      "message": "first\nsecond"}
    assert "Automatic rollback applied: first" in caplog.text
    assert "Automatic rollback applied: mutated" not in caplog.text

    monkeypatch.setattr(orch_mod, "workspace_rollback",
                        lambda *a, **k: (True, ""))
    caplog.clear()
    with caplog.at_level("INFO", logger="tether"):
        orch._auto_rollback(cp_git)
    assert "Automatic rollback applied: " in caplog.text
    assert "mutated" not in caplog.text

    monkeypatch.setattr(orch_mod, "workspace_rollback",
                        lambda *a, **k: (False, "boom first\nsecond"))
    caplog.clear()
    with caplog.at_level("WARNING", logger="tether"):
        result2 = orch._auto_rollback(cp_git)
    assert result2["ok"] is False
    assert "Automatic rollback did not succeed: boom first" in caplog.text
    assert "second" not in caplog.text.split("did not succeed:")[-1]

    monkeypatch.setattr(orch_mod, "workspace_rollback",
                        lambda *a, **k: (False, ""))
    caplog.clear()
    with caplog.at_level("WARNING", logger="tether"):
        orch._auto_rollback(cp_git)
    assert "Automatic rollback did not succeed: " in caplog.text
    assert "mutated" not in caplog.text


# --------------------------------------------------------------------------
# run(): lock contention, unavailable adapter, normal and dry-run loops
# --------------------------------------------------------------------------


def test_run_lock_contention_exact_report_events_next_steps_and_error_log(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    lock = writer_lock_path(project)
    lock.parent.mkdir(parents=True)
    lock.write_text(json.dumps({"session_id": "holder", "pid": os.getpid(),
                                "created_at": __import__("time").time()}),
                    encoding="utf-8")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="contendA1")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(_mission(name="mname"))
    assert report["status"] == "failed"
    assert report["session_id"] == "contendA1"
    assert report["mission_name"] == "mname"
    assert report["adapter"] == "scripted" and report["model"] is None
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"] is None
    assert report["plan"] == ""
    assert report["next_steps"] == [
        f"Another Tether session (holder) holds the writer lock at {lock}; "
        "no checkpoint, backup, or agent run was started.",
        f"If that session has finished, remove the stale lock file {lock} "
        "and re-run.",
    ]
    assert Path(report["audit_dir"]).is_dir()
    assert json.loads((Path(report["audit_dir"]) / "report.json").read_text(
        encoding="utf-8")) == report
    events = _events(project, report)
    assert [e["kind"] for e in events] == [
        "session_start", "lock_contended", "session_end"]
    assert events[0]["session_id"] == "contendA1"
    assert events[0]["project_dir"] == str(project)
    assert events[0]["mission_name"] == "mname"
    assert events[0]["dry_run"] is False
    assert events[1]["held_by"] == "holder"
    assert events[2]["status"] == "failed"
    assert "Aborted: writer lock held by session holder." in caplog.text


def test_run_unavailable_adapter_exact_fields_event_and_error_log(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(available=False, name="nope")
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="unavailA1")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(_mission(name="unavail"))
    assert report["session_id"] == "unavailA1"
    assert report["mission_name"] == "unavail"
    assert report["adapter"] == "nope" and report["model"] is None
    assert report["status"] == "failed"
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"] is None
    assert report["plan"] == ""
    assert report["next_steps"] == [
        "Adapter 'nope' is unavailable: missing binary"]
    events = _events(project, report)
    assert [e["kind"] for e in events] == ["session_start", "session_end"]
    assert events[0]["session_id"] == "unavailA1"
    assert events[0]["project_dir"] == str(project)
    assert events[0]["mission_name"] == "unavail"
    assert events[0]["dry_run"] is False
    assert events[1]["status"] == "failed"
    assert "Adapter 'nope' unavailable: missing binary" in caplog.text
    assert not writer_lock_path(project).exists()


def test_run_normal_zero_commands_prompts_events_logs_and_report_fields(
        tmp_path, caplog):
    project = tmp_path / "repo"
    _git_repo(project)
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="zerocmdA1")
    mission = _mission(name="zero-cmd", verification=VerificationSpec(
        commands=[]))
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert report["next_steps"] == [
        "mission declares no verification commands; success will not "
        "exercise any checks"]
    assert ("mission declares no verification commands; success will not "
            "exercise any checks") in caplog.text
    assert "Planning step status: completed" in caplog.text
    assert "Execution step status: completed" in caplog.text
    assert "Verification attempt 1/3" in caplog.text
    assert "Mission zero-cmd finished with status success (report:" in \
        caplog.text
    summary = "# Mission: zero-cmd\nGoal: g"
    plan_prompt = (
        "You are asked to produce a short step-by-step plan for the following "
        f"mission. Do not modify any files yet.\n\nMission:\n{summary}")
    exec_prompt = (
        "Execute the following mission in the current project. Keep changes "
        "minimal and consistent with the constraints.\n\n"
        f"Mission:\n{summary}\n\nPlan:\nplan text")
    assert [p for _, p in adapter.prompts] == [plan_prompt, exec_prompt]
    audit_dir = Path(report["audit_dir"])
    plan_files = list((audit_dir / "prompts").glob("*-plan.txt"))
    exec_files = list((audit_dir / "prompts").glob("*-execute.txt"))
    assert len(plan_files) == 1 and plan_files[0].read_text(
        encoding="utf-8") == plan_prompt
    assert len(exec_files) == 1 and exec_files[0].read_text(
        encoding="utf-8") == exec_prompt
    resp_files = list((audit_dir / "responses").glob("*-execute.json"))
    assert len(resp_files) == 1
    saved_exec = json.loads(resp_files[0].read_text(encoding="utf-8"))
    assert saved_exec["status"] == "completed"
    assert saved_exec["logs"] == "done"
    events = _events(project, report)
    assert events[0]["kind"] == "session_start"
    assert events[0]["session_id"] == "zerocmdA1"
    assert events[0]["project_dir"] == str(project)
    assert events[0]["mission_name"] == "zero-cmd"
    assert events[0]["dry_run"] is False
    assert any(e["kind"] == "adapter_session"
               and e["name"] == "scripted" for e in events)
    assert report["changed_files"] == []
    assert report["cumulative_usage"]["send_count"] == 2
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["plan"] == "plan text"
    assert report["sandbox_violations"] == []
    assert report["usage"] is None
    assert not writer_lock_path(project).exists()
    assert "mutated" not in plan_prompt and "mutated" not in exec_prompt


def test_run_dry_run_logs_and_skipped_artifact_assertion_details(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter(available=False, name="dry")
    mission = _mission(
        verification=VerificationSpec(
            commands=[PASS_CMD], artifacts=["a.txt"],
            assertions=[AssertionSpec(path="a.txt", contains="x")],
            mutation=MutationSpec(enabled=True)),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="drynodeA1")
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert "[dry-run] would start adapter session with dry" in caplog.text
    assert "[dry-run] would send planning prompt to dry" in caplog.text
    assert "[dry-run] would send execution prompt to dry" in caplog.text
    results = report["verification_results"]
    assert len(results) == 3
    assert results[0]["command"] == PASS_CMD
    assert results[0]["skipped_dry_run"] is True
    assert results[1]["pattern"] == "a.txt"
    assert results[1]["detail"] == "skipped (dry-run)"
    assert results[1]["passed"] is True
    assert results[2]["path"] == "a.txt"
    assert results[2]["detail"] == "skipped (dry-run)"
    assert results[2]["passed"] is True
    assert report["mutation"]["total"] == 0
    events = _events(project, report)
    mut = [e for e in events if e["kind"] == "mutation"][-1]
    assert mut["enabled"] is True
    assert mut["status"] == "skipped"
    assert mut["reason"] == "dry-run"
    assert adapter.prompts == [] and adapter.sessions == []


def test_run_model_pin_violation_full_report_event_and_error_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    primary = _ScriptedAdapter(
        name="pinned", settings={"env": {"OPENCODE_MODEL": "expected/model"}})
    reviewer_ok = _ScriptedAdapter(
        name="rev-ok", settings={"env": {"OPENCODE_MODEL": "expected/model"}})

    def fake_resolve(name, registry, default_timeout=None):
        raise ValueError("unknown reviewer")

    monkeypatch.setattr(orch_mod, "resolve_adapter", fake_resolve)
    mission = _mission(
        name="pinmission", required_model="expected/model",
        review=ReviewSpec(enabled=True, reviewers=["ghost"]))
    orch = Orchestrator(primary, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="pinA00001",
        reviewer=reviewer_ok)
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["session_id"] == "pinA00001"
    assert report["mission_name"] == "pinmission"
    assert report["adapter"] == "pinned" and report["model"] == "expected/model"
    assert report["required_model"] == "expected/model"
    assert report["model_pin_violation"] == {
        "reviewer:ghost": {
            "expected": "expected/model",
            "actual": "<unresolved:ValueError('unknown reviewer')>",
        }}
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["checkpoint_info"] is None
    assert report["plan"] == ""
    violations = report["model_pin_violation"]
    assert report["next_steps"] == [
        "Required model 'expected/model' is pinned in mission metadata "
        f"but resolved adapter model(s) differ: {violations}. Refusing to "
        "run; fix adapter configuration or mission metadata."]
    audit_dir = Path(report["audit_dir"])
    assert json.loads((audit_dir / "report.json").read_text(
        encoding="utf-8")) == report
    events = _events(project, report)
    assert [e["kind"] for e in events] == [
        "session_start", "model_pin_check", "model_pin_violation",
        "session_end"]
    assert events[1]["required_model"] == "expected/model"
    assert events[1]["ok"] is False
    assert events[2]["required_model"] == "expected/model"
    assert events[2]["violations"] == violations
    assert events[3]["status"] == "failed"
    assert "Model pin violation: required=expected/model actual=" in caplog.text
    assert "ghost" in caplog.text
    assert primary.sessions == [] and reviewer_ok.sessions == []


def test_run_budget_wall_clock_nonzero_start_and_wall_seconds_rounding(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    values = iter([1000.0, 1000.2, 1002.0])

    def fake_clock():
        try:
            return next(values)
        except StopIteration:
            return 1002.0

    monkeypatch.setattr(orch_mod.time, "monotonic", fake_clock)
    adapter = _ScriptedAdapter()
    mission = _mission(
        name="wall", budget=BudgetSpec(max_wall_seconds=1),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="budgetwallA")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["budget_exceeded"] == {
        "limit": "max_wall_seconds", "threshold": 1, "observed": 2.0}
    assert report["next_steps"] == [
        "Mission budget exceeded: max_wall_seconds (threshold 1, observed "
        "2.0). Remaining sends and verification were skipped. Roll back "
        f"with: tether rollback budgetwallA --project-dir {project}"]
    assert [s for s, _ in adapter.prompts] == [adapter.sessions[0].session_id]
    assert report["verification_results"] == []
    events = _events(project, report)
    breach = [e for e in events if e["kind"] == "budget_exceeded"]
    assert breach and breach[-1]["observed"] == 2.0
    assert "mission budget exceeded: max_wall_seconds" in caplog.text

    project2 = tmp_path / "proj2"
    project2.mkdir()
    values2 = iter([10.0, 10.1, 10.123456789])

    def fake_clock2():
        try:
            return next(values2)
        except StopIteration:
            return 10.123456789

    monkeypatch.setattr(orch_mod.time, "monotonic", fake_clock2)
    orch2 = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project2, session_id="roundA0001")
    report2 = orch2.run(_mission(name="round"))
    assert report2["status"] == "success"
    assert report2["cumulative_usage"]["wall_seconds"] == 0.123457


def test_run_budget_max_sends_preflight_and_verification_only_rules(
        tmp_path, monkeypatch):
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(
        name="sends", budget=BudgetSpec(max_sends=1),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sendsA0001")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["budget_exceeded"] == {
        "limit": "max_sends", "threshold": 1, "observed": 1}
    assert len(adapter.prompts) == 1
    assert report["verification_results"] == []

    project2 = tmp_path / "proj2"
    project2.mkdir()
    adapter2 = _ScriptedAdapter()
    mission2 = _mission(
        name="exact", budget=BudgetSpec(max_sends=2),
        verification=VerificationSpec(commands=[PASS_CMD]),
        recovery=RecoverySpec(max_attempts=1))
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), project2, session_id="sendsB0001")
    report2 = orch2.run(mission2)
    assert report2["status"] == "success", report2["next_steps"]
    assert "budget_exceeded" not in report2
    assert report2["cumulative_usage"]["send_count"] == 2
    assert len(adapter2.prompts) == 2

    project3 = tmp_path / "proj3"
    project3.mkdir()
    adapter3 = _ScriptedAdapter()
    budget_zero = BudgetSpec.model_construct(
        max_sends=0, max_wall_seconds=None, max_usage=None)
    mission3 = _mission(
        name="zero", budget=budget_zero,
        recovery=RecoverySpec(max_attempts=1))
    orch3 = Orchestrator(adapter3, TetherConfig(
        audit_dir=".tether/sessions"), project3, session_id="sendsC0001")
    report3 = orch3.run(mission3)
    assert report3["status"] == "failed"
    assert report3["budget_exceeded"] == {
        "limit": "max_sends", "threshold": 0, "observed": 0}
    assert adapter3.prompts == []


def test_run_manifest_failure_final_snapshot_failure_and_checkpoint_logs(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(
        orch_mod, "snapshot_manifest",
        lambda p: (_ for _ in ()).throw(OSError("snap broke")))
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="manfailA1")
    with caplog.at_level("DEBUG", logger="tether"):
        report = orch.run(_mission(name="manfail"))
    assert report["status"] == "success"
    assert report["changed_files"] == []
    assert "Manifest snapshot failed: snap broke" in caplog.text
    assert "Non-git project; file backup created at fake-backup" in caplog.text

    project2 = tmp_path / "proj2"
    project2.mkdir()
    (project2 / "seed.txt").write_text("seed\n", encoding="utf-8")
    real_snapshot = snapshot_manifest
    state = {"n": 0, "failed": False}

    def flaky_snapshot(path):
        state["n"] += 1
        if state["n"] >= 4:
            state["failed"] = True
            raise OSError("final snap broke")
        return real_snapshot(path)

    monkeypatch.setattr(orch_mod, "snapshot_manifest", flaky_snapshot)
    adapter2 = _ScriptedAdapter()
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), project2, session_id="manfailB1")
    report2 = orch2.run(_mission(
        name="final", verification=VerificationSpec(
            commands=[PASS_CMD])))
    assert report2["status"] == "success", report2["next_steps"]
    assert report2["changed_files"] == []
    assert state["failed"] is True
    events2 = _events(project2, report2)
    assert not any(e["kind"] == "manifest_diff" for e in events2)

    project3 = tmp_path / "proj3"
    project3.mkdir()
    cp = CheckpointInfo(is_git_repo=False, warning="careful warning")
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(project3): cp})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty", lambda *a, **k: False)
    caplog.clear()
    with caplog.at_level("WARNING", logger="tether"):
        report3 = _orch(project3, config=TetherConfig(
            audit_dir=".tether/sessions", dry_run=True),
            session_id="checkA0001").run(_mission(name="warn"))
    assert report3["status"] == "success"
    assert "workspace" not in report3["checkpoint_info"]
    assert "careful warning" in caplog.text

    cp_created = CheckpointInfo(
        created=True, is_git_repo=False,
        ref="refs/tether/checkpoint/abc",
        original_head="abcdef1234567890")
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(project3): cp_created})
    caplog.clear()
    with caplog.at_level("INFO", logger="tether"):
        report4 = _orch(project3, config=TetherConfig(
            audit_dir=".tether/sessions", dry_run=True),
            session_id="checkB0001").run(_mission(name="created"))
    assert report4["status"] == "success"
    assert "Checkpoint created at refs/tether/checkpoint/abc "\
        "(HEAD=abcdef123456)" in caplog.text

    cp_empty = CheckpointInfo(
        created=True, is_git_repo=False, ref="r1", original_head=None)
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(project3): cp_empty})
    caplog.clear()
    with caplog.at_level("INFO", logger="tether"):
        _orch(project3, config=TetherConfig(
            audit_dir=".tether/sessions", dry_run=True),
            session_id="checkC0001").run(_mission(name="empty"))
    assert "Checkpoint created at r1 (HEAD=)" in caplog.text
    assert "mutated" not in caplog.text


# --------------------------------------------------------------------------
# workspace checkpoints, guards, enforce mode, rollback preservation
# --------------------------------------------------------------------------


class _CheckpointWithHeads(CheckpointInfo):
    workspace_heads: dict[str, str | None] = {}


def test_run_workspace_final_committed_diff_and_resolver_failure_final(
        tmp_path, monkeypatch):
    import tether.git_safety as git_safety
    main = tmp_path / "main"
    sib = tmp_path / "sib"
    main_base = _git_repo(main)
    sib_base = _git_repo(sib, {"s.txt": "orig\n"})
    calls = {"n": 0}

    def handler(prompt, session, adapter):
        calls["n"] += 1
        if calls["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (sib / "new.txt").write_text("added\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(sib), "add", "."], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(sib), "commit", "-qm", "advance"],
                       check=True, capture_output=True)
        return AgentState(status="completed", logs="execute")

    cp = _CheckpointWithHeads(
        is_git_repo=True, original_head=main_base,
        workspace_heads={str(sib.resolve()): sib_base})
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(main): cp})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty", lambda *a, **k: False)
    adapter = _ScriptedAdapter(handler)
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), main, session_id="workspaceA1")
    mission = _mission(workspace_repos=["../sib"])
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert report["changed_files"] == ["sib/new.txt"]

    main2 = tmp_path / "main2"
    main2_base = _git_repo(main2)
    state = {"n": 0}

    def handler2(prompt, session, adapter):
        state["n"] += 1
        if state["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (main2 / "f.txt").write_text("changed\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    cp2 = CheckpointInfo(is_git_repo=True, original_head=main2_base)
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(main2): cp2})
    monkeypatch.setattr(
        git_safety, "resolve_workspace_repos",
        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bad repos")))
    adapter2 = _ScriptedAdapter(handler2)
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), main2, session_id="workspaceB1")
    report2 = orch2.run(_mission(workspace_repos=["../sib"]))
    assert report2["status"] == "success", report2["next_steps"]
    assert report2["changed_files"] == ["f.txt"]


def test_run_workspace_git_guard_detects_sibling_hook_and_head_drift(
        tmp_path):
    main = tmp_path / "main"
    sib = tmp_path / "sib"
    _git_repo(main)
    sib_base = _git_repo(sib, {"s.txt": "orig\n"})
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (sib / ".git" / "hooks" / "post-commit").write_text(
            "#!/bin/sh\n", encoding="utf-8")
        (sib / "drift.txt").write_text("d\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(sib), "add", "."], check=True,
                       capture_output=True)
        subprocess.run(["git", "-C", str(sib), "commit", "-qm", "drift"],
                       check=True, capture_output=True)
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        workspace_repos=["../sib"],
        git_state_guard=True,
        verification=VerificationSpec(
            commands=[PASS_CMD], clean_room_copy=["../sib"]),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), main, session_id="wsguardA1")
    report = orch.run(mission)
    assert report["status"] == "failed"
    new_head = _git(sib, "rev-parse", "HEAD")
    expected = [
        "sib: new git hook planted during the session: "
        ".git/hooks/post-commit did not exist at mission start",
        "sibling ../sib HEAD drifted from the checkpointed commit "
        f"(expected {sib_base[:12]}, found {new_head[:12]})",
    ]
    assert report["git_state_violations"] == expected
    assert report["next_steps"] == [
        "Git state violated: " + "; ".join(expected) +
        ". Verification was skipped. Roll back with: tether rollback "
        f"wsguardA1 --project-dir {main}"]
    assert report["verification_results"] == []
    events = _events(main, report)
    git_events = [e for e in events if e["kind"] == "git_state_violations"]
    assert git_events and git_events[-1]["violations"] == expected
    assert len(adapter.prompts) == 2


def test_run_git_enforce_manifest_catches_gitignored_write(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {".gitignore": "*.log\n", "f.txt": "orig\n"})
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "hidden.log").write_text(
            "hidden\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        forbidden_paths=["*.log"], recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", sandbox_mode="enforce"),
        repo, session_id="enforceA01")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["sandbox_violations"] == [{
        "path": "hidden.log", "rule": "forbidden_paths: *.log"}]
    assert report["verification_results"] == []
    assert report["changed_files"] == []


def test_run_pre_existing_untracked_preserved_on_auto_rollback(tmp_path):
    repo = tmp_path / "repo"
    _git_repo(repo, {"f.txt": "original\n"})
    keep = repo / "keep.txt"
    keep.write_text("KEEP\n", encoding="utf-8")
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        project = Path(session.project_dir)
        (project / "f.txt").write_text("bad\n", encoding="utf-8")
        (project / "agent.txt").write_text("new\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        verification=VerificationSpec(commands=[FAIL_CMD]),
        recovery=RecoverySpec(max_attempts=1))
    config = TetherConfig(
        audit_dir=".tether/sessions", auto_rollback=True)
    orch = Orchestrator(adapter, config, repo, session_id="preserveA1")
    report = orch.run(mission, allow_dirty=True)
    assert report["status"] == "failed"
    assert report["auto_rollback"]["ok"] is True
    assert (repo / "f.txt").read_text(encoding="utf-8") == "original\n"
    assert keep.read_text(encoding="utf-8") == "KEEP\n"
    assert not (repo / "agent.txt").exists()


# --------------------------------------------------------------------------
# run() error paths, next steps, logging, cleanup, tiers and teeth
# --------------------------------------------------------------------------


def test_run_sandbox_violation_exact_next_steps_and_error_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        p = Path(session.project_dir)
        (p / "secret.txt").write_text("leak\n", encoding="utf-8")
        (p / "other.txt").write_text("leak\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        forbidden_paths=["secret.txt", "other.txt"],
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="sandboxR1")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert report["changed_files"] == ["other.txt", "secret.txt"]
    assert report["sandbox_violations"] == [
        {"path": "other.txt", "rule": "forbidden_paths: other.txt"},
        {"path": "secret.txt", "rule": "forbidden_paths: secret.txt"},
    ]
    assert report["next_steps"] == [
        "Write sandbox violated: other.txt is forbidden by contract "
        "(matches forbidden_paths glob 'other.txt'); secret.txt is "
        "forbidden by contract (matches forbidden_paths glob 'secret.txt'). "
        "Verification was skipped. Roll back with: tether rollback "
        f"sandboxR1 --project-dir {project}"]
    assert "write sandbox violated: other.txt is forbidden" in caplog.text
    events = _events(project, report)
    assert any(e["kind"] == "sandbox_violations" for e in events)


def test_run_clean_room_failure_exact_next_steps_and_active_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    adapter = _ScriptedAdapter()
    mission = _mission(
        verification=VerificationSpec(commands=[PASS_CMD],
                                      clean_room=True),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="cleanR0001")
    report = orch.run(mission)
    err = ("clean-room verification requires a git checkpoint; "
           f"{project} has no checkpoint to materialize")
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert report["next_steps"] == [
        "Clean-room verification failed; the change was NOT verified and "
        f"the mission failed closed: {err}. Roll back with: tether rollback "
        f"cleanR0001 --project-dir {project}"]
    events = _events(project, report)
    err_events = [e for e in events if e["kind"] == "clean_room_error"]
    assert err_events and err_events[-1]["error"] == err
    assert len(adapter.prompts) == 2

    repo = tmp_path / "repo"
    _git_repo(repo)
    clean_root = tmp_path / "cleanrootA"
    monkeypatch.setattr(orch_mod.tempfile, "mkdtemp",
                        lambda prefix="": (clean_root.mkdir() or
                                           str(clean_root)))

    def fake_materialize(project_dir, head, audit_dir, copies, room):
        room.mkdir(parents=True)

    monkeypatch.setattr(orch_mod, "materialize_clean_room",
                        fake_materialize)

    def fake_verify(commands, project_dir, timeout_seconds=600,
                    dry_run=False):
        import shutil
        shutil.rmtree(project_dir.parent, ignore_errors=True)
        return [VerificationResult(command=commands[0], passed=True,
                                   exit_code=0)]

    monkeypatch.setattr(orch_mod, "run_verification", fake_verify)
    adapter2 = _ScriptedAdapter()
    mission2 = _mission(
        verification=VerificationSpec(commands=[PASS_CMD],
                                      clean_room=True),
        recovery=RecoverySpec(max_attempts=1))
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), repo, session_id="cleanR0002")
    caplog.clear()
    with caplog.at_level("INFO", logger="tether"):
        report2 = orch2.run(mission2)
    assert report2["status"] == "success", report2["next_steps"]
    assert "Clean-room verification active; staging under" in caplog.text
    assert not clean_root.exists()


def test_run_cancelled_exact_next_steps_log_and_auto_rollback(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(orch_mod, "restore_from_backup",
                        lambda *a, **k: (True, "restored"))
    adapter = _ScriptedAdapter(
        lambda p, s, a: (_ for _ in ()).throw(KeyboardInterrupt()))
    config = TetherConfig(audit_dir=".tether/sessions", auto_rollback=True)
    orch = Orchestrator(adapter, config, project, session_id="cancelA001")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(_mission(name="cancel"))
    assert report["status"] == "cancelled"
    assert report["next_steps"] == [
        "Interrupted by user; partial changes may exist. Roll back with: "
        f"tether rollback cancelA001 --project-dir {project}"]
    assert report["auto_rollback"] == {
        "attempted": True, "ok": True, "message": "restored"}
    assert report["usage"] is None
    assert "Interrupted; adapter cancelled, report marked 'cancelled'." in \
        caplog.text
    events = _events(project, report)
    assert any(e["kind"] == "cancelled" and
               e["session_id"] == "cancelA001" for e in events)
    assert any(e["kind"] == "auto_rollback" for e in events)
    assert events[-1]["status"] == "cancelled"
    saved = json.loads((Path(report["audit_dir"]) / "report.json").read_text(
        encoding="utf-8"))
    assert saved["auto_rollback"] == report["auto_rollback"]


def test_run_planning_failure_exact_next_steps_and_logs(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    adapter = _ScriptedAdapter(
        lambda p, s, a: AgentState(status="failed", logs="", error="plan bad"))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="planfailA1")
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(_mission(
            name="planfail", recovery=RecoverySpec(max_attempts=2)))
    assert report["status"] == "failed"
    assert report["next_steps"] == [
        "Planning step ended with status 'failed'; mission aborted before "
        "execution."]
    assert report["plan"] == ""
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert len(adapter.prompts) == 1
    assert "Planning step status: failed" in caplog.text
    assert "planning step failed with status 'failed'" in caplog.text
    audit_dir = Path(report["audit_dir"])
    responses = list((audit_dir / "responses").glob("*-plan.json"))
    prompts = list((audit_dir / "prompts").glob("*-plan.txt"))
    assert len(responses) == 1 and len(prompts) == 1
    assert json.loads(responses[0].read_text(encoding="utf-8"))[
        "status"] == "failed"


def test_run_internal_error_logs_orchestration_error(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    adapter = _ScriptedAdapter()

    def bad_start(project_dir, session_id):
        raise ValueError("unexpected cfg failure")

    adapter.start_session = bad_start
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="internalA1")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(_mission(name="internal"))
    assert report["status"] == "failed"
    assert report["next_steps"] == [
        "Internal error: ValueError('unexpected cfg failure')"]
    assert "Orchestration error" in caplog.text
    assert "unexpected cfg failure" in caplog.text
    assert report["verification_results"] == []
    assert adapter.prompts == []


def test_run_verification_tier_warning_logs_and_auto_probe_failure(
        tmp_path, monkeypatch, caplog):
    base = tmp_path / "proj"
    base.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")

    def run_one(name, mission, project=base):
        adapter = _ScriptedAdapter()
        orch = Orchestrator(adapter, TetherConfig(
            audit_dir=".tether/sessions"), project,
            session_id=f"tier{name[:6]}")
        caplog.clear()
        with caplog.at_level("WARNING", logger="tether"):
            report = orch.run(mission)
        return report, caplog.text

    report_a, log_a = run_one(
        "artifacts",
        _mission(name="art",
                 verification=VerificationSpec(
                     commands=[PASS_CMD], artifacts=["missing.txt"]),
                 recovery=RecoverySpec(max_attempts=1)))
    assert report_a["status"] == "failed"
    assert "missing required artifacts: missing.txt" in log_a

    (base / "out.txt").write_text("BODY\n", encoding="utf-8")
    report_b, log_b = run_one(
        "assertions",
        _mission(name="assert",
                 verification=VerificationSpec(
                     commands=[PASS_CMD],
                     assertions=[AssertionSpec(path="out.txt",
                                               contains="NEEDLE")]),
                 recovery=RecoverySpec(max_attempts=1)))
    assert report_b["status"] == "failed"
    assert "verification assertions failed:" in log_b

    probe_cmd = f"{sys.executable} -c 'print(\"OUT\")'"
    report_c, log_c = run_one(
        "probes",
        _mission(name="probe",
                 verification=VerificationSpec(
                     commands=[PASS_CMD],
                     probes=[ProbeSpec(command=probe_cmd,
                                       contains="MISSING")]),
                 recovery=RecoverySpec(max_attempts=1)))
    assert report_c["status"] == "failed"
    assert "verification probes failed:" in log_c
    assert "MISSING" in log_c

    auto_project = tmp_path / "autoproj"
    auto_project.mkdir()
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [ProbeSpec(
            command=f"{sys.executable} -c 'print(\"AUTO-OUT\")'",
            contains="AUTO-MISS")])
    count = {"n": 0}

    def auto_handler(prompt, session, adapter):
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs="yaml")
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "calc.py").write_text(
            "x = 1\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    auto_adapter = _ScriptedAdapter(auto_handler)
    auto_mission = _mission(
        name="autofail",
        verification=VerificationSpec(
            commands=[PASS_CMD],
            auto_probes=AutoProbesSpec(enabled=True)),
        recovery=RecoverySpec(max_attempts=1))
    auto_orch = Orchestrator(auto_adapter, TetherConfig(
        audit_dir=".tether/sessions"), auto_project,
        session_id="autofailD1")
    caplog.clear()
    with caplog.at_level("WARNING", logger="tether"):
        auto_report = auto_orch.run(auto_mission)
    assert auto_report["status"] == "failed"
    assert auto_report["auto_probes"]["status"] == "synthesized"
    assert "verification probes failed:" in caplog.text
    assert "AUTO-MISS" in caplog.text
    assert any("AUTO-MISS" in s for s in auto_report["next_steps"])


def test_run_teeth_gate_logs_and_json_format(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    count = {"n": 0}

    def handler(prompt, session, adapter):
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs="yaml")
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "calc.py").write_text(
            "x = 1\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    proof_cmd = f"{sys.executable} -c 'print(\"OK\")'"
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [ProbeSpec(command=proof_cmd,
                                            contains="OK")])
    mutant = MutantResult(file="calc.py", operator="flip_bool",
                          site="1:0", status="survived")

    def fake_mut(spec, targets, target, run_suite, timeout_seconds=600,
                 collect_results=None, **kwargs):
        if run_suite is not None and targets == ["calc.py"] and \
                spec.min_teeth_rate is None if hasattr(
                    spec, "min_teeth_rate") else True:
            pass
        if collect_results is not None:
            collect_results.append(mutant)
        return MutationSummary(total=1, survived=1, kill_rate=0.0)

    monkeypatch.setattr(orch_mod, "run_mutation_testing", fake_mut)
    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        name="teeth",
        verification=VerificationSpec(
            commands=[PASS_CMD],
            auto_probes=AutoProbesSpec(enabled=True, max_mutants=3,
                                       min_teeth_rate=0.5)),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="teethA0001")
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert "generated probes lack teeth" in caplog.text
    assert report["auto_probes"]["teeth"]["survived"] == 1
    audit_dir = Path(report["audit_dir"])
    saved = (audit_dir / "verification" / "autoprobes-teeth.json").read_text(
        encoding="utf-8")
    assert saved == json.dumps([mutant.model_dump()], indent=2, default=str)


# --------------------------------------------------------------------------
# recovery prompt layout, oscillation, review retry, agent failure state
# --------------------------------------------------------------------------


def test_run_recovery_prompt_layout_records_truncation_and_logs(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: [VerificationResult(
            command="vcmd", passed=False, exit_code=1,
            stdout="FAILED\n" + "X" * 5000, stderr="")])
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="PLAN")
        if count["n"] == 2:
            return AgentState(status="completed", logs="EXEC")
        (Path(session.project_dir) / "changed.py").write_text(
            "x = 1\n", encoding="utf-8")
        return AgentState(status="completed", logs="FIXED")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        name="recover",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="recoverA01")
    with caplog.at_level("INFO", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["next_steps"] == [
        f"Verification failed after 2 attempts. Roll back with: tether "
        f"rollback recoverA01 --project-dir {project}"]
    assert len(report["recovery_attempts"]) == 1
    rec = report["recovery_attempts"][0]
    assert set(rec.keys()) == {
        "attempt", "failure_class", "failing_output",
        "changed_files_at_attempt"}
    assert rec["attempt"] == 1
    assert rec["failure_class"] == "test_failure"
    assert len(rec["failing_output"]) == 4000
    assert rec["failing_output"].startswith(
        "--- COMMAND: vcmd (exit code 1) ---\nFAILED")
    assert rec["changed_files_at_attempt"] == ["changed.py"]
    repair_prompt = adapter.prompts[2][1]
    assert repair_prompt.startswith(
        "The previous attempt failed verification. Diagnose the failure "
        "from the output below and fix it. Keep changes minimal.\n\n"
        "Mission:\n# Mission: recover\nGoal: g\n\nFailing verification output:\n"
        "--- Failure class: test_failure ---\n"
        "Fix the failing assertions or the code they test.\n\n"
        "--- COMMAND: vcmd (exit code 1) ---\nFAILED")
    assert "\n\n--- Forensic context ---\n" in repair_prompt
    assert "Latest change artifact (manifest_diff.json):" in repair_prompt
    assert "Recovery attempt 1 status: completed" in caplog.text
    assert "Verification attempt 1/2" in caplog.text
    assert "Verification attempt 2/2" in caplog.text


def test_run_oscillation_exact_records_truncation_logs_and_reset_paths(
        tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: [VerificationResult(
            command="vcmd", passed=False, exit_code=1,
            stdout="A" * 5000, stderr="")])
    restore_state = {"ok": False,
                     "msg": "reset-first\n" + "Z" * 600}
    monkeypatch.setattr(
        orch_mod, "restore_from_backup",
        lambda *a, **k: (restore_state["ok"], restore_state["msg"]))
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(
        name="osc",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=5))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="oscA000001")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    recs = report["recovery_attempts"]
    assert len(recs) == 3
    assert recs[1]["reset_error"] == restore_state["msg"][:500]
    assert len(recs[1]["reset_error"]) == 500
    last = recs[-1]
    assert set(last.keys()) == {
        "attempt", "failure_class", "failing_output",
        "changed_files_at_attempt", "oscillation_signature"}
    assert last["attempt"] == 3
    assert last["failure_class"] == "oscillation_detected"
    assert len(last["failing_output"]) == 4000
    assert last["changed_files_at_attempt"] == []
    assert report["next_steps"] == [
        "Oscillation detected: the same failure recurred even after "
        "reset-to-checkpoint recovery, so further attempts cannot converge. "
        "Address the root cause manually, then roll back with: tether "
        f"rollback oscA000001 --project-dir {project}"]
    assert ("Oscillation detected at attempt 2/5; escalating recovery to "
            "reset_to_checkpoint") in caplog.text
    assert ("Oscillation detected at attempt 3/5; aborting recovery loop") \
        in caplog.text
    assert "Recovery reset did not succeed: reset-first" in caplog.text
    events = _events(project, report)
    osc = [e for e in events if e["kind"] == "oscillation_detected"]
    assert [(e["attempt"], e["occurrences"], e["escalated"])
            for e in osc] == [(2, 2, False), (3, 3, True)]

    # Configured reset strategy never logs an escalation, and successful
    # resets log the exact attempt message.
    restore_state.update(ok=True, msg="restored")
    project2 = tmp_path / "proj2"
    project2.mkdir()
    caplog.clear()
    mission2 = _mission(
        name="osc2",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=5,
                              strategy="reset_to_checkpoint"))
    orch2 = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions"), project2, session_id="oscB000001")
    with caplog.at_level("INFO", logger="tether"):
        report2 = orch2.run(mission2)
    assert report2["status"] == "failed"
    assert "escalating recovery to reset_to_checkpoint" not in caplog.text
    assert "Recovery reset to checkpoint before repair attempt 1" in \
        caplog.text
    assert "Recovery reset to checkpoint before repair attempt 2" in \
        caplog.text


def test_run_review_rejection_empty_reason_retry_and_logs(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: [VerificationResult(
            command="vcmd", passed=True, exit_code=0)])
    monkeypatch.setattr(
        Orchestrator, "_run_review_gate",
        lambda self, audit, mission, checkpoint, evidence=None: {
            "enabled": True, "adapter": "rev",
            "verdict": "request_changes", "reason": ""})
    adapter = _ScriptedAdapter()
    mission = _mission(
        name="rv",
        verification=VerificationSpec(commands=["vcmd"]),
        review=ReviewSpec(enabled=True, required=True,
                          retry_on_rejection=True),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="rvemptyA01")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert report["next_steps"] == [
        "Review gate rejected the change: no reason given"]
    assert len(adapter.prompts) == 3
    repair_prompt = adapter.prompts[2][1]
    assert "--- Failure class: review_rejection ---" in repair_prompt
    assert "no reason given" in repair_prompt
    assert ("Review gate rejected the change; routing back into recovery "
            "(attempt 1/2)") in caplog.text
    assert "Review gate rejected the change: " in caplog.text
    assert "Internal error" not in " ".join(report["next_steps"])


def test_run_failed_repair_send_keeps_agent_failed_status(
        tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    results = iter([
        [VerificationResult(command="vcmd", passed=False, exit_code=1,
                            stderr="boom")],
        [VerificationResult(command="vcmd", passed=True, exit_code=0)],
    ])
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: next(results))
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] <= 2:
            return AgentState(status="completed",
                              logs="PLAN" if count["n"] == 1 else "EXEC")
        return AgentState(status="failed", logs="", error="repair broke")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        name="repairfail",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="repairA001")
    report = orch.run(mission)
    assert report["status"] == "failed"
    assert any("Verification failed after 2 attempts" in s
               for s in report["next_steps"])
    assert len(report["recovery_attempts"]) == 1


# --------------------------------------------------------------------------
# preflight reports, context files, crash-recovery warnings, transient steps
# --------------------------------------------------------------------------


def test_run_dirty_tree_abort_full_report_event_and_error_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    cp = CheckpointInfo(is_git_repo=True, original_head="a" * 40,
                        dirty=True)
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(project): cp})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty", lambda *a, **k: False)
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="dirtyA0001")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(_mission(name="dirty-m"))
    assert report["status"] == "failed"
    assert report["session_id"] == "dirtyA0001"
    assert report["mission_name"] == "dirty-m"
    assert report["adapter"] == "scripted"
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["plan"] == ""
    assert report["checkpoint_info"]["dirty"] is True
    assert report["checkpoint_info"]["original_head"] == "a" * 40
    assert report["next_steps"] == [
        "Working tree is dirty; refusing to start the agent. Commit or "
        f"stash your changes in {project}, or re-run with --allow-dirty."]
    events = _events(project, report)
    dirty = [e for e in events if e["kind"] == "aborted_dirty"]
    assert dirty and dirty[-1]["session_id"] == "dirtyA0001"
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"
    assert ("Aborted: working tree is dirty and allow_dirty is False." in
            caplog.text)
    assert adapter.sessions == []


def test_run_backup_failure_full_report_and_error_log(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(
        orch_mod, "make_file_backup",
        lambda *a, **k: (_ for _ in ()).throw(
            RuntimeError("disk full backing")))
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="bkfailA001")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(_mission(name="backup-m"))
    assert report["status"] == "failed"
    assert report["session_id"] == "bkfailA001"
    assert report["mission_name"] == "backup-m"
    assert report["adapter"] == "scripted"
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["plan"] == ""
    assert report["checkpoint_info"]["is_git_repo"] is False
    assert report["next_steps"] == [
        "disk full backing Fix the backup location or use a git repository "
        "for safe rollback."]
    events = _events(project, report)
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"
    assert "disk full backing" in caplog.text
    assert adapter.sessions == []


def test_run_context_files_invalid_full_report_reasons_and_log(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    adapter = _ScriptedAdapter()
    mission = _mission(
        name="ctxbad",
        context_files=["missing1.txt", "missing2.txt"])
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="ctxbadA001")
    with caplog.at_level("ERROR", logger="tether"):
        report = orch.run(mission)
    reasons = ["context file not found: missing1.txt",
               "context file not found: missing2.txt"]
    assert report["status"] == "failed"
    assert report["session_id"] == "ctxbadA001"
    assert report["mission_name"] == "ctxbad"
    assert report["adapter"] == "scripted"
    assert isinstance(report["started_at"], str) and report["started_at"]
    assert isinstance(report["finished_at"], str) and report["finished_at"]
    assert report["verification_results"] == []
    assert report["recovery_attempts"] == []
    assert report["changed_files"] == []
    assert report["plan"] == ""
    assert report["checkpoint_info"]["is_git_repo"] is False
    assert report["next_steps"] == [
        "Mission aborted: invalid context_files. " + "; ".join(reasons)]
    assert json.loads((Path(report["audit_dir"]) / "report.json").read_text(
        encoding="utf-8")) == report
    events = _events(project, report)
    rejected = [e for e in events if e["kind"] == "context_files_rejected"]
    assert rejected and rejected[-1]["errors"] == reasons
    assert events[-1]["kind"] == "session_end"
    assert events[-1]["status"] == "failed"
    assert "Aborted: invalid context_files (2 issue(s))." in caplog.text
    assert adapter.sessions == []


def test_run_valid_context_files_exact_plan_prompt_embed(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    (project / "notes.txt").write_text("CONTEXT-BODY\n", encoding="utf-8")
    adapter = _ScriptedAdapter()
    mission = _mission(name="ctx", context_files=["notes.txt"])
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="ctxokA0001")
    report = orch.run(mission)
    assert report["status"] == "success"
    expected_summary = (
        "# Mission: ctx\nGoal: g\n\n# Reference context files\n"
        "## Context file: notes.txt (13 bytes)\n"
        "<<<BEGIN notes.txt>>>\nCONTEXT-BODY\n<<<END notes.txt>>>")
    expected_plan = (
        "You are asked to produce a short step-by-step plan for the "
        "following mission. Do not modify any files yet.\n\n"
        f"Mission:\n{expected_summary}")
    plan_file = next((Path(report["audit_dir"]) / "prompts").glob(
        "*-plan.txt"))
    assert plan_file.read_text(encoding="utf-8") == expected_plan
    events = _events(project, report)
    ctx = [e for e in events if e["kind"] == "context_files"][-1]
    assert ctx["files"] == [{"path": "notes.txt", "bytes": 13}]
    assert ctx["total_bytes"] == 13 and ctx["redacted"] is False


def test_run_incomplete_sessions_exact_warning_next_steps_and_log(
        tmp_path, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    root = project / ".tether" / "sessions"
    names = ["20260101-000000-m-aaa11111", "20260101-000000-m-bbb22222"]
    for name in names:
        d = root / name
        d.mkdir(parents=True)
        (d / "events.jsonl").write_text('{"kind": "session_start"}\n',
                                        encoding="utf-8")
    adapter = _ScriptedAdapter()
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions", dry_run=True),
        project, session_id="incomplete1")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(_mission(name="inc"))
    assert report["status"] == "success"
    assert report["next_steps"] == [
        "Incomplete previous session(s) detected (no session_end event): "
        + ", ".join(names)
        + "; inspect manually or prune old sessions with `tether sessions "
          "clean --older-than <duration> --confirm`."]
    assert ("2 incomplete previous session(s) detected (last event is not "
            f"session_end): {', '.join(names)}") in caplog.text
    events = _events(project, report)
    incomplete = [e for e in events
                  if e["kind"] == "incomplete_sessions_detected"]
    assert incomplete and incomplete[-1]["sessions"] == names
    assert adapter.sessions == []


def test_run_transient_retries_record_exact_step_names(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    results = iter([
        [VerificationResult(command="vcmd", passed=False, exit_code=1,
                            stderr="boom")],
        [VerificationResult(command="vcmd", passed=True, exit_code=0)],
    ])
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: next(results))
    replies = [
        AgentState(status="failed", error="rate_limit hit", logs=""),
        AgentState(status="completed", logs="PLAN"),
        AgentState(status="failed", error="connection reset", logs=""),
        AgentState(status="completed", logs="DONE"),
        AgentState(status="failed", error="overloaded", logs=""),
        AgentState(status="completed", logs="FIXED"),
    ]
    adapter = _ScriptedAdapter(
        lambda prompt, session, a: replies.pop(0))
    mission = _mission(
        name="transient",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=2))
    config = TetherConfig(
        audit_dir=".tether/sessions",
        retries=RetriesSpec(max_transient_retries=1,
                            transient_backoff_seconds=0))
    orch = Orchestrator(adapter, config, project,
                        session_id="transA0001")
    with caplog.at_level("WARNING", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert len(report["recovery_attempts"]) == 1
    assert "Transient failure during plan send (retry 1/1)" in caplog.text
    assert "Transient failure during execute send (retry 1/1)" in caplog.text
    assert "Transient failure during repair-1 send (retry 1/1)" in caplog.text
    events = _events(project, report)
    steps = [e["step"] for e in events if e["kind"] == "transient_retry"]
    assert steps == ["plan", "execute", "repair-1"]
    assert len(adapter.prompts) == 6


def test_run_agent_reported_failure_reason_and_forensic_helpers(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    monkeypatch.setattr(
        orch_mod, "run_verification",
        lambda commands, target, **kw: [VerificationResult(
            command="vcmd", passed=True, exit_code=0)])
    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        if count["n"] == 2:
            return AgentState(status="failed", logs="", error=None)
        return AgentState(status="completed", logs="fixed")

    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        name="agentfail",
        verification=VerificationSpec(commands=["vcmd"]),
        recovery=RecoverySpec(max_attempts=2))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="agentfailA1")
    report = orch.run(mission)
    assert report["status"] == "success", report["next_steps"]
    assert len(report["recovery_attempts"]) == 1
    assert report["recovery_attempts"][0]["failing_output"] == \
        "agent reported failure"

    audit = _audit(project, "foreA001")
    (audit.dir / "patch.diff").write_bytes(b"\xffOK")
    cp_git = CheckpointInfo(is_git_repo=True, original_head="abc")
    text = orch._forensic_context(
        audit, cp_git, ["a.py", "b.py"], ["old1.py", "old2.py"])
    assert text == (
        "--- Forensic context ---\n\n"
        "Changed files:\n- a.py\n- b.py\n\n"
        "Changed files at previous attempt:\n- old1.py\n- old2.py\n\n"
        "Latest change artifact (patch.diff):\n\ufffdOK")
    audit_prev_empty = _audit(project, "foreB001")
    text2 = orch._forensic_context(
        audit_prev_empty, cp_git, ["x.py"], [])
    assert text2 == (
        "--- Forensic context ---\n\n"
        "Changed files:\n- x.py\n\n"
        "Changed files at previous attempt:\n- (none)")
    audit_long = _audit(project, "foreC001")
    (audit_long.dir / "patch.diff").write_text("X" * 4100, encoding="utf-8")
    text3 = orch._forensic_context(audit_long, cp_git, ["x"], None)
    assert "truncated 4 characters; full output in audit" in text3

    (project / "changed.txt").write_text("x", encoding="utf-8")
    audit_err = AuditTrail(project, ".tether/sessions", "m", "patchlogA1")
    monkeypatch.setattr(orch_mod, "_git_patch_bytes",
                        lambda p, base: b"diff --git x")
    monkeypatch.setattr(
        orch_mod.Path, "write_bytes",
        lambda self, data: (_ for _ in ()).throw(OSError("patch disk")))
    caplog.clear()
    with caplog.at_level("DEBUG", logger="tether"):
        orch._save_attempt_patch(audit_err, cp_git, 2)
    assert "Per-attempt patch capture failed: patch disk" in caplog.text


def test_auto_probes_transient_retry_step_name(tmp_path, monkeypatch):
    project = tmp_path / "proj"
    project.mkdir()
    calls = {"n": 0}

    def handler(prompt, session, adapter):
        calls["n"] += 1
        if calls["n"] == 1:
            return AgentState(status="failed", error="rate_limit",
                              logs="")
        return AgentState(status="completed", logs="YAML")

    reviewer = _ScriptedAdapter(handler, name="rev")
    orch = Orchestrator(_ScriptedAdapter(), TetherConfig(
        audit_dir=".tether/sessions",
        retries=RetriesSpec(max_transient_retries=1,
                            transient_backoff_seconds=0)),
        project, session_id="autoretA1", reviewer=reviewer)
    monkeypatch.setattr(
        orch_mod, "build_synthesis_prompt",
        lambda goal, artifact, excerpt, max_probes=6: "P")
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [])
    audit = _audit(project, "autoretB1")
    specs, info = orch._synthesize_auto_probes(
        audit, _mission(goal="G"), CheckpointInfo(is_git_repo=False),
        AutoProbesSpec(enabled=True))
    assert specs == [] and info["status"] == "synthesized"
    events = [json.loads(line) for line in
              (audit.dir / "events.jsonl").read_text(
                  encoding="utf-8").splitlines()]
    steps = [e["step"] for e in events if e["kind"] == "transient_retry"]
    assert steps == ["auto-probes"]


def test_run_teeth_detail_write_failure_is_logged_and_swallowed(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    count = {"n": 0}

    def handler(prompt, session, adapter):
        if session.session_id.endswith("-auto-probes"):
            return AgentState(status="completed", logs="yaml")
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (Path(session.project_dir) / "calc.py").write_text(
            "x = 1\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    proof_cmd = f"{sys.executable} -c 'print(\"OK\")'"
    monkeypatch.setattr(
        orch_mod, "parse_generated_probes",
        lambda logs, max_probes: [ProbeSpec(command=proof_cmd,
                                            contains="OK")])
    mutant = MutantResult(file="calc.py", operator="flip_bool",
                          site="1:0", status="survived")
    monkeypatch.setattr(
        orch_mod, "run_mutation_testing",
        lambda spec, targets, target, run_suite, timeout_seconds=600,
        collect_results=None, **kw: (
            collect_results.append(mutant) if collect_results is not None
            else None) or MutationSummary(total=1, survived=1,
                                          kill_rate=0.0))
    orig_write_text = Path.write_text

    def selective_write(self, data, *args, **kwargs):
        if self.name == "autoprobes-teeth.json":
            raise OSError("teeth disk")
        return orig_write_text(self, data, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", selective_write)
    adapter = _ScriptedAdapter(handler)
    mission = _mission(
        name="teethfail",
        verification=VerificationSpec(
            commands=[PASS_CMD],
            auto_probes=AutoProbesSpec(enabled=True, max_mutants=3,
                                       min_teeth_rate=0.5)),
        recovery=RecoverySpec(max_attempts=1))
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), project, session_id="teethB0001")
    with caplog.at_level("DEBUG", logger="tether"):
        report = orch.run(mission)
    assert report["status"] == "failed"
    assert "Teeth detail capture failed: teeth disk" in caplog.text


def test_run_final_workspace_heads_exception_falls_back_and_loop_error(
        tmp_path, monkeypatch):
    main = tmp_path / "main"
    sib = tmp_path / "sib"
    main_base = _git_repo(main)
    _git_repo(sib, {"s.txt": "orig\n"})

    class BadHeads:
        is_git_repo = True
        created = False
        dirty = False
        warning = None
        ref = None
        original_head = main_base

        @property
        def workspace_heads(self):
            raise RuntimeError("heads exploded")

        def model_dump(self):
            return {"is_git_repo": True, "original_head": main_base,
                    "created": False, "dirty": False}

    count = {"n": 0}

    def handler(prompt, session, adapter):
        count["n"] += 1
        if count["n"] == 1:
            return AgentState(status="completed", logs="plan")
        (sib / "new.txt").write_text("new\n", encoding="utf-8")
        return AgentState(status="completed", logs="execute")

    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(main): BadHeads()})
    monkeypatch.setattr(orch_mod, "workspace_is_dirty", lambda *a, **k: False)
    adapter = _ScriptedAdapter(handler)
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"), main, session_id="badheadsA1")
    report = orch.run(_mission(workspace_repos=["../sib"]))
    assert report["status"] == "success", report["next_steps"]
    assert report["changed_files"] == ["sib/new.txt"]

    # Final report loop tolerates one workspace repo raising.
    main2 = tmp_path / "main2"
    sib2 = tmp_path / "sib2"
    main2_base = _git_repo(main2)
    sib2_base = _git_repo(sib2, {"s.txt": "orig\n"})
    cp2 = _CheckpointWithHeads(
        is_git_repo=True, original_head=main2_base,
        workspace_heads={str(sib2.resolve()): sib2_base})

    def changed_by_phase(project, base):
        if project == sib2:
            changed_by_phase.sib_calls += 1
            if changed_by_phase.sib_calls >= 2:
                raise RuntimeError("final sibling diff failed")
            return ["new.txt"]
        return ["main.txt"]

    changed_by_phase.sib_calls = 0
    monkeypatch.setattr(orch_mod, "changed_files_since", changed_by_phase)
    monkeypatch.setattr(
        orch_mod, "workspace_create_checkpoint",
        lambda *a, **k: {str(main2): cp2})
    monkeypatch.setattr(orch_mod, "_git_patch_bytes",
                        lambda p, base: b"diff --git x\n")
    monkeypatch.setattr(orch_mod, "_git_untracked_files", lambda p: [])
    state = {"n": 0}

    def handler2(prompt, session, adapter):
        state["n"] += 1
        if state["n"] == 1:
            return AgentState(status="completed", logs="plan")
        return AgentState(status="completed", logs="execute")

    adapter2 = _ScriptedAdapter(handler2)
    orch2 = Orchestrator(adapter2, TetherConfig(
        audit_dir=".tether/sessions"), main2, session_id="badloopA001")
    report2 = orch2.run(_mission(workspace_repos=["../sib2"]))
    assert report2["status"] == "success", report2["next_steps"]
    assert report2["changed_files"] == ["main.txt"]


def test_run_keyboard_interrupt_on_start_session_reports_cancelled(
        tmp_path, monkeypatch, caplog):
    project = tmp_path / "proj"
    project.mkdir()
    monkeypatch.setattr(orch_mod, "make_file_backup",
                        lambda *a, **k: "fake-backup")
    adapter = _ScriptedAdapter()

    def interrupt_start(project_dir, session_id):
        raise KeyboardInterrupt()

    adapter.start_session = interrupt_start
    orch = Orchestrator(adapter, TetherConfig(
        audit_dir=".tether/sessions"),
        project, session_id="cancstartA1")
    report = orch.run(_mission(name="startcancel"))
    assert report["status"] == "cancelled"
    assert report["next_steps"] == [
        "Interrupted by user; partial changes may exist. Roll back with: "
        f"tether rollback cancstartA1 --project-dir {project}"]
    assert adapter.sessions == [] and adapter.cancelled == []
    events = _events(project, report)
    assert any(e["kind"] == "cancelled" for e in events)
