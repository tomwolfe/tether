"""Live wiring tests for scripts/generate_objective_evidence.py."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

TETHER_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = TETHER_ROOT / "scripts" / "generate_objective_evidence.py"
REPORT_SCRIPT = TETHER_ROOT / "scripts" / "two_repo_report.py"
COMPLEXITY_SCRIPT = (
    TETHER_ROOT / "scripts" / "complexity_accounting.py"
)
EVIDENCE_SEED_DIR = TETHER_ROOT / "evidence"
REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
WRONG_MODEL = "opencode-go/not-the-required-model"


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_objective_evidence_live_under_test", SCRIPT
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


GEN = _load_generator()


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )


def _pin_yaml(model: str = REQUIRED_MODEL) -> str:
    command = [
        "python3",
        "scripts/opencode_tty.py",
        model,
        "{prompt}",
    ]
    return (
        "adapters:\n"
        "  opencode:\n"
        f"    command: {json.dumps(command)}\n"
        "    env:\n"
        f"      OPENCODE_MODEL: {model}\n"
    )


def _experimental_adapter_source() -> str:
    return (
        '"""Adapter presets for opencode and pi."""\n\n\n'
        "class OpencodeAdapter:\n"
        '    """Verified preset for the opencode CLI."""\n\n'
        '    name = "opencode"\n'
        "    verified = True\n\n\n"
        "class PiAdapter:\n"
        '    """Experimental preset for the pi CLI; unverified."""\n\n'
        '    name = "pi"\n'
        "    verified = False\n"
    )


def _ledger_markdown(
    tether_modules: list[str],
    qed_modules: list[str] | None = None,
) -> str:
    qed_entries = (
        list(qed_modules) if qed_modules is not None else ["parser.py"]
    )
    lines = [
        "# Two-repo objective ledger",
        "",
        "### 1.1 Tether core modules",
        "",
        *(f"- `{module}`" for module in tether_modules),
        "",
        "Supporting executable tools in scope: `scripts/opencode_tty.py`.",
        "",
        (
            "Phase 0 inventory correction note: historical `ghost.py` is "
            "not a live module."
        ),
        "",
        "### 1.2 QED core modules",
        "",
        *(f"- `{module}`" for module in qed_entries),
        "",
        "Supporting tests/gates in scope: `test_pipeline.py`.",
        "",
    ]
    return "\n".join(lines)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, (
        f"git {' '.join(args)} failed in {repo}: {proc.stderr}\n"
        f"{proc.stdout}"
    )
    return proc.stdout.strip()


def _init_git_repo(repo: Path, files: dict[str, str]) -> str:
    repo.mkdir(parents=True, exist_ok=True)
    for rel, content in files.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "tether-live-test@example.invalid")
    _git(repo, "config", "user.name", "Tether Live Test")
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


def _base_tether_files() -> dict[str, str]:
    return {
        ".gitignore": (
            ".tether/\n"
            "evidence/mutation_reports/\n"
            "evidence/holdout_results.json\n"
        ),
        "tether.yaml": _pin_yaml(),
        "TWO_REPO_CURRENT_MISSIONS.json": json.dumps(
            {
                "required_model": REQUIRED_MODEL,
                "current_missions": ["mission-a"],
            },
            indent=2,
        ) + "\n",
        "scripts/two_repo_report.py": REPORT_SCRIPT.read_text(
            encoding="utf-8"
        ),
        "scripts/complexity_accounting.py": COMPLEXITY_SCRIPT.read_text(
            encoding="utf-8"
        ),
        "src/tether/core.py": "VALUE = 1\n",
        "src/tether/adapters/experimental.py": (
            _experimental_adapter_source()
        ),
        "TWO_REPO_OBJECTIVE_LEDGER.md": _ledger_markdown(
            ["core.py", "adapters/experimental.py"],
            ["parser.py"],
        ),
        "evidence/baseline.json": (
            EVIDENCE_SEED_DIR / "baseline.json"
        ).read_text(encoding="utf-8"),
        "evidence/rescue_ledger.json": (
            EVIDENCE_SEED_DIR / "rescue_ledger.json"
        ).read_text(encoding="utf-8"),
    }


def _base_qed_files() -> dict[str, str]:
    return {
        ".gitignore": ".tether/\n",
        "tether.yaml": _pin_yaml(),
        "parser.py": "VALUE = 1\n",
        "CORE_SCOPE.json": json.dumps(
            {"core_modules": ["parser.py"]}
        ) + "\n",
    }


def _setup_repos(
    tmp_path: Path,
    *,
    extra_tether: dict[str, str] | None = None,
    extra_qed: dict[str, str] | None = None,
) -> dict[str, Any]:
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_files = _base_tether_files()
    if extra_tether:
        tether_files.update(extra_tether)
    qed_files = _base_qed_files()
    if extra_qed:
        qed_files.update(extra_qed)
    tether_head = _init_git_repo(tether_root, tether_files)
    qed_head = _init_git_repo(qed_root, qed_files)
    return {
        "tether_root": tether_root,
        "qed_root": qed_root,
        "tether_head": tether_head,
        "qed_head": qed_head,
    }


def _equivalence_registry(entries: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "schema": "equivalent-mutant-registry/v1",
        "entries": entries,
    }


def _equivalence_entry(
    file_name: str = "src/tether/core.py",
    site: str = "1:2",
    operator: str = "break_return",
    argument: str = "identical no-op",
) -> dict[str, Any]:
    return {
        "file": file_name,
        "site": site,
        "operator": operator,
        "equivalence_argument": argument,
    }


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _mutation_report(
    repo: str,
    module: str,
    head: str,
    *,
    module_sha256: str,
    required_model: str = REQUIRED_MODEL,
    generated: int = 1,
    killed: int = 1,
    survived: int = 0,
    timeout: int = 0,
    kill_rate: Any = None,
    survivors: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if kill_rate is None:
        denominator = killed + survived
        kill_rate = (
            round(killed / denominator, 4) if denominator else 0.0
        )
    return {
        "schema": "mutation-measurement/v1",
        "repo": repo,
        "module": module,
        "head": head,
        "required_model": required_model,
        "module_sha256": module_sha256,
        "generated": generated,
        "killed": killed,
        "survived": survived,
        "timeout": timeout,
        "kill_rate": kill_rate,
        "survivors": list(survivors or []),
    }


def _write_report(tether_root: Path, name: str, payload: Any) -> None:
    _write_json(
        tether_root / "evidence" / "mutation_reports" / name, payload
    )


def _write_adapter_report(fixture: dict[str, Any]) -> None:
    tether_root = fixture["tether_root"]
    _write_report(
        tether_root,
        "adapter.json",
        _mutation_report(
            "tether",
            "src/tether/adapters/experimental.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                tether_root
                / "src"
                / "tether"
                / "adapters"
                / "experimental.py"
            ),
        ),
    )


def _write_session(
    root: Path,
    mission: str,
    session_id: str,
    head: str,
) -> Path:
    session_dir = (
        root / ".tether" / "sessions" / f"20261220-000000-{mission}-{session_id}"
    )
    command = [
        "python3",
        "scripts/opencode_tty.py",
        REQUIRED_MODEL,
        "{prompt}",
    ]
    mission_doc: dict[str, Any] = {
        "name": mission,
        "goal": "produce compliant narrow evidence change",
        "allowed_paths": ["src/tether/core.py"],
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
                "command": list(command),
                "env": {
                    "OPENCODE_MODEL": REQUIRED_MODEL,
                    "OPENCODE_TTY_TIMEOUT": "900",
                },
            },
            "command": {
                "command": list(command),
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
            "mutation": None,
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
            {"command": "pytest -q", "passed": True, "exit_code": 0}
        ],
        "sandbox_violations": [],
        "cumulative_usage": {"send_count": 2},
        "changed_files": [],
        "checkpoint_info": {
            "created": True,
            "is_git_repo": True,
            "original_head": head,
            "ref": f"refs/tether/checkpoint/{session_id}",
            "dirty": False,
            "warning": None,
        },
    }
    resolved_adapter = {
        "adapter": "opencode",
        "model": REQUIRED_MODEL,
        "required_model": REQUIRED_MODEL,
        "command": list(command),
    }
    _write_json(session_dir / "report.json", report)
    _write_json(session_dir / "mission.json", mission_doc)
    _write_json(session_dir / "resolved-adapter.json", resolved_adapter)
    return session_dir


def _write_valid_live_inputs(
    fixture: dict[str, Any],
    *,
    equivalence_entry: dict[str, Any] | None = None,
) -> None:
    tether_root = fixture["tether_root"]
    qed_root = fixture["qed_root"]
    if equivalence_entry is not None:
        _write_json(
            tether_root / "manifest_equivalents.json",
            _equivalence_registry([equivalence_entry]),
        )
    _write_report(
        tether_root,
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                tether_root / "src" / "tether" / "core.py"
            ),
            generated=3,
            killed=0,
            survived=2,
            timeout=1,
            survivors=[
                {
                    "site": "1:2",
                    "operator": "break_return",
                    "status": "survived",
                },
                {
                    "site": "3:4",
                    "operator": "swap_operands",
                    "status": "survived",
                },
                {
                    "site": "5:6",
                    "operator": "constant_perturbation",
                    "status": "timeout",
                },
            ],
        ),
    )
    _write_report(
        tether_root,
        "qed.json",
        _mutation_report(
            "QED",
            "parser.py",
            fixture["qed_head"],
            module_sha256=_sha256_file(qed_root / "parser.py"),
            generated=1,
            killed=1,
            survived=0,
            timeout=0,
        ),
    )
    _write_adapter_report(fixture)
    assert (tether_root / "src" / "tether" / "core.py").is_file()
    assert (qed_root / "parser.py").is_file()


def test_valid_measurement_reports_produce_measured_entries_and_mapping(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(
            argument="identical no-op mutation"
        ),
    )
    artifacts = GEN.build_live_evidence_artifacts(
        fixture["tether_root"],
        fixture["qed_root"],
        {
            "tether": fixture["tether_head"],
            "QED": fixture["qed_head"],
        },
    )
    assert artifacts["mutation_registry"] == {
        "schema": "mutation-registry/v1",
        "measured": True,
        "entries": [
            {
                "file": "src/tether/core.py",
                "site": "1:2",
                "operator": "break_return",
                "status": "equivalent",
                "equivalence_argument": "identical no-op mutation",
            },
            {
                "file": "src/tether/core.py",
                "site": "3:4",
                "operator": "swap_operands",
                "status": "survived",
            },
            {
                "file": "src/tether/core.py",
                "site": "5:6",
                "operator": "constant_perturbation",
                "status": "timeout",
            },
        ],
        "coverage": {
            "declared_modules": [
                "parser.py",
                "src/tether/adapters/experimental.py",
                "src/tether/core.py",
            ],
            "measured_modules": [
                "parser.py",
                "src/tether/adapters/experimental.py",
                "src/tether/core.py",
            ],
            "missing_modules": [],
        },
    }
    assert artifacts["semantic_closure"] == {
        "schema": "semantic-closure/v1",
        "measured": False,
        "mismatches": [],
    }
    assert artifacts["utility_corpus"] == {
        "schema": "utility-corpus/v1",
        "measured": False,
        "shapes": {},
        "fault_classes": {},
    }


def test_holdout_results_produce_measured_semantic_and_utility_artifacts(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(),
    )
    _write_json(
        fixture["tether_root"] / "evidence" / "holdout_results.json",
        {
            "schema": "holdout-results/v1",
            "required_model": REQUIRED_MODEL,
            "tether_head": fixture["tether_head"],
            "qed_head": fixture["qed_head"],
            "mismatches": [{"shape": "shape-a"}],
            "shapes": {
                "shape-a": {"total": 4, "verified": 3},
            },
            "fault_classes": {
                "fault-a": {"total": 2, "verified": 2},
            },
        },
    )
    artifacts = GEN.build_live_evidence_artifacts(
        fixture["tether_root"],
        fixture["qed_root"],
        {
            "tether": fixture["tether_head"],
            "QED": fixture["qed_head"],
        },
    )
    assert artifacts["semantic_closure"] == {
        "schema": "semantic-closure/v1",
        "measured": True,
        "mismatches": [{"shape": "shape-a"}],
    }
    assert artifacts["utility_corpus"] == {
        "schema": "utility-corpus/v1",
        "measured": True,
        "shapes": {"shape-a": {"total": 4, "verified": 3}},
        "fault_classes": {"fault-a": {"total": 2, "verified": 2}},
    }


def test_stale_report_head_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_json(
        fixture["tether_root"] / "manifest_equivalents.json",
        _equivalence_registry([_equivalence_entry()]),
    )
    _write_report(
        fixture["tether_root"],
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            "0" * 40,
            module_sha256=_sha256_file(
                fixture["tether_root"] / "src" / "tether" / "core.py"
            ),
            generated=1,
            killed=0,
            survived=1,
            survivors=[
                {
                    "site": "1:2",
                    "operator": "break_return",
                    "status": "survived",
                }
            ],
        ),
    )
    with pytest.raises(GEN.EvidenceError, match="stale HEAD"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_non_ancestor_report_head_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    tether_root = fixture["tether_root"]
    side_head = _commit_file(
        tether_root, "side.txt", "side\n", "side commit"
    )
    _git(tether_root, "reset", "--hard", fixture["tether_head"])
    assert _git(tether_root, "rev-parse", "HEAD") == fixture["tether_head"]
    _write_report(
        tether_root,
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            side_head,
            module_sha256=_sha256_file(
                tether_root / "src" / "tether" / "core.py"
            ),
        ),
    )
    with pytest.raises(GEN.EvidenceError, match="stale HEAD"):
        GEN.build_live_evidence_artifacts(
            tether_root,
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_ancestor_report_head_with_unchanged_module_passes(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    tether_root = fixture["tether_root"]
    qed_root = fixture["qed_root"]
    live_head = _commit_file(
        tether_root, "NOTE.md", "later commit\n", "advance live head"
    )
    assert live_head != fixture["tether_head"]
    _write_report(
        tether_root,
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                tether_root / "src" / "tether" / "core.py"
            ),
        ),
    )
    _write_report(
        tether_root,
        "qed.json",
        _mutation_report(
            "QED",
            "parser.py",
            fixture["qed_head"],
            module_sha256=_sha256_file(qed_root / "parser.py"),
        ),
    )
    _write_adapter_report(fixture)
    artifacts = GEN.build_live_evidence_artifacts(
        tether_root,
        qed_root,
        {"tether": live_head, "QED": fixture["qed_head"]},
    )
    assert artifacts["mutation_registry"]["measured"] is True
    assert artifacts["mutation_registry"]["coverage"]["measured_modules"] == [
        "parser.py",
        "src/tether/adapters/experimental.py",
        "src/tether/core.py",
    ]


def test_ancestor_report_head_with_changed_module_fails_closed(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    tether_root = fixture["tether_root"]
    live_head = _commit_file(
        tether_root,
        "src/tether/core.py",
        "VALUE = 2\n",
        "change module bytes",
    )
    _write_report(
        tether_root,
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                tether_root / "src" / "tether" / "core.py"
            ),
        ),
    )
    with pytest.raises(GEN.EvidenceError, match="stale HEAD"):
        GEN.build_live_evidence_artifacts(
            tether_root,
            fixture["qed_root"],
            {"tether": live_head, "QED": fixture["qed_head"]},
        )


@pytest.mark.parametrize(
    "module_sha256",
    [None, "not-a-sha", "0" * 64],
)
def test_missing_or_mismatched_module_sha256_fails_closed(
    tmp_path: Path, module_sha256: Any
):
    fixture = _setup_repos(tmp_path)
    payload = _mutation_report(
        "tether",
        "src/tether/core.py",
        fixture["tether_head"],
        module_sha256=_sha256_file(
            fixture["tether_root"] / "src" / "tether" / "core.py"
        ),
    )
    if module_sha256 is None:
        payload.pop("module_sha256")
    else:
        payload["module_sha256"] = module_sha256
    _write_report(fixture["tether_root"], "tether.json", payload)
    with pytest.raises(GEN.EvidenceError, match="module_sha256"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_holdout_stale_head_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(),
    )
    _write_json(
        fixture["tether_root"] / "evidence" / "holdout_results.json",
        {
            "schema": "holdout-results/v1",
            "required_model": REQUIRED_MODEL,
            "tether_head": "0" * 40,
            "qed_head": fixture["qed_head"],
            "mismatches": [],
            "shapes": {"shape-a": {"total": 1, "verified": 1}},
            "fault_classes": {"fault-a": {"total": 1, "verified": 1}},
        },
    )
    with pytest.raises(GEN.EvidenceError, match="stale HEAD"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_wrong_model_in_report_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_json(
        fixture["tether_root"] / "manifest_equivalents.json",
        _equivalence_registry([_equivalence_entry()]),
    )
    _write_report(
        fixture["tether_root"],
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                fixture["tether_root"] / "src" / "tether" / "core.py"
            ),
            required_model=WRONG_MODEL,
            generated=1,
            killed=0,
            survived=1,
            survivors=[
                {
                    "site": "1:2",
                    "operator": "break_return",
                    "status": "survived",
                }
            ],
        ),
    )
    with pytest.raises(GEN.EvidenceError, match="required_model"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_wrong_model_in_holdout_results_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(),
    )
    _write_json(
        fixture["tether_root"] / "evidence" / "holdout_results.json",
        {
            "schema": "holdout-results/v1",
            "required_model": WRONG_MODEL,
            "tether_head": fixture["tether_head"],
            "qed_head": fixture["qed_head"],
            "mismatches": [],
            "shapes": {"shape-a": {"total": 1, "verified": 1}},
            "fault_classes": {"fault-a": {"total": 1, "verified": 1}},
        },
    )
    with pytest.raises(GEN.EvidenceError, match="required_model"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_kill_rate_mismatch_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_json(
        fixture["tether_root"] / "manifest_equivalents.json",
        _equivalence_registry([_equivalence_entry()]),
    )
    _write_report(
        fixture["tether_root"],
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                fixture["tether_root"] / "src" / "tether" / "core.py"
            ),
            generated=1,
            killed=0,
            survived=1,
            timeout=0,
            kill_rate=0.75,
            survivors=[
                {
                    "site": "1:2",
                    "operator": "break_return",
                    "status": "survived",
                }
            ],
        ),
    )
    with pytest.raises(GEN.EvidenceError, match="kill_rate mismatch"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_unused_equivalence_entry_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(site="99:99"),
    )
    with pytest.raises(GEN.EvidenceError, match="unused equivalence entry"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


@pytest.mark.parametrize(
    ("field_name", "bad_value"),
    [
        ("file", "src/tether/*.py"),
        ("site", "1:?"),
        ("operator", "break_*"),
    ],
)
def test_wildcard_equivalence_entry_fails_closed(
    tmp_path: Path, field_name: str, bad_value: str
):
    fixture = _setup_repos(tmp_path)
    entry = _equivalence_entry()
    entry[field_name] = bad_value
    _write_json(
        fixture["tether_root"] / "manifest_equivalents.json",
        _equivalence_registry([entry]),
    )
    with pytest.raises(GEN.EvidenceError, match="wildcard"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"schema": "wrong-schema/v1", "entries": []},
        {"schema": "equivalent-mutant-registry/v1", "entries": {}},
        {
            "schema": "equivalent-mutant-registry/v1",
            "entries": [
                {
                    "file": "src/tether/core.py",
                    "site": "1:2",
                    "operator": "break_return",
                    "equivalence_argument": "   ",
                }
            ],
        },
        {
            "schema": "equivalent-mutant-registry/v1",
            "entries": [
                _equivalence_entry(),
                _equivalence_entry(argument="duplicate argument"),
            ],
        },
    ],
)
def test_malformed_equivalence_registry_fails_closed(
    tmp_path: Path, payload: dict[str, Any]
):
    fixture = _setup_repos(tmp_path)
    _write_json(
        fixture["tether_root"] / "manifest_equivalents.json", payload
    )
    with pytest.raises(GEN.EvidenceError):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_malformed_equivalence_registry_json_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    (fixture["tether_root"] / "manifest_equivalents.json").write_text(
        "{not-json\n", encoding="utf-8"
    )
    with pytest.raises(GEN.EvidenceError, match="malformed JSON"):
        GEN.build_live_evidence_artifacts(
            fixture["tether_root"],
            fixture["qed_root"],
            {
                "tether": fixture["tether_head"],
                "QED": fixture["qed_head"],
            },
        )


def test_qed_equivalence_registry_is_loaded_and_matched(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    _write_json(
        fixture["qed_root"] / "parser_equivalents.json",
        _equivalence_registry([
            _equivalence_entry(
                file_name="parser.py",
                site="10:4",
                operator="constant_perturbation",
                argument="same parsed AST",
            )
        ]),
    )
    _write_report(
        fixture["tether_root"],
        "tether.json",
        _mutation_report(
            "tether",
            "src/tether/core.py",
            fixture["tether_head"],
            module_sha256=_sha256_file(
                fixture["tether_root"] / "src" / "tether" / "core.py"
            ),
        ),
    )
    _write_report(
        fixture["tether_root"],
        "qed.json",
        _mutation_report(
            "QED",
            "parser.py",
            fixture["qed_head"],
            module_sha256=_sha256_file(
                fixture["qed_root"] / "parser.py"
            ),
            generated=1,
            killed=0,
            survived=1,
            survivors=[
                {
                    "site": "10:4",
                    "operator": "constant_perturbation",
                    "status": "survived",
                }
            ],
        ),
    )
    _write_adapter_report(fixture)
    artifacts = GEN.build_live_evidence_artifacts(
        fixture["tether_root"],
        fixture["qed_root"],
        {
            "tether": fixture["tether_head"],
            "QED": fixture["qed_head"],
        },
    )
    assert artifacts["mutation_registry"]["measured"] is True
    assert artifacts["mutation_registry"]["entries"] == [
        {
            "file": "parser.py",
            "site": "10:4",
            "operator": "constant_perturbation",
            "status": "equivalent",
            "equivalence_argument": "same parsed AST",
        }
    ]


def test_write_evidence_artifacts_cli_writes_generated_files(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(),
    )
    rc = GEN.main([
        "--write-evidence-artifacts",
        "--tether-root",
        str(fixture["tether_root"]),
        "--qed-root",
        str(fixture["qed_root"]),
    ])
    assert rc == 0
    evidence_dir = fixture["tether_root"] / "evidence"
    written = {
        name: json.loads(
            (evidence_dir / f"{name}.json").read_text(encoding="utf-8")
        )
        for name in GEN.LIVE_ARTIFACT_NAMES
    }
    assert written == GEN.build_live_evidence_artifacts(
        fixture["tether_root"],
        fixture["qed_root"],
        {
            "tether": fixture["tether_head"],
            "QED": fixture["qed_head"],
        },
    )


def test_write_evidence_artifacts_cli_fails_nonzero_without_writing(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    _write_valid_live_inputs(
        fixture,
        equivalence_entry=_equivalence_entry(site="99:99"),
    )
    rc = GEN.main([
        "--write-evidence-artifacts",
        "--tether-root",
        str(fixture["tether_root"]),
        "--qed-root",
        str(fixture["qed_root"]),
    ])
    assert rc != 0
    evidence_dir = fixture["tether_root"] / "evidence"
    for name in GEN.LIVE_ARTIFACT_NAMES:
        assert not (evidence_dir / f"{name}.json").exists()


def test_fresh_clone_regeneration_is_deterministic(tmp_path: Path):
    tether_equivalents = json.dumps(
        _equivalence_registry([
            _equivalence_entry(argument="identical no-op")
        ]),
        indent=2,
    ) + "\n"
    fixture = _setup_repos(
        tmp_path / "source",
        extra_tether={
            "manifest_equivalents.json": tether_equivalents,
        },
    )
    tether_report = _mutation_report(
        "tether",
        "src/tether/core.py",
        fixture["tether_head"],
        module_sha256=_sha256_file(
            fixture["tether_root"] / "src" / "tether" / "core.py"
        ),
        generated=2,
        killed=0,
        survived=1,
        timeout=1,
        survivors=[
            {
                "site": "1:2",
                "operator": "break_return",
                "status": "survived",
            },
            {
                "site": "7:8",
                "operator": "swap_operands",
                "status": "timeout",
            },
        ],
    )
    qed_report = _mutation_report(
        "QED",
        "parser.py",
        fixture["qed_head"],
        module_sha256=_sha256_file(fixture["qed_root"] / "parser.py"),
    )
    holdout_results = {
        "schema": "holdout-results/v1",
        "required_model": REQUIRED_MODEL,
        "tether_head": fixture["tether_head"],
        "qed_head": fixture["qed_head"],
        "mismatches": [{"detail": "mismatch-a"}],
        "shapes": {"shape-a": {"total": 4, "verified": 3}},
        "fault_classes": {"fault-a": {"total": 2, "verified": 1}},
    }

    def prepare_clone(name: str) -> tuple[Path, Path]:
        clone_parent = tmp_path / name
        clone_parent.mkdir()
        tether_clone = clone_parent / "tether"
        qed_clone = clone_parent / "QED"
        for src, dest in (
            (fixture["tether_root"], tether_clone),
            (fixture["qed_root"], qed_clone),
        ):
            proc = subprocess.run(
                ["git", "clone", "-q", "--no-hardlinks", str(src), str(dest)],
                capture_output=True,
                text=True,
                timeout=30,
            )
            assert proc.returncode == 0, proc.stderr
        _write_report(tether_clone, "tether.json", tether_report)
        _write_report(tether_clone, "qed.json", qed_report)
        _write_adapter_report({
            "tether_root": tether_clone,
            "tether_head": fixture["tether_head"],
        })
        _write_json(
            tether_clone / "evidence" / "holdout_results.json",
            holdout_results,
        )
        _write_session(
            tether_clone,
            "mission-a",
            "aaaa11112222",
            fixture["tether_head"],
        )
        assert _git(tether_clone, "rev-parse", "HEAD") == fixture["tether_head"]
        assert _git(qed_clone, "rev-parse", "HEAD") == fixture["qed_head"]
        assert _git(tether_clone, "status", "--porcelain") == ""
        return tether_clone, qed_clone

    def fake_gate_runner(argv: list[str], cwd: Path) -> Any:
        return subprocess.CompletedProcess(
            argv, 0, stdout="ok", stderr=""
        )

    def run_generation(name: str) -> tuple[dict[str, Any], dict[str, bytes]]:
        tether_clone, qed_clone = prepare_clone(name)
        out_dir = tether_clone / ".tether" / "evidence"
        out_json = out_dir / "REPORT.json"
        out_md = out_dir / "REPORT.md"
        manifest_path = out_dir / "EVIDENCE_MANIFEST.json"
        manifest = GEN.generate_objective_evidence(
            tether_clone,
            qed_clone,
            out_dir,
            manifest_path,
            out_json,
            out_md,
            runner=GEN.run_command,
            gate_runner=fake_gate_runner,
        )
        live_accounting = GEN.compute_complexity_accounting(
            tether_clone, qed_clone
        )
        assert manifest["tether_head"] == fixture["tether_head"]
        assert manifest["qed_head"] == fixture["qed_head"]
        assert manifest["expected_complexity_accounting"] == (
            live_accounting
        )
        report = json.loads(out_json.read_text(encoding="utf-8"))
        assert report["complexity_accounting"] == live_accounting
        assert (
            report["objective"]["core_lines_of_code"]
            == live_accounting["core_lines_of_code"]
        )
        artifact_bytes = {
            name: (out_dir / f"{name}.json").read_bytes()
            for name in GEN.OBJECTIVE_ARTIFACTS
        }
        return report, artifact_bytes

    report_a, artifacts_a = run_generation("clone-a")
    report_b, artifacts_b = run_generation("clone-b")
    assert report_a["objective"] == report_b["objective"]
    assert report_a["complexity_accounting"] == (
        report_b["complexity_accounting"]
    )
    for name in (
        "baseline",
        "rescue_ledger",
        "mutation_registry",
        "semantic_closure",
        "utility_corpus",
        "claims_audit",
    ):
        assert artifacts_a[name] == artifacts_b[name]
    objective = report_a["objective"]
    assert objective["semantic_mismatch_count"] == 1
    assert objective["surviving_non_equivalent_mutants"] == 1
    assert objective["stale_or_contradictory_claims"] == 0
    assert objective["sibling_repo_dependencies"] == 0
    assert objective["utility_deficit"] is not None


def _edit_json(path: Path, mutate: Any) -> None:
    payload = json.loads(path.read_text(encoding="utf-8"))
    mutate(payload)
    _write_json(path, payload)


def test_discover_sessions_missing_goal_fails_closed(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    _edit_json(session_dir / "mission.json", lambda doc: doc.pop("goal"))
    with pytest.raises(GEN.EvidenceError, match="goal"):
        GEN.discover_sessions(
            fixture["tether_root"],
            fixture["qed_root"],
            REQUIRED_MODEL,
            live_heads={"tether": fixture["tether_head"]},
        )


def test_discover_sessions_missing_allowed_paths_without_resolved_adapter(
    tmp_path: Path,
):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    (session_dir / "resolved-adapter.json").unlink()
    _edit_json(
        session_dir / "mission.json", lambda doc: doc.pop("allowed_paths")
    )
    with pytest.raises(GEN.EvidenceError, match="allowed_paths"):
        GEN.discover_sessions(
            fixture["tether_root"],
            fixture["qed_root"],
            REQUIRED_MODEL,
            live_heads={"tether": fixture["tether_head"]},
        )


@pytest.mark.parametrize(
    "allowed_paths",
    [
        ["**"],
        ["src/**/*.py"],
        ["src/*.py"],
        ["src/?.py"],
        ["/abs/path.py"],
        ["../escape.py"],
    ],
)
def test_discover_sessions_broad_or_unsafe_allowed_paths_fail_closed(
    tmp_path: Path, allowed_paths: list[str]
):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    _edit_json(
        session_dir / "mission.json",
        lambda doc: doc.__setitem__("allowed_paths", allowed_paths),
    )
    with pytest.raises(GEN.EvidenceError, match="allowed_paths"):
        GEN.discover_sessions(
            fixture["tether_root"],
            fixture["qed_root"],
            REQUIRED_MODEL,
            live_heads={"tether": fixture["tether_head"]},
        )


@pytest.mark.parametrize(
    "cache_path",
    [
        ".ruff_cache/**",
        ".pytest_cache/**",
        ".mypy_cache/**",
        "**/__pycache__/**",
    ],
)
def test_discover_sessions_allows_exact_cache_wildcards(
    tmp_path: Path, cache_path: str
):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    _edit_json(
        session_dir / "mission.json",
        lambda doc: doc.__setitem__("allowed_paths", [cache_path]),
    )
    sessions = GEN.discover_sessions(
        fixture["tether_root"],
        fixture["qed_root"],
        REQUIRED_MODEL,
        live_heads={"tether": fixture["tether_head"]},
    )
    assert [entry["session_id"] for entry in sessions] == ["aaaa11112222"]


@pytest.mark.parametrize(
    "mission",
    ["salvage-mission", "mission-salvage-run"],
)
def test_discover_sessions_rejects_salvage_mission_name_marker(
    tmp_path: Path, mission: str
):
    fixture = _setup_repos(tmp_path)
    _write_session(
        fixture["tether_root"],
        mission,
        "aaaa11112222",
        fixture["tether_head"],
    )
    with pytest.raises(GEN.EvidenceError, match="salvage"):
        GEN.discover_sessions(
            fixture["tether_root"],
            fixture["qed_root"],
            REQUIRED_MODEL,
            current_missions=[mission],
            live_heads={"tether": fixture["tether_head"]},
        )


@pytest.mark.parametrize(
    "goal",
    [
        "reuse prebuilt artifacts from /tmp/prebuilt-results",
        "run cp src/tether/core.py dest/core.py",
        "run only this copy command with a shell tool, then reply "
        '"done" and stop immediately.',
    ],
)
def test_discover_sessions_rejects_transfer_goal_patterns(
    tmp_path: Path, goal: str
):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    _edit_json(
        session_dir / "mission.json",
        lambda doc: doc.__setitem__("goal", goal),
    )
    with pytest.raises(GEN.EvidenceError, match="goal"):
        GEN.discover_sessions(
            fixture["tether_root"],
            fixture["qed_root"],
            REQUIRED_MODEL,
            live_heads={"tether": fixture["tether_head"]},
        )


def test_discover_sessions_accepts_legitimate_prose_goal(tmp_path: Path):
    fixture = _setup_repos(tmp_path)
    session_dir = _write_session(
        fixture["tether_root"],
        "mission-a",
        "aaaa11112222",
        fixture["tether_head"],
    )
    goal = (
        "Document the historical transfer phrase and salvage note in "
        "ordinary prose without shell file-transfer commands."
    )
    _edit_json(
        session_dir / "mission.json",
        lambda doc: doc.__setitem__("goal", goal),
    )
    sessions = GEN.discover_sessions(
        fixture["tether_root"],
        fixture["qed_root"],
        REQUIRED_MODEL,
        live_heads={"tether": fixture["tether_head"]},
    )
    assert [entry["session_id"] for entry in sessions] == ["aaaa11112222"]
