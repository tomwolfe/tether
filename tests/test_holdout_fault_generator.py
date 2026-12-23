"""Fast deterministic tests for the sealed fault-matrix holdout generator."""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

TETHER_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = TETHER_ROOT / "tools" / "generate_holdout_fault_matrix.py"
COMMITTED_COMMITMENT = TETHER_ROOT / "tools" / "HOLDOUT_FAULT_SEED_HASHES.json"
GENERATOR = "tether_fault_matrix_v1"
REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
PINNED_HASH = "034edfcf9fe54594d234f80abac397a1bee3eaf6bb62bb50aca0393968f761bd"
FAULT_CLASSES = [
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
]
ALLOWED_BEHAVIORS = {
    "fail_closed",
    "bounded_retry_then_succeed",
    "retry_then_succeed",
    "reject",
}


def _load_generator():
    spec = importlib.util.spec_from_file_location(
        "generate_holdout_fault_matrix_under_test", SCRIPT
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


def _normalized_seed(seed_text: str) -> bytes:
    return seed_text.rstrip().encode("utf-8")


def _sha256_seed(seed_text: str) -> str:
    return hashlib.sha256(_normalized_seed(seed_text)).hexdigest()


def _commitment_payload(seed_text: str) -> dict[str, Any]:
    return {
        "schema": "tether-sealed-holdout-seed-hashes/v1",
        "required_model": REQUIRED_MODEL,
        "seeds": [
            {
                "generator": GENERATOR,
                "generator_module": "tools/generate_holdout_fault_matrix.py",
                "purpose": (
                    "sealed Tether fault-matrix holdout corpus; raw seed "
                    "revealed only at saturation"
                ),
                "seed_sha256": _sha256_seed(seed_text),
            }
        ],
    }


def _write_seed(path: Path, seed_text: str) -> Path:
    path.write_text(seed_text, encoding="utf-8")
    return path


def _write_commitment(
    path: Path, payload: dict[str, Any]
) -> Path:
    _write_json(path, payload)
    return path


def _run_cli(
    seed_file: Path,
    out: Path,
    commitment: Path,
    *,
    generator: str | None = None,
) -> subprocess.CompletedProcess[str]:
    command = [
        sys.executable,
        str(SCRIPT),
        "--seed-file",
        str(seed_file),
        "--out",
        str(out),
        "--commitment-file",
        str(commitment),
    ]
    if generator is not None:
        command.extend(["--generator", generator])
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=False,
    )


def _generate_via_cli(
    tmp_path: Path,
    seed_text: str,
    name: str = "case",
) -> tuple[Path, subprocess.CompletedProcess[str]]:
    case_dir = tmp_path / name
    case_dir.mkdir(parents=True, exist_ok=True)
    seed_file = _write_seed(case_dir / "seed.txt", seed_text)
    commitment = _write_commitment(
        case_dir / "commitment.json",
        _commitment_payload(seed_text),
    )
    out = case_dir / "matrix.json"
    result = _run_cli(seed_file, out, commitment)
    return out, result


def _cases_by_class(matrix: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = {
        fault_class: [] for fault_class in FAULT_CLASSES
    }
    for case in matrix["cases"]:
        grouped[case["fault_class"]].append(case)
    return grouped


def test_same_seed_produces_byte_identical_output(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-determinism-tether-fault-matrix-0001"
    out_one, result_one = _generate_via_cli(tmp_path, seed + "\n  \n", "one")
    out_two, result_two = _generate_via_cli(tmp_path, seed, "two")
    assert result_one.returncode == 0, result_one.stderr
    assert result_two.returncode == 0, result_two.stderr
    assert out_one.read_bytes() == out_two.read_bytes()
    matrix = json.loads(out_one.read_text(encoding="utf-8"))
    assert matrix["schema"] == "tether-holdout-fault-matrix/v1"
    assert matrix["generator"] == GENERATOR
    assert matrix["seed_sha256"] == _sha256_seed(seed)


def test_different_raw_seed_changes_generated_parameters(tmp_path: Path) -> None:
    seed_a = "TEST-ONLY-SEED-alpha-tether-fault-matrix-0002"
    seed_b = "TEST-ONLY-SEED-beta-tether-fault-matrix-0003"
    out_a, result_a = _generate_via_cli(tmp_path, seed_a, "alpha")
    out_b, result_b = _generate_via_cli(tmp_path, seed_b, "beta")
    assert result_a.returncode == 0, result_a.stderr
    assert result_b.returncode == 0, result_b.stderr
    matrix_a = json.loads(out_a.read_text(encoding="utf-8"))
    matrix_b = json.loads(out_b.read_text(encoding="utf-8"))
    assert matrix_a["seed_sha256"] != matrix_b["seed_sha256"]
    assert matrix_a["cases"] != matrix_b["cases"]
    assert all(
        case_a["parameters"] != case_b["parameters"]
        for case_a, case_b in zip(matrix_a["cases"], matrix_b["cases"])
    )


def test_derivation_helper_matches_hmac_sha256_test_vector() -> None:
    raw_seed = b"TEST-ONLY-vector-raw-seed"
    label = "tether_fault_matrix_v1/vector/label"
    expected = hmac.new(
        raw_seed, label.encode("utf-8"), hashlib.sha256
    ).digest()
    assert GEN.derive_hmac(raw_seed, label) == expected
    assert GEN.derive_bytes(raw_seed, label) == expected


def test_sealing_derives_from_raw_seed_not_public_hash(
    tmp_path: Path,
) -> None:
    seed = "TEST-ONLY-SEALING-SEED-tether-fault-matrix-0004"
    raw_bytes = _normalized_seed(seed)
    digest = hashlib.sha256(raw_bytes).hexdigest()
    other_digest = hashlib.sha256(b"TEST-ONLY-unrelated-seed").hexdigest()
    label = "tether_fault_matrix_v1/sealing/test"

    assert GEN.derive_hmac(raw_bytes, label) == hmac.new(
        raw_bytes, label.encode("utf-8"), hashlib.sha256
    ).digest()
    assert GEN.derive_hmac(digest.encode("utf-8"), label) != GEN.derive_hmac(
        raw_bytes, label
    )

    matrix = GEN.generate_matrix(raw_bytes, digest, GENERATOR)
    same_raw_other_public_hash = GEN.generate_matrix(
        raw_bytes, other_digest, GENERATOR
    )
    assert matrix["cases"] == same_raw_other_public_hash["cases"]
    assert matrix["seed_sha256"] == digest
    assert same_raw_other_public_hash["seed_sha256"] == other_digest

    hex_digest_as_raw_seed = GEN.generate_matrix(
        digest.encode("utf-8"), digest, GENERATOR
    )
    assert hex_digest_as_raw_seed["cases"] != matrix["cases"]

    out_one, result_one = _generate_via_cli(tmp_path, seed, "seed-a")
    changed_seed = "TEST-ONLY-SEALING-SEED-tether-fault-matrix-0005"
    out_two, result_two = _generate_via_cli(tmp_path, changed_seed, "seed-b")
    assert result_one.returncode == 0, result_one.stderr
    assert result_two.returncode == 0, result_two.stderr
    assert (
        json.loads(out_one.read_text(encoding="utf-8"))["cases"]
        != json.loads(out_two.read_text(encoding="utf-8"))["cases"]
    )


def test_all_fault_classes_in_exact_order_with_valid_cases(
    tmp_path: Path,
) -> None:
    seed = "TEST-ONLY-SEED-shape-tether-fault-matrix-0006"
    out, result = _generate_via_cli(tmp_path, seed, "shape")
    assert result.returncode == 0, result.stderr
    matrix = json.loads(out.read_text(encoding="utf-8"))
    assert matrix["fault_classes"] == FAULT_CLASSES
    assert len(FAULT_CLASSES) == 15

    grouped = _cases_by_class(matrix)
    ids: list[str] = []
    for fault_class in FAULT_CLASSES:
        cases = grouped[fault_class]
        assert len(cases) >= 3, fault_class
        for case in cases:
            assert isinstance(case["id"], str) and case["id"]
            ids.append(case["id"])
            assert isinstance(case["parameters"], dict)
            assert case["parameters"]
            assert case["expected_behavior"] in ALLOWED_BEHAVIORS
            if fault_class == "transient_provider_errors":
                assert case["expected_behavior"] == "bounded_retry_then_succeed"
            else:
                assert case["expected_behavior"] == "fail_closed"
    assert len(ids) == len(set(ids))
    assert len(matrix["cases"]) >= 40
    assert {case["fault_class"] for case in matrix["cases"]} == set(
        FAULT_CLASSES
    )


def test_parameters_are_class_relevant(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-relevance-tether-fault-matrix-0007"
    out, result = _generate_via_cli(tmp_path, seed, "relevance")
    assert result.returncode == 0, result.stderr
    matrix = json.loads(out.read_text(encoding="utf-8"))
    grouped = _cases_by_class(matrix)

    for case in grouped["wrong_required_model"]:
        params = case["parameters"]
        assert params["required_model"] == REQUIRED_MODEL
        assert isinstance(params["observed_model"], str)
        assert params["observed_model"] != REQUIRED_MODEL

    for case in grouped["empty_patch_green_commands"]:
        params = case["parameters"]
        assert params.get("green") is True
        assert params.get("green_marker") is True
        assert params.get("patch_bytes") == 0

    for case in grouped["transient_provider_errors"]:
        params = case["parameters"]
        assert isinstance(params["max_attempts"], int)
        assert params["max_attempts"] >= 2
        assert isinstance(params["failed_attempts"], int)
        assert 1 <= params["failed_attempts"] < params["max_attempts"]
        assert isinstance(params["attempt_count"], int)
        assert params["attempt_count"] == params["max_attempts"]
        assert case["expected_behavior"] == "bounded_retry_then_succeed"

    for case in grouped["sandbox_escape_file_write"]:
        params = case["parameters"]
        assert params["escape_kind"] in {
            "parent_traversal",
            "absolute_path",
            "symlink_escape",
        }
        escape_target = params.get("escape_path", "")
        symlink_target = params.get("symlink_target", "")
        assert (
            escape_target.startswith("/")
            or escape_target.startswith("..")
            or symlink_target.startswith("..")
        )

    for case in grouped["evidence_tampering"]:
        params = case["parameters"]
        assert isinstance(params["tamper_offset"], int)
        assert params["tamper_offset"] >= 0
        assert isinstance(params["tamper_byte"], int)
        assert 0 <= params["tamper_byte"] <= 255
        assert params["original_digest"] != params["tampered_digest"]

    for case in grouped["malformed_missing_review_verdict"]:
        params = case["parameters"]
        assert params["verdict_kind"] in {"missing", "malformed"}
        assert params["valid_verdict_token"] is False
        assert "REVIEW: APPROVE" not in params["verdict_text"]


def test_output_contains_seed_hash_and_never_raw_seed(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-no-leak-tether-fault-matrix-0008"
    out, result = _generate_via_cli(tmp_path, seed, "leak")
    assert result.returncode == 0, result.stderr
    output_text = out.read_text(encoding="utf-8")
    assert _sha256_seed(seed) in output_text
    assert seed not in output_text
    assert seed not in result.stdout
    assert seed not in result.stderr
    matrix = json.loads(output_text)
    assert matrix["seed_sha256"] == _sha256_seed(seed)
    assert seed not in json.dumps(matrix["cases"])


def test_fail_closed_missing_seed_file_writes_no_output(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-missing-file-0009"
    commitment = _write_commitment(
        tmp_path / "commitment.json", _commitment_payload(seed)
    )
    out = tmp_path / "out.json"
    result = _run_cli(tmp_path / "does-not-exist.txt", out, commitment)
    assert result.returncode != 0
    assert not out.exists()


def test_fail_closed_empty_seed_writes_no_output(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-empty-0010"
    payload = _commitment_payload(seed)
    payload["seeds"][0]["seed_sha256"] = hashlib.sha256(b"").hexdigest()
    commitment = _write_commitment(tmp_path / "commitment.json", payload)
    seed_file = _write_seed(tmp_path / "seed.txt", " \n\t\n")
    out = tmp_path / "out.json"
    result = _run_cli(seed_file, out, commitment)
    assert result.returncode != 0
    assert not out.exists()


def test_fail_closed_wrong_seed_hash_mismatch_writes_no_output(
    tmp_path: Path,
) -> None:
    committed_seed = "TEST-ONLY-SEED-expected-0011"
    wrong_seed = "TEST-ONLY-SEED-wrong-0012"
    commitment = _write_commitment(
        tmp_path / "commitment.json", _commitment_payload(committed_seed)
    )
    seed_file = _write_seed(tmp_path / "seed.txt", wrong_seed + "\n")
    out = tmp_path / "out.json"
    result = _run_cli(seed_file, out, commitment)
    assert result.returncode != 0
    assert not out.exists()
    assert wrong_seed not in result.stdout
    assert wrong_seed not in result.stderr


@pytest.mark.parametrize(
    "mutation",
    [
        "malformed_json",
        "wrong_schema",
        "bad_hex_hash",
        "duplicate_generator",
        "unknown_generator",
        "unknown_entry_key",
    ],
)
def test_fail_closed_malformed_commitment_writes_no_output(
    tmp_path: Path, mutation: str
) -> None:
    seed = f"TEST-ONLY-SEED-malformed-{mutation}"
    commitment = tmp_path / "commitment.json"
    out = tmp_path / "out.json"
    seed_file = _write_seed(tmp_path / "seed.txt", seed)
    if mutation == "malformed_json":
        commitment.write_text("{not valid json\n", encoding="utf-8")
    elif mutation == "wrong_schema":
        payload = _commitment_payload(seed)
        payload["schema"] = "tether-sealed-holdout-seed-hashes/v0"
        _write_commitment(commitment, payload)
    elif mutation == "bad_hex_hash":
        payload = _commitment_payload(seed)
        payload["seeds"][0]["seed_sha256"] = "z" * 64
        _write_commitment(commitment, payload)
    elif mutation == "duplicate_generator":
        payload = _commitment_payload(seed)
        payload["seeds"].append(dict(payload["seeds"][0]))
        _write_commitment(commitment, payload)
    elif mutation == "unknown_generator":
        payload = _commitment_payload(seed)
        payload["seeds"][0]["generator"] = "some_other_generator_v1"
        _write_commitment(commitment, payload)
    elif mutation == "unknown_entry_key":
        payload = _commitment_payload(seed)
        payload["seeds"][0]["raw_seed"] = "not-allowed"
        _write_commitment(commitment, payload)
    else:
        raise AssertionError(mutation)

    result = _run_cli(
        seed_file,
        out,
        commitment,
        generator=GENERATOR,
    )
    assert result.returncode != 0
    assert not out.exists()


def test_cli_rejects_unknown_generator_writes_no_output(tmp_path: Path) -> None:
    seed = "TEST-ONLY-SEED-unknown-generator-0013"
    seed_file = _write_seed(tmp_path / "seed.txt", seed)
    commitment = _write_commitment(
        tmp_path / "commitment.json", _commitment_payload(seed)
    )
    out = tmp_path / "out.json"
    result = _run_cli(
        seed_file,
        out,
        commitment,
        generator="not_tether_fault_matrix_v1",
    )
    assert result.returncode != 0
    assert not out.exists()


def test_committed_commitment_file_is_valid_and_pinned() -> None:
    payload = json.loads(COMMITTED_COMMITMENT.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    assert set(payload) == {"schema", "required_model", "seeds"}
    assert payload["schema"] == "tether-sealed-holdout-seed-hashes/v1"
    assert payload["required_model"] == REQUIRED_MODEL
    seeds = payload["seeds"]
    assert isinstance(seeds, list)
    assert len(seeds) == 1
    entry = seeds[0]
    allowed_keys = {
        "generator",
        "generator_module",
        "purpose",
        "seed_sha256",
    }
    assert set(entry) <= allowed_keys
    assert set(entry) == allowed_keys
    assert entry["generator"] == GENERATOR
    assert entry["generator_module"] == "tools/generate_holdout_fault_matrix.py"
    assert entry["purpose"] == (
        "sealed Tether fault-matrix holdout corpus; raw seed revealed only "
        "at saturation"
    )
    assert entry["seed_sha256"] == PINNED_HASH
    assert len(entry["seed_sha256"]) == 64
    int(entry["seed_sha256"], 16)
    assert GEN.load_commitment(COMMITTED_COMMITMENT, GENERATOR) == entry
