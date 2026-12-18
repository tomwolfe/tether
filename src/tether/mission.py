"""Mission contract loading and validation (YAML or JSON)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

import yaml

from pydantic import ValidationError

from tether.models import (
    AssertionSpec,
    AutoProbesSpec,
    BudgetSpec,
    MissionContract,
    MutationSpec,
    ProbeSpec,
    RecoverySpec,
    ReviewSpec,
    VerificationSpec,
)
from tether.verification import MUTATION_OPERATORS


class MissionError(ValueError):
    pass


def _parse(path: Path) -> Dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".json",):
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise MissionError(f"Invalid JSON in {path}: {e}") from e
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise MissionError(f"Invalid YAML in {path}: {e}") from e
    if not isinstance(data, dict):
        raise MissionError(f"Mission file {path} must contain a mapping at top level")
    return data


def load_mission(path: str | Path) -> MissionContract:
    p = Path(path)
    if not p.exists():
        raise MissionError(f"Mission file not found: {p}")
    data = _parse(p)
    mission_block = data.get("mission")
    if not isinstance(mission_block, dict):
        raise MissionError("Mission file must contain a 'mission:' block with name and goal")
    # Strict schema (dogfood-25): unknown keys inside the 'mission:' block
    # used to be silently ignored, so a mis-nested file (e.g. 'verification:'
    # indented under 'mission:') validated OK and ran with all defaults.
    # The allowlist is exactly what the parser honors here; anything else
    # (task lists, context, constraints, contract blocks) must live at the
    # top level of the mission file.
    unknown = set(mission_block) - {"name", "goal"}
    if unknown:
        raise MissionError(
            "'mission' accepts only 'name' and 'goal'; got: "
            + ", ".join(sorted(str(k) for k in unknown))
            + ". Every other key belongs at the top level of the mission "
            "file: contract-level blocks ('verification', 'recovery', "
            "'review', 'budget', 'adapter', 'adapters', 'allowed_paths', "
            "'forbidden_paths') and free-form content ('tasks', 'context', "
            "'constraints', 'context_files'), never nested inside "
            "'mission:'.")
    name = mission_block.get("name")
    goal = mission_block.get("goal")
    if not isinstance(name, str) or not name.strip():
        raise MissionError("'mission.name' is required and must be a non-empty string")
    if not isinstance(goal, str) or not goal.strip():
        raise MissionError("'mission.goal' is required and must be a non-empty string")

    verification = data.get("verification") or {}
    if not isinstance(verification, dict):
        raise MissionError("'verification' must be a mapping")
    commands = verification.get("commands")
    if commands is None:
        commands = None  # unset: falls back to project config at resolve time
    elif not isinstance(commands, list) or not all(isinstance(c, str) for c in commands):
        raise MissionError("'verification.commands' must be a list of strings")
    timeout_seconds = verification.get("timeout_seconds")
    if timeout_seconds is not None and (
        not isinstance(timeout_seconds, int) or isinstance(timeout_seconds, bool)
        or timeout_seconds <= 0
    ):
        raise MissionError("'verification.timeout_seconds' must be a positive integer")

    # Structural validation only: existence of the referenced files is
    # enforced per attempt by the orchestrator against the target project.
    artifacts = verification.get("artifacts")
    if artifacts is not None and (
        not isinstance(artifacts, list) or not all(isinstance(a, str) for a in artifacts)
    ):
        raise MissionError("'verification.artifacts' must be a list of strings")

    # Structural validation only: content checks run per attempt by the
    # orchestrator against the target project (tether.verification).
    raw_assertions = verification.get("assertions")
    assertions: list[AssertionSpec] | None = None
    if raw_assertions is not None:
        if not isinstance(raw_assertions, list) or not all(
                isinstance(a, dict) for a in raw_assertions):
            raise MissionError(
                "'verification.assertions' must be a list of mappings")
        parsed_assertions: list[AssertionSpec] = []
        for idx, entry in enumerate(raw_assertions):
            where = f"'verification.assertions[{idx}]'"
            path_value = entry.get("path")
            if not isinstance(path_value, str) or not path_value:
                raise MissionError(f"{where}.path' must be a non-empty string")
            for key in ("contains", "matches"):
                value = entry.get(key)
                if value is not None and not isinstance(value, str):
                    raise MissionError(f"{where}.{key}' must be a string")
            min_occurrences = entry.get("min_occurrences", 1)
            if (not isinstance(min_occurrences, int)
                    or isinstance(min_occurrences, bool) or min_occurrences < 1):
                raise MissionError(
                    f"{where}.min_occurrences' must be a positive integer")
            parsed_assertions.append(AssertionSpec(
                path=path_value,
                contains=entry.get("contains"),
                matches=entry.get("matches"),
                min_occurrences=min_occurrences,
            ))
        assertions = parsed_assertions

    # Structural validation only (dogfood-20): probes run per attempt by the
    # orchestrator against the target project; existence/behavior of the
    # commands is a run-time concern (tether.verification).
    raw_probes = verification.get("probes")
    probes: list[ProbeSpec] | None = None
    if raw_probes is not None:
        if not isinstance(raw_probes, list) or not all(
                isinstance(p, dict) for p in raw_probes):
            raise MissionError(
                "'verification.probes' must be a list of mappings")
        parsed_probes: list[ProbeSpec] = []
        for idx, entry in enumerate(raw_probes):
            where = f"'verification.probes[{idx}]'"
            command = entry.get("command")
            if not isinstance(command, str) or not command:
                raise MissionError(
                    f"{where}.command' must be a non-empty string")
            for key in ("contains", "matches"):
                value = entry.get(key)
                if value is not None and not isinstance(value, str):
                    raise MissionError(f"{where}.{key}' must be a string")
            parsed_probes.append(ProbeSpec(
                command=command,
                contains=entry.get("contains"),
                matches=entry.get("matches"),
            ))
        probes = parsed_probes

    # Structural validation only (dogfood-22): mutation testing runs at run
    # time by the orchestrator against the target project; operator names
    # are checked against the built-in registry (tether.verification).
    raw_mutation = verification.get("mutation")
    mutation: MutationSpec | None = None
    if raw_mutation is not None:
        if not isinstance(raw_mutation, dict):
            raise MissionError("'verification.mutation' must be a mapping")
        unknown = set(raw_mutation) - {
            "enabled", "operators", "max_mutants", "fail_below",
            "baseline_targets", "equivalent"}
        if unknown:
            raise MissionError(
                "'verification.mutation' accepts only 'enabled', "
                "'operators', 'max_mutants', 'fail_below', "
                "'baseline_targets', and 'equivalent'; got: "
                + ", ".join(sorted(unknown)))
        enabled = raw_mutation.get("enabled")
        if "enabled" in raw_mutation and not isinstance(enabled, bool):
            raise MissionError("'verification.mutation.enabled' must be a boolean")
        operators = raw_mutation.get("operators")
        if operators is not None:
            if not isinstance(operators, list) or \
                    not all(isinstance(o, str) for o in operators):
                raise MissionError(
                    "'verification.mutation.operators' must be a list of "
                    "strings")
            bad_ops = [o for o in operators if o not in MUTATION_OPERATORS]
            if bad_ops:
                raise MissionError(
                    "'verification.mutation.operators' contains unknown "
                    f"operator(s): {', '.join(bad_ops)}; known operators: "
                    + ", ".join(MUTATION_OPERATORS))
        max_mutants = raw_mutation.get("max_mutants")
        if max_mutants is not None and (
            not isinstance(max_mutants, int) or isinstance(max_mutants, bool)
            or max_mutants <= 0
        ):
            raise MissionError(
                "'verification.mutation.max_mutants' must be a positive "
                "integer")
        fail_below = raw_mutation.get("fail_below")
        if fail_below is not None and (
            isinstance(fail_below, bool)
            or not isinstance(fail_below, (int, float))
            or not (0.0 <= float(fail_below) <= 1.0)
        ):
            raise MissionError(
                "'verification.mutation.fail_below' must be a number "
                "between 0 and 1")
        baseline_targets = raw_mutation.get("baseline_targets")
        if baseline_targets is not None:
            if not isinstance(baseline_targets, list) or not all(
                    isinstance(b, str) for b in baseline_targets):
                raise MissionError(
                    "'verification.mutation.baseline_targets' must be a "
                    "list of strings")
        equivalent = raw_mutation.get("equivalent")
        if equivalent is not None:
            if not isinstance(equivalent, list) or not all(
                    isinstance(b, str) and ":" in b for b in equivalent):
                raise MissionError(
                    "'verification.mutation.equivalent' must be a list of "
                    "'\"<file>:<site>\"' strings")
        mutation_kwargs: Dict[str, Any] = {"enabled": bool(enabled)}
        if operators is not None:
            mutation_kwargs["operators"] = operators
        if baseline_targets is not None:
            mutation_kwargs["baseline_targets"] = baseline_targets
        if equivalent is not None:
            mutation_kwargs["equivalent"] = equivalent
        if max_mutants is not None:
            mutation_kwargs["max_mutants"] = max_mutants
        if fail_below is not None:
            mutation_kwargs["fail_below"] = float(fail_below)
        mutation = MutationSpec(**mutation_kwargs)

    # Structural validation only (dogfood-23): whether a checkpoint ref can
    # actually be materialized into a clean room is a run-time concern
    # (tether.cleanroom); here we only enforce the contract shape.
    clean_room = verification.get("clean_room")
    if clean_room is not None and not isinstance(clean_room, bool):
        raise MissionError("'verification.clean_room' must be a boolean")
    raw_clean_room_copy = verification.get("clean_room_copy")
    clean_room_copy: list[str] | None = None
    if raw_clean_room_copy is not None:
        if not isinstance(raw_clean_room_copy, list) or not all(
                isinstance(c, str) for c in raw_clean_room_copy):
            raise MissionError(
                "'verification.clean_room_copy' must be a list of strings")
        for idx, entry in enumerate(raw_clean_room_copy):
            candidate = Path(entry)
            normed = Path(os.path.normpath(candidate))
            # Allow sibling-repo paths like ../<name> (exactly two parts,
            # first is '..', second is a simple directory name).  All other
            # '..' paths remain forbidden.
            is_sibling_repo = (
                len(normed.parts) == 2
                and normed.parts[0] == ".."
                and ".." not in normed.parts[1:]
            )
            if not entry.strip() \
                    or candidate.is_absolute() \
                    or entry.replace("\\", "/").startswith("/") \
                    or (".." in normed.parts and not is_sibling_repo):
                raise MissionError(
                    f"'verification.clean_room_copy[{idx}]' must be a "
                    "non-empty relative path without '..' components (sibling "
                    f"repo paths like '../<name>' are allowed); got {entry!r}")
        clean_room_copy = list(raw_clean_room_copy)

    # Structural validation only (dogfood-43): probe synthesis, the extra
    # ladder tier, and the teeth gate run at mission runtime (orchestrator);
    # here we only enforce the contract shape.
    raw_auto_probes = verification.get("auto_probes")
    auto_probes: AutoProbesSpec | None = None
    if raw_auto_probes is not None:
        if not isinstance(raw_auto_probes, dict):
            raise MissionError("'verification.auto_probes' must be a mapping")
        unknown = set(raw_auto_probes) - {
            "enabled", "adapter", "max_probes", "min_teeth_rate",
            "max_mutants"}
        if unknown:
            raise MissionError(
                "'verification.auto_probes' accepts only 'enabled', "
                "'adapter', 'max_probes', 'min_teeth_rate', and "
                "'max_mutants'; got: " + ", ".join(sorted(unknown)))
        ap_enabled = raw_auto_probes.get("enabled")
        if "enabled" in raw_auto_probes and not isinstance(ap_enabled, bool):
            raise MissionError(
                "'verification.auto_probes.enabled' must be a boolean")
        ap_adapter = raw_auto_probes.get("adapter")
        if ap_adapter is not None and not isinstance(ap_adapter, str):
            raise MissionError(
                "'verification.auto_probes.adapter' must be a string")
        for key in ("max_probes", "max_mutants"):
            value = raw_auto_probes.get(key)
            if key in raw_auto_probes and (
                    not isinstance(value, int) or isinstance(value, bool)
                    or value <= 0):
                raise MissionError(
                    f"'verification.auto_probes.{key}' must be a positive "
                    "integer")
        ap_min_teeth = raw_auto_probes.get("min_teeth_rate")
        if ap_min_teeth is not None and (
                isinstance(ap_min_teeth, bool)
                or not isinstance(ap_min_teeth, (int, float))
                or not (0.0 <= float(ap_min_teeth) <= 1.0)):
            raise MissionError(
                "'verification.auto_probes.min_teeth_rate' must be a number "
                "between 0 and 1")
        auto_kwargs: Dict[str, Any] = {"enabled": bool(ap_enabled)}
        if ap_adapter is not None:
            auto_kwargs["adapter"] = ap_adapter
        if "max_probes" in raw_auto_probes:
            auto_kwargs["max_probes"] = raw_auto_probes["max_probes"]
        if "max_mutants" in raw_auto_probes:
            auto_kwargs["max_mutants"] = raw_auto_probes["max_mutants"]
        if ap_min_teeth is not None:
            auto_kwargs["min_teeth_rate"] = float(ap_min_teeth)
        auto_probes = AutoProbesSpec(**auto_kwargs)

    recovery = data.get("recovery") or {}
    if not isinstance(recovery, dict):
        raise MissionError("'recovery' must be a mapping")
    max_attempts = recovery.get("max_attempts")
    if max_attempts is not None and (
        not isinstance(max_attempts, int) or isinstance(max_attempts, bool)
        or not (1 <= max_attempts <= 20)
    ):
        raise MissionError("'recovery.max_attempts' must be an integer between 1 and 20")
    # Recovery strategy (dogfood-24): how repair rounds treat the working
    # tree. Structural check here; the reset itself runs at mission runtime.
    recovery_strategy = recovery.get("strategy")
    if recovery_strategy is not None and recovery_strategy not in (
            "cumulative", "reset_to_checkpoint"):
        raise MissionError(
            "'recovery.strategy' must be 'cumulative' or "
            "'reset_to_checkpoint'")

    # Structural validation only: the review gate itself runs at mission
    # runtime (orchestrator), never during validate-mission. Registry
    # resolution of review.adapter is likewise a run-time concern.
    review_block = data.get("review")
    review: ReviewSpec | None = None
    if review_block is not None:
        if not isinstance(review_block, dict):
            raise MissionError("'review' must be a mapping")
        for key in ("enabled", "required", "retry_on_rejection"):
            value = review_block.get(key)
            if key in review_block and not isinstance(value, bool):
                raise MissionError(f"'review.{key}' must be a boolean")
        review_adapter = review_block.get("adapter")
        if review_adapter is not None and not isinstance(review_adapter, str):
            raise MissionError("'review.adapter' must be a string")
        # Reviewer credibility probe (dogfood-24): structural string check
        # only; the probe itself runs at mission runtime against the
        # reviewer's raw response.
        credibility_probe = review_block.get("credibility_probe")
        if credibility_probe is not None and (
                not isinstance(credibility_probe, str)
                or not credibility_probe.strip()):
            raise MissionError(
                "'review.credibility_probe' must be a non-empty string")
        credibility_probe = (
            credibility_probe.strip() if credibility_probe is not None
            else None)
        review_context = review_block.get("context", "excerpt")
        if review_context not in ("excerpt", "full"):
            raise MissionError(
                "'review.context' must be 'excerpt' or 'full'")
        # Multi-reviewer consensus (dogfood-32): structural checks only;
        # registry resolution and the aggregate verdict run at mission
        # runtime (orchestrator).
        reviewers = review_block.get("reviewers")
        if reviewers is not None:
            if (not isinstance(reviewers, list)
                    or not reviewers
                    or not all(isinstance(r, str) and r.strip()
                               for r in reviewers)):
                raise MissionError(
                    "'review.reviewers' must be a non-empty list of "
                    "adapter names")
            reviewers = [r.strip() for r in reviewers]
        consensus = review_block.get("consensus", "all")
        if consensus not in ("all", "majority"):
            raise MissionError(
                "'review.consensus' must be 'all' or 'majority'")
        unknown = set(review_block) - {
            "enabled", "required", "adapter", "retry_on_rejection",
            "context", "credibility_probe", "reviewers", "consensus"}
        if unknown:
            raise MissionError(
                "'review' accepts only 'enabled', 'required', 'adapter', "
                "'retry_on_rejection', 'context', 'credibility_probe', "
                "'reviewers', and 'consensus'; "
                "got: " + ", ".join(sorted(unknown)))
        review = ReviewSpec(
            enabled=review_block.get("enabled", False),
            required=review_block.get("required", True),
            adapter=review_adapter,
            retry_on_rejection=review_block.get("retry_on_rejection", False),
            context=review_context,
            credibility_probe=credibility_probe,
            reviewers=reviewers,
            consensus=consensus,
        )

    adapter = data.get("adapter")
    if adapter is not None and not isinstance(adapter, str):
        raise MissionError("'adapter' must be a string")

    # Git-state guard (dogfood-41): mission-only opt-in flag, enforced at
    # run time by the orchestrator's post-send gate.
    git_state_guard = data.get("git_state_guard")
    if git_state_guard is not None and not isinstance(git_state_guard, bool):
        raise MissionError("'git_state_guard' must be a boolean")

    # Anti-gaming: opt-in empty-patch rejection (mirrors git_state_guard).
    require_change = data.get("require_change")
    if require_change is not None and not isinstance(require_change, bool):
        raise MissionError("'require_change' must be a boolean")

    # Structural validation only (dogfood-21): budgets are enforced at run
    # time by the orchestrator against cumulative usage telemetry.
    raw_budget = data.get("budget")
    budget: BudgetSpec | None = None
    if raw_budget is not None:
        if not isinstance(raw_budget, dict):
            raise MissionError("'budget' must be a mapping")
        unknown = set(raw_budget) - {"max_wall_seconds", "max_sends",
                                     "max_usage"}
        if unknown:
            raise MissionError(
                "'budget' accepts only 'max_wall_seconds', 'max_sends', "
                "and 'max_usage'; got: " + ", ".join(sorted(unknown)))
        for key in ("max_wall_seconds", "max_sends"):
            value = raw_budget.get(key)
            if value is not None and (
                not isinstance(value, int) or isinstance(value, bool)
                or value <= 0
            ):
                raise MissionError(f"'budget.{key}' must be a positive integer")
        raw_max_usage = raw_budget.get("max_usage")
        max_usage: Dict[str, float] | None = None
        if raw_max_usage is not None:
            if not isinstance(raw_max_usage, dict):
                raise MissionError(
                    "'budget.max_usage' must be a mapping of metric name "
                    "to number")
            for metric, ceiling in raw_max_usage.items():
                if not isinstance(metric, str) or not metric:
                    raise MissionError(
                        "'budget.max_usage' keys must be non-empty strings")
                if (isinstance(ceiling, bool)
                        or not isinstance(ceiling, (int, float))
                        or ceiling <= 0):
                    raise MissionError(
                        f"'budget.max_usage.{metric}' must be a positive "
                        "number")
            max_usage = {str(k): float(v) for k, v in raw_max_usage.items()}
        budget = BudgetSpec(
            max_wall_seconds=raw_budget.get("max_wall_seconds"),
            max_sends=raw_budget.get("max_sends"),
            max_usage=max_usage,
        )

    for field in ("context", "constraints"):
        value = data.get(field, [])
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise MissionError(f"'{field}' must be a list of strings")

    sandbox_globs: Dict[str, Any] = {}
    for field in ("allowed_paths", "forbidden_paths"):
        value = data.get(field)
        if value is None:
            continue
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            raise MissionError(f"'{field}' must be a list of strings")
        sandbox_globs[field] = value

    # Structural checks only: existence/size/binary validation happens at
    # run time against the target project (tether.context_files).
    context_files = data.get("context_files", [])
    if not isinstance(context_files, list):
        raise MissionError("'context_files' must be a list of relative file paths")
    if not all(isinstance(x, str) for x in context_files):
        raise MissionError("'context_files' must be a list of strings")

    adapters_block = data.get("adapters") or {}
    if not isinstance(adapters_block, dict):
        raise MissionError("'adapters' must be a mapping of adapter name to settings")
    for aname, asettings in adapters_block.items():
        if not isinstance(asettings, dict):
            raise MissionError(f"'adapters.{aname}' must be a mapping of settings")

    required_model = data.get("required_model")
    if required_model is not None:
        if not isinstance(required_model, str) or not required_model.strip():
            raise MissionError("'required_model' must be a non-empty string")

    raw_workspace = data.get("workspace_repos")
    workspace_repos: list[str] | None = None
    if raw_workspace is not None:
        if not isinstance(raw_workspace, list) or not all(
                isinstance(x, str) and x.strip() for x in raw_workspace):
            raise MissionError(
                "'workspace_repos' must be a list of relative paths")
        workspace_repos = list(raw_workspace)

    try:
        return MissionContract(
            mission=data["mission"],
            name=name,
            goal=goal,
            context=data.get("context", []) or [],
            constraints=data.get("constraints", []) or [],
            verification=VerificationSpec(
                commands=commands, timeout_seconds=timeout_seconds,
                artifacts=artifacts,
                assertions=assertions,
                probes=probes,
                mutation=mutation,
                clean_room=clean_room,
                clean_room_copy=clean_room_copy,
                auto_probes=auto_probes,
            ),
            recovery=(
                RecoverySpec(max_attempts=max_attempts)
                if recovery_strategy is None else
                RecoverySpec(max_attempts=max_attempts,
                             strategy=recovery_strategy)
            ),
            review=review,
            budget=budget,
            adapter=adapter,
            required_model=required_model,
            git_state_guard=git_state_guard,
            require_change=require_change,
            adapters=adapters_block,
            allowed_paths=sandbox_globs.get("allowed_paths"),
            forbidden_paths=sandbox_globs.get("forbidden_paths"),
            context_files=context_files,
            workspace_repos=workspace_repos,
        )
    except ValidationError as e:
        raise MissionError(_format_validation_error(e)) from e


def _format_validation_error(e: ValidationError) -> str:
    parts = []
    for err in e.errors():
        loc = ".".join(str(x) for x in err["loc"]) or "<root>"
        parts.append(f"{loc}: {err['msg']}")
    return "Invalid mission: " + "; ".join(parts)


def validate_mission_file(path: str | Path) -> MissionContract:
    """Load and validate; raises MissionError with a readable message on failure."""
    return load_mission(path)
