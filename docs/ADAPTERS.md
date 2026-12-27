# Adapters

## The interface

Every adapter implements `tether.adapters.base.AgentAdapter`:

| Method | Purpose |
|---|---|
| `is_available()` | `(bool, reason)` — binary/config check |
| `start_session(project_dir, session_id)` | begin a session |
| `send(prompt, session)` | send a prompt, return `AgentState` |
| `cancel(session)` | best-effort stop |
| `plan_prompt` / `execute_prompt` / `repair_prompt` | default prompt builders (overridable) |

`AgentState` carries: `status` (pending/running/needs_input/completed/failed/cancelled/unavailable), `logs`, structured `result`, `changed_files`, `error`, optional `usage`.

Dry-run is enforced by the orchestration core before any adapter call, so every adapter supports it for free.

## Capability metadata

Every adapter declares static capability flags as class attributes on
`AgentAdapter` (safe defaults; subclasses override only what is true):

| Attribute | Meaning | Default |
|---|---|---|
| `supports_cancel` | `cancel(session)` terminates actively running work | `False` |
| `supports_process_tree_kill` | termination covers the whole child process tree | `False` |
| `supports_usage` | parses token/cost usage from agent output | `False` |
| `supports_streaming` | incremental / interactive session support | `False` |
| `one_shot` | each `send()` is a full prompt→result round trip | `True` |

Built-ins (`tether adapters list` shows these as the CAPABILITIES column):

| Adapter | cancel | tree-kill | usage | streaming | one-shot | maturity |
|---|---|---|---|---|---|---|
| mock | no | no | no | no | yes | verified |
| command | yes | yes | no | opt-in | yes | verified |
| opencode | yes* | yes* | no | opt-in* | yes | verified |
| pi | yes* | yes* | no | opt-in* | yes | experimental |

\* inherited from the generic command plumbing; it is the presets'
*agent-level* behavior that remains unverified. Streaming is **opt-in**: it
means the adapter CAN deliver output chunks to an installed
`stream_callback`, not that sends became interactive (see CommandAdapter
below).

## Reviewer sessions (review gate)

The optional mission review gate opens a fresh session on the **mission's own
adapter instance** and sends an adversarial review prompt over the captured
change; the reviewer is just another `send()` — no extra interface. Setting
`review.adapter` in the contract routes that session through a **different
adapter** (resolved from the same adapters config; its availability is checked
before the run), so independent review needs no core-loop changes — when
unset, the gate remains self-review by the mission adapter. Multi-reviewer
consensus (`review.reviewers`, dogfood-32) consults EVERY named adapter —
each resolved via the registry on its own fresh session — and aggregates the
verdict per `review.consensus` (`"all"` = unanimous, `"majority"` = strictly
more approvals than rejections, ties fail safe); per-reviewer outcomes are
recorded in `report["review"]["reviewers"]`.

## Experimental vs verified (promotion criteria)

`verified` is earned, not declared. An adapter may claim `verified=true` only
when all of the following hold:

1. **Live probe**: a trivial prompt sent through the adapter's real CLI
   (the `tether adapters smoke <name>` run) completes successfully. Stub
   executables are never sufficient evidence.
2. **Demonstrated real-mission behavior**: at least one recorded Tether
   mission ran end-to-end through the adapter against a real project
   (`completed` agent state, verification passed), showing behavior beyond
   trivial probes and stub executables.
3. **Honest metadata**: `name`, `verified`, and the five capability flags
   match observed behavior.

Until then an adapter stays `experimental`. A passing live probe alone is not
sufficient evidence. pi remains `experimental` today: its command
shape was checked against `--help` output, but neither a live probe
nor a real mission has been recorded for it. opencode met all three criteria
on 2026-08-22 and is promoted accordingly (record below).

### Promotion record: opencode verified=true (2026-08-22)

1. **Live probe**: a live probe of the real `opencode` CLI passed.
   Certificate: `.tether/certificates/opencode-20260822T142025Z.json`.
2. **Demonstrated real-mission behavior**: mission
   `dogfood-14-real-adapter-and-operational-intelligence` ran end-to-end
   through the real `opencode` CLI against this very repository as Tether
   session `7dd812e7b0e1` (agent completed, verification passed) — this
   document update itself ships in that session's change set.
3. **Metadata**: the earned status is recorded here per the promotion
   criteria. The preset's *static* class tag (`OpencodeAdapter.verified`,
   which `tether adapters list` prints) was flipped to `true` in a direct
   follow-up (2026-08-22) together with the test that pins it, after three
   further end-to-end real missions through the real CLI
   (`dogfood-16-review-gate-live`, `dogfood-17-independent-reviewer-and-routing`,
   `dogfood-18-review-telemetry`) satisfied the promotion criteria.

## MockAdapter (verified)

Fully local and deterministic. Scenarios (via config `adapters.mock.scenario`):

- `success` — always completes
- `fail_then_succeed` — first execution send fails, subsequent sends succeed (planning always succeeds)
- `always_fail` — never succeeds

## CommandAdapter (verified, generic)

The main real-world integration point. Settings:

```yaml
adapters:
  myagent:
    command: ["myagent", "--prompt", "{prompt}"]   # required, list of argv strings
    prompt_via_stdin: false   # true = pipe prompt to stdin instead of {prompt}
    env: {}                   # extra environment variables
    timeout_seconds: 1800
```

Placeholders in any argv part: `{prompt}`, `{project_dir}`, `{session_id}`.

When `prompt_via_stdin`: true, the prompt is piped to the command's stdin and `{prompt}` renders as an **empty string** in argv (so a trailing `"{prompt}"` part stays present but empty). The prompt never appears in the process argv, keeping it out of `ps` output.

### Injected environment variables

Every CommandAdapter child process receives standard Tether context variables
(added automatically; user `env` entries win on conflicts):

- `TETHER_SESSION_ID` — the tether session id
- `TETHER_PROJECT_DIR` — absolute path of the target project
- `TETHER_MISSION` — mission name, when known

Behavior: runs once per `send`, captures stdout/stderr as logs, exit 0 => completed, nonzero => failed, spawn failure => unavailable, timeout => failed. The child is spawned via `subprocess.Popen` with `shell=False`. All of this is covered by tests using stub executables (`tests/test_adapter_harness.py`) — no real agent binaries required. The orchestrator also calls `is_available()` itself before starting a run and fails fast when the adapter is unavailable.

### Opt-in output streaming (dogfood-32)

`CommandAdapter.supports_streaming = True`, but streaming never happens
unless a caller installs a callback on the instance:

```python
adapter.stream_callback = lambda chunk: print(chunk, end="")  # chunk: str
```

With a callback installed, `send()` drains stdout and stderr with background
reader threads and hands every chunk to the callback as it arrives — live
progress without changing the adapter contract. Guarantees:

- The `send(prompt, session)` signature and one-shot semantics are untouched.
- Without a `stream_callback` (the default `None`) behavior is identical to
  before.
- Logs still accumulate the FULL combined output for audit, and
  `usage_patterns` extraction still runs over the complete output.
- Process-tree containment is preserved: timeouts and `cancel()` terminate
  the whole group (SIGTERM then SIGKILL on POSIX), and reader threads end
  when the pipes close.
- Callback exceptions are swallowed — streaming is best-effort observability,
  never a way to fail a send.

Current limitations (accepted-by-design): when an agent leaves a surviving
straggler descendant holding its stdout/stderr, `send()` still returns
promptly. The exact bound: daemon reader threads drain both pipes and are
joined with a grace of `READER_JOIN_GRACE_SECONDS = 2.0` (in
`tether.adapters.command`) after the direct child exits; output arriving on
a still-held-open pipe after that grace may be truncated from the captured
logs, and the pipe fds stay open until the straggler exits or is reaped.
Because the readers are daemon threads they can never keep Tether itself
alive. While a straggler lives, its inherited pipe fds stay open, so
outstanding readers/fds scale with the number of surviving stragglers —
once each straggler exits or is reaped, its daemon reader terminates and
the fd is released, so nothing accumulates beyond the set of still-living
stragglers. All of these claims are pinned by the acceptance tests in
`tests/test_reader_straggler.py`.

## OpencodeAdapter / PiAdapter — thin CommandAdapter presets

Thin presets over CommandAdapter. The command shapes were checked against the
`--help` output of locally installed CLIs (2026-08):

- opencode: `["python3", "scripts/opencode_tty.py", "opencode-go/deepseek-v4.1-flash", "{prompt}"]`
  (scripts/opencode_tty.py runs `opencode run -m opencode-go/deepseek-v4.1-flash` under a PTY via `script -q /dev/null` and sanitizes the prompt to ASCII; the `-m` model pin avoids a server error some
  installations hit on bare `opencode run`; the wrapper passes no `--auto`)
- pi: `["pi", "--print", "{prompt}"]` (`--print` = non-interactive mode)

**`--auto` and `sandbox_mode` are a pair; neither is safe alone.** The opencode
CLI gates its own file access, and run non-interactively it auto-rejects
anything outside the project directory. The shipped preset passes no `--auto`
and `scripts/opencode_tty.py` runs `opencode run -m <model>` without it, so
that auto-rejection is the default. For a multi-repo mission that means the
reviewer cannot read the sibling repositories the mission is explicitly scoped
to — observed three times as `no valid review verdict found in reviewer
output`, on runs whose other eight gates were green. Instructing the model to
prefer a different tool reduced that to roughly 1 run in 3, which is
mitigation rather than enforcement.

A user who overrides the command with `--auto` for multi-repo work must pair
it with `sandbox_mode: enforce`: `--auto` stops the CLI's auto-rejection at
the model layer, so the safety it gives up must be held by Tether's own write
sandbox. **Any project using this preset should set `sandbox_mode: enforce`**,
and the shipped configs in this repository enforce; `enforce` also widens
detection by unioning the filesystem-manifest diff into the changed-file set,
so a write to a gitignored path is caught instead of passing unnoticed. Under
the default `warn` that class of write is invisible to the sandbox gate.
`tests/test_safety.py` pins the pairing and that the shipped preset command
passes no `--auto`.

End-to-end behavior (provider/model setup, exit codes, session handling) is
**not** exercised by Tether's tests. opencode's real-world behavior has
additionally been demonstrated outside the test suite — a live probe plus a
full real mission (see the promotion record above); pi remains unverified.
Override the command template in `tether.yaml` if your version differs:

```yaml
adapters:
  opencode:
    command: ["opencode", "run", "--your-actual-flag", "{prompt}"]
```

Both fail cleanly when the binary is missing; the maturity each one reports in
`tether adapters list` reflects its static class tag (see capability table and
promotion record above).

### Known limitations & workarounds

- **TTY requirement**: Some opencode installations require a PTY for proper
  Unicode rendering and output parsing. The `scripts/opencode_tty.py` wrapper
  (in this repository) creates a pseudo-terminal via `script` and sanitizes
  output. Missions
  that use opencode for code generation may need this wrapper when running in
  non-interactive environments (CI, Tether clean-room). The `command` adapter
  can substitute a local stub when opencode is unavailable.
- **Model pin**: The `-m opencode-go/deepseek-v4.1-flash` model pin (via
  `scripts/opencode_tty.py`) is required to avoid server errors with some
  opencode versions. Override in `tether.yaml` if your installation uses a
  different default model.
- **Network dependency**: opencode requires network/API access. Missions using
  `adapter: mock` or `adapter: command` as substitutes work offline but do not
  exercise the real agent.

## Adding a new adapter

1. Subclass `AgentAdapter` (or `CommandAdapter` if a command template suffices).
2. Set `name`, `verified` and the five capability flags honestly.
3. Register it: `tether.adapters.register("myname", MyClass)` (or add to `_REGISTRY` in `src/tether/adapters/__init__.py`).
4. Optionally add a preset class in `experimental.py` with documented assumptions.
5. Verify behavior: `tether adapters smoke myname` must pass, and a real
   mission must demonstrate behavior, before `verified` may be claimed
   (see promotion criteria above).

No changes to the core loop are needed or allowed for agent-specific behavior.
