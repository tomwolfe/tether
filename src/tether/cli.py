"""Tether CLI."""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import typer

import tether.adapters as registry
from tether import __version__
from tether.adapters.base import AgentAdapter
from tether.audit import find_session_dir, new_session_id
from tether.config import load_project_config, resolve_config
from tether.git_safety import rollback as git_rollback
from tether.mission import MissionError, load_mission
from tether.models import TetherConfig
from tether.orchestrator import Orchestrator

app = typer.Typer(help="Tether: agent-agnostic orchestration for coding agents.",
                  no_args_is_help=True)

# Granular `tether run` exit codes.
EXIT_SUCCESS = 0
EXIT_FAILED = 1
EXIT_CANCELLED = 2
EXIT_REJECTED = 3
EXIT_SANDBOX_VIOLATION = 4
EXIT_BUDGET_EXCEEDED = 5

DEFAULT_CONFIG_TEMPLATE = """\
# Tether project configuration.
# Precedence: CLI flags > mission file > this file > defaults.
default_adapter: mock
audit_dir: .tether/sessions
dry_run: false
log_level: INFO
command_timeout_seconds: 1800
verification_timeout_seconds: 600
max_attempts: 3
verification:
  commands: []
"""


def _setup_logging(verbose: bool, config_level: Optional[str] = None) -> None:
    """Configure logging. ``--verbose`` forces DEBUG; otherwise the resolved
    config's ``log_level`` applies (invalid values fall back to INFO)."""
    if verbose:
        level = logging.DEBUG
    else:
        level = getattr(logging, str(config_level or "INFO").upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("tether").setLevel(level)


def _project_dir(value: Optional[Path]) -> Path:
    return (value or Path.cwd()).resolve()


@app.command()
def init() -> None:
    """Write a starter tether.yaml in the current directory."""
    target = Path.cwd() / "tether.yaml"
    if target.exists():
        typer.echo(f"{target} already exists; not overwriting.")
        raise typer.Exit(code=1)
    target.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")
    typer.echo(f"Wrote {target}")


@app.command()
def validate_config(
    project_dir: Optional[Path] = typer.Option(None, "--project-dir", help="Target project directory."),
    strict: bool = typer.Option(
        False, "--strict", help="Treat unknown adapter settings as errors."),
) -> None:
    """Validate the project tether config file."""
    pd = _project_dir(project_dir)
    try:
        cfg = load_project_config(pd)
        resolved = resolve_config(pd)
        registry.check_adapter_settings(resolved.adapters, strict=strict)
        typer.echo(f"OK: config valid ({json.dumps(cfg) if cfg else 'no config file, defaults apply'})")
    except Exception as e:
        typer.echo(f"INVALID: {e}", err=True)
        raise typer.Exit(code=1)


# Verification-strength lint (dogfood-15): authoring-time guidance only.
# A TRIVIAL command proves nothing; missions should not pass on these alone.
_TRIVIAL_COMMANDS = {"true", ":"}


def _is_trivial_command(command: str) -> bool:
    stripped = command.strip()
    return stripped in _TRIVIAL_COMMANDS or stripped.startswith("echo ")


@app.command()
def validate_mission(
    mission_file: Path,
    strict: bool = typer.Option(
        False, "--strict",
        help="Fail on weak verification: all-trivial commands without "
             "artifacts, or neither commands nor artifacts declared."),
) -> None:
    """Load and validate a mission contract file."""
    try:
        mission = load_mission(mission_file)
    except MissionError as e:
        typer.echo(f"INVALID: {e}", err=True)
        raise typer.Exit(code=1)
    # Authoring-time guidance only: runtime verification behavior unchanged.
    commands = mission.verification.commands or []
    artifacts = mission.verification.artifacts or []
    if not commands and not artifacts:
        if strict:
            typer.echo("INVALID: no verification commands and no artifact "
                       "patterns declared; verification would pass "
                       "trivially (--strict)", err=True)
            raise typer.Exit(code=1)
    elif all(_is_trivial_command(c) for c in commands) and not artifacts:
        message = ("all verification commands are trivial (true/:/echo*) "
                   "and no artifact patterns are declared")
        if strict:
            typer.echo(f"INVALID: {message} (--strict)", err=True)
            raise typer.Exit(code=1)
        typer.echo(f"WARNING: {message}")
    typer.echo(f"OK: mission {mission.name!r} is valid "
               f"({len(commands)} verification "
               f"command(s), {len(artifacts)} "
               f"artifact pattern(s))")


@app.command()
def run(
    mission_file: Path = typer.Argument(..., help="Path to mission YAML/JSON."),
    adapter: Optional[str] = typer.Option(None, "--adapter", help="Override adapter name."),
    project_dir: Optional[Path] = typer.Option(None, "--project-dir", help="Target project directory."),
    dry_run: Optional[bool] = typer.Option(
        None, "--dry-run/--no-dry-run",
        help="Print actions without executing. Overrides project config when given."),
    max_attempts: Optional[int] = typer.Option(None, "--max-attempts", min=1),
    allow_dirty: Optional[bool] = typer.Option(
        None, "--allow-dirty/--no-allow-dirty",
        help="Proceed despite dirty git tree. Overrides project config when given."),
    auto_rollback: Optional[bool] = typer.Option(
        None, "--auto-rollback/--no-auto-rollback",
        help="Automatically roll back failed/cancelled missions (scoped clean "
             "rollback for git projects, backup restore otherwise). Never "
             "applies to success or dry-run. Overrides project config when "
             "given."),
    strict: bool = typer.Option(
        False, "--strict", help="Treat unknown adapter settings as errors."),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run a mission against a target project."""
    _setup_logging(verbose)
    pd = _project_dir(project_dir)
    try:
        mission = load_mission(mission_file)
    except MissionError as e:
        typer.echo(f"Mission invalid: {e}", err=True)
        raise typer.Exit(code=1)

    # Mission explicit values override project config; CLI overrides both.
    mission_overrides: dict = {"adapters": mission.adapters} if mission.adapters else {}
    if mission.recovery.max_attempts is not None:
        mission_overrides["max_attempts"] = mission.recovery.max_attempts
    if mission.verification.timeout_seconds is not None:
        mission_overrides["verification_timeout_seconds"] = mission.verification.timeout_seconds
    cli_overrides: dict = {
        "default_adapter": adapter,
        "max_attempts": max_attempts,
        "dry_run": dry_run,
        "allow_dirty": allow_dirty,
        "auto_rollback": auto_rollback,
    }
    try:
        config = resolve_config(pd, mission_overrides=mission_overrides or None,
                                cli_overrides=cli_overrides)
        registry.check_adapter_settings(config.adapters, strict=strict)
    except Exception as e:
        typer.echo(f"Config error: {e}", err=True)
        raise typer.Exit(code=1)

    # Re-apply now that the config (log_level) is resolved; --verbose keeps
    # forcing DEBUG.
    _setup_logging(verbose, config.log_level)

    adapter_name = adapter or mission.adapter or config.default_adapter
    try:
        adapter_instance = registry.resolve_adapter(
            adapter_name, config.adapters, default_timeout=config.command_timeout_seconds
        )
    except ValueError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(code=1)
    ok, reason = adapter_instance.is_available()
    if not ok and not config.dry_run:
        typer.echo(f"Adapter {adapter_name!r} unavailable: {reason}", err=True)
        raise typer.Exit(code=1)

    # Independent reviewer (dogfood-17): when the contract enables review AND
    # names a review.adapter, resolve it via the same registry/adapters config
    # and fail fast here — an unavailable reviewer aborts before any agent
    # runs. Review disabled or adapter unset keeps today's self-review path.
    reviewer_instance: Optional[AgentAdapter] = None
    if (mission.review is not None and mission.review.enabled
            and mission.review.adapter):
        try:
            reviewer_instance = registry.resolve_adapter(
                mission.review.adapter, config.adapters,
                default_timeout=config.command_timeout_seconds,
            )
        except ValueError as e:
            typer.echo(str(e), err=True)
            raise typer.Exit(code=1)
        rok, rreason = reviewer_instance.is_available()
        if not rok and not config.dry_run:
            typer.echo(f"Reviewer adapter {mission.review.adapter!r} "
                       f"unavailable: {rreason}", err=True)
            raise typer.Exit(code=1)

    orch = Orchestrator(adapter_instance, config, pd,
                        session_id=new_session_id(), reviewer=reviewer_instance)
    report = orch.run(mission)
    typer.echo(f"\nStatus: {report['status']}")
    typer.echo(f"Session: {report['session_id']}")
    typer.echo(f"Report: {report['audit_dir']}/report.json")
    for step in report["next_steps"]:
        typer.echo(f"Next: {step}")
    if report["status"] == "cancelled":
        typer.echo(
            "Interrupted by user; the adapter was cancelled. Use the "
            "rollback hint above to undo partial changes."
        )
        raise typer.Exit(code=EXIT_CANCELLED)
    if report["status"] != "success":
        if report.get("sandbox_violations"):
            raise typer.Exit(code=EXIT_SANDBOX_VIOLATION)
        if report.get("budget_exceeded"):
            raise typer.Exit(code=EXIT_BUDGET_EXCEEDED)
        raise typer.Exit(code=EXIT_FAILED)


@app.command()
def rollback(
    session_id: str = typer.Argument(..., help="Session id (or prefix)."),
    project_dir: Optional[Path] = typer.Option(None, "--project-dir"),
    clean: bool = typer.Option(
        False, "--clean",
        help="Git projects: also remove untracked files created by the session "
             "(never pre-existing untracked files). Non-git projects: restore "
             "from the session's file backup."),
    dry_run: bool = typer.Option(
        False, "--dry-run",
        help="Print the rollback plan (checkpoint/backup target, dirty state, "
             "files that would be reset or deleted) without touching anything."),
) -> None:
    """Roll the target project back to a session's checkpoint."""
    pd = _project_dir(project_dir)
    try:
        config = resolve_config(pd)
        audit_dir = config.audit_dir
    except Exception:
        config, audit_dir = TetherConfig(), ".tether/sessions"
    from tether.git_safety import is_git_repo, restore_from_backup
    if dry_run:
        from tether.git_safety import plan_rollback
        ok, message = plan_rollback(pd, session_id, audit_dir=audit_dir,
                                    backup_dir=config.backup_dir, clean=clean)
    elif not is_git_repo(pd):
        ok, message = restore_from_backup(
            pd, session_id, backup_dir=config.backup_dir, audit_dir=audit_dir)
    else:
        ok, message = git_rollback(pd, session_id, audit_dir=audit_dir, clean=clean)
    typer.echo(message)
    if not ok:
        raise typer.Exit(code=1)


@app.command()
def report(
    session_id: str = typer.Argument(..., help="Session id (or prefix)."),
    project_dir: Optional[Path] = typer.Option(None, "--project-dir"),
) -> None:
    """Print the machine-readable report.json of a past session."""
    pd = _project_dir(project_dir)
    session = _resolve_session_dir(pd, session_id)
    path = session / "report.json"
    if not path.exists():
        typer.echo(f"Session found at {session} but no report.json present.", err=True)
        raise typer.Exit(code=1)
    typer.echo(path.read_text(encoding="utf-8"))



def _resolve_session_dir(pd: Path, session_id: str) -> Path:
    """Resolve a session id (or full id prefix) to exactly one audit dir.

    Shared by `report`: an
    ambiguous prefix exits 1 with find_session_dir's listing error; an
    unknown id exits 1 with the "No session found" error.
    """
    config = resolve_config(pd)
    try:
        session = find_session_dir(pd, config.audit_dir, session_id)
    except ValueError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(code=1)
    if session is None:
        typer.echo(f"No session found for id {session_id!r} under {pd / config.audit_dir}",
                   err=True)
        raise typer.Exit(code=1)
    return session


@app.callback()
def main(version: bool = typer.Option(False, "--version", callback=lambda v: _version(v))) -> None:
    pass


def _version(show: bool) -> None:
    if show:
        typer.echo(f"tether {__version__}")
        raise typer.Exit()


if __name__ == "__main__":
    app()
