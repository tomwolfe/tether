#!/usr/bin/env python3
"""Enumerate operator-v2 mutants for explicit repo-relative targets.

Runs each target against a temporary git clone of the repository at its live
HEAD so untracked heavy directories (for example ``.venv``) are never copied.
Each mutant is executed by an isolated parallel worker invoking the requested
pytest suites with a per-mutant timeout class, and the results are written as
deterministic ``mutation-measurement/v1`` JSON reports. Optional coverage maps
select the covering suites per target (falling back to all suites when a target
is uncovered), and optional per-mutant caching reuses exact cached statuses
without executing the suite again.

Before any target is mutated, the exact requested suite must pass once on the
clean clone at HEAD (with ``PYTHONPATH`` set to the clone's ``src`` for the
``tether`` repo, matching worker execution). A nonzero exit, collection error,
timeout, or empty/non-passing baseline raises ``EnumerationError`` and writes
no report.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
TETHER_ROOT = TOOLS_DIR.parent
TETHER_SRC = TETHER_ROOT / "src"
if str(TETHER_SRC) not in sys.path:
    sys.path.insert(0, str(TETHER_SRC))

from tether.models import (  # noqa: E402
    MutantResult,
    MutationSpec,
    MutationSummary,
)
from tether import kernel, verification  # noqa: E402

REQUIRED_MODEL = "opencode-go/deepseek-v4.1-flash"
MEASUREMENT_SCHEMA = "mutation-measurement/v1"
_CACHEABLE_STATUSES = ("killed", "survived", "timeout")
_HEX40 = re.compile(r"^[0-9a-fA-F]{40}$")


class EnumerationError(RuntimeError):
    """A fail-closed mutation enumeration error."""


def _run_git(
    argv: Sequence[str], *, cwd: Path | None = None
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [str(part) for part in argv],
            cwd=str(cwd) if cwd is not None else None,
            capture_output=True,
            text=True,
            check=False,
            shell=False,
        )
    except OSError as exc:
        raise EnumerationError(f"cannot run git: {exc}") from exc


def resolve_head(repo_root: Path) -> str:
    """Resolve ``repo_root`` live HEAD as a validated 40-hex commit."""
    proc = _run_git(["git", "-C", str(repo_root), "rev-parse", "HEAD"])
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise EnumerationError(
            f"git rev-parse HEAD failed in {repo_root}: "
            f"{detail or f'exit {proc.returncode}'}"
        )
    head = (proc.stdout or "").strip()
    if not _HEX40.match(head):
        raise EnumerationError(
            f"git rev-parse HEAD returned invalid HEAD {head!r}"
        )
    return head


def _validate_target(repo_root: Path, target: Any) -> str:
    if (
        not isinstance(target, str)
        or not target
        or target != target.strip()
        or "\x00" in target
        or "\\" in target
        or target.startswith("/")
        or not target.endswith(".py")
    ):
        raise EnumerationError(
            f"target must be a repo-relative .py path, got {target!r}"
        )
    parts = target.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise EnumerationError(
            f"target must be a clean repo-relative .py path, got {target!r}"
        )
    root_resolved = repo_root.resolve()
    try:
        resolved = (repo_root / target).resolve()
    except OSError as exc:
        raise EnumerationError(
            f"cannot resolve target {target!r}: {exc}"
        ) from exc
    if root_resolved not in resolved.parents:
        raise EnumerationError(
            f"target resolves outside repo root: {target!r}"
        )
    if not resolved.is_file():
        raise EnumerationError(
            f"target does not exist in repo: {target!r}"
        )
    return target


def _validate_suites(suites: Sequence[str]) -> list[str]:
    if not suites:
        raise EnumerationError("at least one --suite is required")
    validated: list[str] = []
    for suite in suites:
        if (
            not isinstance(suite, str)
            or not suite.strip()
            or suite != suite.strip()
            or "\x00" in suite
        ):
            raise EnumerationError(
                f"suite must be a nonempty pytest path, got {suite!r}"
            )
        validated.append(suite)
    return validated


def _validate_execution_order(
    suites: Sequence[str], execution_order: Sequence[str]
) -> list[str]:
    """Validate an explicit suite execution order against canonical suites."""
    if isinstance(execution_order, (str, bytes)):
        raise EnumerationError(
            "--execution-order must be a sequence of suite paths, "
            f"got {execution_order!r}"
        )
    try:
        ordered = list(execution_order)
    except TypeError as exc:
        raise EnumerationError(
            f"--execution-order must be a sequence of suite paths: {exc}"
        ) from exc
    if not ordered:
        raise EnumerationError(
            "--execution-order must not be empty when provided"
        )
    for suite in ordered:
        if (
            not isinstance(suite, str)
            or not suite.strip()
            or suite != suite.strip()
            or "\x00" in suite
        ):
            raise EnumerationError(
                "--execution-order entries must be nonempty pytest paths, "
                f"got {suite!r}"
            )
    suite_counts = Counter(suites)
    order_counts = Counter(ordered)
    if order_counts != suite_counts:
        missing = sorted((suite_counts - order_counts).elements())
        extra = sorted((order_counts - suite_counts).elements())
        parts: list[str] = []
        if missing:
            parts.append(f"missing={missing!r}")
        if extra:
            parts.append(f"extra={extra!r}")
        detail = "; ".join(parts) or "suite multiplicities differ"
        raise EnumerationError(
            "--execution-order must contain the exact same suites as "
            "--suite (no missing, extra, or duplicate entries: "
            f"{detail})"
        )
    return ordered


def _normalize_suite_path(suite: str) -> str:
    return Path(suite.replace("\\", "/")).as_posix()


def _filter_execution_order(
    selected_suites: Sequence[str],
    execution_order: Sequence[str],
) -> list[str]:
    """Restrict an execution order to the selected canonical suites."""
    selected = list(selected_suites)
    remaining = list(range(len(selected)))
    ordered: list[str] = []
    for suite in execution_order:
        match = next((i for i in remaining if selected[i] == suite), None)
        if match is None:
            normalized = _normalize_suite_path(suite)
            match = next(
                (
                    i for i in remaining
                    if _normalize_suite_path(selected[i]) == normalized
                ),
                None,
            )
        if match is not None:
            ordered.append(selected[match])
            remaining.remove(match)
    if remaining:
        ordered.extend(selected[i] for i in remaining)
    return ordered


def _load_target_source(path: Path, target: str) -> tuple[bytes, str]:
    """Read, UTF-8 decode, and parse a target, failing closed."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise EnumerationError(
            f"cannot read target {target!r}: {exc}"
        ) from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise EnumerationError(
            f"target {target!r} is not valid UTF-8: {exc}"
        ) from exc
    try:
        ast.parse(text)
    except SyntaxError as exc:
        raise EnumerationError(
            f"target {target!r} does not parse: {exc}"
        ) from exc
    return raw, text


def _read_module_metadata(repo_root: Path, target: str) -> tuple[str, int]:
    raw, text = _load_target_source(repo_root / target, target)
    return hashlib.sha256(raw).hexdigest(), len(text.splitlines())


def _clone_at_head(repo_root: Path, head: str) -> tuple[Path, Path]:
    temp_root = Path(tempfile.mkdtemp(prefix="tether-enumerate-mutations-"))
    clone_root = temp_root / "repo"
    try:
        clone = _run_git([
            "git",
            "clone",
            "--no-hardlinks",
            "--quiet",
            "--no-checkout",
            str(repo_root),
            str(clone_root),
        ])
        if clone.returncode != 0:
            detail = (clone.stderr or clone.stdout or "").strip()
            raise EnumerationError(
                f"git clone failed for {repo_root}: "
                f"{detail or f'exit {clone.returncode}'}"
            )
        checkout = _run_git([
            "git",
            "-C",
            str(clone_root),
            "checkout",
            "--quiet",
            "--detach",
            head,
        ])
        if checkout.returncode != 0:
            detail = (checkout.stderr or checkout.stdout or "").strip()
            raise EnumerationError(
                f"git checkout {head} failed in clone: "
                f"{detail or f'exit {checkout.returncode}'}"
            )
    except BaseException:
        shutil.rmtree(temp_root, ignore_errors=True)
        raise
    return temp_root, clone_root


def _kill_process_group(proc: subprocess.Popen[str]) -> None:
    """Kill a suite subprocess and its process group after a timeout.

    Bounded cleanup ensures escaped descendants holding inherited stdout or
    stderr pipe descriptors cannot block the worker indefinitely.
    """
    try:
        pgid = os.getpgid(proc.pid)
    except OSError:
        pgid = proc.pid
    try:
        os.killpg(pgid, signal.SIGKILL)
    except OSError:
        pass
    try:
        proc.kill()
    except OSError:
        pass
    try:
        proc.communicate(timeout=1)
    except (subprocess.TimeoutExpired, OSError, ValueError):
        pass
    try:
        proc.wait(timeout=1)
    except subprocess.TimeoutExpired:
        pass
    for stream in (proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass


def make_suite_factory(
    repo_label: str,
    suites: Sequence[str],
    timeout_seconds: int,
) -> Callable[[Path], Callable[[], tuple[bool, str]]]:
    """Build a worker suite factory for one repo/target suite run."""
    suite_args = list(suites)

    def factory(worker_root: Path) -> Callable[[], tuple[bool, str]]:
        worker_root = Path(worker_root)
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        if repo_label == "tether":
            env["PYTHONPATH"] = str(worker_root / "src")
        command = [
            sys.executable,
            "-m",
            "pytest",
            "-x",
            "-q",
            "-p",
            "no:cacheprovider",
            *suite_args,
        ]

        def run_suite() -> tuple[bool, str]:
            proc = subprocess.Popen(
                command,
                cwd=str(worker_root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=False,
                start_new_session=True,
            )
            try:
                stdout, stderr = proc.communicate(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                _kill_process_group(proc)
                raise
            detail = (stdout or "") + (stderr or "")
            return proc.returncode == 0, detail

        return run_suite

    return factory


def selected_suite_hash(suites: Sequence[str]) -> str:
    """Return the deterministic SHA-256 hash of the selected suite list.

    The hash covers the canonical JSON list of suites actually used for one
    target: compact JSON with preserved order and UTF-8 encoding. The repo
    label is intentionally not part of the hash.
    """
    payload = json.dumps(
        list(suites), separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def mutation_cache_key(
    file_sha256: str,
    operator: str,
    site: str,
    suite_hash: str,
    occurrence: int = 0,
) -> str:
    """Occurrence-aware cache key for one mutant in this enumeration tool.

    ``occurrence == 0`` keeps the exact four-field key produced by
    ``verification.mutation_cache_key`` so existing cache entries remain
    byte-compatible. Later colliding mutants append the occurrence to the
    same compact UTF-8 JSON payload before hashing.
    """
    if (
        isinstance(occurrence, bool)
        or not isinstance(occurrence, int)
        or occurrence < 0
    ):
        raise ValueError(
            f"occurrence must be a non-negative integer, got {occurrence!r}"
        )
    if occurrence == 0:
        return verification.mutation_cache_key(
            file_sha256, operator, site, suite_hash
        )
    payload = json.dumps(
        [file_sha256, operator, site, suite_hash, occurrence],
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _read_cache_status(cache_path: Path) -> str | None:
    """Read one mutant cache entry, returning ``None`` when absent.

    Any existing but unreadable, malformed, missing-field, or invalid-status
    cache entry fails closed with ``EnumerationError``.
    """
    try:
        raw = cache_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError) as exc:
        raise EnumerationError(
            f"cannot read mutation cache file {cache_path}: {exc}"
        ) from exc
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise EnumerationError(
            f"malformed mutation cache file {cache_path}: {exc}"
        ) from exc
    if not isinstance(data, dict) or "status" not in data:
        raise EnumerationError(
            f"malformed mutation cache file {cache_path}: expected object "
            "with 'status'"
        )
    status = data.get("status")
    if status not in _CACHEABLE_STATUSES:
        raise EnumerationError(
            f"malformed mutation cache file {cache_path}: invalid status "
            f"{status!r}"
        )
    return status


def _write_text_atomic(path: Path, content: str, *, what: str) -> None:
    """Write ``content`` via a temp file in the destination directory."""
    tmp_path: Path | None = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=str(path.parent),
        )
        tmp_path = Path(tmp_name)
        try:
            handle = os.fdopen(fd, "w", encoding="utf-8")
        except BaseException:
            try:
                os.close(fd)
            except OSError:
                pass
            raise
        with handle:
            handle.write(content)
        os.replace(tmp_path, path)
        tmp_path = None
    except OSError as exc:
        raise EnumerationError(
            f"cannot write {what} {path}: {exc}"
        ) from exc
    finally:
        if tmp_path is not None:
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _write_cache_status(cache_path: Path, status: str) -> None:
    """Persist an executed mutant status; skipped results are never cached."""
    if status not in _CACHEABLE_STATUSES:
        return
    _write_text_atomic(
        cache_path,
        json.dumps({"status": status}),
        what="mutation cache file",
    )


def _build_mutation_summary(
    results: Sequence[MutantResult], cache_hits: int
) -> MutationSummary:
    """Build the aggregate summary matching verification.py semantics."""
    killed = sum(1 for row in results if row.status == "killed")
    survived = sum(1 for row in results if row.status == "survived")
    timeout = sum(1 for row in results if row.status == "timeout")
    skipped = sum(1 for row in results if row.status == "skipped")
    per_file: dict[str, dict[str, int]] = {}
    per_operator: dict[str, dict[str, int]] = {}
    for row in results:
        counts = per_file.setdefault(
            row.file, {"killed": 0, "survived": 0, "timeout": 0}
        )
        if row.status in _CACHEABLE_STATUSES:
            counts[row.status] += 1
        if row.operator:
            op_counts = per_operator.setdefault(
                row.operator, {"killed": 0, "survived": 0, "timeout": 0}
            )
            if row.status in _CACHEABLE_STATUSES:
                op_counts[row.status] += 1
    return MutationSummary(
        total=len(results),
        killed=killed,
        survived=survived,
        timeout=timeout,
        skipped=skipped,
        cache_hits=cache_hits,
        kill_rate=kernel.kill_rate(killed, survived),
        per_file=per_file,
        per_operator=per_operator,
    )


def _measure_target_cached(
    *,
    clone_root: Path,
    target: str,
    repo_label: str,
    suites: Sequence[str],
    workers: int,
    timeout_seconds: int,
    module_sha256: str,
    cache_dir: Path,
    suite_hash: str,
    max_new_mutants: int | None = None,
    no_report: bool = False,
    require_cache_complete: bool = False,
    progress: dict[str, Any] | None = None,
    execution_order: Sequence[str] | None = None,
) -> tuple[MutationSummary, list[MutantResult]]:
    """Measure one target with per-mutant cache lookups and isolated workers."""
    if execution_order is not None:
        execution_suites = _validate_execution_order(suites, execution_order)
    else:
        execution_suites = list(suites)
    original, text = _load_target_source(clone_root / target, target)

    seed = int.from_bytes(
        hashlib.sha256(target.encode("utf-8")).digest()[:8], "big"
    )
    mutants = verification.generate_mutants(
        text,
        list(verification.MUTATION_OPERATORS),
        seed=seed,
        max_mutants=10**9,
    )
    cache_root = Path(cache_dir)
    ordered: list[MutantResult | None] = []
    uncached_jobs: list[tuple[int, Any, Path]] = []
    cache_hits = 0
    occurrences: dict[tuple[str, str, str, str], int] = {}
    for mutant in mutants:
        base_key = (module_sha256, mutant.operator, mutant.site, suite_hash)
        occurrence = occurrences.get(base_key, 0)
        occurrences[base_key] = occurrence + 1
        key = mutation_cache_key(
            module_sha256, mutant.operator, mutant.site, suite_hash,
            occurrence=occurrence,
        )
        cache_path = cache_root / f"{key}.json"
        cached_status = _read_cache_status(cache_path)
        if cached_status is not None:
            ordered.append(MutantResult(
                file=target,
                operator=mutant.operator,
                site=mutant.site,
                status=cached_status,
                detail="cache hit",
            ))
            cache_hits += 1
            continue
        slot = len(ordered)
        ordered.append(None)
        uncached_jobs.append((slot, mutant, cache_path))

    total = len(mutants)
    cached_before = cache_hits
    if require_cache_complete and uncached_jobs:
        raise EnumerationError(
            f"{target}: mutation cache incomplete: "
            f"{len(uncached_jobs)} of {total} mutants uncached"
        )
    limit = (
        max_new_mutants
        if max_new_mutants is not None
        else len(uncached_jobs)
    )
    jobs = uncached_jobs[:limit]
    if not no_report and len(jobs) < len(uncached_jobs):
        raise EnumerationError(
            f"{target}: refusing to build an incomplete report: "
            f"{len(uncached_jobs) - len(jobs)} of {total} mutants "
            "remain uncached; rerun with --no-report to cache shards"
        )

    if jobs:
        factory = make_suite_factory(
            repo_label, execution_suites, timeout_seconds
        )
        if workers > 1:
            worker_count = min(workers, len(jobs))
            temp_roots: list[Path] = []
            try:
                worker_suites: list[Callable[[], tuple[bool, str]]] = []
                copy_roots: list[Path] = []
                for _ in range(worker_count):
                    temp_root = Path(tempfile.mkdtemp(
                        prefix="tether-mutation-worker-"
                    ))
                    temp_roots.append(temp_root)
                    copy_root = temp_root / "project"
                    shutil.copytree(
                        clone_root,
                        copy_root,
                        ignore=shutil.ignore_patterns(".git", ".tether"),
                    )
                    copy_roots.append(copy_root)
                    closure = factory(copy_root)
                    if not callable(closure):
                        raise EnumerationError(
                            "worker_suite_factory must return a callable "
                            "suite closure"
                        )
                    worker_suites.append(closure)
                assignments = [
                    jobs[i::worker_count] for i in range(worker_count)
                ]

                def run_worker(
                    assignment: list[tuple[int, Any, Path]],
                    copy_root: Path,
                    suite: Callable[[], tuple[bool, str]],
                ) -> list[tuple[int, MutantResult]]:
                    produced: list[tuple[int, MutantResult]] = []
                    for slot, mutant, cache_path in assignment:
                        status, detail = verification._execute_mutant(
                            copy_root / target,
                            original,
                            mutant.source,
                            suite,
                        )
                        _write_cache_status(cache_path, status)
                        produced.append((slot, MutantResult(
                            file=target,
                            operator=mutant.operator,
                            site=mutant.site,
                            status=status,
                            detail=detail,
                        )))
                    return produced

                with ThreadPoolExecutor(
                    max_workers=worker_count
                ) as executor:
                    futures = [
                        executor.submit(
                            run_worker,
                            assignments[i],
                            copy_roots[i],
                            worker_suites[i],
                        )
                        for i in range(worker_count)
                    ]
                    for future in futures:
                        for slot, result in future.result():
                            ordered[slot] = result
            finally:
                for temp_root in temp_roots:
                    shutil.rmtree(temp_root, ignore_errors=True)
        else:
            run_suite = factory(clone_root)
            for slot, mutant, cache_path in jobs:
                status, detail = verification._execute_mutant(
                    clone_root / target, original, mutant.source, run_suite
                )
                _write_cache_status(cache_path, status)
                ordered[slot] = MutantResult(
                    file=target,
                    operator=mutant.operator,
                    site=mutant.site,
                    status=status,
                    detail=detail,
                )
    results = [row for row in ordered if row is not None]
    new_executed = len(jobs)
    cached_after = cached_before + new_executed
    if progress is not None:
        progress.update({
            "total": total,
            "cached_before": cached_before,
            "new_executed": new_executed,
            "cached_after": cached_after,
            "remaining": total - cached_after,
            "completed": total - cached_after == 0,
        })
    return _build_mutation_summary(results, cache_hits), results


def _verify_baseline_suite(
    *,
    clone_root: Path,
    repo_label: str,
    suites: Sequence[str],
    timeout_seconds: int,
    execution_order: Sequence[str] | None = None,
) -> None:
    """Fail closed unless the clean-clone HEAD baseline suite passes."""
    if execution_order is not None:
        execution_suites = _validate_execution_order(suites, execution_order)
    else:
        execution_suites = list(suites)
    run_suite = make_suite_factory(
        repo_label, execution_suites, timeout_seconds
    )(clone_root)
    try:
        passed, detail = run_suite()
    except subprocess.TimeoutExpired as exc:
        raise EnumerationError(
            f"baseline suite timed out after {timeout_seconds}s: {suites}"
        ) from exc
    if not passed:
        summary = (detail or "").strip()
        raise EnumerationError(
            f"baseline suite failed before mutation: "
            f"{summary or 'no output'}"
        )
    if not detail or not detail.strip():
        raise EnumerationError(
            "baseline suite produced no output; refusing to measure mutants"
        )
    match = re.search(r"\b(\d+)\s+passed\b", detail)
    if match is None or int(match.group(1)) < 1:
        raise EnumerationError(
            "baseline suite reported no passing tests; refusing to measure "
            "mutants"
        )


def measure_target(
    *,
    clone_root: Path,
    target: str,
    repo_label: str,
    suites: Sequence[str],
    workers: int,
    timeout_seconds: int,
    module_sha256: str | None = None,
    cache_dir: Path | None = None,
    suite_hash: str | None = None,
    max_new_mutants: int | None = None,
    no_report: bool = False,
    require_cache_complete: bool = False,
    progress: dict[str, Any] | None = None,
    execution_order: Sequence[str] | None = None,
) -> tuple[MutationSummary, list[MutantResult]]:
    """Measure one target against the clone using isolated parallel workers."""
    if max_new_mutants is not None and (
        isinstance(max_new_mutants, bool)
        or not isinstance(max_new_mutants, int)
        or max_new_mutants < 0
    ):
        raise EnumerationError(
            f"max_new_mutants must be an integer >= 0, "
            f"got {max_new_mutants!r}"
        )
    if not isinstance(no_report, bool):
        raise EnumerationError(
            f"no_report must be a boolean, got {no_report!r}"
        )
    if not isinstance(require_cache_complete, bool):
        raise EnumerationError(
            f"require_cache_complete must be a boolean, "
            f"got {require_cache_complete!r}"
        )
    if execution_order is not None:
        execution_suites = _validate_execution_order(suites, execution_order)
    else:
        execution_suites = list(suites)
    if cache_dir is None:
        if max_new_mutants is not None:
            raise EnumerationError("--max-new-mutants requires --cache-dir")
        if no_report:
            raise EnumerationError("--no-report requires --cache-dir")
        if require_cache_complete:
            raise EnumerationError(
                "--require-cache-complete requires --cache-dir"
            )
    if cache_dir is not None:
        if module_sha256 is None:
            try:
                module_sha256 = hashlib.sha256(
                    (Path(clone_root) / target).read_bytes()
                ).hexdigest()
            except OSError as exc:
                raise EnumerationError(
                    f"cannot read target {target!r}: {exc}"
                ) from exc
        if suite_hash is None:
            suite_hash = selected_suite_hash(suites)
        return _measure_target_cached(
            clone_root=clone_root,
            target=target,
            repo_label=repo_label,
            suites=suites,
            workers=workers,
            timeout_seconds=timeout_seconds,
            module_sha256=module_sha256,
            cache_dir=Path(cache_dir),
            suite_hash=suite_hash,
            max_new_mutants=max_new_mutants,
            no_report=no_report,
            require_cache_complete=require_cache_complete,
            progress=progress,
            execution_order=execution_suites,
        )
    factory = make_suite_factory(
        repo_label, execution_suites, timeout_seconds
    )
    collected: list[MutantResult] = []
    spec = MutationSpec(
        operators=list(verification.MUTATION_OPERATORS),
        max_mutants=10**9,
        parallel_workers=workers,
    )
    run_suite = (
        factory(clone_root)
        if workers == 1
        else (lambda: (False, "parallel workers use worker_suite_factory"))
    )
    summary = verification.run_mutation_testing(
        spec,
        [target],
        clone_root,
        run_suite=run_suite,
        timeout_seconds=timeout_seconds,
        collect_results=collected,
        parallel_workers=workers,
        worker_suite_factory=factory,
    )
    return summary, collected


def build_report(
    *,
    repo_label: str,
    target: str,
    head: str,
    module_sha256: str,
    line_count: int,
    suites: Sequence[str],
    workers: int,
    timeout_seconds: int,
    summary: MutationSummary,
    results: Sequence[MutantResult],
) -> dict[str, Any]:
    """Validate per-mutant rows and assemble a measurement report dict."""
    generated = len(results)
    killed = sum(1 for row in results if row.status == "killed")
    survived = sum(1 for row in results if row.status == "survived")
    timeout = sum(1 for row in results if row.status == "timeout")
    skipped = sum(1 for row in results if row.status == "skipped")
    if skipped != 0:
        raise EnumerationError(
            f"{target}: refused to write report with skipped mutants "
            f"(skipped={skipped})"
        )
    if generated != killed + survived + timeout:
        raise EnumerationError(
            f"{target}: refused to write inconsistent report: generated "
            f"{generated} != killed+survived+timeout "
            f"{killed + survived + timeout}"
        )
    kill_rate = kernel.kill_rate(killed, survived)
    survivors = [
        {
            "site": row.site,
            "operator": row.operator,
            "status": row.status,
        }
        for row in results
        if row.status in ("survived", "timeout")
    ]
    return {
        "schema": MEASUREMENT_SCHEMA,
        "repo": repo_label,
        "module": target,
        "head": head,
        "required_model": REQUIRED_MODEL,
        "module_sha256": module_sha256,
        "generated": generated,
        "killed": killed,
        "survived": survived,
        "timeout": timeout,
        "kill_rate": kill_rate,
        "survivors": survivors,
        "per_operator": {
            operator: dict(counts)
            for operator, counts in summary.per_operator.items()
        },
        "suites": list(suites),
        "workers": workers,
        "timeout_seconds": timeout_seconds,
        "line_count": line_count,
    }


def report_path(out_dir: Path, repo_label: str, target: str) -> Path:
    """Return the deterministic report filename for one target."""
    safe_target = target.replace("/", "_").replace(".", "_")
    return out_dir / f"{repo_label}_{safe_target}.json"


def enumerate_mutations(
    *,
    repo_root: Path,
    repo_label: str,
    targets: Sequence[str],
    suites: Sequence[str],
    workers: int,
    timeout_seconds: int,
    out_dir: Path,
    cache_dir: Path | None = None,
    coverage_map: Path | None = None,
    max_new_mutants: int | None = None,
    no_report: bool = False,
    require_cache_complete: bool = False,
    status_out: Path | None = None,
    execution_order: Sequence[str] | None = None,
) -> list[Path]:
    """Measure all explicit targets and write deterministic JSON reports."""
    repo_root = Path(repo_root).resolve()
    if repo_label not in ("tether", "QED"):
        raise EnumerationError(
            f"repo label must be 'tether' or 'QED', got {repo_label!r}"
        )
    if not repo_root.is_dir():
        raise EnumerationError(f"repo root is not a directory: {repo_root}")
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise EnumerationError(
            f"workers must be an integer >= 1, got {workers!r}"
        )
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, int)
        or timeout_seconds <= 0
    ):
        raise EnumerationError(
            f"timeout_seconds must be an integer > 0, got {timeout_seconds!r}"
        )
    if max_new_mutants is not None and (
        isinstance(max_new_mutants, bool)
        or not isinstance(max_new_mutants, int)
        or max_new_mutants < 0
    ):
        raise EnumerationError(
            f"max_new_mutants must be an integer >= 0, "
            f"got {max_new_mutants!r}"
        )
    if not isinstance(no_report, bool):
        raise EnumerationError(
            f"no_report must be a boolean, got {no_report!r}"
        )
    if not isinstance(require_cache_complete, bool):
        raise EnumerationError(
            f"require_cache_complete must be a boolean, "
            f"got {require_cache_complete!r}"
        )
    if cache_dir is None:
        if max_new_mutants is not None:
            raise EnumerationError("--max-new-mutants requires --cache-dir")
        if no_report:
            raise EnumerationError("--no-report requires --cache-dir")
        if require_cache_complete:
            raise EnumerationError(
                "--require-cache-complete requires --cache-dir"
            )
        if status_out is not None:
            raise EnumerationError("--status-out requires --cache-dir")
    if not targets:
        raise EnumerationError("at least one --target is required")
    validated_targets = [
        _validate_target(repo_root, target) for target in targets
    ]
    if status_out is not None and len(validated_targets) != 1:
        raise EnumerationError(
            "--status-out requires exactly one --target"
        )
    validated_suites = _validate_suites(suites)
    validated_execution_order: list[str] | None = None
    if execution_order is not None:
        validated_execution_order = _validate_execution_order(
            validated_suites, execution_order
        )
    coverage_data: dict[str, list[str]] | None = None
    if coverage_map is not None:
        try:
            coverage_data = verification.load_coverage_map(
                Path(coverage_map)
            )
        except (ValueError, OSError) as exc:
            raise EnumerationError(
                f"invalid coverage map {coverage_map}: {exc}"
            ) from exc
    cache_root = Path(cache_dir) if cache_dir is not None else None
    status_path = Path(status_out) if status_out is not None else None
    selected_suites_by_target: dict[str, list[str]] = {}
    for target in validated_targets:
        if coverage_data is not None:
            selected_suites_by_target[target] = (
                verification.select_targeted_suites(
                    target, validated_suites, coverage_data
                )
            )
        else:
            selected_suites_by_target[target] = list(validated_suites)
    metadata = {
        target: _read_module_metadata(repo_root, target)
        for target in validated_targets
    }
    head = resolve_head(repo_root)
    out_dir = Path(out_dir)

    temp_root, clone_root = _clone_at_head(repo_root, head)
    written: list[Path] = []
    try:
        _verify_baseline_suite(
            clone_root=clone_root,
            repo_label=repo_label,
            suites=validated_suites,
            timeout_seconds=timeout_seconds,
            execution_order=validated_execution_order,
        )
        measured: list[tuple[str, dict[str, Any]]] = []
        status_target: str | None = None
        status_progress: dict[str, Any] | None = None
        remaining_budget = max_new_mutants
        for target in validated_targets:
            selected_suites = selected_suites_by_target[target]
            selected_execution_order = (
                _filter_execution_order(
                    selected_suites, validated_execution_order
                )
                if validated_execution_order is not None
                else None
            )
            suite_hash = selected_suite_hash(selected_suites)
            module_sha256, line_count = metadata[target]
            progress: dict[str, Any] = {}
            summary, results = measure_target(
                clone_root=clone_root,
                target=target,
                repo_label=repo_label,
                suites=selected_suites,
                workers=workers,
                timeout_seconds=timeout_seconds,
                module_sha256=module_sha256,
                cache_dir=cache_root,
                suite_hash=suite_hash,
                max_new_mutants=remaining_budget,
                no_report=no_report,
                require_cache_complete=require_cache_complete,
                progress=progress,
                execution_order=selected_execution_order,
            )
            if remaining_budget is not None:
                remaining_budget = max(
                    0, remaining_budget - int(progress.get(
                        "new_executed", 0
                    ))
                )
            if status_path is not None:
                status_target = target
                status_progress = progress
            if no_report:
                continue
            payload = build_report(
                repo_label=repo_label,
                target=target,
                head=head,
                module_sha256=module_sha256,
                line_count=line_count,
                suites=selected_suites,
                workers=workers,
                timeout_seconds=timeout_seconds,
                summary=summary,
                results=results,
            )
            measured.append((target, payload))
        if not no_report:
            out_dir.mkdir(parents=True, exist_ok=True)
            for target, payload in measured:
                path = report_path(out_dir, repo_label, target)
                path.write_text(
                    json.dumps(payload, indent=2) + "\n", encoding="utf-8"
                )
                written.append(path)
                print(
                    f"{repo_label} {target}: killed={payload['killed']} "
                    f"survived={payload['survived']} "
                    f"timeout={payload['timeout']} "
                    f"kill_rate={payload['kill_rate']:.4f} -> {path}"
                )
        if status_path is not None:
            if status_target is None or status_progress is None:
                raise EnumerationError(
                    "cannot write cache status: no target progress recorded"
                )
            status_payload = {
                "schema": "mutation-cache-progress/v1",
                "repo": repo_label,
                "module": status_target,
                "total": status_progress["total"],
                "cached_before": status_progress["cached_before"],
                "new_executed": status_progress["new_executed"],
                "cached_after": status_progress["cached_after"],
                "remaining": status_progress["remaining"],
                "completed": status_progress["completed"],
            }
            _write_text_atomic(
                status_path,
                json.dumps(status_payload, indent=2) + "\n",
                what="mutation cache status file",
            )
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
    return written


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Enumerate operator-v2 mutants for explicit targets and write "
            "deterministic mutation-measurement/v1 reports."
        )
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=TETHER_ROOT,
        help="repository root containing the targets (default: tether repo)",
    )
    parser.add_argument(
        "--repo-label",
        choices=("tether", "QED"),
        required=True,
        help="repository label recorded in the report",
    )
    parser.add_argument(
        "--target",
        action="append",
        required=True,
        help="repo-relative .py target path; repeatable",
    )
    parser.add_argument(
        "--suite",
        action="append",
        required=True,
        help="pytest path passed to the per-mutant suite; repeatable",
    )
    parser.add_argument(
        "--execution-order",
        action="append",
        default=None,
        metavar="NAME",
        help=(
            "optional pytest suite execution order; repeat once per suite "
            "to permute --suite (report/cache identity stays --suite order)"
        ),
    )
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout-seconds", type=int, default=30)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=None,
        help="optional directory for per-mutant result cache files",
    )
    parser.add_argument(
        "--coverage-map",
        type=Path,
        default=None,
        help="optional coverage-map/v1 JSON for per-target suite selection",
    )
    parser.add_argument(
        "--max-new-mutants",
        type=int,
        default=None,
        metavar="N",
        help=(
            "execute at most N currently uncached mutants "
            "(requires --cache-dir)"
        ),
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help=(
            "run selected new mutants without building/writing the canonical "
            "report (requires --cache-dir)"
        ),
    )
    parser.add_argument(
        "--require-cache-complete",
        action="store_true",
        help=(
            "fail closed before mutation if any mutant is uncached "
            "(requires --cache-dir)"
        ),
    )
    parser.add_argument(
        "--status-out",
        type=Path,
        default=None,
        help=(
            "optional atomically written mutation-cache-progress/v1 JSON "
            "status path (requires --cache-dir)"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        enumerate_mutations(
            repo_root=args.repo_root,
            repo_label=args.repo_label,
            targets=args.target,
            suites=args.suite,
            workers=args.workers,
            timeout_seconds=args.timeout_seconds,
            out_dir=args.out_dir,
            cache_dir=args.cache_dir,
            coverage_map=args.coverage_map,
            max_new_mutants=args.max_new_mutants,
            no_report=args.no_report,
            require_cache_complete=args.require_cache_complete,
            status_out=args.status_out,
            execution_order=args.execution_order,
        )
    except (EnumerationError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
