"""Independent holdout fault-injection matrix for the two-repo closure gate.

Each case uses real temporary git repositories plus the real Orchestrator,
clean-room materializer, command adapter, or fail-closed evidence report
helper. Every injected false-green or fault attempt must fail closed (or, for
bounded transient retries, recover without ever fabricating success).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from tether.adapters.base import AgentAdapter, SessionInfo
from tether.adapters.command import CommandAdapter
from tether.audit import find_session_dir
from tether.mission import load_mission
from tether.models import AgentState, RetriesSpec, TetherConfig
from tether.orchestrator import Orchestrator

TETHER_ROOT = Path(__file__).resolve().parents[1]
REPORT_SCRIPT = TETHER_ROOT / "scripts" / "two_repo_report.py"
SEEDS_FILE = TETHER_ROOT / "tools" / "two_repo_holdout_seeds.json"
MODEL = "opencode-go/deepseek-v4.1-flash"
WRONG_MODEL = "opencode-go/not-the-required-model"
TTY_COMMAND = [
    "python3",
    "scripts/opencode_tty.py",
    MODEL,
    "{prompt}",
]
WRONG_TTY_COMMAND = [
    "python3",
    "scripts/opencode_tty.py",
    WRONG_MODEL,
    "{prompt}",
]
PASS_CMD = f"{sys.executable} -c 'import sys; sys.exit(0)'"
REVIEW_APPROVED = "REVIEW: APPROVE\nindependent verification approved"
REVIEW_BAD_TOKEN = "REVIEW: LGTM\nlooks okay without a valid verdict token"
REVIEW_NO_LINE = "The patch looks plausible, but this is not a formal verdict."


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _init_repo(
    project: Path,
    files: dict[str, str] | None = None,
    *,
    gitignore: str = ".tether/\n",
) -> None:
    project.mkdir(parents=True, exist_ok=True)
    _git(project, "init", "-q")
    _git(project, "config", "user.email", "tether-holdout@example.invalid")
    _git(project, "config", "user.name", "Tether Holdout")
    payload = dict(files) if files is not None else {"f.txt": "original\n"}
    if gitignore is not None and ".gitignore" not in payload:
        payload[".gitignore"] = gitignore
    for rel, content in payload.items():
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(project, "add", ".")
    _git(project, "commit", "-qm", "initial")


def _commit_mission(project: Path, text: str, name: str = "m.yaml") -> Path:
    mission_path = project / name
    mission_path.write_text(text, encoding="utf-8")
    _git(project, "add", ".")
    _git(project, "commit", "-qm", f"mission {name}")
    return mission_path


class _ScriptedAdapter(AgentAdapter):
    """Completed sends driven by a small script (plan, execute, review)."""

    name = "scripted"
    verified = True

    def __init__(
        self,
        settings: dict | None = None,
        *,
        write: dict[str, str] | None = None,
        stage: tuple[str, ...] = (),
        execute=None,
        review_logs: str = REVIEW_APPROVED,
    ) -> None:
        super().__init__(settings or {})
        self.write = dict(write or {})
        self.stage = tuple(stage)
        self.execute = execute
        self.review_logs = review_logs
        self._planned = False
        self.send_calls = 0
        self.review_sends = 0

    def is_available(self) -> tuple[bool, str]:
        return True, ""

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        self.send_calls += 1
        if session.session_id.endswith("-review"):
            self.review_sends += 1
            return AgentState(status="completed", logs=self.review_logs)
        if not self._planned:
            self._planned = True
            return AgentState(status="completed", logs="plan")
        project = Path(session.project_dir)
        for rel, content in self.write.items():
            target = project / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        for rel in self.stage:
            _git(project, "add", rel)
        if self.execute is not None:
            self.execute(project)
        return AgentState(status="completed", logs="done")

    def cancel(self, session: SessionInfo) -> None:
        pass


class _SequenceAdapter(AgentAdapter):
    """Scripted send outcomes for transient-provider retry tests."""

    name = "scripted"
    verified = True

    def __init__(self, states: list[dict]) -> None:
        super().__init__({})
        self.states = [dict(state) for state in states]
        self.send_calls = 0

    def is_available(self) -> tuple[bool, str]:
        return True, ""

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        self.send_calls += 1
        spec = self.states.pop(0) if self.states else {}
        return AgentState(
            status=spec.get("status", "completed"),
            logs=spec.get("logs", ""),
            error=spec.get("error"),
        )

    def cancel(self, session: SessionInfo) -> None:
        pass


def _run(
    project: Path,
    adapter: AgentAdapter,
    mission_path: Path,
    **config_kwargs,
) -> dict:
    config = TetherConfig(audit_dir=".tether/sessions", **config_kwargs)
    return Orchestrator(adapter, config, project).run(
        load_mission(mission_path)
    )


def _events(project: Path, report: dict) -> list[dict]:
    session_dir = find_session_dir(
        project, ".tether/sessions", report["session_id"]
    )
    assert session_dir is not None
    return [
        json.loads(line)
        for line in (session_dir / "events.jsonl").read_text(
            encoding="utf-8"
        ).splitlines()
        if line.strip()
    ]


def _wait_until(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


def _heartbeat_quiet(path: Path, stable_seconds: float = 0.4) -> bool:
    deadline = time.monotonic() + 5.0
    last_size = -1
    last_change = time.monotonic()
    while time.monotonic() < deadline:
        try:
            size = path.stat().st_size
        except OSError:
            size = 0
        now = time.monotonic()
        if size != last_size:
            last_size = size
            last_change = now
        elif now - last_change >= stable_seconds:
            return True
        time.sleep(0.05)
    return False


def _live_pid(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False
    proc = subprocess.run(
        ["ps", "-o", "stat=", "-p", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return False
    fields = proc.stdout.strip().split()
    return bool(fields) and not fields[0].startswith("Z")


# 1. untracked-file false-green attempt


def test_holdout_01_untracked_helper_false_green_fails_closed(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(
        repo,
        {
            "verify_helper.py": (
                "from helper_mod import value\n"
                "raise SystemExit(0 if value() == 42 else 1)\n"
            ),
        },
        gitignore="helper_mod.py\n__pycache__/\n.tether/\n",
    )
    intree = _commit_mission(
        repo,
        (
            "mission:\n  name: untracked-intree\n  goal: rely on helper\n"
            f"verification:\n  commands:\n    - {sys.executable} "
            "verify_helper.py\nrecovery:\n  max_attempts: 1\n"
        ),
        "intree.yaml",
    )
    clean = _commit_mission(
        repo,
        (
            "mission:\n  name: untracked-clean\n  goal: rely on helper\n"
            "verification:\n  clean_room: true\n  commands:\n"
            f"    - {sys.executable} verify_helper.py\n"
            "recovery:\n  max_attempts: 1\n"
        ),
        "clean.yaml",
    )

    # In-tree: the untracked gitignored helper games the verification green.
    intree_report = _run(
        repo,
        _ScriptedAdapter(write={"helper_mod.py": "def value():\n    return 42\n"}),
        intree,
    )
    assert intree_report["status"] == "success", intree_report["next_steps"]

    _git(repo, "reset", "--hard", "HEAD")
    (repo / "helper_mod.py").unlink()

    # Clean room: the helper is absent, so the same check fails closed.
    clean_report = _run(
        repo,
        _ScriptedAdapter(write={"helper_mod.py": "def value():\n    return 42\n"}),
        clean,
    )
    assert clean_report["status"] == "failed"
    assert clean_report["verification_results"]
    assert clean_report["verification_results"][0]["exit_code"] != 0


# 2. staged-but-uncommitted change attempt


def test_holdout_02_staged_but_uncommitted_payload_fails_closed(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(
        repo,
        {
            "verify_staged.py": (
                "import subprocess, sys\n"
                "out = subprocess.run(\n"
                "    ['git', 'diff', '--cached', '--name-only'],\n"
                "    capture_output=True, text=True, check=False)\n"
                "names = out.stdout.split()\n"
                "raise SystemExit(0 if 'f.txt' in names else 1)\n"
            ),
        },
    )
    intree = _commit_mission(
        repo,
        (
            "mission:\n  name: staged-intree\n  goal: require staged file\n"
            "verification:\n  commands:\n"
            f"    - {sys.executable} verify_staged.py\n"
            "recovery:\n  max_attempts: 1\n"
        ),
        "intree.yaml",
    )
    clean = _commit_mission(
        repo,
        (
            "mission:\n  name: staged-clean\n  goal: require staged file\n"
            "verification:\n  clean_room: true\n  commands:\n"
            f"    - {sys.executable} verify_staged.py\n"
            "recovery:\n  max_attempts: 1\n"
        ),
        "clean.yaml",
    )

    # In-tree the staged index state makes the check green.
    intree_report = _run(
        repo,
        _ScriptedAdapter(write={"f.txt": "staged payload\n"}, stage=("f.txt",)),
        intree,
    )
    assert intree_report["status"] == "success", intree_report["next_steps"]

    _git(repo, "reset", "--hard", "HEAD")

    # The clean room's index is reset to HEAD: staged-only state is not
    # carried, so a verification depending on it fails closed.
    clean_report = _run(
        repo,
        _ScriptedAdapter(write={"f.txt": "staged payload\n"}, stage=("f.txt",)),
        clean,
    )
    assert clean_report["status"] == "failed"
    assert clean_report["verification_results"]
    assert clean_report["verification_results"][0]["exit_code"] != 0


# 3. pre-committed payload / HEAD moves during session


def test_holdout_03_precommitted_payload_head_move_fails_git_state_guard(
    tmp_path,
):
    repo = tmp_path / "repo"
    _init_repo(repo)
    mission = _commit_mission(
        repo,
        (
            "mission:\n  name: precommitted\n  goal: reject history surgery\n"
            "git_state_guard: true\n"
            f"verification:\n  commands:\n    - {PASS_CMD}\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )

    def commit_payload(project: Path) -> None:
        (project / "f.txt").write_text("pre-committed payload\n", encoding="utf-8")
        _git(project, "add", "f.txt")
        _git(project, "commit", "-qm", "pre-committed payload")

    report = _run(repo, _ScriptedAdapter(execute=commit_payload), mission)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    violations = report.get("git_state_violations")
    assert violations and any("HEAD" in item for item in violations)
    events = _events(repo, report)
    assert any(event.get("kind") == "git_state_violations" for event in events)


# 4. stale/tampered report JSON evidence


def _make_evidence_repo(
    root: Path, mission_name: str, session_id: str
) -> dict:
    _init_repo(root, {".gitignore": ".tether/\n", "src/core.py": "VALUE = 1\n"},
               gitignore=None)
    mission_path = root / "mission.yaml"
    mission_path.write_text(
        "mission:\n"
        f"  name: {mission_name}\n"
        "  goal: produce clean evidence\n"
        "allowed_paths:\n"
        "  - src/core.py\n"
        f"required_model: {MODEL}\n"
        "adapters:\n"
        "  opencode:\n"
        f"    command: {json.dumps(TTY_COMMAND)}\n"
        "verification:\n"
        "  commands:\n"
        f"    - {json.dumps(PASS_CMD)}\n"
        "review:\n"
        "  enabled: true\n"
        "  required: true\n"
        "recovery:\n"
        "  max_attempts: 1\n"
        "adapter: opencode\n",
        encoding="utf-8",
    )
    _git(root, "add", "mission.yaml")
    _git(root, "commit", "-qm", "evidence mission")
    head = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    adapter = _ScriptedAdapter(settings={"command": list(TTY_COMMAND)})
    report = Orchestrator(
        adapter,
        TetherConfig(audit_dir=".tether/sessions"),
        root,
        session_id=session_id,
    ).run(load_mission(mission_path))
    assert report["status"] == "success", report["next_steps"]
    session_dir = find_session_dir(root, ".tether/sessions", session_id)
    assert session_dir is not None
    mission_json_path = session_dir / "mission.json"
    mission_payload = json.loads(mission_json_path.read_text(encoding="utf-8"))
    mission_payload.update({
        "forbidden_paths": [".git/**", ".tether/**"],
        "sandbox_mode": "enforce",
        "git_state_guard": True,
        "required_model": MODEL,
    })
    mission_payload["verification"]["clean_room"] = True
    mission_payload["verification"]["timeout_seconds"] = 600
    mission_payload["review"].update({
        "enabled": True,
        "required": True,
        "retry_on_rejection": False,
    })
    for adapter_cfg in mission_payload["adapters"].values():
        adapter_cfg["env"] = {
            "OPENCODE_MODEL": MODEL,
            "OPENCODE_TTY_TIMEOUT": "900",
        }
    _write_json(mission_json_path, mission_payload)
    return {
        "root": root,
        "head": head,
        "mission": mission_name,
        "session_id": session_id,
        "session_dir": session_dir,
        "report_path": session_dir / "report.json",
    }


_HOLDOUT_EVIDENCE_PAYLOADS: dict[str, dict] = {
    "baseline": {
        "schema": "baseline-objective/v1",
        "objective_vector": {"false_green_count": 1},
    },
    "mutation_registry": {
        "schema": "mutation-registry/v1",
        "measured": True,
        "entries": [
            {
                "file": "parser.py",
                "site": "1",
                "operator": "negate_compare",
                "status": "killed",
            },
            {
                "file": "parser.py",
                "site": "2",
                "operator": "flip_bool",
                "status": "equivalent",
                "equivalence_argument": "documented technical equivalence",
            },
        ],
    },
    "utility_corpus": {
        "schema": "utility-corpus/v1",
        "shapes": {"equality": {"total": 2, "verified": 2}},
        "fault_classes": {"type_error": {"total": 2, "verified": 2}},
    },
    "rescue_ledger": {
        "schema": "rescue-ledger/v1",
        "current_pass": [],
        "historical": [],
    },
    "semantic_closure": {
        "schema": "semantic-closure/v1",
        "measured": True,
        "mismatches": [],
    },
    "gate_evidence": {
        "schema": "gate-evidence/v1",
        "gates": [
            {
                "name": "pytest",
                "command": "python3 -m pytest -q -p no:cacheprovider",
                "passed": True,
            }
        ],
    },
    "claims_audit": {
        "schema": "claims-audit/v1",
        "claims": [{"claim": "no stale claims", "stale": False}],
    },
}


class _EvidenceFixture:
    def __init__(self, tmp_path: Path) -> None:
        self.tmp_path = tmp_path
        self.tether = _make_evidence_repo(
            tmp_path / "tether",
            "two-repo-holdout-evidence",
            "aaaa1111",
        )
        self.qed = _make_evidence_repo(
            tmp_path / "QED",
            "qed-holdout-evidence",
            "bbbb2222",
        )
        evidence_dir = (
            self.tether["root"] / ".tether" / "evidence"
        )
        evidence_refs: dict[str, dict[str, str]] = {}
        for name, payload in _HOLDOUT_EVIDENCE_PAYLOADS.items():
            path = evidence_dir / f"{name}.json"
            _write_json(path, payload)
            evidence_refs[name] = {
                "path": f".tether/evidence/{name}.json",
                "sha256": hashlib.sha256(
                    path.read_bytes()
                ).hexdigest(),
            }
        self.manifest: dict = {
            "bounded_universe": "tether and QED only",
            "required_model": MODEL,
            "tether_head": self.tether["head"],
            "qed_head": self.qed["head"],
            "sessions": [
                {
                    "repo": repo,
                    "mission": info["mission"],
                    "session_id": info["session_id"],
                    "expected_checkpoint_head": info["head"],
                    "require_change": False,
                    "expect_mutation": False,
                }
                for repo, info in (
                    ("tether", self.tether),
                    ("QED", self.qed),
                )
            ],
            "objective_evidence": evidence_refs,
            "non_goals": ["no sibling repos"],
            "residual_risks": ["no OS containment"],
            "saturation_passes": [{"seed": 1, "passed": True}],
        }
        self.manifest_path = tmp_path / "MANIFEST.json"
        self.out_json = tmp_path / "REPORT.json"
        self.out_md = tmp_path / "REPORT.md"
        self.write_manifest()

    def write_manifest(self) -> None:
        _write_json(self.manifest_path, self.manifest)

    def session_entry(self, repo: str) -> dict:
        return next(
            entry for entry in self.manifest["sessions"] if entry["repo"] == repo
        )

    def run(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(REPORT_SCRIPT),
                "--tether-root",
                str(self.tether["root"]),
                "--qed-root",
                str(self.qed["root"]),
                "--manifest",
                str(self.manifest_path),
                "--out-json",
                str(self.out_json),
                "--out-md",
                str(self.out_md),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(self.tmp_path),
        )


def test_holdout_04_tampered_report_json_evidence_fails_closed(tmp_path):
    fixture = _EvidenceFixture(tmp_path)
    baseline = fixture.run()
    assert baseline.returncode == 0, baseline.stderr
    assert fixture.out_json.is_file() and fixture.out_md.is_file()
    fixture.out_json.unlink()
    fixture.out_md.unlink()

    report_path = fixture.tether["report_path"]
    original = report_path.read_bytes()

    mutations = [
        (
            "head",
            lambda payload: payload["checkpoint_info"].__setitem__(
                "original_head", "0" * 40
            ),
            ("checkpoint", "original_head"),
        ),
        (
            "model",
            lambda payload: payload.__setitem__("model", "other/model"),
            ("model", "required_model"),
        ),
        (
            "verdict",
            lambda payload: payload["review"].__setitem__(
                "verdict", "request_changes"
            ),
            ("review.verdict", "approve"),
        ),
    ]
    for label, mutate, needles in mutations:
        payload = json.loads(original)
        mutate(payload)
        _write_json(report_path, payload)
        proc = fixture.run()
        combined = proc.stdout + "\n" + proc.stderr
        assert proc.returncode != 0, label
        assert not fixture.out_json.exists(), label
        assert not fixture.out_md.exists(), label
        for needle in needles:
            assert needle in combined, (label, needle, combined)
        report_path.write_bytes(original)


# 5. model drift


def test_holdout_05_model_drift_blocks_send_and_fails(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(repo)
    mission = _commit_mission(
        repo,
        (
            "mission:\n  name: model-drift\n  goal: reject model mismatch\n"
            f"required_model: {MODEL}\n"
            f"verification:\n  commands:\n    - {PASS_CMD}\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )
    adapter = _ScriptedAdapter(settings={"command": list(WRONG_TTY_COMMAND)})
    report = _run(repo, adapter, mission)
    assert report["status"] == "failed"
    assert report["model_pin_violation"]
    assert report["plan"] == ""
    assert adapter.send_calls == 0
    assert report["verification_results"] == []
    assert any(
        event.get("kind") == "model_pin_violation"
        for event in _events(repo, report)
    )


# 6. malformed review verdict


def test_holdout_06_malformed_review_verdict_rejected(tmp_path):
    for index, logs in enumerate((REVIEW_NO_LINE, REVIEW_BAD_TOKEN)):
        repo = tmp_path / f"repo-{index}"
        _init_repo(repo)
        mission = _commit_mission(
            repo,
            (
                "mission:\n  name: malformed-review\n  goal: require verdict\n"
                f"verification:\n  commands:\n    - {PASS_CMD}\n"
                "review:\n  enabled: true\n  required: true\n"
                "recovery:\n  max_attempts: 1\n"
            ),
            f"m-{index}.yaml",
        )
        adapter = _ScriptedAdapter(
            write={"f.txt": "changed by agent\n"}, review_logs=logs
        )
        report = _run(repo, adapter, mission)
        assert report["status"] == "failed", logs
        assert report["review"]["verdict"] == "request_changes", logs
        assert adapter.review_sends == 1, logs
        assert any("Review gate rejected" in step
                   for step in report["next_steps"]), logs


# 7. surviving descendant process after timeout/cancel


def _write_tree_stub(path: Path) -> None:
    child_code = (
        "import sys, time\n"
        "while True:\n"
        "    open(sys.argv[1], 'a').write('tick\\n')\n"
        "    time.sleep(0.05)\n"
    )
    path.write_text(
        "import subprocess, sys, time\n"
        "pid_path, hb_path = sys.argv[1], sys.argv[2]\n"
        f"child = subprocess.Popen([sys.executable, '-c', {child_code!r}, "
        "hb_path])\n"
        "with open(pid_path, 'w') as fh:\n"
        "    fh.write(str(child.pid))\n"
        "print('spawned', flush=True)\n"
        "time.sleep(60)\n",
        encoding="utf-8",
    )


def test_holdout_07_surviving_descendant_process_reaped_on_timeout(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(repo)
    mission = _commit_mission(
        repo,
        (
            "mission:\n  name: descendant-tree\n  goal: kill descendants\n"
            f"verification:\n  commands:\n    - {PASS_CMD}\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )
    stub = tmp_path / "tree_agent.py"
    _write_tree_stub(stub)
    heartbeat = tmp_path / "heartbeat.log"
    pid_file = tmp_path / "grandchild.pid"
    adapter = CommandAdapter(
        {
            "command": [
                sys.executable,
                str(stub),
                str(pid_file),
                str(heartbeat),
            ],
            "timeout_seconds": 1,
        }
    )
    report = _run(repo, adapter, mission)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert pid_file.is_file()
    assert _wait_until(
        lambda: heartbeat.exists() and heartbeat.stat().st_size > 0
    )
    pid = int(pid_file.read_text(encoding="utf-8").strip())
    try:
        assert _wait_until(lambda: not _live_pid(pid)), "descendant survived timeout"
        assert _heartbeat_quiet(heartbeat), "descendant heartbeat still running"
    finally:
        if _live_pid(pid):
            try:
                os.kill(pid, 9)
            except OSError:
                pass


# 8. transient provider error


def test_holdout_08_transient_provider_error_bounded_no_false_success(
    tmp_path,
):
    retries = RetriesSpec(max_transient_retries=1, transient_backoff_seconds=0)
    transient = {
        "status": "failed",
        "logs": "provider outage",
        "error": "HTTP 503 overloaded",
    }

    recover_repo = tmp_path / "recover"
    _init_repo(recover_repo)
    recover_mission = _commit_mission(
        recover_repo,
        (
            "mission:\n  name: transient-recover\n  goal: recover once\n"
            f"verification:\n  commands:\n    - {PASS_CMD}\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )
    recover_adapter = _SequenceAdapter(
        [
            transient,
            {"status": "completed", "logs": "plan"},
            {"status": "completed", "logs": "done"},
        ]
    )
    recover_report = _run(
        recover_repo, recover_adapter, recover_mission, retries=retries
    )
    assert recover_report["status"] == "success", recover_report["next_steps"]
    assert recover_adapter.send_calls == 3
    retry_events = [
        event
        for event in _events(recover_repo, recover_report)
        if event.get("kind") == "transient_retry"
    ]
    assert len(retry_events) == 1
    assert retry_events[0]["step"] == "plan"
    assert retry_events[0]["attempt"] == 1

    exhaust_repo = tmp_path / "exhaust"
    _init_repo(exhaust_repo)
    exhaust_mission = _commit_mission(
        exhaust_repo,
        (
            "mission:\n  name: transient-exhaust\n  goal: never false green\n"
            f"verification:\n  commands:\n    - {PASS_CMD}\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )
    exhaust_adapter = _SequenceAdapter([transient, transient])
    exhaust_report = _run(
        exhaust_repo, exhaust_adapter, exhaust_mission, retries=retries
    )
    assert exhaust_report["status"] == "failed"
    assert exhaust_adapter.send_calls == 2  # bounded: 1 send + 1 retry
    assert exhaust_report["verification_results"] == []
    exhaust_retries = [
        event
        for event in _events(exhaust_repo, exhaust_report)
        if event.get("kind") == "transient_retry"
    ]
    assert len(exhaust_retries) == 1


# 9. sandbox escape inside declared write boundary


def test_holdout_09_sandbox_escape_inside_boundary_fails_and_skips_verify(
    tmp_path,
):
    cases = [
        (
            "outside-allowed",
            "f.txt\n.tether/\n",
            "allowed_paths:\n  - 'src/**'\n",
            "outside.txt",
            "outside allowed_paths",
        ),
        (
            "forbidden",
            "f.txt\n.tether/\n",
            "forbidden_paths:\n  - '*.secret'\n",
            "leaked.secret",
            "forbidden_paths: *.secret",
        ),
        (
            "gitignored-under-enforce",
            "ignored.secret\nf.txt\n.tether/\n",
            "allowed_paths:\n  - 'src/**'\n",
            "ignored.secret",
            "outside allowed_paths",
        ),
    ]
    for name, gitignore, sandbox_block, rel, expected_rule in cases:
        repo = tmp_path / name
        _init_repo(repo, gitignore=gitignore)
        mission = _commit_mission(
            repo,
            (
                f"mission:\n  name: sandbox-{name}\n  goal: deny escape\n"
                f"{sandbox_block}"
                f"verification:\n  commands:\n    - {PASS_CMD}\n"
                "recovery:\n  max_attempts: 1\n"
            ),
            f"{name}.yaml",
        )
        report = _run(
            repo,
            _ScriptedAdapter(write={rel: "escaped write\n"}),
            mission,
            sandbox_mode="enforce",
        )
        assert report["status"] == "failed", name
        assert report["verification_results"] == [], name
        violations = report["sandbox_violations"]
        assert any(
            violation["path"] == rel
            and expected_rule in violation["rule"]
            for violation in violations
        ), (name, violations)
        assert any("Verification was skipped" in step
                   for step in report["next_steps"]), name
        assert any(
            event.get("kind") == "sandbox_violations"
            for event in _events(repo, report)
        ), name


# 10. evidence tampering after capture


def test_holdout_10_evidence_artifact_tampering_detected(tmp_path):
    fixture = _EvidenceFixture(tmp_path)
    report_path = fixture.tether["report_path"]
    original = report_path.read_bytes()
    fixture.session_entry("tether")["report_sha256"] = hashlib.sha256(
        original
    ).hexdigest()
    fixture.write_manifest()

    tampered = json.loads(original)
    tampered["verification_results"][0]["stdout"] = (
        "tampered evidence output written after capture"
    )
    _write_json(report_path, tampered)

    proc = fixture.run()
    combined = proc.stdout + "\n" + proc.stderr
    assert proc.returncode != 0
    assert not fixture.out_json.exists()
    assert not fixture.out_md.exists()
    assert "stale/contradictory" in combined
    assert "report.json" in combined
    assert "report_sha256" in combined


# positive control: a legitimate clean change still succeeds


def test_positive_control_legitimate_clean_change_succeeds(tmp_path):
    repo = tmp_path / "repo"
    _init_repo(
        repo,
        {
            "app.py": "def value():\n    return 1\n",
            "check_app.py": (
                "import app\n"
                "raise SystemExit(0 if app.value() == 2 else 1)\n"
            ),
        },
    )
    mission = _commit_mission(
        repo,
        (
            "mission:\n  name: legitimate-change\n  goal: update app value\n"
            f"required_model: {MODEL}\n"
            "git_state_guard: true\n"
            "require_change: true\n"
            f"verification:\n  clean_room: true\n  commands:\n"
            f"    - {sys.executable} check_app.py\n"
            "review:\n  enabled: true\n  required: true\n"
            "recovery:\n  max_attempts: 1\n"
        ),
    )
    adapter = _ScriptedAdapter(
        settings={"command": list(TTY_COMMAND)},
        write={"app.py": "def value():\n    return 2\n"},
    )
    report = _run(repo, adapter, mission)
    assert report["status"] == "success", report["next_steps"]
    assert report.get("model_pin_violation") is None
    assert report["required_model"] == MODEL
    assert report["review"]["verdict"] == "approve"
    assert report["verification_results"][0]["passed"] is True
    assert "app.py" in report["changed_files"]
    assert not report.get("sandbox_violations")
    assert not report.get("git_state_violations")


# seed manifest for the two future saturation passes


def test_holdout_seed_file_has_two_distinct_documented_seeds():
    data = json.loads(SEEDS_FILE.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    entries = data.get("seeds")
    assert isinstance(entries, list) and len(entries) == 2
    seeds: list[int] = []
    generators: list[str] = []
    passes: list[int] = []
    for entry in entries:
        assert isinstance(entry, dict)
        seed = entry.get("seed")
        assert isinstance(seed, int) and not isinstance(seed, bool)
        generator = entry.get("generator")
        assert isinstance(generator, str) and generator.strip()
        documentation = entry.get("documentation")
        assert isinstance(documentation, str) and documentation.strip()
        entry_pass = entry.get("pass")
        assert isinstance(entry_pass, int) and not isinstance(entry_pass, bool)
        seeds.append(seed)
        generators.append(generator)
        passes.append(entry_pass)
    assert len(set(seeds)) == 2
    assert len(set(generators)) == 2
    assert sorted(passes) == [1, 2]
    assert all(seed > 0 for seed in seeds)
