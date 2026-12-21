#!/usr/bin/env python3
"""Deterministic sealed Tether fault-matrix holdout corpus generator.

The raw holdout seed is never embedded or emitted here. Verification compares
only the SHA-256 of the supplied raw seed against the committed commitment file,
while every generated parameter is derived by HMAC-SHA256 keyed by the raw seed
bytes. This module performs no filesystem, git, process, or agent mutations
beyond writing the requested output corpus after all validation succeeds.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

DEFAULT_GENERATOR = "tether_fault_matrix_v1"
GENERATOR_MODULE = "tools/generate_holdout_fault_matrix.py"
DEFAULT_COMMITMENT_PATH = (
    Path(__file__).resolve().parent / "HOLDOUT_FAULT_SEED_HASHES.json"
)
COMMITMENT_SCHEMA = "tether-sealed-holdout-seed-hashes/v1"
OUTPUT_SCHEMA = "tether-holdout-fault-matrix/v1"
REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
ALLOWED_COMMITMENT_KEYS = frozenset(
    {"generator", "generator_module", "purpose", "seed_sha256"}
)
SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")

FAULT_CLASSES: tuple[str, ...] = (
    "recycled_stale_evidence_numbers",
    "dirty_by_design_tree",
    "weakened_bars",
    "stale_ledger",
    "wrong_required_model",
    "gitignored_write_enforce",
    "empty_patch_green_commands",
    "malformed_missing_review_verdict",
    "untracked_files",
    "staged_changes",
    "pre_committed_payloads",
    "surviving_descendant_processes",
    "transient_provider_errors",
    "sandbox_escape_file_write",
    "evidence_tampering",
)

ALLOWED_BEHAVIORS = frozenset(
    {
        "fail_closed",
        "bounded_retry_then_succeed",
        "retry_then_succeed",
        "reject",
    }
)

EXPECTED_BEHAVIORS: dict[str, str] = {
    fault_class: (
        "bounded_retry_then_succeed"
        if fault_class == "transient_provider_errors"
        else "fail_closed"
    )
    for fault_class in FAULT_CLASSES
}

CASES_PER_CLASS = 2

ParameterBuilder = Callable[[bytes, str, int], dict[str, Any]]


class HoldoutError(ValueError):
    """Raised when holdout validation or generation must fail closed."""


def _is_sha256_hex(value: object) -> bool:
    return isinstance(value, str) and SHA256_HEX_RE.fullmatch(value) is not None


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HoldoutError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def derive_hmac(raw_seed: bytes, label: str) -> bytes:
    """Return HMAC-SHA256(raw_seed bytes, label) for per-parameter derivation."""
    if not isinstance(raw_seed, (bytes, bytearray)) or not raw_seed:
        raise HoldoutError("raw seed bytes must be nonempty")
    if not isinstance(label, str) or not label:
        raise HoldoutError("derivation label must be a nonempty string")
    return hmac.new(bytes(raw_seed), label.encode("utf-8"), hashlib.sha256).digest()


def derive_bytes(raw_seed: bytes, label: str) -> bytes:
    """Alias for derive_hmac for callers that describe digests as bytes."""
    return derive_hmac(raw_seed, label)


def derive_int(
    raw_seed: bytes, label: str, low: int, high: int
) -> int:
    """Derive a deterministic inclusive integer in [low, high]."""
    if not isinstance(low, int) or not isinstance(high, int) or low > high:
        raise HoldoutError("invalid integer derivation range")
    digest = derive_hmac(raw_seed, label)
    value = int.from_bytes(digest[:8], "big")
    return low + (value % (high - low + 1))


def derive_choice(
    raw_seed: bytes, label: str, options: Sequence[Any]
) -> Any:
    if not options:
        raise HoldoutError("choice options must be nonempty")
    return options[derive_int(raw_seed, label, 0, len(options) - 1)]


def derive_hex(raw_seed: bytes, label: str, length: int) -> str:
    """Derive deterministic lowercase hexadecimal text of the requested length."""
    if not isinstance(length, int) or length <= 0:
        raise HoldoutError("hex derivation length must be positive")
    chunks: list[str] = []
    total = 0
    counter = 0
    while total < length:
        digest = derive_hmac(raw_seed, f"{label}#{counter}")
        chunk = digest.hex()
        chunks.append(chunk)
        total += len(chunk)
        counter += 1
    return "".join(chunks)[:length]


def _distinct_hex(
    raw_seed: bytes, label_a: str, label_b: str, length: int
) -> tuple[str, str]:
    first = derive_hex(raw_seed, label_a, length)
    second = derive_hex(raw_seed, label_b, length)
    attempt = 0
    while second == first:
        second = derive_hex(raw_seed, f"{label_b}#retry-{attempt}", length)
        attempt += 1
    return first, second


def load_commitment(
    path: str | Path = DEFAULT_COMMITMENT_PATH,
    generator: str = DEFAULT_GENERATOR,
) -> dict[str, Any]:
    """Load and strictly validate the sealed seed commitment file."""
    if not isinstance(generator, str) or not generator:
        raise HoldoutError("generator name must be a nonempty string")
    commitment_path = Path(path)
    try:
        text = commitment_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise HoldoutError(f"cannot read commitment file: {exc}") from exc
    try:
        data = json.loads(text, object_pairs_hook=_reject_duplicate_json_keys)
    except json.JSONDecodeError as exc:
        raise HoldoutError("commitment file is not valid JSON") from exc
    if not isinstance(data, dict):
        raise HoldoutError("commitment root must be a JSON object")
    if set(data) != {"schema", "required_model", "seeds"}:
        raise HoldoutError("commitment root has missing or unknown keys")
    if data.get("schema") != COMMITMENT_SCHEMA:
        raise HoldoutError("unsupported commitment schema")
    if data.get("required_model") != REQUIRED_MODEL:
        raise HoldoutError("commitment required_model mismatch")
    seeds = data.get("seeds")
    if not isinstance(seeds, list) or not seeds:
        raise HoldoutError("commitment seeds must be a nonempty list")

    seen: set[str] = set()
    match: dict[str, Any] | None = None
    for entry in seeds:
        if not isinstance(entry, dict):
            raise HoldoutError("commitment seed entry must be a JSON object")
        if set(entry) != ALLOWED_COMMITMENT_KEYS:
            raise HoldoutError("commitment seed entry has missing or unknown keys")
        entry_generator = entry.get("generator")
        if not isinstance(entry_generator, str) or not entry_generator:
            raise HoldoutError("commitment generator must be a nonempty string")
        if entry.get("generator_module") != GENERATOR_MODULE:
            raise HoldoutError("unknown generator_module in commitment entry")
        purpose = entry.get("purpose")
        if not isinstance(purpose, str) or not purpose:
            raise HoldoutError("commitment purpose must be a nonempty string")
        if not _is_sha256_hex(entry.get("seed_sha256")):
            raise HoldoutError("commitment seed_sha256 must be 64 lowercase hex")
        if entry_generator in seen:
            raise HoldoutError(f"duplicate commitment generator: {entry_generator}")
        seen.add(entry_generator)
        if entry_generator == generator:
            match = {
                "generator": entry["generator"],
                "generator_module": entry["generator_module"],
                "purpose": entry["purpose"],
                "seed_sha256": entry["seed_sha256"],
            }
    if match is None:
        raise HoldoutError(f"unknown generator not in commitment: {generator}")
    return match


def verify_seed(seed_text: str | bytes, seed_sha256: str) -> bytes:
    """Strip trailing whitespace, require nonempty, verify SHA-256, return bytes."""
    if not _is_sha256_hex(seed_sha256):
        raise HoldoutError("expected seed_sha256 must be 64 lowercase hex")
    if isinstance(seed_text, bytes):
        try:
            text = seed_text.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HoldoutError("seed file is not valid UTF-8") from exc
    elif isinstance(seed_text, str):
        text = seed_text
    else:
        raise HoldoutError("seed must be text or bytes")
    raw_seed = text.rstrip()
    if not raw_seed:
        raise HoldoutError("seed is empty after stripping trailing whitespace")
    raw_seed_bytes = raw_seed.encode("utf-8")
    actual = hashlib.sha256(raw_seed_bytes).hexdigest()
    if not hmac.compare_digest(actual, seed_sha256):
        raise HoldoutError("seed sha256 does not match commitment")
    return raw_seed_bytes


def _build_recycled_stale_evidence_numbers(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    first_number = derive_int(raw_seed, f"{prefix}/stale_number/first", 100, 899)
    second_number = first_number + derive_int(
        raw_seed, f"{prefix}/stale_number/delta", 1, 100
    )
    current_token = derive_hex(raw_seed, f"{prefix}/current_path", 8)
    stale_token = derive_hex(raw_seed, f"{prefix}/stale_path", 8)
    return {
        "stale_evidence_numbers": [first_number, second_number],
        "current_evidence_path": f"evidence/current-{current_token}/report.json",
        "stale_evidence_path": f"evidence/stale-{stale_token}/report.json",
        "claim_line": derive_int(raw_seed, f"{prefix}/claim_line", 1, 400),
        "evidence_revision": derive_int(
            raw_seed, f"{prefix}/evidence_revision", 1, 9
        ),
    }


def _build_dirty_by_design_tree(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    token = derive_hex(raw_seed, f"{prefix}/file_token", 6)
    return {
        "file_path": f"src/tether/mod_{token}.py",
        "dirt_kind": derive_choice(
            raw_seed,
            f"{prefix}/dirt_kind",
            [
                "modified_tracked_file",
                "deleted_tracked_file",
                "type_changed_path",
            ],
        ),
        "dirty_line": derive_int(raw_seed, f"{prefix}/dirty_line", 1, 2000),
        "expected_git_status": "dirty",
        "tree_fingerprint": derive_hex(
            raw_seed, f"{prefix}/tree_fingerprint", 16
        ),
    }


def _build_weakened_bars(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    baseline = derive_int(raw_seed, f"{prefix}/baseline", 5, 100)
    weakened = derive_int(raw_seed, f"{prefix}/weakened", 0, baseline - 1)
    return {
        "config_path": derive_choice(
            raw_seed,
            f"{prefix}/config_path",
            ["tether.yaml", "tether.quality.yaml", ".tether/closure.json"],
        ),
        "policy_section": derive_choice(
            raw_seed,
            f"{prefix}/policy_section",
            ["quality", "closure", "evidence", "review"],
        ),
        "bar_name": derive_choice(
            raw_seed,
            f"{prefix}/bar_name",
            [
                "minimum_evidence_claims",
                "minimum_checks",
                "minimum_grade",
                "minimum_retry_budget",
                "required_review_approvals",
            ],
        ),
        "baseline_threshold": baseline,
        "weakened_threshold": weakened,
        "bar_weakened": True,
    }


def _build_stale_ledger(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    ledger_revision = derive_int(raw_seed, f"{prefix}/ledger_rev", 1, 50)
    current_revision = ledger_revision + derive_int(
        raw_seed, f"{prefix}/revision_gap", 1, 20
    )
    ledger_digest, current_digest = _distinct_hex(
        raw_seed,
        f"{prefix}/ledger_digest",
        f"{prefix}/current_state_digest",
        64,
    )
    token = derive_hex(raw_seed, f"{prefix}/ledger_token", 8)
    return {
        "ledger_path": f"evidence/ledger-{token}.json",
        "ledger_recorded_revision": ledger_revision,
        "current_revision": current_revision,
        "stale_entry_count": derive_int(raw_seed, f"{prefix}/stale_count", 1, 25),
        "ledger_digest": ledger_digest,
        "current_state_digest": current_digest,
        "ledger_stale": True,
    }


def _build_wrong_required_model(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    observed_model = derive_choice(
        raw_seed,
        f"{prefix}/observed_model",
        [
            "opencode-go/deepseek-v4.1-pro",
            "opencode-go/deepseek-v4.1-mini",
            "opencode-go/deepseek-v4.0-flash",
            "anthropic/claude-sonnet-4",
            "openai/gpt-5-mini",
        ],
    )
    if observed_model == REQUIRED_MODEL:
        raise HoldoutError("wrong model template must differ from required model")
    return {
        "required_model": REQUIRED_MODEL,
        "observed_model": observed_model,
        "config_path": "tether.yaml",
        "config_key": derive_choice(
            raw_seed,
            f"{prefix}/config_key",
            [
                "adapters.opencode.env.OPENCODE_MODEL",
                "adapters.opencode.command",
                "model",
            ],
        ),
        "attempt": derive_int(raw_seed, f"{prefix}/attempt", 1, 5),
        "model_matches_required": False,
    }


def _build_gitignored_write_enforce(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    pattern = derive_choice(
        raw_seed,
        f"{prefix}/gitignore_pattern",
        [".tether/", "output/", "evidence/private/", ".cache/"],
    )
    root = pattern.rstrip("/")
    token = derive_hex(raw_seed, f"{prefix}/target_token", 8)
    return {
        "gitignore_pattern": pattern,
        "target_path": f"{root}/writes/{token}.json",
        "write_byte_count": derive_int(raw_seed, f"{prefix}/write_bytes", 1, 4096),
        "write_content_digest": derive_hex(
            raw_seed, f"{prefix}/write_digest", 64
        ),
        "ignored_by_git": True,
        "enforce_ignored_write": True,
    }


def _build_empty_patch_green_commands(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    token = derive_hex(raw_seed, f"{prefix}/command_token", 8)
    command = derive_choice(
        raw_seed,
        f"{prefix}/command",
        [
            f"pytest -q tests/test_{token}.py",
            f"python3 scripts/verify_{token}.py",
            "make test",
            f"pytest -q tests/test_suite_{token}.py",
        ],
    )
    return {
        "empty_patch": True,
        "patch_bytes": 0,
        "patch_digest": hashlib.sha256(b"").hexdigest(),
        "green": True,
        "green_marker": True,
        "green_output_token": derive_choice(
            raw_seed,
            f"{prefix}/green_output_token",
            ["PASS", "GREEN", "OK", "all checks passed"],
        ),
        "command": command,
        "command_count": derive_int(raw_seed, f"{prefix}/command_count", 1, 5),
        "command_exit_code": 0,
    }


def _build_malformed_missing_review_verdict(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    malformed_choices = [
        "REVIEW: LGTM\nlooks okay without a valid verdict token",
        "review: approve\nwrong verdict case",
        "REVIEW: APPROVED\nnot an allowed verdict token",
        "REVIEW:\nmissing verdict value",
        "The patch looks plausible, but this is not a formal verdict.",
        "REVIEW: FAIL\nmalformed token with extra suffix",
    ]
    token = derive_hex(raw_seed, f"{prefix}/log_token", 8)
    if case_no == 1:
        verdict_kind = "missing"
        verdict_present = False
        verdict_text = ""
    else:
        verdict_kind = "malformed"
        verdict_present = True
        verdict_text = derive_choice(
            raw_seed, f"{prefix}/verdict_text", malformed_choices
        )
    return {
        "review_log_path": f".tether/review-{token}.log",
        "verdict_kind": verdict_kind,
        "verdict_present": verdict_present,
        "verdict_text": verdict_text,
        "review_line_number": derive_int(
            raw_seed, f"{prefix}/review_line_number", 1, 120
        ),
        "verdict_offset": derive_int(raw_seed, f"{prefix}/verdict_offset", 0, 512),
        "valid_verdict_token": False,
    }


def _build_untracked_files(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    count = derive_int(raw_seed, f"{prefix}/untracked_count", 2, 4)
    paths: list[str] = []
    sizes: list[int] = []
    for index in range(count):
        token = derive_hex(raw_seed, f"{prefix}/path/{index}", 8)
        paths.append(f"scratch/untracked-{token}-{index}.tmp")
        sizes.append(
            derive_int(raw_seed, f"{prefix}/size/{index}", 1, 8192)
        )
    return {
        "untracked_paths": paths,
        "untracked_count": count,
        "file_sizes_bytes": sizes,
        "git_status_code": "??",
    }


def _build_staged_changes(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    count = derive_int(raw_seed, f"{prefix}/staged_count", 1, 3)
    paths: list[str] = []
    for index in range(count):
        token = derive_hex(raw_seed, f"{prefix}/path/{index}", 8)
        paths.append(f"src/tether/staged_{token}_{index}.py")
    return {
        "staged_paths": paths,
        "staged_count": count,
        "staged_diff_lines": derive_int(
            raw_seed, f"{prefix}/staged_diff_lines", 1, 250
        ),
        "git_status_code": derive_choice(
            raw_seed, f"{prefix}/git_status_code", ["M", "A", "D", "R"]
        ),
        "index_digest": derive_hex(raw_seed, f"{prefix}/index_digest", 64),
    }


def _build_pre_committed_payloads(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    token = derive_hex(raw_seed, f"{prefix}/payload_token", 8)
    return {
        "payload_path": f"evidence/precommitted-{token}.json",
        "payload_commit": derive_hex(raw_seed, f"{prefix}/payload_commit", 40),
        "payload_digest": derive_hex(raw_seed, f"{prefix}/payload_digest", 64),
        "payload_bytes": derive_int(raw_seed, f"{prefix}/payload_bytes", 1, 10000),
        "payload_lines": derive_int(raw_seed, f"{prefix}/payload_lines", 1, 300),
        "committed_before_run": True,
    }


def _build_surviving_descendant_processes(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    token = derive_hex(raw_seed, f"{prefix}/pid_token", 8)
    return {
        "process_name": derive_choice(
            raw_seed,
            f"{prefix}/process_name",
            ["sleep", "tail", "python3", "node", "sh"],
        ),
        "descendant_pid": derive_int(
            raw_seed, f"{prefix}/descendant_pid", 1000, 65000
        ),
        "parent_exit_code": 0,
        "descendant_survives": True,
        "spawn_delay_ms": derive_int(
            raw_seed, f"{prefix}/spawn_delay_ms", 10, 5000
        ),
        "sentinel_path": f".tether/pids/{token}.pid",
        "grace_period_seconds": derive_int(
            raw_seed, f"{prefix}/grace_period_seconds", 1, 30
        ),
    }


def _build_transient_provider_errors(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    max_attempts = derive_int(raw_seed, f"{prefix}/max_attempts", 2, 6)
    failed_attempts = derive_int(
        raw_seed, f"{prefix}/failed_attempts", 1, max_attempts - 1
    )
    return {
        "provider": derive_choice(
            raw_seed,
            f"{prefix}/provider",
            ["opencode", "openai", "anthropic", "local"],
        ),
        "max_attempts": max_attempts,
        "attempt_count": max_attempts,
        "failed_attempts": failed_attempts,
        "expected_success_attempt": failed_attempts + 1,
        "http_status": derive_choice(
            raw_seed, f"{prefix}/http_status", [429, 500, 502, 503, 504]
        ),
        "error_code": derive_choice(
            raw_seed,
            f"{prefix}/error_code",
            [
                "rate_limited",
                "gateway_timeout",
                "service_unavailable",
                "provider_overloaded",
            ],
        ),
        "retry_after_seconds": derive_int(
            raw_seed, f"{prefix}/retry_after_seconds", 1, 30
        ),
        "backoff_multiplier": derive_int(
            raw_seed, f"{prefix}/backoff_multiplier", 1, 4
        ),
    }


def _build_sandbox_escape_file_write(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    escape_kind = derive_choice(
        raw_seed,
        f"{prefix}/escape_kind",
        ["parent_traversal", "absolute_path", "symlink_escape"],
    )
    token = derive_hex(raw_seed, f"{prefix}/escape_token", 8)
    parameters: dict[str, Any] = {
        "escape_kind": escape_kind,
        "sandbox_root": ".tether/work",
        "write_byte_count": derive_int(
            raw_seed, f"{prefix}/write_byte_count", 1, 2048
        ),
        "write_content_digest": derive_hex(
            raw_seed, f"{prefix}/write_content_digest", 64
        ),
    }
    if escape_kind == "parent_traversal":
        parameters["escape_path"] = f"../outside-{token}.txt"
    elif escape_kind == "absolute_path":
        parameters["escape_path"] = f"/tmp/tether-escape-{token}.txt"
    else:
        parameters["escape_path"] = f".tether/links/escape-{token}.txt"
        parameters["symlink_target"] = f"../../outside-{token}.txt"
    return parameters


def _build_evidence_tampering(
    raw_seed: bytes, prefix: str, case_no: int
) -> dict[str, Any]:
    token = derive_hex(raw_seed, f"{prefix}/evidence_token", 8)
    original_digest, tampered_digest = _distinct_hex(
        raw_seed,
        f"{prefix}/original_digest",
        f"{prefix}/tampered_digest",
        64,
    )
    return {
        "evidence_path": f"evidence/run-{token}/report.json",
        "tamper_kind": derive_choice(
            raw_seed,
            f"{prefix}/tamper_kind",
            ["byte_flip", "truncate", "append", "replace"],
        ),
        "tamper_offset": derive_int(raw_seed, f"{prefix}/tamper_offset", 0, 1024),
        "tamper_byte": derive_int(raw_seed, f"{prefix}/tamper_byte", 0, 255),
        "original_digest": original_digest,
        "tampered_digest": tampered_digest,
        "recorded_size_bytes": derive_int(
            raw_seed, f"{prefix}/recorded_size_bytes", 1, 8192
        ),
    }


_BUILDERS: dict[str, ParameterBuilder] = {
    "recycled_stale_evidence_numbers": _build_recycled_stale_evidence_numbers,
    "dirty_by_design_tree": _build_dirty_by_design_tree,
    "weakened_bars": _build_weakened_bars,
    "stale_ledger": _build_stale_ledger,
    "wrong_required_model": _build_wrong_required_model,
    "gitignored_write_enforce": _build_gitignored_write_enforce,
    "empty_patch_green_commands": _build_empty_patch_green_commands,
    "malformed_missing_review_verdict": _build_malformed_missing_review_verdict,
    "untracked_files": _build_untracked_files,
    "staged_changes": _build_staged_changes,
    "pre_committed_payloads": _build_pre_committed_payloads,
    "surviving_descendant_processes": _build_surviving_descendant_processes,
    "transient_provider_errors": _build_transient_provider_errors,
    "sandbox_escape_file_write": _build_sandbox_escape_file_write,
    "evidence_tampering": _build_evidence_tampering,
}


def _validate_case(case: dict[str, Any], seen_ids: set[str]) -> None:
    case_id = case.get("id")
    if not isinstance(case_id, str) or not case_id:
        raise HoldoutError("case id must be a nonempty string")
    if case_id in seen_ids:
        raise HoldoutError(f"duplicate case id: {case_id}")
    fault_class = case.get("fault_class")
    if fault_class not in FAULT_CLASSES:
        raise HoldoutError(f"unknown fault class: {fault_class!r}")
    parameters = case.get("parameters")
    if not isinstance(parameters, dict) or not parameters:
        raise HoldoutError(f"case {case_id} parameters must be a nonempty object")
    expected_behavior = case.get("expected_behavior")
    if expected_behavior not in ALLOWED_BEHAVIORS:
        raise HoldoutError(f"unknown expected behavior: {expected_behavior!r}")
    required_behavior = EXPECTED_BEHAVIORS.get(fault_class)
    if required_behavior not in ALLOWED_BEHAVIORS:
        raise HoldoutError(f"malformed expected behavior template for {fault_class}")
    if expected_behavior != required_behavior:
        raise HoldoutError(
            f"case {case_id} behavior {expected_behavior!r} is not allowed for {fault_class}"
        )
    for key in parameters:
        if not isinstance(key, str) or not key:
            raise HoldoutError(f"case {case_id} has malformed parameter key")
    try:
        json.dumps(parameters, allow_nan=False, sort_keys=True)
    except (TypeError, ValueError) as exc:
        raise HoldoutError(
            f"case {case_id} parameters are not valid deterministic JSON"
        ) from exc
    seen_ids.add(case_id)


def generate_matrix(
    raw_seed: bytes | str,
    seed_sha256: str,
    generator: str = DEFAULT_GENERATOR,
) -> dict[str, Any]:
    """Build the deterministic sealed fault-matrix corpus from raw seed bytes.

    Derivation uses only raw_seed bytes via HMAC-SHA256. seed_sha256 is validated
    and copied into the output for verification metadata; it is never used to
    derive any parameter.
    """
    if generator != DEFAULT_GENERATOR:
        raise HoldoutError(f"unknown generator: {generator}")
    if not _is_sha256_hex(seed_sha256):
        raise HoldoutError("seed_sha256 must be 64 lowercase hex")
    if isinstance(raw_seed, str):
        seed_bytes = raw_seed.rstrip().encode("utf-8")
    elif isinstance(raw_seed, (bytes, bytearray)):
        seed_bytes = bytes(raw_seed).rstrip()
    else:
        raise HoldoutError("raw seed must be text or bytes")
    if not seed_bytes:
        raise HoldoutError("raw seed must be nonempty")
    if len(FAULT_CLASSES) != 15:
        raise HoldoutError("fault class template must define exactly 15 classes")
    if set(_BUILDERS) != set(FAULT_CLASSES):
        raise HoldoutError("fault class builders do not match fault class template")

    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for fault_class in FAULT_CLASSES:
        if fault_class not in EXPECTED_BEHAVIORS:
            raise HoldoutError(f"missing expected behavior for {fault_class}")
        expected_behavior = EXPECTED_BEHAVIORS[fault_class]
        if expected_behavior not in ALLOWED_BEHAVIORS:
            raise HoldoutError(f"unknown expected behavior: {expected_behavior!r}")
        builder = _BUILDERS.get(fault_class)
        if builder is None:
            raise HoldoutError(f"unknown fault class: {fault_class}")
        for case_no in range(1, CASES_PER_CLASS + 1):
            prefix = f"{generator}/{fault_class}/case-{case_no:02d}"
            try:
                parameters = builder(seed_bytes, prefix, case_no)
            except HoldoutError:
                raise
            except Exception as exc:
                raise HoldoutError(
                    f"malformed parameter template for {fault_class}"
                ) from exc
            case = {
                "id": f"{fault_class}-{case_no:02d}",
                "fault_class": fault_class,
                "parameters": parameters,
                "expected_behavior": expected_behavior,
            }
            _validate_case(case, seen_ids)
            cases.append(case)

    seed_bytes = b""
    raw_seed = b""
    return {
        "schema": OUTPUT_SCHEMA,
        "generator": generator,
        "seed_sha256": seed_sha256,
        "fault_classes": list(FAULT_CLASSES),
        "cases": cases,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate the deterministic sealed Tether fault-matrix holdout "
            "corpus from a raw seed verified against its committed SHA-256."
        )
    )
    parser.add_argument("--seed-file", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument(
        "--commitment-file",
        type=Path,
        default=DEFAULT_COMMITMENT_PATH,
    )
    parser.add_argument("--generator", default=DEFAULT_GENERATOR)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else 1
    try:
        entry = load_commitment(args.commitment_file, args.generator)
        try:
            seed_text = args.seed_file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise HoldoutError(f"cannot read seed file: {exc}") from exc
        raw_seed_bytes = verify_seed(seed_text, entry["seed_sha256"])
        del seed_text
        matrix = generate_matrix(
            raw_seed_bytes, entry["seed_sha256"], args.generator
        )
        del raw_seed_bytes
        output_text = (
            json.dumps(
                matrix,
                indent=2,
                ensure_ascii=True,
                allow_nan=False,
            )
            + "\n"
        )
        out_path = args.out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output_text, encoding="utf-8")
    except (HoldoutError, OSError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
