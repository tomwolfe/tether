"""Verification engine: runs only explicitly declared commands, safely."""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import os
import random
import re
import shlex
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Dict, List, Mapping, Optional, Sequence

from pydantic import BaseModel

from tether.models import (
    ArtifactResult,
    AssertionResult,
    AssertionSpec,
    MutantStatus,
    MutationSpec,
    MutationSummary,
    MutantResult,
    ProbeSpec,
    VerificationResult,
)


class ProbeResult(BaseModel):
    """Outcome of one behavioral probe against the target project.

    ``passed`` reflects the probe's OUTPUT criteria (contains/matches over the
    combined stdout+stderr); ``exit_code`` is recorded for evidence but is NOT
    itself the pass criterion.
    """
    command: str
    passed: bool = False
    exit_code: Optional[int] = None
    matched: bool = False
    detail: str = ""


def run_verification(
    commands: list[str],
    project_dir: Path,
    timeout_seconds: int = 600,
    dry_run: bool = False,
) -> list[VerificationResult]:
    results: list[VerificationResult] = []
    for command in commands:
        if dry_run:
            results.append(VerificationResult(command=command, skipped_dry_run=True, passed=True))
            continue
        results.append(_run_one(command, project_dir, timeout_seconds))
    return results


def _run_one(command: str, project_dir: Path, timeout_seconds: int) -> VerificationResult:
    try:
        argv = shlex.split(command)
    except ValueError as e:
        return VerificationResult(command=command, stderr=f"failed to parse command: {e}")
    if not argv:
        return VerificationResult(command=command, stderr="empty command")
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            cwd=str(project_dir),
            shell=False,
        )
    except FileNotFoundError:
        return VerificationResult(command=command, stderr=f"binary not found: {argv[0]}")
    except subprocess.TimeoutExpired:
        return VerificationResult(command=command, timed_out=True,
                                  stderr=f"timed out after {timeout_seconds}s")
    except OSError as e:
        return VerificationResult(command=command, stderr=f"failed to execute: {e}")
    return VerificationResult(
        command=command,
        exit_code=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        passed=proc.returncode == 0,
    )


REPAIR_OUTPUT_BUDGET = 8192


def _project_files(project_dir: Path) -> list[str]:
    """Existing files under project_dir as sorted relative POSIX paths.

    Tether's own bookkeeping directory (.tether/) is excluded so audit
    artifacts can never satisfy a mission deliverable.
    """
    files: list[str] = []
    for root, dirnames, filenames in os.walk(project_dir):
        rel_root = os.path.relpath(root, project_dir)
        if rel_root == ".":
            # Prune before descending; os.walk does not follow symlinked
            # directories by default.
            dirnames[:] = [d for d in dirnames if d != ".tether"]
        for name in filenames:
            rel = name if rel_root == "." else f"{rel_root}{os.sep}{name}"
            files.append(Path(rel).as_posix())
    return sorted(files)


def check_artifacts(patterns: list[str], project_dir: Path) -> list[ArtifactResult]:
    """Match each artifact pattern against existing files in the target project.

    Patterns use fnmatch semantics relative to project_dir (same globs as the
    write sandbox); every pattern must match at least one existing file.
    """
    files = _project_files(project_dir)
    results: list[ArtifactResult] = []
    for pattern in patterns:
        matched = [f for f in files if fnmatch.fnmatch(f, pattern)]
        results.append(ArtifactResult(
            pattern=pattern,
            matched_files=matched,
            passed=bool(matched),
        ))
    return results


def summarize_artifacts(results: list[ArtifactResult]) -> tuple[bool, str]:
    """Return (all_matched, reason naming every unmatched pattern)."""
    unmatched = [r.pattern for r in results if not r.passed]
    if not unmatched:
        return True, ""
    return False, "missing required artifacts: " + ", ".join(unmatched)


def check_assertions(
    assertions: list[AssertionSpec],
    project_dir: Path,
) -> list[AssertionResult]:
    """Structural content checks over files in the target project.

    Each assertion glob-matches its ``path`` pattern against existing files
    (excluding .tether/, same walk as artifacts), then filters the matches
    by ``contains`` (literal substring) and/or ``matches`` (re.search) on
    file content read as UTF-8 with errors='replace'. An assertion passes
    when at least ``min_occurrences`` files satisfy all conditions.
    """
    files = _project_files(project_dir)
    results: list[AssertionResult] = []
    for assertion in assertions:
        candidates = [f for f in files if fnmatch.fnmatch(f, assertion.path)]
        matched: list[str] = []
        first_error = ""
        for relpath in candidates:
            try:
                text = (project_dir / relpath).read_text(
                    encoding="utf-8", errors="replace")
            except OSError as e:
                if not first_error:
                    first_error = f"{relpath}: unreadable ({e})"
                continue
            if assertion.contains is not None \
                    and assertion.contains not in text:
                continue
            if assertion.matches is not None \
                    and re.search(assertion.matches, text) is None:
                continue
            matched.append(relpath)
        enough = len(matched) >= assertion.min_occurrences
        detail = ""
        if not enough:
            if not candidates:
                detail = f"no files match {assertion.path}"
                if first_error:
                    detail += f"; {first_error}"
            else:
                detail = (
                    f"{len(matched)} of {len(candidates)} matching file(s) "
                    f"satisfied the assertion; min_occurrences is "
                    f"{assertion.min_occurrences}")
                if first_error:
                    detail += f"; {first_error}"
        results.append(AssertionResult(
            path=assertion.path,
            matched_files=matched,
            passed=enough,
            detail=detail,
        ))
    return results


def summarize_assertions(results: list[AssertionResult]) -> tuple[bool, str]:
    """Return (all_passed, reason naming every failing assertion)."""
    failed = [r for r in results if not r.passed]
    if not failed:
        return True, ""
    parts = []
    for r in failed:
        parts.append(f"{r.path}: {r.detail}" if r.detail else r.path)
    return False, "verification assertions failed: " + "; ".join(parts)


def run_probes(
    probes: list[ProbeSpec],
    project_dir: Path,
    timeout_seconds: int = 600,
    dry_run: bool = False,
) -> list[ProbeResult]:
    """Run behavioral probes and assert on their OUTPUT, not their exit code.

    Each probe's command runs via subprocess with shell=False, in the target
    project directory, with a timeout, capturing stdout+stderr. A probe PASSES
    when the combined output satisfies ALL of its ``contains``/``matches``
    criteria; the exit code is recorded but never decides the outcome. A
    timeout, missing binary, or unparseable command fails the probe with a
    clear detail. With ``dry_run`` set, no probe executes; each records
    ``passed=True`` with a "skipped (dry-run)" detail instead.
    """
    results: list[ProbeResult] = []
    for probe in probes:
        if dry_run:
            results.append(ProbeResult(command=probe.command,
                                       detail="skipped (dry-run)",
                                       passed=True))
            continue
        results.append(_run_probe(probe, project_dir, timeout_seconds))
    return results


def _run_probe(probe: ProbeSpec, project_dir: Path,
               timeout_seconds: int) -> ProbeResult:
    try:
        argv = shlex.split(probe.command)
    except ValueError as e:
        return ProbeResult(command=probe.command,
                           detail=f"failed to parse command: {e}")
    if not argv:
        return ProbeResult(command=probe.command, detail="empty command")
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            cwd=str(project_dir),
            shell=False,
        )
    except FileNotFoundError:
        return ProbeResult(command=probe.command,
                           detail=f"binary not found: {argv[0]}")
    except subprocess.TimeoutExpired:
        return ProbeResult(command=probe.command,
                           detail=f"timed out after {timeout_seconds}s")
    except OSError as e:
        return ProbeResult(command=probe.command,
                           detail=f"failed to execute: {e}")
    output = f"{proc.stdout}{proc.stderr}"
    ok = True
    if probe.contains is not None and probe.contains not in output:
        ok = False
    if probe.matches is not None and re.search(probe.matches, output) is None:
        ok = False
    detail = ""
    if not ok:
        missing = []
        if probe.contains is not None and probe.contains not in output:
            missing.append(f"output does not contain {probe.contains!r}")
        if probe.matches is not None \
                and re.search(probe.matches, output) is None:
            missing.append(f"output does not match {probe.matches!r}")
        detail = "; ".join(missing)
    return ProbeResult(
        command=probe.command,
        passed=ok,
        exit_code=proc.returncode,
        matched=ok,
        detail=detail,
    )


def summarize_probes(results: list[ProbeResult]) -> tuple[bool, str]:
    """Return (all_passed, reason naming every failing probe)."""
    failed = [r for r in results if not r.passed]
    if not failed:
        return True, ""
    parts = []
    for r in failed:
        parts.append(f"{r.command}: {r.detail}" if r.detail else r.command)
    return False, "verification probes failed: " + "; ".join(parts)


def clip_output(text: str, budget: int = REPAIR_OUTPUT_BUDGET) -> str:
    """Clip text to ~budget chars, keeping head and tail with a marker."""
    if len(text) <= budget:
        return text
    half = budget // 2
    return (
        text[:half]
        + f"\n... [truncated {len(text) - budget} characters; full output in audit] ...\n"
        + text[-half:]
    )


def summarize(results: list[VerificationResult]) -> tuple[bool, str]:
    """Return (all_passed, combined failing output for recovery prompts).

    The combined output is clipped to a bounded budget so repair prompts stay
    small; full output remains available in the audit records.
    """
    failures = [r for r in results if not r.passed]
    if not failures:
        return True, ""
    per_command = max(REPAIR_OUTPUT_BUDGET // len(failures), 512)
    parts = []
    for r in failures:
        reason = "timed out" if r.timed_out else f"exit code {r.exit_code}"
        body = clip_output(f"{r.stdout}\n{r.stderr}".strip(), per_command)
        parts.append(f"--- COMMAND: {r.command} ({reason}) ---\n{body}")
    return False, "\n\n".join(parts)


# Coarse failure classes used to tailor recovery prompts (dogfood-14).
COMPILE_ERROR_PATTERNS: tuple[str, ...] = (
    "error:", "SyntaxError", "TypeError", "ImportError",
    "cannot find", "No such file",
)
TEST_FAILURE_PATTERNS: tuple[str, ...] = (
    "FAILED", "assert", "AssertionError", "test_",
)


def classify_failure(results: list[VerificationResult]) -> str:
    """Classify a failed verification attempt into one coarse class.

    Pure helper over the results (no I/O). Precedence per spec:
    timeout > missing_binary > compile_error > test_failure > unknown.
    Returns "compile_error", "test_failure", "timeout", "missing_binary",
    or "unknown".
    """
    if any(r.timed_out for r in results):
        return "timeout"
    if any("not found" in r.stderr for r in results):
        return "missing_binary"
    failing = [r for r in results
               if r.exit_code is not None and r.exit_code != 0]
    if any(any(p in r.stderr for p in COMPILE_ERROR_PATTERNS)
           for r in failing):
        return "compile_error"
    if any(any(p in r.stdout or p in r.stderr for p in TEST_FAILURE_PATTERNS)
           for r in failing):
        return "test_failure"
    return "unknown"


# --------------------------------------------------------------------------
# Mutation testing (dogfood-22): a meta-verification layer that measures
# whether the declared checks would CATCH an incorrect change. Pure stdlib
# `ast` mutant generation plus suite re-execution over each mutant.
# --------------------------------------------------------------------------

MUTATION_OPERATORS: tuple[str, ...] = (
    "negate_compare",   # == <-> !=,  < <-> >=,  <= <-> >
    "flip_bool",        # True <-> False,  `not x` <-> x
    "arithmetic",       # + <-> -,  * <-> /
    "break_return",     # `return expr` -> `return None`
    "constant_perturbation",  # numeric int/float constant +/- 1
    "boundary_shift",   # < <-> <=,  > <-> >=
    "swap_operands",    # swap left/right arithmetic binary operands
    "statement_deletion",  # delete a simple statement from a body
    "string_literal",   # nonempty -> "", empty -> "mutated"
    "slice_index",      # x[a:b] -> x[a] (or x[0])
    "exception_handler",  # handler body -> pass
)

# Bounded per-mutant failure detail recorded in mutation.json / the report.
_MUTATION_DETAIL_BUDGET = 500

_COMPARE_SWAPS: dict[type, type] = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.GtE,
    ast.GtE: ast.Lt,
    ast.LtE: ast.Gt,
    ast.Gt: ast.LtE,
}

_BOUNDARY_SWAPS: dict[type, type] = {
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
}

_ARITHMETIC_SWAPS: dict[type, type] = {
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.Mult: ast.Div,
    ast.Div: ast.Mult,
}

_SWAP_OPERAND_OPS = (
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
)

_STATEMENT_DELETION_TYPES = (
    ast.Expr, ast.Assign, ast.AnnAssign, ast.AugAssign,
)


class Mutant(BaseModel):
    """One candidate mutation of a source file (dogfood-22)."""
    operator: str
    site: str      # "<line>:<col>" of the mutated node in the original
    source: str    # full mutated source text (syntactically valid Python)


def _child_slots(node: ast.AST):
    """Deterministic (field, list-index-or-None, child) triples of a node."""
    for field, value in ast.iter_fields(node):
        if isinstance(value, ast.AST):
            yield field, None, value
        elif isinstance(value, list):
            for idx, item in enumerate(value):
                if isinstance(item, ast.AST):
                    yield field, idx, item


def _site_id(node: ast.AST) -> str:
    return f"{getattr(node, 'lineno', 0)}:{getattr(node, 'col_offset', 0)}"


# A site path is the chain of (field, index) steps from the tree root to the
# mutated node; re-parsing identical source reproduces identical paths.
_SitePath = tuple[tuple[str, Optional[int]], ...]


def _node_at(tree: ast.AST, path: _SitePath) -> ast.AST:
    node = tree
    for field, idx in path:
        value = getattr(node, field)
        node = value[idx] if idx is not None else value
    return node


def _is_numeric_constant(node: ast.AST) -> bool:
    """True for non-bool int/float ``ast.Constant`` nodes."""
    if not isinstance(node, ast.Constant):
        return False
    value = node.value
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, float))


def _collect_sites(tree: ast.AST, operators: set[str]) -> \
        list[tuple[str, _SitePath, str]]:
    """One mutant site per (operator, node), in DFS then operator order.

    A single node may match multiple operators (e.g. a Compare is eligible
    for both negate_compare and boundary_shift); each pairing gets its own
    site. Paths address the exact node so a fresh parse can apply each
    mutation independently.
    """
    sites: list[tuple[str, _SitePath, str]] = []

    def visit(node: ast.AST, path: _SitePath) -> None:
        if "negate_compare" in operators \
                and isinstance(node, ast.Compare) \
                and len(node.ops) == 1 \
                and type(node.ops[0]) in _COMPARE_SWAPS:
            sites.append(("negate_compare", path, _site_id(node)))
        if "flip_bool" in operators \
                and isinstance(node, ast.Constant) \
                and (node.value is True or node.value is False):
            sites.append(("flip_bool", path, _site_id(node)))
        if "flip_bool" in operators \
                and isinstance(node, ast.UnaryOp) \
                and isinstance(node.op, ast.Not):
            # `not x` -> x replaces this UnaryOp with its operand; the path
            # addresses the UnaryOp so the parent swap happens at apply time.
            sites.append(("flip_bool", path, _site_id(node)))
        if "arithmetic" in operators \
                and isinstance(node, ast.BinOp) \
                and type(node.op) in _ARITHMETIC_SWAPS:
            sites.append(("arithmetic", path, _site_id(node)))
        if "break_return" in operators \
                and isinstance(node, ast.Return) \
                and node.value is not None:
            sites.append(("break_return", path, _site_id(node)))
        if "constant_perturbation" in operators \
                and _is_numeric_constant(node):
            sites.append(("constant_perturbation", path, _site_id(node)))
        if "boundary_shift" in operators \
                and isinstance(node, ast.Compare) \
                and len(node.ops) == 1 \
                and type(node.ops[0]) in _BOUNDARY_SWAPS:
            sites.append(("boundary_shift", path, _site_id(node)))
        if "swap_operands" in operators \
                and isinstance(node, ast.BinOp) \
                and type(node.op) in _SWAP_OPERAND_OPS:
            sites.append(("swap_operands", path, _site_id(node)))
        if "statement_deletion" in operators \
                and isinstance(node, _STATEMENT_DELETION_TYPES) \
                and path and path[-1][0] == "body" \
                and path[-1][1] is not None:
            sites.append(("statement_deletion", path, _site_id(node)))
        if "string_literal" in operators \
                and isinstance(node, ast.Constant) \
                and isinstance(node.value, str):
            sites.append(("string_literal", path, _site_id(node)))
        if "slice_index" in operators \
                and isinstance(node, ast.Subscript) \
                and isinstance(getattr(node, "slice", None), ast.Slice):
            sites.append(("slice_index", path, _site_id(node)))
        if "exception_handler" in operators \
                and isinstance(node, ast.ExceptHandler):
            sites.append(("exception_handler", path, _site_id(node)))
        for field, idx, child in _child_slots(node):
            visit(child, path + ((field, idx),))

    visit(tree, ())
    return sites


def generate_mutants(source: str, operators: list[str],
                     seed: int, max_mutants: int) -> list[Mutant]:
    """Pure, deterministic mutant generator over one Python source string.

    Enumerates one mutant per mutable site in stable AST walk order; when
    more sites exist than ``max_mutants``, selects a seeded random subset
    (indices sorted back into walk order). Files that do not parse yield no
    mutants (the caller records them as skipped). Unknown operator names
    raise ValueError.
    """
    unknown = [o for o in operators if o not in MUTATION_OPERATORS]
    if unknown:
        raise ValueError(
            f"unknown mutation operator(s): {', '.join(unknown)}")
    try:
        ast.parse(source)
    except SyntaxError:
        return []
    sites = _collect_sites(ast.parse(source), set(operators))
    chosen: list[int]
    if len(sites) > max_mutants:
        rng = random.Random(seed)
        chosen = sorted(rng.sample(range(len(sites)), max_mutants))
    else:
        chosen = list(range(len(sites)))
    mutants: list[Mutant] = []
    for i in chosen:
        operator, path, site = sites[i]
        fresh = ast.parse(source)
        node = _node_at(fresh, path)
        parent_path = path[:-1]
        if operator == "negate_compare":
            node.ops[0] = _COMPARE_SWAPS[type(node.ops[0])]()  # type: ignore[attr-defined]
        elif operator == "flip_bool" and isinstance(node, ast.Constant):
            node.value = not node.value  # type: ignore[attr-defined]
        elif operator == "flip_bool":
            # `not x` -> x: point the parent at the operand instead.
            operand = node.operand  # type: ignore[attr-defined]
            field, idx = path[-1]
            parent = _node_at(fresh, parent_path)
            container = getattr(parent, field)
            if idx is None:
                setattr(parent, field, operand)
            else:
                container[idx] = operand
        elif operator == "arithmetic":
            node.op = _ARITHMETIC_SWAPS[type(node.op)]()  # type: ignore[attr-defined]
        elif operator == "break_return":
            node.value = ast.Constant(value=None)  # type: ignore[attr-defined]
        elif operator == "constant_perturbation":
            value = node.value  # type: ignore[attr-defined]
            if isinstance(value, float):
                node.value = value + 1.0  # type: ignore[attr-defined]
            else:
                node.value = value + 1  # type: ignore[attr-defined]
        elif operator == "boundary_shift":
            node.ops[0] = _BOUNDARY_SWAPS[type(node.ops[0])]()  # type: ignore[attr-defined]
        elif operator == "swap_operands":
            node.left, node.right = node.right, node.left  # type: ignore[attr-defined]
        elif operator == "statement_deletion":
            field, idx = path[-1]
            assert idx is not None
            parent = _node_at(fresh, parent_path)
            container = getattr(parent, field)
            del container[idx]
            if not container:
                container.append(ast.Pass())
        elif operator == "string_literal":
            value = node.value  # type: ignore[attr-defined]
            node.value = "mutated" if value == "" else ""  # type: ignore[attr-defined]
        elif operator == "slice_index":
            slice_node = getattr(node, "slice", None)
            if isinstance(slice_node, ast.Slice):
                lower = slice_node.lower
                setattr(node, "slice", lower if lower is not None
                        else ast.Constant(value=0))
        else:  # exception_handler
            node.body = [ast.Pass()]  # type: ignore[attr-defined]
        mutants.append(Mutant(
            operator=operator, site=site, source=ast.unparse(fresh)))
    return mutants


_EQUIVALENT_REGISTRY_SCHEMA = "equivalent-mutant-registry/v1"
_CACHEABLE_STATUSES = ("killed", "survived", "timeout")


def mutation_cache_key(file_sha256: str, operator: str, site: str,
                       suite_hash: str) -> str:
    """Stable SHA-256 hex cache key for one mutant result."""
    payload = json.dumps(
        [file_sha256, operator, site, suite_hash],
        separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_equivalent_registry(
    path: Path,
) -> dict[tuple[str, str, str], str]:
    """Load and validate a per-entry equivalence registry (fail-closed).

    Expects JSON ``{"schema": "equivalent-mutant-registry/v1",
    "entries": [{"file", "site", "operator", "equivalence_argument"}, ...]}``.
    Every key field must be a nonempty string without wildcard/glob
    characters so a registry entry can only suppress one exact mutant site.
    Missing/malformed files, invalid schemas, and duplicate keys raise
    ``ValueError``.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        raise ValueError(
            f"cannot read equivalence registry {path}: {e}") from e
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise ValueError(
            f"malformed equivalence registry {path}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(
            f"malformed equivalence registry {path}: expected JSON object")
    if data.get("schema") != _EQUIVALENT_REGISTRY_SCHEMA:
        raise ValueError(
            f"malformed equivalence registry {path}: schema must be "
            f"{_EQUIVALENT_REGISTRY_SCHEMA!r}")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ValueError(
            f"malformed equivalence registry {path}: 'entries' must be a list")
    mapping: dict[tuple[str, str, str], str] = {}
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(
                f"malformed equivalence registry {path}: entry {idx} "
                "must be an object")
        values: dict[str, str] = {}
        for field in ("file", "site", "operator", "equivalence_argument"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"malformed equivalence registry {path}: entry {idx} "
                    f"requires nonempty string {field!r}")
            values[field] = value
        for field in ("file", "site", "operator"):
            if any(ch in values[field] for ch in ("*", "?", "[")):
                raise ValueError(
                    f"malformed equivalence registry {path}: entry {idx} "
                    f"{field!r} must not contain wildcard/glob characters")
        key = (values["file"], values["site"], values["operator"])
        if key in mapping:
            raise ValueError(
                f"malformed equivalence registry {path}: duplicate entry "
                f"for {key!r}")
        mapping[key] = values["equivalence_argument"]
    return mapping


_COVERAGE_MAP_SCHEMA = "coverage-map/v1"


def _normalize_posix_path(value: str) -> str:
    """Normalize a path string to a POSIX-style relative path."""
    return Path(value.replace("\\", "/")).as_posix()


def load_coverage_map(path: Path) -> Dict[str, List[str]]:
    """Load and validate a coverage map (fail-closed).

    Expects JSON ``{"schema": "coverage-map/v1",
    "suites": {suite_path: [covered_file, ...]}}``. Missing/malformed
    files, invalid schemas, non-object ``suites``, non-list entries, and
    non-string/empty paths raise ``ValueError``. Suite keys and covered
    paths are normalized to POSIX strings.
    """
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        raise ValueError(f"cannot read coverage map {path}: {e}") from e
    try:
        data = json.loads(raw)
    except ValueError as e:
        raise ValueError(f"malformed coverage map {path}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError(
            f"malformed coverage map {path}: expected JSON object")
    if data.get("schema") != _COVERAGE_MAP_SCHEMA:
        raise ValueError(
            f"malformed coverage map {path}: schema must be "
            f"{_COVERAGE_MAP_SCHEMA!r}")
    suites = data.get("suites")
    if not isinstance(suites, dict):
        raise ValueError(
            f"malformed coverage map {path}: 'suites' must be an object")
    mapping: Dict[str, List[str]] = {}
    for suite_path, covered in suites.items():
        if not isinstance(suite_path, str) or not suite_path.strip():
            raise ValueError(
                f"malformed coverage map {path}: suite path must be a "
                "nonempty string")
        if not isinstance(covered, list):
            raise ValueError(
                f"malformed coverage map {path}: coverage for "
                f"{suite_path!r} must be a list")
        normalized_covered: List[str] = []
        for item in covered:
            if not isinstance(item, str) or not item.strip():
                raise ValueError(
                    f"malformed coverage map {path}: covered path for "
                    f"{suite_path!r} must be a nonempty string")
            normalized_covered.append(_normalize_posix_path(item))
        key = _normalize_posix_path(suite_path)
        mapping.setdefault(key, []).extend(normalized_covered)
    return mapping


def select_targeted_suites(
    target_file: str,
    candidate_suites: Sequence[str],
    coverage_map: Mapping[str, Sequence[str]],
) -> List[str]:
    """Pick candidate suites covering ``target_file`` (fail-safe).

    Paths in the target, coverage map keys/values, and candidates are
    normalized to POSIX for matching; candidate order is preserved and
    inputs are never mutated. If no candidate covers the target, returns
    ``list(candidate_suites)`` so a missing/empty coverage entry never drops
    all tests.
    """
    target = _normalize_posix_path(target_file)
    normalized_map: Dict[str, set[str]] = {}
    for suite_path, covered in coverage_map.items():
        if not isinstance(suite_path, str):
            continue
        key = _normalize_posix_path(suite_path)
        normalized_map.setdefault(key, set()).update(
            _normalize_posix_path(item)
            for item in covered if isinstance(item, str))
    selected: List[str] = []
    for suite in candidate_suites:
        normalized_suite = _normalize_posix_path(suite)
        if target in normalized_map.get(normalized_suite, set()):
            selected.append(normalized_suite)
    if selected:
        return selected
    return list(candidate_suites)


def _execute_mutant(
    path: Path,
    original: bytes,
    mutant_source: str,
    run_suite: Callable[[], tuple[bool, str]],
) -> tuple[MutantStatus, str]:
    """Run one mutant at ``path`` and restore original bytes in finally.

    Shared by sequential and parallel mutation paths so classification and
    restoration can never diverge. The caller guarantees ``path`` is either
    the project file (sequential) or the worker's isolated copy (parallel).
    """
    status: MutantStatus = "killed"
    detail_text = ""
    try:
        path.write_text(mutant_source, encoding="utf-8")
        passed, suite_detail = run_suite()
        if passed:
            status, detail_text = "survived", ""
        else:
            clipped_detail = clip_output(
                suite_detail, _MUTATION_DETAIL_BUDGET)
            if clipped_detail.lower().startswith("timed out"):
                status = "timeout"
            else:
                status = "killed"
            detail_text = clipped_detail
    except (subprocess.TimeoutExpired, TimeoutError) as e:
        status, detail_text = "timeout", f"timed out: {e!r}"
    except Exception as e:  # noqa: BLE001 - a crashed suite kills
        status, detail_text = "killed", f"suite error: {e!r}"
    finally:
        try:
            path.write_bytes(original)
        except OSError as e:  # pragma: no cover - best-effort
            detail_text = detail_text or f"restore failed ({e})"
    return status, detail_text


def run_mutation_testing(
    spec: MutationSpec,
    changed_files: list[str],
    project_dir: Path,
    run_suite: Callable[[], tuple[bool, str]],
    timeout_seconds: int = 600,
    collect_results: Optional[list[MutantResult]] = None,
    suite_hash: str = "",
    parallel_workers: Optional[int] = None,
    worker_suite_factory: Optional[
        Callable[[Path], Callable[[], tuple[bool, str]]]
    ] = None,
) -> MutationSummary:
    """Mutate changed ``.py`` files and re-run the suite per mutant.

    ``run_suite()`` must re-run the SAME verification helpers used on the
    green attempt (run_verification + check_assertions + run_probes over the
    declared commands/assertions/probes) and return ``(passed, detail)``. A
    passing suite against a mutant counts as SURVIVED; a failing (or
    crashing) suite counts as killed; a timed-out suite is recorded as its
    own TIMEOUT status and excluded from the kill-rate denominator. Original
    file bytes are restored in a try/finally around every mutant so the
    project tree stays byte-identical after the run. Only files ending in
    ``.py`` are touched; anything under ``.tether/`` is never mutated.
    ``timeout_seconds`` is accepted for signature parity; the bound run_suite
    closure owns its own deadlines.
    When ``collect_results`` is a list, per-mutant :class:`MutantResult`
    entries are appended to it so callers can persist full detail without a
    second pass (the return value stays the aggregate summary).

    When ``spec.cache_dir`` is configured, results are cached per
    ``(file sha256, operator, site, suite_hash)`` key and ``suite_hash`` must
    be a nonempty string (fail-closed). When ``spec.equivalent_registry`` is
    configured, exact ``(file, site, operator)`` entries from that registry
    are skipped with their documented justification.

    Parallel mutation (``parallel_workers`` > 1, or ``spec.parallel_workers``
    > 1) requires ``worker_suite_factory``: a callable receiving an isolated
    temp copy of ``project_dir`` and returning that copy's suite closure. Each
    worker mutates only its own copy; results stay in deterministic original
    mutant order. Parallel execution with ``spec.cache_dir`` configured is
    rejected fail-closed with ``ValueError`` (cache coordination across
    workers is not supported).
    """
    effective_workers = parallel_workers if parallel_workers is not None \
        else getattr(spec, "parallel_workers", 1)
    if isinstance(effective_workers, bool) \
            or not isinstance(effective_workers, int) \
            or effective_workers < 1:
        raise ValueError(
            f"parallel_workers must be an integer >= 1, "
            f"got {effective_workers!r}")

    operators = list(spec.operators) \
        if spec.operators is not None else list(MUTATION_OPERATORS)
    targets: list[str] = []
    for rel in sorted(changed_files):
        posix = Path(rel).as_posix()
        if not posix.endswith(".py"):
            continue
        if posix == ".tether" or posix.startswith(".tether/"):
            continue
        targets.append(posix)

    if effective_workers > 1:
        if spec.cache_dir is not None:
            raise ValueError(
                "parallel mutation workers are not supported with "
                "mutation cache_dir configured")
        if worker_suite_factory is None:
            raise ValueError(
                "parallel mutation workers require a callable "
                "worker_suite_factory")
        if not callable(worker_suite_factory):
            raise ValueError(
                "parallel mutation workers require a callable "
                "worker_suite_factory")

    cache_root: Optional[Path] = None
    if spec.cache_dir is not None:
        if not suite_hash:
            raise ValueError(
                "mutation cache_dir requires a nonempty suite_hash")
        if not spec.cache_dir:
            raise ValueError("mutation cache_dir must not be empty")
        cache_root = project_dir / spec.cache_dir
    registry: dict[tuple[str, str, str], str] = {}
    if spec.equivalent_registry is not None:
        registry = load_equivalent_registry(
            project_dir / spec.equivalent_registry)

    results: list[MutantResult] = []
    cache_hits = 0
    if effective_workers > 1:
        ordered: list[Optional[MutantResult]] = []
        jobs: list[tuple[int, str, Mutant, bytes]] = []
        for rel in targets:
            path = project_dir / rel
            try:
                original = path.read_bytes()
            except OSError as e:
                ordered.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail=f"unreadable file ({e})"))
                continue
            try:
                text = original.decode("utf-8")
            except UnicodeDecodeError:
                ordered.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail="file is not valid UTF-8"))
                continue
            try:
                ast.parse(text)
            except SyntaxError as e:
                ordered.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail=f"file does not parse ({e})"))
                continue
            seed = int.from_bytes(
                hashlib.sha256(rel.encode("utf-8")).digest()[:8], "big")
            mutants = generate_mutants(
                text, operators, seed=seed, max_mutants=spec.max_mutants)
            suppressed = set(getattr(spec, "equivalent", None) or [])
            for m in mutants:
                if f"{rel}:{m.site}" in suppressed:
                    ordered.append(MutantResult(
                        file=rel, operator=m.operator, site=m.site,
                        status="skipped",
                        detail="documented equivalent (see mission "
                               "baseline/suppression justification)"))
                    continue
                registry_argument = registry.get((rel, m.site, m.operator))
                if registry_argument is not None:
                    ordered.append(MutantResult(
                        file=rel, operator=m.operator, site=m.site,
                        status="skipped",
                        detail=f"documented equivalent: {registry_argument}"))
                    continue
                slot = len(ordered)
                ordered.append(None)
                jobs.append((slot, rel, m, original))
        if jobs:
            worker_count = min(effective_workers, len(jobs))
            temp_roots: list[Path] = []
            try:
                factory = worker_suite_factory
                assert factory is not None
                worker_suites: list[Callable[[], tuple[bool, str]]] = []
                copy_roots: list[Path] = []
                for _ in range(worker_count):
                    temp_root = Path(tempfile.mkdtemp(
                        prefix="tether-mutation-worker-"))
                    temp_roots.append(temp_root)
                    copy_root = temp_root / "project"
                    shutil.copytree(
                        project_dir, copy_root,
                        ignore=shutil.ignore_patterns(".git", ".tether"))
                    copy_roots.append(copy_root)
                    closure = factory(copy_root)
                    if not callable(closure):
                        raise ValueError(
                            "worker_suite_factory must return a callable "
                            "suite closure")
                    worker_suites.append(closure)
                assignments = [
                    jobs[i::worker_count] for i in range(worker_count)]

                def run_worker(
                    assignment: list[tuple[int, str, Mutant, bytes]],
                    copy_root: Path,
                    suite: Callable[[], tuple[bool, str]],
                ) -> list[tuple[int, MutantResult]]:
                    produced: list[tuple[int, MutantResult]] = []
                    for slot, rel, m, original in assignment:
                        status, detail_text = _execute_mutant(
                            copy_root / rel, original, m.source, suite)
                        produced.append((slot, MutantResult(
                            file=rel, operator=m.operator, site=m.site,
                            status=status, detail=detail_text)))
                    return produced

                with ThreadPoolExecutor(
                        max_workers=worker_count) as executor:
                    futures = [
                        executor.submit(
                            run_worker, assignments[i], copy_roots[i],
                            worker_suites[i])
                        for i in range(worker_count)
                    ]
                    for future in futures:
                        for slot, result in future.result():
                            ordered[slot] = result
            finally:
                for temp_root in temp_roots:
                    shutil.rmtree(temp_root, ignore_errors=True)
        results = [r for r in ordered if r is not None]
    else:
        for rel in targets:
            path = project_dir / rel
            try:
                original = path.read_bytes()
            except OSError as e:
                results.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail=f"unreadable file ({e})"))
                continue
            try:
                text = original.decode("utf-8")
            except UnicodeDecodeError:
                results.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail="file is not valid UTF-8"))
                continue
            try:
                ast.parse(text)
            except SyntaxError as e:
                results.append(MutantResult(
                    file=rel, operator="", site="", status="skipped",
                    detail=f"file does not parse ({e})"))
                continue
            file_sha256 = hashlib.sha256(original).hexdigest()
            # Deterministic per-file seed derived from the stable relative path.
            seed = int.from_bytes(
                hashlib.sha256(rel.encode("utf-8")).digest()[:8], "big")
            mutants = generate_mutants(
                text, operators, seed=seed, max_mutants=spec.max_mutants)
            suppressed = set(getattr(spec, "equivalent", None) or [])
            for m in mutants:
                if f"{rel}:{m.site}" in suppressed:
                    results.append(MutantResult(
                        file=rel, operator=m.operator, site=m.site,
                        status="skipped",
                        detail="documented equivalent (see mission "
                               "baseline/suppression justification)"))
                    continue
                registry_argument = registry.get((rel, m.site, m.operator))
                if registry_argument is not None:
                    results.append(MutantResult(
                        file=rel, operator=m.operator, site=m.site,
                        status="skipped",
                        detail=f"documented equivalent: {registry_argument}"))
                    continue
                cache_path: Optional[Path] = None
                if cache_root is not None:
                    key = mutation_cache_key(
                        file_sha256, m.operator, m.site, suite_hash)
                    cache_path = cache_root / f"{key}.json"
                    if cache_path.exists():
                        try:
                            cached = json.loads(
                                cache_path.read_text(encoding="utf-8"))
                        except (OSError, ValueError) as e:
                            raise ValueError(
                                f"malformed mutation cache file {cache_path}: "
                                f"{e}") from e
                        if not isinstance(cached, dict) or cached.get(
                                "status") not in _CACHEABLE_STATUSES:
                            raise ValueError(
                                f"malformed mutation cache file {cache_path}: "
                                f"expected status in {_CACHEABLE_STATUSES!r}")
                        results.append(MutantResult(
                            file=rel, operator=m.operator, site=m.site,
                            status=cached["status"], detail="cache hit"))
                        cache_hits += 1
                        continue
                status, detail_text = _execute_mutant(
                    path, original, m.source, run_suite)
                if cache_path is not None:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_text(
                        json.dumps({"status": status}), encoding="utf-8")
                results.append(MutantResult(
                    file=rel, operator=m.operator, site=m.site,
                    status=status, detail=detail_text))
    if collect_results is not None:
        collect_results.extend(results)

    killed = sum(1 for r in results if r.status == "killed")
    survived = sum(1 for r in results if r.status == "survived")
    timeout_count = sum(1 for r in results if r.status == "timeout")
    skipped = sum(1 for r in results if r.status == "skipped")
    denominator = killed + survived
    kill_rate = round(killed / denominator, 4) if denominator else 0.0
    per_file: dict[str, dict[str, int]] = {}
    per_operator: dict[str, dict[str, int]] = {}
    for r in results:
        counts = per_file.setdefault(
            r.file, {"killed": 0, "survived": 0, "timeout": 0})
        if r.status in _CACHEABLE_STATUSES:
            counts[r.status] += 1
        if r.operator:
            op_counts = per_operator.setdefault(
                r.operator, {"killed": 0, "survived": 0, "timeout": 0})
            if r.status in _CACHEABLE_STATUSES:
                op_counts[r.status] += 1
    return MutationSummary(
        total=len(results), killed=killed, survived=survived,
        timeout=timeout_count, skipped=skipped, cache_hits=cache_hits,
        kill_rate=kill_rate, per_file=per_file, per_operator=per_operator,
    )


# Survivor identifiers shown in operator-facing summaries before truncation.
_MUTATION_SURVIVOR_CAP = 5


def summarize_mutation(
    summary: MutationSummary,
    mutants: list[MutantResult],
    fail_below: Optional[float] = None,
) -> tuple[bool, str]:
    """Render one mutation-testing run as ``(passed, operator text)``.

    ``passed`` mirrors the historical in-orchestrator gate: False iff
    ``fail_below`` is configured, at least one mutant actually ran
    (killed + survived > 0), and the measured kill rate is below it.
    The returned kill rate summary always states the measured kill rate as
    a percentage with killed/total counts, the configured threshold (or
    "advisory" when unset), and the surviving mutant identifiers as
    ``file:site [operator]`` (capped display), so an operator can act
    without re-reading the raw mutation.json.
    """
    denominator = summary.killed + summary.survived
    skipped_note = (f", {summary.skipped} documented-equivalent skipped"
                    if summary.skipped else "")
    if denominator:
        core = (
            f"kill rate {summary.kill_rate:.0%} "
            f"(kill_rate {summary.kill_rate}, killed "
            f"{summary.killed}/{denominator} mutants{skipped_note}, "
            f"timeout {summary.timeout}, cache hits {summary.cache_hits})")
    else:
        core = ("kill rate n/a (kill_rate "
                f"{summary.kill_rate}, no mutants ran, timeout "
                f"{summary.timeout}, cache hits {summary.cache_hits})")
    count_parts: list[str] = []
    if summary.per_operator:
        op_text = ", ".join(
            f"{op} killed={c.get('killed', 0)} "
            f"survived={c.get('survived', 0)} "
            f"timeout={c.get('timeout', 0)}"
            for op, c in sorted(summary.per_operator.items()))
        count_parts.append(f"per_operator: {op_text}")
    if summary.per_file:
        file_text = ", ".join(
            f"{name} killed={c.get('killed', 0)} "
            f"survived={c.get('survived', 0)} "
            f"timeout={c.get('timeout', 0)}"
            for name, c in sorted(summary.per_file.items()))
        count_parts.append(f"per_file: {file_text}")
    counts_suffix = ("; " + "; ".join(count_parts)) if count_parts else ""
    survivors = sorted(
        f"{m.file}:{m.site} [{m.operator}]" for m in mutants
        if m.status == "survived")
    shown = survivors[:_MUTATION_SURVIVOR_CAP]
    overflow = len(survivors) - _MUTATION_SURVIVOR_CAP
    survivor_text = ", ".join(shown) + (f", +{overflow} more" if overflow > 0
                                        else "") if survivors else "(none)"
    if fail_below is None:
        return True, (
            f"mutation testing (advisory): {core}; no fail_below "
            f"configured; surviving mutants: {survivor_text}"
            f"{counts_suffix}")
    if denominator == 0:
        # Zero mutants does NOT gate, and that is deliberate: a mission with
        # no mutable target (a docs-only change) has nothing to mutate, and
        # failing it for that would be wrong. What was wrong was the WORDING.
        # The old text fell through to "meets fail_below 0.7" with a kill rate
        # of 0.0 and no measurement behind it -- an affirmative claim that a
        # floor was satisfied when nothing had been measured. That is how a
        # hollow pass reads as a green one. The verdict stays permissive; the
        # sentence now says the floor is unmeasured instead of met.
        return True, (
            f"mutation testing did not gate: {core}; with no mutant ran the "
            f"kill rate is UNMEASURED, so fail_below {fail_below} is neither "
            f"met nor missed. Surviving mutants: {survivor_text}"
            f"{counts_suffix}")
    if summary.kill_rate < fail_below:
        return False, (
            f"mutation testing exposed weak verification: {core} is below "
            f"fail_below {fail_below}; surviving mutants: {survivor_text}"
            f"{counts_suffix}")
    return True, (
        f"mutation testing: {core} meets fail_below {fail_below}; "
        f"surviving mutants: {survivor_text}{counts_suffix}")
