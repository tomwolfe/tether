"""Deterministic covering test for tether.__main__."""
from __future__ import annotations

import runpy

import tether.cli


def test_main_entry_invokes_cli_app_once(monkeypatch) -> None:
    calls = []

    def recording_app(*args, **kwargs):
        calls.append((args, kwargs))

    monkeypatch.setattr(tether.cli, "app", recording_app)
    runpy.run_module("tether.__main__", run_name="__main__")
    assert len(calls) == 1
