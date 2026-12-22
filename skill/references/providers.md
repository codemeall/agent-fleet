# Provider adapters

`providers.toml` is the shipped adapter configuration; `fleet providers` prints it merged with personal overrides. Adapter command templates are trusted local executable configuration, not safe inputs from tickets. Model, effort and prompt substitutions are shell-quoted by the runtime. Keep account setup separate from model data.

All model IDs and efforts are examples tied to accounts and CLI versions. Before routing, authenticate through the owner's normal process. `doctor` checks binary presence and login signals, including the login command's exit status, and checks every tier model against the account's list where the CLI can list models (`models` field: Cursor, Antigravity, OpenCode, and Codex through `codex debug models`, which also lists each model's efforts). For Codex doctor also shows the configured default from `config.toml`; Claude's `opus`/`sonnet` aliases follow the current model. Doctor spends no model call and does not guarantee model access. A passing doctor is a preflight check, not an end-to-end compatibility claim.

## Tested CLI versions

What each shipped adapter was last checked against, from the changelog and the reviews in this repository. **Live-checked** means a real, signed-in CLI ran in a pane: launch with a first prompt, follow-up input and the quit sequence back to the shell. **Flags read from `--help` only** means the launch line was written from the CLI's help output; no Fleet worker was run on it.

| Adapter | CLI (`bin`) | Version | Checked | How |
| --- | --- | --- | --- | --- |
| `claude`, `claude-co` | Claude Code (`claude`) | 2.1.318 (2.1.284 earlier); 2.1.326 for the quit sequence and the permission prompt | 2026-11-04 (2026-09-30; 2026-11-17) | Flags read from `--help` only; on 2.1.326, `/exit` was live-checked in tmux at an idle prompt and at a Bash permission prompt, with and without `escape` first |
| `codex` | Codex CLI (`codex`) | 0.156.1; tier models from 0.177.4's catalog (2026-12-15); 0.167.0 for the quit sequence and the rate-limit menu | 2026-09-30 (2026-11-17) | Flags read from `--help` only; on 0.167.0, `/quit` was live-checked in tmux after a turn, with and without `notice.hide_rate_limit_model_nudge`, and at an approval prompt, with and without `escape` first |
| `cursor` | Cursor Agent (`cursor-agent`) | 2026.11.19-f005e9d (2026.09.28 earlier) | 2026-12-22 | Live-checked: `fleet smoke` writer accepted; quit at an approval prompt, with and without `escape` first. A reviewer (Grok) stopped at an approval prompt |
| `agy` | Antigravity (`agy`) | 1.6.2 (1.3.0 earlier); models and efforts listed on 1.6.0 | 2026-12-22 (2026-10-06) | Live-checked: `fleet smoke` writer and reviewer handed back once read-only commands were allowed (below); quit at an approval prompt, with and without `escape` first |
| `opencode` | OpenCode (`opencode`) | 1.18.34 | 2026-10-06 | Live-checked. **2.4.3 refuses the launch line** (`Unrecognized flag: --model`, 2026-12-22) |

`tests/test_adapters_smoke.py` runs every shipped adapter through `fleet launch`, `wait` and `stop` in headless tmux against a fake executable named after its `bin`, which accepts only the exact command line the adapter builds (model, effort, session and resume fragments, Codex's `-c` overrides, Cursor's `--trust`, OpenCode's `--prompt`) and quits only on the adapter's own quit sequence. Those tests use fakes: they prove the launch line's shape and the quit sequence, not that a CLI version accepts them, that the account is signed in or that a model is offered. Re-check a CLI live after it changes its flags, and update this table.

### Live smoke, 2026-12-02

`fleet smoke --providers claude,codex --yes-paid` and two hand-run waves, on Claude Code 2.1.334, Codex CLI 0.172.0 and tmux 3.6a, in throwaway repositories with `auto_trust` on. Each ticket wrote one line to one file, checked with `grep -qx`.

| What ran | Result |
| --- | --- |
| The smoke on the shipped defaults (TUI writers, TUI reviewers) | Both writers handed back (about 20 s and 45 s) and the Claude ticket was reviewed by Codex and accepted. The Claude reviewer stopped at a permission prompt in one run of two, for `shasum`: manual mode asks before any command outside Claude's read-only set |
| The smoke with `review_transport = "headless"` | All 14 steps passed: both tickets written, cross-reviewed and accepted, and `check` clean |
| Two TUI writers, then `tmux kill-server` 12 s after launch | Both runners wrote their exit receipts. `wait` printed `EXITED` for each within 10 s and never a bare `TIMEOUT`; no process was left. `launch <id> --resume` (Claude) and `launch <id>` (Codex) started a new server, and both handed back with their gate passing |
| Two [headless workers](#headless-workers), with `scope_permissions` on | Each edited only its own file, replied with a `needs-verification` report and exited. `fleet stop` ended a running Codex worker in about a second and left no process |

Before the prompt rule added after 0.1.0-preview.41, the same smoke stopped at a Claude permission prompt three ways: a first command that used a shell variable ("A variable in this command can't be checked before it runs"), `echo "grep exit: $?"` chained after the ticket's check, and a reviewer's `shasum` and `xxd`. Fleet answers none of them ([prompts Fleet never answers](#prompts-fleet-never-answers)); in a real run `wait` reports the worker `STALLED` and the owner answers in its pane.

Not covered: cmux, a worktree run, Cursor, Antigravity, OpenCode, and Codex's `notify` signal on its own.

### Profile flags checked

What was checked on 2026-11-05 for the [launch profiles](#permission-profiles). Only Claude Code is installed where this was done; nothing was launched.

| Adapter | Flags its launch line and profiles use | How they were checked |
| --- | --- | --- |
| `claude`, `claude-co` | `--session-id`, `--resume`, `--model`, `--effort`, `--permission-mode manual`, and with [hooks](#claude-hooks) `--settings <file>` | `claude --help` on 2.1.318: every flag listed, `manual` is among `--permission-mode`'s choices (`acceptEdits`, `auto`, `bypassPermissions`, `manual`, `dontAsk`, `plan`), and `--settings` takes "a settings JSON file or a JSON string". The 2.1.318 binary's own mode table titles it "Manual" and stores it as `default`, the name older versions' `--help` used. `fleet doctor claude` printed `flags listed by claude --help`; doctor also checks `--settings` for an adapter with hooks. The hook schema is in [what was checked](#what-was-checked). |
| `codex` | `-m`, `-c`, `-s workspace-write`, `-a on-request` | Read, not run, in the Codex source at commit `9ff072d` (2026-11-04): `utils/cli/src/shared_options.rs` (`-m, --model`; `-s, --sandbox` with `read-only`, `workspace-write`, `danger-full-access`), `tui/src/cli.rs` (`-a, --ask-for-approval`: `on-request` or `never`), `utils/cli/src/config_override.rs` (`-c, --config`, global). No `codex --help` was run. |
| `cursor` | `--model`, `--trust` | Checked live on 2026-12-22 with Cursor's CLI 2026.11.19: both are in its `--help`, and with `--trust` the TUI started in a new folder without a trust question. Cursor's docs also name the CLI `agent`; that was not checked either, and doctor only names `agent` when `cursor-agent` is missing. |
| `agy` | `--model`, `--effort`, `--mode accept-edits`, `-i` | Unchanged since the 1.3.0 live check and the 1.4.8 `--help` listing; not re-checked. |
| `opencode` | `--model`, `--prompt` | Unchanged since the 1.18.34 live check. Its docs (opencode.ai) were unreachable from this session, so no narrower agent for reviewers was checked and none is shipped. |

`fleet doctor` repeats the help check on the owner's machine for every enabled adapter (see [below](#permission-profiles)), which is how drift in a newer CLI shows up.

### Headless lines checked

What was checked on 2026-11-05 for [headless reviewers](#headless-reviewers). Nothing was launched against a real account: the lines' shape and Fleet's handling of each CLI's output are proven by fakes in `tests/test_headless.py`, not by a real run.

| Adapter | Headless line | How it was checked |
| --- | --- | --- |
| `claude`, `claude-co` | `-p --output-format json --model … --effort … --permission-mode manual --permission-prompts none` | `claude --help` on 2.1.318 lists every flag: `-p/--print`, `--output-format` (`json`: "single result"), `manual` among `--permission-mode`'s choices, and `--permission-prompts host\|none`, where `none` means "anything that would prompt is denied automatically; the permission mode still decides everything else". The headless docs (code.claude.com/docs/en/headless, read 2026-11-05) say a manual-mode `-p` run denies any call that needs approval and that `--permission-prompts none` tells Claude not to retry it (2.1.259 or later); the Agent SDK reference gives the `json` result's fields: `result` (the final text), `is_error`, `usage` (`input_tokens`, `output_tokens`, `cache_read_input_tokens`, `cache_creation_input_tokens`) and `permission_denials` (`tool_name`, `tool_input`). `fleet doctor claude` with `review_transport = "headless"` printed no headless-flag warning. |
| `codex` | `exec --json -m … -c model_reasoning_effort=… -s read-only -c approval_policy=never` | Read, not run, in the Codex source at commit `9ff072d` (2026-11-04): `exec/src/cli.rs` (`--json` prints JSONL events; a prompt argument with stdin that is not a terminal only appends a non-empty stdin, so Fleet passes an empty one), `exec/src/lib.rs` (exec sets `approval_policy = never` unless the owner's config turns on `auto_review`, hence the explicit `-c approval_policy=never`), `exec/src/exec_events.rs` (`item.completed` with an `agent_message` carries the final text; `turn.completed` carries `usage`: `input_tokens`, which includes `cached_input_tokens`, `output_tokens`, `cache_write_input_tokens`), `protocol/src/protocol.rs` (`never`: failures go back to the model and are never escalated). No `codex exec --help` was run. |
| `cursor` | none | No Cursor CLI here and nothing checked; its print mode is not shipped. |
| `agy` | none | Its non-interactive mode was never checked; none is shipped. |
| `opencode` | none | `opencode run` exists (it takes `--variant`), but its output format and a read-only agent were not checked (its docs were unreachable), so none is shipped. |

An owner may add a `headless` line for another adapter in the user config once they have checked it: its own flags must deny every write and every prompt, since Fleet counts it as read-only.

## Turning providers on and off

Which providers are on is the owner's decision. `fleet doctor` shows each one as `off`, as a sign-in result, or as `PLACEHOLDER`.

| Shipped | Providers |
| --- | --- |
| On | `claude`, `codex` |
| Off, supported | `cursor` (until launch is proven on it), `agy` (Antigravity), `opencode`, `claude-co` (a second Claude account) |
| Off, placeholder | `grok`, `muse` ([not supported](#placeholder-adapters)) |

```bash
fleet provider enable agy       # turn a provider on
fleet doctor agy                # then check its binary, sign-in and tier models
fleet provider disable codex    # turn one off, a shipped one included
```

`fleet provider enable|disable <name>` sets `enabled` under `[providers.<name>]` in `~/.config/agent-fleet/config.toml` (or `$FLEET_CONFIG`), creating the file or the section if needed. Every other line stays as it was, including comments (a comment on the `enabled` line is kept as written) and line endings; a symlinked config is written through to its target with its permissions. It does nothing when the provider is already in that state. If it cannot make the edit safely, for example when the config sets the provider through a dotted key or an inline table, it changes nothing and says so; the owner then edits that line by hand. A non-boolean value such as `enabled = "yes"` makes every Fleet command fail until the owner fixes it by hand. Editing the file by hand does the same thing as the command:

```toml
[providers.agy]
enabled = true

[providers.cursor]
enabled = false
```

- **Auto routing** uses enabled, authenticated providers in `defaults.prefer` order. Turning a provider on does not add it there; add its name to `prefer` under `[defaults]` yourself. `single:<name>` and `agents=` routing can name it without that; `fleet init` refuses such routing when a named provider is off or a placeholder.
- **Turning one off** stops new plans, launches, steers and review launches that name it. Workers already running on it keep running until they finish or you stop them. To move a live run off a failing provider, steer it ([steering](advanced.md#steering)) rather than turning the provider off mid-run. A run steered to a provider that is then turned off cannot launch until `fleet steer reset <run>` or a steer elsewhere.
- **Sign-in** is separate. Enabling a provider never signs it in: the owner signs the CLI in, then runs `fleet doctor <name>`.
- **Placeholders** cannot be turned on until they are filled in ([below](#placeholder-adapters)).

### Agent rules

A Fleet lead, or any other agent working in the session, follows these rules:

- Turn a provider on or off only when the owner asks for that provider in the session ("turn on Antigravity", "stop using Cursor"). A routing request such as `single:agy` that names a provider that is off is not that request: tell the owner it is off and ask.
- Use `fleet provider enable|disable <name>`, never a hand edit of the owner's config, then run `fleet doctor <name>` and report the result. If the command refuses, show the owner its message; don't edit the file. Adding to `defaults.prefer` is also the owner's call: tell them the line, don't write it.
- Never turn a provider on to get around a failure, a usage limit, a permission denial or a login prompt, and never turn one off to route a run somewhere else. Steer within the run's routing, or ask the owner.
- Never sign a CLI in, answer its login or trust prompt, or set `placeholder = false`.
- Never edit Fleet's own files in `.fleet/runs/` (`run.json`, `snapshots/`, `settings/`) to get past a refusal. When a command says they [changed outside Fleet](commands.md#fleets-own-files), tell the owner before putting Fleet's copies back.

## Folder trust

Claude Code, Codex and Antigravity ask once per folder whether to trust it. `auto_trust = true` under `[defaults]` in the owner's `~/.config/agent-fleet/config.toml` is an explicit owner opt-in (off by default; Fleet never turns it on). It writes `~/.claude.json` and the Antigravity settings; Codex gets a session flag, not a saved file. With it on, launch marks the repo trusted first, the way each adapter's `trust` field says:

| `trust` | CLI | What launch does |
|---|---|---|
| `claude-config` | Claude Code and its extra accounts | sets the project's `hasTrustDialogAccepted` in that account's `.claude.json` (`CLAUDE_CONFIG_DIR`, else `~`) |
| `codex-flag` | Codex | passes `-c projects={"<repo>"={trust_level="trusted"}}`: trust for that session only, nothing saved |
| `agy-settings` | Antigravity | adds the repo to `trustedWorkspaces` in `~/.gemini/antigravity-cli/settings.json` |

In a checkout made with `git worktree add`, Claude Code reads trust from the main checkout (checked on 2.1.334: no trust screen in a worktree of a trusted checkout). So for Claude, doctor and init count such a checkout as trusted when its main checkout is, name the main checkout when it is not, and `auto_trust` marks the main checkout as well. Codex and Antigravity are checked on the checkout's own path.

Cursor always launches with `--trust`; OpenCode asks nothing. Launch never creates a CLI's file: a CLI that has not run yet, or a file it cannot read or write, gets one stderr line and the worker shows its trust screen as before. `auto_trust` is the owner's decision. The lead never turns it on, and never answers a trust, login or permission prompt with `fleet send`.

### Worktrees

In a [worktree run](commands.md#worktree-isolation) each worker starts in its own tree outside the checkout. With `auto_trust` on, launch marks both the checkout and the worker's tree trusted, the same way: `claude-config` and `agy-settings` write both paths, and `codex-flag` passes both in one `projects={…}` table. With it off, launch warns on stderr, and init and doctor print a note, only for adapters whose trust is not known to follow the main checkout (`MAIN_ROOT_TRUST`: Claude only today), since a trust prompt there may stall the worker until the owner answers it in the pane.

A worker in a tree also needs its prompt, inbox, report and ticket, which stay in the run's folder, `.fleet/runs/<run>/`. A ticket file kept anywhere else is copied to `.fleet/runs/<run>/tickets/<id>.md` when the prompt is written, and the prompt names that copy. An adapter's `add_dir` field is a launch fragment with a `{dir}` slot; launch adds it after `{bin}` for the run's folder, and never for any other folder of the checkout. It is used only in a worktree run, and never on a headless line that runs a subcommand (`codex exec`): a root flag may not reach it, and Fleet's runner writes that report. An adapter without `add_dir` launches as before and may ask before it reads or writes those files. For Codex, `--add-dir` makes the run's folder writable, as the whole checkout is in a shared run.

What was checked, on 2026-11-05:

| CLI | Trust for a worktree path | `add_dir` | Source |
| --- | --- | --- | --- |
| Claude Code 2.1.318 | Keyed on the Git repository root, and in a linked worktree on the main checkout's root, so a trusted checkout covers its worktrees. The installed binary resolves a worktree's `.git` file through `commondir` to the main checkout before it reads `projects[…].hasTrustDialogAccepted` | `--add-dir={dir}`. Reads need no approval only inside the working directory and additional directories; `--add-dir <directories...>` takes several values, so the `=` form keeps it to one | [permissions](https://code.claude.com/docs/en/permissions) ("Permission system" table, "Working directories", "Project allow rules and workspace trust"); `claude --help`; strings of the installed binary |
| Codex | Resolves a linked worktree to its main repository before it looks up `projects."<path>".trust_level` (`resolve_root_git_project_for_trust`, merged 2025-08-22), so a trusted checkout covers its worktrees. Fleet still notes Codex for worktree runs: its config reference does not document this, and it was not re-checked against a current build | `--add-dir {dir}`: "Additional directories that should be writable alongside the primary workspace", so the `workspace-write` sandbox lets the worker write its report | [openai/codex#2585](https://github.com/openai/codex/pull/2585); `codex-rs/utils/cli/src/shared_options.rs` on `main`. Not installed here, so no `codex --help` was read |
| Cursor Agent | `--trust` is in the launch line for any folder; whether the TUI honours it is unverified, as before | none: no checked flag | none new; not installed here |
| Antigravity | Unknown whether `trustedWorkspaces` covers a worktree of a trusted folder; `auto_trust` adds the tree's own path | none: no checked flag | none; not installed here |
| OpenCode | Asks nothing | none | as before |

**Not checked live:** no signed-in CLI ran in a worktree. The Codex rows come from its source and pull request, not its `--help`. A Codex community report says Codex's own app checked trust against its generated worktree path rather than the original checkout; Fleet's `auto_trust` passes both paths for that reason. Check each with `fleet smoke` in a worktree run and record it here.

## Permission profiles

Each adapter launches a role through a profile. `profiles.worker` runs implementation tickets. `profiles.review` runs reviewers and investigate tickets, which write only their report. A profile has `args`, the fragment that fills the launch line's `{profile}` slot (dropped when empty), and a `level`, what that launch lets the CLI do without the owner answering in its pane:

| Level | Meaning |
| --- | --- |
| `read-only` | Changes nothing unasked: every edit, and every command that is not read-only, waits for the owner. |
| `workspace-write` | Edits files in the checkout without asking; commands that could reach further run in a sandbox or wait for the owner. |
| `full-access` | Edits and runs any command without asking. |

`[defaults] permission_ceiling` (default `workspace-write`) is the widest level Fleet will start. `fleet launch` (and the reviewer `fleet review` picks) refuses a profile above it, naming the adapter, the profile and the ceiling, before it touches the run. `fleet doctor` fails an enabled adapter with such a profile. Raising the ceiling is the owner's decision; the lead never edits it, and never routes to another provider just to get under it without telling the owner.

| Adapter | `worker` | `review` | Why |
| --- | --- | --- | --- |
| `claude`, `claude-co` | `--permission-mode acceptEdits`, `workspace-write` | `--permission-mode manual`, `read-only`, with or without [hooks](#claude-hooks) | Workers pass `acceptEdits`, the narrowest mode that still edits in the working directory without an owner at the pane. `auto` and `bypassPermissions` are broader than workspace-write and are not passed. On its own, `acceptEdits` also approves `mkdir`, `touch`, `rm`, `rmdir`, `mv`, `cp` and `sed` in that directory; Fleet's worker settings add ask rules, so `rm`, `rmdir`, `mv`, `cp` and `sed` still prompt the owner ([Claude hooks](#claude-hooks) has the limits). Doctor does not read `settings.json` for `permissions.defaultMode`. Reviewers pin manual mode, so a looser `defaultMode` never reaches them, and Claude asks before each edit and command. With hooks, the guard refuses every edit but the reviewer's own report, and the settings file allows that one file, so the report write needs no answer. The mode stays manual, so if the guard cannot run, any other edit still asks. |
| `codex` | `-s workspace-write -a on-request`, `workspace-write` | the same | A TUI reviewer must write its report. Under `-s read-only` that write, and any check that writes a cache, would wait for an approval, so review runs the worker's sandbox and only the review contract keeps it to its report. |
| `cursor` | no flag, `workspace-write` | the same | Edits apply without asking; commands ask unless Cursor's own config allows them (Fleet never passes `--force`). No checked interactive mode both stops edits and lets a reviewer write its report. |
| `agy` | `--mode accept-edits`, `workspace-write` | the same | Edits are approved automatically, shell commands ask. No other mode was checked. |
| `opencode` | no flag, `full-access` | the same | Its default build agent runs every tool without asking, so the default ceiling refuses it ([below](#opencode)). |

Levels are what the launch Fleet builds asks for over the CLI's own default settings. A CLI's own configuration can still widen or narrow that (Claude's settings, Cursor's CLI config, `opencode.json`), and doctor does not read it. If you widen a CLI there, raise its profile's `level` to match; if you narrow it, you may lower it. No level loosens the worker rules: whatever the level, a worker never makes network calls, installs packages, reads secrets or touches Git, and a reviewer writes only its report. Those are instructions, not OS isolation; a [headless run](#headless-reviewers) makes reviewers and investigators read-only by mechanism, and [Claude hooks](#claude-hooks) keep a TUI reviewer's edits to its report.

An owner override of `launch` written before profiles, with no `{profile}` slot, keeps working: every role runs that line as written, and it counts at the worker profile's level. An adapter that declares no profiles counts as `workspace-write`. To change one field, override just that key:

```toml
[providers.opencode.profiles.worker]
level = "workspace-write"   # only after setting `permission` in opencode.json so bash and webfetch ask
```

Doctor prints, for each enabled adapter, the binary it found, each profile's level and the ceiling. It also runs `<bin> --help` (and the launch's subcommand help, when the launch line runs one) with a 10-second timeout and warns, naming the adapter and flag, when a flag the launch line, its session fragments or its profiles use is missing from that text. A warning never fails doctor: help text is not a contract, so check the flag against the CLI's docs and a real launch. Help that exits non-zero, prints nothing or times out shows `flags unverified`. A missing binary still fails; for Cursor, doctor also names `agent` if that is what is installed (`bin_aliases`), and the owner then sets `bin`, `login` and `models` to it.

## Headless reviewers

A TUI reviewer or investigator is read-only only by its prompt, writes its own report and can stall at a permission prompt. With `review_transport = "headless"` (under `[defaults]` for every adapter that has a `headless` line, or under one adapter; default `"tui"`), reviewers and investigate tickets on that adapter run its `headless` line instead: one non-interactive CLI call whose own flags deny every write and every prompt. Implementation workers always run in a TUI. A headless run that has not finished after `headless_timeout_minutes` (under `[defaults]`, 1 to 240, default 30) is stopped, and Fleet writes a `Status: blocked` report saying so, so a hung CLI still wakes the lead.

| Adapter | Headless line (beyond model and effort) | What makes it read-only |
| --- | --- | --- |
| `claude`, `claude-co` | `-p --output-format json --permission-mode manual --permission-prompts none` | Manual mode asks before every edit and every command outside the read-only set; with nobody to answer, each such call is denied and Claude is told not to retry. |
| `codex` | `exec --json -s read-only -c approval_policy=never` | The read-only sandbox fails every write, and with approvals never asked nothing escalates out of it. |

Others ship none ([checked](#headless-lines-checked)), so a `[defaults]` headless leaves them in a TUI; `review_transport = "headless"` on an adapter without a `headless` line is a config error. `fleet doctor` names an adapter that runs reviewers headless and checks its headless line's flags against the CLI's help, as for its launch line.

- **Launch.** `fleet review` and `fleet launch --tier review`, and an investigate ticket's launch, start `fleet _headless` in the run's tmux window or cmux pane, so `fleet agents` shows it. It counts as `read-only` against `permission_ceiling`, whatever the adapter's `review` profile says, and has no session, so `--resume` refuses it.
- **Prompt.** A headless reviewer cannot write its report, so its prompt (`fleet prompt … --provider <p>`; `fleet review` passes it) says to reply with the complete report, `Status:` line and `fleet` header included, as its final message. Launch refuses a prompt written for the other transport and says how to rewrite it.
- **Report.** The runner writes the final message as `reports/<id>.md`. One without `Status: needs-verification` or `Status: blocked`, or no final message at all, becomes a `Status: blocked` report saying why, with the message and the CLI's last stderr lines quoted, so `wait` wakes the lead either way. Calls the CLI reports it denied (Claude's `permission_denials`, Codex's declined commands and failed file changes) are listed at the end under `## Denied by the read-only run`.
- **Usage.** The runner writes what the CLI reported to `usage/<id>.<token>.json` (its raw output beside it as `.out`), and reconcile records it in the ledger under the run's lock. Codex counts cached input inside its input tokens; Fleet records the uncached part as input, as Claude reports it. A CLI that reports no usage stays `unknown`.
- **Wait, stop and send.** `wait` wakes on the report exactly as for a TUI reviewer, header summary included. A headless run cannot stall at a prompt and its screen stays still while it works, so it never shows as `STALLED`; it still shows `UNREACHABLE` when its window goes. `fleet stop` sends Ctrl-C: the runner ends the CLI's process group and writes the exit receipt, without a report. A run that finished has already exited. `fleet send` only saves the message: a headless run reads its inbox when it starts.
- **Limits.** Allow rules in Claude's own settings (or a mod or `PermissionRequest` hook) still approve what they match, in manual mode as in the TUI profile; an owner who allows edits or writing commands there has widened headless reviewers too. Codex's user `config.toml` still applies apart from the sandbox and approval policy the line sets. Neither CLI's network access is changed. A CLI that hangs without exiting keeps its window until `fleet stop`.

## Headless workers

An implementation worker normally runs in a TUI and Fleet drives it by typing (#79). With `implementation_transport = "headless"` (under `[defaults]`, or under one adapter that has a `headless_worker` line) it instead runs one non-interactive call, like a [headless reviewer](#headless-reviewers), that may edit its files. This is the owner's opt-in; the default stays `tui`.

| Adapter | `headless_worker` line (beyond model and effort) | What it may do |
| --- | --- | --- |
| `claude`, `claude-co` | `-p --output-format json --permission-mode acceptEdits --permission-prompts none {settings}` | Edits are approved. With nobody to answer, every other request (a command its settings do not allow) is denied, not left waiting. Fleet's settings file keeps the scope guard, the ask rules (so `rm`, `mv` and the like are denied) and the run-directory deny rules. Turn on `scope_permissions` so the ticket's planned checks are allowed. |
| `codex` | `exec --json -s workspace-write -c approval_policy=never` | Edits and commands run inside the workspace-write sandbox; anything that would need an approval fails instead of escalating. |

- **Launch and prompt.** The run is `fleet _headless` in the run's window, as for a headless reviewer, at the `workspace-write` level against `permission_ceiling`. The prompt tells the worker that nobody can answer it and to reply with its complete report as its final message, which the runner saves as `reports/<id>.md` (a missing `Status:` line becomes a `blocked` report). A prompt written for the other transport is refused at launch, as for reviewers.
- **No typing.** `fleet send` saves the message in the worker's inbox for its next launch (a one-shot run reads no input). `fleet stop` signals the runner (SIGINT to its recorded pid, checked by start time) instead of typing keys; only when that pid cannot be confirmed does it press Ctrl-C in the window. `wait --gate` runs the checks on the hand-back but sends no round to a headless worker: the lead gets the result and relaunches it with the failures in its inbox, or repairs.
- **Wait.** A headless worker never shows as `STALLED`; its report wakes `REPORT`, and an exit without one `EXITED`.
- **Limits.** It cannot be resumed (`--resume`) or continued warm: `fleet plan` refuses an `after` on an adapter whose implementation workers run headless, and `launch --after` refuses it too. A plan-first ticket's plan must be written and approved on a TUI worker first. A `blocked` report ends the run, so the lead's answer reaches it only on relaunch. "Every other request is denied" has the same holes as for a headless reviewer: allow rules in the owner's own Claude settings (or a mod or `PermissionRequest` hook) still approve what they match, and `scope_permissions` deliberately allows the ticket's planned check commands. Codex's own `config.toml` still applies (for example `sandbox_workspace_write.network_access`), Codex has no hook guard (its scope is checked afterwards), and in a run without worktrees its sandbox can write the run directory. Checked against the fake CLIs in the tests; check `fleet doctor <adapter>` and one live run on your own CLIs before relying on it.

## Keeping models current

A tier with `follow = "cli"` runs the model the CLI itself is set to on this machine, so it keeps up with your CLI without an edit. Fleet reads two files in the CLI's account directory, in this order, and runs the tier's own `model` when neither names one:

1. `model_config`: the CLI's config file, and its `model` key (what the CLI's own model picker saved).
2. `model_catalog`: the CLI's cached model catalog, and the first model it lists (by its `priority`) that is neither hidden nor being retired. It is read only when the config file names no model.

Only these user-level files are read. A project's own `.claude/settings.json`, a managed policy, `ANTHROPIC_MODEL` and a Codex profile are not, so where one of those changes your CLI's model, pin the tier. A `model` value that is not a plain model ID (it has a space, or starts with `-`) is not used, and the tier runs its own model.

The followed model is whatever your CLI is set to, with no floor: Claude Code set to `sonnet` or `haiku` runs heavy tickets and their reviews on it, and Claude Code set to `fable` runs them on Fable. With `agents=<provider>:<model>` routing, the listed model still overrides the tier.

| Provider | Tiers that follow | Read from | Without either |
| --- | --- | --- | --- |
| Claude | `heavy`, `review` | `~/.claude/settings.json` (`model`) | `opus` |
| Codex | `heavy`, `standard`, `review` | `~/.codex/config.toml` (`model`), then `~/.codex/models_cache.json` | `gpt-6.3-astra` |
| Cursor, Antigravity, OpenCode | none | | their shipped tier models |

The other tiers stay as written: Claude's `standard` and `light` use the `sonnet` alias, which Claude Code itself points at the newest Sonnet, and Codex's `light` stays on its small model. A second account (`extends`) reads its own directory. `fleet doctor` names the tiers that follow, the model and the file (`tiers heavy, review follow the CLI's model (fable, from its settings.json)`), and checks that model like any other tier model. A plan still records the exact model each ticket was planned with, and every command reads the files again, so a model you change in the CLI applies to tickets planned after that.

To pin a tier, set its `model` in your config: that turns the shipped follow off for that tier. Add `follow = "cli"` beside it to keep following with your own fallback. To follow on another adapter, give it `model_config` (and `default_home`) and set `follow = "cli"` on a tier. Use it only where the CLI's file holds an ID its `--model` flag takes: Antigravity's settings hold a display name and Cursor's hold an ID in another form, so those two stay as written.

```toml
[providers.codex.tiers.heavy]
model = "gpt-6.2-sol"        # pinned: no longer follows ~/.codex/config.toml
```

For the tiers that do not follow: when a provider ships new models, `fleet models <provider> [filter]` lists what the account offers, then override the tier in the user config (with `family` for a mixed adapter) and run `fleet doctor`. No Fleet release is needed. Shipped defaults are refreshed in releases and noted in the changelog.

## Allowed models

`models_allow` is the owner's list of models the lead may choose, either a list (`["opus", "sonnet"]`) or a table of model ID = family. With a live list (Codex, Cursor, Antigravity, OpenCode) it narrows that list; without one (Claude) it is the list. Tier models always count as allowed, so overriding a tier needs no list edit; the list governs per-ticket pins and review models. `fleet plan` and review launches refuse models outside it, and its families feed cross-family review. With no list, plan, steer and review launches refuse a model the account's live list does not offer; tier models are left to doctor, parameterized IDs (`model[key=value,…]`) pass unchecked, and a listing that fails or times out only warns (once per command). Doctor fails when a tier model is outside it and warns when an allowed model is no longer offered. A user's `models_allow` replaces the shipped one; an adapter that `extends` another inherits it. `fleet models <provider> --all` shows the account's full list.

| Provider | Shipped `models_allow` |
| --- | --- |
| Claude | Aliases `opus`, `sonnet`, `fable` and full IDs `claude-opus-5-6`, `claude-sonnet-5-6`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-fable-5-2`, `claude-fable-5-1`, `claude-haiku-5-5` (the CLI cannot list models, so only a launch proves your plan offers one) |
| Cursor, OpenCode | None: every model the account lists, with families from `family_prefixes` |
| Codex, Antigravity | None: the live list is used as is |

`model_families` (model ID = family) names the family of models in a mixed adapter without narrowing what the lead may choose.

`family_prefixes` (model ID prefix = family) labels models by name, so a model the CLI adds later gets a family without a config edit. The longest matching prefix wins; an exact `model_families` or `models_allow` entry, or a tier that runs the model with its own `family`, beats it. Cursor ships prefixes for every vendor it lists (`claude-` = Anthropic, `gpt-` = OpenAI, `gemini-` = Google, `grok-` = xAI, and so on); on the account it was checked with, only `auto` was left without one. Antigravity ships `gemini-`, `claude-` and `gpt-oss-`, so its Claude and GPT-OSS models count as Anthropic and OpenAI. OpenCode ships one per lab that serves its own models (`openrouter/anthropic/`, `huggingface/Qwen/`, …). Resellers and fine-tune houses (`openrouter/nvidia/`, `openrouter/perplexity/`, `openrouter/bytedance/`, most of `opencode/`) have none, because their models are built on other labs' models; pass an accurate `--family` or add an exact entry for one of those.

`efforts` lists the effort levels a CLI accepts when it cannot report them per model. Claude ships `low, medium, high, xhigh, max` from `claude --help`; that is CLI-wide, so whether a given model accepts a level is only proven at launch. Tier efforts, plans and review launches outside the list are refused. Antigravity ships `low, medium, high, xhigh, max` from `agy --help` (1.6.0). Codex reports efforts per model in its catalog. For example, the account checked on 2026-12-15 offered `persistent` on `gpt-6.3-astra`. Check `fleet models codex` before selecting an effort. Cursor encodes effort in the model ID; OpenCode's interactive TUI has no effort flag, so its tiers carry none.

Codex's list comes from `codex debug models`, a debug command that refreshes its catalog over the network and may change between Codex versions. If it fails, doctor reports "model list failed" without failing. When the catalog marks a tier model for retirement, doctor warns (`RETIRING: gpt-5.5 retires 2026-10-14, switch to gpt-5.6-sol`) without failing, and `fleet models codex` shows the date and replacement.

## Claude Code

The default `claude` adapter passes `--permission-mode acceptEdits` for workers (see [permission profiles](#permission-profiles)) and keeps interactive permission controls for everything that mode still asks about, plus Fleet's [hooks](#claude-hooks): each worker's edits are kept to its own files, and a permission prompt or an idle worker wakes the lead as `PERMISSION` or `IDLE`. Its reviewers and investigators launch with `--permission-mode manual`; with hooks their report write is allowed and every other edit is refused by the guard or, if the guard cannot run, asks; with hooks off they ask before writing even their report ([profiles](#permission-profiles)), unless the owner sets `review_transport = "headless"`, which runs them as `claude -p` with those prompts denied ([headless reviewers](#headless-reviewers)). `opus`, `sonnet` and `fable` are aliases for the newest model of each line; pin a full ID such as `claude-opus-5-5` when the plan must record an exact version. The `heavy` and `review` tiers run the model your own Claude Code is set to ([keeping models current](#keeping-models-current)). Effort support depends on the installed CLI and model. Do not respond to a permission denial by switching account or bypassing the host's controls.

`claude-co` is a disabled example of a second account using `CLAUDE_CONFIG_DIR=~/.claude-co`. Turn it on with `fleet provider enable claude-co` only after the owner has signed that account in. It must receive a self-contained prompt; do not assume the same plugins exist under both configurations. Both accounts use Anthropic-family models, so switching between them does not satisfy cross-family review.

Claude workers start with `--name 'fleet <run>/<id>'` (the adapter's `session_name` fragment), so Claude Code's own session views, `claude agents` and the `/resume` picker, say which ticket each session runs. Checked on Claude Code 2.1.333: a session started in a detached tmux window with `--name` and `--session-id` is listed by `claude agents --json` under that name. Set `session_name = ""` under `[providers.claude]` to leave workers unnamed. Codex has no flag that names a session at launch (`codex --help`, 0.172.0), so its workers stay unnamed.

Claude workers start with `--session-id` set to a UUID Fleet records, so `fleet launch --resume` can continue the same conversation with `--resume` after a usage limit resets. A session stays with the account that ran it. Other adapters can opt in through the `session` and `resume` fields in `providers.toml`.

A [warm worker](commands.md#warm-workers) (`fleet launch --after <id>`) uses the same fragment on the earlier writer's session. The line is `claude --resume <its session> --model <m> --effort <e> --settings <new ticket's settings> <continuation line>`, and the continuation line names the new ticket's prompt, inbox and report. `claude-co` works the same way inside its own account. Claude keeps a session's log under the folder it ran in, so Fleet allows this only in a shared run.

## Claude hooks

The `claude` adapter (and `claude-co`, which `extends` it) sets `signals = "claude-settings"` (before release 7, `hooks = "claude-settings"`, which still works; see [turn signals](#turn-signals)). Each launch, `--resume` included, then writes `.fleet/runs/<run>/settings/<id>.json` and passes `--settings <path>` through the launch line's `{settings}` slot. Claude layers that file above the account's and the project's own settings and merges lists, so its hooks and rules add to the owner's ([settings precedence](https://code.claude.com/docs/en/settings#settings-precedence)). It holds:

- **A `PreToolUse` guard** on `Edit|Write|MultiEdit|NotebookEdit`, Claude's file-editing tools. It resolves the path the tool names (`tool_input.file_path`, or `notebook_path`) with `..` and symlinks followed, a relative one against Claude's `cwd`, and allows only the ticket's own files and the worker's own report. Reviewers and investigators may write only their report. Anything else exits 2, which blocks the call, and Claude reads the reason: the file is outside the ticket's scope, so write `Status: blocked` naming it and wait for the lead. A write through a symlink, even one inside the repo, is refused. `fleet grant` updates a running worker's guard before the worker hears of the grant.
- **`Notification` and `Stop` hooks** that append events to `.fleet/runs/<run>/events/<id>.jsonl`: `permission-prompt` (Claude's `permission_prompt` notification, with its message), `idle` (`idle_prompt`, about a minute after a turn with nothing typed since) and `turn-ended` (each `Stop`, with Claude's last message). Refused edits are logged as `denied`, and a hook that could not decide as `hook-error`.
- **`"disableAllHooks": false`**, so an owner's own `disableAllHooks` does not switch the guard off. It turns the owner's other hooks back on for that worker too. Managed settings still win over it.

`fleet wait` reads the events file without the lock, as it reads everything else, and wakes the lead once per event: `PERMISSION <id>: <message>; the owner answers it in the worker's pane (fleet agents); the lead never does`, and `IDLE <id>` when an idle worker has not handed back (quoting its last words, marked as data). A turn that ends never wakes the lead on its own, since a hand-back already does. No keystrokes are ever sent for these events. A screen already reported this way does not also wake as `STALLED`. Codex workers wake `IDLE` through its `notify` program ([turn signals](#turn-signals)). Other adapters and runs launched before hooks keep the screen-hash `STALLED`, whose line now names a likely approval prompt.

The hooks run `fleet _hook <kind> <scope file> <events file> <token>` (shell form, a 10-second `timeout`). It reads only the small scope file written at launch, `settings/<id>.scope.json`, never `run.json` or the run's lock, and it fails safe. Malformed input, a missing scope file or any other error exits 0, so the action goes ahead and the reason is logged. A hook that times out or crashes is a non-blocking error to Claude, since Fleet sets no `onFailure`. A broken hook never stops a worker. It also never widens one: the settings change no permission mode, so an edit the guard did not refuse meets Claude's own rules and mode as it would without hooks. The scope check (#10) still refuses acceptance of any stray change.

**Allow rules.** The settings file allows, without asking, only paths the guard would let through. A reviewer or investigator gets one rule, for its report: `Edit(//<absolute path>)`, which covers every built-in editing tool. The `//` anchors the rule at the filesystem root, and gitignore's pattern characters (`\ * ? [ ]`) and trailing spaces are escaped, so it matches that file only. A rule Claude cannot read approves nothing, and the edit then asks.

**`scope_permissions`** (under `[defaults]`, off by default) is the owner's opt-in. With it on, a Claude worker keeps the profile mode `acceptEdits`, and its settings file gets allow rules for exactly its own files and report, its own [`fleet note`](commands.md#note) command (`Bash(fleet note <run> <id> *)`, a prefix rule, since the note text varies; in manual mode Claude still asks before a command it can't fully analyze, such as one with `$(…)` in the text, whatever the allow rule says ([security](https://code.claude.com/docs/en/security), "Command injection detection"), and in other modes the account's own mode decides), and its planned check commands (`Bash(<command>)`, an exact match). A planned command containing `*` gets no rule, because it would match as a wildcard, and so do multi-line ones; a compound command may still ask for its parts. `fleet grant` adds the new file's rule to a running worker's settings; Claude may read that file only at start, so the worker can still be asked about the granted file until it is relaunched. With it off, workers stay on `acceptEdits` and get no rules. Either way, it allows no file and no command line beyond these. A check command's allow rule is wider than its text, though: a planned check such as `pytest tests/test_x.py` or `npm test` runs code the worker wrote (its tests, a `conftest.py`, a package script), so allowing the check lets the worker run, unasked, whatever code it puts in its own files. That is part of the owner's opt-in; leave `scope_permissions` off when a worker's code should not run until the lead has read it.

A Claude worker's mode is `--permission-mode acceptEdits` (a reviewer's is pinned to manual). It is the narrowest mode that still lets the worker edit without the owner at the pane: `manual` and `default` ask first, and `auto` and `bypassPermissions` are broader than the workspace-write ceiling. On its own, that mode also approves `mkdir`, `touch`, `rm`, `rmdir`, `mv`, `cp` and `sed` in the working directory, through Bash, where the guard does not look. Fleet's worker settings therefore add ask rules for `rm`, `rmdir`, `mv`, `cp` and `sed`, so a worker stops at a prompt for the owner before it deletes, moves, copies over or rewrites a file that way. An account `permissions.defaultMode` no longer chooses the worker's mode, because the flag is explicit. Doctor does not read `settings.json`, so a managed policy that overrides the flag is still unchecked. Those rules hold because ask is checked before the mode. What is left unprompted under acceptEdits is `mkdir`, `touch` and a redirect into the working directory. In shared isolation a redirect can overwrite an uncommitted owner edit, including a gitignored file; with `--isolation worktree` ([worktree isolation](commands.md#worktree-isolation)) the worker's working directory is its own worktree, so those unprompted writes land there and the checkout changes only at `accept`. `bash -c`, absolute paths such as `/bin/rm`, and `tee` are missed by the ask rules, but they still prompt unless the owner allowed them, because acceptEdits auto-approves file edits and its filesystem commands (`mkdir`, `touch`, `rm`, `rmdir`, `mv`, `cp`, `sed`); read-only commands run without a prompt in every mode, and other commands prompt. Edit deny rules block edits, redirects, `sed` and `tee` into the denied run paths. A script that opens files itself (`python -c`) is not covered, and Codex workers get no deny rules (their sandbox can write the run directory). A worker can still create a new file at the run directory's root (nothing reads one), and `events/*` is not in the control record, because Codex runs `fleet _notify` with a rebuilt environment that lacks the cache home. Fleet escapes the gitignore pattern characters (`\ * ? [ ]`) in a rule's path but not parentheses, which Claude's rules match as spelled; that is unconfirmed against a real path holding `(`. The edit hook does not see shell commands, and Fleet does not parse shell text to guard redirects. The scope check misses gitignored files, `scope_ignore` paths, and `.fleet/runs/`. The hooks narrow the built-in tools only. A Bash command the owner approves, a script it runs, or an organisation policy that blocks non-managed hooks (`allowManagedHooksOnly`) is outside them, which is why the scope check stays.

Turn the hooks off with `signals = ""` (or the older `hooks = ""`) under `[providers.claude]`, or with a `launch` override without `{settings}`. Reviewers then ask before writing their report, and `wait` falls back to `STALLED`. A worker then gets no settings file either, so it loses the ask and deny rules above and runs on `acceptEdits` alone. Headless reviewers never get hooks; their own line denies every write.

### What was checked

Checked on 2026-11-05 against the docs and the installed CLI; no real Claude worker was launched with the hooks.

| What | Where it was checked | Result used |
| --- | --- | --- |
| Settings shape: `hooks.<Event>` is a list of `{matcher, hooks: [{type: "command", command, timeout}]}` | [hooks](https://code.claude.com/docs/en/hooks), "Hook handler fields" | As shipped. A command without `args` runs through `sh -c` (shell form), so paths are quoted |
| Matchers: letters, digits, `_`, `-`, spaces, `,` and `\|` only means an exact name or a list of them | hooks, matcher table | `Edit\|Write\|MultiEdit\|NotebookEdit` and `permission_prompt\|idle_prompt` are exact lists; `Stop` takes no matcher |
| File-editing tools and their path fields: `Write`/`Edit` `file_path` (always absolute), `NotebookEdit` `notebook_path`, `MultiEdit` legacy | hooks "PreToolUse input"; [permissions](https://code.claude.com/docs/en/permissions); [tools reference](https://code.claude.com/docs/en/tools-reference) | All four matched; a relative path is resolved anyway |
| PreToolUse stdin: `session_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`, `tool_name`, `tool_input`, `tool_use_id` | hooks, "Common input fields" | The tests feed this exact JSON |
| Exit codes: 0 goes ahead; 2 blocks a PreToolUse call and Claude gets stderr; any other code, a timeout or a failed start is non-blocking unless `onFailure: "block"`; a hook exit 2 blocks even when an allow rule matches | hooks "Exit code output", "Block the action when a hook fails"; permissions "Extend permissions with hooks" | Deny is exit 2 with a message; everything else exits 0; no `onFailure` |
| Notification stdin `message`, `title`, `notification_type`; types `permission_prompt` (about 6 s after the prompt shows, with nothing typed) and `idle_prompt` (about 60 s after a turn) | hooks, "Notification" | Two events, no decision (Notification cannot block) |
| Stop stdin `stop_hook_active`, `last_assistant_message`, `background_tasks`, `session_crons`; exit 2 would keep the turn going | hooks, "Stop" | Always exit 0; the last message is logged |
| `timeout` in seconds, default 600 for a command hook | hooks, "Common fields" | 10 |
| `--settings` sits above user, project and local settings and below managed; list keys such as `permissions.allow` merge; `disableAllHooks` follows that precedence | [settings](https://code.claude.com/docs/en/settings); hooks "Disable or remove hooks" | As above |
| Rule syntax `Bash(cmd)` exact, `Bash(cmd *)` prefix with the bare command; rules are checked deny, then ask, then allow; compound commands need each part allowed | permissions, "Permission rule syntax", "Compound commands" | `Bash` allow rules as above |
| `Edit(path)` rules cover every built-in editing tool (`Write(path)` rules never match); paths are gitignore patterns, `//path` absolute; a written rule is not escaped for you; an allow rule with an unusable pattern approves nothing | permissions, "Read and Edit" | `Edit(//…)` allow rules, escaped |
| `acceptEdits` auto-approves edits and `mkdir`, `touch`, `rm`, `rmdir`, `mv`, `cp`, `sed` in the working directory | [permission modes](https://code.claude.com/docs/en/permission-modes), "acceptEdits" | Set on the worker profile (`--permission-mode acceptEdits`), with ask rules for `rm`, `rmdir`, `mv`, `cp` and `sed` in the worker's settings. Review and headless stay `manual`. `auto` and `bypassPermissions` are not passed |
| `--settings <file-or-json>`, `--permission-mode` choices | `claude --help`, 2.1.318 | As above |

**Checked live on 2.1.334 (2026-12-02):** an `Edit(//…)` allow rule from a `--settings` file approves a `Write` to that path in manual mode without a prompt. In `fleet smoke`, a TUI reviewer in manual mode wrote its new report file and handed back with nobody at the pane. `tests/test_claude_hooks.py` runs the hooks with the documented JSON, and the strict fake runs a settings file's `PreToolUse` and `Stop` hooks around its own writes. Those tests prove Fleet's half, not Claude's.

## Turn signals

An adapter's `signals` field names how its workers tell `fleet wait` about their turns:

| `signals` | Adapter | Launch slot | What wakes the lead |
| --- | --- | --- | --- |
| `claude-settings` | `claude`, `claude-co` | `{settings}`: `--settings <file>` | `PERMISSION` and `IDLE` from its [hooks](#claude-hooks), plus the scope guard |
| `codex-notify` | `codex` | `{signals}`: `-c notify=[…]` | `IDLE` when a turn ends without a hand-back |
| none | every other adapter | none | the screen hash: `STALLED` |

`hooks` is the older name. It still takes `claude-settings` or `""`, so old configs load and behave as before. An empty value in either field turns signals off, so an owner's `hooks = ""` still does. Otherwise `signals` wins. A launch line without the slot runs as written, with no signals. Headless reviewers never get them. Runs launched before this release have no `signals` record, so `wait` keeps watching their screens. Screen hashing also stays on for adapters with signals, for the prompts their signals do not report.

**Codex.** Each launch passes one more config override in the `{signals}` slot:

```
-c 'notify=["/usr/bin/python3", "/path/to/fleet", "_notify", "/repo/.fleet/runs/<run>/events/<id>.jsonl", "<token>", "/home/me/.codex"]'
```

The value is a TOML array of strings: Fleet escapes quotes, backslashes and control characters in each path, and quotes the whole `notify=[…]` as one shell word, so paths with spaces or quotes stay intact. A path that is not valid UTF-8 has no TOML form; that worker then launches without signals, with a warning. The last path is the worker's Codex home (the adapter's `CODEX_HOME`, else its `default_home`), since the launch line clears an inherited `CODEX_HOME`. After each turn Codex runs the program with the notification JSON as one more argument: `fleet _notify <events file> <token> <codex home> <JSON>` (a worker launched before the home was passed omits it). For `"type": "agent-turn-complete"` it appends `turn-ended` to the worker's events file, the same file Claude's hooks write, with `last-assistant-message` (first 500 characters), the `turn-id` and `thread-id`, and the thread's `rollout` when the home holds one, which [`fleet cost`](commands.md#cost) reads the worker's tokens from. Codex also runs side threads of its own, such as the one that titles the session: their turns complete too, but they have no rollout. A turn whose thread has no rollout in the home's `sessions/` folder, while some rollout there was written in the last 15 minutes (as the worker's own is while it works), or whose last message is only `{"title": …}`, logs `side-turn` instead, which `wait` ignores; any turn it cannot place that way still logs `turn-ended`, so a stuck worker still wakes `IDLE`. Other types are ignored. It reads no config, run state or lock. Bad arguments or JSON are logged as `notify-error`, and it always exits 0. Codex does not wait for it, and sends its output nowhere.

`wait` reads the event as it reads Claude's. A turn that ended without a hand-back wakes `IDLE <id>: Codex ended its turn with "<last words>" and has not handed back`, once per pass. A turn that ends after the worker hands back is quiet, since the report already woke the lead. No keystrokes are ever sent. Codex's notify has no event for an approval prompt, which waits inside a turn, so that still wakes as `STALLED`.

The override replaces the account's own `notify` for Fleet's workers, so a desktop notifier set there does not run for them. Set `signals = ""` under `[providers.codex]` to keep it; `wait` then watches the screen.

**Cursor.** No signals. Cursor documents agent hooks (`hooks.json` with `stop` and `afterFileEdit`, among others), but they were not checked against the current `cursor-agent`: Cursor's docs and forum were blocked from this session, the CLI is not installed here, and search results disagree on whether `cursor-agent` runs them. `signals = "cursor-hooks"` is refused at load, so nobody turns on a mechanism nobody has checked. To add it: read Cursor's hooks docs, confirm with a logging `stop` hook that `cursor-agent` runs it in the TUI, record the payload here, then add the method and a test.

`fleet doctor` names each adapter's mechanism (`signals codex-notify (-c notify): …`, `signals none: wait watches the screen (STALLED)`), and says when a slot is missing. It warns when the CLI's `--help` does not list the flag the slot passes (`--settings` for Claude, `-c` for Codex). Such a warning is about the launch itself, not only signals: a CLI that no longer takes the flag may refuse to start, and Codex's shipped launch line passes `-c` for its own settings too (`model_reasoning_effort`, `check_for_update_on_startup`), so the warning says so; check the launch line against that CLI version.

### What was checked: Codex and Cursor signals

Checked on 2026-11-05 in the source of `openai/codex` at `main` commit `0327a3e` (2026-11-05), and by web search for Cursor. Codex is not installed here, and developers.openai.com, cursor.com and forum.cursor.com were blocked from this session, so no `--help` or docs page was read and no real worker ran with signals.

| What | Where it was checked | Result used |
| --- | --- | --- |
| `notify` is a top-level config key, an optional array of strings (program and arguments) | `codex-rs/config/src/config_toml.rs` (`notify: Option<Vec<String>>`) | `-c notify=[…]` |
| `-c key=value` parses the value as TOML (`_x_ = <value>`), falling back to a plain string; the value is trimmed | `codex-rs/utils/cli/src/config_override.rs` (`parse_overrides`) | A valid TOML array, so it never falls back to a string |
| `notify` is denied in a project's `.codex/config.toml`, but taken from user, system and runtime (`-c`) layers | `codex-rs/config/src/loader/mod.rs` (`PROJECT_LOCAL_CONFIG_DENYLIST`) | Passed with `-c`, never written to the repo |
| The program gets the JSON as its last argument; stdin, stdout and stderr are null; it is spawned and not waited for; its environment is a captured snapshot with credentials scrubbed | `codex-rs/hooks/src/legacy_notify.rs`, `codex-rs/hooks/src/registry.rs` (`command_from_argv`) | Absolute paths to Python and Fleet; the JSON is the last argument |
| Payload: `type` `agent-turn-complete`, `thread-id`, `turn-id`, `cwd`, `client` (`codex-tui` in the TUI), `input-messages`, `last-assistant-message` (may be null) | `legacy_notify.rs`, `legacy_notify_json_matches_historical_wire_shape` test | `last-assistant-message`, `turn-id`, `thread-id`; the tests feed this JSON |
| It fires in the session's turn loop when a turn ends with no follow-up, after the `Stop` hooks, for any client; the TUI runs that loop in an embedded app server | `codex-rs/core/src/session/turn.rs` (`run_legacy_after_agent_hook`), `codex-rs/core/src/hook_runtime.rs`, `codex-rs/tui/src/lib.rs` (`start_app_server`) | It fires in the TUI. An approval prompt is not a turn end, so it gets no event |
| A TUI started with any `-c` override other than a few `features`/`tui` booleans does not reuse a shared app-server daemon | `codex-rs/tui/src/daemon_startup.rs` (`config_exclusion`), `startup_orchestration.rs` | The worker's own overrides, `notify` included, apply to its session |
| Codex also has lifecycle hooks (`Stop` and others), behind the `codex_hooks` feature and a hook-trust review at start | `codex-rs/core/src/session/mod.rs` (`Feature::CodexHooks`), `codex-rs/tui/src/startup_hooks_review.rs` | Not used: the review screen would stall a worker; `notify` is marked legacy in the source but still shipped |
| Cursor agent hooks (`stop`, `afterFileEdit`) and whether `cursor-agent` runs them | Web search only: cursor.com/docs/hooks and a Cursor forum thread, both unreachable here, disagree about the CLI | Not used; Cursor keeps the screen hash |

**Assumption, not checked live:** that a released `codex` binary runs `notify` in its TUI as `main` does. `notify` is marked legacy in the source; if a later Codex drops it, the override does nothing and `wait` falls back to `STALLED`. `tests/test_signals.py` feeds `fleet _notify` the documented JSON, and the strict fake parses the `-c notify` value as TOML and runs it after its turn, with paths that contain spaces and quotes. Those tests prove Fleet's half, not Codex's.

## Prompts Fleet never answers

Claude Code, Codex, Cursor and Antigravity take Enter at an approval prompt as its highlighted **Yes**, and ignore text typed into it. Until 0.1.0-preview.37, `fleet stop` typed its quit command and Enter into such a prompt, and `fleet send`, `grant`, `approve` and the gate loop typed their one-line pointer and Enter. Each one approved the worker's pending command for the owner. Checked live in tmux with a one-line `touch ~/probe` command (2026-11-17): Claude Code 2.1.326 (`--permission-mode default`, "Do you want to proceed?") and Codex 0.167.0 (`-s workspace-write -a on-request`, "Would you like to run the following command?") both ran it. Claude also stayed open, because its `/exit` reached the prompt and not the composer. Cursor (CLI 2026.11.19) and Antigravity (agy 1.6.2) did the same until 0.1.0-preview.44, checked the same way on 2026-12-22: both ran the command and stayed open.

Two adapter fields now stop that:

- **`quit` opens with `escape`.** At either prompt Esc is **No**, so `fleet stop` denies the pending command, then quits. At an idle prompt Esc changes nothing, and mid-turn it interrupts the turn, which a stop ends anyway. Both checked live: the command did not run, and Claude exited in 2.0 s and Codex in 2.3 s. Cursor and Antigravity also refused the command and quit.
- **`prompt_marks`** lists text that only an open prompt shows: Claude's permission prompt footer (`Esc to cancel`), and Codex's approval and menu footers (`Press enter to confirm or esc to cancel`, `enter select`), Cursor's (`Run this command?`, `(esc or n)`) and Antigravity's (`Run this command?`, `tab Amend`, and `enter Confirm` on its folder-trust menu). Before typing, `send`, `grant` and `approve` read the bottom of the worker's screen. While a mark shows there they refuse, save nothing and print the screen lines, so the lead can run the same command again once the owner has answered. The gate loop gives the lead the hand-back instead of sending the failure back. Marks stay ASCII because tmux can mangle other characters outside a UTF-8 locale.

Limits: a prompt that opens in the second between the screen read and the Enter is not caught. Only Claude's Bash permission prompt, Codex's command approval and rate-limit menu, Cursor's and Antigravity's command approvals and Antigravity's folder-trust menu were seen live; other prompts with the same footer are covered, and differently worded ones are not. OpenCode was not checked and keeps its quit sequence without `escape` and without marks; an owner can add both once its prompts are known. Owner `quit` overrides in the user config replace the shipped list, so copy the `escape` too.

## Extra subscriptions

A value in an adapter's `env` that is `~` or starts with `~/` is expanded to your home directory. Nothing else in it is: no variables, and no `~` further in.

An adapter's `account_env` names the CLI's account-directory variable (`CLAUDE_CONFIG_DIR` for Claude Code, `CODEX_HOME` for Codex). Fleet clears that variable for the launch and the login check unless the adapter's own `env` sets it, so no adapter silently uses the account the lead runs under. An extra account is an adapter that `extends` another and sets `env`:

```toml
[providers.claude-co]
extends = "claude"          # copies every field except `enabled`
enabled = true
env = { CLAUDE_CONFIG_DIR = "~/.claude-co" }
plugins = false
max = 1
```

`fleet account add <name> --from <adapter> --dir <path> [--max N] [--disabled]` appends such a block to the user config without touching existing lines. It never signs in: the owner signs the account in, then runs `fleet doctor <name>`. Doctor fails when two providers report the same signed-in email (Claude Code prints one; Codex does not, so Codex accounts are distinguished only by directory). Cursor has no `account_env`, so a second Cursor account is not supported. If your primary Claude account uses a custom `CLAUDE_CONFIG_DIR`, set it in `[providers.claude] env` because Fleet no longer inherits it.

## Codex

Both of the example adapter's [profiles](#permission-profiles) use `workspace-write` with `on-request` approval. Effective network and filesystem permissions still come from the host configuration; neither the adapter nor the preamble guarantees OS isolation. Fleet's worker contract prohibits network calls and package installation regardless of those capabilities. Request owner help for a necessary permission instead of weakening the sandbox.

A Codex worker that needs an approval waits in its pane until the owner answers, because the lead never accepts a prompt for them. Fleet never types into that prompt either: see [prompts Fleet never answers](#prompts-fleet-never-answers). Codex 0.159+ can route those prompts to its own reviewer instead: `approvals_reviewer = "auto_review"` (`--approve-for-me` on the command line). It reviews sandbox escalations against the policy and does not widen what the sandbox allows. It is the owner's choice, made once in the user config rather than per run, and it is not a way past a decision the owner owes:

```toml
[providers.codex]
launch = "{bin} -m {model} -c model_reasoning_effort={effort} -c check_for_update_on_startup=false -c notice.hide_rate_limit_model_nudge=true -c approvals_reviewer=auto_review {signals} {profile} {prompt}"
```

An older copy of this line that spells out `-s workspace-write -a on-request` instead of `{profile}` still works; both roles then run it as written. A copy without `{signals}` also works, without Codex's [turn signals](#turn-signals): `wait` then watches its screen, as before.

This is approval routing inside Codex. It is unrelated to Fleet's cross-family review of a ticket's diff, which `review=` controls.

Keep `-c notice.hide_rate_limit_model_nudge=true` in any launch line of your own. Near a usage limit, Codex ends each turn on an "Approaching rate limits" menu that offers a cheaper model, with the switch highlighted. Anything Fleet types while that menu is open goes nowhere, and its Enter picks the switch. `fleet stop`'s `/quit` then fails to stop the worker (`stop-failed`), and a `fleet send` reply is lost while the worker's remaining turns run on the cheaper model. Checked on Codex 0.167.0 in tmux. The menu appeared after a one-line turn at 8% of the weekly limit. With the flag, it never opened and `/quit` exited in about a second. The choice applies only to that session; `~/.codex/config.toml` was not changed. An unknown `notice` key only adds a startup warning, so an older Codex still starts.

Codex workers have no `session` or `resume`, so `launch --resume` and [warm workers](commands.md#warm-workers) (`launch --after`) refuse them. Codex can resume a session by its ID (`codex resume <SESSION_ID> [PROMPT]`), but it picks that ID itself: no public flag names a new session at launch, so Fleet cannot record one. Checked in the source of `openai/codex` at `main` commit `49f0c60` (2026-11-05): `codex-rs/cli/src/main.rs` (`ResumeCommand`) and `codex-rs/tui/src/cli.rs` (`resume_session_id` is internal and set only by `codex resume`). Codex is not installed here and its docs site was blocked from this session, so neither `codex --help` nor the docs were read.

Use model IDs and effort levels supported by the authenticated account. The `heavy`, `standard` and `review` tiers run the model your own Codex is set to ([keeping models current](#keeping-models-current)); the shipped OpenAI IDs are what they run when Codex's files name none. Model changes must be reflected in the plan and recorded worker metadata; do not silently switch a running worker's model in its UI and leave routing records stale.

## Cursor

The default launches `cursor-agent` with the chosen model and repository trust, retaining interactive permission handling; it does not use `--force`. `--trust` is in the shipped launch line, so Cursor is trusted with or without `auto_trust`; the interactive TUI honoured it on 2026.11.19 (no trust question in a new folder). A trusted workspace is not permission for an arbitrary command. Inspect trust or command prompts as part of launch verification.

Cursor can serve several families. The example tiers identify xAI (`grok-…`), Moonshot (`kimi-…`) and Meta (`muse-…`) separately. The lead may choose any model `cursor-agent --list-models` offers (`fleet models cursor gemini` filters them); `family_prefixes` names each one's family. Parameterized IDs must remain a single argument. A model whose name hides its base model needs an exact family entry, especially for cross-family review. A different CLI name alone is not evidence of a different family.

Check which program `cursor-agent` is: on one Mac (2026-12-22) it was a link to Grok's CLI 2.0.15, with Cursor's own build still under `~/.local/share/cursor-agent/versions/`. `cursor-agent --version` then prints `grok …`, and its list has plain IDs (`grok-4.7`) with effort in a separate flag, so doctor reports the shipped tiers (`grok-4.7-high`) as `NOT OFFERED`. Point `bin`, `models` and `login` at Cursor's own binary; the shipped launch line was not written for Grok's.

Fleet cannot see Cursor's own approval setting. With `"approvalMode": "unrestricted"` (Run Everything) in `~/.cursor/cli-config.json`, a worker runs every command unasked, which is `full-access`, not the profile's `workspace-write`. To keep that setting for yourself and not for workers, give the adapter its own settings folder, `env = { CURSOR_CONFIG_DIR = "~/.cursor-fleet" }`, with a `cli-config.json` there that sets `"approvalMode": "allowlist"`.

Cursor has no [turn signals](#turn-signals): its hooks were not checked against the current `cursor-agent`, so `wait` watches a Cursor worker's screen and wakes `STALLED`.

## Antigravity

`agy` ships disabled. To use it, install and sign in to `agy`, run `fleet provider enable agy`, then `fleet doctor agy`. It was checked live with agy 1.3.0: launch with an interactive first prompt (`-i`), follow-up input, `/exit` back to the shell, `doctor` and `fleet models agy`. `/exit` is the verified quit sequence. Its models were refreshed from `agy models` on 1.6.0 (2026-12-22), which lists Gemini Helium and Gemini 4 Hydrogen at four thinking levels each: heavy, standard and review use `gemini-helium-high`, light uses `gemini-helium-medium`. Both answered a print-mode call on 1.6.0, and Helium (High) wrote and reviewed a smoke ticket on 1.6.2. If `fleet doctor agy` says a Helium tier is `NOT OFFERED`, update `agy`, or pin the tiers to the `gemini-4-hydrogen-…` IDs.

- It runs in `accept-edits` mode: file edits are approved automatically, shell commands still ask. A worker's checks (even `git status`) wait at a prompt until someone answers it in the pane, so watch `fleet peek` after launch. The owner can let chosen commands run unasked in Fleet's sessions only: put `{"permissions": {"allow": ["command(ls)", "command(git status)"]}}` in a file and add `--settings <file>` to both profiles' `args` (agy 1.6.2 takes it for one session and does not save it).
- On first use in a folder it asks whether to trust it. With `auto_trust` on, launch adds the repo to its trusted workspaces first ([Folder trust](#folder-trust)); otherwise the owner answers, once per checkout.
- The model ID names a thinking level (`gemini-helium-medium`) and `--effort` sets reasoning effort; tiers set both.
- Its account also offers Claude and GPT-OSS models. `family_prefixes` labels them by name (`gemini-` as Google, `claude-` as Anthropic, `gpt-oss-` as OpenAI), so an Antigravity Claude model cannot review a Claude writer, and a model agy adds later under those names needs no config edit.
- It cannot name a session at launch (only resume one with `--conversation`), so `fleet launch --resume` does not apply.

## OpenCode

`opencode` ships disabled; turn it on with `fleet provider enable opencode`, then run `fleet doctor opencode`. It was checked live with opencode 1.18.34: launch through the TUI's `--prompt` (submitted at once, the session stays interactive), follow-up input, `/exit` back to the shell, `doctor`, `fleet models opencode`, and a Fleet launch that ended in an in-scope change and a complete report.

- Model IDs are `provider/model`. The shipped tiers and login check assume OpenRouter (`opencode auth login`). `opencode models` lists only providers with credentials, so `login = "opencode models openrouter"` with `login_ok = "openrouter/"` is a real sign-in check; point both at the provider you use.
- It serves many families, so the adapter is `mixed`: every tier carries its family, and `family_prefixes` names the rest by vendor path. Every model `opencode models` lists may be chosen. The shipped tiers use Zhipu, Alibaba and DeepSeek models, which gives cross-family review options outside Anthropic, OpenAI and Google.
- Effort: the TUI takes no `--variant` (only `opencode run` does), so tiers carry no effort.
- Permissions: OpenCode's default build agent allows every tool without asking, except paths outside the workspace and repeated identical calls (`opencode debug agent build` shows the resolved rules). Fleet's worker contract is the only limit unless your `opencode.json` sets `permission`; tighten it there, not in the adapter. So both its [profiles](#permission-profiles) are `full-access`, and with the default `permission_ceiling` launch refuses OpenCode and `fleet doctor opencode` fails. The owner chooses one: set `permission` in `opencode.json` (edits allowed, `bash` and `webfetch` set to `ask`) and then `level = "workspace-write"` on its profiles, or raise `permission_ceiling` to `full-access`. Fleet ships no narrower profile because it cannot see `opencode.json` from the launch line, and no read-only agent for reviewers was checked against a real OpenCode.
- Its sessions get IDs OpenCode picks, so `fleet launch --resume` does not apply.

## Placeholder adapters

`grok` and `muse` are placeholders, not supported providers. No Grok or Muse CLI has been checked, so their binary name (`grok`, `muse`), launch flags and `/quit` are guesses, and they have no sign-in check, model list or tiers. They ship with `placeholder = true`:

- `fleet doctor` reports an enabled placeholder as `PLACEHOLDER` and fails.
- `fleet provider enable`, `fleet plan`, `fleet launch` and `fleet steer provider` refuse it.

**Grok and Muse models work today through Cursor.** The `cursor` adapter (off by default: `fleet provider enable cursor`) offers `grok-4.7-high`, `grok-4.7-high-fast` and `muse-spark-1.3-max`. Its heavy and light tiers use Grok, and its review tier uses Muse. `fleet models cursor grok` and `fleet models cursor muse` list what your account offers. Use `agents=cursor:muse-spark-1.3-max` to pin one.

To turn a placeholder into a working adapter, the owner fills it in under `[providers.grok]` (or `muse`) in the user config:

1. Confirm that the installed binary is the intended product, and set `bin`.
2. Set `launch` from the CLI's help: `{bin}`, `{model}`, `{effort}` if it has an effort flag, and `{prompt}` as an interactive first prompt that leaves the session open.
3. Set `quit` to the key sequence that returns to the shell, checked in a real pane.
4. Set `login` and `login_ok` to a command that spends no model call and prints a known string only when signed in.
5. Set `models` if the CLI can list models; otherwise set `models_allow`.
6. Add `tiers.heavy`, `tiers.standard`, `tiers.light` and `tiers.review` with models the account offers, plus `efforts` if the CLI takes one and `family` (on each tier for a mixed adapter).
7. Put a `{profile}` slot in `launch` and set `profiles.worker` and `profiles.review`, each with its permission flags in `args` and an honest `level` ([permission profiles](#permission-profiles)). Without them it counts as `workspace-write`.
8. Set `placeholder = false`, then run `fleet provider enable <name>` and `fleet doctor <name>`.

Then test it as below before routing real work to it.

For every new adapter, test a harmless local ticket, multiple waves, a required review at capacity, process exit confirmation and recovery. Keep unavailable adapters out of auto routing. Login expiry needs the owner. On quota exhaustion the lead may resume after the reset or steer within the run's routing ([steering](advanced.md#steering)); otherwise it needs the owner. Neither is a reason to ignore the worker contract.

## Config keys

`skill/providers.toml` and the owner's `~/.config/agent-fleet/config.toml` take only the keys below. An unknown key prints a warning on stderr naming the file, the section and the key, with the closest known key when one is near (`[providers.codex.tiers.standard]: unknown key "modle" (did you mean "model"?)`), and the command still runs. **The next version refuses unknown keys**, so fix a warning when you see it.

| Section | Keys |
| --- | --- |
| Top level | `defaults`, `providers`, `lead_context` |
| `[defaults]` | `workspace`, `routing`, `prefer`, `max_parallel`, `review`, `review_rounds`, `gate`, `gate_rounds`, `supervise`, `auto_trust`, `backend`, `tmux_socket`, `max_workers`, `max_wall_minutes`, `scope_ignore`, `permission_ceiling`, `check_policy`, `scope_permissions`, `review_transport`, `headless_timeout_minutes`, `worktree_root`, `worktree_setup`, `warm_max`, `warm_context_tokens`, `plan_first`, `acceptance`, `accept_checks`, `check_env`, `implementation_transport`, `watch` |
| `[providers.<name>]` | `enabled`, `placeholder`, `extends`, `bin`, `bin_aliases`, `launch`, `profiles`, `session`, `resume`, `quit`, `login`, `login_ok`, `account_env`, `env`, `trust`, `models`, `model_config`, `model_catalog`, `default_home`, `model_note`, `models_allow`, `model_families`, `family_prefixes`, `efforts`, `family`, `plugins`, `max`, `tiers`, `hooks`, `signals`, `headless`, `review_transport`, `headless_worker`, `implementation_transport`, `add_dir`, `session_name`, `prompt_marks` |
| `[providers.<name>.tiers.<tier>]` | `model`, `effort`, `family`, `follow` (any tier name) |
| `[providers.<name>.profiles.<role>]` | `args`, `level`; the roles are `worker` and `review` |
| `[lead_context.<host>]` | `warn_at`, `dumb_at`; the hosts are `claude` and `codex`. Here another host or key is already an error |

`env`, `family_prefixes`, `model_families` and a `models_allow` table are free-form: their keys are variable names, model IDs or prefixes, so Fleet does not check them. `signals` is a name (`claude-settings`, `codex-notify`, or `""` for none); `hooks` is its older spelling and takes only `claude-settings` or `""` ([turn signals](#turn-signals)). The [providers.toml header](../providers.toml) documents each adapter field; `config.example.toml` comments each `[defaults]` key.
