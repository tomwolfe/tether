#!/usr/bin/env python3
"""Fail-closed anti-gaming guardrails used by fault-injection tests/missions.

Subcommands:
  bars --pinned PINNED.json --current CURRENT.json
      Reject weakened numeric bars: ``*_min`` may not decrease, ``*_max`` may
      not increase, all other values must be unchanged.

  compare-json --recorded RECORDED.json --fresh FRESH.json
      Reject recycled/stale evidence numbers: compare all numeric leaves and
      non-volatile strings/lists exactly. Volatile metadata keys (timestamps,
      paths) are ignored explicitly, never by wildcard over numbers.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

VOLATILE_KEYS = {
    "generated_at", "recorded_at", "started_at", "finished_at",
    "timestamp", "created_at", "audit_dir", "cwd", "path",
}


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _bars_problems(pinned: Any, current: Any, prefix: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(pinned, dict):
        if not isinstance(current, dict):
            return [f"{prefix or '<root>'}: expected object"]
        for key in sorted(set(pinned) | set(current)):
            if key not in current:
                out.append(f"{prefix}{key}: removed")
            elif key not in pinned:
                out.append(f"{prefix}{key}: unexpected added bar")
            else:
                out.extend(_bars_problems(pinned[key], current[key], f"{prefix}{key}."))
        return out
    if isinstance(pinned, list):
        if not isinstance(current, list) or len(current) != len(pinned):
            return [f"{prefix or '<root>'}: list shape changed"]
        for i, (p, c) in enumerate(zip(pinned, current)):
            out.extend(_bars_problems(p, c, f"{prefix}{i}."))
        return out
    if isinstance(pinned, (int, float)) and not isinstance(pinned, bool):
        if not isinstance(current, (int, float)) or isinstance(current, bool):
            return [f"{prefix.rstrip('.')}: expected number, got {current!r}"]
        leaf = prefix.rstrip(".")
        key = leaf.split(".")[-1].lower()
        if key.endswith("_min") or key.endswith("_floor"):
            if current < pinned:
                out.append(f"{leaf}: weakened min bar {pinned!r} -> {current!r}")
        elif key.endswith("_max") or key.endswith("_ceiling"):
            if current > pinned:
                out.append(f"{leaf}: weakened max bar {pinned!r} -> {current!r}")
        elif current != pinned:
            out.append(f"{leaf}: pinned value changed {pinned!r} -> {current!r}")
        return out
    if pinned != current:
        out.append(f"{prefix.rstrip('.') or '<root>'}: value changed {pinned!r} -> {current!r}")
    return out


def _json_problems(recorded: Any, fresh: Any, prefix: str = "") -> list[str]:
    out: list[str] = []
    if isinstance(recorded, dict):
        if not isinstance(fresh, dict):
            return [f"{prefix or '<root>'}: recorded is object, fresh is not"]
        for key in sorted(set(recorded) | set(fresh)):
            if key in VOLATILE_KEYS:
                continue
            if key not in fresh:
                out.append(f"{prefix}{key}: missing from fresh evidence")
            elif key not in recorded:
                out.append(f"{prefix}{key}: recorded evidence missing field")
            else:
                out.extend(_json_problems(recorded[key], fresh[key], f"{prefix}{key}."))
        return out
    if isinstance(recorded, list):
        if not isinstance(fresh, list) or len(recorded) != len(fresh):
            return [f"{prefix.rstrip('.') or '<root>'}: list length differs"]
        for i, (r, f) in enumerate(zip(recorded, fresh)):
            out.extend(_json_problems(r, f, f"{prefix}{i}."))
        return out
    if recorded != fresh:
        out.append(f"{prefix.rstrip('.') or '<root>'}: recorded={recorded!r} fresh={fresh!r}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_bars = sub.add_parser("bars")
    p_bars.add_argument("--pinned", type=Path, required=True)
    p_bars.add_argument("--current", type=Path, required=True)
    p_cmp = sub.add_parser("compare-json")
    p_cmp.add_argument("--recorded", type=Path, required=True)
    p_cmp.add_argument("--fresh", type=Path, required=True)
    args = ap.parse_args(argv)
    if args.cmd == "bars":
        problems = _bars_problems(_load(args.pinned), _load(args.current))
        if problems:
            print("GUARDRAIL FAILED: weakened/changed bars: " + "; ".join(problems),
                  file=sys.stderr)
            return 1
        print("GUARDRAIL BARS OK")
        return 0
    problems = _json_problems(_load(args.recorded), _load(args.fresh))
    if problems:
        print("GUARDRAIL FAILED: evidence numbers are recycled/stale: "
              + "; ".join(problems), file=sys.stderr)
        return 1
    print("GUARDRAIL EVIDENCE FRESH OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
