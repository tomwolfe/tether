"""Pytest configuration for tests only."""
from pathlib import Path

import pytest

_INTEGRATION_FILES = {'test_main_entry.py', 'test_adapter_harness.py', 'test_git_state_guard.py', 'test_evidence_live_wiring.py', 'test_cleanroom.py', 'test_holdout_fault_generator.py', 'test_two_repo_review_context.py', 'test_ops_pipeline.py', 'test_two_repo_report.py', 'test_qed_tether_invariants.py', 'test_two_repo_cleanroom_gate.py', 'test_reader_straggler.py', 'test_workspace.py', 'test_recovery_strategy.py', 'test_two_repo_holdout_faults.py', 'test_adapters_cli.py', 'test_antigaming_fault_injection.py', 'test_enumerate_mutations.py', 'test_audit_system_state.py', 'test_mutation_killrate.py', 'test_recovery_integrity.py', 'test_opencode_tty_fail_closed.py', 'test_objective_evidence_generator.py'}
_LIVE_FILES = set()


def _tier_for(item):
    name = Path(str(item.fspath)).name
    if name in _LIVE_FILES:
        return "live"
    if name in _INTEGRATION_FILES:
        return "integration"
    return "fast"


def pytest_collection_modifyitems(config, items):
    for item in items:
        tier = _tier_for(item)
        if tier == "live":
            item.add_marker(pytest.mark.live)
        elif tier == "integration":
            item.add_marker(pytest.mark.integration)
        else:
            item.add_marker(pytest.mark.fast)
