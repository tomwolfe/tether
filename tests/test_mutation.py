"""Mutation testing meta-verification (dogfood-22): generator, runner,
orchestration gating, telemetry, and docs."""
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tether.adapters.base import AgentAdapter, SessionInfo
from tether.audit import find_session_dir
from tether.mission import MissionError, load_mission
from tether.models import (
    AgentState,
    MutationSpec,
    MutationSummary,
    MutantResult,
    TetherConfig,
)
from tether.orchestrator import Orchestrator
from tether.verification import (
    MUTATION_OPERATORS,
    Mutant,
    generate_mutants,
    load_coverage_map,
    load_equivalent_registry,
    mutation_cache_key,
    run_mutation_testing,
    select_targeted_suites,
    summarize_mutation,
)


def py_cmd(code: str) -> str:
    return f"{sys.executable} -c '{code}'"


PASS_CMD = py_cmd("import sys; sys.exit(0)")


# ------------------------------------------- task 2: mutant generation


ALL_OPS_SOURCE = (
    "def f(a, b):\n"
    "    if a == b:\n"
    "        return True\n"
    "    x = a * b\n"
    "    y = not x\n"
    "    z = a < b\n"
    "    w = a - b\n"
    "    n = 1\n"
    "    s = \"hi\"\n"
    "    item = a[0:2]\n"
    "    try:\n"
    "        pass\n"
    "    except ValueError:\n"
    "        return 0\n"
    "    return z\n"
)


def test_every_operator_produces_valid_distinct_mutants():
    mutants = generate_mutants(
        ALL_OPS_SOURCE, list(MUTATION_OPERATORS), seed=7, max_mutants=100)
    assert {m.operator for m in mutants} == set(MUTATION_OPERATORS)
    for m in mutants:
        ast.parse(m.source)          # syntactically valid
        assert m.source != ALL_OPS_SOURCE
        assert ":" in m.site         # site points into the original


@pytest.mark.parametrize(("source, needle"), [
    ("x = a == b\n", "!="),
    ("x = a != b\n", "=="),
    ("x = a < b\n", ">="),
    ("x = a >= b\n", "<"),
    ("x = a <= b\n", ">"),
    ("x = a > b\n", "<="),
])
def test_negate_compare_swaps(source, needle):
    (m,) = generate_mutants(source, ["negate_compare"], seed=1, max_mutants=10)
    assert m.operator == "negate_compare"
    assert needle in m.source


@pytest.mark.parametrize(("source, needle"), [
    ("flag = True\n", "flag = False"),
    ("flag = False\n", "flag = True"),
    ("y = not x\n", "y = x"),
])
def test_flip_bool_swaps(source, needle):
    (m,) = generate_mutants(source, ["flip_bool"], seed=1, max_mutants=10)
    assert needle in m.source


@pytest.mark.parametrize(("source, needle"), [
    ("y = a + b\n", "a - b"),
    ("y = a - b\n", "a + b"),
    ("y = a * b\n", "a / b"),
    ("y = a / b\n", "a * b"),
])
def test_arithmetic_swaps(source, needle):
    (m,) = generate_mutants(source, ["arithmetic"], seed=1, max_mutants=10)
    assert needle in m.source


def test_break_return_makes_return_none():
    source = "def f():\n    return 42\n"
    (m,) = generate_mutants(source, ["break_return"], seed=1, max_mutants=10)
    assert "return None" in m.source
    ast.parse(m.source)


@pytest.mark.parametrize(("source, expected"), [
    ("x = 1\n", "x = 2"),
    ("x = 2.5\n", "x = 3.5"),
])
def test_constant_perturbation_shifts_numeric(source, expected):
    (m,) = generate_mutants(source, ["constant_perturbation"], seed=1,
                            max_mutants=10)
    assert m.operator == "constant_perturbation"
    assert m.source == expected
    ast.parse(m.source)


def test_constant_perturbation_ignores_bool():
    assert generate_mutants("x = True\n", ["constant_perturbation"],
                            seed=1, max_mutants=10) == []


@pytest.mark.parametrize(("source, expected"), [
    ("x = a < b\n", "x = a <= b"),
    ("x = a <= b\n", "x = a < b"),
    ("x = a > b\n", "x = a >= b"),
    ("x = a >= b\n", "x = a > b"),
])
def test_boundary_shift_toggles_strictness(source, expected):
    (m,) = generate_mutants(source, ["boundary_shift"], seed=1,
                            max_mutants=10)
    assert m.operator == "boundary_shift"
    assert m.source == expected
    ast.parse(m.source)


@pytest.mark.parametrize(("source, expected"), [
    ("y = a + b\n", "y = b + a"),
    ("y = a - b\n", "y = b - a"),
    ("y = a * b\n", "y = b * a"),
    ("y = a / b\n", "y = b / a"),
    ("y = a // b\n", "y = b // a"),
    ("y = a % b\n", "y = b % a"),
    ("y = a ** b\n", "y = b ** a"),
])
def test_swap_operands_reverses_order(source, expected):
    (m,) = generate_mutants(source, ["swap_operands"], seed=1,
                            max_mutants=10)
    assert m.operator == "swap_operands"
    assert m.source == expected
    ast.parse(m.source)


@pytest.mark.parametrize(("source, expected"), [
    ("def f():\n    x = 1\n    return x\n",
     "def f():\n    return x"),
    ("def f():\n    x: int = 1\n    return x\n",
     "def f():\n    return x"),
    ("def f():\n    x += 1\n    return x\n",
     "def f():\n    return x"),
    ("def f():\n    side_effect()\n    return 1\n",
     "def f():\n    return 1"),
])
def test_statement_deletion_removes_direct_body_statement(source, expected):
    (m,) = generate_mutants(source, ["statement_deletion"], seed=1,
                            max_mutants=10)
    assert m.operator == "statement_deletion"
    assert m.source == expected
    ast.parse(m.source)


def test_statement_deletion_injects_pass_for_empty_suite():
    source = "def f():\n    x = 1\n"
    (m,) = generate_mutants(source, ["statement_deletion"], seed=1,
                            max_mutants=10)
    assert m.source == "def f():\n    pass"
    ast.parse(m.source)
    guarded = "if flag:\n    value = 1\n"
    (m2,) = generate_mutants(guarded, ["statement_deletion"], seed=1,
                             max_mutants=10)
    assert m2.source == "if flag:\n    pass"
    ast.parse(m2.source)


@pytest.mark.parametrize(("source, expected"), [
    ("x = 'hello'\n", "x = ''"),
    ("x = ''\n", "x = 'mutated'"),
])
def test_string_literal_mutation(source, expected):
    (m,) = generate_mutants(source, ["string_literal"], seed=1,
                            max_mutants=10)
    assert m.operator == "string_literal"
    assert m.source == expected
    ast.parse(m.source)


@pytest.mark.parametrize(("source, expected"), [
    ("y = x[1:2]\n", "y = x[1]"),
    ("y = x[:2]\n", "y = x[0]"),
    ("y = x[:]\n", "y = x[0]"),
])
def test_slice_index_collapses_slice(source, expected):
    (m,) = generate_mutants(source, ["slice_index"], seed=1, max_mutants=10)
    assert m.operator == "slice_index"
    assert m.source == expected
    ast.parse(m.source)


def test_exception_handler_swallows_with_pass():
    source = (
        "try:\n"
        "    run()\n"
        "except ValueError as e:\n"
        "    handle(e)\n"
    )
    (m,) = generate_mutants(source, ["exception_handler"], seed=1,
                            max_mutants=10)
    assert m.operator == "exception_handler"
    assert "except ValueError as e:\n    pass" in m.source
    ast.parse(m.source)


def test_compare_produces_both_negate_and_boundary_sites():
    source = "x = a < b\n"
    mutants = generate_mutants(
        source, ["negate_compare", "boundary_shift"], seed=1, max_mutants=10)
    assert [m.operator for m in mutants] == \
        ["negate_compare", "boundary_shift"]
    assert {m.source for m in mutants} == {"x = a >= b", "x = a <= b"}
    for m in mutants:
        ast.parse(m.source)


def test_binop_produces_both_arithmetic_and_swap_sites():
    source = "x = a + b\n"
    mutants = generate_mutants(
        source, ["arithmetic", "swap_operands"], seed=1, max_mutants=10)
    assert [m.operator for m in mutants] == \
        ["arithmetic", "swap_operands"]
    assert {m.source for m in mutants} == {"x = a - b", "x = b + a"}
    for m in mutants:
        ast.parse(m.source)


def test_default_all_includes_all_eleven_operators(tmp_path):
    assert MUTATION_OPERATORS == (
        "negate_compare", "flip_bool", "arithmetic", "break_return",
        "constant_perturbation", "boundary_shift", "swap_operands",
        "statement_deletion", "string_literal", "slice_index",
        "exception_handler",
    )
    (tmp_path / "all.py").write_text(ALL_OPS_SOURCE, encoding="utf-8")
    results: list[MutantResult] = []
    run_mutation_testing(
        MutationSpec(enabled=True, max_mutants=100), ["all.py"], tmp_path,
        lambda: (True, ""), collect_results=results)
    assert {r.operator for r in results} == set(MUTATION_OPERATORS)
    for r in results:
        assert r.site and r.file == "all.py"


def test_determinism_same_seed_same_mutants_and_cap():
    big = "\n".join(f"x{i} = a{i} * b{i}" for i in range(40)) + "\n"
    first = generate_mutants(big, ["arithmetic"], seed=123, max_mutants=5)
    second = generate_mutants(big, ["arithmetic"], seed=123, max_mutants=5)
    assert first == second
    assert len(first) == 5                      # capped deterministically
    uncapped = generate_mutants(big, ["arithmetic"], seed=123, max_mutants=1000)
    assert len(uncapped) == 40                  # one mutant per site
    assert [m.site for m in uncapped] == \
        [m.site for m in generate_mutants(big, ["arithmetic"],
                                          seed=999, max_mutants=1000)]


def test_unparseable_source_yields_no_mutants_and_unknown_op_raises():
    assert generate_mutants("def f(:\n", ["flip_bool"], seed=1,
                            max_mutants=5) == []
    with pytest.raises(ValueError):
        generate_mutants("x = 1\n", ["nope"], seed=1, max_mutants=5)


# -------------------------------------- task 2: classification + kill rate

KILLABLE = "flag = True\nvalue = 1 <= 2\ndef f():\n    return value\n"


def _spec(**kw) -> MutationSpec:
    return MutationSpec(enabled=True, **kw)


def _project(tmp_path):
    p = tmp_path / "mod.py"
    p.write_text(KILLABLE, encoding="utf-8")
    return p


def test_killed_survived_classification_and_kill_rate_math(tmp_path):
    p = _project(tmp_path)
    answers = iter([
        (True, ""), (False, "boom"), (False, "bang"),
        (False, ""), (False, ""), (False, ""), (False, ""), (False, ""),
    ])
    collected: list[Mutant] = []
    summary = run_mutation_testing(
        _spec(), ["mod.py"], tmp_path,
        lambda: next(answers), 600, collect_results=collected)
    assert p.read_bytes() == KILLABLE.encode()      # restored
    assert summary.total == 8
    assert summary.killed == 7
    assert summary.survived == 1
    assert summary.kill_rate == round(7 / 8, 4)
    assert summary.per_file == {
        "mod.py": {"killed": 7, "survived": 1, "timeout": 0}}
    assert len(collected) == 8
    assert [r.status for r in collected[:3]] == \
        ["survived", "killed", "killed"]
    assert collected[1].detail == "boom"


def test_crashing_suite_counts_as_killed_and_still_restores(tmp_path):
    p = _project(tmp_path)

    def suite():
        raise RuntimeError("suite exploded")

    summary = run_mutation_testing(_spec(), ["mod.py"], tmp_path, suite, 600)
    assert summary.killed == summary.total > 0
    assert summary.kill_rate == 1.0
    assert p.read_bytes() == KILLABLE.encode()


def test_no_targets_gives_zero_summary_without_running_suite(tmp_path):
    calls = []
    summary = run_mutation_testing(
        _spec(), [], tmp_path, lambda: calls.append(1) or (True, ""), 600)
    assert calls == []
    assert summary.model_dump() == {
        "total": 0, "killed": 0, "survived": 0, "timeout": 0, "skipped": 0,
        "cache_hits": 0, "kill_rate": 0.0, "per_file": {},
        "per_operator": {}, "target_source": "changed"}


def test_only_py_changed_files_mutated_and_tether_excluded(tmp_path):
    p = _project(tmp_path)
    (tmp_path / "notes.txt").write_text("flag = True\n", encoding="utf-8")
    tethered = tmp_path / ".tether" / "sneaky.py"
    tethered.parent.mkdir(exist_ok=True)
    tethered.write_text(KILLABLE, encoding="utf-8")
    before = (p.read_bytes(), (tmp_path / "notes.txt").read_bytes(),
              tethered.read_bytes())
    seen: list[str] = []

    def suite():
        seen.append(p.read_text())
        return False, ""

    summary = run_mutation_testing(
        _spec(), ["mod.py", "notes.txt", ".tether/sneaky.py"],
        tmp_path, suite, 600)
    assert summary.total > 0
    assert set(summary.per_file) == {"mod.py"}
    assert seen and all(s != KILLABLE for s in seen)   # real mutants ran
    assert (p.read_bytes(), (tmp_path / "notes.txt").read_bytes(),
            tethered.read_bytes()) == before           # tree byte-identical


def test_unparseable_py_file_is_skipped(tmp_path):
    bad = tmp_path / "broken.py"
    bad.write_text("def f(:\n", encoding="utf-8")
    summary = run_mutation_testing(
        _spec(), ["broken.py"], tmp_path, lambda: (True, ""), 600)
    assert summary.skipped == 1
    assert summary.total == 1
    assert summary.kill_rate == 0.0


# --------------------------------- task: operator-facing mutation telemetry


def _survivor(file: str, operator: str, site: str) -> MutantResult:
    return MutantResult(file=file, operator=operator, site=site,
                        status="survived")


def test_summarize_mutation_states_percentage_threshold_and_survivors():
    summary = MutationSummary(
        total=3, killed=1, survived=2,
        kill_rate=round(1 / 3, 4),
        per_file={"mod.py": {"killed": 1, "survived": 2}})
    mutants = [
        _survivor("mod.py", "flip_bool", "1:6"),
        _survivor("mod.py", "negate_compare", "3:8"),
        MutantResult(file="mod.py", operator="arithmetic", site="5:10",
                     status="killed"),
    ]
    passed, text = summarize_mutation(summary, mutants, fail_below=0.5)
    assert passed is False
    assert "33%" in text                      # (a) measured kill rate as pct
    assert "1/3" in text                      #     with killed/total counts
    assert "kill_rate" in text                #     exact metric preserved
    assert "fail_below 0.5" in text           # (b) configured threshold
    assert "mod.py:1:6 [flip_bool]" in text   # (c) surviving identifiers
    assert "mod.py:3:8 [negate_compare]" in text
    assert "mod.py:5:10 [arithmetic]" not in text  # killed ones not listed


def test_summarize_mutation_advisory_when_fail_below_unset():
    summary = MutationSummary(total=2, survived=2, kill_rate=0.0)
    passed, text = summarize_mutation(summary, [
        _survivor("m.py", "flip_bool", "1:6")])
    assert passed is True                     # advisory never gates
    assert "advisory" in text.lower()
    assert "no fail_below configured" in text
    assert "0%" in text
    assert "m.py:1:6 [flip_bool]" in text


def test_summarize_mutation_caps_survivor_display():
    summary = MutationSummary(total=7, survived=7, kill_rate=0.0)
    mutants = [_survivor(f"f{i}.py", "flip_bool", f"{i}:0")
               for i in range(7)]
    _, text = summarize_mutation(summary, mutants, fail_below=0.9)
    assert "+2 more" in text
    assert all(f"f{i}.py" in text for i in range(5))   # first five shown
    assert "f5.py" not in text and "f6.py" not in text # rest truncated


def test_summarize_mutation_passes_when_meeting_gate():
    summary = MutationSummary(total=4, killed=4, kill_rate=1.0)
    passed, text = summarize_mutation(summary, [], fail_below=0.9)
    assert passed is True
    assert "100%" in text
    assert "fail_below 0.9" in text
    assert "(none)" in text                   # no survivors to act on


def test_summarize_mutation_zero_denominator_never_gates():
    # Deliberate: a mission with no mutable target has nothing to mutate, so
    # it must not be failed for that.
    summary = MutationSummary(total=1, skipped=1, kill_rate=0.0)
    passed, text = summarize_mutation(summary, [], fail_below=0.5)
    assert passed is True
    assert "no mutants ran" in text


def test_zero_mutants_never_claims_the_floor_was_met():
    # The verdict above is permissive on purpose; the sentence was not. It
    # used to fall through to "meets fail_below 0.5" while reporting a kill
    # rate of 0.0 with nothing measured behind it, so a hollow run read as a
    # confirmed pass. The floor is now reported as unmeasured.
    summary = MutationSummary(total=1, skipped=1, kill_rate=0.0)
    passed, text = summarize_mutation(summary, [], fail_below=0.5)
    assert passed is True
    assert "meets fail_below" not in text
    assert "UNMEASURED" in text
    assert "neither met nor missed" in text


# ------------------------------------------- task 1: mission validation


def _write_mission(tmp_path, body):
    p = tmp_path / "m.yaml"
    p.write_text(body, encoding="utf-8")
    return load_mission(p)


def test_absent_mutation_defaults_to_none(tmp_path):
    m = _write_mission(tmp_path, "mission:\n  name: m\n  goal: g\n")
    assert m.verification.mutation is None


def test_full_mutation_block_parses(tmp_path):
    m = _write_mission(tmp_path, (
        "mission:\n  name: m\n  goal: g\n"
        "verification:\n"
        "  mutation:\n"
        "    enabled: true\n"
        "    operators: [negate_compare, flip_bool]\n"
        "    max_mutants: 5\n"
        "    fail_below: 0.5\n"
    ))
    spec = m.verification.mutation
    assert spec is not None
    assert spec.enabled is True
    assert spec.operators == ["negate_compare", "flip_bool"]
    assert spec.max_mutants == 5
    assert spec.fail_below == 0.5


@pytest.mark.parametrize("block", [
    "  mutation: oops\n",                        # not a mapping
    "  mutation:\n    operators: [nope]\n",      # unknown operator
    "  mutation:\n    operators: flat\n",        # operators not a list
    "  mutation:\n    max_mutants: 0\n",         # non-positive cap
    "  mutation:\n    max_mutants: true\n",      # bool is not an int
    "  mutation:\n    fail_below: 1.5\n",        # out of range
    "  mutation:\n    fail_below: high\n",       # not numeric
    "  mutation:\n    enabled: yes-please\n",    # not a boolean
    "  mutation:\n    unknow: 1\n",              # typo'd key must not no-op
    "  mutation:\n    baseline_targets: x.py\n",  # not a list
    "  mutation:\n    baseline_targets: [42]\n",  # not strings
])
def test_invalid_mutation_raises_mission_error(tmp_path, block):
    text = ("mission:\n  name: m\n  goal: g\nverification:\n" + block)
    with pytest.raises(MissionError):
        _write_mission(tmp_path, text)


# ------------------------------------- task 3: orchestration + gating


class WriterAdapter(AgentAdapter):
    """Completed sends that drop files into the project (no git commits)."""

    name = "writer"
    verified = True

    def __init__(self, writes):
        super().__init__({})
        self.writes = writes

    def is_available(self):
        return True, ""

    def start_session(self, project_dir, session_id):
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def send(self, prompt, session):
        for rel, content in self.writes.items():
            path = Path(session.project_dir) / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return AgentState(status="completed", logs="out")

    def cancel(self, session):
        pass


class CommittingAdapter(WriterAdapter):
    """Writer that also commits, so a git fixture ends clean pre-verify."""

    def send(self, prompt, session):
        super().send(prompt, session)
        subprocess.run(["git", "add", "."], cwd=session.project_dir, check=True)
        # Best-effort: identical rewrite => nothing to commit => rc 1.
        subprocess.run(["git", "commit", "-qm", "agent change"],
                       cwd=session.project_dir, check=False)
        return AgentState(status="completed", logs="out")


def _mission_text(commands, mutation="", max_attempts=1):
    mutation_block = f"{mutation}\n" if mutation else ""
    return (
        "mission:\n  name: m\n  goal: g\n"
        f"verification:\n  commands:\n    - {commands}\n{mutation_block}"
        + f"recovery:\n  max_attempts: {max_attempts}\nadapter: mock\n"
    )


def _run(tmp_path, adapter, text):
    mp = tmp_path / "m.yaml"
    mp.write_text(text, encoding="utf-8")
    cfg = TetherConfig(audit_dir=".tether/sessions")
    return Orchestrator(adapter, cfg, tmp_path).run(load_mission(mp))


MUTATION_ON = ("  mutation:\n    enabled: true")


def test_fail_below_gate_fails_attempt_on_zero_kill_rate(tmp_path):
    adapter = WriterAdapter({"mod.py": "flag = True\n"})
    report = _run(tmp_path, adapter, _mission_text(
        PASS_CMD, MUTATION_ON + "\n    fail_below: 0.5"))
    assert report["status"] == "failed"
    summary = report["mutation"]
    assert summary["killed"] == 0 and summary["survived"] > 0
    assert summary["kill_rate"] == 0.0
    assert any("kill_rate" in s and "fail_below" in s
               for s in report["next_steps"])
    gate_step = next(s for s in report["next_steps"]
                     if "kill_rate" in s and "fail_below" in s)
    assert "0%" in gate_step                  # measured kill rate as pct
    session = find_session_dir(
        tmp_path, ".tether/sessions", report["session_id"])
    detail = json.loads(
        (session / "verification" / "mutation.json").read_text("utf-8"))
    assert detail and all(d["status"] == "survived" for d in detail)
    first = detail[0]
    assert (f"{first['file']}:{first['site']} [{first['operator']}]"
            in gate_step)                     # surviving mutant identified
    events = [json.loads(line) for line
              in (session / "events.jsonl").read_text("utf-8").splitlines()]
    assert any(e.get("kind") == "mutation" for e in events)


def test_advisory_mode_never_fails_despite_low_kill_rate(tmp_path):
    adapter = WriterAdapter({"mod.py": "flag = True\n"})
    report = _run(tmp_path, adapter, _mission_text(PASS_CMD, MUTATION_ON))
    assert report["status"] == "success"
    assert report["mutation"]["survived"] > 0
    assert report["mutation"]["kill_rate"] == 0.0


def test_strong_suite_passes_fail_below_gate(tmp_path):
    # Every mutant breaks the asserted behavior, so all are killed.
    cmd = py_cmd(
        "import mod; assert mod.flag; assert mod.check(0); "
        "assert mod.check(1); assert not mod.check(2)")
    adapter = WriterAdapter({
        "mod.py": "flag = True\ndef check(v):\n    return v <= 1\n"})
    report = _run(tmp_path, adapter, _mission_text(
        cmd, MUTATION_ON + "\n    fail_below: 0.9"))
    assert report["status"] == "success", report["next_steps"]
    assert report["mutation"]["killed"] > 0
    assert report["mutation"]["kill_rate"] == 1.0


def test_default_off_leaves_report_unchanged(tmp_path):
    adapter = WriterAdapter({"mod.py": "flag = True\n"})
    report = _run(tmp_path, adapter, _mission_text(PASS_CMD))
    assert report["status"] == "success"
    assert "mutation" not in report


def test_dry_run_records_mutation_as_skipped(tmp_path):
    adapter = WriterAdapter({"mod.py": "flag = True\n"})
    mp = tmp_path / "m.yaml"
    mp.write_text(_mission_text(PASS_CMD, MUTATION_ON), encoding="utf-8")
    cfg = TetherConfig(audit_dir=".tether/sessions", dry_run=True)
    report = Orchestrator(adapter, cfg, tmp_path).run(load_mission(mp))
    assert report["status"] == "success"
    assert report["mutation"]["total"] == 0
    session = find_session_dir(
        tmp_path, ".tether/sessions", report["session_id"])
    assert not (session / "verification" / "mutation.json").exists()
    events = [json.loads(line) for line
              in (session / "events.jsonl").read_text("utf-8").splitlines()]
    skipped = [e for e in events if e.get("kind") == "mutation"]
    assert skipped and skipped[-1].get("status") == "skipped"


def test_mutation_targets_respect_sandbox_globs(tmp_path):
    text = (
        "mission:\n  name: m\n  goal: g\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n{MUTATION_ON}\n"
        "allowed_paths:\n  - src/**\n"
        "forbidden_paths:\n  - src/secret.py\n"
        "adapter: mock\n"
    )
    mp = tmp_path / "m.yaml"
    mp.write_text(text, encoding="utf-8")
    orch = Orchestrator(
        WriterAdapter({}), TetherConfig(audit_dir=".tether/sessions"),
        tmp_path)
    targets = orch._mutation_targets(
        load_mission(mp),
        ["src/ok.py", "mod.py", "notes.txt",
         "src/secret.py", ".tether/x.py"])
    # Only allowed, non-forbidden .py files are ever mutated.
    assert targets == ["src/ok.py"]


def test_git_fixture_tree_clean_after_mutation_run(tmp_path):
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.com"],
                   cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "t"],
                   cwd=tmp_path, check=True)
    (tmp_path / "mod.py").write_text("base = 0\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(".tether/\n", encoding="utf-8")
    mp = tmp_path / "m.yaml"
    mp.write_text(_mission_text(PASS_CMD, MUTATION_ON), encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "commit", "-qm", "init"],
                   check=True)
    adapter = CommittingAdapter({"mod.py": "flag = True\n"})
    cfg = TetherConfig(audit_dir=".tether/sessions")
    report = Orchestrator(adapter, cfg, tmp_path).run(load_mission(mp))
    assert report["status"] == "success"
    assert report["mutation"]["total"] > 0
    # Byte-identical tree: the committed agent change is intact and mutation
    # testing restored every mutant it wrote.
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=tmp_path,
        capture_output=True, text=True, check=True).stdout
    assert status.strip() == ""
    assert (tmp_path / "mod.py").read_text(encoding="utf-8") == "flag = True\n"


# ------------------------------------------ task 4: telemetry + docs


def test_stats_and_json_carry_mutation_summary(tmp_path):
    from typer.testing import CliRunner

    from tether.cli import app
    runner = CliRunner()
    adapter = WriterAdapter({"mod.py": "flag = True\n"})
    report = _run(tmp_path, adapter, _mission_text(PASS_CMD, MUTATION_ON))
    assert report["status"] == "success"

    rj = runner.invoke(app, ["sessions", "stats", "--json",
                             "--project-dir", str(tmp_path)])
    assert rj.exit_code == 0, rj.output
    data = json.loads(rj.output)
    assert data["mutation"]["sessions_reporting"] == 1
    assert data["mutation"]["survived"] > 0
    assert data["mutation"]["kill_rate"] == 0.0

    rh = runner.invoke(app, ["sessions", "stats",
                             "--project-dir", str(tmp_path)])
    assert rh.exit_code == 0, rh.output
    assert "Mutation:" in rh.output
    assert "kill_rate" in rh.output


def test_stats_human_output_unchanged_without_mutation_sessions(tmp_path):
    from typer.testing import CliRunner

    from tether.cli import app
    runner = CliRunner()
    report = _run(tmp_path, WriterAdapter({}), _mission_text(PASS_CMD))
    assert report["status"] == "success"

    rj = runner.invoke(app, ["sessions", "stats", "--json",
                             "--project-dir", str(tmp_path)])
    assert rj.exit_code == 0, rj.output
    data = json.loads(rj.output)
    assert data["mutation"] == {
        "sessions_reporting": 0, "killed": 0, "survived": 0,
        "skipped": 0, "kill_rate": 0.0}

    rh = runner.invoke(app, ["sessions", "stats",
                             "--project-dir", str(tmp_path)])
    assert rh.exit_code == 0, rh.output
    assert "Mutation:" not in rh.output
    assert "kill_rate" not in rh.output


def test_readme_documents_mutation_testing():
    repo_root = Path(__file__).resolve().parent.parent
    readme = (repo_root / "README.md").read_text(encoding="utf-8")
    verification = readme.split("## Verification", 1)[1].split("## Dry-run")[0]
    assert "Mutation testing" in verification
    assert "mutation" in verification.lower()
    assert "kill_rate" in verification
    assert "negate_compare" in verification
    limitations = readme.split("## Current limitations", 1)[1]
    assert "Python-only" in limitations
    assert "advisory by default" in limitations


def test_mutation_baseline_targets_when_nothing_changed(tmp_path):
    from tether.models import MutationSpec
    from tether.orchestrator import Orchestrator
    from tether.models import TetherConfig
    from tether.adapters.mock import MockAdapter
    orch = Orchestrator(MockAdapter(), TetherConfig(), tmp_path)
    mission = type("M", (), {"allowed_paths": None, "forbidden_paths": None})()
    spec = MutationSpec(enabled=True,
                        baseline_targets=["../VeriTrial/scripts/a.py", "notes.txt"])
    assert orch._mutation_targets(mission, [], spec) == \
        ["../VeriTrial/scripts/a.py"]
    # Changed files win whenever any survive filtering.
    assert orch._mutation_targets(mission, ["src/b.py"], spec) == ["src/b.py"]
    # No spec, no changed => still empty (old behavior preserved).
    assert orch._mutation_targets(mission, []) == []


def test_sibling_prefixed_changed_file_is_respelled_not_dropped(tmp_path):
    """A change living ONLY in a sibling repo must stay a mutation target.

    The room root is the tether checkout, so the changed-file spelling
    `VeriTrial/src/x.py` does not resolve against it. Dropping it leaves the
    mutation tier with nothing readable: every entry is `skipped`, and since
    `denominator = killed + survived` the summary reports `kill_rate = 0.0` --
    "no mutants ran", which measures nothing about the change under test.

    The correct room spelling is `../VeriTrial/src/x.py`, the same form the
    mission's own `baseline_targets` already use.
    """
    from tether.orchestrator import Orchestrator
    from tether.models import TetherConfig
    from tether.adapters.mock import MockAdapter

    # The room root IS the tether checkout; siblings sit BESIDE it.
    room = tmp_path / "tether"
    room.mkdir()
    sibling = tmp_path / "VeriTrial" / "src"
    sibling.mkdir(parents=True)
    (sibling / "x.py").write_text("v = 1\n", encoding="utf-8")

    orch = Orchestrator(MockAdapter(), TetherConfig(), room)
    mission = type("M", (), {"allowed_paths": None, "forbidden_paths": None,
                             "workspace_repos": ["../VeriTrial"]})()

    changed = ["VeriTrial/src/x.py"]
    assert orch._mutation_targets(mission, changed) == ["../VeriTrial/src/x.py"], (
        "the sibling-only target was dropped instead of respelled, so the "
        "mutation tier would score every mutant `skipped` and report "
        "kill_rate 0.0 without running a single mutant")

    # It must actually be readable at its new spelling -- that is the whole
    # point of respelling it.
    assert (room / "../VeriTrial/src/x.py").exists()


def test_sibling_rewrite_fails_open(tmp_path):
    """A missing sibling path, or an undeclared repo, is NOT rewritten away."""
    from tether.orchestrator import Orchestrator
    from tether.models import TetherConfig
    from tether.adapters.mock import MockAdapter

    room = tmp_path / "tether"
    room.mkdir()
    (tmp_path / "VeriTrial" / "src").mkdir(parents=True)
    (tmp_path / "Other").mkdir()

    orch = Orchestrator(MockAdapter(), TetherConfig(), room)

    # Declared repo, but the file does not exist there: still attempted, so it
    # is still reported as `unreadable` rather than silently swallowed.
    mission_ok = type("M", (), {"allowed_paths": None, "forbidden_paths": None,
                                "workspace_repos": ["../VeriTrial"]})()
    assert orch._mutation_targets(mission_ok, ["VeriTrial/src/nope.py"]) == \
        ["VeriTrial/src/nope.py"]

    # File exists, but the repo is not a declared workspace repo: the `../`
    # rewrite must not fire, or an unrelated sibling would get mutated.
    (tmp_path / "Other" / "y.py").write_text("v = 1\n", encoding="utf-8")
    mission_none = type("M", (), {"allowed_paths": None,
                                  "forbidden_paths": None})()
    assert orch._mutation_targets(mission_none, ["Other/y.py"]) == ["Other/y.py"]


def test_sibling_duplicate_is_still_dropped(tmp_path):
    """The pre-existing duplicate case must keep behaving exactly as before."""
    from tether.orchestrator import Orchestrator
    from tether.models import TetherConfig
    from tether.adapters.mock import MockAdapter

    room = tmp_path / "tether"
    (room / "scripts").mkdir(parents=True)
    (room / "scripts" / "audit_system_state.py").write_text(
        "v = 1\n", encoding="utf-8")

    orch = Orchestrator(MockAdapter(), TetherConfig(), room)
    mission = type("M", (), {"allowed_paths": None, "forbidden_paths": None,
                             "workspace_repos": ["../QED", "../VeriTrial",
                                                 "../tether"]})()
    # Both spellings present and the bare one resolves: the prefixed form is a
    # provable duplicate and is dropped, NOT respelled to `../tether/...`.
    assert orch._mutation_targets(
        mission,
        ["scripts/audit_system_state.py", "tether/scripts/audit_system_state.py"],
    ) == ["scripts/audit_system_state.py"]


def test_mutation_baseline_targets_parsed(tmp_path):
    text = ("mission:\n  name: m\n  goal: g\nverification:\n"
            "  mutation:\n"
            "    enabled: true\n"
            "    max_mutants: 6\n"
            "    fail_below: 0.8\n"
            "    baseline_targets:\n"
            "      - ../VeriTrial/scripts/a.py\n")
    spec = _write_mission(tmp_path, text).verification.mutation
    assert spec is not None
    assert spec.baseline_targets == ["../VeriTrial/scripts/a.py"]
    assert spec.max_mutants == 6


def test_equivalent_suppressions_skipped_and_excluded(tmp_path):
    from tether.models import MutationSpec
    from tether.verification import run_mutation_testing
    (tmp_path / "m.py").write_text(
        "def f(x):\n    return True if x == 1 else False\n",
        encoding="utf-8")
    spec_all = MutationSpec(enabled=True, max_mutants=50)
    all_res: list = []
    run_mutation_testing(spec_all, ["m.py"], tmp_path,
                         lambda: (True, ""), collect_results=all_res)
    assert len(all_res) > 0
    first = all_res[0]
    spec_sup = MutationSpec(
        enabled=True, max_mutants=50,
        equivalent=[f"m.py:{first.site}"])
    sup_res: list = []
    summary = run_mutation_testing(spec_sup, ["m.py"], tmp_path,
                                   lambda: (True, ""), collect_results=sup_res)
    by_site = {m.site: m for m in sup_res}
    assert by_site[first.site].status == "skipped"
    assert summary.skipped >= 1
    assert summary.total == len(all_res)
    assert summary.killed + summary.survived == len(all_res) - summary.skipped


def test_mutation_targets_drop_sibling_prefix_duplicates(tmp_path):
    """A workspace mission spells each changed file twice; mutate it once.

    Regression test for inert phantom mutants on the 2026-10-04 tri-repo gate:
    the changed-file union carries both ``scripts/x.py`` and the sibling-
    prefixed ``tether/scripts/x.py``. The room root IS the tether checkout, so
    the prefixed form does not exist and became a ``skipped`` mutant with
    detail ``unreadable file`` -- 2 of 14 sampled rows that could never run.
    """
    from tether.config import TetherConfig
    from tether.mission import load_mission
    from tether.orchestrator import Orchestrator

    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts" / "x.py").write_text("def f():\n    return 1\n")
    mp = tmp_path / "m.yaml"
    mp.write_text(
        "mission:\n  name: m\n  goal: g\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n{MUTATION_ON}\n"
        "adapter: mock\n", encoding="utf-8")
    orch = Orchestrator(
        WriterAdapter({}), TetherConfig(audit_dir=".tether/sessions"), tmp_path)
    targets = orch._mutation_targets(load_mission(mp), [
        "scripts/x.py", "tether/scripts/x.py"])
    assert targets == ["scripts/x.py"]


def test_mutation_targets_keep_genuinely_missing_files(tmp_path):
    """The dedupe fails OPEN: a truly absent file is still attempted.

    If this dropped unresolvable paths wholesale, a renamed or deleted file
    would vanish from the battery instead of being reported as ``unreadable``,
    turning a visible failure into a silent one.
    """
    from tether.config import TetherConfig
    from tether.mission import load_mission
    from tether.orchestrator import Orchestrator

    (tmp_path / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts" / "x.py").write_text("def f():\n    return 1\n")
    mp = tmp_path / "m.yaml"
    mp.write_text(
        "mission:\n  name: m\n  goal: g\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n{MUTATION_ON}\n"
        "adapter: mock\n", encoding="utf-8")
    orch = Orchestrator(
        WriterAdapter({}), TetherConfig(audit_dir=".tether/sessions"), tmp_path)
    # Neither the prefixed nor the bare spelling of `gone.py` exists, and the
    # tail is not an already-covered target: both must survive.
    targets = orch._mutation_targets(load_mission(mp), [
        "scripts/x.py", "tether/scripts/gone.py", "scripts/gone.py"])
    assert "tether/scripts/gone.py" in targets
    assert "scripts/gone.py" in targets


def test_mutation_targets_keep_prefixed_file_that_really_exists(tmp_path):
    """If a real ``tether/`` subdirectory exists, its files are legitimate.

    The dedupe must not assume the first segment is always a workspace
    repo name -- only drop the prefixed spelling when the bare one is what
    actually exists on disk.
    """
    from tether.config import TetherConfig
    from tether.mission import load_mission
    from tether.orchestrator import Orchestrator

    (tmp_path / "tether" / "scripts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "tether" / "scripts" / "y.py").write_text("def g():\n    return 2\n")
    mp = tmp_path / "m.yaml"
    mp.write_text(
        "mission:\n  name: m\n  goal: g\n"
        f"verification:\n  commands:\n    - {PASS_CMD}\n{MUTATION_ON}\n"
        "adapter: mock\n", encoding="utf-8")
    orch = Orchestrator(
        WriterAdapter({}), TetherConfig(audit_dir=".tether/sessions"), tmp_path)
    targets = orch._mutation_targets(load_mission(mp), ["tether/scripts/y.py"])
    assert targets == ["tether/scripts/y.py"]


# ------------------- Phase 3: timeout / cache / registry / per-operator


def _seed_for(rel: str) -> int:
    return int.from_bytes(hashlib.sha256(rel.encode("utf-8")).digest()[:8],
                          "big")


def test_timeout_from_exception_and_detail_excluded_from_kill_rate(tmp_path):
    p = _project(tmp_path)
    answers: list[object] = [
        subprocess.TimeoutExpired("suite", 1),
        (False, "timed out after 30s"),
        TimeoutError("slow suite"),
        (False, "TIMED OUT after 5s"),
        (True, ""),
        (False, "boom"),
        (False, "boom"),
        (False, "boom"),
    ]
    iterator = iter(answers)
    collected: list[MutantResult] = []

    def suite():
        nxt = next(iterator)
        if isinstance(nxt, BaseException):
            raise nxt
        return nxt

    summary = run_mutation_testing(
        _spec(operators=["flip_bool", "statement_deletion", "negate_compare",
                         "break_return", "constant_perturbation",
                         "boundary_shift"]),
        ["mod.py"], tmp_path, suite, 600, collect_results=collected)
    assert p.read_bytes() == KILLABLE.encode()
    assert summary.total == 8
    assert summary.timeout == 4
    assert summary.survived == 1
    assert summary.killed == 3          # timeouts are never killed
    assert summary.killed + summary.survived == 4
    assert summary.kill_rate == round(3 / 4, 4)
    assert [r.status for r in collected[:4]] == ["timeout"] * 4
    assert collected[1].detail.lower().startswith("timed out")
    assert summary.per_file == {
        "mod.py": {"killed": 3, "survived": 1, "timeout": 4}}
    assert sum(v["killed"] for v in summary.per_operator.values()) == 3
    assert sum(v["survived"] for v in summary.per_operator.values()) == 1
    assert sum(v["timeout"] for v in summary.per_operator.values()) == 4
    for op in summary.per_operator:
        assert set(summary.per_operator[op]) == {
            "killed", "survived", "timeout"}


def test_per_operator_counts_aggregate_exactly(tmp_path):
    _project(tmp_path)
    summary = run_mutation_testing(
        _spec(operators=["flip_bool", "negate_compare", "boundary_shift"]),
        ["mod.py"], tmp_path, lambda: (False, "boom"), 600)
    assert summary.per_operator == {
        "flip_bool": {"killed": 1, "survived": 0, "timeout": 0},
        "negate_compare": {"killed": 1, "survived": 0, "timeout": 0},
        "boundary_shift": {"killed": 1, "survived": 0, "timeout": 0},
    }


def test_cache_key_changes_for_each_component():
    base = mutation_cache_key("a" * 64, "flip_bool", "1:7", "suite-v1")
    assert len(base) == 64
    int(base, 16)
    assert base == mutation_cache_key(
        "a" * 64, "flip_bool", "1:7", "suite-v1")
    variants = {
        base,
        mutation_cache_key("b" * 64, "flip_bool", "1:7", "suite-v1"),
        mutation_cache_key("a" * 64, "arithmetic", "1:7", "suite-v1"),
        mutation_cache_key("a" * 64, "flip_bool", "2:7", "suite-v1"),
        mutation_cache_key("a" * 64, "flip_bool", "1:7", "suite-v2"),
    }
    assert len(variants) == 5


def test_cache_key_occurrence_preserves_zero_and_disambiguates():
    args = ("a" * 64, "arithmetic", "1:7", "suite-v1")
    base = mutation_cache_key(*args)
    expected_legacy = hashlib.sha256(
        json.dumps(
            list(args), separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    ).hexdigest()
    assert base == expected_legacy
    assert mutation_cache_key(*args, occurrence=0) == base
    assert mutation_cache_key(*args, 0) == base
    first = mutation_cache_key(*args, occurrence=1)
    second = mutation_cache_key(*args, occurrence=2)
    assert first == mutation_cache_key(*args, 1)
    assert second == mutation_cache_key(*args, 2)
    assert len({base, first, second}) == 3
    assert all(len(key) == 64 for key in (base, first, second))


@pytest.mark.parametrize(
    "bad_occurrence",
    [-1, -5, True, False, 1.0, 1.5, "1", None],
)
def test_cache_key_rejects_invalid_occurrence(bad_occurrence):
    with pytest.raises(ValueError):
        mutation_cache_key(
            "a" * 64, "arithmetic", "1:7", "suite-v1",
            occurrence=bad_occurrence,
        )


def test_cache_miss_writes_json_and_second_run_hits_without_suite(tmp_path):
    _project(tmp_path)
    spec = _spec(operators=["flip_bool"], cache_dir=".mutation_cache")
    calls = []

    def first_suite():
        calls.append("first")
        return False, "boom"

    first_results: list[MutantResult] = []
    first = run_mutation_testing(
        spec, ["mod.py"], tmp_path, first_suite, 600,
        collect_results=first_results, suite_hash="suite-v1")
    assert calls == ["first"]
    assert first.total == 1
    assert first.killed == 1
    assert first.cache_hits == 0
    cache_files = list((tmp_path / ".mutation_cache").glob("*.json"))
    assert len(cache_files) == 1
    assert json.loads(cache_files[0].read_text(encoding="utf-8")) == {
        "status": "killed"}

    def forbidden_suite():
        raise AssertionError("suite must not run on a cache hit")

    second_results: list[MutantResult] = []
    second = run_mutation_testing(
        spec, ["mod.py"], tmp_path, forbidden_suite, 600,
        collect_results=second_results, suite_hash="suite-v1")
    assert second.total == 1
    assert second.killed == 1
    assert second.cache_hits == 1
    assert second.kill_rate == 1.0
    assert second_results[0].status == "killed"
    assert second_results[0].detail == "cache hit"


@pytest.mark.parametrize("cached_status", ["survived", "timeout"])
def test_cache_roundtrips_survived_and_timeout_status(tmp_path, cached_status):
    _project(tmp_path)
    spec = _spec(operators=["flip_bool"], cache_dir=".cache")
    if cached_status == "timeout":
        def first_suite():
            raise subprocess.TimeoutExpired("suite", 1)
    else:
        def first_suite():
            return True, ""
    expected_status = "survived" if cached_status == "survived" else "timeout"
    run_mutation_testing(
        spec, ["mod.py"], tmp_path, first_suite, 600, suite_hash="h")
    cache_file = next((tmp_path / ".cache").glob("*.json"))
    assert json.loads(cache_file.read_text(encoding="utf-8")) == {
        "status": expected_status}
    results: list[MutantResult] = []
    summary = run_mutation_testing(
        spec, ["mod.py"], tmp_path,
        lambda: (_ for _ in ()).throw(AssertionError("suite ran")),
        600, collect_results=results, suite_hash="h")
    assert summary.cache_hits == 1
    assert results[0].status == expected_status
    assert results[0].detail == "cache hit"


def test_cache_requires_nonempty_suite_hash(tmp_path):
    _project(tmp_path)
    calls = []
    spec = _spec(operators=["flip_bool"], cache_dir=".mutation_cache")
    with pytest.raises(ValueError):
        run_mutation_testing(
            spec, ["mod.py"], tmp_path,
            lambda: calls.append(1) or (True, ""), 600)
    with pytest.raises(ValueError):
        run_mutation_testing(
            spec, ["mod.py"], tmp_path,
            lambda: calls.append(1) or (True, ""), 600, suite_hash="")
    assert calls == []
    assert not (tmp_path / ".mutation_cache").exists()


def test_malformed_cache_file_fails_closed(tmp_path):
    _project(tmp_path)
    rel = "mod.py"
    seed = _seed_for(rel)
    (m,) = generate_mutants(KILLABLE, ["flip_bool"], seed=seed,
                            max_mutants=20)
    key = mutation_cache_key(
        hashlib.sha256(KILLABLE.encode()).hexdigest(),
        m.operator, m.site, "suite-v1")
    cache_dir = tmp_path / ".mutation_cache"
    cache_dir.mkdir()
    cache_file = cache_dir / f"{key}.json"
    spec = _spec(operators=["flip_bool"], cache_dir=".mutation_cache")
    calls = []

    def suite():
        calls.append(1)
        return True, ""

    for payload in ("{not json", '{"status": "skipped"}', "[]"):
        cache_file.write_text(payload, encoding="utf-8")
        with pytest.raises(ValueError):
            run_mutation_testing(
                spec, [rel], tmp_path, suite, 600, suite_hash="suite-v1")
    assert calls == []


def test_skipped_equivalents_are_not_cached_or_cache_hits(tmp_path):
    _project(tmp_path)
    seed = _seed_for("mod.py")
    (m,) = generate_mutants(KILLABLE, ["flip_bool"], seed=seed,
                            max_mutants=20)
    registry = tmp_path / "registry.json"
    registry.write_text(json.dumps({
        "schema": "equivalent-mutant-registry/v1",
        "entries": [{
            "file": "mod.py", "site": m.site, "operator": m.operator,
            "equivalence_argument": "provably equivalent for this input",
        }],
    }), encoding="utf-8")
    spec = _spec(operators=["flip_bool"], cache_dir=".cache",
                 equivalent_registry="registry.json")
    results: list[MutantResult] = []
    summary = run_mutation_testing(
        spec, ["mod.py"], tmp_path,
        lambda: (_ for _ in ()).throw(AssertionError("suite ran")),
        600, collect_results=results, suite_hash="suite-v1")
    assert summary.skipped == 1
    assert summary.cache_hits == 0
    assert summary.total == 1
    assert results[0].status == "skipped"
    assert results[0].detail == (
        "documented equivalent: provably equivalent for this input")
    assert list((tmp_path / ".cache").glob("*.json")) == []


def test_legacy_equivalent_skips_exact_and_no_blanket_wildcard(tmp_path):
    _project(tmp_path)
    seed = _seed_for("mod.py")
    (m,) = generate_mutants(KILLABLE, ["flip_bool"], seed=seed,
                            max_mutants=20)
    wildcard = _spec(operators=["flip_bool"], equivalent=["mod.py:*"])
    wild_results: list[MutantResult] = []
    run_mutation_testing(
        wildcard, ["mod.py"], tmp_path, lambda: (False, "boom"), 600,
        collect_results=wild_results)
    assert all(r.status != "skipped" for r in wild_results)

    exact = _spec(operators=["flip_bool"],
                  equivalent=[f"mod.py:{m.site}"])
    exact_results: list[MutantResult] = []
    summary = run_mutation_testing(
        exact, ["mod.py"], tmp_path,
        lambda: (_ for _ in ()).throw(AssertionError("suite ran")), 600,
        collect_results=exact_results)
    assert summary.skipped == 1
    assert exact_results[0].status == "skipped"


def test_equivalent_registry_valid_and_exact_match(tmp_path):
    source = "a = True\nb = False\n"
    (tmp_path / "mod.py").write_text(source, encoding="utf-8")
    seed = _seed_for("mod.py")
    mutants = generate_mutants(source, ["flip_bool"], seed=seed,
                               max_mutants=20)
    assert len(mutants) == 2
    first = mutants[0]
    registry = tmp_path / "reg.json"
    registry.write_text(json.dumps({
        "schema": "equivalent-mutant-registry/v1",
        "entries": [{
            "file": "mod.py", "site": first.site,
            "operator": first.operator,
            "equivalence_argument": "identical observable behavior",
        }],
    }), encoding="utf-8")
    loaded = load_equivalent_registry(registry)
    assert loaded == {
        ("mod.py", first.site, first.operator): "identical observable behavior"}
    results: list[MutantResult] = []
    summary = run_mutation_testing(
        _spec(operators=["flip_bool"], equivalent_registry="reg.json"),
        ["mod.py"], tmp_path, lambda: (False, "killed"), 600,
        collect_results=results)
    skipped = [r for r in results if r.status == "skipped"]
    assert len(skipped) == 1
    assert skipped[0].site == first.site
    assert skipped[0].detail == (
        "documented equivalent: identical observable behavior")
    assert summary.total == 2 and summary.skipped == 1
    assert summary.killed == 1


def _registry_doc(entries, schema="equivalent-mutant-registry/v1"):
    return {"schema": schema, "entries": entries}


def _entry(**overrides):
    entry = {
        "file": "mod.py",
        "site": "1:7",
        "operator": "flip_bool",
        "equivalence_argument": "arg",
    }
    entry.update(overrides)
    return entry


@pytest.mark.parametrize("bad_doc", [
    _registry_doc([_entry(file="*.py")]),
    _registry_doc([_entry(file="mod?.py")]),
    _registry_doc([_entry(file="mod[0].py")]),
    _registry_doc([_entry(site="*")]),
    _registry_doc([_entry(site="1:?")]),
    _registry_doc([_entry(site="1:[0]")]),
    _registry_doc([_entry(operator="flip_*")]),
    _registry_doc([_entry(operator="flip?")]),
    _registry_doc([_entry(operator="flip[")]),
    _registry_doc([_entry(file="")]),
    _registry_doc([_entry(site="")]),
    _registry_doc([_entry(operator="")]),
    _registry_doc([_entry(equivalence_argument="")]),
    {"schema": "equivalent-mutant-registry/v2", "entries": []},
    {"schema": "", "entries": []},
    {"entries": []},
    _registry_doc([_entry(), _entry(equivalence_argument="dup")]),
    {"schema": "equivalent-mutant-registry/v1", "entries": {}},
    {"schema": "equivalent-mutant-registry/v1", "entries": [{}]},
])
def test_equivalent_registry_rejects_malformed_and_wildcards(tmp_path, bad_doc):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(bad_doc), encoding="utf-8")
    with pytest.raises(ValueError):
        load_equivalent_registry(path)


def test_equivalent_registry_missing_or_malformed_fails_closed(tmp_path):
    _project(tmp_path)
    with pytest.raises(ValueError):
        load_equivalent_registry(tmp_path / "missing.json")
    with pytest.raises(ValueError):
        run_mutation_testing(
            _spec(equivalent_registry="missing.json"), ["mod.py"], tmp_path,
            lambda: (True, ""), 600)
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError):
        run_mutation_testing(
            _spec(equivalent_registry="bad.json"), ["mod.py"], tmp_path,
            lambda: (True, ""), 600)


# ------------------------------- coverage map and targeted suite selection


def test_load_coverage_map_valid_parses_and_normalizes_posix(tmp_path):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps({
        "schema": "coverage-map/v1",
        "suites": {
            "tests\\test_a.py": ["src\\pkg\\mod.py", "src/pkg/other.py"],
            "tests/test_b.py": ["src/pkg/mod.py"],
        },
    }), encoding="utf-8")
    assert load_coverage_map(path) == {
        "tests/test_a.py": ["src/pkg/mod.py", "src/pkg/other.py"],
        "tests/test_b.py": ["src/pkg/mod.py"],
    }


@pytest.mark.parametrize("payload", [
    "not json",
    json.dumps([]),
    json.dumps({"schema": "coverage-map/v2", "suites": {}}),
    json.dumps({"schema": "coverage-map/v1", "suites": []}),
    json.dumps({"schema": "coverage-map/v1",
                "suites": {"tests/a.py": "src/a.py"}}),
    json.dumps({"schema": "coverage-map/v1",
                "suites": {"tests/a.py": [123]}}),
    json.dumps({"schema": "coverage-map/v1",
                "suites": {"tests/a.py": [""]}}),
    json.dumps({"schema": "coverage-map/v1",
                "suites": {"": ["src/a.py"]}}),
])
def test_load_coverage_map_rejects_malformed_fail_closed(tmp_path, payload):
    path = tmp_path / "bad.json"
    path.write_text(payload, encoding="utf-8")
    with pytest.raises(ValueError):
        load_coverage_map(path)


def test_load_coverage_map_missing_file_fails_closed(tmp_path):
    with pytest.raises(ValueError):
        load_coverage_map(tmp_path / "missing.json")


def test_select_targeted_suites_preserves_order_normalizes_no_mutation():
    candidates = ["tests/test_b.py", "tests/test_c.py", "tests/test_a.py"]
    coverage = {
        "tests/test_a.py": ["src/pkg/mod.py"],
        "tests\\test_b.py": ["src\\pkg\\mod.py"],
        "tests/test_c.py": ["src/pkg/other.py"],
    }
    original_candidates = list(candidates)
    original_coverage = {
        k: list(v) for k, v in coverage.items()}
    selected = select_targeted_suites(
        "src\\pkg\\mod.py", candidates, coverage)
    assert selected == ["tests/test_b.py", "tests/test_a.py"]
    assert candidates == original_candidates
    assert coverage == original_coverage


def test_select_targeted_suites_falls_back_to_all_when_uncovered():
    candidates = ["tests/test_b.py", "tests/test_a.py"]
    assert select_targeted_suites(
        "src/pkg/uncovered.py", candidates,
        {"tests/test_b.py": ["src/pkg/mod.py"]}) == candidates
    assert select_targeted_suites("src/pkg/mod.py", candidates, {}) == candidates


# ------------------------------------------- isolated parallel mutation workers


def test_run_mutation_testing_parallel_isolated_workers_and_ordering(tmp_path):
    p = _project(tmp_path)
    original = p.read_bytes()
    operators = ["flip_bool", "negate_compare", "break_return",
                 "constant_perturbation", "boundary_shift"]
    seed = _seed_for("mod.py")
    mutants = generate_mutants(
        KILLABLE, operators, seed=seed, max_mutants=20)
    assert len(mutants) >= 4
    suppressed = f"mod.py:{mutants[0].site}"
    behaviors = [
        (True, ""),
        (False, "timed out after 5s"),
        (False, "boom"),
        TimeoutError("slow"),
        subprocess.TimeoutExpired("suite", 1),
    ]

    def behavior_for(text: str):
        idx = next(
            (i for i, m in enumerate(mutants) if m.source == text), 0)
        choice = behaviors[idx % len(behaviors)]
        if isinstance(choice, BaseException):
            raise choice
        return choice

    def sequential_suite():
        return behavior_for(p.read_text(encoding="utf-8"))

    spec = _spec(operators=operators, max_mutants=20,
                 equivalent=[suppressed])
    baseline: list[MutantResult] = []
    baseline_summary = run_mutation_testing(
        spec, ["mod.py"], tmp_path, sequential_suite, 600,
        collect_results=baseline)

    copy_roots: list[Path] = []

    def factory(copy_root: Path):
        resolved = copy_root.resolve()
        assert resolved != tmp_path.resolve()
        assert resolved not in [c.resolve() for c in copy_roots]
        assert copy_root.is_dir()
        assert (copy_root / "mod.py").read_bytes() == original
        copy_roots.append(copy_root)
        barrier = {"calls": 0}

        def run():
            barrier["calls"] += 1
            # The original project must never be mutated by a worker.
            assert p.read_bytes() == original
            text = (copy_root / "mod.py").read_text(encoding="utf-8")
            assert text != KILLABLE
            return behavior_for(text)

        return run

    collected: list[MutantResult] = []
    summary = run_mutation_testing(
        spec, ["mod.py"], tmp_path, lambda: (True, ""), 600,
        collect_results=collected, parallel_workers=3,
        worker_suite_factory=factory)
    assert summary == baseline_summary
    assert len(copy_roots) == 3
    assert all(not root.exists() for root in copy_roots)
    assert [r.model_dump() for r in collected] == \
        [r.model_dump() for r in baseline]
    assert collected[0].status == "skipped"
    assert {r.status for r in collected} >= {
        "skipped", "survived", "killed", "timeout"}
    assert p.read_bytes() == original
    # No worker artifacts leaked into the original project.
    assert sorted(x.name for x in tmp_path.iterdir()) == ["mod.py"]


def test_run_mutation_testing_parallel_uses_spec_worker_count(tmp_path):
    _project(tmp_path)
    calls: list[Path] = []

    def factory(copy_root: Path):
        calls.append(copy_root)
        return lambda: (False, "boom")

    summary = run_mutation_testing(
        _spec(parallel_workers=2), ["mod.py"], tmp_path,
        lambda: (False, "boom"), 600, worker_suite_factory=factory)
    assert summary.killed == summary.total > 0
    assert calls and len(calls) <= 2
    assert all(not root.exists() for root in calls)


def test_run_mutation_testing_parallel_invalid_workers_fail_closed(tmp_path):
    _project(tmp_path)
    with pytest.raises(ValueError):
        run_mutation_testing(
            _spec(), ["mod.py"], tmp_path, lambda: (True, ""),
            parallel_workers=0)
    with pytest.raises(ValueError):
        run_mutation_testing(
            _spec(), ["mod.py"], tmp_path, lambda: (True, ""),
            parallel_workers=-1)
    with pytest.raises(ValueError):
        run_mutation_testing(
            _spec(), ["mod.py"], tmp_path, lambda: (True, ""),
            parallel_workers=2)


def test_run_mutation_testing_parallel_with_cache_dir_rejected(tmp_path):
    _project(tmp_path)

    def factory(copy_root: Path):
        return lambda: (False, "boom")

    with pytest.raises(ValueError, match="cache_dir"):
        run_mutation_testing(
            _spec(cache_dir=".mutation-cache"), ["mod.py"], tmp_path,
            lambda: (True, ""), suite_hash="suite-v1",
            parallel_workers=2, worker_suite_factory=factory)


def test_summarize_mutation_mentions_timeout_cache_and_per_counts():
    summary = MutationSummary(
        total=3, killed=1, survived=1, timeout=1, cache_hits=2,
        kill_rate=0.5,
        per_file={"mod.py": {"killed": 1, "survived": 1, "timeout": 1}},
        per_operator={"flip_bool": {"killed": 1, "survived": 1,
                                    "timeout": 1}},
    )
    mutants = [
        MutantResult(file="mod.py", operator="flip_bool", site="1:0",
                     status="survived"),
        MutantResult(file="mod.py", operator="flip_bool", site="2:0",
                     status="timeout"),
        MutantResult(file="mod.py", operator="flip_bool", site="3:0",
                     status="killed"),
    ]
    passed, text = summarize_mutation(summary, mutants, fail_below=0.8)
    assert passed is False
    assert "timeout 1" in text
    assert "cache hits 2" in text
    assert "per_operator" in text and "flip_bool" in text
    assert "per_file" in text and "mod.py" in text
    assert "mod.py:1:0 [flip_bool]" in text
    assert "mod.py:2:0 [flip_bool]" not in text
    assert "killed 1/2" in text
