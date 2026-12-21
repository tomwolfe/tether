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
import hashlib
import inspect
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

import yaml

REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
SEED_ARTIFACTS = (
    "baseline",
    "mutation_registry",
    "utility_corpus",
    "rescue_ledger",
    "semantic_closure",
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
            mission_doc = _load_json_object(session_dir / "mission.json")
            if mission_doc is None:
                continue
            mission_name = report.get("mission_name")
            if not isinstance(mission_name, str) or mission_name not in current:
                continue
            if mission_doc.get("name") != mission_name:
                continue
            if report.get("status") != "success":
                continue
            if report.get("model") != required_model:
                continue
            if report.get("required_model") != required_model:
                continue
            review = report.get("review")
            if not isinstance(review, dict):
                continue
            if review.get("verdict") != "approve":
                continue
            if mission_doc.get("required_model") != required_model:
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

    seed_bytes = {
        name: _read_seed_artifact(tether_root, name)
        for name in SEED_ARTIFACTS
    }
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
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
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
