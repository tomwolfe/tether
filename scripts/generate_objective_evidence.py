#!/usr/bin/env python3
"""Generate live objective evidence and a live two-repository manifest.

The generator copies the committed seed objective_evidence artifacts from
``<tether-root>/evidence/`` into ``--out-dir``, runs the real gates for
``gate_evidence``, computes the live claims audit, discovers genuine session
evidence, resolves live HEADs from both repositories, writes a runtime manifest
without any objective values, and drives ``scripts/two_repo_report.py``.

All subprocesses are invoked shell-free with argument lists, failures fail
closed with a nonzero exit status, and a failing gate is recorded honestly as
``passed: false`` rather than crashing the generator.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import inspect
import json
import math
import re
import shlex
import subprocess
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Sequence

import yaml

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)
_previous_dont_write_bytecode = sys.dont_write_bytecode
sys.dont_write_bytecode = True
try:
    _complexity_accounting = importlib.import_module(
        "complexity_accounting"
    )
finally:
    sys.dont_write_bytecode = _previous_dont_write_bytecode
compute_complexity_accounting = (
    _complexity_accounting.compute_complexity_accounting
)
ComplexityAccountingError = _complexity_accounting.ComplexityAccountingError

REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
SEED_ARTIFACTS = (
    "baseline",
    "rescue_ledger",
)
LIVE_ARTIFACT_NAMES = (
    "mutation_registry",
    "semantic_closure",
    "utility_corpus",
)
EQUIVALENCE_REGISTRY_SCHEMA = "equivalent-mutant-registry/v1"
MUTATION_MEASUREMENT_SCHEMA = "mutation-measurement/v1"
MUTATION_REGISTRY_SCHEMA = "mutation-registry/v1"
SEMANTIC_CLOSURE_SCHEMA = "semantic-closure/v1"
UTILITY_CORPUS_SCHEMA = "utility-corpus/v1"
HOLDOUT_RESULTS_SCHEMA = "holdout-results/v1"
CACHE_ALLOWED_PATHS = frozenset({
    ".ruff_cache/**",
    ".pytest_cache/**",
    ".mypy_cache/**",
    "**/__pycache__/**",
})
_SALVAGE_NAME_TOKEN_RE = re.compile(r"(?<![a-z0-9])salvage(?![a-z0-9])")
_EXTERNAL_PATH_TOKEN_RE = re.compile(
    r"/(?:private/var|var/folders|private/tmp|var/tmp|tmp|temp|isolated)"
    r"(?![a-z0-9_])"
)
_CP_COMMAND_TOKEN_RE = re.compile(r"\bcp\b")
_RUN_ONLY_COPY_SENTENCE_RE = re.compile(
    r'run only this copy command'
    r'(?: with a shell tool, then reply "done" and stop immediately\.)?'
)
OBJECTIVE_ARTIFACTS = (
    "baseline",
    "mutation_registry",
    "utility_corpus",
    "rescue_ledger",
    "semantic_closure",
    "gate_evidence",
    "claims_audit",
)
NON_GOALS = (
    "No unrestricted global minimality claim: bounded to tether/ and QED/ only.",
    "No sibling repositories or pre-existing .tether session state are required.",
    "Unmeasured objective components remain null, never zero.",
)
RESIDUAL_RISKS = (
    "Unmeasured semantic closure, mutation enumeration, and utility corpus "
    "components remain null.",
    "Only genuine successful approved current-mission sessions pinning the "
    "required model are included; missing session evidence fails closed.",
)


class EvidenceError(RuntimeError):
    """A fail-closed evidence generation failure."""


CommandRunner = Callable[..., Any]


def run_command(
    argv: Sequence[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a shell-free command and return its CompletedProcess."""
    command = [str(part) for part in argv]
    try:
        return subprocess.run(
            command,
            cwd=str(cwd) if cwd is not None else None,
            env=dict(env) if env is not None else None,
            capture_output=True,
            text=True,
            check=False,
            shell=False,
        )
    except OSError as exc:
        return subprocess.CompletedProcess(
            command, 127, stdout="", stderr=str(exc)
        )


def _call_runner(
    runner: CommandRunner,
    argv: Sequence[str],
    *,
    cwd: Path,
) -> Any:
    """Invoke an injected runner, supporting one-arg and cwd-aware fakes."""
    command = [str(part) for part in argv]
    try:
        signature = inspect.signature(runner)
    except (TypeError, ValueError):
        return runner(command, cwd=cwd)
    parameters = signature.parameters
    accepts_cwd = "cwd" in parameters or any(
        parameter.kind is inspect.Parameter.VAR_KEYWORD
        for parameter in parameters.values()
    )
    if accepts_cwd:
        return runner(command, cwd=cwd)
    return runner(command)


def _returncode(proc: Any) -> int:
    value = getattr(proc, "returncode", None)
    if isinstance(value, bool) or not isinstance(value, int):
        raise EvidenceError(
            f"command runner returned invalid returncode {value!r}"
        )
    return value


def _text_attr(proc: Any, name: str) -> str:
    value = getattr(proc, name, "")
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value)


def _resolve_head(repo: Path, runner: CommandRunner) -> str:
    proc = _call_runner(
        runner,
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        cwd=repo,
    )
    rc = _returncode(proc)
    stdout = _text_attr(proc, "stdout")
    stderr = _text_attr(proc, "stderr")
    if rc != 0:
        detail = stderr.strip() or stdout.strip() or f"exit {rc}"
        raise EvidenceError(f"repo {repo}: git rev-parse HEAD failed: {detail}")
    head = stdout.strip()
    if not HEX40.match(head):
        raise EvidenceError(
            f"repo {repo}: git rev-parse HEAD returned invalid HEAD {head!r}"
        )
    return head


def build_gate_evidence(
    tether_root: Path,
    qed_root: Path,
    runner: CommandRunner = run_command,
) -> dict[str, Any]:
    """Run the five live gates and record honest pass/fail results."""
    abs_tether = Path(tether_root).resolve()
    abs_qed = Path(qed_root).resolve()
    gate_specs: list[tuple[str, list[str], Path]] = [
        (
            "tether pytest",
            ["python3", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
            abs_tether,
        ),
        (
            "tether ruff",
            ["ruff", "check", "src", "tests"],
            abs_tether,
        ),
        (
            "tether mypy",
            ["mypy", "src/tether"],
            abs_tether,
        ),
        (
            "QED pytest",
            [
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
            ],
            abs_qed,
        ),
        (
            "cleanroom clone/toolchain check",
            [
                "python3",
                "tools/two_repo_cleanroom_gate.py",
                "--tether-root",
                str(abs_tether),
                "--qed-root",
                str(abs_qed),
                "--skip-tests",
            ],
            abs_tether,
        ),
    ]
    gates: list[dict[str, Any]] = []
    for name, argv, cwd in gate_specs:
        passed = False
        try:
            proc = _call_runner(runner, argv, cwd=cwd)
            passed = _returncode(proc) == 0
        except Exception:  # noqa: BLE001 - honest gate failure, never crash
            passed = False
        gates.append({
            "name": name,
            "command": shlex.join(argv),
            "passed": passed,
        })
    return {"schema": "gate-evidence/v1", "gates": gates}


def _command_tokens(raw: Any) -> list[str] | None:
    if isinstance(raw, str):
        try:
            tokens = shlex.split(raw)
        except ValueError:
            return None
    elif isinstance(raw, list):
        if not raw or not all(
            isinstance(token, str) and token for token in raw
        ):
            return None
        tokens = list(raw)
    else:
        return None
    return tokens if tokens else None


def _is_wrapper_token(token: str) -> bool:
    norm = token.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm == "scripts/opencode_tty.py" or norm.endswith(
        "/scripts/opencode_tty.py"
    )


def _adapter_pin_ok(raw: Any, required_model: str) -> bool:
    if not isinstance(raw, dict):
        return False
    tokens = _command_tokens(raw.get("command"))
    if tokens is None:
        return False
    wrapper_index: int | None = None
    for index, token in enumerate(tokens):
        if _is_wrapper_token(token):
            wrapper_index = index
            break
    if wrapper_index is None:
        return False
    model_index = wrapper_index + 1
    if model_index >= len(tokens) or tokens[model_index] != required_model:
        return False
    trailing = tokens[model_index + 1:]
    if trailing not in ([], ["{prompt}"]):
        return False
    env = raw.get("env")
    if not isinstance(env, dict):
        return False
    return env.get("OPENCODE_MODEL") == required_model


def _yaml_pins_wrapper(path: Path, required_model: str) -> bool:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    try:
        payload = yaml.safe_load(text)
    except yaml.YAMLError:
        return False
    if not isinstance(payload, dict):
        return False
    adapters = payload.get("adapters")
    if not isinstance(adapters, dict):
        return False
    if not _adapter_pin_ok(adapters.get("opencode"), required_model):
        return False
    if "command" in adapters and not _adapter_pin_ok(
        adapters.get("command"), required_model
    ):
        return False
    return True


def _missions_pin_ok(tether_root: Path, required_model: str) -> bool:
    path = tether_root / "TWO_REPO_CURRENT_MISSIONS.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    if payload.get("required_model") != required_model:
        return False
    missions = payload.get("current_missions")
    return (
        isinstance(missions, list)
        and bool(missions)
        and all(
            isinstance(mission, str) and mission.strip()
            for mission in missions
        )
    )


def _class_literal_assignments(
    class_node: ast.ClassDef,
) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for stmt in class_node.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id in {"name", "verified"}
                    and isinstance(stmt.value, ast.Constant)
                ):
                    values[target.id] = stmt.value.value
        elif isinstance(stmt, ast.AnnAssign):
            target = stmt.target
            if (
                isinstance(target, ast.Name)
                and target.id in {"name", "verified"}
                and isinstance(stmt.value, ast.Constant)
            ):
                values[target.id] = stmt.value.value
    return values


def _adapter_docstrings_match_registry(tether_root: Path) -> bool:
    path = (
        tether_root
        / "src"
        / "tether"
        / "adapters"
        / "experimental.py"
    )
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
        return False
    module_doc = ast.get_docstring(tree) or ""
    adapter_classes: list[tuple[ast.ClassDef, bool]] = []
    module_has_verified_true = False
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        values = _class_literal_assignments(node)
        name = values.get("name")
        verified = values.get("verified")
        if verified is True:
            module_has_verified_true = True
        if isinstance(name, str) and type(verified) is bool:
            adapter_classes.append((node, verified))
    if not adapter_classes:
        return False
    module_compact = re.sub(r"\s+", "", module_doc).lower()
    if (
        "status:experimental/unverified" in module_compact
        and module_has_verified_true
    ):
        return False
    for class_node, verified in adapter_classes:
        class_doc = " ".join(
            (ast.get_docstring(class_node) or "").lower().split()
        )
        if verified:
            if (
                "unverified" in class_doc
                or "experimental / unverified" in class_doc
                or "experimental preset" in class_doc
            ):
                return False
        elif (
            "verified preset" in class_doc
            and "unverified" not in class_doc
            and "experimental" not in class_doc
        ):
            return False
    return True


def _ledger_section_lines(
    lines: list[str], heading: str
) -> list[str] | None:
    target = heading.strip()
    start: int | None = None
    for index, line in enumerate(lines):
        if line.strip() == target:
            start = index + 1
            break
    if start is None:
        return None
    section: list[str] = []
    for line in lines[start:]:
        if line.lstrip().startswith("#"):
            break
        section.append(line)
    return section


def _ledger_bullet_lines(section_lines: list[str]) -> list[str]:
    bullet_lines: list[str] = []
    in_bullets = False
    for line in section_lines:
        if line.startswith("- "):
            in_bullets = True
            bullet_lines.append(line)
        elif in_bullets:
            if not line.strip():
                continue
            if line[:1].isspace():
                bullet_lines.append(line)
            else:
                break
    return bullet_lines


def _backticked_python_modules(lines: list[str]) -> list[str]:
    text = "\n".join(lines)
    return re.findall(r"`([^`]+\.py)`", text)


def _normalize_tether_ledger_module(token: str) -> str:
    value = token.strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    marker = "src/tether/"
    if marker in value:
        return value.split(marker, 1)[1]
    return value


def _live_tether_module_paths(tether_root: Path) -> set[str] | None:
    source_root = tether_root / "src" / "tether"
    if not source_root.is_dir():
        return None
    try:
        files = [
            path
            for path in source_root.rglob("*.py")
            if path.is_file()
        ]
        return {
            path.relative_to(source_root).as_posix()
            for path in files
        }
    except OSError:
        return None


def _ledger_inventory_matches_tree(
    tether_root: Path, qed_root: Path
) -> bool:
    ledger_path = tether_root / "TWO_REPO_OBJECTIVE_LEDGER.md"
    try:
        lines = ledger_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return False
    tether_section = _ledger_section_lines(
        lines, "### 1.1 Tether core modules"
    )
    qed_section = _ledger_section_lines(
        lines, "### 1.2 QED core modules"
    )
    if tether_section is None or qed_section is None:
        return False
    listed_tether = {
        _normalize_tether_ledger_module(token)
        for token in _backticked_python_modules(
            _ledger_bullet_lines(tether_section)
        )
    }
    live_tether = _live_tether_module_paths(tether_root)
    if live_tether is None or listed_tether != live_tether:
        return False
    for token in _backticked_python_modules(
        _ledger_bullet_lines(qed_section)
    ):
        module = token.strip().replace("\\", "/")
        while module.startswith("./"):
            module = module[2:]
        if "/" in module or not module.endswith(".py"):
            return False
        if not (qed_root / module).is_file():
            return False
    return True


def build_claims_audit(
    tether_root: Path,
    qed_root: Path,
    required_model: str,
) -> dict[str, Any]:
    """Compute live claim staleness checks for configuration pins."""
    tether_root = Path(tether_root)
    qed_root = Path(qed_root)
    claims = [
        {
            "claim": (
                "tether/tether.yaml contains the pinned "
                "scripts/opencode_tty.py invocation and required model "
                f"{required_model}"
            ),
            "stale": not _yaml_pins_wrapper(
                tether_root / "tether.yaml", required_model
            ),
        },
        {
            "claim": (
                "QED/tether.yaml contains the pinned "
                "scripts/opencode_tty.py invocation and required model "
                f"{required_model}"
            ),
            "stale": not _yaml_pins_wrapper(
                qed_root / "tether.yaml", required_model
            ),
        },
        {
            "claim": (
                "TWO_REPO_CURRENT_MISSIONS.json required_model equals "
                f"{required_model} and current_missions is nonempty"
            ),
            "stale": not _missions_pin_ok(tether_root, required_model),
        },
        {
            "claim": (
                "adapter docstrings in "
                "src/tether/adapters/experimental.py match the "
                "verified registry"
            ),
            "stale": not _adapter_docstrings_match_registry(tether_root),
        },
        {
            "claim": (
                "TWO_REPO_OBJECTIVE_LEDGER.md ledger inventory matches "
                "the live tether source tree and QED core modules"
            ),
            "stale": not _ledger_inventory_matches_tree(
                tether_root, qed_root
            ),
        },
    ]
    return {"schema": "claims-audit/v1", "claims": claims}


def _load_current_missions(tether_root: Path) -> list[str]:
    path = tether_root / "TWO_REPO_CURRENT_MISSIONS.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvidenceError(
            f"TWO_REPO_CURRENT_MISSIONS.json: cannot read {path}: {exc}"
        ) from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError(
            f"TWO_REPO_CURRENT_MISSIONS.json: malformed JSON in {path}: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise EvidenceError(
            f"TWO_REPO_CURRENT_MISSIONS.json: expected a JSON object in {path}"
        )
    missions = payload.get("current_missions")
    if not isinstance(missions, list):
        raise EvidenceError(
            "TWO_REPO_CURRENT_MISSIONS.json: field 'current_missions' "
            f"expected list, got {missions!r}"
        )
    for index, mission in enumerate(missions):
        if not isinstance(mission, str) or not mission.strip():
            raise EvidenceError(
                "TWO_REPO_CURRENT_MISSIONS.json: field "
                f"'current_missions[{index}]' expected nonempty string, "
                f"got {mission!r}"
            )
    return missions


def _load_json_object(path: Path) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _load_live_json_object(path: Path, label: str) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise EvidenceError(
            f"{label}: cannot read {path}: {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceError(
            f"{label}: invalid UTF-8 in {path}: {exc}"
        ) from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise EvidenceError(
            f"{label}: malformed JSON in {path}: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise EvidenceError(
            f"{label}: expected a JSON object in {path}"
        )
    return payload


def _require_nonnegative_int(
    payload: dict[str, Any], field_name: str, label: str
) -> int:
    value = payload.get(field_name)
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise EvidenceError(
            f"{label}: field '{field_name}' expected nonnegative integer, "
            f"got {value!r}"
        )
    return value


def load_equivalence_registries(
    tether_root: Path, qed_root: Path
) -> dict[tuple[str, str, str, str], str]:
    """Load and validate top-level equivalence registries from both repos."""
    registries: dict[tuple[str, str, str, str], str] = {}
    for repo_label, root in (
        ("tether", Path(tether_root)),
        ("QED", Path(qed_root)),
    ):
        if not root.is_dir():
            raise EvidenceError(
                f"equivalence registry: repo root is not a directory: {root}"
            )
        try:
            paths = sorted(
                (
                    path
                    for path in root.glob("*_equivalents.json")
                    if path.is_file()
                ),
                key=lambda path: path.name,
            )
        except OSError as exc:
            raise EvidenceError(
                f"equivalence registry: cannot scan {root}: {exc}"
            ) from exc
        for path in paths:
            label = f"equivalence registry {repo_label}/{path.name}"
            payload = _load_live_json_object(path, label)
            if payload.get("schema") != EQUIVALENCE_REGISTRY_SCHEMA:
                raise EvidenceError(
                    f"{label}: field 'schema' expected "
                    f"{EQUIVALENCE_REGISTRY_SCHEMA!r}, got "
                    f"{payload.get('schema')!r}"
                )
            entries = payload.get("entries")
            if not isinstance(entries, list):
                raise EvidenceError(
                    f"{label}: field 'entries' expected list, got {entries!r}"
                )
            for index, entry in enumerate(entries):
                base = f"{label}: field 'entries[{index}]'"
                if not isinstance(entry, dict):
                    raise EvidenceError(f"{base} must be an object")
                values: list[str] = []
                for key in ("file", "site", "operator"):
                    value = entry.get(key)
                    if not isinstance(value, str) or not value.strip():
                        raise EvidenceError(
                            f"{base}.{key} expected nonempty string, "
                            f"got {value!r}"
                        )
                    if "*" in value or "?" in value:
                        raise EvidenceError(
                            f"{base}.{key} contains wildcard characters, "
                            f"which are rejected: {value!r}"
                        )
                    values.append(value)
                argument = entry.get("equivalence_argument")
                if not isinstance(argument, str) or not argument.strip():
                    raise EvidenceError(
                        f"{base}.equivalence_argument expected nonempty "
                        f"equivalence argument, got {argument!r}"
                    )
                file_value, site_value, operator_value = values
                key = (repo_label, file_value, site_value, operator_value)
                if key in registries:
                    raise EvidenceError(
                        f"{base}: duplicate equivalence entry for "
                        f"repo={repo_label!r}, file={file_value!r}, "
                        f"site={site_value!r}, operator={operator_value!r}"
                    )
                registries[key] = argument
    return registries


def _validate_report_module(root: Path, module: Any, label: str) -> str:
    if (
        not isinstance(module, str)
        or not module.strip()
        or module != module.strip()
        or "\x00" in module
        or "\\" in module
        or module.startswith("/")
    ):
        raise EvidenceError(
            f"{label}: field 'module' expected nonempty relative .py path, "
            f"got {module!r}"
        )
    parts = module.split("/")
    if (
        any(part in ("", ".", "..") for part in parts)
        or not module.endswith(".py")
    ):
        raise EvidenceError(
            f"{label}: field 'module' expected nonempty relative .py path, "
            f"got {module!r}"
        )
    root_resolved = root.resolve()
    try:
        resolved = (root / module).resolve()
    except OSError as exc:
        raise EvidenceError(
            f"{label}: field 'module' cannot resolve {module!r}: {exc}"
        ) from exc
    if root_resolved not in resolved.parents:
        raise EvidenceError(
            f"{label}: field 'module' resolves outside repo root: "
            f"{module!r}"
        )
    if not resolved.is_file():
        raise EvidenceError(
            f"{label}: field 'module' file does not exist in repo: "
            f"{module!r}"
        )
    return module


def _git_is_ancestor(
    repo_root: Path, ancestor: str, descendant: str
) -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "merge-base",
                "--is-ancestor",
                ancestor,
                descendant,
            ],
            capture_output=True,
            text=True,
            check=False,
            shell=False,
        )
    except OSError as exc:
        return False, str(exc)
    if proc.returncode == 0:
        return True, ""
    detail = (proc.stderr or proc.stdout or "").strip()
    return False, detail or f"exit {proc.returncode}"


def _git_show_file_bytes(
    repo_root: Path, commit: str, module: str
) -> tuple[bytes | None, str]:
    try:
        proc = subprocess.run(
            [
                "git",
                "-C",
                str(repo_root),
                "show",
                f"{commit}:{module}",
            ],
            capture_output=True,
            check=False,
            shell=False,
        )
    except OSError as exc:
        return None, str(exc)
    if proc.returncode != 0:
        detail = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
        return None, detail or f"exit {proc.returncode}"
    return proc.stdout, ""


def _declared_tether_modules(tether_root: Path) -> list[str]:
    source_root = tether_root / "src" / "tether"
    if not source_root.is_dir():
        return []
    try:
        files = sorted(
            path
            for path in source_root.rglob("*.py")
            if path.is_file()
        )
    except OSError as exc:
        raise EvidenceError(
            f"tether core module scan failed under {source_root}: {exc}"
        ) from exc
    resolved_root = tether_root.resolve()
    modules: list[str] = []
    for path in files:
        try:
            modules.append(path.resolve().relative_to(resolved_root).as_posix())
        except (OSError, ValueError) as exc:
            raise EvidenceError(
                f"tether core module {path}: cannot resolve inside "
                f"{resolved_root}: {exc}"
            ) from exc
    return modules


def _declared_qed_modules(qed_root: Path) -> list[str]:
    scope_path = qed_root / "CORE_SCOPE.json"
    label = f"CORE_SCOPE.json ({scope_path})"
    payload = _load_live_json_object(scope_path, label)
    modules = payload.get("core_modules")
    if not isinstance(modules, list) or not modules:
        raise EvidenceError(
            f"{label}: field 'core_modules' expected nonempty list, "
            f"got {modules!r}"
        )
    declared: list[str] = []
    for index, module in enumerate(modules):
        base = f"{label}: field 'core_modules[{index}]'"
        if (
            not isinstance(module, str)
            or not module.strip()
            or module != module.strip()
            or "\x00" in module
            or "\\" in module
            or module.startswith("/")
            or any(
                part in ("", ".", "..") for part in module.split("/")
            )
        ):
            raise EvidenceError(
                f"{base} expected nonempty relative module path, "
                f"got {module!r}"
            )
        declared.append(module)
    return declared


def build_mutation_registry(
    tether_root: Path,
    qed_root: Path,
    live_heads: dict[str, str],
    equivalence_registries: dict[tuple[str, str, str, str], str] | None = None,
) -> dict[str, Any]:
    """Ingest live mutation measurement reports into the registry artifact."""
    tether_root = Path(tether_root).resolve()
    qed_root = Path(qed_root).resolve()
    if equivalence_registries is None:
        equivalence_registries = load_equivalence_registries(
            tether_root, qed_root
        )
    repo_roots = {"tether": tether_root, "QED": qed_root}
    resolved_live_heads: dict[str, str] = {}
    for repo_label in ("tether", "QED"):
        head = live_heads.get(repo_label)
        if not isinstance(head, str) or not HEX40.match(head):
            raise EvidenceError(
                f"live HEAD for repo {repo_label} expected 40-hex commit, "
                f"got {head!r}"
            )
        resolved_live_heads[repo_label] = head

    reports_dir = tether_root / "evidence" / "mutation_reports"
    report_paths: list[Path] = []
    if reports_dir.exists() or reports_dir.is_symlink():
        if not reports_dir.is_dir():
            raise EvidenceError(
                f"mutation reports path is not a directory: {reports_dir}"
            )
        try:
            report_paths = sorted(
                (
                    path
                    for path in reports_dir.glob("*.json")
                    if path.is_file()
                ),
                key=lambda path: path.name,
            )
        except OSError as exc:
            raise EvidenceError(
                f"cannot scan mutation reports directory {reports_dir}: "
                f"{exc}"
            ) from exc

    entries: list[dict[str, Any]] = []
    measured_modules: set[str] = set()
    used_equivalence: set[tuple[str, str, str, str]] = set()
    for report_path in report_paths:
        label = f"mutation report {report_path.name}"
        payload = _load_live_json_object(report_path, label)
        if payload.get("schema") != MUTATION_MEASUREMENT_SCHEMA:
            raise EvidenceError(
                f"{label}: field 'schema' expected "
                f"{MUTATION_MEASUREMENT_SCHEMA!r}, got "
                f"{payload.get('schema')!r}"
            )
        repo_label = payload.get("repo")
        if repo_label not in repo_roots:
            raise EvidenceError(
                f"{label}: field 'repo' expected 'tether' or 'QED', "
                f"got {repo_label!r}"
            )
        repo_root = repo_roots[repo_label]
        module = _validate_report_module(
            repo_root, payload.get("module"), label
        )
        try:
            current_module_bytes = (repo_root / module).read_bytes()
        except OSError as exc:
            raise EvidenceError(
                f"{label}: cannot read module {module!r}: {exc}"
            ) from exc
        current_module_sha256 = hashlib.sha256(
            current_module_bytes
        ).hexdigest()
        module_sha256 = payload.get("module_sha256")
        if (
            not isinstance(module_sha256, str)
            or not HEX64.match(module_sha256)
        ):
            raise EvidenceError(
                f"{label}: field 'module_sha256' expected 64-hex string, "
                f"got {module_sha256!r}"
            )
        if module_sha256.lower() != current_module_sha256:
            raise EvidenceError(
                f"{label}: stale HEAD report for repo {repo_label}: "
                f"module_sha256 mismatch for {module!r}: report "
                f"{module_sha256!r} does not match current module sha256 "
                f"{current_module_sha256!r}"
            )
        head = payload.get("head")
        if not isinstance(head, str) or not HEX40.match(head):
            raise EvidenceError(
                f"{label}: field 'head' expected 40-hex commit, got {head!r}"
            )
        live_head = resolved_live_heads[repo_label]
        if head.lower() != live_head.lower():
            is_ancestor, ancestor_detail = _git_is_ancestor(
                repo_root, head, live_head
            )
            if not is_ancestor:
                raise EvidenceError(
                    f"{label}: stale HEAD for repo {repo_label}: report head "
                    f"{head} is not an ancestor of live HEAD {live_head}"
                    + (
                        f" ({ancestor_detail})"
                        if ancestor_detail
                        else ""
                    )
                )
            blob_bytes, show_detail = _git_show_file_bytes(
                repo_root, head, module
            )
            if blob_bytes is None:
                raise EvidenceError(
                    f"{label}: stale HEAD for repo {repo_label}: cannot read "
                    f"module {module!r} at report head {head}: {show_detail}"
                )
            blob_sha256 = hashlib.sha256(blob_bytes).hexdigest()
            if blob_sha256 != module_sha256.lower():
                raise EvidenceError(
                    f"{label}: stale HEAD for repo {repo_label}: module "
                    f"{module!r} bytes at report head {head} differ from "
                    f"module_sha256 {module_sha256!r}"
                )
        required_model = payload.get("required_model")
        if required_model != REQUIRED_MODEL:
            raise EvidenceError(
                f"{label}: field 'required_model' expected "
                f"{REQUIRED_MODEL!r}, got {required_model!r}"
            )
        generated = _require_nonnegative_int(payload, "generated", label)
        killed = _require_nonnegative_int(payload, "killed", label)
        survived = _require_nonnegative_int(payload, "survived", label)
        timeout = _require_nonnegative_int(payload, "timeout", label)
        if generated != killed + survived + timeout:
            raise EvidenceError(
                f"{label}: generated {generated} does not equal "
                f"killed+survived+timeout = "
                f"{killed + survived + timeout}"
            )
        denominator = killed + survived
        expected_kill_rate = (
            round(killed / denominator, 4) if denominator else 0.0
        )
        kill_rate = payload.get("kill_rate")
        if (
            isinstance(kill_rate, bool)
            or not isinstance(kill_rate, (int, float))
            or not math.isfinite(float(kill_rate))
        ):
            raise EvidenceError(
                f"{label}: field 'kill_rate' expected numeric, "
                f"got {kill_rate!r}"
            )
        if kill_rate != expected_kill_rate:
            raise EvidenceError(
                f"{label}: kill_rate mismatch: report {kill_rate!r} != "
                f"computed {expected_kill_rate!r}"
            )
        survivors = payload.get("survivors")
        if not isinstance(survivors, list):
            raise EvidenceError(
                f"{label}: field 'survivors' expected list, "
                f"got {survivors!r}"
            )
        for index, row in enumerate(survivors):
            base = f"{label}: field 'survivors[{index}]'"
            if not isinstance(row, dict):
                raise EvidenceError(f"{base} must be an object")
            site = row.get("site")
            if not isinstance(site, str) or not site.strip():
                raise EvidenceError(
                    f"{base}.site expected nonempty string, got {site!r}"
                )
            operator = row.get("operator")
            if not isinstance(operator, str) or not operator.strip():
                raise EvidenceError(
                    f"{base}.operator expected nonempty string, "
                    f"got {operator!r}"
                )
            status = row.get("status")
            if status not in {"survived", "timeout"}:
                raise EvidenceError(
                    f"{base}.status expected 'survived' or 'timeout', "
                    f"got {status!r}"
                )
            key = (repo_label, module, site, operator)
            entry: dict[str, Any] = {
                "file": module,
                "site": site,
                "operator": operator,
            }
            if key in equivalence_registries:
                used_equivalence.add(key)
                entry["status"] = "equivalent"
                entry["equivalence_argument"] = equivalence_registries[key]
            else:
                entry["status"] = status
            entries.append(entry)
        measured_modules.add(module)

    for key in equivalence_registries:
        if key not in used_equivalence:
            repo_label, file_name, site, operator = key
            raise EvidenceError(
                f"unused equivalence entry: repo={repo_label!r}, "
                f"file={file_name!r}, site={site!r}, operator={operator!r}"
            )

    declared_modules = sorted(
        set(_declared_tether_modules(tether_root))
        | set(_declared_qed_modules(qed_root))
    )
    measured_list = sorted(measured_modules)
    missing_modules = sorted(
        set(declared_modules) - set(measured_list)
    )
    measured = bool(declared_modules) and not missing_modules
    return {
        "schema": MUTATION_REGISTRY_SCHEMA,
        "measured": measured,
        "entries": entries,
        "coverage": {
            "declared_modules": declared_modules,
            "measured_modules": measured_list,
            "missing_modules": missing_modules,
        },
    }


def _validate_live_utility_map(
    raw: Any, field_name: str, label: str
) -> dict[str, dict[str, int]]:
    if not isinstance(raw, dict) or not raw:
        raise EvidenceError(
            f"{label}: field '{field_name}' expected nonempty object, "
            f"got {raw!r}"
        )
    parsed: dict[str, dict[str, int]] = {}
    for name, entry in raw.items():
        if not isinstance(name, str) or not name.strip():
            raise EvidenceError(
                f"{label}: field '{field_name}' contains invalid name "
                f"{name!r}"
            )
        if not isinstance(entry, dict):
            raise EvidenceError(
                f"{label}: field '{field_name}.{name}' expected object "
                "with total and verified"
            )
        total = entry.get("total")
        verified = entry.get("verified")
        if (
            isinstance(total, bool)
            or not isinstance(total, int)
            or total < 1
        ):
            raise EvidenceError(
                f"{label}: field '{field_name}.{name}.total' expected "
                f"integer >= 1, got {total!r}"
            )
        if (
            isinstance(verified, bool)
            or not isinstance(verified, int)
            or verified < 0
            or verified > total
        ):
            raise EvidenceError(
                f"{label}: field '{field_name}.{name}.verified' expected "
                f"integer in [0, {total}], got {verified!r}"
            )
        parsed[name] = {"total": total, "verified": verified}
    return parsed


def build_holdout_artifacts(
    tether_root: Path, live_heads: dict[str, str]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build semantic-closure and utility-corpus artifacts from live holdout."""
    tether_root = Path(tether_root).resolve()
    path = tether_root / "evidence" / "holdout_results.json"
    if not (path.exists() or path.is_symlink()):
        return (
            {
                "schema": SEMANTIC_CLOSURE_SCHEMA,
                "measured": False,
                "mismatches": [],
            },
            {
                "schema": UTILITY_CORPUS_SCHEMA,
                "measured": False,
                "shapes": {},
                "fault_classes": {},
            },
        )
    label = f"holdout results ({path})"
    payload = _load_live_json_object(path, label)
    if payload.get("schema") != HOLDOUT_RESULTS_SCHEMA:
        raise EvidenceError(
            f"{label}: field 'schema' expected "
            f"{HOLDOUT_RESULTS_SCHEMA!r}, got {payload.get('schema')!r}"
        )
    required_model = payload.get("required_model")
    if required_model != REQUIRED_MODEL:
        raise EvidenceError(
            f"{label}: field 'required_model' expected "
            f"{REQUIRED_MODEL!r}, got {required_model!r}"
        )
    for field_name, repo_label in (
        ("tether_head", "tether"),
        ("qed_head", "QED"),
    ):
        value = payload.get(field_name)
        if not isinstance(value, str) or not HEX40.match(value):
            raise EvidenceError(
                f"{label}: field '{field_name}' expected 40-hex commit, "
                f"got {value!r}"
            )
        live_head = live_heads.get(repo_label)
        if not isinstance(live_head, str) or not HEX40.match(live_head):
            raise EvidenceError(
                f"live HEAD for repo {repo_label} expected 40-hex commit, "
                f"got {live_head!r}"
            )
        if value.lower() != live_head.lower():
            raise EvidenceError(
                f"{label}: stale HEAD for repo {repo_label}: "
                f"{field_name} {value} does not match live HEAD "
                f"{live_head}"
            )
    mismatches = payload.get("mismatches")
    if not isinstance(mismatches, list):
        raise EvidenceError(
            f"{label}: field 'mismatches' expected list, "
            f"got {mismatches!r}"
        )
    shapes = _validate_live_utility_map(
        payload.get("shapes"), "shapes", label
    )
    fault_classes = _validate_live_utility_map(
        payload.get("fault_classes"), "fault_classes", label
    )
    return (
        {
            "schema": SEMANTIC_CLOSURE_SCHEMA,
            "measured": True,
            "mismatches": list(mismatches),
        },
        {
            "schema": UTILITY_CORPUS_SCHEMA,
            "measured": True,
            "shapes": shapes,
            "fault_classes": fault_classes,
        },
    )


def build_live_evidence_artifacts(
    tether_root: Path,
    qed_root: Path,
    live_heads: dict[str, str],
) -> dict[str, dict[str, Any]]:
    """Build all live objective artifacts from current repo evidence."""
    tether_root = Path(tether_root).resolve()
    qed_root = Path(qed_root).resolve()
    equivalence_registries = load_equivalence_registries(
        tether_root, qed_root
    )
    mutation_registry = build_mutation_registry(
        tether_root, qed_root, live_heads, equivalence_registries
    )
    semantic_closure, utility_corpus = build_holdout_artifacts(
        tether_root, live_heads
    )
    return {
        "mutation_registry": mutation_registry,
        "semantic_closure": semantic_closure,
        "utility_corpus": utility_corpus,
    }


def write_live_evidence_artifacts(
    tether_root: Path,
    qed_root: Path,
    *,
    runner: CommandRunner = run_command,
) -> dict[str, dict[str, Any]]:
    """Validate live inputs and write the three generated evidence artifacts."""
    tether_root = Path(tether_root).resolve()
    qed_root = Path(qed_root).resolve()
    live_heads = {
        "tether": _resolve_head(tether_root, runner),
        "QED": _resolve_head(qed_root, runner),
    }
    artifacts = build_live_evidence_artifacts(
        tether_root, qed_root, live_heads
    )
    evidence_dir = tether_root / "evidence"
    for name in LIVE_ARTIFACT_NAMES:
        _write_bytes(
            evidence_dir / f"{name}.json", _json_bytes(artifacts[name])
        )
    return artifacts


def _path_safe_session_id(session_id: Any) -> bool:
    return (
        isinstance(session_id, str)
        and bool(session_id)
        and session_id == session_id.strip()
        and session_id not in (".", "..")
        and "/" not in session_id
        and "\\" not in session_id
        and "\x00" not in session_id
    )


def _mission_name_has_salvage_token(name: str) -> bool:
    lowered = name.lower()
    if "salvage-" in lowered:
        return True
    return bool(_SALVAGE_NAME_TOKEN_RE.search(lowered))


def _validate_success_session_contract(
    report: dict[str, Any],
    mission_doc: dict[str, Any],
    mission_name: str,
    required_model: str,
    label: str,
) -> None:
    """Fail closed on invalid current successful session evidence."""
    for candidate in (mission_doc.get("name"), mission_name):
        if isinstance(candidate, str) and _mission_name_has_salvage_token(
            candidate
        ):
            raise EvidenceError(
                f"{label}: mission name {candidate!r} rejected: carries "
                "forbidden salvage token"
            )
    if report.get("model") != required_model:
        raise EvidenceError(
            f"{label}: report.json field 'model' expected "
            f"{required_model!r}, got {report.get('model')!r}"
        )
    if report.get("required_model") != required_model:
        raise EvidenceError(
            f"{label}: report.json field 'required_model' expected "
            f"{required_model!r}, got {report.get('required_model')!r}"
        )
    if mission_doc.get("required_model") != required_model:
        raise EvidenceError(
            f"{label}: mission.json field 'required_model' expected "
            f"{required_model!r}, got "
            f"{mission_doc.get('required_model')!r}"
        )
    if mission_doc.get("name") != mission_name:
        raise EvidenceError(
            f"{label}: mission.json field 'name' "
            f"{mission_doc.get('name')!r} does not match report "
            f"mission_name {mission_name!r}"
        )
    goal = mission_doc.get("goal")
    if not isinstance(goal, str) or not goal.strip():
        raise EvidenceError(
            f"{label}: mission.json field 'goal' must be a nonempty string, "
            f"got {goal!r}"
        )
    normalized = " ".join(goal.lower().split())
    if _RUN_ONLY_COPY_SENTENCE_RE.search(normalized) is not None:
        raise EvidenceError(
            f"{label}: mission.json field 'goal' rejected: forbidden "
            "run-only transfer sentence is present"
        )
    external = _EXTERNAL_PATH_TOKEN_RE.search(normalized)
    if external is not None:
        raise EvidenceError(
            f"{label}: mission.json field 'goal' rejected: forbidden "
            f"external pre-built path token {external.group(0)!r} is present"
        )
    if _CP_COMMAND_TOKEN_RE.search(normalized) is not None:
        raise EvidenceError(
            f"{label}: mission.json field 'goal' rejected: forbidden shell "
            "file-transfer command token 'cp' is present"
        )
    if "allowed_paths" not in mission_doc:
        raise EvidenceError(
            f"{label}: mission.json field 'allowed_paths' is missing; a "
            "nonempty list of narrow relative paths is required"
        )
    raw_paths = mission_doc.get("allowed_paths")
    if not isinstance(raw_paths, list) or not raw_paths:
        raise EvidenceError(
            f"{label}: mission.json field 'allowed_paths' must be a nonempty "
            f"list of nonempty relative path strings, got {raw_paths!r}"
        )
    for index, raw_path in enumerate(raw_paths):
        path_label = f"{label}: mission.json field 'allowed_paths[{index}]'"
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise EvidenceError(
                f"{path_label} must be a nonempty relative path string, got "
                f"{raw_path!r}"
            )
        if raw_path != raw_path.strip() or "\x00" in raw_path:
            raise EvidenceError(
                f"{path_label} rejected broad/unsafe allowed path "
                f"{raw_path!r}: path is padded or contains NUL"
            )
        norm = raw_path.replace("\\", "/")
        if (
            norm.startswith("/")
            or norm.startswith("~")
            or re.match(r"^[A-Za-z]:", norm) is not None
            or PurePosixPath(norm).is_absolute()
        ):
            raise EvidenceError(
                f"{path_label} rejected absolute/unsafe allowed path "
                f"{raw_path!r}: allowed_paths must be relative"
            )
        if ".." in norm.split("/") or ".." in norm:
            raise EvidenceError(
                f"{path_label} rejected traversal allowed path {raw_path!r}: "
                "'..' traversal is forbidden"
            )
        if ("*" in norm or "?" in norm) and (
            raw_path not in CACHE_ALLOWED_PATHS
        ):
            raise EvidenceError(
                f"{path_label} rejected broad/unsafe allowed path "
                f"{raw_path!r}: wildcard globs are forbidden"
            )
        parts = [part for part in norm.split("/") if part not in ("", ".")]
        if not parts:
            raise EvidenceError(
                f"{path_label} rejected broad/unsafe allowed path "
                f"{raw_path!r}: expected a narrow explicit relative path"
            )


def discover_sessions(
    tether_root: Path,
    qed_root: Path,
    required_model: str,
    current_missions: Sequence[str] | None = None,
    *,
    runner: CommandRunner = run_command,
    live_heads: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Discover genuine session evidence and build manifest session entries."""
    tether_root = Path(tether_root).resolve()
    qed_root = Path(qed_root).resolve()
    if current_missions is None:
        current = set(_load_current_missions(tether_root))
    else:
        current = set(current_missions)
    injected_live_heads = dict(live_heads) if live_heads is not None else {}
    pending: list[tuple[dict[str, Any], Path, str]] = []
    seen_session_ids: set[str] = set()
    for repo_label, root in (("tether", tether_root), ("QED", qed_root)):
        sessions_dir = root / ".tether" / "sessions"
        if not sessions_dir.is_dir():
            continue
        try:
            directories = sorted(
                path for path in sessions_dir.iterdir() if path.is_dir()
            )
        except OSError as exc:
            raise EvidenceError(f"cannot list {sessions_dir}: {exc}") from exc
        for session_dir in directories:
            report = _load_json_object(session_dir / "report.json")
            if report is None:
                continue
            mission_name = report.get("mission_name")
            if not isinstance(mission_name, str) or mission_name not in current:
                continue
            if report.get("status") != "success":
                continue
            label = f"session {repo_label}/{session_dir.name}"
            mission_doc = _load_live_json_object(
                session_dir / "mission.json",
                f"{label} mission.json",
            )
            _validate_success_session_contract(
                report,
                mission_doc,
                mission_name,
                required_model,
                label,
            )
            review = report.get("review")
            if not isinstance(review, dict):
                continue
            if review.get("verdict") != "approve":
                continue
            raw_session_id = report.get("session_id")
            if isinstance(raw_session_id, str) and raw_session_id.strip():
                session_id = raw_session_id
            else:
                session_id = session_dir.name.rsplit("-", 1)[-1]
            if not _path_safe_session_id(session_id):
                raise EvidenceError(
                    f"session {repo_label}/{mission_name}: invalid "
                    f"session_id {session_id!r}"
                )
            checkpoint_info = report.get("checkpoint_info")
            original_head = (
                checkpoint_info.get("original_head")
                if isinstance(checkpoint_info, dict)
                else None
            )
            if not (
                isinstance(original_head, str)
                and HEX40.match(original_head)
            ):
                raise EvidenceError(
                    f"session {repo_label}/{mission_name} ({session_id}): "
                    "field 'checkpoint_info.original_head' expected a valid "
                    f"40-hex commit, got {original_head!r}"
                )
            if session_id in seen_session_ids:
                raise EvidenceError(
                    f"duplicate session_id {session_id!r} across selected "
                    f"session {repo_label}/{mission_name}"
                )
            seen_session_ids.add(session_id)
            verification = mission_doc.get("verification")
            mutation = (
                verification.get("mutation")
                if isinstance(verification, dict)
                else None
            )
            expect_mutation = (
                bool(mutation.get("enabled"))
                if isinstance(mutation, dict)
                else False
            )
            pending.append((
                {
                    "repo": repo_label,
                    "mission": mission_name,
                    "session_id": session_id,
                    "require_change": bool(report.get("changed_files")),
                    "expect_mutation": expect_mutation,
                },
                root,
                original_head,
            ))
    resolved_heads: dict[Path, str] = {}
    sessions: list[dict[str, Any]] = []
    for pending_entry, root, original_head in pending:
        repo_label = pending_entry["repo"]
        if repo_label in injected_live_heads:
            live_head = injected_live_heads[repo_label]
        else:
            if root not in resolved_heads:
                resolved_heads[root] = _resolve_head(root, runner)
            live_head = resolved_heads[root]
        entry: dict[str, Any] = {
            "repo": repo_label,
            "mission": pending_entry["mission"],
            "session_id": pending_entry["session_id"],
        }
        if original_head == live_head:
            entry["expected_checkpoint_head"] = original_head
        entry["require_change"] = pending_entry["require_change"]
        entry["expect_mutation"] = pending_entry["expect_mutation"]
        sessions.append(entry)
    return sessions


def _read_seed_artifact(tether_root: Path, name: str) -> bytes:
    path = tether_root / "evidence" / f"{name}.json"
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise EvidenceError(
            f"seed evidence artifact {name}: cannot read {path}: {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EvidenceError(
            f"seed evidence artifact {name}: invalid UTF-8: {exc}"
        ) from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise EvidenceError(
            f"seed evidence artifact {name}: invalid JSON object in {path}: "
            f"{exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise EvidenceError(
            f"seed evidence artifact {name}: expected JSON object in {path}"
        )
    return raw


def _artifact_ref(path: Path, tether_root: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(tether_root.resolve()).as_posix()
    except ValueError:
        return str(resolved)


def _write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, indent=2) + "\n").encode("utf-8")


def generate_objective_evidence(
    tether_root: Path,
    qed_root: Path,
    out_dir: Path,
    manifest_path: Path,
    out_json: Path,
    out_md: Path,
    *,
    runner: CommandRunner = run_command,
    gate_runner: CommandRunner = run_command,
) -> dict[str, Any]:
    """Generate all objective evidence, write a live manifest, and run report."""
    tether_root = Path(tether_root).resolve()
    qed_root = Path(qed_root).resolve()
    out_dir = Path(out_dir).resolve()
    manifest_path = Path(manifest_path).resolve()
    out_json = Path(out_json).resolve()
    out_md = Path(out_md).resolve()

    tether_head = _resolve_head(tether_root, runner)
    qed_head = _resolve_head(qed_root, runner)
    try:
        expected_complexity_accounting = compute_complexity_accounting(
            tether_root, qed_root
        )
    except ComplexityAccountingError as exc:
        raise EvidenceError(
            f"complexity accounting failed: {exc}"
        ) from exc

    seed_bytes = {
        name: _read_seed_artifact(tether_root, name)
        for name in SEED_ARTIFACTS
    }
    live_artifacts = build_live_evidence_artifacts(
        tether_root,
        qed_root,
        {"tether": tether_head, "QED": qed_head},
    )
    gate_evidence = build_gate_evidence(
        tether_root, qed_root, runner=gate_runner
    )
    claims_audit = build_claims_audit(
        tether_root, qed_root, REQUIRED_MODEL
    )
    sessions = discover_sessions(
        tether_root,
        qed_root,
        REQUIRED_MODEL,
        live_heads={"tether": tether_head, "QED": qed_head},
    )

    artifact_bytes: dict[str, bytes] = dict(seed_bytes)
    artifact_bytes.update({
        name: _json_bytes(payload)
        for name, payload in live_artifacts.items()
    })
    artifact_bytes.update({
        "gate_evidence": _json_bytes(gate_evidence),
        "claims_audit": _json_bytes(claims_audit),
    })
    objective_evidence: dict[str, dict[str, str]] = {}
    for name in OBJECTIVE_ARTIFACTS:
        data = artifact_bytes[name]
        target = out_dir / f"{name}.json"
        _write_bytes(target, data)
        objective_evidence[name] = {
            "path": _artifact_ref(target, tether_root),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    manifest: dict[str, Any] = {
        "bounded_universe": "tether/ and QED/ only; sibling repos absent",
        "required_model": REQUIRED_MODEL,
        "tether_head": tether_head,
        "qed_head": qed_head,
        "sessions": sessions,
        "objective_evidence": objective_evidence,
        "expected_complexity_accounting": expected_complexity_accounting,
        "non_goals": list(NON_GOALS),
        "residual_risks": list(RESIDUAL_RISKS),
        "saturation_passes": [],
    }
    _write_bytes(manifest_path, _json_bytes(manifest))

    report_argv = [
        sys.executable,
        str(tether_root / "scripts" / "two_repo_report.py"),
        "--tether-root",
        str(tether_root),
        "--qed-root",
        str(qed_root),
        "--manifest",
        str(manifest_path),
        "--out-json",
        str(out_json),
        "--out-md",
        str(out_md),
    ]
    try:
        proc = _call_runner(runner, report_argv, cwd=tether_root)
        rc = _returncode(proc)
    except Exception as exc:  # noqa: BLE001 - fail closed on invocation error
        raise EvidenceError(
            f"two_repo_report invocation failed: {exc}"
        ) from exc
    if rc != 0:
        output = (
            _text_attr(proc, "stdout") + "\n" + _text_attr(proc, "stderr")
        ).strip()
        raise EvidenceError(
            f"two_repo_report failed (exit {rc}): {output}"
        )
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tether-root", default=".")
    parser.add_argument("--qed-root", default="../QED")
    parser.add_argument("--out-dir", default=".tether/evidence")
    parser.add_argument("--out-json", default=None)
    parser.add_argument("--out-md", default=None)
    parser.add_argument("--manifest", default=None)
    parser.add_argument(
        "--write-evidence-artifacts",
        action="store_true",
        help=(
            "validate live inputs and write generated "
            "evidence/mutation_registry.json, evidence/semantic_closure.json, "
            "and evidence/utility_corpus.json under --tether-root"
        ),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.write_evidence_artifacts:
        try:
            write_live_evidence_artifacts(
                Path(args.tether_root), Path(args.qed_root)
            )
        except EvidenceError as exc:
            print(f"OBJECTIVE EVIDENCE FAILED: {exc}", file=sys.stderr)
            return 1
        except Exception as exc:  # noqa: BLE001 - fail closed
            print(
                f"OBJECTIVE EVIDENCE FAILED: unexpected error: {exc}",
                file=sys.stderr,
            )
            return 1
        print("OBJECTIVE EVIDENCE OK")
        return 0
    out_dir = Path(args.out_dir)
    out_json = Path(args.out_json) if args.out_json else out_dir / "REPORT.json"
    out_md = Path(args.out_md) if args.out_md else out_dir / "REPORT.md"
    manifest_path = (
        Path(args.manifest)
        if args.manifest
        else out_dir / "EVIDENCE_MANIFEST.json"
    )
    try:
        generate_objective_evidence(
            Path(args.tether_root),
            Path(args.qed_root),
            out_dir,
            manifest_path,
            out_json,
            out_md,
        )
    except EvidenceError as exc:
        print(f"OBJECTIVE EVIDENCE FAILED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - fail closed on unexpected errors
        print(
            f"OBJECTIVE EVIDENCE FAILED: unexpected error: {exc}",
            file=sys.stderr,
        )
        return 1
    print("OBJECTIVE EVIDENCE OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
