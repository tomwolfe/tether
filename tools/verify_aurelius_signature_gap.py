#!/usr/bin/env python3
"""Fail-closed verification for ProjectAurelius kernel signature gap.

Asserts:
  * engine/aurelius_kernel.json carries a real sha256 signature (not placeholder);
  * the signature equals the canonical content hash of the kernel body;
  * load_kernel accepts the real kernel and rejects placeholder/missing/tampered
    signatures and non-object JSON;
  * the canonical digest changes when kernel content changes.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUR = ROOT / "ProjectAurelius"
sys.path.insert(0, str(AUR / "src"))

from aurelius.kernel_signature import (  # noqa: E402
    canonical_kernel_digest,
    load_kernel,
    verify_kernel_signature,
)


def _expect_raises(fn, label: str) -> None:
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {label}")


def main() -> int:
    kernel_path = AUR / "engine" / "aurelius_kernel.json"
    kernel = json.loads(kernel_path.read_text(encoding="utf-8"))
    sig = kernel.get("signature")
    assert isinstance(sig, str) and sig != "placeholder", f"placeholder/missing signature: {sig!r}"
    assert sig.startswith("sha256:"), f"signature is not a sha256 hash: {sig!r}"
    assert sig == canonical_kernel_digest(kernel), "signature does not match canonical kernel body"

    loaded = load_kernel(kernel_path)
    assert loaded["signature"] == sig

    # Hash must move on ANY body mutation.
    changed = copy.deepcopy(kernel)
    changed["validation_metrics"]["mae"] = float(changed["validation_metrics"]["mae"]) + 1e-9
    assert canonical_kernel_digest(changed) != sig, "digest did not change when body changed"
    changed_sig = copy.deepcopy(changed)
    changed_sig["signature"] = canonical_kernel_digest(changed_sig)
    assert load_kernel  # callable
    # A re-signed mutation verifies; the stale signature must fail closed.
    assert verify_kernel_signature(changed_sig) is changed_sig
    _expect_raises(lambda: verify_kernel_signature(changed), "stale signature")

    # Invalid signature states fail closed.
    for bad in ("placeholder", "", None, 123, "sha256:deadbeef"):
        bad_kernel = copy.deepcopy(kernel)
        if bad is None:
            bad_kernel.pop("signature", None)
        else:
            bad_kernel["signature"] = bad
        _expect_raises(lambda b=bad_kernel: verify_kernel_signature(b), f"signature={bad!r}")

    # Malformed / non-object JSON and missing files fail closed.
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "bad.json"
        p.write_text("[1, 2, 3]", encoding="utf-8")
        _expect_raises(lambda: load_kernel(p), "non-object JSON")
        p.write_text("not json", encoding="utf-8")
        try:
            load_kernel(p)
        except (ValueError, json.JSONDecodeError):
            pass
        else:
            raise AssertionError("invalid JSON must raise")
        _expect_raises(lambda: load_kernel(Path(td) / "missing.json"), "missing file")

    print("KERNEL SIGNATURE GAP CLOSED: real sha256 verified and tamper/stale/placeholder fail closed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
