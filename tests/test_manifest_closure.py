"""Behavioral closure tests for tether.manifest."""
from __future__ import annotations

import hashlib
from pathlib import Path

import tether.manifest as m

EXCLUDED_DIRS = [
    ".tether",
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    ".hg",
    ".svn",
    ".mypy_cache",
    ".pytest_cache",
]


def test_module_and_snapshot_docstrings_present() -> None:
    assert m.__doc__ and m.__doc__.strip()
    assert m.snapshot_manifest.__doc__ and m.snapshot_manifest.__doc__.strip()


def test_snapshot_excludes_each_excluded_directory(tmp_path: Path) -> None:
    for dirname in EXCLUDED_DIRS:
        d = tmp_path / dirname
        d.mkdir()
        (d / "ignored.txt").write_text("ignored", encoding="utf-8")
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")

    snap = m.snapshot_manifest(tmp_path)

    assert "keep.txt" in snap
    for dirname in EXCLUDED_DIRS:
        assert all(not key.startswith(dirname) for key in snap), dirname
        assert not any(
            Path(key).parts and Path(key).parts[0] == dirname for key in snap
        ), dirname


def test_snapshot_exact_hash_size_limit_boundary(tmp_path: Path) -> None:
    limit = 1024 * 1024
    large = tmp_path / "large.bin"
    edge = tmp_path / "edge.bin"
    small = tmp_path / "small.txt"
    large.write_bytes(b"\0" * limit)
    edge.write_bytes(b"\0" * (limit - 1))
    small.write_text("tiny", encoding="utf-8")

    snap = m.snapshot_manifest(tmp_path)

    assert snap["large.bin"][0] == limit
    assert isinstance(snap["large.bin"][1], int)
    assert not isinstance(snap["large.bin"][1], bool)

    assert snap["edge.bin"][0] == limit - 1
    edge_fp = snap["edge.bin"][1]
    assert isinstance(edge_fp, str)
    assert len(edge_fp) == 64
    assert edge_fp == hashlib.sha256(b"\0" * (limit - 1)).hexdigest()

    assert snap["small.txt"][0] == len("tiny")
    small_fp = snap["small.txt"][1]
    assert isinstance(small_fp, str)
    assert len(small_fp) == 64
    assert small_fp == hashlib.sha256(b"tiny").hexdigest()


def test_sha256_file_missing_path_returns_none(tmp_path: Path) -> None:
    assert m._sha256_file(tmp_path / "missing.bin") is None


def test_snapshot_skips_broken_symlink(tmp_path: Path) -> None:
    (tmp_path / "broken").symlink_to(tmp_path / "does-not-exist")
    (tmp_path / "keep.txt").write_text("keep", encoding="utf-8")

    snap = m.snapshot_manifest(tmp_path)

    assert "keep.txt" in snap
    assert "broken" not in snap


def test_snapshot_large_content_digest_matches_hashlib(tmp_path: Path) -> None:
    content = (b"tether-manifest-digest-payload-" * 6250)[:200 * 1024]
    p = tmp_path / "payload.bin"
    p.write_bytes(content)

    snap = m.snapshot_manifest(tmp_path)

    size, fp = snap["payload.bin"]
    assert size == len(content)
    assert isinstance(fp, str)
    assert fp == hashlib.sha256(content).hexdigest()
