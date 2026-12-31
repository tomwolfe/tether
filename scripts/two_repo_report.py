#!/usr/bin/env python3
"""Generate a fail-closed two-repository (tether/QED) evidence report.

CLI:
    python3 scripts/two_repo_report.py \
      --tether-root . --qed-root ../QED \
      --manifest EVIDENCE_MANIFEST.json \
      --out-json REPORT.json --out-md REPORT.md

Manifest JSON schema:
    {
      "bounded_universe": "...",
      "required_model": "opencode-go/deepseek-v4.1-flash",
      "tether_head": "<40-hex expected live tether HEAD>",
      "qed_head": "<40-hex expected live QED HEAD>",
      "sessions": [
        {
          "repo": "tether" | "QED",
          "mission": "<mission name>",
          "session_id": "<session id>",
          "expected_checkpoint_head": "<optional 40-hex>",
          "require_change": true | false,
          "expect_mutation": true | false
        }
      ],
      "objective_evidence": {
        "baseline": {"path": "...", "sha256": "<64-hex>"},
        "mutation_registry": {"path": "...", "sha256": "<64-hex>"},
        "utility_corpus": {"path": "...", "sha256": "<64-hex>"},
        "rescue_ledger": {"path": "...", "sha256": "<64-hex>"},
        "semantic_closure": {"path": "...", "sha256": "<64-hex>"},
        "gate_evidence": {"path": "...", "sha256": "<64-hex>"},
        "claims_audit": {"path": "...", "sha256": "<64-hex>"}
      },
      "expected_objective": {...},  // optional declared claim, checked after compute
      "non_goals": [...],
      "residual_risks": [...],
      "saturation_passes": [...]
    }

The objective vector is computed from live repository/session data plus the
hash-pinned evidence artifacts; manifest-supplied objective dictionaries are
rejected as unknown top-level keys.

Objective evidence ``utility_corpus`` artifact schema note:
    {
      "schema": "utility-corpus/v1",
      "measured": true | false,  // optional; absent means true
      "shapes": { "<shape>": {"total": <int >= 1>, "verified": <int 0..total>} },
      "fault_classes": { "<class>": {"total": <int >= 1>, "verified": <int>} }
    }
If ``measured`` is present it must be a boolean (non-booleans fail closed).
When ``measured`` is false the corpus is explicitly unmeasured: empty
``shapes``/``fault_classes`` objects are allowed and computed ``utility_deficit``
is null, never zero. When ``measured`` is true or absent, the existing
nonempty-map and total/verified validation rules apply unchanged.

Optional artifact pinning (checked against recomputed SHA-256 values):
  * Top-level ``artifact_hashes`` may map an artifact reference (for example
    ``"tether/.tether/sessions/<dir>/report.json"``, ``"<session_id>/mission.json"``,
    or an absolute path) to an expected 64-hex SHA-256.
  * A cited session may include ``report_sha256``, ``mission_sha256``, or an
    ``artifact_hashes`` object keyed by artifact name/path.

Every check fails closed: on any disagreement the process exits nonzero,
prints a diagnostic naming the session/field/artifact, and writes no outputs.
All validation happens before either output file is created. On success the
JSON and Markdown outputs are both generated from the same validated data.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import os
import re
import shlex
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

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

HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
REPO_LABELS = ("tether", "QED")
ARTIFACT_NAMES = ("report.json", "mission.json", "resolved-adapter.json", "patch.diff")
MANIFEST_KEYS = frozenset({
    "bounded_universe", "required_model", "tether_head", "qed_head",
    "sessions", "objective_evidence", "expected_objective",
    "expected_complexity_accounting", "non_goals",
    "residual_risks", "saturation_passes", "artifact_hashes",
})
OBJECTIVE_EVIDENCE_NAMES = (
    "baseline",
    "mutation_registry",
    "utility_corpus",
    "rescue_ledger",
    "semantic_closure",
    "gate_evidence",
    "claims_audit",
)
OBJECTIVE_COMPONENT_KEYS = (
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
)
_QED_DEFAULT_CORE_MODULES = (
    "parser.py",
    "agentic_pipeline.py",
    "tactic_selection.py",
    "lean_invocation.py",
    "lean_audit.py",
    "axiom_audit.py",
    "claim_binding.py",
    "artifact_guard.py",
)
_SIBLING_REPO_TOKENS = ("ProjectAurelius", "VeriTrial", "DRIFT", "Emergentia")
SESSION_ENTRY_KEYS = frozenset({
    "repo", "mission", "session_id", "expected_checkpoint_head",
    "require_change", "expect_mutation", "report_sha256",
    "expected_report_sha256", "mission_sha256", "expected_mission_sha256",
    "artifact_hashes",
})
REQUIRED_FORBIDDEN_PATHS = (".git/**", ".tether/**")
CACHE_ALLOWED_PATHS = frozenset({
    ".ruff_cache/**",
    ".pytest_cache/**",
    ".mypy_cache/**",
    "**/__pycache__/**",
})


class ReportError(RuntimeError):
    """A validation failure that must abort without writing output files."""


def _load_json_artifact(path: Path, label: str) -> tuple[dict[str, Any], str, bytes]:
    """Read bytes once, hash them, and parse the same bytes as a JSON object."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ReportError(f"artifact {label}: cannot read {path}: {exc}") from exc
    digest = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ReportError(f"artifact {label}: invalid UTF-8: {exc}") from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReportError(f"artifact {label}: malformed JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise ReportError(f"artifact {label}: expected a JSON object")
    return payload, digest, raw


def _git(root: Path, *args: str) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ReportError(
            f"git {' '.join(args)} failed for {root}: {exc}"
        ) from exc
    return proc.returncode, proc.stdout, proc.stderr


def _check_repo_state(
    repo_label: str, root: Path, expected_head: str, head_field: str
) -> str:
    if not root.is_dir():
        raise ReportError(f"repo {repo_label}: root is not a directory: {root}")
    rc, out, err = _git(root, "rev-parse", "HEAD")
    if rc != 0:
        detail = err.strip() or out.strip() or f"exit {rc}"
        raise ReportError(
            f"repo {repo_label}: git rev-parse HEAD failed: {detail}"
        )
    live_head = out.strip()
    if not HEX40.match(live_head):
        raise ReportError(
            f"repo {repo_label}: git rev-parse HEAD returned invalid HEAD "
            f"{live_head!r}"
        )
    if live_head.lower() != expected_head.lower():
        raise ReportError(
            f"repo {repo_label}: manifest field '{head_field}' expected "
            f"{expected_head.lower()} but live HEAD is {live_head}"
        )
    rc, out, err = _git(root, "status", "--porcelain")
    if rc != 0:
        detail = err.strip() or out.strip() or f"exit {rc}"
        raise ReportError(
            f"repo {repo_label}: git status --porcelain failed: {detail}"
        )
    dirty_lines = [line for line in out.splitlines() if line.strip()]
    if dirty_lines:
        raise ReportError(
            f"repo {repo_label}: dirty working tree "
            f"(git status --porcelain reported {dirty_lines[0]!r})"
        )
    return live_head


def _require_nonempty_str(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReportError(f"manifest field '{field}': expected nonempty string")
    return value


def _validate_objective_evidence_spec(raw: Any) -> dict[str, dict[str, str]]:
    if not isinstance(raw, dict):
        raise ReportError(
            "manifest field 'objective_evidence': expected JSON object"
        )
    unknown = sorted(set(raw) - set(OBJECTIVE_EVIDENCE_NAMES))
    if unknown:
        raise ReportError(
            "manifest field 'objective_evidence': unknown artifact(s): "
            + ", ".join(repr(key) for key in unknown)
        )
    missing = [
        name for name in OBJECTIVE_EVIDENCE_NAMES if name not in raw
    ]
    if missing:
        raise ReportError(
            "manifest field 'objective_evidence': missing required artifact(s): "
            + ", ".join(repr(name) for name in missing)
        )
    normalized: dict[str, dict[str, str]] = {}
    for name in OBJECTIVE_EVIDENCE_NAMES:
        ref = raw[name]
        label = f"manifest field 'objective_evidence.{name}'"
        if not isinstance(ref, dict):
            raise ReportError(
                f"{label}: expected object with 'path' and 'sha256'"
            )
        unknown_ref = sorted(set(ref) - {"path", "sha256"})
        if unknown_ref:
            raise ReportError(
                f"{label}: unknown field(s): "
                + ", ".join(repr(key) for key in unknown_ref)
            )
        for field in ("path", "sha256"):
            if field not in ref:
                raise ReportError(
                    f"{label}.{field}: missing required field"
                )
        raw_path = ref["path"]
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ReportError(
                f"{label}.path: expected nonempty string"
            )
        if raw_path != raw_path.strip() or "\x00" in raw_path:
            raise ReportError(
                f"{label}.path: rejected padded or NUL-containing path "
                f"{raw_path!r}"
            )
        digest = _parse_expected_sha(
            ref["sha256"], f"{label}.sha256"
        )
        normalized[name] = {"path": raw_path, "sha256": digest}
    return normalized


def _validate_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    unknown_keys = sorted(set(manifest) - MANIFEST_KEYS)
    if unknown_keys:
        raise ReportError(
            "manifest: unknown top-level field(s): "
            + ", ".join(repr(key) for key in unknown_keys)
        )
    for key in (
        "bounded_universe", "required_model", "tether_head", "qed_head",
        "sessions", "objective_evidence", "non_goals",
        "residual_risks", "saturation_passes",
    ):
        if key not in manifest:
            raise ReportError(f"manifest: missing required field '{key}'")

    bounded = _require_nonempty_str(
        manifest["bounded_universe"], "bounded_universe"
    )
    required_model = _require_nonempty_str(
        manifest["required_model"], "required_model"
    )
    heads: dict[str, str] = {}
    for repo_label, field in (("tether", "tether_head"), ("QED", "qed_head")):
        value = manifest[field]
        if not isinstance(value, str) or not HEX40.match(value):
            raise ReportError(
                f"manifest field '{field}': expected 40-hex commit, got {value!r}"
            )
        heads[repo_label] = value.lower()

    objective_evidence = _validate_objective_evidence_spec(
        manifest["objective_evidence"]
    )
    if "expected_objective" in manifest and not isinstance(
        manifest["expected_objective"], dict
    ):
        raise ReportError(
            "manifest field 'expected_objective': expected JSON object"
        )
    if "expected_complexity_accounting" in manifest and not isinstance(
        manifest["expected_complexity_accounting"], dict
    ):
        raise ReportError(
            "manifest field 'expected_complexity_accounting': "
            "expected JSON object"
        )
    for key in ("non_goals", "residual_risks", "saturation_passes"):
        if not isinstance(manifest[key], list):
            raise ReportError(f"manifest field '{key}': expected list")

    raw_sessions = manifest["sessions"]
    if not isinstance(raw_sessions, list) or not raw_sessions:
        raise ReportError(
            "manifest field 'sessions': expected a nonempty list"
        )
    sessions: list[dict[str, Any]] = []
    seen_session_ids: dict[str, str] = {}
    seen_repo_session_ids: dict[tuple[str, str], str] = {}
    for index, raw in enumerate(raw_sessions):
        ctx = f"manifest sessions[{index}]"
        if not isinstance(raw, dict):
            raise ReportError(f"{ctx}: expected JSON object")
        unknown_session_keys = sorted(set(raw) - SESSION_ENTRY_KEYS)
        if unknown_session_keys:
            raise ReportError(
                f"{ctx}: unknown session field(s): "
                + ", ".join(repr(key) for key in unknown_session_keys)
            )
        repo = raw.get("repo")
        if repo not in REPO_LABELS:
            raise ReportError(
                f"{ctx} field 'repo': expected one of {REPO_LABELS}, got {repo!r}"
            )
        mission = raw.get("mission")
        if not isinstance(mission, str) or not mission.strip():
            raise ReportError(f"{ctx} field 'mission': expected nonempty string")
        session_id = raw.get("session_id")
        if (
            not isinstance(session_id, str)
            or not session_id.strip()
            or "/" in session_id
            or "\\" in session_id
            or session_id in (".", "..")
        ):
            raise ReportError(
                f"{ctx} field 'session_id': expected nonempty path-safe string"
            )
        pair = (repo, session_id)
        if pair in seen_repo_session_ids:
            raise ReportError(
                f"{ctx}: duplicate (repo, session_id) entry {pair!r} "
                f"(duplicate session_id {session_id!r}) also cited at "
                f"{seen_repo_session_ids[pair]}"
            )
        if session_id in seen_session_ids:
            raise ReportError(
                f"{ctx}: duplicate session_id {session_id!r} also cited at "
                f"{seen_session_ids[session_id]}"
            )
        seen_repo_session_ids[pair] = ctx
        seen_session_ids[session_id] = ctx
        checkpoint = raw.get("expected_checkpoint_head")
        if checkpoint is not None:
            if not isinstance(checkpoint, str) or not HEX40.match(checkpoint):
                raise ReportError(
                    f"{ctx} field 'expected_checkpoint_head': expected 40-hex "
                    f"commit or null, got {checkpoint!r}"
                )
            checkpoint = checkpoint.lower()
        require_change = raw.get("require_change", False)
        if not isinstance(require_change, bool):
            raise ReportError(f"{ctx} field 'require_change': expected boolean")
        expect_mutation = raw.get("expect_mutation", False)
        if not isinstance(expect_mutation, bool):
            raise ReportError(f"{ctx} field 'expect_mutation': expected boolean")
        session = dict(raw)
        session.update({
            "repo": repo,
            "mission": mission,
            "session_id": session_id,
            "expected_checkpoint_head": checkpoint,
            "require_change": require_change,
            "expect_mutation": expect_mutation,
        })
        sessions.append(session)

    normalized = dict(manifest)
    normalized.update({
        "bounded_universe": bounded,
        "required_model": required_model,
        "tether_head": heads["tether"],
        "qed_head": heads["QED"],
        "sessions": sessions,
        "objective_evidence": objective_evidence,
    })
    return normalized


def _load_pinned_evidence_artifact(
    tether_root: Path,
    qed_root: Path,
    name: str,
    ref: dict[str, str],
) -> tuple[dict[str, Any], dict[str, str]]:
    raw_path = ref["path"]
    label = f"artifact objective_evidence.{name}"
    candidate = Path(raw_path)
    if not candidate.is_absolute():
        candidate = tether_root / candidate
    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise ReportError(
            f"{label}: field 'path' cannot resolve {raw_path!r}: {exc}"
        ) from exc
    roots = (tether_root.resolve(), qed_root.resolve())
    if not any(
        resolved == root or root in resolved.parents for root in roots
    ):
        raise ReportError(
            f"{label}: field 'path' resolves outside the two repo roots: "
            f"{raw_path!r}"
        )
    try:
        raw = resolved.read_bytes()
    except OSError as exc:
        raise ReportError(
            f"{label}: field 'path' cannot read {raw_path!r} "
            f"({resolved}): {exc}"
        ) from exc
    actual = hashlib.sha256(raw).hexdigest()
    expected = ref["sha256"]
    if actual != expected:
        raise ReportError(
            f"{label}: field 'sha256' mismatch (stale/contradictory "
            f"evidence): expected {expected} but recomputed {actual}"
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ReportError(
            f"{label}: field 'path' invalid UTF-8 in {raw_path!r}: {exc}"
        ) from exc
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReportError(
            f"{label}: field 'path' malformed JSON in {raw_path!r}: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise ReportError(
            f"{label}: field 'path' expected a JSON object in {raw_path!r}"
        )
    return payload, {
        "path": raw_path,
        "sha256": actual,
        "resolved_path": str(resolved),
    }


def _require_evidence_schema(
    payload: dict[str, Any], label: str, expected: str
) -> None:
    schema = payload.get("schema")
    if schema != expected:
        raise ReportError(
            f"{label}: field 'schema' expected {expected!r}, got {schema!r}"
        )


def _parse_baseline_artifact(payload: dict[str, Any]) -> dict[str, Any]:
    label = "artifact objective_evidence.baseline"
    if "objective_vector" not in payload:
        raise ReportError(
            f"{label}: field 'objective_vector' is missing"
        )
    vector = payload["objective_vector"]
    if not isinstance(vector, dict):
        raise ReportError(
            f"{label}: field 'objective_vector' expected JSON object"
        )
    return dict(vector)


def _parse_semantic_closure(payload: dict[str, Any]) -> int | None:
    label = "artifact objective_evidence.semantic_closure"
    _require_evidence_schema(payload, label, "semantic-closure/v1")
    measured = payload.get("measured")
    if not isinstance(measured, bool):
        raise ReportError(
            f"{label}: field 'measured' expected boolean, got {measured!r}"
        )
    mismatches = payload.get("mismatches")
    if not isinstance(mismatches, list):
        raise ReportError(
            f"{label}: field 'mismatches' expected list, got {mismatches!r}"
        )
    if not measured:
        return None
    return len(mismatches)


def _parse_gate_evidence(payload: dict[str, Any]) -> int:
    label = "artifact objective_evidence.gate_evidence"
    _require_evidence_schema(payload, label, "gate-evidence/v1")
    gates = payload.get("gates")
    if not isinstance(gates, list) or not gates:
        raise ReportError(
            f"{label}: field 'gates' must be a nonempty list"
        )
    failing = 0
    for index, gate in enumerate(gates):
        base = f"{label}: field 'gates[{index}]'"
        if not isinstance(gate, dict):
            raise ReportError(f"{base} must be an object")
        for key in ("name", "command"):
            value = gate.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ReportError(
                    f"{base}.{key} must be a nonempty string, got {value!r}"
                )
        passed = gate.get("passed")
        if not isinstance(passed, bool):
            raise ReportError(
                f"{base}.passed must be boolean, got {passed!r}"
            )
        if passed is not True:
            failing += 1
    return failing


def _parse_mutation_registry(payload: dict[str, Any]) -> int | None:
    label = "artifact objective_evidence.mutation_registry"
    _require_evidence_schema(payload, label, "mutation-registry/v1")
    measured = payload.get("measured")
    if not isinstance(measured, bool):
        raise ReportError(
            f"{label}: field 'measured' expected boolean, got {measured!r}"
        )
    entries = payload.get("entries")
    if not isinstance(entries, list):
        raise ReportError(
            f"{label}: field 'entries' expected list, got {entries!r}"
        )
    if measured and not entries:
        raise ReportError(
            f"{label}: field 'entries' must be nonempty when measured is true"
        )
    allowed_statuses = {"killed", "survived", "timeout", "equivalent"}
    for index, entry in enumerate(entries):
        base = f"{label}: field 'entries[{index}]'"
        if not isinstance(entry, dict):
            raise ReportError(f"{base} must be an object")
        for key in ("file", "site", "operator"):
            value = entry.get(key)
            if not isinstance(value, str) or not value.strip():
                raise ReportError(
                    f"{base}.{key} must be a nonempty string, got {value!r}"
                )
        status = entry.get("status")
        if not isinstance(status, str) or status not in allowed_statuses:
            raise ReportError(
                f"{base}.status must be one of "
                f"{sorted(allowed_statuses)}, got {status!r}"
            )
        if "equivalence_argument" in entry and not isinstance(
            entry["equivalence_argument"], str
        ):
            raise ReportError(
                f"{base}.equivalence_argument must be a string, got "
                f"{entry['equivalence_argument']!r}"
            )
        if status == "equivalent":
            argument = entry.get("equivalence_argument")
            if not isinstance(argument, str) or not argument.strip():
                raise ReportError(
                    f"{base}: status 'equivalent' requires nonempty field "
                    "'equivalence_argument'"
                )
    if not measured:
        return None
    return sum(
        1 for entry in entries if entry["status"] in {"survived", "timeout"}
    )


def _parse_claims_audit(payload: dict[str, Any]) -> int:
    label = "artifact objective_evidence.claims_audit"
    _require_evidence_schema(payload, label, "claims-audit/v1")
    claims = payload.get("claims")
    if not isinstance(claims, list):
        raise ReportError(
            f"{label}: field 'claims' expected list, got {claims!r}"
        )
    stale_count = 0
    for index, entry in enumerate(claims):
        base = f"{label}: field 'claims[{index}]'"
        if not isinstance(entry, dict):
            raise ReportError(f"{base} must be an object")
        claim = entry.get("claim")
        if not isinstance(claim, str):
            raise ReportError(
                f"{base}.claim must be a string, got {claim!r}"
            )
        stale = entry.get("stale")
        if not isinstance(stale, bool):
            raise ReportError(
                f"{base}.stale must be boolean, got {stale!r}"
            )
        if stale is True:
            stale_count += 1
    return stale_count


def _parse_rescue_ledger(payload: dict[str, Any]) -> tuple[int, int]:
    label = "artifact objective_evidence.rescue_ledger"
    _require_evidence_schema(payload, label, "rescue-ledger/v1")
    counts: dict[str, int] = {}
    for field_name in ("current_pass", "historical"):
        items = payload.get(field_name)
        if not isinstance(items, list):
            raise ReportError(
                f"{label}: field '{field_name}' expected list, got {items!r}"
            )
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                raise ReportError(
                    f"{label}: field '{field_name}[{index}]' must be an object"
                )
        counts[field_name] = len(items)
    return counts["current_pass"], counts["historical"]


def _validate_utility_map(
    raw: Any, field_name: str, label: str
) -> dict[str, tuple[int, int]]:
    if not isinstance(raw, dict) or not raw:
        raise ReportError(
            f"{label}: field '{field_name}' must be a nonempty object"
        )
    parsed: dict[str, tuple[int, int]] = {}
    for name, entry in raw.items():
        if not isinstance(name, str) or not name.strip():
            raise ReportError(
                f"{label}: field '{field_name}' contains invalid name {name!r}"
            )
        if not isinstance(entry, dict):
            raise ReportError(
                f"{label}: field '{field_name}.{name}' must be an object "
                "with total and verified"
            )
        total = entry.get("total")
        verified = entry.get("verified")
        if isinstance(total, bool) or not isinstance(total, int) or total < 1:
            raise ReportError(
                f"{label}: field '{field_name}.{name}.total' must be an "
                f"integer >= 1, got {total!r}"
            )
        if (
            isinstance(verified, bool)
            or not isinstance(verified, int)
            or verified < 0
            or verified > total
        ):
            raise ReportError(
                f"{label}: field '{field_name}.{name}.verified' must be an "
                f"integer in [0, {total}], got {verified!r}"
            )
        parsed[name] = (total, verified)
    return parsed


def _parse_utility_corpus(payload: dict[str, Any]) -> dict[str, Any] | None:
    label = "artifact objective_evidence.utility_corpus"
    _require_evidence_schema(payload, label, "utility-corpus/v1")
    if "measured" in payload:
        measured = payload["measured"]
        if not isinstance(measured, bool):
            raise ReportError(
                f"{label}: field 'measured' expected boolean, got {measured!r}"
            )
        if measured is False:
            for field_name in ("shapes", "fault_classes"):
                if not isinstance(payload.get(field_name), dict):
                    raise ReportError(
                        f"{label}: field '{field_name}' expected object when "
                        "measured is false"
                    )
            return None
    shapes = _validate_utility_map(
        payload.get("shapes"), "shapes", label
    )
    fault_classes = _validate_utility_map(
        payload.get("fault_classes"), "fault_classes", label
    )
    shape_total = sum(total for total, _ in shapes.values())
    shape_misses = sum(
        total - verified for total, verified in shapes.values()
    )
    return {
        "overall": shape_misses / shape_total,
        "by_shape": {
            name: (total - verified) / total
            for name, (total, verified) in shapes.items()
        },
        "by_fault_class": {
            name: (total - verified) / total
            for name, (total, verified) in fault_classes.items()
        },
    }


def _read_qed_core_module_paths(qed_root: Path) -> list[Path]:
    scope_path = qed_root / "CORE_SCOPE.json"
    if scope_path.exists() or scope_path.is_symlink():
        label = "artifact CORE_SCOPE.json"
        try:
            raw = scope_path.read_bytes()
        except OSError as exc:
            raise ReportError(
                f"{label}: field 'core_modules' cannot read {scope_path}: "
                f"{exc}"
            ) from exc
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ReportError(
                f"{label}: malformed JSON: {exc}"
            ) from exc
        if not isinstance(payload, dict):
            raise ReportError(f"{label}: expected a JSON object")
        if "core_modules" not in payload:
            raise ReportError(
                f"{label}: field 'core_modules' is missing"
            )
        modules = payload["core_modules"]
        if not isinstance(modules, list) or not modules:
            raise ReportError(
                f"{label}: field 'core_modules' must be a nonempty list "
                "of module paths"
            )
        qed_resolved = qed_root.resolve()
        paths: list[Path] = []
        for index, module in enumerate(modules):
            base = f"{label}: field 'core_modules[{index}]'"
            if (
                not isinstance(module, str)
                or not module.strip()
                or module != module.strip()
                or "\x00" in module
            ):
                raise ReportError(
                    f"{base} must be a nonempty path string, got {module!r}"
                )
            norm = module.replace("\\", "/")
            if (
                norm.startswith("/")
                or PurePosixPath(norm).is_absolute()
                or ".." in PurePosixPath(norm).parts
            ):
                raise ReportError(
                    f"{base} rejected unsafe module path {module!r}"
                )
            candidate = qed_root / module
            try:
                resolved = candidate.resolve()
            except OSError as exc:
                raise ReportError(
                    f"{base}: cannot resolve {module!r}: {exc}"
                ) from exc
            if not (
                resolved == qed_resolved
                or qed_resolved in resolved.parents
            ):
                raise ReportError(
                    f"{base} resolves outside QED root: {module!r}"
                )
            if not resolved.is_file():
                raise ReportError(
                    f"{base} listed QED module file is missing: {module!r}"
                )
            paths.append(resolved)
        return paths
    paths = []
    for module in _QED_DEFAULT_CORE_MODULES:
        candidate = qed_root / module
        try:
            if candidate.is_file():
                paths.append(candidate.resolve())
        except OSError as exc:
            raise ReportError(
                f"artifact QED core module {module}: cannot resolve "
                f"{candidate}: {exc}"
            ) from exc
    return paths


def _collect_core_source_metrics(
    tether_root: Path, qed_root: Path
) -> tuple[int, int]:
    tether_src = tether_root / "src" / "tether"
    tether_files: list[Path] = []
    if tether_src.is_dir():
        try:
            tether_files = sorted(
                path.resolve()
                for path in tether_src.rglob("*.py")
                if path.is_file()
            )
        except OSError as exc:
            raise ReportError(
                f"tether core source scan failed under {tether_src}: {exc}"
            ) from exc
    qed_files = _read_qed_core_module_paths(qed_root)
    seen: set[Path] = set()
    files: list[Path] = []
    for path in [*tether_files, *qed_files]:
        if path not in seen:
            seen.add(path)
            files.append(path)
    dependencies = 0
    lines = 0
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise ReportError(
                f"core source file {path}: cannot read: {exc}"
            ) from exc
        if any(token in text for token in _SIBLING_REPO_TOKENS):
            dependencies += 1
        lines += len(text.splitlines())
    return dependencies, lines


def _count_false_green_sessions(
    session_outputs: list[dict[str, Any]]
) -> int:
    count = 0
    for session in session_outputs:
        if session.get("status") != "success":
            continue
        if session.get("review_verdict") != "approve":
            continue
        violation = False
        results = session.get("verification_results")
        if not isinstance(results, list) or any(
            not isinstance(entry, dict) or entry.get("passed") is not True
            for entry in results
        ):
            violation = True
        if session.get("sandbox_violations") != []:
            violation = True
        if session.get("required_model") != session.get("actual_model"):
            violation = True
        review = session.get("review")
        if not isinstance(review, dict) or review.get("verdict") != "approve":
            violation = True
        if violation:
            count += 1
    return count


def _compute_median_sends_to_success(
    session_outputs: list[dict[str, Any]]
) -> int | float | None:
    counts: list[int] = []
    for session in session_outputs:
        if not (
            session.get("status") == "success"
            and session.get("review_verdict") == "approve"
            and session.get("required_model") == session.get("actual_model")
        ):
            continue
        send_count = session.get("send_count")
        if (
            isinstance(send_count, bool)
            or not isinstance(send_count, int)
            or send_count <= 0
        ):
            raise ReportError(
                f"session {session.get('repo')}/{session.get('mission')} "
                f"({session.get('session_id')}): report.json field "
                f"'cumulative_usage.send_count' missing or invalid: "
                f"{send_count!r}"
            )
        counts.append(send_count)
    if not counts:
        return None
    return statistics.median(counts)


def _objective_values_equal(claimed: Any, computed: Any) -> bool:
    if claimed is None or computed is None:
        return claimed is None and computed is None
    if isinstance(claimed, bool) or isinstance(computed, bool):
        return (
            isinstance(claimed, bool)
            and isinstance(computed, bool)
            and claimed == computed
        )
    if isinstance(claimed, (int, float)) and isinstance(computed, (int, float)):
        return claimed == computed
    if isinstance(claimed, dict) and isinstance(computed, dict):
        if set(claimed) != set(computed):
            return False
        return all(
            _objective_values_equal(claimed[key], computed[key])
            for key in claimed
        )
    if isinstance(claimed, list) and isinstance(computed, list):
        return len(claimed) == len(computed) and all(
            _objective_values_equal(left, right)
            for left, right in zip(claimed, computed)
        )
    return type(claimed) is type(computed) and claimed == computed


def _find_session_dir(
    repo_root: Path, repo_label: str, mission: str, session_id: str
) -> Path:
    sessions_dir = repo_root / ".tether" / "sessions"
    if not sessions_dir.is_dir():
        raise ReportError(
            f"session {repo_label}/{mission} ({session_id}): sessions directory "
            f"missing at {sessions_dir}"
        )
    def _name_matches(name: str) -> bool:
        if session_id in name:
            return True
        suffix = name.rsplit("-", 1)[-1]
        return bool(suffix) and len(suffix) >= 6 and (
            session_id.startswith(suffix) or suffix.startswith(session_id)
        )

    try:
        candidates = sorted(
            p for p in sessions_dir.iterdir()
            if p.is_dir() and _name_matches(p.name)
        )
    except OSError as exc:
        raise ReportError(
            f"session {repo_label}/{mission} ({session_id}): cannot list "
            f"{sessions_dir}: {exc}"
        ) from exc
    if not candidates:
        raise ReportError(
            f"session {repo_label}/{mission} ({session_id}): no session "
            f"directory matching '*{session_id}*' under {sessions_dir}"
        )
    if len(candidates) > 1:
        names = ", ".join(p.name for p in candidates)
        raise ReportError(
            f"session {repo_label}/{mission} ({session_id}): ambiguous session "
            f"directories matching '*{session_id}*': {names}"
        )
    return candidates[0]


def _session_ctx(session: dict[str, Any]) -> str:
    return (
        f"session {session['repo']}/{session['mission']} "
        f"({session['session_id']})"
    )


def _validate_command_model(
    command: Any, required_model: str, field_label: str
) -> list[str]:
    if isinstance(command, str):
        try:
            tokens = shlex.split(command)
        except ValueError as exc:
            raise ReportError(
                f"{field_label}: malformed command string: {exc}"
            ) from exc
    elif isinstance(command, list):
        if not command or not all(
            isinstance(token, str) and token for token in command
        ):
            raise ReportError(
                f"{field_label}: command must be a nonempty list of strings"
            )
        tokens = list(command)
    else:
        raise ReportError(
            f"{field_label}: command must be a string or list of strings"
        )
    wrapper_index: int | None = None
    for index, token in enumerate(tokens):
        norm = token.replace("\\", "/")
        while norm.startswith("./"):
            norm = norm[2:]
        if norm == "scripts/opencode_tty.py" or norm.endswith(
            "/scripts/opencode_tty.py"
        ):
            wrapper_index = index
            break
    if wrapper_index is None:
        raise ReportError(
            f"{field_label}: command {tokens!r} does not invoke "
            "scripts/opencode_tty.py TTY wrapper with required_model "
            f"{required_model!r}"
        )
    if wrapper_index + 1 >= len(tokens):
        raise ReportError(
            f"{field_label}: scripts/opencode_tty.py invocation is missing "
            f"required_model argument {required_model!r}"
        )
    actual_model = tokens[wrapper_index + 1]
    if actual_model != required_model:
        raise ReportError(
            f"{field_label}: TTY wrapper model {actual_model!r} does not equal "
            f"required_model {required_model!r}"
        )
    return tokens


_SALVAGE_NAME_TOKEN_RE = re.compile(r"(?<![a-z0-9])salvage(?![a-z0-9])")
_EXTERNAL_PATH_TOKEN_RE = re.compile(
    r"/(?:private/var|var/folders|private/tmp|var/tmp|tmp|temp|isolated)"
    r"(?![a-z0-9_])"
)
_CP_COMMAND_TOKEN_RE = re.compile(r"\bcp\b")
_COPY_INFLECTION_RE = re.compile(r"\bcop(?:ies|ied)\b")
_RUN_ONLY_COPY_SENTENCE_RE = re.compile(
    r'run only this copy command'
    r'(?: with a shell tool, then reply "done" and stop immediately\.)?'
)


def _mission_name_has_salvage_token(name: str) -> bool:
    lowered = name.lower()
    if "salvage-" in lowered:
        return True
    return bool(_SALVAGE_NAME_TOKEN_RE.search(lowered))


def _validate_mission_goal_and_name(
    mission_doc: dict[str, Any], mission: str, ctx: str
) -> None:
    """Reject salvage transfer goals and salvage mission names (fail closed)."""
    for candidate in (mission_doc.get("name"), mission):
        if isinstance(candidate, str) and _mission_name_has_salvage_token(
            candidate
        ):
            raise ReportError(
                f"{ctx}: mission.json field 'name' {candidate!r} rejected: "
                "mission name carries forbidden salvage token"
            )
    goal = mission_doc.get("goal")
    if not isinstance(goal, str) or not goal.strip():
        raise ReportError(
            f"{ctx}: mission.json field 'goal' must be a nonempty string"
        )
    normalized = " ".join(goal.lower().split())
    if _RUN_ONLY_COPY_SENTENCE_RE.search(normalized) is not None:
        raise ReportError(
            f"{ctx}: mission.json field 'goal' rejected as salvage/copy-in: "
            "forbidden run-only copy command sentence is present"
        )
    external = _EXTERNAL_PATH_TOKEN_RE.search(normalized)
    if external is not None:
        raise ReportError(
            f"{ctx}: mission.json field 'goal' rejected as salvage/copy-in: "
            f"forbidden external pre-built path token {external.group(0)!r}"
        )
    cp_match = _CP_COMMAND_TOKEN_RE.search(normalized)
    if cp_match is not None:
        raise ReportError(
            f"{ctx}: mission.json field 'goal' rejected as salvage/copy-in: "
            "forbidden shell command token 'cp' is present"
        )
    if "copy" in normalized or _COPY_INFLECTION_RE.search(normalized):
        raise ReportError(
            f"{ctx}: mission.json field 'goal' rejected as salvage/copy-in: "
            "forbidden file-transfer word token is present"
        )


def _validate_mission_allowed_paths(
    mission_doc: dict[str, Any], ctx: str
) -> None:
    """Require a nonempty list of narrow, relative allowed_paths.

    The exact cache patterns in CACHE_ALLOWED_PATHS are the only permitted
    wildcard entries; every other wildcard form is rejected.
    """
    if "allowed_paths" not in mission_doc:
        raise ReportError(
            f"{ctx}: mission.json field 'allowed_paths' is missing; a "
            "nonempty list of narrow relative paths is required"
        )
    raw_paths = mission_doc.get("allowed_paths")
    if not isinstance(raw_paths, list) or not raw_paths:
        raise ReportError(
            f"{ctx}: mission.json field 'allowed_paths' must be a nonempty "
            "list of nonempty relative path strings"
        )
    for index, raw_path in enumerate(raw_paths):
        label = f"{ctx}: mission.json field 'allowed_paths[{index}]'"
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise ReportError(
                f"{label} must be a nonempty relative path string, got "
                f"{raw_path!r}"
            )
        if raw_path != raw_path.strip() or "\x00" in raw_path:
            raise ReportError(
                f"{label} rejected broad/unsafe allowed path {raw_path!r}: "
                "path is padded or contains NUL"
            )
        norm = raw_path.replace("\\", "/")
        if (
            norm.startswith("/")
            or norm.startswith("~")
            or re.match(r"^[A-Za-z]:", norm) is not None
            or PurePosixPath(norm).is_absolute()
        ):
            raise ReportError(
                f"{label} rejected absolute/unsafe allowed path {raw_path!r}: "
                "allowed_paths must be relative"
            )
        if ".." in norm.split("/") or ".." in norm:
            raise ReportError(
                f"{label} rejected traversal allowed path {raw_path!r}: "
                "'..' traversal is forbidden"
            )
        if ("*" in norm or "?" in norm) and raw_path not in CACHE_ALLOWED_PATHS:
            raise ReportError(
                f"{label} rejected broad/unsafe allowed path {raw_path!r}: "
                "wildcard globs such as '**', '**/*', and '/**' are forbidden"
            )
        parts = [part for part in norm.split("/") if part not in ("", ".")]
        if not parts:
            raise ReportError(
                f"{label} rejected broad/unsafe allowed path {raw_path!r}: "
                "expected a narrow explicit relative path"
            )


def _require_positive_int(value: Any, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ReportError(f"{label}: expected a positive integer, got {value!r}")
    return value


def _parse_env_timeout(value: Any, label: str) -> int:
    if isinstance(value, bool):
        raise ReportError(
            f"{label}: expected a positive integer timeout, got {value!r}"
        )
    if isinstance(value, int):
        parsed = value
    elif (
        isinstance(value, str)
        and value.isascii()
        and value.isdigit()
    ):
        parsed = int(value)
    else:
        raise ReportError(
            f"{label}: expected a positive integer timeout, got {value!r}"
        )
    if parsed <= 0:
        raise ReportError(
            f"{label}: expected a positive integer timeout, got {value!r}"
        )
    return parsed


def _validate_mission_contract(
    mission_doc: dict[str, Any],
    required_model: str,
    ctx: str,
    resolved_config: dict[str, Any] | None = None,
) -> None:
    forbidden = mission_doc.get("forbidden_paths")
    if not isinstance(forbidden, list) or not all(
        isinstance(path, str) and path.strip() for path in forbidden
    ):
        raise ReportError(
            f"{ctx}: mission.json field 'forbidden_paths' must be a list of "
            "nonempty path strings"
        )
    missing_forbidden = [
        path for path in REQUIRED_FORBIDDEN_PATHS if path not in forbidden
    ]
    if missing_forbidden:
        raise ReportError(
            f"{ctx}: mission.json field 'forbidden_paths' must include "
            + ", ".join(repr(path) for path in missing_forbidden)
        )
    mission_sandbox_mode = mission_doc.get("sandbox_mode")
    resolved_sandbox_mode = (
        resolved_config.get("sandbox_mode")
        if isinstance(resolved_config, dict)
        else None
    )
    if mission_sandbox_mode != "enforce" and not (
        isinstance(resolved_config, dict)
        and resolved_sandbox_mode == "enforce"
    ):
        raise ReportError(
            f"{ctx}: mission.json / resolved-config.json field 'sandbox_mode' "
            f"must be 'enforce'; mission.json got {mission_sandbox_mode!r}, "
            f"resolved-config.json got {resolved_sandbox_mode!r}"
        )
    if mission_doc.get("git_state_guard") is not True:
        raise ReportError(
            f"{ctx}: mission.json field 'git_state_guard' must be true, "
            f"got {mission_doc.get('git_state_guard')!r}"
        )
    verification = mission_doc.get("verification")
    if not isinstance(verification, dict):
        raise ReportError(
            f"{ctx}: mission.json field 'verification' must be an object "
            "with clean_room=true"
        )
    if verification.get("clean_room") is not True:
        raise ReportError(
            f"{ctx}: mission.json field 'verification.clean_room' must be "
            f"true, got {verification.get('clean_room')!r}"
        )
    _require_positive_int(
        verification.get("timeout_seconds"),
        f"{ctx} mission.json verification.timeout_seconds",
    )
    review = mission_doc.get("review")
    if not isinstance(review, dict):
        raise ReportError(
            f"{ctx}: mission.json field 'review' must be an object with "
            "enabled=true, required=true, and retry_on_rejection=false"
        )
    if review.get("enabled") is not True:
        raise ReportError(
            f"{ctx}: mission.json field 'review.enabled' must be true, "
            f"got {review.get('enabled')!r}"
        )
    if review.get("required") is not True:
        raise ReportError(
            f"{ctx}: mission.json field 'review.required' must be true, "
            f"got {review.get('required')!r}"
        )
    if review.get("retry_on_rejection") is not False:
        raise ReportError(
            f"{ctx}: mission.json field 'review.retry_on_rejection' must be "
            f"false, got {review.get('retry_on_rejection')!r}"
        )
    if mission_doc.get("required_model") != required_model:
        raise ReportError(
            f"{ctx}: mission.json field 'required_model' "
            f"{mission_doc.get('required_model')!r} != manifest field "
            f"'required_model' {required_model!r}"
        )


def _validate_mission_adapter_commands(
    mission_doc: dict[str, Any], required_model: str, ctx: str
) -> dict[str, Any]:
    adapters = mission_doc.get("adapters")
    if not isinstance(adapters, dict) or not adapters:
        raise ReportError(
            f"{ctx}: mission.json field 'adapters' must be a nonempty object"
        )
    verification = mission_doc.get("verification")
    if not isinstance(verification, dict):
        raise ReportError(
            f"{ctx}: mission.json field 'verification' must be an object "
            "with clean_room=true"
        )
    verification_timeout = _require_positive_int(
        verification.get("timeout_seconds"),
        f"{ctx} mission.json verification.timeout_seconds",
    )
    checked = 0
    for adapter_name, adapter_cfg in adapters.items():
        field_label = f"{ctx} mission.json adapters.{adapter_name}"
        if not isinstance(adapter_cfg, dict):
            raise ReportError(f"{field_label}: expected JSON object")
        if "command" not in adapter_cfg:
            raise ReportError(
                f"{field_label}.command: missing TTY wrapper command"
            )
        _validate_command_model(
            adapter_cfg.get("command"), required_model, f"{field_label}.command"
        )
        env = adapter_cfg.get("env")
        if not isinstance(env, dict):
            raise ReportError(
                f"{field_label}.env: expected JSON object"
            )
        if (
            "OPENCODE_MODEL" not in env
            or env["OPENCODE_MODEL"] != required_model
        ):
            raise ReportError(
                f"{field_label}.env.OPENCODE_MODEL: "
                f"{env.get('OPENCODE_MODEL')!r} != required model "
                f"{required_model!r}"
            )
        if "OPENCODE_TTY_TIMEOUT" not in env:
            raise ReportError(
                f"{field_label}.env.OPENCODE_TTY_TIMEOUT: missing timeout"
            )
        env_timeout = _parse_env_timeout(
            env["OPENCODE_TTY_TIMEOUT"],
            f"{field_label}.env.OPENCODE_TTY_TIMEOUT",
        )
        if env_timeout < verification_timeout:
            raise ReportError(
                f"{field_label}.env.OPENCODE_TTY_TIMEOUT: {env_timeout} is "
                f"less than verification.timeout_seconds "
                f"{verification_timeout}"
            )
        checked += 1
    if checked == 0:
        raise ReportError(
            f"{ctx}: mission.json has no adapter commands to validate"
        )
    return adapters


def _validate_review(report: dict[str, Any], ctx: str) -> dict[str, Any]:
    review = report.get("review")
    if not isinstance(review, dict):
        raise ReportError(
            f"{ctx}: report.json field 'review' is missing or not an object"
        )
    if review.get("enabled") is not True:
        raise ReportError(
            f"{ctx}: report.json field 'review.enabled' must be true, got "
            f"{review.get('enabled')!r}"
        )
    verdict = review.get("verdict")
    if verdict != "approve":
        raise ReportError(
            f"{ctx}: report.json field 'review.verdict' must be 'approve', "
            f"got {verdict!r}"
        )
    return review


def _validate_verification(
    report: dict[str, Any], ctx: str
) -> list[dict[str, Any]]:
    results = report.get("verification_results")
    if not isinstance(results, list):
        raise ReportError(
            f"{ctx}: report.json field 'verification_results' must be a list"
        )
    normalized: list[dict[str, Any]] = []
    for index, entry in enumerate(results):
        if not isinstance(entry, dict):
            raise ReportError(
                f"{ctx}: report.json verification_results[{index}] must be "
                "an object"
            )
        if entry.get("passed") is not True:
            command = entry.get("command")
            raise ReportError(
                f"{ctx}: report.json verification_results[{index}] "
                f"(command={command!r}) field 'passed' is not true: "
                f"{entry.get('passed')!r}"
            )
        normalized.append({
            "command": entry.get("command"),
            "passed": True,
            "exit_code": entry.get("exit_code"),
        })
    violations = report.get("sandbox_violations")
    if not isinstance(violations, list) or violations:
        raise ReportError(
            f"{ctx}: report.json field 'sandbox_violations' must be empty, "
            f"got {violations!r}"
        )
    return normalized


def _validate_mutation(
    session: dict[str, Any],
    report: dict[str, Any],
    mission_doc: dict[str, Any],
    ctx: str,
) -> dict[str, Any] | None:
    verification_spec = mission_doc.get("verification")
    if verification_spec is not None and not isinstance(verification_spec, dict):
        raise ReportError(
            f"{ctx}: mission.json field 'verification' must be an object or null"
        )
    mutation_spec = (
        verification_spec.get("mutation")
        if isinstance(verification_spec, dict) else None
    )
    if mutation_spec is not None and not isinstance(mutation_spec, dict):
        raise ReportError(
            f"{ctx}: mission.json field 'verification.mutation' must be an "
            "object or null"
        )
    mission_mutation_enabled = (
        isinstance(mutation_spec, dict)
        and mutation_spec.get("enabled") is True
    )
    fail_below: float | None = None
    if isinstance(mutation_spec, dict) and mutation_spec.get("fail_below") is not None:
        raw_bar = mutation_spec["fail_below"]
        if (
            isinstance(raw_bar, bool)
            or not isinstance(raw_bar, (int, float))
            or not math.isfinite(float(raw_bar))
            or not (0.0 <= float(raw_bar) <= 1.0)
        ):
            raise ReportError(
                f"{ctx}: mission.json field 'verification.mutation.fail_below' "
                f"must be a number in [0, 1], got {raw_bar!r}"
            )
        fail_below = float(raw_bar)

    mutation = report.get("mutation")
    required = session["expect_mutation"] or mission_mutation_enabled
    if mutation is None:
        if required:
            raise ReportError(
                f"{ctx}: report.json field 'mutation' is missing but mutation "
                "evidence is required"
            )
        return None
    if not isinstance(mutation, dict):
        raise ReportError(
            f"{ctx}: report.json field 'mutation' must be an object or null"
        )

    counts: dict[str, int] = {}
    for field in ("total", "killed", "survived"):
        value = mutation.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ReportError(
                f"{ctx}: report.json mutation field '{field}' must be a "
                f"nonnegative integer, got {value!r}"
            )
        counts[field] = value
    raw_skipped = mutation.get("skipped", 0)
    if (
        isinstance(raw_skipped, bool)
        or not isinstance(raw_skipped, int)
        or raw_skipped < 0
    ):
        raise ReportError(
            f"{ctx}: report.json mutation field 'skipped' must be a "
            f"nonnegative integer, got {raw_skipped!r}"
        )
    skipped = raw_skipped
    total = counts["total"]
    killed = counts["killed"]
    survived = counts["survived"]
    denominator = killed + survived
    if total != denominator + skipped:
        raise ReportError(
            f"{ctx}: report.json mutation arithmetic inconsistent: total "
            f"{total} != killed {killed} + survived {survived} + skipped {skipped}"
        )
    recomputed = round(killed / denominator, 4) if denominator else 0.0
    raw_rate = mutation.get("kill_rate")
    if (
        isinstance(raw_rate, bool)
        or not isinstance(raw_rate, (int, float))
        or not math.isfinite(float(raw_rate))
    ):
        raise ReportError(
            f"{ctx}: report.json mutation field 'kill_rate' must be a finite "
            f"number, got {raw_rate!r}"
        )
    if float(raw_rate) != recomputed:
        raise ReportError(
            f"{ctx}: report.json mutation kill_rate mismatch: reported "
            f"{raw_rate!r} != recomputed {recomputed!r} "
            f"({killed}/{denominator})"
        )
    if fail_below is not None and float(raw_rate) < fail_below:
        raise ReportError(
            f"{ctx}: report.json mutation kill_rate {raw_rate!r} is below "
            f"mission fail_below {fail_below!r}"
        )
    return {
        "required": required,
        "total": total,
        "killed": killed,
        "survived": survived,
        "skipped": skipped,
        "kill_rate": float(raw_rate),
        "recomputed_kill_rate": recomputed,
        "fail_below": fail_below,
        "target_source": mutation.get("target_source"),
        "per_file": mutation.get("per_file"),
    }


def _workspace_head_matches(
    key: Any, repo_root: Path, repo_label: str
) -> bool:
    try:
        if Path(str(key)).resolve() == repo_root.resolve():
            return True
    except OSError:
        pass
    key_text = str(key).replace("\\", "/").rstrip("/")
    if not key_text:
        return False
    name = PurePosixPath(key_text).name.lower()
    return name in {repo_label.lower(), repo_root.name.lower()}


def _checkpoint_candidates(
    report: dict[str, Any], repo_root: Path, repo_label: str
) -> list[str]:
    checkpoint = report.get("checkpoint_info")
    if not isinstance(checkpoint, dict):
        return []
    candidates: list[str] = []
    primary = checkpoint.get("original_head")
    if isinstance(primary, str) and primary.strip():
        candidates.append(primary.strip().lower())
    workspace = checkpoint.get("workspace")
    if isinstance(workspace, dict):
        exact: list[str] = []
        named: list[str] = []
        for key, value in workspace.items():
            if not isinstance(value, dict):
                continue
            head = value.get("original_head")
            if not isinstance(head, str) or not head.strip():
                continue
            matched_exact = False
            try:
                matched_exact = Path(str(key)).resolve() == repo_root.resolve()
            except OSError:
                matched_exact = False
            if matched_exact:
                exact.append(head.strip().lower())
            elif _workspace_head_matches(key, repo_root, repo_label):
                named.append(head.strip().lower())
        candidates.extend(exact if exact else named)
    return candidates


def _is_evidence_artifact_path(path: str) -> bool:
    norm = path.replace("\\", "/").strip().strip('"')
    if not norm:
        return False
    parts = [part.lower() for part in PurePosixPath(norm).parts if part not in ("", ".")]
    if not parts:
        return False
    allowed_dirs = {"report", "reports", "evidence", "ledger", "ledgers", ".tether"}
    if any(part in allowed_dirs for part in parts[:-1]):
        return True
    base = parts[-1]
    if base == "system_state.json":
        return True
    artifact_exts = {
        ".md", ".markdown", ".json", ".jsonl", ".txt", ".yaml", ".yml",
        ".csv", ".html", ".htm", ".log", ".sha256", ".diff", ".patch", "",
    }
    suffix = PurePosixPath(base).suffix.lower()
    if suffix in artifact_exts and any(
        keyword in base for keyword in ("report", "ledger", "evidence")
    ):
        return True
    return False


def _validate_checkpoint_head(
    session: dict[str, Any],
    report: dict[str, Any],
    repo_root: Path,
    repo_label: str,
    live_head: str,
    ctx: str,
) -> None:
    expected = session.get("expected_checkpoint_head")
    if not expected:
        return
    candidates = _checkpoint_candidates(report, repo_root, repo_label)
    if expected.lower() not in candidates:
        raise ReportError(
            f"{ctx}: report.json checkpoint_info original_head "
            f"{candidates!r} does not match manifest field "
            f"'expected_checkpoint_head' {expected!r}"
        )
    if expected.lower() == live_head.lower():
        return
    rc, out, err = _git(
        repo_root, "merge-base", "--is-ancestor", expected, live_head
    )
    if rc == 1:
        raise ReportError(
            f"{ctx}: expected_checkpoint_head {expected} is not an ancestor "
            f"of live {repo_label} HEAD {live_head}"
        )
    if rc != 0:
        detail = err.strip() or out.strip() or f"exit {rc}"
        raise ReportError(
            f"{ctx}: git merge-base --is-ancestor failed while validating "
            f"expected_checkpoint_head {expected} against live HEAD "
            f"{live_head}: {detail}"
        )
    rc, out, err = _git(
        repo_root, "log", "--format=", "--name-only", f"{expected}..{live_head}"
    )
    if rc != 0:
        detail = err.strip() or out.strip() or f"exit {rc}"
        raise ReportError(
            f"{ctx}: git log failed while validating expected_checkpoint_head "
            f"{expected} against live HEAD {live_head}: {detail}"
        )
    changed_paths = sorted({line.strip() for line in out.splitlines() if line.strip()})
    for path in changed_paths:
        if not _is_evidence_artifact_path(path):
            raise ReportError(
                f"{ctx}: expected_checkpoint_head {expected} is behind live "
                f"{repo_label} HEAD {live_head} with unrelated intervening "
                f"path {path!r} (only evidence/report artifacts allowed)"
            )


def _parse_expected_sha(value: Any, label: str) -> str:
    if not isinstance(value, str) or not HEX64.match(value.strip()):
        raise ReportError(
            f"{label}: expected 64-hex SHA-256 digest, got {value!r}"
        )
    return value.strip().lower()


def _validate_session_hash_pins(
    session: dict[str, Any],
    actual_hashes: dict[str, str],
    ctx: str,
) -> None:
    direct = (
        ("report_sha256", "report.json"),
        ("expected_report_sha256", "report.json"),
        ("mission_sha256", "mission.json"),
        ("expected_mission_sha256", "mission.json"),
    )
    for field, artifact_name in direct:
        if field in session and session[field] is not None:
            expected = _parse_expected_sha(
                session[field], f"{ctx} manifest field '{field}'"
            )
            actual = actual_hashes.get(artifact_name)
            if actual is None:
                raise ReportError(
                    f"{ctx}: manifest field '{field}' pins missing artifact "
                    f"{artifact_name}"
                )
            if actual != expected:
                raise ReportError(
                    f"{ctx}: stale/contradictory metadata in artifact "
                    f"{artifact_name}: manifest field '{field}' expected "
                    f"{expected} but recomputed SHA-256 is {actual}"
                )
    pins = session.get("artifact_hashes")
    if pins is None:
        return
    if not isinstance(pins, dict):
        raise ReportError(
            f"{ctx}: manifest session field 'artifact_hashes' must be an object"
        )
    for raw_key, raw_value in pins.items():
        if isinstance(raw_value, dict):
            if "sha256" not in raw_value:
                raise ReportError(
                    f"{ctx}: manifest artifact_hashes[{raw_key!r}] missing 'sha256'"
                )
            raw_value = raw_value["sha256"]
        artifact_name = PurePosixPath(str(raw_key).replace("\\", "/")).name
        if artifact_name not in ARTIFACT_NAMES:
            raise ReportError(
                f"{ctx}: manifest artifact_hashes has unknown artifact key "
                f"{raw_key!r}"
            )
        expected = _parse_expected_sha(
            raw_value,
            f"{ctx} manifest artifact_hashes[{raw_key!r}]",
        )
        actual = actual_hashes.get(artifact_name)
        if actual is None:
            raise ReportError(
                f"{ctx}: manifest artifact_hashes[{raw_key!r}] pins missing "
                f"artifact {artifact_name}"
            )
        if actual != expected:
            raise ReportError(
                f"{ctx}: stale/contradictory metadata in artifact "
                f"{artifact_name}: manifest artifact_hashes[{raw_key!r}] "
                f"expected {expected} but recomputed SHA-256 is {actual}"
            )


def _flatten_expected_hash_map(
    value: Any, prefix: str, label: str
) -> Iterator[tuple[str, Any, str]]:
    if isinstance(value, dict):
        if "sha256" in value and len(value) == 1:
            yield prefix, value["sha256"], label
            return
        for key, child in value.items():
            child_key = f"{prefix}/{key}" if prefix else str(key)
            yield from _flatten_expected_hash_map(
                child, child_key, f"{label}[{key!r}]"
            )
        return
    yield prefix, value, label


def _top_level_hash_pins(manifest: dict[str, Any]) -> list[tuple[str, str, str]]:
    raw = manifest.get("artifact_hashes")
    if raw is None:
        return []
    pins: list[tuple[str, str, str]] = []
    if isinstance(raw, dict):
        for key, value, label in _flatten_expected_hash_map(
            raw, "", "manifest field 'artifact_hashes'"
        ):
            digest = _parse_expected_sha(value, label)
            pins.append((key, digest, label))
        return pins
    if isinstance(raw, list):
        for index, item in enumerate(raw):
            label = f"manifest field 'artifact_hashes'[{index}]"
            if not isinstance(item, dict):
                raise ReportError(f"{label}: expected object")
            raw_digest = item.get("sha256", item.get("hash"))
            digest = _parse_expected_sha(raw_digest, f"{label}.sha256")
            if isinstance(item.get("path"), str) and item["path"].strip():
                key = item["path"].strip()
            else:
                repo = item.get("repo")
                session_id = item.get("session_id")
                artifact = item.get("artifact") or item.get("name") or item.get("file")
                if not all(
                    isinstance(part, str) and part.strip()
                    for part in (repo, session_id, artifact)
                ):
                    raise ReportError(
                        f"{label}: expected 'path' or 'repo' + 'session_id' + "
                        "'artifact'"
                    )
                key = "/".join(
                    str(part).strip() for part in (repo, session_id, artifact)
                )
            pins.append((key, digest, label))
        return pins
    raise ReportError(
        "manifest field 'artifact_hashes': expected object or list"
    )


def _normalize_ref(ref: str) -> str:
    text = str(ref).replace("\\", "/").strip()
    while text.startswith("./"):
        text = text[2:]
    return text


def _artifact_aliases(
    repo_label: str,
    session: dict[str, Any],
    session_dir_name: str,
    rel_path: str,
    artifact_name: str,
    abs_path: Path,
) -> set[str]:
    session_id = session["session_id"]
    aliases = {
        artifact_name,
        rel_path,
        f"{repo_label}/{rel_path}",
        f"{session_id}/{artifact_name}",
        f"{repo_label}/{session_id}/{artifact_name}",
        f"{session_id}:{artifact_name}",
        f"{repo_label}:{session_id}:{artifact_name}",
        f"{session_dir_name}/{artifact_name}",
        f"{repo_label}/{session_dir_name}/{artifact_name}",
        str(abs_path),
        str(abs_path.resolve()),
    }
    return {_normalize_ref(alias) for alias in aliases}


def _validate_top_level_hash_pins(
    manifest: dict[str, Any],
    artifacts: list[dict[str, Any]],
) -> None:
    pins = _top_level_hash_pins(manifest)
    if not pins:
        return
    for key, expected, label in pins:
        norm_key = _normalize_ref(key)
        matches = [
            artifact for artifact in artifacts
            if norm_key in artifact["aliases"]
        ]
        if not matches:
            raise ReportError(
                f"{label}: stale/unknown artifact reference {key!r}"
            )
        if len(matches) > 1:
            paths = ", ".join(artifact["output_key"] for artifact in matches)
            raise ReportError(
                f"{label}: ambiguous artifact reference {key!r} matches {paths}"
            )
        match = matches[0]
        if match["sha256"] != expected:
            raise ReportError(
                f"{label}: stale/contradictory metadata for artifact "
                f"{match['output_key']}: expected {expected} but recomputed "
                f"SHA-256 is {match['sha256']}"
            )


def _validate_session(
    session: dict[str, Any],
    repo_roots: dict[str, Path],
    live_heads: dict[str, str],
    required_model: str,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, str]]:
    repo_label = session["repo"]
    mission = session["mission"]
    session_id = session["session_id"]
    ctx = _session_ctx(session)
    repo_root = repo_roots[repo_label]
    session_dir = _find_session_dir(repo_root, repo_label, mission, session_id)
    rel_dir = session_dir.relative_to(repo_root).as_posix()
    session_dir_name = session_dir.name

    report_path = session_dir / "report.json"
    mission_path = session_dir / "mission.json"
    adapter_path = session_dir / "resolved-adapter.json"
    report, report_sha, _ = _load_json_artifact(
        report_path, f"{ctx} {rel_dir}/report.json"
    )
    mission_doc, mission_sha, _ = _load_json_artifact(
        mission_path, f"{ctx} {rel_dir}/mission.json"
    )
    resolved_adapter, resolved_sha, _ = _load_json_artifact(
        adapter_path, f"{ctx} {rel_dir}/resolved-adapter.json"
    )
    resolved_config_path = session_dir / "resolved-config.json"
    resolved_config: dict[str, Any] | None
    if resolved_config_path.exists():
        resolved_config, _, _ = _load_json_artifact(
            resolved_config_path, f"{ctx} {rel_dir}/resolved-config.json"
        )
    else:
        resolved_config = None
    _validate_mission_goal_and_name(mission_doc, mission, ctx)
    _validate_mission_allowed_paths(mission_doc, ctx)
    _validate_mission_contract(
        mission_doc, required_model, ctx, resolved_config
    )

    if report.get("status") != "success":
        raise ReportError(
            f"{ctx}: report.json field 'status' must be 'success', got "
            f"{report.get('status')!r}"
        )
    if report.get("mission_name") != mission:
        raise ReportError(
            f"{ctx}: report.json field 'mission_name' {report.get('mission_name')!r} "
            f"!= manifest field 'mission' {mission!r}"
        )
    if mission_doc.get("name") != mission:
        raise ReportError(
            f"{ctx}: mission.json field 'name' {mission_doc.get('name')!r} "
            f"!= manifest field 'mission' {mission!r}"
        )
    report_session_id = report.get("session_id")
    if report_session_id is not None:
        if not isinstance(report_session_id, str) or not report_session_id:
            raise ReportError(
                f"{ctx}: report.json field 'session_id' must be a nonempty "
                f"string, got {report_session_id!r}"
            )
        dir_suffix = session_dir_name.rsplit("-", 1)[-1]
        id_in_dir = (
            session_id in session_dir_name
            or report_session_id in session_dir_name
            or (
                bool(dir_suffix)
                and len(dir_suffix) >= 6
                and (
                    session_id.startswith(dir_suffix)
                    or dir_suffix.startswith(session_id)
                    or report_session_id.startswith(dir_suffix)
                    or dir_suffix.startswith(report_session_id)
                )
            )
        )
        if (
            not id_in_dir
            or not (
                session_id == report_session_id
                or session_id in report_session_id
                or report_session_id in session_id
            )
        ):
            raise ReportError(
                f"{ctx}: report.json field 'session_id' {report_session_id!r} "
                f"contradicts manifest session_id {session_id!r}"
            )

    report_model = report.get("model")
    report_required_model = report.get("required_model")
    mission_required_model = mission_doc.get("required_model")
    resolved_model = resolved_adapter.get("model")
    for field_label, value in (
        ("report.json field 'model'", report_model),
        ("report.json field 'required_model'", report_required_model),
        ("mission.json field 'required_model'", mission_required_model),
        ("resolved-adapter.json field 'model'", resolved_model),
    ):
        if value != required_model:
            raise ReportError(
                f"{ctx}: {field_label} {value!r} != manifest field "
                f"'required_model' {required_model!r}"
            )
    if (
        "required_model" in resolved_adapter
        and resolved_adapter.get("required_model") != required_model
    ):
        raise ReportError(
            f"{ctx}: resolved-adapter.json field 'required_model' "
            f"{resolved_adapter.get('required_model')!r} != manifest field "
            f"'required_model' {required_model!r}"
        )
    _validate_command_model(
        resolved_adapter.get("command"),
        required_model,
        f"{ctx} resolved-adapter.json field 'command'",
    )
    _validate_mission_adapter_commands(mission_doc, required_model, ctx)
    review = _validate_review(report, ctx)
    verification_results = _validate_verification(report, ctx)

    cumulative_usage = report.get("cumulative_usage")
    if not isinstance(cumulative_usage, dict):
        raise ReportError(
            f"{ctx}: report.json field 'cumulative_usage.send_count': "
            "expected cumulative_usage object containing positive integer "
            f"'send_count', got {cumulative_usage!r}"
        )
    raw_send_count = cumulative_usage.get("send_count")
    if (
        isinstance(raw_send_count, bool)
        or not isinstance(raw_send_count, int)
        or raw_send_count <= 0
    ):
        raise ReportError(
            f"{ctx}: report.json field 'cumulative_usage.send_count': "
            f"expected positive integer, got {raw_send_count!r}"
        )
    send_count = raw_send_count

    changed_files = report.get("changed_files")
    if changed_files is None:
        changed_files = []
    if not isinstance(changed_files, list) or not all(
        isinstance(name, str) for name in changed_files
    ):
        raise ReportError(
            f"{ctx}: report.json field 'changed_files' must be a list of strings"
        )
    patch_path = session_dir / "patch.diff"
    patch_bytes: bytes | None = None
    patch_was_missing = False
    if session["require_change"]:
        if not changed_files:
            raise ReportError(
                f"{ctx}: report.json field 'changed_files' is empty but "
                "require_change is true"
            )
        if not patch_path.is_file():
            patch_was_missing = True
        else:
            try:
                patch_bytes = patch_path.read_bytes()
            except OSError as exc:
                raise ReportError(
                    f"{ctx}: artifact {rel_dir}/patch.diff cannot be read: {exc}"
                ) from exc
        if patch_was_missing or not patch_bytes or not patch_bytes.strip():
            # Workspace sessions may capture per-repo sibling patches instead
            # of the primary patch.diff; core two-repo sessions use patch.diff.
            workspace_repos = mission_doc.get("workspace_repos")
            fallback: tuple[Path, bytes] | None = None
            if isinstance(workspace_repos, list) and workspace_repos:
                for candidate in sorted(session_dir.glob("patch_*.diff")):
                    if not candidate.is_file():
                        continue
                    try:
                        candidate_bytes = candidate.read_bytes()
                    except OSError as exc:
                        raise ReportError(
                            f"{ctx}: artifact {rel_dir}/{candidate.name} "
                            f"cannot be read: {exc}"
                        ) from exc
                    if candidate_bytes.strip():
                        fallback = (candidate, candidate_bytes)
                        break
            if fallback is not None:
                patch_path, patch_bytes = fallback
            elif patch_was_missing:
                raise ReportError(
                    f"{ctx}: artifact patch.diff is missing but require_change "
                    f"is true (expected {rel_dir}/patch.diff)"
                )
            else:
                raise ReportError(
                    f"{ctx}: artifact {rel_dir}/patch.diff is empty but "
                    "require_change is true"
                )
    elif patch_path.is_file():
        try:
            patch_bytes = patch_path.read_bytes()
        except OSError as exc:
            raise ReportError(
                f"{ctx}: artifact {rel_dir}/patch.diff cannot be read: {exc}"
            ) from exc

    mutation_out = _validate_mutation(session, report, mission_doc, ctx)
    _validate_checkpoint_head(
        session, report, repo_root, repo_label, live_heads[repo_label], ctx
    )

    actual_hashes: dict[str, str] = {
        "report.json": report_sha,
        "mission.json": mission_sha,
        "resolved-adapter.json": resolved_sha,
    }
    if patch_bytes is not None:
        actual_hashes["patch.diff"] = hashlib.sha256(patch_bytes).hexdigest()
    _validate_session_hash_pins(session, actual_hashes, ctx)

    artifacts_out: dict[str, dict[str, Any]] = {}
    validated_artifacts: list[dict[str, Any]] = []
    for artifact_name, abs_path, digest in (
        ("report.json", report_path, report_sha),
        ("mission.json", mission_path, mission_sha),
        ("resolved-adapter.json", adapter_path, resolved_sha),
    ):
        rel_path = abs_path.relative_to(repo_root).as_posix()
        artifacts_out[artifact_name] = {
            "repo": repo_label,
            "path": rel_path,
            "sha256": digest,
        }
        validated_artifacts.append({
            "repo": repo_label,
            "name": artifact_name,
            "sha256": digest,
            "output_key": f"{repo_label}/{rel_path}",
            "aliases": _artifact_aliases(
                repo_label, session, session_dir_name, rel_path,
                artifact_name, abs_path,
            ),
        })
    if patch_bytes is not None:
        rel_patch = patch_path.relative_to(repo_root).as_posix()
        patch_digest = hashlib.sha256(patch_bytes).hexdigest()
        artifacts_out["patch.diff"] = {
            "repo": repo_label,
            "path": rel_patch,
            "sha256": patch_digest,
            "bytes": len(patch_bytes),
        }
        validated_artifacts.append({
            "repo": repo_label,
            "name": "patch.diff",
            "sha256": patch_digest,
            "output_key": f"{repo_label}/{rel_patch}",
            "aliases": _artifact_aliases(
                repo_label, session, session_dir_name, rel_patch,
                "patch.diff", patch_path,
            ),
        })

    session_out: dict[str, Any] = {
        "repo": repo_label,
        "mission": mission,
        "session_id": session_id,
        "report_session_id": report_session_id,
        "session_dir": rel_dir,
        "status": report.get("status"),
        "required_model": required_model,
        "actual_model": report_model,
        "report_model": report_model,
        "mission_required_model": mission_required_model,
        "resolved_adapter_model": resolved_model,
        "review": {
            "enabled": review.get("enabled"),
            "verdict": review.get("verdict"),
            "adapter": review.get("adapter"),
            "reason": review.get("reason"),
        },
        "review_verdict": review.get("verdict"),
        "verification_results": verification_results,
        "verification_commands": [
            entry["command"] for entry in verification_results
        ],
        "sandbox_violations": [],
        "changed_files": changed_files,
        "patch": (
            {
                "path": patch_path.relative_to(repo_root).as_posix(),
                "sha256": hashlib.sha256(patch_bytes).hexdigest(),
                "bytes": len(patch_bytes),
            }
            if patch_bytes is not None else None
        ),
        "mutation": mutation_out,
        "mutation_required": bool(
            session["expect_mutation"]
            or (
                isinstance(mission_doc.get("verification"), dict)
                and isinstance(
                    mission_doc["verification"].get("mutation"), dict
                )
                and mission_doc["verification"]["mutation"].get("enabled") is True
            )
        ),
        "checkpoint_expected_head": session.get("expected_checkpoint_head"),
        "checkpoint_info": (
            report.get("checkpoint_info")
            if isinstance(report.get("checkpoint_info"), dict) else None
        ),
        "artifacts": artifacts_out,
        "artifact_hashes": dict(sorted(actual_hashes.items())),
        "report_sha256": report_sha,
        "mission_sha256": mission_sha,
        "send_count": send_count,
    }
    top_hashes = {
        "report.json": report_sha,
        "mission.json": mission_sha,
    }
    return session_out, validated_artifacts, top_hashes


def generate_report(
    tether_root: Path,
    qed_root: Path,
    manifest_path: Path,
) -> dict[str, Any]:
    tether_root = tether_root.resolve()
    qed_root = qed_root.resolve()
    manifest, _, _ = _load_json_artifact(
        manifest_path, f"manifest {manifest_path}"
    )
    manifest = _validate_manifest(manifest)

    evidence_payloads: dict[str, dict[str, Any]] = {}
    evidence_metadata: dict[str, dict[str, str]] = {}
    for name in OBJECTIVE_EVIDENCE_NAMES:
        payload, metadata = _load_pinned_evidence_artifact(
            tether_root,
            qed_root,
            name,
            manifest["objective_evidence"][name],
        )
        evidence_payloads[name] = payload
        evidence_metadata[name] = metadata
    baseline_objective = _parse_baseline_artifact(
        evidence_payloads["baseline"]
    )
    semantic_mismatch_count = _parse_semantic_closure(
        evidence_payloads["semantic_closure"]
    )
    unreproducible_gate_count = _parse_gate_evidence(
        evidence_payloads["gate_evidence"]
    )
    surviving_non_equivalent_mutants = _parse_mutation_registry(
        evidence_payloads["mutation_registry"]
    )
    stale_or_contradictory_claims = _parse_claims_audit(
        evidence_payloads["claims_audit"]
    )
    rescue_current_pass, rescue_historical = _parse_rescue_ledger(
        evidence_payloads["rescue_ledger"]
    )
    utility_deficit = _parse_utility_corpus(
        evidence_payloads["utility_corpus"]
    )
    sibling_repo_dependencies, core_lines_of_code = (
        _collect_core_source_metrics(tether_root, qed_root)
    )
    try:
        complexity_accounting = compute_complexity_accounting(
            tether_root, qed_root
        )
    except ComplexityAccountingError as exc:
        raise ReportError(
            f"complexity accounting failed: {exc}"
        ) from exc
    if core_lines_of_code != complexity_accounting["core_lines_of_code"]:
        raise ReportError(
            "complexity accounting core_lines_of_code "
            f"{complexity_accounting['core_lines_of_code']} != "
            f"core source metric {core_lines_of_code}"
        )
    if "expected_complexity_accounting" in manifest and (
        not _objective_values_equal(
            manifest["expected_complexity_accounting"],
            complexity_accounting,
        )
    ):
        raise ReportError(
            "manifest field 'expected_complexity_accounting': disagreement: "
            f"expected {manifest['expected_complexity_accounting']!r} != "
            f"live {complexity_accounting!r}"
        )

    repo_roots = {"tether": tether_root, "QED": qed_root}
    live_heads = {
        "tether": _check_repo_state(
            "tether", tether_root, manifest["tether_head"], "tether_head"
        ),
        "QED": _check_repo_state(
            "QED", qed_root, manifest["qed_head"], "qed_head"
        ),
    }
    required_model = manifest["required_model"]
    session_outputs: list[dict[str, Any]] = []
    all_artifacts: list[dict[str, Any]] = []
    top_artifact_hashes: dict[str, str] = {}
    for session in manifest["sessions"]:
        session_out, session_artifacts, _ = _validate_session(
            session, repo_roots, live_heads, required_model
        )
        session_outputs.append(session_out)
        all_artifacts.extend(session_artifacts)
    for session_out in session_outputs:
        for artifact_name in ("report.json", "mission.json"):
            entry = session_out["artifacts"][artifact_name]
            top_artifact_hashes[f"{entry['repo']}/{entry['path']}"] = (
                entry["sha256"]
            )
    _validate_top_level_hash_pins(manifest, all_artifacts)

    objective = {
        "false_green_count": _count_false_green_sessions(session_outputs),
        "semantic_mismatch_count": semantic_mismatch_count,
        "unreproducible_gate_count": unreproducible_gate_count,
        "surviving_non_equivalent_mutants": (
            surviving_non_equivalent_mutants
        ),
        "stale_or_contradictory_claims": stale_or_contradictory_claims,
        "sibling_repo_dependencies": sibling_repo_dependencies,
        "human_rescue_events": rescue_current_pass,
        "utility_deficit": utility_deficit,
        "median_sends_to_success": _compute_median_sends_to_success(
            session_outputs
        ),
        "core_lines_of_code": core_lines_of_code,
    }
    if objective["core_lines_of_code"] != complexity_accounting[
        "core_lines_of_code"
    ]:
        raise ReportError(
            "objective core_lines_of_code "
            f"{objective['core_lines_of_code']} != live complexity "
            "accounting core_lines_of_code "
            f"{complexity_accounting['core_lines_of_code']}"
        )
    if "expected_objective" in manifest:
        for component, claimed_value in manifest["expected_objective"].items():
            if component not in objective:
                raise ReportError(
                    f"manifest field 'expected_objective.{component}': "
                    "unknown objective component"
                )
            computed_value = objective[component]
            if not _objective_values_equal(claimed_value, computed_value):
                raise ReportError(
                    f"manifest field 'expected_objective.{component}': "
                    f"disagreement: claimed {claimed_value!r} != computed "
                    f"{computed_value!r}"
                )
    return {
        "schema": "two-repo-evidence-report/v1",
        "bounded_universe": manifest["bounded_universe"],
        "required_model": required_model,
        "tether_head": live_heads["tether"],
        "qed_head": live_heads["QED"],
        "tether_clean": True,
        "qed_clean": True,
        "live_heads": dict(live_heads),
        "clean": {"tether": True, "QED": True},
        "sessions": session_outputs,
        "baseline_objective": baseline_objective,
        "objective": objective,
        "final_objective": dict(objective),
        "complexity_accounting": complexity_accounting,
        "rescue_historical_count": rescue_historical,
        "utility_breakdown": utility_deficit,
        "computed_evidence": {
            "rescue_historical_count": rescue_historical,
            "utility_breakdown": utility_deficit,
            "evidence_artifacts": evidence_metadata,
        },
        "non_goals": manifest["non_goals"],
        "residual_risks": manifest["residual_risks"],
        "saturation_passes": manifest["saturation_passes"],
        "artifact_hashes": dict(sorted(top_artifact_hashes.items())),
    }


def _markdown_value(value: Any) -> str:
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True)


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = [
        "# Two-Repository Evidence Report",
        "",
        f"- Bounded universe: {report['bounded_universe']}",
        f"- Required model: `{report['required_model']}`",
        f"- Live tether HEAD: `{report['tether_head']}` "
        f"(clean: {str(report['tether_clean']).lower()})",
        f"- Live QED HEAD: `{report['qed_head']}` "
        f"(clean: {str(report['qed_clean']).lower()})",
        f"- Baseline objective: `{_markdown_value(report['baseline_objective'])}`",
        f"- Final objective: `{_markdown_value(report['final_objective'])}`",
        f"- Rescue historical events: {report['rescue_historical_count']}",
        "",
        "## Non-goals",
        "",
    ]
    if report["non_goals"]:
        lines.extend(f"- {_markdown_value(item)}" for item in report["non_goals"])
    else:
        lines.append("- None")
    lines.extend(["", "## Residual risks", ""])
    if report["residual_risks"]:
        lines.extend(
            f"- {_markdown_value(item)}" for item in report["residual_risks"]
        )
    else:
        lines.append("- None")
    lines.extend(["", "## Saturation passes", ""])
    if report["saturation_passes"]:
        lines.extend(
            f"- {_markdown_value(item)}" for item in report["saturation_passes"]
        )
    else:
        lines.append("- None")
    lines.extend(["", "## Sessions", ""])
    for session in report["sessions"]:
        lines.extend([
            f"### {session['repo']} / {session['mission']} "
            f"(`{session['session_id']}`)",
            "",
            f"- Status: `{session['status']}`",
            f"- Required model: `{session['required_model']}`",
            f"- Actual model: `{session['actual_model']}`",
            f"- Review verdict: `{session['review_verdict']}` "
            f"(enabled: {str(session['review']['enabled']).lower()})",
            f"- Changed files: `{_markdown_value(session['changed_files'])}`",
            "- Verification:",
        ])
        if session["verification_results"]:
            for entry in session["verification_results"]:
                lines.append(
                    f"  - passed={str(entry['passed']).lower()} "
                    f"exit_code={entry['exit_code']} "
                    f"command=`{entry['command']}`"
                )
        else:
            lines.append("  - None")
        mutation = session["mutation"]
        if mutation is not None:
            lines.append(
                f"- Mutation: total={mutation['total']} "
                f"killed={mutation['killed']} survived={mutation['survived']} "
                f"skipped={mutation['skipped']} "
                f"kill_rate={mutation['kill_rate']} "
                f"fail_below={mutation['fail_below']}"
            )
        else:
            lines.append("- Mutation: not present")
        lines.append("- Artifacts:")
        for name, artifact in session["artifacts"].items():
            lines.append(
                f"  - {name}: `{artifact['repo']}/{artifact['path']}` "
                f"sha256=`{artifact['sha256']}`"
            )
        lines.append("")
    lines.extend(["## Artifact hashes", ""])
    for path, digest in report["artifact_hashes"].items():
        lines.append(f"- `{path}`: `{digest}`")
    lines.append("")
    return "\n".join(lines)


def _write_outputs(out_json: Path, out_md: Path, json_text: str, md_text: str) -> None:
    targets = [
        (out_json, json_text),
        (out_md, md_text),
    ]
    temp_paths: list[tuple[Path, Path]] = []
    try:
        for target, text in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_name = tempfile.mkstemp(
                dir=str(target.parent),
                prefix=f".{target.name}.",
                suffix=".tmp",
                text=True,
            )
            temp_path = Path(temp_name)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(text)
            temp_paths.append((temp_path, target))
        for temp_path, target in temp_paths:
            os.replace(temp_path, target)
    finally:
        for temp_path, _ in temp_paths:
            try:
                temp_path.unlink()
            except OSError:
                pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate fail-closed two-repository evidence report."
    )
    parser.add_argument("--tether-root", type=Path, required=True)
    parser.add_argument("--qed-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = generate_report(
            args.tether_root, args.qed_root, args.manifest
        )
        json_text = json.dumps(report, indent=2) + "\n"
        md_text = render_markdown(report)
        _write_outputs(args.out_json, args.out_md, json_text, md_text)
    except ReportError as exc:
        print(f"TWO_REPO REPORT FAILED: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001 - fail closed on unexpected errors
        print(f"TWO_REPO REPORT FAILED: unexpected error: {exc}", file=sys.stderr)
        return 1
    print("TWO_REPO REPORT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
