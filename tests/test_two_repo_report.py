"""Fast deterministic tests for scripts/two_repo_report.py.

All fixtures are synthetic tmp git repositories with ignored ``.tether``
session directories. Failure tests assert nonzero exit, no output files, and
an error naming the disagreeing session/field/artifact.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

TETHER_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = TETHER_ROOT / "scripts" / "two_repo_report.py"
COMPLEXITY_SCRIPT = (
    TETHER_ROOT / "scripts" / "complexity_accounting.py"
)
REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
TTY_COMMAND = [
    "python3",
    "scripts/opencode_tty.py",
    REQUIRED_MODEL,
    "{prompt}",
]


def _load_complexity_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "complexity_accounting_two_repo_report_test",
        COMPLEXITY_SCRIPT,
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


COMPLEXITY = _load_complexity_module()


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, (
        f"git {' '.join(args)} failed in {repo}: {proc.stderr}\n{proc.stdout}"
    )
    return proc.stdout.strip()


def _init_git_repo(repo: Path, files: dict[str, str]) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    all_files = {".gitignore": ".tether/\n", **files}
    for rel, content in all_files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "tether-test@example.invalid")
    _git(repo, "config", "user.name", "Tether Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    return _git(repo, "rev-parse", "HEAD")


def _commit_file(repo: Path, rel: str, content: str, message: str) -> str:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


class TwoRepoFixture:
    """Positive-control synthetic two-repo evidence set."""

    def __init__(self, tmp_path: Path) -> None:
        self.tmp_path = tmp_path
        self.tether_root = tmp_path / "tether"
        self.qed_root = tmp_path / "QED"
        self.tether_head = _init_git_repo(
            self.tether_root, {"src/core.py": "VALUE = 1\n"}
        )
        self.qed_head = _init_git_repo(
            self.qed_root, {"parser.py": "VALUE = 1\n"}
        )
        self.sessions: dict[str, dict[str, Any]] = {}
        self._make_session(
            "tether",
            mission="two-repo-03-evidence-report",
            session_id="aaaa11112222",
            head=self.tether_head,
            require_change=True,
            expect_mutation=True,
            with_mutation=True,
            send_count=3,
        )
        self._make_session(
            "QED",
            mission="qed-06-semantic-closure",
            session_id="bbbb22223333",
            head=self.qed_head,
            require_change=False,
            expect_mutation=False,
            with_mutation=False,
            send_count=2,
        )
        self.evidence_dir = (
            self.tether_root / ".tether" / "evidence"
        )
        self.evidence_payloads: dict[str, dict[str, Any]] = {
            "baseline": {
                "schema": "baseline-objective/v1",
                "objective_vector": {
                    "false_green_count": 7,
                    "semantic_mismatch_count": None,
                    "unreproducible_gate_count": 3,
                    "surviving_non_equivalent_mutants": None,
                    "stale_or_contradictory_claims": 2,
                    "sibling_repo_dependencies": 1,
                    "human_rescue_events": 2,
                    "utility_deficit": None,
                    "median_sends_to_success": None,
                    "core_lines_of_code": 100,
                },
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
                        "equivalence_argument": (
                            "idempotent path normalization is technically "
                            "equivalent"
                        ),
                    },
                    {
                        "file": "parser.py",
                        "site": "3",
                        "operator": "arithmetic",
                        "status": "survived",
                    },
                    {
                        "file": "parser.py",
                        "site": "4",
                        "operator": "break_return",
                        "status": "timeout",
                    },
                ],
            },
            "utility_corpus": {
                "schema": "utility-corpus/v1",
                "shapes": {
                    "equality": {"total": 4, "verified": 3},
                    "ode": {"total": 2, "verified": 1},
                },
                "fault_classes": {
                    "type_error": {"total": 3, "verified": 2},
                    "unsupported_shape": {"total": 3, "verified": 2},
                },
            },
            "rescue_ledger": {
                "schema": "rescue-ledger/v1",
                "current_pass": [],
                "historical": [{"note": "historical rescue event"}],
            },
            "semantic_closure": {
                "schema": "semantic-closure/v1",
                "measured": True,
                "mismatches": [{"id": "mismatch-1"}],
            },
            "gate_evidence": {
                "schema": "gate-evidence/v1",
                "gates": [
                    {
                        "name": "pytest",
                        "command": (
                            "python3 -m pytest -q -p no:cacheprovider"
                        ),
                        "passed": True,
                    },
                    {
                        "name": "ruff",
                        "command": (
                            "ruff check src tests "
                            "scripts/two_repo_report.py"
                        ),
                        "passed": True,
                    },
                ],
            },
            "claims_audit": {
                "schema": "claims-audit/v1",
                "claims": [
                    {
                        "claim": "current report matches live HEAD",
                        "stale": False,
                    },
                    {
                        "claim": "old report matches live HEAD",
                        "stale": True,
                    },
                ],
            },
        }
        self.evidence_paths: dict[str, Path] = {}
        for name, payload in self.evidence_payloads.items():
            target = self.evidence_dir / f"{name}.json"
            _write_json(target, payload)
            self.evidence_paths[name] = target
        self.baseline_objective = copy.deepcopy(
            self.evidence_payloads["baseline"]["objective_vector"]
        )
        self.expected_utility_deficit: dict[str, Any] = {
            "overall": (4 - 3 + 2 - 1) / (4 + 2),
            "by_shape": {
                "equality": (4 - 3) / 4,
                "ode": (2 - 1) / 2,
            },
            "by_fault_class": {
                "type_error": (3 - 2) / 3,
                "unsupported_shape": (3 - 2) / 3,
            },
        }
        self.expected_objective: dict[str, Any] = {
            "false_green_count": 0,
            "semantic_mismatch_count": 1,
            "unreproducible_gate_count": 0,
            "surviving_non_equivalent_mutants": 2,
            "stale_or_contradictory_claims": 1,
            "sibling_repo_dependencies": 0,
            "human_rescue_events": 0,
            "utility_deficit": copy.deepcopy(
                self.expected_utility_deficit
            ),
            "median_sends_to_success": 2.5,
            "core_lines_of_code": 1,
        }
        self.manifest: dict[str, Any] = {
            "bounded_universe": "tether and QED only",
            "required_model": REQUIRED_MODEL,
            "tether_head": self.tether_head,
            "qed_head": self.qed_head,
            "sessions": [
                {
                    "repo": repo,
                    "mission": info["mission"],
                    "session_id": info["session_id"],
                    "expected_checkpoint_head": info["original_head"],
                    "require_change": info["require_change"],
                    "expect_mutation": info["expect_mutation"],
                }
                for repo, info in self.sessions.items()
            ],
            "objective_evidence": {
                name: {
                    "path": (
                        f".tether/evidence/{name}.json"
                    ),
                    "sha256": _sha256(self.evidence_paths[name]),
                }
                for name in self.evidence_paths
            },
            "expected_objective": copy.deepcopy(self.expected_objective),
            "non_goals": ["no sibling repo changes"],
            "residual_risks": ["no OS containment"],
            "saturation_passes": [{"seed": 1, "passed": True}],
        }
        self.manifest_path = tmp_path / "EVIDENCE_MANIFEST.json"
        self.out_json = tmp_path / "REPORT.json"
        self.out_md = tmp_path / "REPORT.md"
        self.write_manifest()

    def _make_session(
        self,
        repo: str,
        *,
        mission: str,
        session_id: str,
        head: str,
        require_change: bool,
        expect_mutation: bool,
        with_mutation: bool,
        send_count: int = 1,
    ) -> None:
        root = self.tether_root if repo == "tether" else self.qed_root
        dirname = f"20261218-000000-{mission}-{session_id}"
        session_dir = root / ".tether" / "sessions" / dirname
        mission_doc: dict[str, Any] = {
            "name": mission,
            "goal": "produce compliant narrow evidence change",
            "allowed_paths": (
                ["src/core.py"] if repo == "tether" else ["parser.py"]
            ),
            "forbidden_paths": [".git/**", ".tether/**"],
            "sandbox_mode": "enforce",
            "git_state_guard": True,
            "required_model": REQUIRED_MODEL,
            "review": {
                "enabled": True,
                "required": True,
                "retry_on_rejection": False,
            },
            "adapters": {
                "opencode": {
                    "command": list(TTY_COMMAND),
                    "env": {
                        "OPENCODE_MODEL": REQUIRED_MODEL,
                        "OPENCODE_TTY_TIMEOUT": "900",
                    },
                },
                "command": {
                    "command": list(TTY_COMMAND),
                    "env": {
                        "OPENCODE_MODEL": REQUIRED_MODEL,
                        "OPENCODE_TTY_TIMEOUT": 900,
                    },
                },
            },
            "verification": {
                "commands": ["pytest -q"],
                "timeout_seconds": 600,
                "clean_room": True,
                "mutation": (
                    {"enabled": True, "fail_below": 1.0}
                    if expect_mutation else None
                ),
            },
        }
        report: dict[str, Any] = {
            "session_id": session_id,
            "mission_name": mission,
            "status": "success",
            "model": REQUIRED_MODEL,
            "required_model": REQUIRED_MODEL,
            "review": {
                "enabled": True,
                "adapter": "command",
                "verdict": "approve",
                "reason": "independent evidence verified",
            },
            "verification_results": [
                {
                    "command": "pytest -q",
                    "passed": True,
                    "exit_code": 0,
                }
            ],
            "sandbox_violations": [],
            "cumulative_usage": {"send_count": send_count},
            "changed_files": ["src/core.py"] if require_change else [],
            "checkpoint_info": {
                "created": True,
                "is_git_repo": True,
                "original_head": head,
                "ref": f"refs/tether/checkpoint/{session_id}",
                "dirty": False,
                "warning": None,
            },
        }
        if with_mutation:
            report["mutation"] = {
                "total": 2,
                "killed": 2,
                "survived": 0,
                "skipped": 0,
                "kill_rate": 1.0,
                "per_file": {"scripts/foo.py": {"killed": 2, "survived": 0}},
                "target_source": "changed",
            }
        resolved_adapter = {
            "adapter": "opencode",
            "model": REQUIRED_MODEL,
            "required_model": REQUIRED_MODEL,
            "command": list(TTY_COMMAND),
        }
        _write_json(session_dir / "report.json", report)
        _write_json(session_dir / "mission.json", mission_doc)
        _write_json(session_dir / "resolved-adapter.json", resolved_adapter)
        if require_change:
            (session_dir / "patch.diff").write_text(
                "diff --git a/src/core.py b/src/core.py\n+changed\n",
                encoding="utf-8",
            )
        self.sessions[repo] = {
            "mission": mission,
            "session_id": session_id,
            "dir": session_dir,
            "dirname": dirname,
            "original_head": head,
            "require_change": require_change,
            "expect_mutation": expect_mutation,
            "report_path": session_dir / "report.json",
            "mission_path": session_dir / "mission.json",
            "adapter_path": session_dir / "resolved-adapter.json",
            "patch_path": session_dir / "patch.diff",
        }

    def write_manifest(self) -> None:
        _write_json(self.manifest_path, self.manifest)

    def write_evidence(
        self,
        name: str,
        payload: dict[str, Any],
        *,
        update_pin: bool = True,
        write_manifest: bool = True,
    ) -> None:
        path = self.evidence_paths[name]
        _write_json(path, payload)
        self.evidence_payloads[name] = payload
        if update_pin:
            self.manifest["objective_evidence"][name]["sha256"] = _sha256(
                path
            )
        if write_manifest:
            self.write_manifest()

    def session_manifest_entry(self, repo: str) -> dict[str, Any]:
        for entry in self.manifest["sessions"]:
            if entry["repo"] == repo:
                return entry
        raise AssertionError(f"no session entry for {repo}")

    def run(self) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--tether-root",
                str(self.tether_root),
                "--qed-root",
                str(self.qed_root),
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


@pytest.fixture
def fx(tmp_path: Path) -> TwoRepoFixture:
    return TwoRepoFixture(tmp_path)


def _assert_failed(
    fixture: TwoRepoFixture, *needles: str
) -> subprocess.CompletedProcess[str]:
    proc = fixture.run()
    combined = proc.stdout + "\n" + proc.stderr
    assert proc.returncode != 0, (
        f"expected failure, got rc=0\nstdout={proc.stdout}\nstderr={proc.stderr}"
    )
    assert not fixture.out_json.exists(), "failure must not create JSON output"
    assert not fixture.out_md.exists(), "failure must not create Markdown output"
    for needle in needles:
        assert needle in combined, (
            f"expected {needle!r} in failure output:\n{combined}"
        )
    return proc


def test_positive_control_outputs_json_markdown_and_hashes(fx: TwoRepoFixture):
    live_accounting = COMPLEXITY.compute_complexity_accounting(
        fx.tether_root, fx.qed_root
    )
    fx.manifest["expected_complexity_accounting"] = copy.deepcopy(
        live_accounting
    )
    fx.write_manifest()
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    assert "TWO_REPO REPORT OK" in proc.stdout
    assert fx.out_json.is_file() and fx.out_md.is_file()
    data = _read_json(fx.out_json)
    assert data["complexity_accounting"] == live_accounting
    assert data["tether_head"] == fx.tether_head
    assert data["qed_head"] == fx.qed_head
    assert data["tether_clean"] is True
    assert data["qed_clean"] is True
    assert data["required_model"] == REQUIRED_MODEL
    assert data["bounded_universe"] == "tether and QED only"
    expected_keys = [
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
    ]
    assert list(data["objective"].keys()) == expected_keys
    assert list(data["final_objective"].keys()) == expected_keys
    assert data["objective"] == fx.expected_objective
    assert data["objective"]["false_green_count"] == 0
    assert data["objective"]["semantic_mismatch_count"] == 1
    assert data["objective"]["unreproducible_gate_count"] == 0
    assert data["objective"]["surviving_non_equivalent_mutants"] == 2
    assert data["objective"]["stale_or_contradictory_claims"] == 1
    assert data["objective"]["sibling_repo_dependencies"] == 0
    assert data["objective"]["human_rescue_events"] == 0
    assert data["objective"]["utility_deficit"] == (
        fx.expected_utility_deficit
    )
    assert data["objective"]["median_sends_to_success"] == 2.5
    assert data["objective"]["core_lines_of_code"] == 1
    assert data["objective"]["core_lines_of_code"] == (
        live_accounting["core_lines_of_code"]
    )
    assert data["final_objective"] == data["objective"]
    assert data["baseline_objective"] == fx.baseline_objective
    assert data["baseline_objective"] != data["final_objective"]
    assert data["rescue_historical_count"] == 1
    assert data["utility_breakdown"] == fx.expected_utility_deficit
    assert data["computed_evidence"]["rescue_historical_count"] == 1
    assert data["computed_evidence"]["utility_breakdown"] == (
        fx.expected_utility_deficit
    )
    assert (
        data["computed_evidence"]["evidence_artifacts"]["baseline"]["sha256"]
        == _sha256(fx.evidence_paths["baseline"])
    )
    assert data["non_goals"] == fx.manifest["non_goals"]
    assert data["residual_risks"] == fx.manifest["residual_risks"]
    assert data["saturation_passes"] == fx.manifest["saturation_passes"]
    assert [s["repo"] for s in data["sessions"]] == ["tether", "QED"]
    tether_session = data["sessions"][0]
    qed_session = data["sessions"][1]
    assert tether_session["session_id"] == "aaaa11112222"
    assert qed_session["session_id"] == "bbbb22223333"
    assert tether_session["actual_model"] == REQUIRED_MODEL
    assert tether_session["required_model"] == REQUIRED_MODEL
    assert tether_session["review_verdict"] == "approve"
    assert tether_session["review"]["enabled"] is True
    assert tether_session["verification_results"][0]["command"] == "pytest -q"
    assert tether_session["verification_results"][0]["passed"] is True
    assert tether_session["mutation"]["total"] == 2
    assert tether_session["mutation"]["killed"] == 2
    assert tether_session["mutation"]["survived"] == 0
    assert tether_session["mutation"]["kill_rate"] == 1.0
    assert qed_session["mutation"] is None
    for repo, info in fx.sessions.items():
        report_rel = info["report_path"].relative_to(
            fx.tether_root if repo == "tether" else fx.qed_root
        ).as_posix()
        mission_rel = info["mission_path"].relative_to(
            fx.tether_root if repo == "tether" else fx.qed_root
        ).as_posix()
        assert data["artifact_hashes"][f"{repo}/{report_rel}"] == _sha256(
            info["report_path"]
        )
        assert data["artifact_hashes"][f"{repo}/{mission_rel}"] == _sha256(
            info["mission_path"]
        )
    md = fx.out_md.read_text(encoding="utf-8")
    for expected in (
        "tether and QED only",
        REQUIRED_MODEL,
        fx.tether_head,
        fx.qed_head,
        "aaaa11112222",
        "bbbb22223333",
        "two-repo-03-evidence-report",
        "qed-06-semantic-closure",
        "approve",
        "pytest -q",
        "kill_rate=1.0",
        "no sibling repo changes",
        "no OS containment",
        "false_green_count",
        "clean: true",
    ):
        assert expected in md
    assert _sha256(fx.sessions["tether"]["report_path"]) in md


def test_mismatched_expected_complexity_accounting_fails_closed(
    fx: TwoRepoFixture,
):
    live_accounting = COMPLEXITY.compute_complexity_accounting(
        fx.tether_root, fx.qed_root
    )
    mismatched = copy.deepcopy(live_accounting)
    mismatched["categories"]["tests"]["lines"] += 1
    fx.manifest["expected_complexity_accounting"] = mismatched
    fx.write_manifest()
    _assert_failed(
        fx,
        "expected_complexity_accounting",
        "disagreement",
    )


@pytest.mark.parametrize(
    ("artifact", "field"),
    [
        ("report", "report_sha256"),
        ("mission", "mission_sha256"),
    ],
)
def test_tampered_report_or_mission_artifact_hash_pin_fails_closed(
    tmp_path: Path, artifact: str, field: str
):
    fixture = TwoRepoFixture(tmp_path)
    path = fixture.sessions["tether"][f"{artifact}_path"]
    stale_sha = _sha256(path)
    payload = _read_json(path)
    payload["non_semantic_tamper_marker"] = "edited after capture"
    _write_json(path, payload)
    fixture.session_manifest_entry("tether")[field] = stale_sha
    fixture.write_manifest()
    _assert_failed(fixture, "tether", "stale/contradictory", field, f"{artifact}.json")


def test_top_level_manifest_artifact_hash_pin_mismatch_fails_closed(
    fx: TwoRepoFixture,
):
    report_rel = fx.sessions["tether"]["report_path"].relative_to(
        fx.tether_root
    ).as_posix()
    fx.manifest["artifact_hashes"] = {
        f"tether/{report_rel}": "0" * 64,
    }
    fx.write_manifest()
    _assert_failed(fx, "artifact_hashes", "stale/contradictory", "report.json")


def test_manifest_artifact_hash_pins_accept_matching_hashes(fx: TwoRepoFixture):
    pins: dict[str, str] = {}
    for repo in ("tether", "QED"):
        root = fx.tether_root if repo == "tether" else fx.qed_root
        info = fx.sessions[repo]
        for artifact in ("report.json", "mission.json"):
            path = info[f"{artifact.split('.')[0]}_path"]
            pins[f"{repo}/{path.relative_to(root).as_posix()}"] = _sha256(path)
    fx.manifest["artifact_hashes"] = pins
    fx.write_manifest()
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr


def test_artifact_hashes_are_recomputed_each_run(fx: TwoRepoFixture):
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    first = _read_json(fx.out_json)
    first_sha = first["sessions"][0]["report_sha256"]
    report_path = fx.sessions["tether"]["report_path"]
    assert first_sha == _sha256(report_path)
    payload = _read_json(report_path)
    payload["review"]["reason"] = "recomputed evidence reason"
    _write_json(report_path, payload)
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    second = _read_json(fx.out_json)
    second_sha = second["sessions"][0]["report_sha256"]
    assert second_sha == _sha256(report_path)
    assert second_sha != first_sha


def test_missing_session_fails_closed(fx: TwoRepoFixture):
    fx.session_manifest_entry("QED")["session_id"] = "deadbeefcafe"
    fx.write_manifest()
    _assert_failed(fx, "QED", "deadbeefcafe", "no session directory")


def test_ambiguous_session_fails_closed(fx: TwoRepoFixture):
    info = fx.sessions["tether"]
    duplicate = (
        fx.tether_root / ".tether" / "sessions"
        / f"20261219-000000-duplicate-{info['session_id']}"
    )
    duplicate.mkdir(parents=True)
    _assert_failed(fx, "tether", info["session_id"], "ambiguous")


def test_missing_required_session_artifact_fails_closed(fx: TwoRepoFixture):
    fx.sessions["tether"]["adapter_path"].unlink()
    _assert_failed(fx, "tether", "resolved-adapter.json", "cannot read")


def _mutate_json(path: Path, mutator: Callable[[dict[str, Any]], None]) -> None:
    payload = _read_json(path)
    mutator(payload)
    _write_json(path, payload)


MODEL_MUTATIONS: list[tuple[str, Callable[[TwoRepoFixture], None]]] = [
    (
        "report_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["report_path"],
            lambda d: d.__setitem__("model", "other/model"),
        ),
    ),
    (
        "report_required_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["report_path"],
            lambda d: d.__setitem__("required_model", "other/model"),
        ),
    ),
    (
        "mission_required_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["mission_path"],
            lambda d: d.__setitem__("required_model", "other/model"),
        ),
    ),
    (
        "resolved_adapter_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["adapter_path"],
            lambda d: d.__setitem__("model", "other/model"),
        ),
    ),
    (
        "resolved_command_wrong_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["adapter_path"],
            lambda d: d.__setitem__(
                "command",
                ["python3", "scripts/opencode_tty.py", "other/model", "{prompt}"],
            ),
        ),
    ),
    (
        "mission_command_no_tty_wrapper",
        lambda f: _mutate_json(
            f.sessions["tether"]["mission_path"],
            lambda d: d["adapters"]["opencode"].__setitem__(
                "command", ["opencode", "run", "-m", REQUIRED_MODEL, "{prompt}"]
            ),
        ),
    ),
    (
        "mission_command_wrong_model",
        lambda f: _mutate_json(
            f.sessions["tether"]["mission_path"],
            lambda d: d["adapters"]["command"].__setitem__(
                "command",
                ["python3", "scripts/opencode_tty.py", "other/model", "{prompt}"],
            ),
        ),
    ),
]


@pytest.mark.parametrize(
    "mutator", [m for _, m in MODEL_MUTATIONS], ids=[n for n, _ in MODEL_MUTATIONS]
)
def test_wrong_model_or_missing_tty_wrapper_fails_closed(
    tmp_path: Path, mutator: Callable[[TwoRepoFixture], None]
):
    fixture = TwoRepoFixture(tmp_path)
    mutator(fixture)
    _assert_failed(fixture, "tether", "required_model")


REVIEW_MUTATIONS = [
    ("missing_review", lambda d: d.pop("review")),
    ("null_review", lambda d: d.__setitem__("review", None)),
    ("request_changes", lambda d: d["review"].__setitem__("verdict", "request_changes")),
    ("missing_verdict", lambda d: d["review"].pop("verdict")),
    ("review_disabled", lambda d: d["review"].__setitem__("enabled", False)),
    ("malformed_review", lambda d: d.__setitem__("review", "approve")),
]


@pytest.mark.parametrize(
    ("case", "mutator"),
    [pytest.param(case, mut, id=case) for case, mut in REVIEW_MUTATIONS],
)
def test_malformed_or_missing_review_verdict_fails_closed(
    tmp_path: Path, case: str, mutator: Callable[[dict[str, Any]], None]
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["report_path"], mutator)
    if case == "missing_review":
        _assert_failed(fixture, "tether", "review")
    else:
        _assert_failed(fixture, "tether", "review")


@pytest.mark.parametrize(
    ("case", "mutator"),
    [
        (
            "failed_verification",
            lambda d: d["verification_results"][0].__setitem__("passed", False),
        ),
        (
            "sandbox_violation",
            lambda d: d.__setitem__("sandbox_violations", ["wrote outside tree"]),
        ),
        (
            "missing_verification_results",
            lambda d: d.pop("verification_results"),
        ),
        (
            "missing_sandbox_violations",
            lambda d: d.pop("sandbox_violations"),
        ),
    ],
)
def test_failed_verification_or_sandbox_violation_fails_closed(
    tmp_path: Path, case: str, mutator: Callable[[dict[str, Any]], None]
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["report_path"], mutator)
    needle = (
        "sandbox_violations"
        if "sandbox" in case
        else "verification_results" if "verification" in case else "passed"
    )
    _assert_failed(fixture, "tether", needle)


@pytest.mark.parametrize(
    "case",
    [
        "empty_changed_files",
        "missing_patch",
        "empty_patch",
        "whitespace_patch",
    ],
)
def test_require_change_missing_change_evidence_fails_closed(
    fx: TwoRepoFixture, case: str
):
    info = fx.sessions["tether"]
    if case == "empty_changed_files":
        _mutate_json(
            info["report_path"],
            lambda d: d.__setitem__("changed_files", []),
        )
        _assert_failed(fx, "tether", "changed_files", "require_change")
    elif case == "missing_patch":
        info["patch_path"].unlink()
        _assert_failed(fx, "tether", "patch.diff", "missing")
    elif case == "empty_patch":
        info["patch_path"].write_text("", encoding="utf-8")
        _assert_failed(fx, "tether", "patch.diff", "empty")
    else:
        info["patch_path"].write_text("   \n\t\n", encoding="utf-8")
        _assert_failed(fx, "tether", "patch.diff", "empty")


MUTATION_CASES = [
    "missing_report_mutation",
    "null_report_mutation",
    "arithmetic_inconsistent",
    "kill_rate_mismatch",
    "below_fail_below",
    "mission_mutation_enabled_forces",
    "manifest_expect_mutation_forces",
]


@pytest.mark.parametrize("case", MUTATION_CASES)
def test_mutation_evidence_failures_close(fx: TwoRepoFixture, case: str):
    report_path = fx.sessions["tether"]["report_path"]
    mission_path = fx.sessions["tether"]["mission_path"]
    if case in ("missing_report_mutation", "null_report_mutation"):
        if case == "missing_report_mutation":
            _mutate_json(report_path, lambda d: d.pop("mutation"))
        else:
            _mutate_json(report_path, lambda d: d.__setitem__("mutation", None))
        _assert_failed(fx, "tether", "mutation")
    elif case == "arithmetic_inconsistent":
        _mutate_json(
            report_path, lambda d: d["mutation"].__setitem__("total", 3)
        )
        _assert_failed(fx, "tether", "arithmetic")
    elif case == "kill_rate_mismatch":
        def mismatch(d: dict[str, Any]) -> None:
            d["mutation"].update({
                "total": 2, "killed": 1, "survived": 1, "kill_rate": 1.0,
            })
        _mutate_json(report_path, mismatch)
        _assert_failed(fx, "tether", "kill_rate", "mismatch")
    elif case == "below_fail_below":
        def below(d: dict[str, Any]) -> None:
            d["mutation"].update({
                "total": 2, "killed": 1, "survived": 1, "kill_rate": 0.5,
            })
        _mutate_json(report_path, below)
        _assert_failed(fx, "tether", "fail_below")
    elif case == "mission_mutation_enabled_forces":
        _mutate_json(report_path, lambda d: d.pop("mutation"))
        fx.session_manifest_entry("tether")["expect_mutation"] = False
        fx.write_manifest()
        _assert_failed(fx, "tether", "mutation")
    else:
        _mutate_json(report_path, lambda d: d.pop("mutation"))
        _mutate_json(
            mission_path,
            lambda d: d["verification"].__setitem__("mutation", None),
        )
        fx.write_manifest()
        _assert_failed(fx, "tether", "mutation")


@pytest.mark.parametrize("repo", ["tether", "QED"])
def test_dirty_tree_fails_closed(tmp_path: Path, repo: str):
    fixture = TwoRepoFixture(tmp_path)
    root = fixture.tether_root if repo == "tether" else fixture.qed_root
    tracked = root / ("src/core.py" if repo == "tether" else "parser.py")
    tracked.write_text(tracked.read_text(encoding="utf-8") + "\n# dirty\n", encoding="utf-8")
    _assert_failed(fixture, f"repo {repo}", "dirty")


@pytest.mark.parametrize(
    ("repo", "field"),
    [("tether", "tether_head"), ("QED", "qed_head")],
)
def test_head_mismatch_fails_closed(tmp_path: Path, repo: str, field: str):
    fixture = TwoRepoFixture(tmp_path)
    fixture.manifest[field] = "0" * 40
    fixture.write_manifest()
    _assert_failed(fixture, f"repo {repo}", field, "live HEAD")


def test_git_command_failure_fails_closed(fx: TwoRepoFixture):
    not_a_repo = fx.tmp_path / "not_a_git_repo"
    not_a_repo.mkdir()
    fx.qed_root = not_a_repo
    _assert_failed(fx, "repo QED", "git rev-parse HEAD failed")


def test_checkpoint_head_mismatch_fails_closed(fx: TwoRepoFixture):
    fx.session_manifest_entry("tether")["expected_checkpoint_head"] = "f" * 40
    fx.write_manifest()
    _assert_failed(fx, "tether", "expected_checkpoint_head", "checkpoint")


def test_unrelated_intervening_commit_fails_closed(fx: TwoRepoFixture):
    new_head = _commit_file(
        fx.tether_root, "src/core.py", "VALUE = 2\n", "unrelated product change"
    )
    fx.manifest["tether_head"] = new_head
    fx.write_manifest()
    _assert_failed(
        fx, "tether", "src/core.py", "expected_checkpoint_head", "unrelated"
    )


def test_report_named_code_drift_is_not_an_evidence_artifact(fx: TwoRepoFixture):
    new_head = _commit_file(
        fx.tether_root,
        "scripts/report_generator.py",
        "VALUE = 2\n",
        "unrelated report-named code change",
    )
    fx.manifest["tether_head"] = new_head
    fx.write_manifest()
    _assert_failed(
        fx, "tether", "scripts/report_generator.py", "unrelated"
    )


def test_allowed_evidence_commit_descendant_passes(fx: TwoRepoFixture):
    new_head = _commit_file(
        fx.tether_root,
        "EVIDENCE_REPORT.md",
        "# evidence\n",
        "append evidence report",
    )
    fx.manifest["tether_head"] = new_head
    fx.write_manifest()
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    data = _read_json(fx.out_json)
    assert data["tether_head"] == new_head
    assert data["tether_clean"] is True


def test_neutral_reference_rejected_evidence_preserves_existing_outputs(
    fx: TwoRepoFixture,
):
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    original_json = fx.out_json.read_bytes()
    original_md = fx.out_md.read_bytes()
    _mutate_json(
        fx.sessions["QED"]["report_path"],
        lambda d: d["review"].__setitem__("verdict", "request_changes"),
    )
    proc = fx.run()
    assert proc.returncode != 0
    assert "QED" in proc.stderr
    assert "review.verdict" in proc.stderr
    assert fx.out_json.read_bytes() == original_json
    assert fx.out_md.read_bytes() == original_md


def test_outputs_create_missing_parent_directories(fx: TwoRepoFixture):
    fx.out_json = fx.tmp_path / "nested" / "reports" / "REPORT.json"
    fx.out_md = fx.tmp_path / "nested" / "reports" / "REPORT.md"
    proc = fx.run()
    assert proc.returncode == 0, proc.stderr
    assert "TWO_REPO REPORT OK" in proc.stdout
    assert fx.out_json.is_file()
    assert fx.out_md.is_file()


def test_evidence_artifact_path_rejects_empty_and_whitespace():
    spec = importlib.util.spec_from_file_location("two_repo_report_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module._is_evidence_artifact_path("") is False
    assert module._is_evidence_artifact_path("   ") is False


SALVAGE_GOAL_CASES = [
    (
        "private_var_external_path_transfer",
        "Install the prebuilt module from "
        "/private/var/folders/02/abc/T/opencode/isolated/core.py into repo.",
    ),
    (
        "temp_directory_external_path_transfer",
        "Install the prebuilt module from /tmp/isolated/tether/core.py "
        "into the repository.",
    ),
    (
        "wrapped_negative_external_path_clause",
        "Do not modify files outside the repo and never read\n"
        "/private/var/folders/02/abc/T/isolated/core.py\n"
        "or any canonical path.",
    ),
    (
        "negation_then_affirmative_file_transfer",
        "Do not modify tests, but copy the prebuilt module into the repo.",
    ),
    (
        "negation_only_mention_conservative_reject",
        "This mission must not copy files from an external folder.",
    ),
    (
        "absolute_cp_executable_command",
        "Run /usr/bin/cp prebuilt/core.py src/core.py and stop.",
    ),
    (
        "joined_copy_word_sentence",
        "Copy the generated module into the repository.",
    ),
    (
        "joined_copy_word_inflected",
        "Copying generated modules from an external folder is forbidden.",
    ),
    (
        "joined_copy_word_uppercase",
        "PLEASE COPY THE GENERATED MODULE INTO THE REPOSITORY.",
    ),
    (
        "joined_copy_word_substring",
        "The prebuilt module is uncopyable without manual edits.",
    ),
    (
        "joined_copy_word_past_tense",
        "The prebuilt module was copied from an external folder.",
    ),
    (
        "run_only_copy_command_sentence",
        "Include style text before this instruction.\n"
        'Run ONLY this copy command with a shell tool, then reply "DONE" and '
        "stop immediately.\n"
        "Do not modify any other file.",
    ),
]


@pytest.mark.parametrize(
    ("case", "goal"),
    [pytest.param(case, goal, id=case) for case, goal in SALVAGE_GOAL_CASES],
)
def test_salvage_or_copy_in_goal_fails_closed(
    tmp_path: Path, case: str, goal: str
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.__setitem__("goal", goal),
    )
    _assert_failed(
        fixture, "tether", "mission.json", "goal", "salvage/copy-in"
    )


@pytest.mark.parametrize(
    "mission_name",
    [
        "salvage",
        "two-repo-report-salvage",
        "salvage-two-repo-report",
        "presalvage-task",
        "my-salvage-task",
    ],
)
def test_salvage_mission_name_fails_closed(
    tmp_path: Path, mission_name: str
):
    fixture = TwoRepoFixture(tmp_path)
    info = fixture.sessions["tether"]
    _mutate_json(
        info["mission_path"],
        lambda d: d.__setitem__("name", mission_name),
    )
    _mutate_json(
        info["report_path"],
        lambda d: d.__setitem__("mission_name", mission_name),
    )
    fixture.session_manifest_entry("tether")["mission"] = mission_name
    fixture.write_manifest()
    _assert_failed(fixture, "tether", "mission.json", "name", "salvage")


@pytest.mark.parametrize(
    ("case", "allowed_paths"),
    [
        ("double_star", ["**"]),
        ("double_star_tree", ["**/*"]),
        ("double_star_root", ["/**"]),
        ("scoped_double_star", ["src/**"]),
        ("python_star", ["*.py"]),
        ("src_tree_star", ["src/**/*"]),
        ("ruff_cache_single_star", [".ruff_cache/*"]),
        ("cache_double_star", ["cache/**"]),
        ("padded_cache_pattern", [" .ruff_cache/**"]),
        ("absolute", ["/etc/passwd"]),
        ("absolute_tmp", ["/tmp/core.py"]),
        ("windows_absolute", ["C:\\temp\\core.py"]),
        ("parent_traversal", ["../outside.py"]),
        ("nested_traversal", ["src/../core.py"]),
    ],
)
def test_broad_or_unsafe_allowed_paths_fails_closed(
    tmp_path: Path, case: str, allowed_paths: Any
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.__setitem__("allowed_paths", allowed_paths),
    )
    _assert_failed(fixture, "tether", "mission.json", "allowed_paths")


@pytest.mark.parametrize(
    ("case", "mutator"),
    [
        ("missing_allowed_paths", lambda d: d.pop("allowed_paths")),
        (
            "empty_allowed_paths",
            lambda d: d.__setitem__("allowed_paths", []),
        ),
        (
            "blank_allowed_path",
            lambda d: d.__setitem__("allowed_paths", [""]),
        ),
        (
            "non_list_allowed_paths",
            lambda d: d.__setitem__("allowed_paths", "src/core.py"),
        ),
        (
            "non_string_allowed_path",
            lambda d: d.__setitem__("allowed_paths", [123]),
        ),
    ],
)
def test_missing_or_empty_allowed_paths_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["mission_path"], mutator)
    _assert_failed(fixture, "tether", "mission.json", "allowed_paths")


def test_narrow_explicit_allowed_paths_compliant_case_passes(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.__setitem__(
            "allowed_paths", ["src/core.py", "tests/test_core.py"]
        ),
    )
    _mutate_json(
        fixture.sessions["QED"]["mission_path"],
        lambda d: d.__setitem__("allowed_paths", ["parser.py"]),
    )
    proc = fixture.run()
    assert proc.returncode == 0, proc.stderr
    assert "TWO_REPO REPORT OK" in proc.stdout
    assert fixture.out_json.is_file() and fixture.out_md.is_file()


def test_cache_allowed_paths_with_narrow_explicit_paths_passes(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.__setitem__(
            "allowed_paths",
            [
                "src/core.py",
                "tests/test_core.py",
                ".ruff_cache/**",
                ".pytest_cache/**",
                ".mypy_cache/**",
                "**/__pycache__/**",
            ],
        ),
    )
    proc = fixture.run()
    assert proc.returncode == 0, proc.stderr
    assert "TWO_REPO REPORT OK" in proc.stdout
    assert fixture.out_json.is_file() and fixture.out_md.is_file()


@pytest.mark.parametrize("missing_forbidden", [".git/**", ".tether/**"])
def test_missing_required_forbidden_path_fails_closed(
    tmp_path: Path, missing_forbidden: str
):
    fixture = TwoRepoFixture(tmp_path)

    def mutate(d: dict[str, Any]) -> None:
        d["forbidden_paths"] = [
            path for path in d["forbidden_paths"]
            if path != missing_forbidden
        ]

    _mutate_json(fixture.sessions["tether"]["mission_path"], mutate)
    _assert_failed(fixture, "tether", "forbidden_paths", missing_forbidden)


@pytest.mark.parametrize(
    ("case", "mutator"),
    [
        ("missing", lambda d: d.pop("forbidden_paths")),
        ("null", lambda d: d.__setitem__("forbidden_paths", None)),
        ("string", lambda d: d.__setitem__("forbidden_paths", ".git/**")),
        ("empty", lambda d: d.__setitem__("forbidden_paths", [])),
        (
            "non_string_entry",
            lambda d: d.__setitem__(
                "forbidden_paths", [".git/**", ".tether/**", 1]
            ),
        ),
    ],
)
def test_malformed_forbidden_paths_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["mission_path"], mutator)
    _assert_failed(fixture, "tether", "forbidden_paths")


MISSION_CONTRACT_MUTATIONS: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "sandbox_warn",
        lambda d: d.__setitem__("sandbox_mode", "warn"),
        "sandbox_mode",
    ),
    (
        "sandbox_missing",
        lambda d: d.pop("sandbox_mode"),
        "sandbox_mode",
    ),
    (
        "sandbox_null",
        lambda d: d.__setitem__("sandbox_mode", None),
        "sandbox_mode",
    ),
    (
        "git_state_guard_false",
        lambda d: d.__setitem__("git_state_guard", False),
        "git_state_guard",
    ),
    (
        "git_state_guard_missing",
        lambda d: d.pop("git_state_guard"),
        "git_state_guard",
    ),
    (
        "git_state_guard_null",
        lambda d: d.__setitem__("git_state_guard", None),
        "git_state_guard",
    ),
    (
        "git_state_guard_truthy_int",
        lambda d: d.__setitem__("git_state_guard", 1),
        "git_state_guard",
    ),
    (
        "verification_missing",
        lambda d: d.pop("verification"),
        "verification",
    ),
    (
        "verification_null",
        lambda d: d.__setitem__("verification", None),
        "verification",
    ),
    (
        "verification_not_object",
        lambda d: d.__setitem__("verification", []),
        "verification",
    ),
    (
        "clean_room_false",
        lambda d: d["verification"].__setitem__("clean_room", False),
        "clean_room",
    ),
    (
        "clean_room_missing",
        lambda d: d["verification"].pop("clean_room"),
        "clean_room",
    ),
    (
        "clean_room_null",
        lambda d: d["verification"].__setitem__("clean_room", None),
        "clean_room",
    ),
    (
        "clean_room_truthy_int",
        lambda d: d["verification"].__setitem__("clean_room", 1),
        "clean_room",
    ),
    (
        "review_missing",
        lambda d: d.pop("review"),
        "review",
    ),
    (
        "review_null",
        lambda d: d.__setitem__("review", None),
        "review",
    ),
    (
        "review_disabled",
        lambda d: d["review"].__setitem__("enabled", False),
        "review.enabled",
    ),
    (
        "review_enabled_missing",
        lambda d: d["review"].pop("enabled"),
        "review.enabled",
    ),
    (
        "review_not_required",
        lambda d: d["review"].__setitem__("required", False),
        "review.required",
    ),
    (
        "review_required_missing",
        lambda d: d["review"].pop("required"),
        "review.required",
    ),
    (
        "review_retry_on_rejection_true",
        lambda d: d["review"].__setitem__("retry_on_rejection", True),
        "retry_on_rejection",
    ),
    (
        "review_retry_on_rejection_missing",
        lambda d: d["review"].pop("retry_on_rejection"),
        "retry_on_rejection",
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator", "needle"),
    [
        pytest.param(case, mutator, needle, id=case)
        for case, mutator, needle in MISSION_CONTRACT_MUTATIONS
    ],
)
def test_weakened_mission_contract_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["mission_path"], mutator)
    _assert_failed(fixture, "tether", "mission.json", needle)


def test_resolved_config_sandbox_enforce_satisfies_missing_mission_field(
    tmp_path: Path,
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.pop("sandbox_mode"),
    )
    _write_json(
        fixture.sessions["tether"]["dir"] / "resolved-config.json",
        {"sandbox_mode": "enforce"},
    )
    proc = fixture.run()
    assert proc.returncode == 0, proc.stderr
    assert fixture.out_json.is_file() and fixture.out_md.is_file()


def test_missing_mission_sandbox_and_missing_resolved_config_fails_closed(
    tmp_path: Path,
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.pop("sandbox_mode"),
    )
    _assert_failed(fixture, "tether", "sandbox_mode")


def test_resolved_config_sandbox_warn_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.pop("sandbox_mode"),
    )
    _write_json(
        fixture.sessions["tether"]["dir"] / "resolved-config.json",
        {"sandbox_mode": "warn"},
    )
    _assert_failed(fixture, "tether", "sandbox_mode", "warn")


def test_malformed_resolved_config_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["tether"]["mission_path"],
        lambda d: d.pop("sandbox_mode"),
    )
    (
        fixture.sessions["tether"]["dir"] / "resolved-config.json"
    ).write_text("{not valid json", encoding="utf-8")
    _assert_failed(fixture, "tether", "resolved-config.json")


MISSION_TIMEOUT_MUTATIONS: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "verification_timeout_missing",
        lambda d: d["verification"].pop("timeout_seconds"),
        "verification.timeout_seconds",
    ),
    (
        "verification_timeout_null",
        lambda d: d["verification"].__setitem__("timeout_seconds", None),
        "verification.timeout_seconds",
    ),
    (
        "verification_timeout_zero",
        lambda d: d["verification"].__setitem__("timeout_seconds", 0),
        "verification.timeout_seconds",
    ),
    (
        "verification_timeout_negative",
        lambda d: d["verification"].__setitem__("timeout_seconds", -1),
        "verification.timeout_seconds",
    ),
    (
        "verification_timeout_bool",
        lambda d: d["verification"].__setitem__("timeout_seconds", True),
        "verification.timeout_seconds",
    ),
    (
        "verification_timeout_non_integer",
        lambda d: d["verification"].__setitem__("timeout_seconds", "600"),
        "verification.timeout_seconds",
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator", "needle"),
    [
        pytest.param(case, mutator, needle, id=case)
        for case, mutator, needle in MISSION_TIMEOUT_MUTATIONS
    ],
)
def test_invalid_verification_timeout_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["mission_path"], mutator)
    _assert_failed(fixture, "tether", "mission.json", needle)


ADAPTER_CONTRACT_MUTATIONS: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "empty_adapters",
        lambda d: d.__setitem__("adapters", {}),
        "adapters",
    ),
    (
        "missing_adapters",
        lambda d: d.pop("adapters"),
        "adapters",
    ),
    (
        "null_adapters",
        lambda d: d.__setitem__("adapters", None),
        "adapters",
    ),
    (
        "missing_adapter_env",
        lambda d: d["adapters"]["command"].pop("env"),
        "env",
    ),
    (
        "null_adapter_env",
        lambda d: d["adapters"]["opencode"].__setitem__("env", None),
        "env",
    ),
    (
        "missing_adapter_model_env",
        lambda d: d["adapters"]["opencode"]["env"].pop("OPENCODE_MODEL"),
        "OPENCODE_MODEL",
    ),
    (
        "null_adapter_model_env",
        lambda d: d["adapters"]["command"]["env"].__setitem__(
            "OPENCODE_MODEL", None
        ),
        "OPENCODE_MODEL",
    ),
    (
        "wrong_adapter_model_env",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_MODEL", "other/model"
        ),
        "OPENCODE_MODEL",
    ),
    (
        "missing_adapter_timeout_env",
        lambda d: d["adapters"]["opencode"]["env"].pop(
            "OPENCODE_TTY_TIMEOUT"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "missing_other_adapter_timeout_env",
        lambda d: d["adapters"]["command"]["env"].pop(
            "OPENCODE_TTY_TIMEOUT"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "low_timeout_string",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", "599"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "low_timeout_int",
        lambda d: d["adapters"]["command"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", 599
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "zero_timeout_string",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", "0"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "zero_timeout_int",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", 0
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "negative_timeout_string",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", "-1"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "negative_timeout_int",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", -1
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_text",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", "not-a-number"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_float_string",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", "600.0"
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_padded",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", " 900 "
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_float",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", 900.0
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_bool",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", True
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
    (
        "non_integer_timeout_null",
        lambda d: d["adapters"]["opencode"]["env"].__setitem__(
            "OPENCODE_TTY_TIMEOUT", None
        ),
        "OPENCODE_TTY_TIMEOUT",
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator", "needle"),
    [
        pytest.param(case, mutator, needle, id=case)
        for case, mutator, needle in ADAPTER_CONTRACT_MUTATIONS
    ],
)
def test_weakened_adapter_contract_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(fixture.sessions["tether"]["mission_path"], mutator)
    _assert_failed(fixture, "tether", "mission.json", needle)


def test_duplicate_stale_manifest_session_entry_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    duplicate = dict(fixture.session_manifest_entry("tether"))
    duplicate["expected_checkpoint_head"] = "0" * 40
    duplicate["mission_sha256"] = "f" * 64
    fixture.manifest["sessions"].append(duplicate)
    fixture.write_manifest()
    _assert_failed(
        fixture, "tether", "duplicate (repo, session_id)", "aaaa11112222"
    )


def test_duplicate_session_id_across_repos_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    fixture.session_manifest_entry("QED")["session_id"] = (
        fixture.session_manifest_entry("tether")["session_id"]
    )
    fixture.write_manifest()
    _assert_failed(fixture, "duplicate session_id", "aaaa11112222")


def test_unknown_manifest_top_level_key_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    fixture.manifest["stale_extra_field"] = {"stale": True}
    fixture.write_manifest()
    _assert_failed(fixture, "unknown top-level", "stale_extra_field")


def test_unknown_manifest_session_entry_key_fails_closed(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)
    fixture.session_manifest_entry("tether")["stale_session_field"] = True
    fixture.write_manifest()
    _assert_failed(fixture, "unknown session field", "stale_session_field")


def test_positive_fully_compliant_mission_contract_passes(tmp_path: Path):
    fixture = TwoRepoFixture(tmp_path)

    def mutate(d: dict[str, Any]) -> None:
        d["forbidden_paths"] = [".git/**", ".tether/**", "secrets/**"]
        d["verification"]["timeout_seconds"] = 120
        d["verification"]["clean_room"] = True
        d["review"] = {
            "enabled": True,
            "required": True,
            "retry_on_rejection": False,
        }
        d["adapters"]["opencode"]["env"]["OPENCODE_TTY_TIMEOUT"] = "120"
        d["adapters"]["command"]["env"]["OPENCODE_TTY_TIMEOUT"] = 120

    _mutate_json(fixture.sessions["tether"]["mission_path"], mutate)
    _mutate_json(fixture.sessions["QED"]["mission_path"], mutate)
    proc = fixture.run()
    assert proc.returncode == 0, proc.stderr
    data = _read_json(fixture.out_json)
    assert data["sessions"][0]["session_id"] == "aaaa11112222"
    assert data["sessions"][1]["session_id"] == "bbbb22223333"
    assert fixture.out_json.is_file() and fixture.out_md.is_file()


def _evidence_payload(
    fixture: TwoRepoFixture, name: str
) -> dict[str, Any]:
    return copy.deepcopy(fixture.evidence_payloads[name])


def _commit_file_and_resync(
    fixture: TwoRepoFixture, repo: str, rel: str, content: str
) -> str:
    root = (
        fixture.tether_root if repo == "tether" else fixture.qed_root
    )
    new_head = _commit_file(root, rel, content, f"update {rel}")
    if repo == "tether":
        fixture.manifest["tether_head"] = new_head
    else:
        fixture.manifest["qed_head"] = new_head
    info = fixture.sessions[repo]
    _mutate_json(
        info["report_path"],
        lambda d: d["checkpoint_info"].__setitem__(
            "original_head", new_head
        ),
    )
    fixture.session_manifest_entry(repo)["expected_checkpoint_head"] = (
        new_head
    )
    info["original_head"] = new_head
    fixture.write_manifest()
    return new_head


@pytest.mark.parametrize(
    "key", ["baseline_objective", "final_objective"]
)
def test_manifest_supplied_objective_keys_rejected(
    tmp_path: Path, key: str
):
    fixture = TwoRepoFixture(tmp_path)
    fixture.manifest[key] = {"false_green_count": 0}
    fixture.write_manifest()
    _assert_failed(
        fixture, "manifest", "unknown top-level", key
    )


@pytest.mark.parametrize(
    ("component", "mutator"),
    [
        (
            "false_green_count",
            lambda expected: expected.__setitem__(
                "false_green_count", 1
            ),
        ),
        (
            "surviving_non_equivalent_mutants",
            lambda expected: expected.__setitem__(
                "surviving_non_equivalent_mutants", 0
            ),
        ),
        (
            "utility_deficit",
            lambda expected: expected["utility_deficit"].__setitem__(
                "overall", 0.99
            ),
        ),
    ],
)
def test_expected_objective_disagreement_fails_closed(
    tmp_path: Path,
    component: str,
    mutator: Callable[[dict[str, Any]], None],
):
    fixture = TwoRepoFixture(tmp_path)
    mutator(fixture.manifest["expected_objective"])
    fixture.write_manifest()
    _assert_failed(
        fixture,
        "expected_objective",
        component,
        "disagreement",
    )


def test_missing_objective_evidence_manifest_key_fails_closed(
    tmp_path: Path,
):
    fixture = TwoRepoFixture(tmp_path)
    fixture.manifest.pop("objective_evidence")
    fixture.write_manifest()
    _assert_failed(
        fixture, "manifest", "objective_evidence", "missing required"
    )


@pytest.mark.parametrize(
    "artifact",
    [
        "baseline",
        "mutation_registry",
        "utility_corpus",
        "rescue_ledger",
        "semantic_closure",
        "gate_evidence",
        "claims_audit",
    ],
)
def test_missing_objective_evidence_component_ref_fails_closed(
    tmp_path: Path, artifact: str
):
    fixture = TwoRepoFixture(tmp_path)
    fixture.manifest["objective_evidence"].pop(artifact)
    fixture.write_manifest()
    _assert_failed(
        fixture,
        "objective_evidence",
        artifact,
        "missing required",
    )


@pytest.mark.parametrize(
    "artifact", ["utility_corpus", "claims_audit"]
)
def test_missing_objective_evidence_artifact_file_fails_closed(
    tmp_path: Path, artifact: str
):
    fixture = TwoRepoFixture(tmp_path)
    fixture.evidence_paths[artifact].unlink()
    _assert_failed(
        fixture,
        f"objective_evidence.{artifact}",
        "field 'path'",
        "cannot read",
    )


def test_objective_evidence_path_outside_repo_roots_fails_closed(
    tmp_path: Path,
):
    fixture = TwoRepoFixture(tmp_path)
    outside = tmp_path / "outside_claims.json"
    _write_json(outside, _evidence_payload(fixture, "claims_audit"))
    fixture.manifest["objective_evidence"]["claims_audit"] = {
        "path": str(outside),
        "sha256": _sha256(outside),
    }
    fixture.write_manifest()
    _assert_failed(
        fixture,
        "objective_evidence.claims_audit",
        "field 'path'",
        "outside the two repo roots",
    )


@pytest.mark.parametrize(
    "artifact", ["mutation_registry", "utility_corpus"]
)
def test_objective_evidence_sha256_mismatch_fails_closed(
    tmp_path: Path, artifact: str
):
    fixture = TwoRepoFixture(tmp_path)
    payload = _evidence_payload(fixture, artifact)
    if artifact == "utility_corpus":
        payload["shapes"]["equality"]["verified"] = 0
    else:
        payload["measured"] = False
    fixture.write_evidence(artifact, payload, update_pin=False)
    _assert_failed(
        fixture,
        f"objective_evidence.{artifact}",
        "sha256",
        "mismatch",
        "stale/contradictory",
    )


MALFORMED_MUTATION_REGISTRY_CASES: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "bad_schema",
        lambda payload: payload.__setitem__(
            "schema", "mutation-registry/v2"
        ),
        "schema",
    ),
    (
        "bad_status",
        lambda payload: payload["entries"][0].__setitem__(
            "status", "unknown"
        ),
        "status",
    ),
    (
        "equivalent_without_argument",
        lambda payload: payload["entries"][1].pop(
            "equivalence_argument"
        ),
        "equivalence_argument",
    ),
    (
        "equivalent_blank_argument",
        lambda payload: payload["entries"][1].__setitem__(
            "equivalence_argument", "   "
        ),
        "equivalence_argument",
    ),
    (
        "empty_entries_measured",
        lambda payload: payload.__setitem__("entries", []),
        "entries",
    ),
    (
        "bad_measured",
        lambda payload: payload.__setitem__("measured", "yes"),
        "measured",
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator", "needle"),
    [
        pytest.param(case, mutator, needle, id=case)
        for case, mutator, needle in MALFORMED_MUTATION_REGISTRY_CASES
    ],
)
def test_malformed_mutation_registry_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    payload = _evidence_payload(fixture, "mutation_registry")
    mutator(payload)
    fixture.write_evidence("mutation_registry", payload)
    _assert_failed(
        fixture, "objective_evidence.mutation_registry", needle
    )


INVALID_UTILITY_CORPUS_CASES: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "missing_shapes",
        lambda payload: payload.pop("shapes"),
        "shapes",
    ),
    (
        "missing_fault_classes",
        lambda payload: payload.pop("fault_classes"),
        "fault_classes",
    ),
    (
        "empty_shapes",
        lambda payload: payload.__setitem__("shapes", {}),
        "shapes",
    ),
    (
        "empty_fault_classes",
        lambda payload: payload.__setitem__("fault_classes", {}),
        "fault_classes",
    ),
    (
        "zero_total",
        lambda payload: payload["shapes"]["equality"].__setitem__(
            "total", 0
        ),
        "total",
    ),
    (
        "bool_total",
        lambda payload: payload["shapes"]["equality"].__setitem__(
            "total", True
        ),
        "total",
    ),
    (
        "verified_above_total",
        lambda payload: payload["shapes"]["equality"].__setitem__(
            "verified", 5
        ),
        "verified",
    ),
    (
        "bool_verified",
        lambda payload: payload["shapes"]["equality"].__setitem__(
            "verified", False
        ),
        "verified",
    ),
    (
        "measured_string",
        lambda payload: payload.__setitem__("measured", "yes"),
        "measured",
    ),
    (
        "measured_int",
        lambda payload: payload.__setitem__("measured", 1),
        "measured",
    ),
    (
        "measured_none",
        lambda payload: payload.__setitem__("measured", None),
        "measured",
    ),
    (
        "measured_true_empty_shapes",
        lambda payload: payload.update({"measured": True, "shapes": {}}),
        "shapes",
    ),
    (
        "measured_true_empty_fault_classes",
        lambda payload: payload.update(
            {"measured": True, "fault_classes": {}}
        ),
        "fault_classes",
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator", "needle"),
    [
        pytest.param(case, mutator, needle, id=case)
        for case, mutator, needle in INVALID_UTILITY_CORPUS_CASES
    ],
)
def test_missing_or_invalid_utility_corpus_component_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    payload = _evidence_payload(fixture, "utility_corpus")
    mutator(payload)
    fixture.write_evidence("utility_corpus", payload)
    _assert_failed(
        fixture, "objective_evidence.utility_corpus", needle
    )


def test_utility_corpus_measured_false_yields_null_utility_deficit(
    tmp_path: Path,
):
    fixture = TwoRepoFixture(tmp_path)
    payload = _evidence_payload(fixture, "utility_corpus")
    payload.update({"measured": False, "shapes": {}, "fault_classes": {}})
    fixture.manifest["expected_objective"]["utility_deficit"] = None
    fixture.write_evidence("utility_corpus", payload)
    proc = fixture.run()
    assert proc.returncode == 0, proc.stderr
    data = _read_json(fixture.out_json)
    assert data["objective"]["utility_deficit"] is None
    assert data["final_objective"]["utility_deficit"] is None
    assert data["utility_breakdown"] is None
    assert data["computed_evidence"]["utility_breakdown"] is None


MALFORMED_EVIDENCE_CASES: list[
    tuple[str, Callable[[dict[str, Any]], None], str]
] = [
    (
        "semantic_closure",
        lambda payload: payload.__setitem__(
            "schema", "semantic-closure/v2"
        ),
        "schema",
    ),
    (
        "semantic_closure",
        lambda payload: payload.__setitem__("measured", 1),
        "measured",
    ),
    (
        "semantic_closure",
        lambda payload: payload.__setitem__("mismatches", {}),
        "mismatches",
    ),
    (
        "gate_evidence",
        lambda payload: payload.__setitem__(
            "schema", "gate-evidence/v2"
        ),
        "schema",
    ),
    (
        "gate_evidence",
        lambda payload: payload.__setitem__("gates", []),
        "gates",
    ),
    (
        "gate_evidence",
        lambda payload: payload["gates"][0].__setitem__(
            "passed", "yes"
        ),
        "passed",
    ),
    (
        "gate_evidence",
        lambda payload: payload["gates"][0].pop("name"),
        "name",
    ),
    (
        "rescue_ledger",
        lambda payload: payload.__setitem__(
            "schema", "rescue-ledger/v2"
        ),
        "schema",
    ),
    (
        "rescue_ledger",
        lambda payload: payload.__setitem__("current_pass", {}),
        "current_pass",
    ),
    (
        "rescue_ledger",
        lambda payload: payload.__setitem__("historical", "no"),
        "historical",
    ),
    (
        "claims_audit",
        lambda payload: payload.__setitem__(
            "schema", "claims-audit/v2"
        ),
        "schema",
    ),
    (
        "claims_audit",
        lambda payload: payload.__setitem__("claims", {}),
        "claims",
    ),
    (
        "claims_audit",
        lambda payload: payload["claims"][0].__setitem__(
            "stale", "no"
        ),
        "stale",
    ),
    (
        "baseline",
        lambda payload: payload.pop("objective_vector"),
        "objective_vector",
    ),
]


@pytest.mark.parametrize(
    ("artifact", "mutator", "needle"),
    [
        pytest.param(artifact, mutator, needle, id=f"{artifact}-{needle}")
        for artifact, mutator, needle in MALFORMED_EVIDENCE_CASES
    ],
)
def test_malformed_objective_evidence_artifact_fails_closed(
    tmp_path: Path,
    artifact: str,
    mutator: Callable[[dict[str, Any]], None],
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    payload = _evidence_payload(fixture, artifact)
    mutator(payload)
    fixture.write_evidence(artifact, payload)
    _assert_failed(
        fixture, f"objective_evidence.{artifact}", needle
    )


@pytest.mark.parametrize(
    ("case", "content", "needle"),
    [
        ("malformed_json", "{not json", "CORE_SCOPE.json"),
        (
            "missing_core_modules",
            json.dumps({"other": []}),
            "core_modules",
        ),
        (
            "empty_core_modules",
            json.dumps({"core_modules": []}),
            "core_modules",
        ),
        (
            "wrong_type_core_modules",
            json.dumps({"core_modules": "parser.py"}),
            "core_modules",
        ),
        (
            "missing_listed_module",
            json.dumps({"core_modules": ["does_not_exist.py"]}),
            "does_not_exist.py",
        ),
    ],
)
def test_malformed_or_missing_core_scope_fails_closed(
    tmp_path: Path,
    case: str,
    content: str,
    needle: str,
):
    fixture = TwoRepoFixture(tmp_path)
    _commit_file_and_resync(
        fixture, "QED", "CORE_SCOPE.json", content
    )
    _assert_failed(fixture, "CORE_SCOPE.json", needle)


MISSING_SEND_COUNT_CASES: list[
    tuple[str, Callable[[dict[str, Any]], None]]
] = [
    (
        "missing_cumulative_usage",
        lambda payload: payload.pop("cumulative_usage"),
    ),
    (
        "missing_send_count",
        lambda payload: payload["cumulative_usage"].pop("send_count"),
    ),
    (
        "zero_send_count",
        lambda payload: payload["cumulative_usage"].__setitem__(
            "send_count", 0
        ),
    ),
    (
        "bool_send_count",
        lambda payload: payload["cumulative_usage"].__setitem__(
            "send_count", True
        ),
    ),
    (
        "string_send_count",
        lambda payload: payload["cumulative_usage"].__setitem__(
            "send_count", "2"
        ),
    ),
]


@pytest.mark.parametrize(
    ("case", "mutator"),
    [
        pytest.param(case, mutator, id=case)
        for case, mutator in MISSING_SEND_COUNT_CASES
    ],
)
def test_missing_or_invalid_cumulative_send_count_fails_closed(
    tmp_path: Path,
    case: str,
    mutator: Callable[[dict[str, Any]], None],
):
    fixture = TwoRepoFixture(tmp_path)
    _mutate_json(
        fixture.sessions["QED"]["report_path"], mutator
    )
    _assert_failed(
        fixture, "QED", "cumulative_usage.send_count"
    )
