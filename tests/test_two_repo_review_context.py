"""Reviewer context for a real two-repo Orchestrator run.

The reviewer prompt must carry the mission contract goal, captured primary and
sibling diffs/untracked contents, and verification evidence, while never
embedding unrelated workspace/sibling file contents.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tether.adapters.base import AgentAdapter, SessionInfo
from tether.mission import load_mission
from tether.models import AgentState, TetherConfig
from tether.orchestrator import Orchestrator

GOAL = "TWO-REPO-REVIEW-CONTRACT-GOAL-MARKER"
PRIMARY_DIFF_MARKER = "PRIMARY-CAPTURED-DIFF-MARKER"
PRIMARY_UNTRACKED_MARKER = "PRIMARY-UNTRACKED-CONTENT-MARKER"
SIBLING_DIFF_MARKER = "SIBLING-CAPTURED-DIFF-MARKER"
SIBLING_UNTRACKED_MARKER = "SIBLING-UNTRACKED-CONTENT-MARKER"
VERIFICATION_MARKER = "VERIFICATION-EVIDENCE-COMMAND-MARKER"
UNRELATED_PRIMARY_MARKER = "UNRELATED-PRIMARY-FILE-DO-NOT-EMBED"
UNRELATED_SIBLING_MARKER = "UNRELATED-SIBLING-FILE-DO-NOT-EMBED"
REVIEW_APPROVED = "REVIEW: APPROVE\ntwo-repo context complete"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(repo: Path, files: dict[str, str]) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    payload = {".gitignore": ".tether/\n__pycache__/\n", **files}
    for rel, content in payload.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "tether-test@example.invalid")
    _git(repo, "config", "user.name", "Tether Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")


class _TwoRepoScriptedAdapter(AgentAdapter):
    name = "scripted"
    verified = True

    def __init__(
        self,
        *,
        primary_writes: dict[str, str],
        sibling_writes: dict[str, str],
        review_logs: str = REVIEW_APPROVED,
    ) -> None:
        super().__init__({})
        self.primary_writes = dict(primary_writes)
        self.sibling_writes = dict(sibling_writes)
        self.review_logs = review_logs
        self.review_prompts: list[str] = []
        self._planned = False

    def is_available(self) -> tuple[bool, str]:
        return True, ""

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        if session.session_id.endswith("-review"):
            self.review_prompts.append(prompt)
            return AgentState(status="completed", logs=self.review_logs)
        if not self._planned:
            self._planned = True
            return AgentState(status="completed", logs="plan")
        project = Path(session.project_dir)
        sibling = project.parent / "QED"
        for root, writes in (
            (project, self.primary_writes),
            (sibling, self.sibling_writes),
        ):
            for rel, content in writes.items():
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
        return AgentState(status="completed", logs="done")

    def cancel(self, session: SessionInfo) -> None:
        pass


def test_review_prompt_has_goal_captured_evidence_without_unrelated_files(
    tmp_path: Path,
):
    primary = tmp_path / "tether"
    sibling = tmp_path / "QED"
    _init_repo(
        primary,
        {
            "src/core.py": "VALUE = 1\n",
            "unrelated_primary.txt": UNRELATED_PRIMARY_MARKER + "\n",
        },
    )
    _init_repo(
        sibling,
        {
            "parser.py": "PARSER = 1\n",
            "unrelated_sibling.txt": UNRELATED_SIBLING_MARKER + "\n",
        },
    )
    verify_cmd = (
        f'{sys.executable} -c '
        f"'print(\"{VERIFICATION_MARKER}\")'"
    )
    mission_text = (
        "mission:\n"
        "  name: two-repo-review-context\n"
        "  goal: |\n"
        f"    {GOAL}\n"
        "workspace_repos:\n"
        "  - ../QED\n"
        "verification:\n"
        "  commands:\n"
        f"    - {json.dumps(verify_cmd)}\n"
        "review:\n"
        "  enabled: true\n"
        "  required: true\n"
        "recovery:\n"
        "  max_attempts: 1\n"
        "adapter: mock\n"
    )
    mission_path = primary / "mission.yaml"
    mission_path.write_text(mission_text, encoding="utf-8")
    _git(primary, "add", "mission.yaml")
    _git(primary, "commit", "-q", "-m", "mission")

    adapter = _TwoRepoScriptedAdapter(
        primary_writes={
            "src/core.py": (
                "VALUE = 2\n"
                f"# {PRIMARY_DIFF_MARKER}\n"
            ),
            "notes/primary_untracked.md": (
                f"{PRIMARY_UNTRACKED_MARKER}\n"
            ),
        },
        sibling_writes={
            "parser.py": (
                "PARSER = 2\n"
                f"# {SIBLING_DIFF_MARKER}\n"
            ),
            "new_binding.py": (
                f"{SIBLING_UNTRACKED_MARKER}\n"
            ),
        },
    )
    report = Orchestrator(
        adapter,
        TetherConfig(audit_dir=".tether/sessions"),
        primary,
    ).run(load_mission(mission_path))
    assert report["status"] == "success", report.get("next_steps")
    assert report["review"]["verdict"] == "approve"
    assert len(adapter.review_prompts) == 1
    prompt = adapter.review_prompts[0]

    # Mission contract goal.
    assert GOAL in prompt
    # Captured tracked diffs from both repos.
    assert PRIMARY_DIFF_MARKER in prompt
    assert SIBLING_DIFF_MARKER in prompt
    # Captured untracked file contents from both repos.
    assert PRIMARY_UNTRACKED_MARKER in prompt
    assert SIBLING_UNTRACKED_MARKER in prompt
    # Verification evidence actually executed.
    assert "Verification evidence" in prompt
    assert VERIFICATION_MARKER in prompt
    assert "commands: 1/1 passed" in prompt
    # Unchanged unrelated files are never embedded into the review prompt.
    assert UNRELATED_PRIMARY_MARKER not in prompt
    assert UNRELATED_SIBLING_MARKER not in prompt
