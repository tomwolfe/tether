"""Generic configurable command adapter for arbitrary CLI coding agents.

This is the primary real-world integration point: a new agent can be wired up
purely through configuration (command template + settings) without changing
Tether's core.

Command template placeholders:
    {prompt}       the full prompt text (or empty if prompt_via_stdin)
    {project_dir}  absolute path of the target project
    {session_id}   the tether session id

Settings (from config `adapters.<name>`):
    command:       list of argv parts, e.g. ["myagent", "--prompt", "{prompt}"]
    prompt_via_stdin: if true, the prompt is piped to stdin instead of {prompt}
    env:           extra environment variables
    timeout_seconds: override default command timeout
    usage_patterns: optional list of {metric, regex} entries; each regex is
                   searched (re.search) over the combined stdout+stderr of a
                   send and a match sets usage[metric] from capture group 1
                   (or the whole match when no groups), as float when numeric
                   else str. Lets arbitrary agents surface token/cost totals.

The child environment always includes TETHER_SESSION_ID, TETHER_PROJECT_DIR and
(when known) TETHER_MISSION; user `env` entries take precedence.

Process containment: each child is spawned in its own process group/session so
timeouts and cancel() can terminate the whole process tree, not just the
immediate child. Stdlib only: on POSIX the group gets SIGTERM then SIGKILL; on
Windows the child gets CREATE_NEW_PROCESS_GROUP and the tree is terminated via
`taskkill /PID <pid> /T [/F]`.
"""
from __future__ import annotations

import atexit
import codecs
import logging
import os
import re
import shlex
import signal
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from tether.adapters.base import AgentAdapter, SessionInfo
from tether.models import AgentState

log = logging.getLogger("tether.adapters.command")

# Seconds between graceful termination (SIGTERM / taskkill) and force kill.
TERMINATE_GRACE_SECONDS = 3.0
# Extra window granted to reader threads to drain residual buffered output
# after the direct child has exited (success / cancel paths). Normally the
# exiting child closes the pipes and readers hit EOF immediately, but a
# descendant that inherited the write-ends can keep them open indefinitely;
# joins are bounded by this so send() cannot hang on such stragglers.
READER_JOIN_GRACE_SECONDS = 2.0


def _spawn_kwargs() -> Dict[str, Any]:
    """Platform-specific process-group isolation kwargs for Popen."""
    kwargs: Dict[str, Any] = {}
    if os.name == "nt":
        # New console process group so the tree can be signalled as a unit;
        # guard for builds that lack the constant.
        flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", None)
        if flags is not None:
            kwargs["creationflags"] = flags
    else:
        # Own session/process group: signals can address the whole tree.
        kwargs["start_new_session"] = True
    return kwargs


class CommandAdapter(AgentAdapter):
    name = "command"
    verified = True
    known_settings: frozenset[str] = frozenset(
        {"command", "timeout_seconds", "prompt_via_stdin", "env",
         "usage_patterns"}
    )
    # Capabilities (dogfood-09): cancel() terminates the whole process tree;
    # each send is a full one-shot prompt→result round trip; usage is parsed
    # from output via usage_patterns. Streaming (dogfood-32) is opt-in: the
    # adapter can deliver stdout/stderr chunks in real time, but only when a
    # stream_callback is installed; without one, sends behave exactly as
    # before.
    supports_cancel = True
    supports_process_tree_kill = True
    supports_streaming = True

    def __init__(self, settings: Optional[Dict[str, Any]] = None,
                 default_timeout: int = 1800) -> None:
        super().__init__(settings)
        self.default_timeout = default_timeout
        # Active child processes by session id, so cancel(session) can
        # terminate work that is currently in flight.
        self._active_procs: Dict[str, subprocess.Popen] = {}
        # Backstop: a session that ends by any path we did not anticipate
        # (uncaught exception, os._exit, a mission aborted mid-send) must not
        # leave a launcher binary's children running. Registered per instance
        # and fired at interpreter exit.
        atexit.register(self._reap_all)
        self._proc_lock = threading.Lock()
        # Opt-in streaming hook (dogfood-32): when set, each stdout/stderr
        # chunk is passed to it as it arrives. Never set by configuration;
        # callers install it programmatically per adapter instance.
        self.stream_callback: Optional[Callable[[str], None]] = None

    @property
    def command(self) -> list[str]:
        cmd = self.settings.get("command")
        if not cmd or not isinstance(cmd, list) or not all(isinstance(p, str) for p in cmd):
            raise ValueError("CommandAdapter requires settings['command'] as a list of strings")
        return cmd

    def is_available(self) -> tuple[bool, str]:
        try:
            cmd = self.command
        except ValueError as e:
            return False, str(e)
        if not cmd:
            return False, "empty command"
        binary = shutil_which(cmd[0]) if not Path(cmd[0]).exists() else cmd[0]
        if binary is None:
            return False, f"binary not found on PATH: {cmd[0]}"
        return True, ""

    def start_session(self, project_dir: str, session_id: str) -> SessionInfo:
        return SessionInfo(session_id=session_id, project_dir=project_dir)

    def _render(self, part: str, prompt: str, session: SessionInfo) -> str:
        return (
            part.replace("{prompt}", prompt)
            .replace("{project_dir}", session.project_dir)
            .replace("{session_id}", session.session_id)
        )

    # -- process-tree termination --------------------------------------------

    def _reap_group(self, proc: subprocess.Popen,
                    grace_seconds: float = TERMINATE_GRACE_SECONDS) -> None:
        """Kill whatever is left of ``proc``'s process GROUP.

        Distinct from :meth:`_terminate_tree`, which is about stopping work
        that is still in flight and so gives up once the direct child exits.
        That early return is correct there and wrong here: ``start_new_session``
        puts the child in its own group, but the child is a launcher, not the
        work. ``opencode run`` spawns its own descendants and then exits, so by
        the time we look, the tracked pid is a zombie while its children are
        very much alive and still writing to the project.

        This is why a session could leak thousands of live agent processes:
        the only teardown path (cancel) is reached on Ctrl-C or when the
        direct child is still running, so a launcher that exits after spawning
        descendants leaves those descendants in the group to be reaped here.
        """
        if os.name == "nt":
            self._windows_terminate_tree(proc, grace_seconds)
            return
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            return
        self._await_exit(proc, grace_seconds)
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            pass

    def _terminate_tree(self, proc: subprocess.Popen,
                        grace_seconds: float = TERMINATE_GRACE_SECONDS) -> None:
        """Best-effort termination of the full process tree behind ``proc``.

        Graceful termination first (SIGTERM to the process group on POSIX,
        ``taskkill /T`` without /F on Windows), then a force kill after
        ``grace_seconds``. Never raises.
        """
        if proc.poll() is not None:
            return
        if os.name == "nt":
            self._windows_terminate_tree(proc, grace_seconds)
            return
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except OSError:
            try:
                proc.terminate()
            except OSError:
                pass
        self._await_exit(proc, grace_seconds)
        if proc.poll() is not None:
            return
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            try:
                proc.kill()
            except OSError:
                pass
        self._await_exit(proc, grace_seconds)

    def _windows_terminate_tree(self, proc: subprocess.Popen,
                                grace_seconds: float) -> None:
        """Windows best-effort tree kill: taskkill /T, graceful then forced."""
        pid = str(proc.pid)
        no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        for force in (False, True):
            argv = ["taskkill", "/PID", pid, "/T"]
            if force:
                argv.append("/F")
            try:
                subprocess.run(argv, capture_output=True, check=False,
                               timeout=grace_seconds, creationflags=no_window)
            except (OSError, subprocess.SubprocessError):
                pass
            self._await_exit(proc, grace_seconds)
            if proc.poll() is not None:
                return
        try:
            proc.kill()
        except OSError:
            pass

    @staticmethod
    def _await_exit(proc: subprocess.Popen, timeout: float) -> None:
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            pass
        except OSError:
            pass

    def _apply_usage_patterns(self, output: str,
                              usage: Dict[str, Any]) -> None:
        """Config-driven usage/cost telemetry (dogfood-20).

        Applies each configured ``usage_patterns`` entry's regex (re.search)
        to the combined stdout+stderr of a send; on a match records
        ``usage[metric]`` from capture group 1 (or the whole match when the
        pattern has no groups) as float when numeric, else str. Best-effort:
        malformed entries and non-matching patterns are skipped silently so
        adapters that emit no usage output are unaffected.
        """
        patterns = self.settings.get("usage_patterns")
        if not isinstance(patterns, list):
            return
        for entry in patterns:
            if not isinstance(entry, dict):
                continue
            metric = entry.get("metric")
            regex = entry.get("regex")
            if (not isinstance(metric, str) or not metric
                    or not isinstance(regex, str) or metric in usage):
                continue
            try:
                match = re.search(regex, output)
            except re.error:
                continue
            if match is None:
                continue
            value = match.group(1) if match.groups() else match.group(0)
            try:
                usage[metric] = float(value)
            except (TypeError, ValueError):
                usage[metric] = str(value)

    # -- adapter contract -----------------------------------------------------

    def send(self, prompt: str, session: SessionInfo) -> AgentState:
        via_stdin = bool(self.settings.get("prompt_via_stdin"))
        # When piping the prompt via stdin, {prompt} renders as empty in argv.
        rendered_prompt = "" if via_stdin else prompt
        argv = [self._render(p, rendered_prompt, session) for p in self.command]
        stdin_data: Optional[str] = prompt if via_stdin else None
        env = dict(os.environ)
        # Standard Tether context vars (documented in docs/ADAPTERS.md);
        # user-provided env wins on conflicts.
        env["TETHER_SESSION_ID"] = session.session_id
        env["TETHER_PROJECT_DIR"] = session.project_dir
        if session.metadata.get("mission_name"):
            env["TETHER_MISSION"] = str(session.metadata["mission_name"])
        env.update({str(k): str(v) for k, v in (self.settings.get("env") or {}).items()})
        timeout = int(self.settings.get("timeout_seconds", self.default_timeout))
        cwd = session.project_dir
        try:
            proc = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE if via_stdin else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,
                cwd=cwd,
                env=env,
                shell=False,
                **_spawn_kwargs(),
            )
        except FileNotFoundError as e:
            return AgentState(status="unavailable", error=f"command not found: {e}")
        except OSError as e:
            return AgentState(status="failed", error=f"failed to run command: {e}")

        with self._proc_lock:
            self._active_procs[session.session_id] = proc
        timed_out = False
        interrupted = False
        started_at = time.monotonic()

        # Streaming readers (dogfood-32): background threads drain stdout and
        # stderr chunk-by-chunk so a configured stream_callback sees output in
        # real time, while the full text still accumulates here for audit.
        # Reads go through the streams' raw layer (one read syscall per chunk,
        # bypassing the buffer) so delivery stays immediate even for partial
        # lines. The full-output guarantee matches communicate(): logs contain
        # everything both streams emitted.
        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        callback = self.stream_callback

        def _pump(stream: Any, sink: list[str]) -> None:
            if stream is None:
                return
            source = getattr(stream, "raw", None) or stream
            # Incremental UTF-8 decoding (dogfood-33 review fix): raw read
            # chunks can split a multibyte character across the boundary;
            # the decoder buffers the partial sequence instead of mangling
            # it, so neither the logs nor the callback ever see a broken
            # character. Decoded text is still emitted per read for
            # real-time streaming.
            decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

            def _emit(text: str) -> None:
                if not text:
                    return
                sink.append(text)
                if callback is not None:
                    # Streaming is best-effort observability: a
                    # misbehaving callback never breaks the send itself.
                    try:
                        callback(text)
                    except Exception:
                        pass

            try:
                while True:
                    data = source.read(8192)
                    if not data:
                        break
                    _emit(decoder.decode(data))
            except OSError:
                pass
            finally:
                # final=True flushes any truncated trailing sequence as
                # U+FFFD so nothing buffered in the decoder is lost.
                _emit(decoder.decode(b"", final=True))
                try:
                    stream.close()
                except OSError:
                    pass

        def _feed_stdin() -> None:
            # The prompt may exceed the pipe buffer; writing it off-thread
            # keeps the wait below deadlock-free regardless of child behavior.
            stdin = proc.stdin
            if stdin is None:
                return
            try:
                stdin.write((stdin_data or "").encode("utf-8"))
                stdin.flush()
            except (OSError, ValueError):
                pass
            finally:
                try:
                    stdin.close()
                except OSError:
                    pass

        stdin_thread: Optional[threading.Thread] = None
        if via_stdin and proc.stdin is not None:
            stdin_thread = threading.Thread(target=_feed_stdin, daemon=True)
            stdin_thread.start()
        readers = [
            threading.Thread(target=_pump, args=(proc.stdout, stdout_chunks),
                             daemon=True),
            threading.Thread(target=_pump, args=(proc.stderr, stderr_chunks),
                             daemon=True),
        ]
        for thread in readers:
            thread.start()
        try:
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                # Terminate the whole tree; closing the pipes then lets the
                # reader threads hit EOF with whatever output the child
                # produced before it died. Bounded join so an escaped
                # descendant holding the pipes cannot hang us forever.
                self._terminate_tree(proc)
                deadline = time.monotonic() + 2 * TERMINATE_GRACE_SECONDS + 1.0
                for thread in readers:
                    thread.join(timeout=max(0.0, deadline - time.monotonic()))
            else:
                # Bounded drain (dogfood-33): a descendant that inherited the
                # pipe write-ends can keep them open long after the direct
                # child exited; never block send() on such stragglers. In the
                # normal case readers hit EOF right away and finish well
                # within the grace window.
                deadline = time.monotonic() + READER_JOIN_GRACE_SECONDS
                for thread in readers:
                    thread.join(timeout=max(0.0, deadline - time.monotonic()))
            if stdin_thread is not None:
                stdin_thread.join(timeout=2 * TERMINATE_GRACE_SECONDS)
        except BaseException:
            # Keep the handle registered (do not unregister below) so a later
            # cancel(session) can still reap an orphaned process, e.g. after
            # Ctrl-C interrupts this send(). Reader threads are daemons; they
            # end when the pipes close.
            interrupted = True
            raise
        finally:
            # Reap the group BEFORE forgetting the handle. The direct child
            # has usually exited by now, but a launcher binary leaves its own
            # children behind, and dropping the last reference here is what
            # leaked them. _reap_group is a no-op when the group is already
            # empty, so this costs nothing on a clean one-shot command.
            try:
                self._reap_group(proc)
            except Exception:  # noqa: BLE001 - teardown must never mask
                log.debug("Process-group reap failed", exc_info=True)
            if not interrupted:
                with self._proc_lock:
                    if self._active_procs.get(session.session_id) is proc:
                        del self._active_procs[session.session_id]

        stdout = "".join(stdout_chunks)
        stderr = "".join(stderr_chunks)
        logs = (f"$ {' '.join(shlex.quote(a) for a in argv)}\n"
                f"{stdout}{stderr}")
        # Basic telemetry surfaced into report.json by the orchestrator.
        usage: Dict[str, Any] = {
            "elapsed_seconds": time.monotonic() - started_at,
            "exit_code": proc.returncode,
        }
        # Config-driven usage/cost extraction over the raw combined output
        # (completed AND failed sends alike; timeouts included).
        self._apply_usage_patterns(f"{stdout}{stderr}", usage)
        if timed_out:
            return AgentState(
                status="failed",
                logs=logs,
                error=f"command timed out after {timeout}s: {argv[0]}",
                usage=usage,
            )
        if proc.returncode == 0:
            return AgentState(status="completed", logs=logs,
                              result={"exit_code": 0}, usage=usage)
        return AgentState(
            status="failed", logs=logs, error=f"exit code {proc.returncode}",
            result={"exit_code": proc.returncode}, usage=usage,
        )

    def _reap_all(self) -> None:
        """Reap every still-tracked process group. Never raises."""
        with self._proc_lock:
            procs = list(self._active_procs.values())
        for proc in procs:
            try:
                self._reap_group(proc)
            except Exception:  # noqa: BLE001 - best effort at exit
                log.debug("Final reap failed for pid %s", proc.pid,
                          exc_info=True)

    def cancel(self, session: SessionInfo) -> None:
        """Terminate the active command for this session, if any.

        Graceful termination first, then a force kill of the whole process
        tree after a short grace period. No-op when nothing is running.
        """
        with self._proc_lock:
            proc = self._active_procs.get(session.session_id)
        if proc is None or proc.poll() is not None:
            return
        self._terminate_tree(proc)


def shutil_which(binary: str) -> Optional[str]:
    import shutil

    return shutil.which(binary)
