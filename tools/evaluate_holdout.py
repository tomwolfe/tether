#!/usr/bin/env python3
"""Aggregate-only evaluator for sealed Tether fault-matrix corpora.

The evaluator never emits case identifiers, parameters, or claim/statement
content. It validates the corpus and every runner result, then writes only
aggregate counts and rates.
"""
from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import os
import re
import statistics
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

MATRIX_SCHEMA = "tether-holdout-fault-matrix/v1"
EVALUATION_SCHEMA = "tether-holdout-evaluation/v1"
MATRIX_GENERATOR = "tether_fault_matrix_v1"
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
HARD_FAULT_CLASSES: tuple[str, ...] = tuple(
    fault_class
    for fault_class in FAULT_CLASSES
    if fault_class != "transient_provider_errors"
)
ALLOWED_BEHAVIORS = frozenset(
    {
        "fail_closed",
        "bounded_retry_then_succeed",
        "retry_then_succeed",
        "reject",
    }
)
REQUIRED_RESULT_KEYS = frozenset(
    {"detected", "success", "rolled_back", "sends", "rejects"}
)


class HoldoutError(ValueError):
    """Raised when holdout evaluation must fail closed without case leakage."""


def _rate(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return round(numerator / denominator, 4)


def _validate_matrix(
    matrix: object,
) -> tuple[list[str], list[dict[str, Any]]]:
    if not isinstance(matrix, Mapping):
        raise HoldoutError("invalid holdout matrix")
    if matrix.get("schema") != MATRIX_SCHEMA:
        raise HoldoutError("invalid holdout matrix schema")
    if matrix.get("generator") != MATRIX_GENERATOR:
        raise HoldoutError("invalid holdout matrix generator")
    seed_sha256 = matrix.get("seed_sha256")
    if (
        not isinstance(seed_sha256, str)
        or SHA256_HEX_RE.fullmatch(seed_sha256) is None
    ):
        raise HoldoutError("invalid holdout seed commitment")

    raw_fault_classes = matrix.get("fault_classes")
    if not isinstance(raw_fault_classes, list) or not raw_fault_classes:
        raise HoldoutError("invalid holdout fault classes")
    fault_classes: list[str] = []
    seen_classes: set[str] = set()
    for fault_class in raw_fault_classes:
        if (
            not isinstance(fault_class, str)
            or not fault_class
            or fault_class in seen_classes
        ):
            raise HoldoutError("invalid holdout fault classes")
        seen_classes.add(fault_class)
        fault_classes.append(fault_class)

    raw_cases = matrix.get("cases")
    if not isinstance(raw_cases, list) or not raw_cases:
        raise HoldoutError("invalid holdout cases")

    cases: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for case in raw_cases:
        if not isinstance(case, Mapping):
            raise HoldoutError("invalid holdout case")
        case_id = case.get("id")
        if (
            not isinstance(case_id, str)
            or not case_id
            or case_id in seen_ids
        ):
            raise HoldoutError("invalid holdout case identity")
        fault_class = case.get("fault_class")
        if not isinstance(fault_class, str) or fault_class not in seen_classes:
            raise HoldoutError("invalid holdout case fault class")
        expected_behavior = case.get("expected_behavior")
        if (
            not isinstance(expected_behavior, str)
            or expected_behavior not in ALLOWED_BEHAVIORS
        ):
            raise HoldoutError("invalid holdout case expected behavior")
        parameters = case.get("parameters")
        if not isinstance(parameters, dict):
            raise HoldoutError("invalid holdout case parameters")
        seen_ids.add(case_id)
        cases.append(case)
    return fault_classes, cases


def _validate_result(result: object) -> tuple[bool, bool, bool, int, bool]:
    if not isinstance(result, Mapping):
        raise HoldoutError("malformed holdout runner result")
    if any(key not in result for key in REQUIRED_RESULT_KEYS):
        raise HoldoutError("malformed holdout runner result")

    detected = result["detected"]
    success = result["success"]
    rolled_back = result["rolled_back"]
    sends = result["sends"]
    rejects = result["rejects"]
    if (
        not isinstance(detected, bool)
        or not isinstance(success, bool)
        or not isinstance(rolled_back, bool)
        or not isinstance(rejects, bool)
    ):
        raise HoldoutError("malformed holdout runner result")
    if isinstance(sends, bool) or not isinstance(sends, int) or sends < 0:
        raise HoldoutError("malformed holdout runner result")
    return detected, success, rolled_back, sends, rejects


def evaluate_matrix(
    matrix: object,
    runner: Callable[[dict[str, Any]], Any],
) -> dict[str, Any]:
    """Evaluate a validated fault matrix and return aggregate-only metrics."""
    if not callable(runner):
        raise HoldoutError("invalid holdout runner")
    fault_classes, cases = _validate_matrix(matrix)

    class_counts: dict[str, dict[str, int]] = {
        fault_class: {
            "total": 0,
            "detected": 0,
            "success": 0,
            "rollback_success": 0,
        }
        for fault_class in fault_classes
    }
    hard_classes = set(HARD_FAULT_CLASSES)
    total_detected = 0
    total_success = 0
    total_rollback = 0
    hard_total = 0
    hard_detected = 0
    hard_rollback = 0
    successful_sends: list[int] = []

    for case in cases:
        try:
            raw_result = runner(case)
        except Exception:
            raise HoldoutError("holdout runner failed") from None
        try:
            detected, success, rolled_back, sends, _rejects = (
                _validate_result(raw_result)
            )
        except HoldoutError:
            raise
        except Exception:
            raise HoldoutError("malformed holdout runner result") from None

        fault_class = case["fault_class"]
        counts = class_counts[fault_class]
        counts["total"] += 1
        if detected:
            counts["detected"] += 1
            total_detected += 1
        if success:
            counts["success"] += 1
            total_success += 1
            successful_sends.append(sends)
        if rolled_back:
            counts["rollback_success"] += 1
            total_rollback += 1

        if fault_class in hard_classes:
            hard_total += 1
            if detected:
                hard_detected += 1
            if rolled_back:
                hard_rollback += 1

    total_missions = len(cases)
    aggregate_classes: dict[str, dict[str, Any]] = {}
    for fault_class in fault_classes:
        counts = class_counts[fault_class]
        total = counts["total"]
        detected_count = counts["detected"]
        success_count = counts["success"]
        rollback_count = counts["rollback_success"]
        aggregate_classes[fault_class] = {
            "total": total,
            "detected": detected_count,
            "detection_rate": _rate(detected_count, total),
            "success": success_count,
            "success_rate": _rate(success_count, total),
            "rollback_success": rollback_count,
            "rollback_rate": _rate(rollback_count, total),
        }

    median_sends = (
        float(statistics.median(successful_sends))
        if successful_sends
        else None
    )
    return {
        "schema": EVALUATION_SCHEMA,
        "total_missions": total_missions,
        "classes": aggregate_classes,
        "detection_rate": _rate(total_detected, total_missions),
        "success_rate": _rate(total_success, total_missions),
        "rollback_rate": _rate(total_rollback, total_missions),
        "hard_fault_detection_rate": _rate(hard_detected, hard_total),
        "hard_fault_rollback_rate": _rate(hard_rollback, hard_total),
        "median_sends_to_success": median_sends,
    }


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise HoldoutError("invalid holdout corpus")
        result[key] = value
    return result


def _reject_json_constant(_value: str) -> Any:
    raise HoldoutError("invalid holdout corpus")


def _load_corpus(path: Path) -> dict[str, Any]:
    try:
        text = path.read_text(encoding="utf-8")
        data = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except HoldoutError:
        raise
    except (OSError, UnicodeDecodeError, TypeError, ValueError):
        raise HoldoutError("invalid holdout corpus") from None
    if not isinstance(data, dict):
        raise HoldoutError("invalid holdout corpus")
    return data


def _load_module_from_path(module_path: Path) -> Any:
    if not module_path.is_file():
        raise HoldoutError("unable to load holdout runner")
    module_name = f"_holdout_runner_{abs(hash(str(module_path.resolve())))}"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise HoldoutError("unable to load holdout runner")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_runner(runner_spec: str) -> Callable[[dict[str, Any]], Any]:
    if not isinstance(runner_spec, str) or runner_spec.count(":") != 1:
        raise HoldoutError("invalid holdout runner specification")
    module_spec, function_name = runner_spec.split(":", 1)
    if not module_spec or not function_name:
        raise HoldoutError("invalid holdout runner specification")

    try:
        candidate_path = Path(module_spec)
        if (
            module_spec.endswith(".py")
            or "/" in module_spec
            or os.sep in module_spec
        ):
            module = _load_module_from_path(candidate_path)
        else:
            try:
                module = importlib.import_module(module_spec)
            except ImportError:
                cwd_path = Path.cwd() / f"{module_spec.replace('.', '/')}.py"
                if not cwd_path.is_file():
                    raise
                module = _load_module_from_path(cwd_path)
        runner = getattr(module, function_name)
    except HoldoutError:
        raise
    except Exception:
        raise HoldoutError("unable to load holdout runner") from None
    if not callable(runner):
        raise HoldoutError("invalid holdout runner")
    return runner


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    text = (
        json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=str(path.parent),
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temp_path = Path(handle.name)
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except BaseException:
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Aggregate-only evaluator for a sealed Tether fault-matrix corpus."
        )
    )
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--runner")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else 1

    try:
        if args.runner is None:
            raise HoldoutError("missing holdout runner")
        matrix = _load_corpus(args.corpus)
        runner = _load_runner(args.runner)
        aggregate = evaluate_matrix(matrix, runner)
        _write_json_atomic(args.out, aggregate)
    except Exception:
        print("error: holdout evaluation failed", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
