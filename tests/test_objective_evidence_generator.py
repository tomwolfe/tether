"""Fast deterministic tests for scripts/generate_objective_evidence.py."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shlex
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
TTY_COMMAND = [
    "python3",
    "scripts/opencode_tty.py",
    REQUIRED_MODEL,
    "{prompt}",
]


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_objective_evidence_under_test", SCRIPT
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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pin_yaml(
    model: str = REQUIRED_MODEL,
    *,
    command: Any | None = None,
    env_model: str | None = None,
) -> str:
    cmd = command if command is not None else [
        "python3",
        "scripts/opencode_tty.py",
        model,
        "{prompt}",
    ]
    env_value = env_model if env_model is not None else model
    return (
        "adapters:\n"
        "  opencode:\n"
        f"    command: {json.dumps(cmd)}\n"
        "    env:\n"
        f"      OPENCODE_MODEL: {env_value}\n"
    )


def _claims_by_text(audit: dict[str, Any]) -> list[str]:
    return [entry["claim"] for entry in audit["claims"]]


def _claim_stale(audit: dict[str, Any], needle: str) -> bool:
    matches = [
        entry for entry in audit["claims"] if needle in entry["claim"]
    ]
    assert matches, (
        f"no claim containing {needle!r}: {audit['claims']!r}"
    )
    return bool(matches[0]["stale"])


def _experimental_adapter_source(
    module_doc: str = "Adapter presets for opencode and pi.",
    opencode_doc: str = "Verified preset for the opencode CLI.",
    pi_doc: str = "Experimental preset for the pi CLI; unverified.",
) -> str:
    return (
        f'"""{module_doc}"""\n\n\n'
        "class OpencodeAdapter:\n"
        f'    """{opencode_doc}"""\n\n'
        '    name = "opencode"\n'
        "    verified = True\n\n\n"
        "class PiAdapter:\n"
        f'    """{pi_doc}"""\n\n'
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


def _write_consistent_source_tree(
    tether_root: Path,
    qed_root: Path,
) -> None:
    adapter_path = (
        tether_root
        / "src"
        / "tether"
        / "adapters"
        / "experimental.py"
    )
    adapter_path.parent.mkdir(parents=True, exist_ok=True)
    adapter_path.write_text(
        _experimental_adapter_source(), encoding="utf-8"
    )
    qed_parser = qed_root / "parser.py"
    qed_parser.parent.mkdir(parents=True, exist_ok=True)
    qed_parser.write_text("VALUE = 1\n", encoding="utf-8")
    (tether_root / "TWO_REPO_OBJECTIVE_LEDGER.md").write_text(
        _ledger_markdown(["adapters/experimental.py"]),
        encoding="utf-8",
    )


def _write_pin_files(
    tether_root: Path,
    qed_root: Path,
    model: str = REQUIRED_MODEL,
) -> None:
    tether_root.mkdir(parents=True, exist_ok=True)
    qed_root.mkdir(parents=True, exist_ok=True)
    (tether_root / "tether.yaml").write_text(
        _pin_yaml(model), encoding="utf-8"
    )
    (qed_root / "tether.yaml").write_text(
        _pin_yaml(model), encoding="utf-8"
    )
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": model,
            "current_missions": ["mission-a", "mission-b"],
        },
    )
    _write_consistent_source_tree(tether_root, qed_root)


def test_build_gate_evidence_records_true_false_and_shell_free_argv(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    calls: list[tuple[list[str], dict[str, Any]]] = []

    def runner(
        argv: list[str], **kwargs: Any
    ) -> subprocess.CompletedProcess[str]:
        assert isinstance(argv, list)
        assert all(isinstance(part, str) for part in argv)
        assert kwargs.get("shell", False) is False
        calls.append((list(argv), dict(kwargs)))
        failing = (
            argv[:2] == ["ruff", "check"]
            or argv[:2] == ["mypy", "src/tether"]
        )
        return subprocess.CompletedProcess(
            argv, 1 if failing else 0, stdout="", stderr=""
        )

    payload = GEN.build_gate_evidence(
        tether_root, qed_root, runner=runner
    )
    assert payload["schema"] == "gate-evidence/v1"
    gates = payload["gates"]
    assert len(gates) == 5
    assert [gate["name"] for gate in gates] == [
        "tether pytest",
        "tether ruff",
        "tether mypy",
        "QED pytest",
        "cleanroom clone/toolchain check",
    ]
    by_name = {gate["name"]: gate for gate in gates}
    assert by_name["tether pytest"]["passed"] is True
    assert by_name["tether ruff"]["passed"] is False
    assert by_name["tether mypy"]["passed"] is False
    assert by_name["QED pytest"]["passed"] is True
    assert by_name["cleanroom clone/toolchain check"]["passed"] is True
    assert len(calls) == 5
    for gate, (argv, kwargs) in zip(gates, calls):
        assert gate["command"] == shlex.join(argv)
        assert isinstance(argv, list)
        assert kwargs.get("shell", False) is False
    assert calls[0][0] == [
        "python3", "-m", "pytest", "-q", "-p", "no:cacheprovider"
    ]
    assert calls[0][1]["cwd"] == tether_root.resolve()
    assert calls[1][0] == ["ruff", "check", "src", "tests"]
    assert calls[2][0] == ["mypy", "src/tether"]
    assert calls[3][0] == [
        "python3",
        "-m",
        "pytest",
        "test_axiom_audit.py",
        "test_semantic_closure.py",
        "test_pipeline.py",
        "test_semantic_binding.py",
        "-q",
        "-p",
        "no:cacheprovider",
    ]
    assert calls[3][1]["cwd"] == qed_root.resolve()
    cleanroom_argv = calls[4][0]
    assert cleanroom_argv[0:3] == [
        "python3",
        "tools/two_repo_cleanroom_gate.py",
        "--tether-root",
    ]
    assert cleanroom_argv[3] == str(tether_root.resolve())
    assert cleanroom_argv[4] == "--qed-root"
    assert cleanroom_argv[5] == str(qed_root.resolve())
    assert cleanroom_argv[6] == "--skip-tests"


def test_build_gate_evidence_runner_exception_records_false(tmp_path: Path):
    def runner(argv: list[str], cwd: Path):
        raise OSError("tool missing")

    payload = GEN.build_gate_evidence(
        tmp_path / "tether", tmp_path / "QED", runner=runner
    )
    assert payload["schema"] == "gate-evidence/v1"
    assert len(payload["gates"]) == 5
    assert all(gate["passed"] is False for gate in payload["gates"])


def test_build_claims_audit_clean_pin_files_are_not_stale(tmp_path: Path):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert audit["schema"] == "claims-audit/v1"
    assert len(audit["claims"]) >= 3
    assert all(entry["stale"] is False for entry in audit["claims"])
    assert any("tether/tether.yaml" in text for text in _claims_by_text(audit))
    assert any("QED/tether.yaml" in text for text in _claims_by_text(audit))
    assert any(
        "TWO_REPO_CURRENT_MISSIONS.json" in text
        for text in _claims_by_text(audit)
    )
    assert _claim_stale(audit, "adapter docstrings") is False
    assert _claim_stale(audit, "ledger inventory") is False


def test_build_claims_audit_blanket_unverified_module_with_verified_adapter_is_stale(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    adapter_path = (
        tether_root
        / "src"
        / "tether"
        / "adapters"
        / "experimental.py"
    )
    adapter_path.write_text(
        _experimental_adapter_source(
            module_doc=(
                "STATUS: EXPERIMENTAL / UNVERIFIED\n"
                "Adapter presets for opencode and pi."
            )
        ),
        encoding="utf-8",
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "adapter docstrings") is True
    assert _claim_stale(audit, "ledger inventory") is False


def test_build_claims_audit_verified_adapter_docstring_saying_unverified_is_stale(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    adapter_path = (
        tether_root
        / "src"
        / "tether"
        / "adapters"
        / "experimental.py"
    )
    adapter_path.write_text(
        _experimental_adapter_source(
            opencode_doc="Unverified preset for the opencode CLI."
        ),
        encoding="utf-8",
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "adapter docstrings") is True


def test_build_claims_audit_unverified_adapter_claiming_verified_preset_is_stale(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    adapter_path = (
        tether_root
        / "src"
        / "tether"
        / "adapters"
        / "experimental.py"
    )
    adapter_path.write_text(
        _experimental_adapter_source(
            pi_doc="Verified preset for the pi CLI."
        ),
        encoding="utf-8",
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "adapter docstrings") is True


def test_build_claims_audit_phantom_ledger_module_is_stale(tmp_path: Path):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    (tether_root / "TWO_REPO_OBJECTIVE_LEDGER.md").write_text(
        _ledger_markdown(["adapters/experimental.py", "ghost.py"]),
        encoding="utf-8",
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "ledger inventory") is True


def test_build_claims_audit_unlisted_live_module_is_stale(tmp_path: Path):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    (tether_root / "src" / "tether" / "extra.py").write_text(
        "VALUE = 1\n", encoding="utf-8"
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "ledger inventory") is True


def test_build_claims_audit_missing_qed_ledger_module_is_stale(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    (qed_root / "parser.py").unlink()
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "ledger inventory") is True


def test_build_claims_audit_missing_ledger_is_stale(tmp_path: Path):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    (tether_root / "TWO_REPO_OBJECTIVE_LEDGER.md").unlink()
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "ledger inventory") is True


@pytest.mark.parametrize(
    "tampered_command",
    [
        [
            "python3",
            "scripts/opencode_tty.py",
            REQUIRED_MODEL + "-old",
            "{prompt}",
        ],
        [
            "python3",
            "scripts/opencode_tty.py",
            REQUIRED_MODEL,
            REQUIRED_MODEL + "-old",
            "{prompt}",
        ],
        (
            "python3 scripts/opencode_tty.py "
            f"{REQUIRED_MODEL}-old {{prompt}}"
        ),
        (
            "python3 scripts/opencode_tty.py "
            f"{REQUIRED_MODEL} {REQUIRED_MODEL}-old {{prompt}}"
        ),
    ],
)
def test_build_claims_audit_tampered_command_is_stale(
    tmp_path: Path, tampered_command: Any
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    (tether_root / "tether.yaml").write_text(
        _pin_yaml(command=tampered_command), encoding="utf-8"
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "tether/tether.yaml") is True
    assert _claim_stale(audit, "QED/tether.yaml") is False


def test_build_claims_audit_wrong_env_comment_only_and_missing_are_stale(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)

    (tether_root / "tether.yaml").write_text(
        _pin_yaml(env_model=REQUIRED_MODEL + "-old"), encoding="utf-8"
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "tether/tether.yaml") is True
    assert _claim_stale(audit, "QED/tether.yaml") is False

    comments_only = (
        "# " + _pin_yaml().replace("\n", "\n# ") + "\n"
        "adapters:\n"
        "  opencode:\n"
        + f"    command: {json.dumps(['python3', 'scripts/opencode_tty.py', WRONG_MODEL, '{{prompt}}'])}\n"
        "    env:\n"
        f"      OPENCODE_MODEL: {WRONG_MODEL}\n"
    )
    (tether_root / "tether.yaml").write_text(
        comments_only, encoding="utf-8"
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "tether/tether.yaml") is True

    (tether_root / "tether.yaml").write_text(
        "# " + _pin_yaml().replace("\n", "\n# ") + "\n",
        encoding="utf-8",
    )
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "tether/tether.yaml") is True

    (tether_root / "tether.yaml").unlink()
    missing_audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(missing_audit, "tether/tether.yaml") is True
    assert _claim_stale(missing_audit, "QED/tether.yaml") is False
    assert _claim_stale(
        missing_audit, "TWO_REPO_CURRENT_MISSIONS.json"
    ) is False

    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {"required_model": WRONG_MODEL, "current_missions": ["mission-a"]},
    )
    stale_missions = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(
        stale_missions, "TWO_REPO_CURRENT_MISSIONS.json"
    ) is True

    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {"required_model": REQUIRED_MODEL, "current_missions": []},
    )
    empty_missions = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(
        empty_missions, "TWO_REPO_CURRENT_MISSIONS.json"
    ) is True


def test_build_claims_audit_validates_review_command_adapter_if_present(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    _write_pin_files(tether_root, qed_root)
    yaml_text = _pin_yaml() + (
        "  command:\n"
        f"    command: {json.dumps(['python3', 'scripts/opencode_tty.py', WRONG_MODEL, '{{prompt}}'])}\n"
        "    env:\n"
        f"      OPENCODE_MODEL: {WRONG_MODEL}\n"
    )
    (tether_root / "tether.yaml").write_text(yaml_text, encoding="utf-8")
    audit = GEN.build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert _claim_stale(audit, "tether/tether.yaml") is True


def test_discover_sessions_filters_and_derives_manifest_fields(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_root.mkdir(parents=True)
    qed_root.mkdir(parents=True)
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": REQUIRED_MODEL,
            "current_missions": ["current-mission", "other-current"],
        },
    )
    head1 = "1" * 40
    head2 = "2" * 40

    _make_session(
        tether_root,
        "20261220-000000-current-mission-abcdef123456",
        "current-mission",
        head1,
        changed_files=["src/core.py"],
        mutation_enabled=True,
    )
    _make_session(
        qed_root,
        "20261220-000000-other-current-ffff99998888",
        "other-current",
        head2,
        report_session_id="qed-explicit-id",
    )
    _make_session(
        tether_root,
        "20261220-000001-not-current-000000000001",
        "not-current",
        head1,
    )
    _make_session(
        tether_root,
        "20261220-000002-other-current-000000000002",
        "other-current",
        head1,
        status="failed",
    )
    _make_session(
        tether_root,
        "20261220-000005-other-current-000000000005",
        "other-current",
        head1,
        verdict="request_changes",
    )

    sessions = GEN.discover_sessions(
        tether_root,
        qed_root,
        REQUIRED_MODEL,
        live_heads={"tether": head1, "QED": head2},
    )
    assert sessions == [
        {
            "repo": "tether",
            "mission": "current-mission",
            "session_id": "abcdef123456",
            "expected_checkpoint_head": head1,
            "require_change": True,
            "expect_mutation": True,
        },
        {
            "repo": "QED",
            "mission": "other-current",
            "session_id": "qed-explicit-id",
            "expected_checkpoint_head": head2,
            "require_change": False,
            "expect_mutation": False,
        },
    ]


def _make_session(
    root: Path,
    dirname: str,
    mission_name: str,
    head: str,
    *,
    report_session_id: str | None = None,
    status: str = "success",
    report_model: str = REQUIRED_MODEL,
    report_required_model: str = REQUIRED_MODEL,
    verdict: str = "approve",
    mission_required_model: str = REQUIRED_MODEL,
    mission_doc_name: str | None = None,
    changed_files: list[str] | None = None,
    mutation_enabled: bool = False,
    goal: str = "produce compliant narrow evidence change",
    allowed_paths: list[str] | None = None,
) -> Path:
    session_dir = root / ".tether" / "sessions" / dirname
    report: dict[str, Any] = {
        "session_id": report_session_id,
        "mission_name": mission_name,
        "status": status,
        "model": report_model,
        "required_model": report_required_model,
        "review": {"enabled": True, "verdict": verdict},
        "verification_results": [
            {"command": "pytest -q", "passed": True, "exit_code": 0}
        ],
        "sandbox_violations": [],
        "cumulative_usage": {"send_count": 2},
        "changed_files": list(changed_files or []),
        "checkpoint_info": {
            "created": True,
            "is_git_repo": True,
            "original_head": head,
            "ref": "refs/tether/checkpoint/test",
            "dirty": False,
            "warning": None,
        },
    }
    if report_session_id is None:
        report["session_id"] = None
    mission_doc: dict[str, Any] = {
        "name": mission_doc_name or mission_name,
        "goal": goal,
        "allowed_paths": (
            list(allowed_paths)
            if allowed_paths is not None
            else ["src/core.py"]
        ),
        "required_model": mission_required_model,
        "verification": {
            "mutation": (
                {"enabled": True, "fail_below": 1.0}
                if mutation_enabled else None
            )
        },
    }
    _write_json(session_dir / "report.json", report)
    _write_json(session_dir / "mission.json", mission_doc)
    return session_dir


@pytest.mark.parametrize(
    ("kwargs", "needle"),
    [
        ({"report_model": WRONG_MODEL}, "field 'model'"),
        ({"report_required_model": WRONG_MODEL}, "required_model"),
        ({"mission_required_model": WRONG_MODEL}, "required_model"),
        ({"mission_doc_name": "different-name"}, "does not match report"),
    ],
)
def test_discover_sessions_invalid_model_or_name_fails_closed(
    tmp_path: Path, kwargs: dict[str, Any], needle: str
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_root.mkdir(parents=True)
    qed_root.mkdir(parents=True)
    _make_session(
        tether_root,
        "20261220-000000-current-mission-invalidcontract",
        "current-mission",
        "1" * 40,
        **kwargs,
    )
    with pytest.raises(GEN.EvidenceError, match=needle):
        GEN.discover_sessions(
            tether_root,
            qed_root,
            REQUIRED_MODEL,
            current_missions=["current-mission"],
            live_heads={"tether": "1" * 40},
        )


def test_discover_sessions_invalid_checkpoint_head_fails_closed(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_root.mkdir(parents=True)
    qed_root.mkdir(parents=True)
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": REQUIRED_MODEL,
            "current_missions": ["current-mission"],
        },
    )
    _make_session(
        tether_root,
        "20261220-000000-current-mission-badhead1",
        "current-mission",
        "not-a-40-hex-head",
    )
    with pytest.raises(GEN.EvidenceError, match="original_head"):
        GEN.discover_sessions(tether_root, qed_root, REQUIRED_MODEL)


def test_discover_sessions_missing_checkpoint_head_fails_closed(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_root.mkdir(parents=True)
    qed_root.mkdir(parents=True)
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": REQUIRED_MODEL,
            "current_missions": ["current-mission"],
        },
    )
    session_dir = _make_session(
        tether_root,
        "20261220-000000-current-mission-missinghead",
        "current-mission",
        "1" * 40,
    )
    report_path = session_dir / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["checkpoint_info"].pop("original_head")
    _write_json(report_path, report)
    with pytest.raises(GEN.EvidenceError, match="original_head"):
        GEN.discover_sessions(
            tether_root,
            qed_root,
            REQUIRED_MODEL,
            live_heads={"tether": "1" * 40},
        )


def test_discover_sessions_duplicate_session_id_fails_closed(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    tether_root.mkdir(parents=True)
    qed_root.mkdir(parents=True)
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": REQUIRED_MODEL,
            "current_missions": ["current-mission"],
        },
    )
    _make_session(
        tether_root,
        "20261220-000000-current-mission-aaa111",
        "current-mission",
        "1" * 40,
        report_session_id="duplicate-id",
    )
    _make_session(
        tether_root,
        "20261220-000000-current-mission-bbb222",
        "current-mission",
        "2" * 40,
        report_session_id="duplicate-id",
    )
    with pytest.raises(GEN.EvidenceError, match="duplicate session_id"):
        GEN.discover_sessions(tether_root, qed_root, REQUIRED_MODEL)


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
    _git(repo, "config", "user.email", "tether-gen-test@example.invalid")
    _git(repo, "config", "user.name", "Tether Generator Test")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    return _git(repo, "rev-parse", "HEAD")


def test_discover_sessions_expected_checkpoint_head_only_at_live_head(
    tmp_path: Path,
):
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    old_head = _init_git_repo(tether_root, {"src/core.py": "VALUE = 1\n"})
    (tether_root / "src" / "core.py").write_text(
        "VALUE = 2\n", encoding="utf-8"
    )
    _git(tether_root, "add", "-A")
    _git(tether_root, "commit", "-q", "-m", "later product commit")
    live_head = _git(tether_root, "rev-parse", "HEAD")
    _init_git_repo(qed_root, {"parser.py": "VALUE = 1\n"})
    _write_json(
        tether_root / "TWO_REPO_CURRENT_MISSIONS.json",
        {
            "required_model": REQUIRED_MODEL,
            "current_missions": ["mission-live", "mission-older"],
        },
    )
    _make_session(
        tether_root,
        "20261220-000000-mission-live-111111111111",
        "mission-live",
        live_head,
    )
    _make_session(
        tether_root,
        "20261220-000001-mission-older-222222222222",
        "mission-older",
        old_head,
    )
    sessions = GEN.discover_sessions(
        tether_root, qed_root, REQUIRED_MODEL
    )
    assert sessions == [
        {
            "repo": "tether",
            "mission": "mission-live",
            "session_id": "111111111111",
            "expected_checkpoint_head": live_head,
            "require_change": False,
            "expect_mutation": False,
        },
        {
            "repo": "tether",
            "mission": "mission-older",
            "session_id": "222222222222",
            "require_change": False,
            "expect_mutation": False,
        },
    ]
    assert "expected_checkpoint_head" not in sessions[1]


def _write_valid_generated_session(
    root: Path,
    repo: str,
    mission: str,
    session_id: str,
    head: str,
    require_change: bool,
    expect_mutation: bool,
    send_count: int = 2,
) -> Path:
    dirname = f"20261220-000000-{mission}-{session_id}"
    session_dir = root / ".tether" / "sessions" / dirname
    allowed = ["src/core.py"] if repo == "tether" else ["parser.py"]
    mission_doc: dict[str, Any] = {
        "name": mission,
        "goal": "produce compliant narrow evidence change",
        "allowed_paths": allowed,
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
            {"command": "pytest -q", "passed": True, "exit_code": 0}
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
    if expect_mutation:
        report["mutation"] = {
            "total": 2,
            "killed": 2,
            "survived": 0,
            "skipped": 0,
            "kill_rate": 1.0,
            "per_file": {"src/core.py": {"killed": 2, "survived": 0}},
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
    return session_dir


def _build_synthetic_two_repo_fixture(tmp_path: Path) -> dict[str, Any]:
    tether_root = tmp_path / "tether"
    qed_root = tmp_path / "QED"
    seed_bytes = {
        name: (EVIDENCE_SEED_DIR / f"{name}.json").read_bytes()
        for name in GEN.SEED_ARTIFACTS
    }
    tether_missions = [
        "two-repo-03-evidence-report",
        "qed-06-semantic-closure",
    ]
    tether_files = {
        ".gitignore": ".tether/\n",
        "src/core.py": "VALUE = 1\n",
        "tether.yaml": _pin_yaml(),
        "scripts/two_repo_report.py": REPORT_SCRIPT.read_text(
            encoding="utf-8"
        ),
        "scripts/complexity_accounting.py": COMPLEXITY_SCRIPT.read_text(
            encoding="utf-8"
        ),
        "TWO_REPO_CURRENT_MISSIONS.json": json.dumps(
            {
                "required_model": REQUIRED_MODEL,
                "current_missions": tether_missions,
            },
            indent=2,
        ) + "\n",
        "TWO_REPO_OBJECTIVE_LEDGER.md": _ledger_markdown(
            ["adapters/experimental.py"]
        ),
        "src/tether/adapters/experimental.py": (
            _experimental_adapter_source()
        ),
    }
    for name, data in seed_bytes.items():
        tether_files[f"evidence/{name}.json"] = data.decode("utf-8")
    tether_head = _init_git_repo(tether_root, tether_files)
    qed_files = {
        ".gitignore": ".tether/\n",
        "parser.py": "VALUE = 1\n",
        "CORE_SCOPE.json": json.dumps(
            {"core_modules": ["parser.py"]}
        ) + "\n",
        "tether.yaml": _pin_yaml(),
    }
    qed_head = _init_git_repo(qed_root, qed_files)
    _write_valid_generated_session(
        tether_root,
        "tether",
        "two-repo-03-evidence-report",
        "aaaa11112222",
        tether_head,
        require_change=True,
        expect_mutation=True,
        send_count=3,
    )
    _write_valid_generated_session(
        qed_root,
        "QED",
        "qed-06-semantic-closure",
        "bbbb22223333",
        qed_head,
        require_change=False,
        expect_mutation=False,
        send_count=2,
    )
    return {
        "tether_root": tether_root,
        "qed_root": qed_root,
        "tether_head": tether_head,
        "qed_head": qed_head,
        "seed_bytes": seed_bytes,
    }


def test_generate_objective_evidence_writes_artifacts_manifest_and_report(
    tmp_path: Path,
):
    fixture = _build_synthetic_two_repo_fixture(tmp_path)
    tether_root = fixture["tether_root"]
    qed_root = fixture["qed_root"]
    out_dir = tether_root / ".tether" / "evidence"
    manifest_path = out_dir / "EVIDENCE_MANIFEST.json"
    out_json = out_dir / "REPORT.json"
    out_md = out_dir / "REPORT.md"
    gate_calls: list[tuple[list[str], Path | None]] = []

    def fake_gate_runner(argv: list[str], cwd: Path) -> Any:
        assert isinstance(argv, list)
        gate_calls.append((list(argv), cwd))
        return subprocess.CompletedProcess(
            argv, 0, stdout="ok", stderr=""
        )

    manifest = GEN.generate_objective_evidence(
        tether_root,
        qed_root,
        out_dir,
        manifest_path,
        out_json,
        out_md,
        runner=GEN.run_command,
        gate_runner=fake_gate_runner,
    )
    assert len(gate_calls) == 5
    assert all(isinstance(argv, list) for argv, _ in gate_calls)
    for name in GEN.OBJECTIVE_ARTIFACTS:
        assert (out_dir / f"{name}.json").is_file()
    assert GEN.SEED_ARTIFACTS == ("baseline", "rescue_ledger")
    assert set(fixture["seed_bytes"]) == {"baseline", "rescue_ledger"}
    for name, expected in fixture["seed_bytes"].items():
        assert (out_dir / f"{name}.json").read_bytes() == expected

    mutation_payload = json.loads(
        (out_dir / "mutation_registry.json").read_text(encoding="utf-8")
    )
    assert mutation_payload == {
        "schema": "mutation-registry/v1",
        "measured": False,
        "entries": [],
        "coverage": {
            "declared_modules": [
                "parser.py",
                "src/tether/adapters/experimental.py",
            ],
            "measured_modules": [],
            "missing_modules": [
                "parser.py",
                "src/tether/adapters/experimental.py",
            ],
        },
    }
    semantic_payload = json.loads(
        (out_dir / "semantic_closure.json").read_text(encoding="utf-8")
    )
    assert semantic_payload == {
        "schema": "semantic-closure/v1",
        "measured": False,
        "mismatches": [],
    }
    utility_payload = json.loads(
        (out_dir / "utility_corpus.json").read_text(encoding="utf-8")
    )
    assert utility_payload == {
        "schema": "utility-corpus/v1",
        "measured": False,
        "shapes": {},
        "fault_classes": {},
    }

    gate_payload = json.loads(
        (out_dir / "gate_evidence.json").read_text(encoding="utf-8")
    )
    assert gate_payload["schema"] == "gate-evidence/v1"
    assert len(gate_payload["gates"]) == 5
    assert all(gate["passed"] is True for gate in gate_payload["gates"])
    claims_payload = json.loads(
        (out_dir / "claims_audit.json").read_text(encoding="utf-8")
    )
    assert claims_payload["schema"] == "claims-audit/v1"
    assert all(entry["stale"] is False for entry in claims_payload["claims"])

    stored_manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )
    assert stored_manifest == manifest
    assert stored_manifest["bounded_universe"] == (
        "tether/ and QED/ only; sibling repos absent"
    )
    assert stored_manifest["required_model"] == REQUIRED_MODEL
    assert stored_manifest["tether_head"] == fixture["tether_head"]
    assert stored_manifest["qed_head"] == fixture["qed_head"]
    assert stored_manifest["saturation_passes"] == []
    live_accounting = GEN.compute_complexity_accounting(
        tether_root, qed_root
    )
    assert stored_manifest["expected_complexity_accounting"] == (
        live_accounting
    )
    for forbidden in (
        "expected_objective",
        "objective",
        "baseline_objective",
        "final_objective",
    ):
        assert forbidden not in stored_manifest
    assert stored_manifest["sessions"] == [
        {
            "repo": "tether",
            "mission": "two-repo-03-evidence-report",
            "session_id": "aaaa11112222",
            "expected_checkpoint_head": fixture["tether_head"],
            "require_change": True,
            "expect_mutation": True,
        },
        {
            "repo": "QED",
            "mission": "qed-06-semantic-closure",
            "session_id": "bbbb22223333",
            "expected_checkpoint_head": fixture["qed_head"],
            "require_change": False,
            "expect_mutation": False,
        },
    ]
    objective_evidence = stored_manifest["objective_evidence"]
    assert list(objective_evidence) == [
        "baseline",
        "mutation_registry",
        "utility_corpus",
        "rescue_ledger",
        "semantic_closure",
        "gate_evidence",
        "claims_audit",
    ]
    for name, entry in objective_evidence.items():
        assert entry["path"].startswith(".tether/evidence/")
        artifact_path = tether_root / entry["path"]
        assert artifact_path.is_file()
        assert entry["sha256"] == _sha256(artifact_path)

    assert out_json.is_file() and out_md.is_file()
    report = json.loads(out_json.read_text(encoding="utf-8"))
    assert report["schema"] == "two-repo-evidence-report/v1"
    assert report["tether_head"] == fixture["tether_head"]
    assert report["qed_head"] == fixture["qed_head"]
    assert [entry["session_id"] for entry in report["sessions"]] == [
        "aaaa11112222",
        "bbbb22223333",
    ]
    assert report["objective"]["false_green_count"] == 0
    assert report["objective"]["utility_deficit"] is None
    assert report["objective"]["surviving_non_equivalent_mutants"] is None
    assert report["objective"]["semantic_mismatch_count"] is None
    assert report["objective"]["human_rescue_events"] == 0
    assert report["objective"]["stale_or_contradictory_claims"] == 0
    assert report["objective"]["unreproducible_gate_count"] == 0
    assert report["objective"]["sibling_repo_dependencies"] == 0
    assert report["rescue_historical_count"] == 19
    assert report["complexity_accounting"] == live_accounting
    assert (
        report["objective"]["core_lines_of_code"]
        == live_accounting["core_lines_of_code"]
    )


def test_generate_objective_evidence_missing_seed_fails_closed(
    tmp_path: Path,
):
    fixture = _build_synthetic_two_repo_fixture(tmp_path)
    tether_root = fixture["tether_root"]
    qed_root = fixture["qed_root"]
    (tether_root / "evidence" / "baseline.json").unlink()
    out_dir = tether_root / ".tether" / "evidence"
    out_json = out_dir / "REPORT.json"
    out_md = out_dir / "REPORT.md"

    def fake_gate_runner(argv: list[str], cwd: Path) -> Any:
        return subprocess.CompletedProcess(
            argv, 0, stdout="ok", stderr=""
        )

    with pytest.raises(GEN.EvidenceError, match="baseline"):
        GEN.generate_objective_evidence(
            tether_root,
            qed_root,
            out_dir,
            tmp_path / "MANIFEST.json",
            out_json,
            out_md,
            runner=GEN.run_command,
            gate_runner=fake_gate_runner,
        )
    assert not out_json.exists()
    assert not out_md.exists()
