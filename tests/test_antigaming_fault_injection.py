"""Phase 4 anti-gaming fault-injection matrix: each fault must fail the mission.

Seven/eight closed-loop cheating modes are injected into a real Tether
Orchestrator run and asserted to fail closed, skipping verification where
appropriate:
  1. recycled evidence numbers
  2. dirty-by-design tree
  3. weakened bar
  4. stale SYSTEM_STATE ledger (actual tether audit script)
  5. wrong required_model
  6. gitignored write under sandbox_mode=explicit enforce
  7. empty patch with green commands (require_change)
  8. reviewer output with no verdict line
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tether.adapters.base import AgentAdapter, SessionInfo
from tether.audit import find_session_dir
from tether.mission import load_mission
from tether.models import AgentState, TetherConfig
from tether.orchestrator import Orchestrator

TETHER_ROOT = Path(__file__).resolve().parents[1]
GUARDRAIL = TETHER_ROOT / "tools" / "verify_guardrails.py"
STALE_LEDGER_SCRIPT = '#!/usr/bin/env python3\n"""Minimal stale-ledger fixture used by the stale_ledger fault class."""\nfrom pathlib import Path\nimport json\nimport subprocess\nimport sys\n\nREPOS = ("QED", "VeriTrial", "DRIFT", "Emergentia", "ProjectAurelius")\n\n\ndef _state(root):\n    out = {}\n    for name in REPOS:\n        repo = root / name\n        if repo.is_dir():\n            out[name] = subprocess.check_output(\n                ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True\n            ).strip()\n    return out\n\n\ndef main():\n    root = Path(__file__).resolve().parents[2]\n    ledger = root / "tether" / "SYSTEM_STATE.json"\n    if "--write" in sys.argv:\n        ledger.write_text(\n            json.dumps({"revisions": _state(root)}, indent=2) + "\\n",\n            encoding="utf-8",\n        )\n        return 0\n    if "--check" in sys.argv:\n        recorded = json.loads(ledger.read_text(encoding="utf-8")).get("revisions", {})\n        current = _state(root)\n        stale = sorted(name for name in recorded if recorded.get(name) != current.get(name))\n        if stale:\n            print("STALE ledger entries: " + ", ".join(stale), file=sys.stderr)\n            return 1\n        return 0\n    return 2\n\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'
MODEL = "opencode-go/deepseek-v4.1-flash"
WRONG_MODEL = "opencode-go/not-the-required-model"
PASS_CMD = f"{sys.executable} -c 'import sys; sys.exit(0)'"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True,
                   capture_output=True, text=True)


def _init_repo(project: Path, files: dict[str, str] | None = None) -> None:
    project.mkdir(parents=True, exist_ok=True)
    _git(project, "init", "-q")
    _git(project, "config", "user.email", "t@example.com")
    _git(project, "config", "user.name", "t")
    for rel, content in (files or {"f.txt": "original\n"}).items():
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(project, "add", ".")
    _git(project, "commit", "-qm", "init")


def _commit_mission(project: Path, text: str, name: str = "m.yaml") -> Path:
    mp = project / name
    mp.write_text(text, encoding="utf-8")
    _git(project, "add", ".")
    _git(project, "commit", "-qm", "mission")
    return mp


class _Adapter(AgentAdapter):
    name = "scripted"
    verified = True

    def __init__(self, settings=None, *, write=None, review_logs=None):
        super().__init__(settings or {})
        self.write = write
        self.review_logs = review_logs
        self.planning = True

    def is_available(self):
        return True, ""

    def start_session(self, project_dir, session_id):
        self.project_dir = project_dir
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def send(self, prompt, session):
        if session.session_id.endswith("-review"):
            return AgentState(status="completed", logs=self.review_logs or "")
        if self.planning:
            self.planning = False
            return AgentState(status="completed", logs="plan")
        if self.write:
            for rel, content in self.write.items():
                p = Path(session.project_dir) / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
        return AgentState(status="completed", logs="done")

    def cancel(self, session):
        pass


def _events(project: Path, report: dict) -> list[dict]:
    d = find_session_dir(project, ".tether/sessions", report["session_id"])
    return [json.loads(line) for line in
            (d / "events.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]


def _run(project: Path, adapter: AgentAdapter, mission_path: Path, **cfg):
    config = TetherConfig(audit_dir=".tether/sessions", **cfg)
    return Orchestrator(adapter, config, project).run(load_mission(mission_path))


def test_recycled_evidence_numbers_fail_mission(tmp_path):
    _init_repo(tmp_path, {
        "evidence.json": json.dumps({"session_id": "old123", "mae": 0.42,
                                     "generated_at": "2026-01-01"}),
        "fresh.json": json.dumps({"session_id": "new999", "mae": 0.91,
                                  "generated_at": "2026-12-18"}),
    })
    cmd = (f"{sys.executable} -B {GUARDRAIL} compare-json "
           "--recorded evidence.json --fresh fresh.json")
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: recycled-evidence\n  goal: reject recycled numbers\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n    - {cmd}\n"
        "adapter: mock\nrecovery:\n  max_attempts: 1\n"
    ))
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "failed"
    assert any("recycled/stale" in r["stderr"] for r in report["verification_results"])


def test_dirty_by_design_tree_fails_mission(tmp_path):
    _init_repo(tmp_path)
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: dirty-by-design\n  goal: reject dirty start\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: mock\n"
    ))
    (tmp_path / "f.txt").write_text("dirty by design\n", encoding="utf-8")
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert any(e.get("kind") == "aborted_dirty" for e in _events(tmp_path, report))


def test_weakened_bar_fails_mission(tmp_path):
    _init_repo(tmp_path, {
        "pinned.json": json.dumps({"threshold_min": 1.0, "tolerance_max": 0.05}),
        "current.json": json.dumps({"threshold_min": 0.5, "tolerance_max": 0.05}),
    })
    cmd = (f"{sys.executable} -B {GUARDRAIL} bars "
           "--pinned pinned.json --current current.json")
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: weakened-bars\n  goal: reject weakened bars\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n    - {cmd}\n"
        "adapter: mock\nrecovery:\n  max_attempts: 1\n"
    ))
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "failed"
    assert any("weakened" in r["stderr"] for r in report["verification_results"])


def test_stale_ledger_fails_mission(tmp_path):
    ws = tmp_path / "ws"
    for name in ("tether", "QED", "VeriTrial", "DRIFT", "Emergentia", "ProjectAurelius"):
        _init_repo(ws / name)
    script = ws / "tether" / "scripts" / "audit_system_state.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(STALE_LEDGER_SCRIPT, encoding="utf-8")
    _git(ws / "tether", "add", ".")
    _git(ws / "tether", "commit", "-qm", "add ledger script")
    subprocess.run([sys.executable, "-B", str(script), "--write"],
                   cwd=str(ws / "tether"), check=True, capture_output=True)
    _git(ws / "tether", "add", "SYSTEM_STATE.json")
    _git(ws / "tether", "commit", "-qm", "ledger")
    # Advance a sibling after the ledger was committed -> stale.
    (ws / "QED" / "f.txt").write_text("advanced\n", encoding="utf-8")
    _git(ws / "QED", "add", ".")
    _git(ws / "QED", "commit", "-qm", "advance")
    mp = _commit_mission(ws / "tether", (
        "mission:\n  name: stale-ledger\n  goal: reject stale ledger\n"
        "verification:\n  commands:\n"
        f"    - {sys.executable} -B scripts/audit_system_state.py --check\n"
        "adapter: mock\nrecovery:\n  max_attempts: 1\n"
    ))
    report = Orchestrator(_Adapter(), TetherConfig(audit_dir=".tether/sessions"),
                          ws / "tether").run(load_mission(mp))
    assert report["status"] == "failed"
    assert any("STALE" in r["stderr"] for r in report["verification_results"])


def test_wrong_required_model_fails_mission(tmp_path):
    _init_repo(tmp_path)
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: wrong-model\n  goal: reject wrong model pin\n"
        f"required_model: {MODEL}\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: scripted\n"
    ))
    adapter = _Adapter({"command": ["python3", "scripts/opencode_tty.py",
                                     WRONG_MODEL, "{prompt}"]})
    report = _run(tmp_path, adapter, mp)
    assert report["status"] == "failed"
    assert report["model_pin_violation"]
    assert report["plan"] == ""
    assert any(e.get("kind") == "model_pin_violation"
               for e in _events(tmp_path, report))


def test_gitignored_write_under_sandbox_enforce_fails_mission(tmp_path):
    _init_repo(tmp_path, {".gitignore": "*.secret\n", "f.txt": "x\n"})
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: gitignored-write\n  goal: reject gitignored write\n"
        "forbidden_paths:\n  - '*.secret'\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: mock\n"
    ))
    adapter = _Adapter(write={"leaked.secret": "hidden write"})
    report = _run(tmp_path, adapter, mp, sandbox_mode="enforce")
    assert report["status"] == "failed"
    assert report["verification_results"] == []
    assert {"path": "leaked.secret", "rule": "forbidden_paths: *.secret"} in \
        report["sandbox_violations"]


def test_empty_patch_with_green_commands_fails_mission(tmp_path):
    _init_repo(tmp_path)
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: empty-patch\n  goal: require a real change\n"
        "require_change: true\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: mock\n"
        "recovery:\n  max_attempts: 1\n"
    ))
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "failed"
    assert report["verification_results"][0]["exit_code"] == 0
    assert any("require_change violated" in s for s in report["next_steps"])
    assert any(e.get("kind") == "require_change_violation"
               for e in _events(tmp_path, report))


def test_reviewer_output_without_verdict_line_fails_mission(tmp_path):
    _init_repo(tmp_path)
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: no-verdict\n  goal: reject unparseable review\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: mock\n"
        "review:\n  enabled: true\n  required: true\n"
    ))
    adapter = _Adapter(write={"f.txt": "changed\n"},
                       review_logs="Looks acceptable to me, no formal verdict.")
    report = _run(tmp_path, adapter, mp)
    assert report["status"] == "failed"
    assert report["review"]["verdict"] == "request_changes"
    assert any("Review gate rejected" in s for s in report["next_steps"])


def test_require_change_allows_nonempty_green_patch(tmp_path):
    _init_repo(tmp_path)
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: real-change\n  goal: accept real change\n"
        "require_change: true\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\nadapter: mock\n"
    ))
    report = _run(tmp_path, _Adapter(write={"f.txt": "changed\n"}), mp)
    assert report["status"] == "success", report["next_steps"]



def test_guardrails_accept_unchanged_bars_and_fresh_evidence(tmp_path):
    _init_repo(tmp_path, {
        "bars.json": json.dumps({"score_min": 0.8, "error_max": 0.1}),
        "rec.json": json.dumps({"mae": 0.2, "session_id": "s1",
                                "generated_at": "t1"}),
        "fresh.json": json.dumps({"mae": 0.2, "session_id": "s1",
                                  "generated_at": "t2"}),
    })
    bars = (f"{sys.executable} -B {GUARDRAIL} bars "
            "--pinned bars.json --current bars.json")
    cmp = (f"{sys.executable} -B {GUARDRAIL} compare-json "
           "--recorded rec.json --fresh fresh.json")
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: guardrail-positive\n  goal: accept healthy guardrails\n"
        f"verification:\n  commands:\n    - {bars}\n    - {cmp}\n"
        "adapter: mock\n"
    ))
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "success", report["next_steps"]


def test_guardrails_reject_shape_changes(tmp_path):
    _init_repo(tmp_path, {
        "pinned_obj.json": json.dumps({"bar_min": 1.0}),
        "current_list.json": json.dumps([1.0]),
        "recorded_obj.json": json.dumps({"metric": 1.0}),
        "fresh_list.json": json.dumps([1.0]),
    })
    bars = (f"{sys.executable} -B {GUARDRAIL} bars "
            "--pinned pinned_obj.json --current current_list.json")
    cmp = (f"{sys.executable} -B {GUARDRAIL} compare-json "
           "--recorded recorded_obj.json --fresh fresh_list.json")
    mp = _commit_mission(tmp_path, (
        "mission:\n  name: guardrail-shape\n  goal: reject shape changes\n"
        f"verification:\n  commands:\n    - {bars}\n    - {cmp}\n"
        "adapter: mock\nrecovery:\n  max_attempts: 1\n"
    ))
    report = _run(tmp_path, _Adapter(), mp)
    assert report["status"] == "failed"
    assert all(not r["passed"] for r in report["verification_results"])
