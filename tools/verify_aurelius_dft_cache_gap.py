#!/usr/bin/env python3
"""Fail-closed verification for ProjectAurelius DFT cache NaN gap.

Asserts:
  * dft_cache.json parses strictly (no JSON NaN/Infinity tokens) and contains no
    non-finite value anywhere;
  * loading a cache containing a NaN raises ValueError (fail-closed) in both the
    DFTValidator cache loader and the geometry-cache reader;
  * valid caches still load, and a non-finite cache is never accepted silently.
"""
from __future__ import annotations

import json
import math
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AUR = ROOT / "ProjectAurelius"
sys.path.insert(0, str(AUR / "src"))

from aurelius.scoring.oracle.dft_validator import (  # noqa: E402
    DFTValidator,
    _read_geom_cache,
)


def _finite(value) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite(v) for v in value.values())
    if isinstance(value, list):
        return all(_finite(v) for v in value)
    return True


def _reject_constant(token: str):
    raise ValueError(f"non-finite JSON token: {token}")


def main() -> int:
    cache_path = AUR / "dft_cache.json"
    raw = cache_path.read_text(encoding="utf-8")
    # Strict JSON: NaN / Infinity are invalid JSON tokens and must be absent.
    parsed = json.loads(raw, parse_constant=_reject_constant)
    assert isinstance(parsed, dict), "dft_cache.json must be a JSON object"
    assert _finite(parsed), "dft_cache.json contains a non-finite value"
    # Never re-introduce a fabricated COC(=O)OC placeholder row.
    if "COC(=O)OC" in parsed:
        row = parsed["COC(=O)OC"]
        assert isinstance(row, dict), "cache row must be an object"
        assert _finite(row), "COC(=O)OC row contains NaN/Inf"

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        nan_cache = tmp / "nan_cache.json"
        nan_cache.write_text(
            '{"COC(=O)OC": {"dft_grounding_score": 0.5,'
            ' "dft_final_energy_eV": NaN, "dft_method": "x"}}',
            encoding="utf-8",
        )
        try:
            DFTValidator(cache_path=str(nan_cache))
        except ValueError:
            pass
        else:
            raise AssertionError("DFTValidator cache loader accepted a NaN value")

        try:
            _read_geom_cache(str(nan_cache))
        except ValueError:
            pass
        else:
            raise AssertionError("geometry cache reader accepted a NaN value")

        # Nested NaN in list/dict also rejected.
        nested = tmp / "nested_nan.json"
        nested.write_text('{"CCO": {"history": [1.0, Infinity]}}', encoding="utf-8")
        try:
            DFTValidator(cache_path=str(nested))
        except ValueError:
            pass
        else:
            raise AssertionError("nested non-finite cache value accepted")

        # Valid finite cache still loads with entries intact.
        good = tmp / "good_cache.json"
        good.write_text('{"CCO": {"homo_eV": -7.5, "lumo_eV": 0.5}}', encoding="utf-8")
        v = DFTValidator(cache_path=str(good))
        assert v.get_cache_size() == 1
        assert _read_geom_cache(str(good)) == {"CCO": {"homo_eV": -7.5, "lumo_eV": 0.5}}

        # Missing file still yields empty cache (no fabricated entries).
        assert DFTValidator(cache_path=str(tmp / "missing.json")).get_cache_size() == 0
        assert _read_geom_cache(str(tmp / "missing.json")) == {}

    print("DFT CACHE NaN GAP CLOSED: cache finite and NaN loaders fail closed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
