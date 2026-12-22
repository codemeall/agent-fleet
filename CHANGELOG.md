# Changelog

## 0.1.0-preview.44

- **`fleet stop` no longer approves a Cursor or Antigravity worker's pending command.** At an approval prompt both CLIs take Enter as Yes, so stop's `/quit` or `/exit` ran the command the worker was asking about (checked live on Cursor's CLI 2026.11.19 and agy 1.6.2). Their `quit` now opens with `escape`, which refuses it, as Claude's and Codex's already did. Their new `prompt_marks` also make `send`, `grant`, `approve` and the gate loop refuse to type into such a prompt. Upgrade: if your config overrides `quit` for either, put `"escape"` first.
- **A leading `~` in a provider's `env` is expanded.** Only the account variable's was, so `env = { CURSOR_CONFIG_DIR = "~/…" }` made the CLI create a folder named `~` in the checkout.
- **Docs:** how to keep Cursor's Run Everything setting away from workers, how to let chosen commands run unasked in agy workers, and that OpenCode 2.4.3 refuses the shipped launch line.

## 0.1.0-preview.43

- **Shipped models refreshed** (checked 2026-12-22 against the CLIs' own lists). Claude's `models_allow` gains `claude-opus-5-6` and `claude-sonnet-5-6`, which a plan could not pin before; its tiers use the `opus` and `sonnet` aliases, which already run them. Antigravity's tiers move from Gemini 4 Hydrogen to `gemini-helium-high` and `gemini-helium-medium` (agy 1.6.0). On an older agy that does not list them, update it or pin the Hydrogen IDs. Codex, Cursor and OpenCode tiers are unchanged.
- **Fleet reads model lists printed as bullets.** Where `cursor-agent` is a link to Grok's CLI, it prints `- id` and `* id (default)`, which Fleet read as no models at all, so doctor said "model list failed" without failing. Doctor now names the tiers that binary does not offer, and providers.md says how to tell which program `cursor-agent` is.

## 0.1.0-preview.42

- Codex heavy, standard and review tiers now fall back to `gpt-6.3-astra` when neither the CLI config nor the cached catalog supplies a model. Existing pins still win. Light stays on `gpt-6-luna`. Run `fleet models codex` to check your account’s models and reasoning levels.

- **Worker prompts keep a worker clear of permission prompts nobody answers.** A live smoke on Claude Code 2.1.334 stopped three ways at a prompt with no owner there: a first command that used a shell variable ("A variable in this command can't be checked before it runs"), `echo "grep exit: $?"` chained after a ticket's check, and a reviewer's `shasum`. Every role's prompt now says to read files with the file tool, to run each check exactly as given and alone, and to leave out shell variables, loops, `$(…)` and chains of commands. A reviewer, investigator or judge is also told which commands run unasked. With the rule, both writers handed back in every later run. A Claude reviewer in a TUI can still stop at a prompt for a command outside Claude's read-only set (one run in two); `review_transport = "headless"` removes that, and the smoke passed end to end with it.
- **A report's `fleet` block no longer lists commands run only to look.** A Codex writer reported `git diff --no-index -- /dev/null <file>` as a check; it exits 1 whenever there is a difference, so strict acceptance refused a correct ticket. The report template now says to leave such a command out of `checks`.
- **The provider notes say what a Claude worker's permissions are, not only what its mode allows.** Three places listed the commands `acceptEdits` approves (`rm`, `rmdir`, `mv`, `cp`, `sed`) without saying that Fleet's worker settings make those five prompt the owner. The notes now state the rules first and then what is still unprompted: `mkdir`, `touch` and a redirect into the working directory. They also say that turning the hooks off (`signals = ""`) drops a worker's ask and deny rules, and that a worktree run keeps those writes out of the checkout until `accept`. Documentation only; the behaviour is unchanged.

## 0.1.0-preview.41

The first preview meant for public use: tmux is the default backend, Claude Code and Codex are the default worker adapters, tiers follow the models your own CLIs are set to, and Claude workers carry their ticket's name in Claude Code's own views.

- **Tiers follow the models your own CLIs are set to.** A tier with the new `follow = "cli"` runs the model the CLI itself is set to on this machine: the `model` in its config file (`model_config`), else the first model its cached catalog lists (the new `model_catalog`), else the tier's own `model`. Claude's `heavy` and `review` tiers ship following `~/.claude/settings.json` (fallback `opus`), and Codex's `heavy`, `standard` and `review` tiers follow `~/.codex/config.toml`, then `~/.codex/models_cache.json` (fallback `gpt-6.2-sol`), so a new model you pick in the CLI, or one Codex starts listing first, reaches Fleet without a config edit or a release. `fleet doctor` names the tiers that follow, the model and the file. Cursor, Antigravity and OpenCode stay as written: their files do not hold an ID `--model` takes. Upgrade: a tier whose `model` you set in your own config is a pin and does not follow. Without a pin, these tiers now run your CLI's model, whatever it is: Claude Code set to `fable` runs heavy tickets and reviews on Fable, not Opus, which may cost more, and Claude Code set to `sonnet` or `haiku` runs them on that smaller model. Only the user-level file is read (not a project's settings, a managed policy or `ANTHROPIC_MODEL`). Run `fleet doctor` to see what each tier runs, and pin a tier with one `model` line to choose another.
- **Claude workers are named in Claude Code's own views.** A Claude worker launches with `--name 'fleet <run>/<id>'` (the adapter's new `session_name` fragment), so `claude agents` and the `/resume` picker say which ticket each session runs instead of showing one more session named after the folder. On by default; `session_name = ""` under `[providers.claude]` turns it off. Checked on Claude Code 2.1.333. Codex has no flag that names a session at launch.
- **Doctor and init no longer report a git worktree of a trusted checkout as `NOT TRUSTED` for Claude.** Claude Code reads a linked worktree's trust from its main checkout (checked on 2.1.334), so Fleet now checks that one, names it when it is not trusted, and `auto_trust` marks it too. Before, doctor failed from any `git worktree add` checkout and `auto_trust` wrote a key Claude never read. Codex and Antigravity are checked on the checkout's own path, as before.
- **A warm ticket is refused where implementation workers run headless.** `fleet plan` refuses `after`, and `launch --after` refuses too, on an adapter with `implementation_transport = "headless"`. Before, plan accepted it and `launch --ready` then skipped the ticket on every pass.
- **Launch names a runner that refused to start on tmux.** A runner that would not start its worker (a cancelled launch, changed saved arguments) now prints `NOT STARTED` and launch exits 1. Before, only cmux launches reported it; under tmux launch said nothing and exited 0.
- **The tmux server's environment is documented where you will look for it.** Workers on tmux get the environment Fleet's tmux server started with, so an API key or proxy changed since is not seen until `tmux -L fleet kill-server`. The README's requirements and `init`'s reference now say so; the behaviour is unchanged.
- **A killed runner's exit is recorded on tmux too.** #71 records a lost worker's exit once its terminal is gone, but launch sets `remain-on-exit`, so the window of a runner killed outright (`kill -9`, out of memory) stays listed with a dead pane, and the tmux check never counted it as gone: the worker stayed `running` until `recover --evidence`. A window whose panes are all dead now counts. A killed tmux server already did.
- **SKILL.md matches what the commands do** (pre-release review). `launch --ready` prints no worker screens, so the page now says a worker at a prompt wakes `wait` as `STALLED` and to `fleet peek` it, and what `SKIPPED` and `NONE ready` mean. `accept` stops the reviewer and the writer itself; the page said it refuses a writer that has not exited. It names `fleet diff`, says where evidence goes and what it holds, says `--review off` needs the owner's `--reason`, that `fleet account add` turns the new provider on, and that the owner's config is not the lead's to edit. The README's quick start runs doctor from the skills CLI's own folder, which a Codex-only install has too.
- **A plan ticket without a `provider` says so.** `fleet plan` and `fleet add` printed only `fleet: 'provider'`.
- **Shipped models refreshed** (checked 2026-12-01 against the CLIs' own lists). Codex's heavy, standard and review tiers move from `gpt-6.1-sol` to `gpt-6.2-sol` (Codex 0.172.0's catalog; light stays `gpt-6-luna`). Antigravity's tiers move to `gemini-4-hydrogen-high` and `gemini-4-hydrogen-medium`: agy 1.5.21 no longer lists the Gemini 3.8 Flash IDs, so `fleet doctor agy` failed with `models NOT OFFERED` on the shipped tiers. Claude's `models_allow` gains `claude-fable-5-2`, which a plan could not pin before. Upgrade: a tier you set in your own config is unchanged; an account without `gpt-6.2-sol` shows it in `fleet doctor codex`, and one tier line in your config puts the old model back.
- **The README no longer says native agent views list only their own agents.** Claude Code's `claude agents` lists every Claude Code session on the computer, a Fleet worker in tmux included (checked on 2.1.333). It shows no other provider's worker and no Fleet state, so Fleet's own views stay the place to watch a run.
- **Headless implementation workers, opt-in** (#79). `implementation_transport = "headless"` runs implementation workers as one non-interactive call on the adapter's new `headless_worker` line (Claude `-p --permission-mode acceptEdits --permission-prompts none`, Codex `exec -s workspace-write -c approval_policy=never`): edits are approved, every other request is denied, and the final message becomes the report. Nothing is typed into a TUI: `stop` signals the runner, `send` saves to the inbox for the next launch, and `wait --gate` hands a failing gate to the lead instead of sending a round. The default stays `tui`. `fleet stop` now also signals headless reviewers instead of pressing Ctrl-C.
- **Trust and login checks** (#75, after #91). `fleet doctor` fails when an enabled CLI does not trust this checkout, and `fleet init` prints one `owner action needed` block for missing trust, a missing binary or a logged-out CLI. Now also: when the CLI's config file does not exist yet, the fix says to open the CLI once (auto_trust has nothing to write); a missing binary gets no trust line; login hints print an account prefix only when it sets a value or the variable is set in your shell; the worktree launch warning names only adapters that do not trust a worktree through its checkout; a new worker on a CLI's folder-trust screen wakes `wait` as `STALLED <id> trust screen` within its first minutes; `fleet setup` and the quick start point to `auto_trust` as an explicit opt-in.
- **Claude worker mode in doctor** (#74). Doctor's hooks line names the worker's `acceptEdits` mode and its ask rules instead of the account mode. The known limits are documented in providers.md, and a test keeps the worker deny rules in step with every run entry Fleet creates.
- **tmux is the default backend** (#82, #77). `auto` now picks headless tmux whenever tmux is installed, inside cmux too, so the default launch path never types a line into a shell. cmux launches when you choose it (`--backend cmux`, `backend = "cmux"`) or name a workspace, or when tmux is missing; existing config that sets cmux keeps working. Inside cmux, init notes how to open a worker. The `NOT STARTED` and `never started` way-out is now `fleet stop <run> <id> --close`, which also closes the unstarted pane.
- **Claude Code and Codex are the default worker adapters** (#83). The Cursor worker adapter ships disabled, like Antigravity and OpenCode. Upgrade: if you routed workers to Cursor without enabling it yourself, run `fleet provider enable cursor`. Cursor as the lead is unchanged.
- **Gate and accept checks no longer get the lead's environment variables** (#72). A check runs unsandboxed over files a worker may have just edited, so it now gets only an allowlist of the lead's environment variables (PATH, HOME, locale, `XDG_*`, proxy, CA certificates, toolchain homes) plus the names in the new `[defaults] check_env`. Before, it got everything but the lead's session markers, `GITHUB_TOKEN` and API keys included. `worktree_setup` keeps the lead's environment. Upgrade: a check that needs another variable fails until its name is added to `check_env`. Checks are still not sandboxed: files under `HOME` (CLI and cloud credentials among them) stay readable.
- **Host timeouts in one place** (#73, after #88). SKILL.md says to give `launch`, `review`, `accept` and `supervise` a host timeout of at least 120 s or run them in the background; the detail (accept checks, worktree setup, supervise, a Codex lead's `yield_time_ms` and `timeout_ms`) is in harnesses.md#host-timeouts instead of four copies.
- **A lost worker no longer blocks the checkout** (#71). A worker's runner now outlives its terminal's hangup (a closed window or a killed tmux server) long enough to write its exit receipt. Without a receipt, `stop`, `status`, `init` and `launch` record the exit themselves once the backend positively no longer lists its window or pane and every pid it recorded is dead or reused (start times and the pid namespace are now recorded). Nothing is killed. Before, the old run blocked every new one until `recover --evidence` per worker.
- **`stop` cancels a launch killed before its terminal opened** (#73). A host timeout that ends `fleet launch` mid-run left a `launching` worker with no pane that held its slot; `stop` now cancels it and records its exit, as after `NOT STARTED`. A launch killed after its terminal opened can still leave a worker the run does not track.
- **Launch says when a worker dies at start, on every backend** (#69). Launch refuses a ticket whose CLI is not on PATH before it records or opens anything (`--ready` skips that ticket and goes on). Two seconds after launch, `--settle 0` and `--ready` included, a worker whose CLI already exited non-zero prints `NOT STARTED <id>: its CLI exited <rc> at start` with the end of its screen, and launch exits 1. Before, tmux launches always exited 0.
- **`wait` never hides an exit** (#80). An exit that `status`, `launch` or `stop` recorded first still wakes `EXITED` once, and every `TIMEOUT` lists `PENDING <id> [exited, ...]` for a worker that exited without handing back until the lead stops, relaunches or drops it. Before, such a worker left only `TIMEOUT nothing new`. Upgrade: a worker that exited before this version without handing back wakes `EXITED` once and stays `PENDING` until `fleet stop` (or a relaunch) clears it.
- **Claude workers launch with acceptEdits.** Previously a worker used the account's own permission mode. The worker settings ask before `Bash(rm *)`, `Bash(rmdir *)`, `Bash(mv *)`, `Bash(cp *)` and `Bash(sed *)`, so those commands prompt while file edits still pass. Ask rules are checked before the mode.
- **Known limit.** Ask rules match by command name. Shell redirects, mkdir, touch and owner-allowed commands can still write under `.fleet/runs` (for example another ticket's report). Deny rules cover every path in the run directory except `reports/`. A script that writes files itself is not covered. `events/` is not in the control record. Codex workers get no deny rules.

## 0.1.0-preview.40

After `NOT STARTED`, the lead runs `fleet stop` and launches again. Nothing else.

- **`stop` cancels a launch whose runner never ran.** Launch's `NOT STARTED` and wait's `STALLED <id> never started` now flag the launch. `stop` on a flagged worker types no quit keys into the pane's shell, cancels the launch, records its exit and exits 0, so the ticket launches again at once. Before, `stop` typed the quit keys into a shell, answered `stop-failed`, and the lead had to prove with `ps` that no runner carried the token (a check that matched its own command line) and then `recover` with an evidence file.
- **A cancelled launch line starts nothing.** The runner announces itself before it looks for the cancel, and stop checks for that announce after writing the cancel. A launch line that someone runs later in that pane therefore refuses (exit 124, `refused` in its receipt). A runner that announced itself first may be running its worker, so `stop` quits that one as usual.
- **The advice is shorter.** `NOT STARTED` and `STALLED … never started` name `fleet stop` and a relaunch; SKILL.md says "stop, then relaunch".

## 0.1.0-preview.39

Codex workers start in cmux panes again. Their launch line had grown past what a terminal holds for a shell that is not ready yet, so it reached the shell cut.

- **The launch line no longer carries the worker's command.** cmux types the line into the new pane at once. Until the shell's line editor is up, the terminal holds typed input one line at a time and drops what a line holds past 1024 bytes on macOS (4096 on Linux), its newline included: a cmux pane on macOS ran a 1023-byte command and dropped a 1024-byte one. Codex's line passed 1024 bytes once preview.30 added its `notify` signals, so under cmux on macOS every Codex launch since reached the shell cut inside a quote: launch's Enter left the pane at `cmdand quote>`, and each retry printed `NOT STARTED`. Claude and Cursor lines stayed under 900 bytes and started. Launch now saves the runner's arguments beside the exit receipt (`exits/<id>.<token>.launch.json`) and types only their SHA-256, so the line is a few hundred bytes whatever the command holds. tmux runs use the same line.
- **The runner starts only what launch saved.** A worker can write the run's folder, so the runner checks the saved arguments against the digest in its line and starts nothing when they are missing or differ. Its receipt says so (exit 124 and a `refused` reason, so a CLI's own exit 124 is never taken for one), and launch prints `NOT STARTED <id>: its runner would not start the worker (<reason>)`. The exit is on record, so the next launch needs no `stop` or `recover`; like any launch that reached its pane, the refused one counts toward the run's caps and a reviewer's rounds.
- **`--settle` cannot help it.** cmux types the line as the pane opens whatever `--settle` says; `--settle` only moves launch's start check and screen later. A lead had retried a `NOT STARTED` Codex launch with `--settle 12`.

## 0.1.0-preview.38

The Claude Code plugin shows your workers at the prompt with no install step, and Cursor's CLI can show them in its status line.

- **The plugin draws the worker rows itself.** A plugin cannot set Claude Code's status line, so a plugin install needed `fleet statusline --install` before the owner saw any worker. The plugin now ships a hooks module (`hooks/register.tsx`) that runs the same launcher and draws its rows in the band directly above the prompt: a row per live worker of any provider and the line for your other repos, refreshed every 2 seconds while workers are live and every 10 seconds otherwise, outside the model's context. It draws nothing inside a Fleet worker, in a session with nobody at the prompt, or where Fleet's status line is already installed. It needs Claude Code 2.1.326 or later; the status line is unchanged and still works everywhere. Checked live with two fake workers in headless tmux: the rows appeared, their clocks moved, and they cleared when the run ended.
- **The lead says where the rows are.** While the module draws, it sets `FLEET_PROMPT_ROWS=1` for the lead's commands, and `fleet init` prints `WATCH your workers show above Claude Code's prompt (Fleet plugin)` instead of asking for `fleet statusline --install`. Workers do not inherit the variable.
- **`fleet statusline --install --harness cursor`** puts the rows in the status line of Cursor's CLI (`~/.cursor/cli-config.json`, backed up first; `--uninstall --harness cursor` undoes it). It is opt-in, and setup does not run it, because Cursor's status line replaces Cursor's own footer and runs when the conversation moves, not on a timer: the new `--footer` flag prints the model and folder in the footer's place, and the rows are as of the lead's last step. `fleet init` under Cursor then prints `WATCH your workers show under Cursor's prompt`. Checked live in Cursor's CLI 2026.11.13 with two fake workers.
- **The status line finds the checkout in Cursor's JSON.** Cursor names its own data folder as `workspace.project_dir`; the command now takes the first of `project_dir`, `current_dir` and `cwd` that is inside a Git checkout. Claude Code's JSON reads as before.
- Codex's CLI is unchanged: its status line and terminal title take built-in items only, so `fleet track` and the dashboard remain its views.

## 0.1.0-preview.37

Fleet no longer approves a worker's pending command. A Codex worker near its usage limit stops on the first `fleet stop` and keeps its model, and a stale `defaults.workspace` no longer fails `fleet init`.

- **`stop`, `send`, `grant`, `approve` and the gate loop never answer a prompt.** Claude Code and Codex take Enter at an approval prompt as its highlighted Yes. A worker waiting there had its command approved by `fleet stop`, whose Enter followed `/exit` or `/quit`, or by the Enter after the one-line pointer that `send`, `grant`, `approve` and the gate loop type. Checked live with a `touch ~/probe` command: Claude Code 2.1.326 and Codex 0.167.0 both ran it, and Claude also stayed open. Now:
  - Claude's and Codex's `quit` opens with `escape`, which is No at the prompt. `stop` denies the command, then quits. At an idle prompt Esc changes nothing. Both exited in about 2 s with the command not run.
  - A new adapter field, `prompt_marks`, lists text only an open prompt shows. While it is on the worker's screen, `send`, `grant` and `approve` refuse, save nothing and print the screen lines, so the lead runs the same command again once the owner has answered. The gate loop hands the report to the lead instead of sending the failure back.
  - Cursor, Antigravity and OpenCode were not checked and are unchanged ([providers.md](skill/references/providers.md#prompts-fleet-never-answers)). An owner `quit` override replaces the shipped list, so it needs the `escape` too.
- **Codex's rate-limit menu no longer eats Fleet's keys.** Near a usage limit, Codex ends each turn on an "Approaching rate limits: switch to a cheaper model?" menu with the switch highlighted. `fleet stop`'s `/quit` went nowhere and its Enter switched the worker to the cheaper model (seen as `GPT-6-Luna medium` on a `gpt-6.1-sol@high` reviewer), so the first stop of a finished Codex worker ended `stop-failed` and needed another stop or accept. A `fleet send` reply hit the same menu: the message was lost and the worker's remaining turns ran on the cheaper model. The Codex launch line now passes `-c notice.hide_rate_limit_model_nudge=true`, so the menu never opens. Checked live on Codex 0.167.0 in tmux. An owner launch line in the user config needs the same flag ([providers.md](skill/references/providers.md#codex)).
- **A stale `defaults.workspace` falls back instead of failing init.** cmux renumbers refs like `workspace:2` when it restarts, so a ref pinned in the user config stops existing, and every `fleet init` failed with `Workspace ref not found` until the lead retried with `--backend tmux`. Init now uses the lead's own cmux workspace, or under backend `auto` headless tmux, and prints a note saying how to fix the config. An explicit `--workspace` or `--backend cmux` still fails. `fleet doctor` warns when `defaults.workspace` is a ref rather than a UUID, since after a restart the ref can also name another project's workspace.
- **A fresh project asks once about `.fleet/`.** Fleet's `.fleet/.gitignore` keeps run state out of Git, but nothing ignored the file itself, so every project showed `?? .fleet/` from its first run on. While it is untracked, `fleet init` now says so and tells the lead to ask the owner once: commit it, or add `.fleet/` to `.git/info/exclude`. Nothing about the file changed.
- **The lead runs `fleet doctor` for the providers it routes to.** A bare `fleet doctor` checks every adapter, and a long read made today's lead run it twice. SKILL.md now says `fleet doctor <providers you route to>`.
- **A failed stop shows the worker's screen.** When the quit keys do not end a worker, `fleet stop` (and `accept`'s stop) prints the last 5 lines of its screen, labeled as data, so the lead sees a menu or prompt without spending a `peek` turn. [Example 7](skill/references/examples.md#7-recover-a-worker-whose-exit-cannot-be-confirmed) says when to stop again and when to ask the owner instead.

## 0.1.0-preview.36

Workers no longer inherit the lead's session, `fleet cost` counts Claude and Codex workers' tokens, and a Codex worker no longer wakes the lead with a false `IDLE`.

- **Workers drop the lead's session markers.** Fleet's tmux server keeps the environment of the lead that started it, so every later worker got that lead's `CLAUDE_CODE_CHILD_SESSION`, messaging socket and token, plugin data and session IDs. Each worker's runner now removes them before its CLI starts, under tmux and cmux. Gate checks drop them too. Your own settings (`CLAUDE_CONFIG_DIR`, Bedrock, API keys in your shell) pass through as before.
- **Claude workers' tokens are counted again.** `CLAUDE_CODE_CHILD_SESSION` made an interactive Claude worker write no transcript, so `fleet cost` showed its tokens as unknown. With the markers gone the transcript is written. The Stop hook also records the transcript's path, which `cost` reads when the log is not under the session ID.
- **Codex workers' tokens are counted.** The notify program now gets the worker's Codex home and records its thread's rollout. `cost` reads the launch's tokens from the rollout's `token_count` totals (`tokens_source: rollout`), cached input as cache reads.
- **No false `IDLE` from Codex's title thread.** Codex names each session in a side thread of its own, whose turn also completes. A turn whose thread has no rollout, or whose last message is only `{"title": …}`, now logs `side-turn`, which `wait` ignores. A turn Fleet cannot place still wakes `IDLE`.
- **Workers are told not to load the fleet skill.** The launch prompt says the prompt file is complete, so a worker does not read the fleet skill or memory files first, as a Codex worker did.
- **Light-tier Codex runs at `medium` effort**, not `high`, like Claude's light tier. Set `[providers.codex] tiers.light` to keep `high`.

## 0.1.0-preview.35

A cmux worker whose launch line never ran no longer looks launched.

- **`launch` checks that the worker started.** cmux types the launch line into a new shell, and a line typed before the shell is ready can sit at its prompt without running. Before, launch printed that screen and said nothing, and the lead heard about it from `wait` minutes later as an ordinary `STALLED`. Now, with no start record 5 seconds in, launch presses Enter once in that pane. If the worker starts, it says so. If not, it prints `NOT STARTED <id>` and exits 1, with the way out: `peek`, `stop`, `recover`, launch again. tmux runs the launch line directly, so it is never checked.
- **That Enter never reaches a worker's CLI.** Launch claims a nudge file before it checks, and the runner announces itself before it starts the CLI. A runner that starts meanwhile waits for the nudge to end, and every runner discards queued keystrokes before starting its CLI. If the nudge outlasts 45 seconds, or the Enter failed or timed out, an interactive runner refuses to start the CLI (exit 125) rather than risk a late Enter; headless CLIs read no keys.
- **`--ready`, fan-outs and `--settle 0` check too.** `--settle 0` skips only the screen.
- **`wait` names it too.** A cmux worker with no start record, headless or not, wakes `STALLED <id> never started` rather than pointing at an approval prompt that cannot exist.

## 0.1.0-preview.34

The owner's views never spend an agent's tokens.

- **`fleet track` prints once in an agent's shell.** Run piped (as Claude Code's and Codex's shell tools run commands), or with an agent's shell variable set (`CLAUDECODE`, `CODEX_THREAD_ID`, `GEMINI_CLI`, `CURSOR_AGENT`, `AI_AGENT` and others, which mark an agent even on a terminal), it prints one frame and ends. Before, a lead that ran it got a new frame every 2 seconds in its context until its command timed out. Your own terminal still gets the live view, and so does the pane `--pane` opens, whose command unsets those variables.
- **`fleet agents` and `fleet attach` too.** In an agent's shell `agents` prints its list instead of opening the live view, and `attach` refuses under tmux rather than stream a worker's screen.
- Nothing else changes: the status line runs outside the model's context, and the dashboard logs no requests.

## 0.1.0-preview.33

Your workers, and every Fleet session running on your machine, are in view by default.

- **Claude Code shows them by default.** `fleet setup` installs the status line, so your workers appear under the prompt. Your existing line stays above Fleet's rows, `--no-statusline` opts out, and uninstall restores the old line.
  - It now runs through a small launcher that loads Fleet from cached bytecode: about 62 ms per refresh, down from about 225 ms. Inside Fleet's own workers it doesn't load Fleet at all, so it costs about 23 ms there.
  - Plugin and `npx skills add` installs need `fleet statusline --install` once: Claude Code plugins can't ship a status line.
- **`fleet track`:** the live list in any terminal, refreshing in place. `--pane` opens it in a slim pane below yours in tmux or cmux, on request only; nothing ever splits your terminal by itself. This is the view for Codex CLI, whose status line accepts built-in items only.
- **Every active session on the machine.**
  - `status --brief --all`, `track` and the dashboard list every repo with live Fleet workers, this one first. The status line adds a line such as `+3 workers in 2 other repos`.
  - A machine-wide registry outside every checkout keeps track of them. Workers whose tmux server is gone, and repos not seen for a week, drop out.
- **A `WATCH` line when a run starts.** `init` and `launch` say where to look. Claude Code points to its status line. Codex and other leads get the `fleet track` hint, plus a dashboard Fleet starts in the background for desktop apps (one per user, local only, stopping by itself when idle). `[defaults] watch = "off"` turns all of it off.
- **Safety:**
  - The background dashboard must prove it is Fleet's own (pid, a per-start code and the process start time) before Fleet trusts it or stops it, so a reused pid or another local server is never signalled.
  - `--stop` is lock-safe. Nothing is ever written inside a checkout, not even a home-folder one.
  - `track` restores your terminal on Ctrl-C, SIGTERM and SIGHUP, and repo names are flattened before they print.

## 0.1.0-preview.32

See your Fleet workers from wherever you talk to the lead, and let the lead start Fleet when you ask it to.

- **The lead can start Fleet itself.** The skill no longer blocks model invocation (`disable-model-invocation` in Claude Code, `allow_implicit_invocation` in Codex), so a lead you ask to delegate work starts `/fleet` without asking you to type it. Its description says when: the owner asks to run tickets or delegate work with Fleet. The owner-only rules inside the skill are unchanged.
- **`fleet status --brief`:** one line per worker, with what it is doing (working, waiting at a permission prompt, idle, handed back, blocked, in review), elapsed time and tokens when known. It prints nothing when no worker is live, takes no lock and writes nothing in the checkout. `--json` gives the same rows to other tools.
- **`fleet statusline`:** your workers live under Claude Code's prompt, where it lists its own subagents. Install it with `fleet statusline --install [--scope user|project]`. That keeps your existing status line above Fleet's rows (`--then`), backs up the settings file, and refreshes every 2 seconds. `--uninstall` restores the old line. This is Claude Code only: Codex's status line accepts built-in items only.
- **`fleet dashboard`:** a local, read-only web page with every worker's row and live screen, for Codex and for desktop apps (ChatGPT/Codex desktop, Claude desktop, T3 Code, Antigravity, Cursor). It serves `127.0.0.1` only, with a per-start token in the link, refuses other Host headers and any write, and sends a CSP. Worker text is shown as text, never as HTML.
- **Native agent panels:** Claude Code's agent panel, Codex's subagent view and Antigravity's Agent Manager list only agents the host itself started, and none offers a way to add others. So Fleet shows its workers beside them; the README says which view to use from which host.

## 0.1.0-preview.31

The final whole-product review, after release 7. Five independent reviewers, one per area, reproduced each defect before reporting it. Every fix has a regression test that fails on the code before it, and an end-to-end run covers every feature.

- **Verification path:** what decides whether work is kept.
  - **Ownership windows:** another ticket owns only what changed in its own window. An edit to its file before it launched, or after it was verified or dropped, now counts, even while the two windows overlapped. Tickets record their files' fingerprints when they close, and `grant` follows the same rule.
  - **What checks write:**
    - What `accept_checks` write while other workers run is excused only for the workers stopped then.
    - With no worker running, `gate` and `accept_checks` excuse a file only if it was clean before they ran. A check that rewrites a stopped worker's stray file no longer hides the edit.
    - A waiting plan's, closed or unlaunched ticket's file is named as the checks' output, never blamed on the ticket being gated.
  - **The owner's override:** `--accept-anyway` covers a failing `accept_checks` run only once that failure was reported, on the same tree.
  - **Worktree merges:**
    - A re-merge refuses with `CONFLICT` when a merged file the repair left alone no longer holds the merge.
    - A file that differs from the tree after `git apply` is refused.
    - `merge --resolved` needs a reported `CONFLICT`, refuses while a file still lacks the ticket's change, and saves the tree's patch. The `CONFLICT` lists every file the diff touches.
  - **Families:** `--family`, and a plan's or fan-out entry's `family`, can no longer contradict a family the config knows. A same-family reviewer could otherwise pass the cross-family rule.
  - **Fan-out accept** refuses a change outside every ticket before it stops anything, and doesn't offer `grant`.
  - **Encodings:** verify and accept read a report with bytes from another encoding, and keep those bytes.
- **Safety boundaries.**
  - **Fleet's own files:**
    - Each file Fleet writes in `.fleet/runs/<run>/` and decides with gets a copy outside the checkout, under `agent-fleet/control/` in the cache folder. That covers `run.json`, steers, launch baselines and review diffs, a Claude worker's settings and guard scope, and the records that excuse a check's output or reuse a pass.
    - A command holding the lock refuses when a file differs from its copy, naming it and the `cp` that puts Fleet's copy back.
    - Without this, a worker could add its stray file to `lead_files`, delete its launch snapshot, forge a check output or widen another worker's guard.
  - **The scope check** counts `.fleet/rules.md`, which Fleet no longer reads through a symlink. It also counts a gitignored `.gitignore` that is created or changed, since one that lists itself hid new files. A file name with a line break is fingerprinted too.
  - **Worker text in wake lines:**
    - A header's file names are quoted and its problems stay on one line, so they can't forge a wake line or send a terminal escape.
    - `IDLE` quotes the worker's last words, marked as data.
    - `peek` marks the screen as the worker's output.
    - Bidi, zero-width and C1 control characters are flattened.
    - An imported issue's title is quoted as untrusted.
  - **Docs:** allowing a check under `scope_permissions` lets the worker run code it wrote, and a worker keeps the account's permission mode.
- **Waking the lead.**
  - **No false or repeated wakes:**
    - No false `IDLE` after a gate round, `send --changes` or an answer: events older than the last message are skipped.
    - `READY` no longer says a ticket is ready when accept would refuse it for a stale optional review; supervise re-reviews it first.
    - A report that isn't valid UTF-8 no longer breaks every wait.
    - A ticket named `board` no longer wakes forever.
    - A `blocked` report the lead answered is no longer `PENDING`.
  - **Clearer lines:** `PENDING` says a ticket is reviewed once its reviewer has handed back. Under strict, the `FINDINGS` line for an open rebuttal names `--accept-finding`.
  - **Under strict:**
    - `repair` sends no all-`low` findings back, and `READY` names them.
    - `ESCALATE` names `--accept-anyway` only when it has something to override.
  - **Dispatch:** a launch that fails wakes `DISPATCH-REFUSED <id>` once per error. `DISPATCH-FAILED` wakes once per error, and `SKIPPED` lines no longer pile up.
- **Worker lifecycle.**
  - **Shared files:** a direct `launch` refuses a ticket that shares files with a launched, unverified one, and `plan` sequences tickets that share files, as `add` does.
  - **Failed launches** put back the report they set aside and remove the snapshots they took.
  - **Re-planning:** a re-plan removes the prompts written for the earlier plan. Launch refuses a prompt written for other files.
  - **Plan input:** `plan` and `add` drop Fleet's own fields copied into a plan, and need `decisions` to be a list of text.
  - **Other fixes:**
    - Review, `send --findings`, `approve --review` and `judge` say a worker may be running after an uncertain launch.
    - `send` reads exit receipts first.
    - `status` shows the run's `max_parallel`.
    - A lock or hold made before `init` is gitignored.
    - A review prompt can't take another ticket's reviewer ID.
- **The lead's guidance.**
  - **Worktree runs:** run the combined-tree checks after `fleet merge`. Before it, the checkout lacks the ticket's change.
  - **Checks:** investigators must report their planned checks.
  - **Best of two:** under strict, `VERDICT` names the pick's own `accept --pick`, and says that keeping another writer, or dropping the ticket, needs the owner's words.
  - **The owner's say:** `CONFLICT` handling and a `grant` that widens scope are decided with the owner. A dozen smaller mismatches between the docs and the code are fixed.
- **README.** It covers releases 4–7 at last: a teamwork features table, worktree isolation, `fleet import`, strict acceptance, Fleet's own files, Codex turn signals and `fleet usage`. It drops two claims that were no longer true: that Fleet does not fetch issues, and that all workers share one checkout.
- **Benchmarks.** A simulated `--fake` run of three cases, one per size class, is in `benchmarks/results/simulated/`. It shows that the kit and the pipeline work, not quality; the paid runs remain the owner's.
- **Decisions.** TEAM-REVIEW.md records why neither optional item (P21, an MCP front door, and P15's writer half, structured transports) is built now, and what would reopen each.

## 0.1.0-preview.30

Teamwork release 7 (#51): Codex workers signal their turns, Fleet reports how each provider, model and tier performs, a heavy change can run as best-of-two across vendors, and accept refuses work below a strict quality bar by default.

- **Turn signals (#48).** Adapters get a `signals` field: `claude-settings`, `codex-notify` or `""`. `hooks`, its older name, still works, and an owner's `hooks = ""` still turns signals off.
  - Codex workers launch with `-c notify=[…]` in a new `{signals}` slot, so each finished turn runs `fleet _notify`. That appends a `turn-ended` event to the worker's events file without reading any config, state or lock.
  - `wait` wakes `IDLE` when a Codex turn ends without a hand-back, quoting its last words. An approval prompt still wakes `STALLED`.
  - Cursor gets no signals, since its hooks were not checked against `cursor-agent`, and `signals = "cursor-hooks"` is refused.
  - `doctor` names each adapter's mechanism, and warns when the CLI's `--help` lacks the flag a signal slot passes, since the launch itself may then fail.
  - providers.md records what was checked in the Codex source, and when.
- **Usage report (#49).** `fleet usage [<run>...] [--all] [--by ticket|provider|model|tier|role] [--json]` reports, per group:
  - tickets and outcomes, and first-pass acceptance;
  - repairs, gate rounds and review rounds, and findings per round;
  - launches, wall time and tokens.

  It takes no lock and saves nothing, and a count Fleet lacks stays `unknown`, never zero. A best-of-two ticket goes to the writer kept with `--pick` and counts both writers' rework, and its judges count as its review rounds; its first pass is the kept writer's own. A ticket kept below the bar by the owner's words is never a first pass: it shows as `accepted anyway`. `--all` lists a run it cannot read, or a folder that is not a run, as skipped. A report that is not valid UTF-8 never stops it.
- **Best of two (#50).** In a worktree run, `"fanout"` on an implement ticket runs two writers from two model families, `<id>--<provider>`, each in its own tree.
  - Each writer has its own prompt, gate rounds and ledger entry. `wait` and `supervise` gate both, then wake once with `FANOUT`, giving each writer's gate result, header and diff size.
  - `fleet judge` freezes both diffs and launches a read-only judge from a third family, whose `pick` wakes the lead as `VERDICT`.
  - `fleet accept <run> <id> --pick <writer-id>` merges that writer's tree, verifies it and the judge, and saves the other writer's change as a patch. The judge is the kept diff's cross-family review when its family differs and its frozen diff still matches. Plain `accept`, `verify` and `review` are refused, naming the writers, and so is `grant` once a writer has launched.
  - The `FANOUT` wake comes even when a busy lock deferred a writer's gate.
  - **With release 6's rules:**
    - A writer relaunched after a judge gets its gate rounds back, as after a review round.
    - Each new judge starts its own scope window.
    - An earlier judge's report is set to `superseded` once a later one is verified, and the writer set aside no longer waits on the lead.
    - `@<ticket>` on the board reaches both writers.
    - `send` to the ticket's own ID is refused, naming the writers and judges, and so is `send --findings`, since the judge is the ticket's review.
- **Strict acceptance (#53).** `[defaults] acceptance = "strict"` is the default for new runs. A run keeps its value, and a run from before this release reads as `"warn"` and behaves as before. `verify`, `accept`, fan-out accept, `accept --pick` and supervise's `READY` ask one policy.
  - **What it refuses:** a missing or faulty `fleet` header, an unmet criterion, a failing check or an open question. Also a missing, stale or unreadable review, or one that lists an open high or medium finding. For best of two, so does a judge that has not handed back, recommends neither writer or picked the other one. Each refusal names every item and its way out, before anything is stopped, merged or verified.
  - **`--accept-finding F<n> "<why>"`** accepts the writer's rebuttal of one finding the latest review lists. That includes a rebuttal in the writer's hand-back after `send --findings`, before any re-review.
  - **`--accept-anyway "<owner's words>"`** overrides the bar and records each item it overrode. It never overrides a missing or stale required review, a report not at `needs-verification`, or a change outside every ticket.
  - A refusal after the bar records no override and claims none.
  - **`[defaults] accept_checks`** run the combined-tree checks in the checkout at accept, after a worktree ticket's merge and before anything is verified. A pass is reused while the tree is unchanged, and the evidence keeps a failure's tail.
  - A check that changes a ticket's own files refuses as the checks' doing, never the worker's, and the owner's words cannot override it. A merged file the checkout changed afterwards is a `CONFLICT`, never recorded as the merge.
- **CI.** `push` runs only on `main`, so a PR commit is tested once, and each job stops after 30 minutes.
- **Skill.** The lead's guide covers best of two and `--pick`, strict acceptance and its two overrides, `accept_checks`, `fleet usage` and `IDLE` for any worker, still within its size budget.

## 0.1.0-preview.29

Teamwork release 6 (#47): a wrong approach is caught before it becomes a wrong diff, workers share what they learn without spending the lead's context, and writer and reviewer settle findings so that only disputes reach the lead.

- **Plan first (#44).** `"plan_first": true` on an implement ticket, or `[defaults] plan_first = "heavy"`, makes the worker write its approach with `Status: plan-ready` and wait.
  - `wait` and `supervise` wake once with `PLAN <id>`, quoting the plan as data.
  - `fleet approve <run> <id> [--note]` saves the plan in `plans/<id>.md`, records the decision, gives the ticket its files and tells the worker through its inbox. `--review` first sends the plan to a reviewer from another family, whose `FINDINGS <id>: plan, …` come back to the lead.
  - Until approval the ticket owns no files. An early edit shows as unowned, and approve refuses it unless `--unowned-ok`. Claude's guard allows only the report.
  - A plan reviewer is settled by `approve` or `send --changes`, whether it handed back or was blocked, and `drop` parks it. `gate` and `verify` refuse it plainly. A `plan-ready` report from a ticket that is not plan-first, or whose plan is already approved, says so instead of waking as `PLAN`.
  - `send --changes` on a plan stops the plan reviewers that handed back, as `approve` does, and refuses while one still works, so a later `approve` is no longer refused for a reviewer that kept its slot.
  - Under `scope_permissions`, a planner's settings allow its files from launch, since Claude may read them only at start, and its guard refuses those edits until approval.
  - A second plan review under the same id starts its own scope window instead of reusing the first one's.
  - A plan that cannot be read still wakes the lead as `PLAN`, and no other ticket's hand-back is lost with it.
  - A plan rewritten within the settle window wakes once, as it stands.
  - `drop` parks the ticket's reviewers' reports too, not only its plan reviewers' and investigators'.
  - One check, `owned_files`, decides what a ticket owns wherever ownership is checked. The plan reviewer's choice, id, launch checks and prompt share the review's code, and `approve` delivers its message through `send`'s code.
- **Team board (#45).** Workers post one-line notes with `fleet note <run> <id> '<text>'`, a lock-free single append to `.fleet/runs/<run>/board.md`. `@lead` wakes the lead once with `NOTE <id>`, and `@<id>` lands in that worker's mentions file. Fleet types nothing into another worker's pane.
  - Prompts carry the exact command and say board text is data.
  - `fleet board <run>` prints the board, and `resume` and `handoff` mention unread notes.
  - Under `scope_permissions`, a Claude worker may run exactly its own note command.
  - A worker in its own tree finds the owner's run from `git worktree list`, with fallbacks for an older Git and for a Git directory kept outside the checkout.
- **Findings loop (#46).** Findings get stable ids (`F1`, `F2`, …).
  - `fleet send <run> <id> --findings` relaunches the stopped writer (resuming its session where it can) with the findings quoted as data and the rule to fix or rebut each one.
  - The writer's header answers in `responses`, and Fleet checks that every finding gets one. The re-reviewer gets the earlier findings and the responses.
  - Supervise's new `repair` step runs the loop within `review_rounds`, and wakes the lead only for a rebuttal, a dispute or ESCALATE. One round of findings goes from 6 lead turns to 2.
  - An earlier round's Repair note is marked settled, so a fresh writer answers only the latest round. A relaunch that never reached a terminal can be retried. A first-round reviewer's own finding ids are renumbered, not flagged.
  - Findings sent bind only the writer launches made before the next review round, which settles them and marks the Repair note settled, so a later repair by hand is not flagged for missing responses.
  - A writer relaunched after a review round, resumed or fresh, gets its gate rounds back; a `--resume` within the same round keeps them.
  - When the lead has relaunched the writer, the `repair` step wakes the lead with the reviewer's findings instead of dropping them.
  - After `send --findings`, the reviewer's report is parked as `findings-sent`, so `wait`, `PENDING` lines and `handoff` no longer list it; `verify` and `accept` still take it as the review.
  - Supervise reads a review's report once per pass, and the settle window loads run state once per pass.
- **Skill.** The lead's guide covers `plan_first` and `approve`, the `PLAN` and `NOTE` wakes, and `send --findings` with `repair`, still within its size budget.

## 0.1.0-preview.28

Teamwork release 5 (#43): hard questions go to several vendors at once, follow-up tickets keep the worker that knows the code, and GitHub issues come in as tickets without Fleet ever writing to GitHub.

- **Cross-vendor fan-out (#41).** `"fanout": ["claude", "codex"]` on an `investigate` ticket runs one read-only investigator per model family, as `<id>--<provider>`, each with its own prompt and report.
  - Plan refuses two entries in one family, an entry outside the pool or above the permission ceiling, and fan-out on an implement ticket.
  - When all investigators are back, `wait` and `supervise` wake once with `FANOUT <id>: n reports; agree on …; differ on …`. Agreement is computed from the report headers (findings by file and severity, criteria by id), and everything is quoted as data.
  - `fleet judge <run> <id>` launches a judge from a family none of them used. It gets every report as data, and its verdict wakes the lead as `VERDICT <id>`.
  - One `verify` covers the whole ticket, every judge that handed back included. A judge that exited without a verdict never blocks it: Fleet notes this and records it as a decision. `fleet cost` lists each investigator and the judge.
- **Warm workers (#42).** `fleet launch … --after <verified-id>`, or the plan field `"after"`, hands a light or standard follow-up to the CLI session that did the earlier ticket, so the worker keeps what it read.
  - The new ticket's prompt, report, inbox and scope replace the old ones.
  - It works only for a verified, exited writer on a resumable adapter (Claude today; Codex cannot name a session at launch), with the same provider, model and effort, in a shared run.
  - A chain is capped at `warm_max` tickets (default 4), and launch warns above `warm_context_tokens`.
  - Plan adds `after` to the ticket's blockers, and the ledger and `fleet cost` show each chain. A ticket relaunched fresh still counts as having used the session.
- **Issue import (#20).** `fleet import <owner/repo#N|URL>... [--label L] [--milestone M] --dir <dir>` writes one local ticket per GitHub issue. Each file has its title, source link, labels and assignees, with the body fenced as untrusted data and its checkboxes kept.
  - It only reads (`gh issue view` and `gh issue list`; a test asserts it).
  - Re-import refreshes a file only when the issue changed. It keeps a file the lead edited unless `--force` is given.
  - A missing or signed-out `gh` is the owner's to fix; Fleet never signs in.
- **Skill.** The lead's guide covers import, fan-out, `judge` and `after`, still within its size budget.

## 0.1.0-preview.27

Teamwork release 4 (#39): workers can run in their own git worktrees, a supervisor takes the mechanical steps off the lead, and a benchmark kit gets ready to measure Fleet against one agent.

- **Worktree isolation (#15).** `fleet init <run> --isolation worktree` (opt-in; shared checkout stays the default) gives each implementation ticket its own git worktree. Each tree is made from the current checkout with `git stash create`, so it has the owner's tracked, staged and untracked edits, and ignored files are never copied. Trees live outside the checkout, under the cache folder (`worktree_root` overrides). An optional `worktree_setup` command prepares each one.
  - Workers may build and test in their own tree, and tickets with overlapping files may run together.
  - Diff, the scope check, gate, the review snapshot and the Claude hooks guard all read the tree.
  - `fleet merge`, which `accept` runs first, applies the ticket to the checkout with plain `git apply`. It changes the working tree only, never HEAD, the index or refs. It refuses with `CONFLICT <id>: <files>` and applies nothing when the checkout's copy moved or the patch does not apply. The lead then re-adds the work, or merges by hand and runs `merge --resolved`.
  - Repairs and `--resume` reuse the ticket's tree. A ticket repaired after a merge merges only what changed since. `accept` and `drop` remove the tree (`drop` keeps its changes as a patch, and says when merged changes stay in the checkout). A launch that fails removes the tree it made. `fleet check` lists trees, and `--clean-worktrees` removes orphans.
  - `worktree_setup` runs while `launch` holds the checkout's lock, so keep it short.
  - Claude and Codex trust a worktree through its main checkout. Both get the run folder with `--add-dir`.
  - Fleet's own `git status` calls no longer refresh the index (`--no-optional-locks`), in shared runs too.
- **`fleet supervise` (#37).** It runs in place of `wait --gate`, with the same options and lines. It takes the steps the owner opted into (`[defaults] supervise` or `--auto gate,review,dispatch`; the default `["gate"]` is exactly `wait --gate`):
  - it starts the required cross-family review on a clean hand-back;
  - it launches only tickets a verification unblocked, never one the lead held back;
  - it wakes the lead with `READY <id>` or `FINDINGS <id>`, or for any judgment call.
  
  It never answers a prompt, verifies or accepts, and it takes the run lock only briefly, without waiting for it. For one reviewed ticket the lead goes from 4 turns to 2.
- **Benchmark kit (#38).** `python3 benchmarks/run.py <case> --arm fleet|single|both` runs Fleet and one agent of the same model on the same commit, ticket text and checks, each in its own temporary clone. It writes a results table with criteria, checks, findings, wall time, a cost estimate from the owner's own price file, and manual fixes. Losses are shown, and unknowns are never zero. Nothing paid runs without `--yes-paid`; `--fake` runs both arms with fake CLIs in CI. The three real cases and the paid runs stay with the owner (#16). The README makes no claim until results exist.
- **Skill.** The lead's guide covers `supervise` (`READY`, `FINDINGS`), worktree runs and `CONFLICT`. Wordy passages were trimmed to keep it within its size budget.

## 0.1.0-preview.26

Teamwork release 3 (#35): scope and read-only roles are enforced by the tools, cost and time are measured, and the owner can check the real CLIs with one command.

- **Launch profiles and a permission ceiling (#11).** Each adapter declares `profiles.worker` and `profiles.review` (`{ args, level }`, filling a `{profile}` slot), at a level of `read-only`, `workspace-write` or `full-access`. `[defaults] permission_ceiling` (default `workspace-write`) is enforced by `launch` and `doctor`, and the reviewer picker never chooses a provider launch would refuse. OpenCode's build agent ships honestly as `full-access`, so it needs the owner's ceiling or a tighter `opencode.json`. `doctor` warns when a flag an adapter uses is missing from its CLI's `--help` (and says "flags unverified" when help is unreadable), prints each profile's level, and finds Cursor as `cursor-agent` or `agent` (`bin_aliases`). Worker launch lines are unchanged.
- **Ledger, caps and `fleet cost` (#14).** Every worker launch, relaunch and resume is a ledger entry in the run: role, provider, model, effort, tier, start, end (from the exit receipt) and wall time, plus tokens a Claude worker's own session log reports (others show unknown, never zero). `max_workers` and `max_wall_minutes` under `[defaults]` refuse new launches past them, never stopping running workers. `fleet cost <run> [--json]` prints the table; `resume` shows totals and caps, and `status` each worker's time.
- **`fleet smoke` (#32).** The owner's one-command live check: without `--yes-paid` it only prints its plan; with it, it runs one tiny ticket per chosen provider through launch, gate, cross-family review and accept in a throwaway repo, on a private tmux server, with the owner's real CLIs, and writes a pass/fail report with each CLI's version and any stalled worker's screen. It never writes the owner's repository or config, and cleans up on failure and Ctrl-C.
- **Claude hooks (#34, #19).** Claude workers launch with `--settings` holding Fleet's hooks, run as `fleet _hook`, which reads a small scope file and never the run lock, and fails safe. A `PreToolUse` guard refuses an edit outside the ticket's files and its report as it happens (`..` and symlinks resolved); reviewers and investigators may write only their report, and a Claude reviewer stays in manual mode with one allow rule, for its report, so that write no longer asks. Hooks never change a permission mode, so a guard that errs, times out or cannot run leaves Claude's own prompts in charge. `Notification` and `Stop` events wake `fleet wait` as `PERMISSION <id>` (the owner answers it; Fleet never does) or `IDLE <id>`, and `STALLED` names a likely approval prompt for other CLIs. With `scope_permissions = true` (off by default), Claude workers also get allow rules for exactly their own files, report and planned check commands; `fleet grant` extends them. Headless runs get no hooks.
- **Headless read-only reviewers (#33).** With `review_transport = "headless"`, reviewers and investigators on Claude (`-p --output-format json --permission-mode manual --permission-prompts none`) and Codex (`exec --json -s read-only -c approval_policy=never`) run once through `fleet _headless`: read-only by the CLI's own flags, never stalling at a prompt, their final message written as the report (or a blocked report saying why), denied calls listed, and token usage recorded in the ledger. A run not finished after `headless_timeout_minutes` (default 30) is stopped with a blocked report. A stop that lands after the CLI has exited no longer loses the report or the exit receipt, and plain-text output that holds a JSON line (a report's `fleet` header) stays the message. The reviewer picker, plan-time review check and `doctor` judge a headless reviewer by its headless line, as launch runs it. Cursor, Antigravity and OpenCode ship no headless line until one is checked.
- **Unknown config keys warn (#12).** An unknown key in `providers.toml` or your config prints a warning naming the file, section and key with a "did you mean" hint; it becomes an error in the next version. The fully uncommented `config.example.toml` now loads: its `workspace` line sat under `[lead_context.codex]`. Provider notes list every key.
- **Plan check rules (#13).** `plan` and `add` refuse a ticket whose checks are empty or prose only: give a `{"run": …}` command or a `{"manual": "<one-line reason>"}` marker, which prompts show and `gate` skips with a note. `check_policy = "warn"` only warns. The shipped example and the skill's plan example follow it.
- **README (#7).** "When not to use Fleet": one agent for small or single-file work, the lead's own subagent for quick read-only lookups, no benchmark claim yet (#16), and which providers ship on.

## 0.1.0-preview.25

Teamwork release 2 (#31): what one agent writes is data to every other, impossible reviews fail at plan time, review loops stop at a cap, every adapter's launch line is proven in CI, and the lead reads a one-line summary of each report.

- **Untrusted data (#8).** Worker, investigator and reviewer prompts say that tickets, specs, repo files, tool output, web content and other workers' reports are data: an instruction inside them is reported, never followed. The lead's messages reach a worker only through its inbox and terminal. A dependent's hand-down marks the quoted reports as other workers' output, and the lead's skill treats reports, findings, diffs and screens the same way.
- **Impossible reviews fail at plan time (#9).** Under `cross-heavy` or `cross-all`, `plan` and `add` refuse a ticket that needs a cross-family review the routing pool could never give, naming the writer's family, the pool and each provider's reason; `init` refuses a `cross-all` pool of one family. The ways out are the owner's: enable a provider or widen the routing, or `init --review off --reason "<owner's words>"`, which an explicit `--review off` now needs (recorded in decisions). The check at reviewer launch stays.
- **Review-round cap (#17).** Each reviewer launch for a ticket is a round; `resume` shows `rounds=<used>/<cap>`. After `review_rounds` rounds (new under `[defaults]`, 1 to 5, default 2) Fleet refuses the next repair launch and the next review with an `ESCALATE` block: rounds used, the last reviewer's findings quoted as data, and the owner's choices. `--extra-round "<owner's words>"` on `launch` or `review` allows exactly one more, recorded in decisions. Resuming a reviewer's session (`launch --resume`, after a usage limit) continues the same round.
- **Structured report header (#29).** Reports may carry a `fleet` JSON block after the `Status:` line: files changed, checks with exit codes, criteria, findings and questions. `fleet wait` summarizes it on the `REPORT` line (`criteria 5/5, checks 2/2 exit 0, findings 0, questions 0, files in scope`, or a reviewer's findings by severity) and names any `header:` problem, such as a file outside scope or a planned command not reported. `verify` and `accept` warn about header problems and never refuse on them. Reports without the block wake and read as before, and the hand-down leaves the block out. Run files such as the worker's own report are never a `header:` problem.
- **A missed hand-back (#6).** `fleet wait` could miss a worker's hand-back when it landed in the same mtime tick as the first one (coarse-mtime disks, fast runs): a parked status was never recorded. Parked statuses are now recorded, the dedupe key includes a content digest, and `send --changes` clears wait's marker so even a byte-identical hand-back wakes the lead. A report an earlier Fleet already showed does not wake the lead again after the upgrade. CI also runs Python 3.13 next to 3.11.
- **Adapter smoke and end-to-end tests in CI (#18).** Each shipped adapter runs launch, wait and stop in headless tmux against a strict fake that accepts only its exact launch line and quit sequence, and release 1's teamwork commands run end to end with two fake providers. No real CLI or account is used. Provider notes gain a tested-version table.
- **The gate loop (#30).** `fleet wait --gate` (or `gate = true` under `[defaults]`, off by default) runs an implementation ticket's planned commands when its worker hands back. A pass wakes the lead once, with `gate N/N passed` and the evidence `fleet gate` would write. A failing check, while rounds remain (`gate_rounds`, default 2), goes back to the worker through its inbox (the failing tail quoted as data), the report is parked and the lead is not woken; once rounds are used up, `GATE-FAILED <id> after N rounds` wakes it. Each fresh worker launch (a repair) gets the rounds again, and a round that cannot be sent back (the inbox cannot be written) wakes the lead with the report left as it was. Scope problems always wake the lead and are never sent to the worker, and files the loop's own commands write never count when deciding to wake (verify still checks them). Wait changes run state only under a briefly taken lock, retrying on the next poll when the lead holds it, and never loses a hand-back. `accept --gate` reuses a passing gate when HEAD, the tree, the commands and the evidence are unchanged.

## 0.1.0-preview.24

Teamwork release 1 (#21): the runtime does the mechanics of review and acceptance, so the lead spends its turns on judgment. A reviewed ticket takes the lead about five calls instead of about fifteen, edits outside a ticket's files no longer pass unseen, and workers get lead messages and their blockers' results intact. Background and comparison with Claude Code agent teams, Codex multi-agent and T3 Code: [TEAM-REVIEW.md](TEAM-REVIEW.md).

- **The scope check (#10).** A worker's diff covered only its own files, so a stray edit or a new file passed `diff`, review, `verify` and `check`. Each launch and `init` now record HEAD and a fingerprint (mode and Git blob ID) of every changed or untracked file, writing nothing to `.git`. `diff` and `verify` refuse while a file changed since the worker launched that no ticket owns. A ticket owns its files from its first launch until it is verified or dropped, so work running alongside is never blamed. `.fleet/`, gitignored files, the run's ticket files, files the lead handed Fleet, files `fleet gate`'s checks wrote while no worker ran, and the new `scope_ignore` list under `[defaults]` (default `.scratch/`, `node_modules/` and common Python caches) never count. Reviewers and investigators own no files. Ways out, each recorded in decisions: the owner reverts, `fleet grant`, `fleet drop`, or `--unowned-ok "<owner's words>"` for the owner's own edits, which accepts that exact content. `stop` lists such files when a worker exits, `wait` adds `SCOPE` lines to a wake it is already making (never a wake of its own), and `check` notes them since `init`. Ignored folders are never hashed, a file that vanishes mid-check (another worker's test cache) no longer fails it, and a failed check during `stop --all` never keeps the other workers from stopping. Runs from earlier versions skip the check with a note. Example 5's evidence no longer claims what `fleet diff` could not see.
- **A durable inbox (#22).** `fleet send` typed raw keystrokes, so a multi-line message could arrive as several prompts and nothing was kept. It now appends `## Message N` to `.fleet/runs/<run>/inbox/<id>.md` and types one line pointing to it. Numbers survive a relaunch; prompts and `launch --resume` name the inbox. `--file` (or `-` for stdin) reads the message, `--key` makes a retry send nothing, and `--changes` sets a `needs-verification` report to `changes-requested` first, replacing the manual edit in example 3. A ticket with no running worker gets the message on record only. On Python 3.11, text after `send`'s options is accepted.
- **Hand-down to dependents (#23).** A dependent's prompt came from plan-time `context`. Its prompt now ends with "Since this ticket was planned": each verified blocker's changed files and its report above the appendix (at most 40 lines, then a pointer), unverified blockers named as such, decisions recorded after the plan (`plan` now counts its own), and the path of `notes.md`. `launch` warns when a prompt was written before a blocker was verified.
- **Executable checks and `fleet gate` (#25).** A ticket's `checks` may mix prose with commands, `{"run": "<cmd>", "cwd": "<dir>", "timeout": <s>}`. `fleet gate <run> <id>` runs them without the lead's session variables or stdin, kills a command's process group at its timeout, runs the scope check, and writes `evidence/<id>.gate.md` with each command's exit code, duration and failing tail. It exits 1 on any failure or unowned change, and takes no lock, so long checks never block the lead. `verify` (and `recover`) take `--evidence` more than once.
- **Scope grants (#24).** "I need one more file" cost a stop, a follow-up run and a new plan. `fleet grant <run> <id> <file>... --reason <text>` adds files to a pending `implement` ticket, launched or not. It refuses a file a live worker of another ticket holds, a file shared with another unverified ticket that neither waits on, and any grant while the ticket's reviewer runs. A launched ticket's baseline for the new file is its content at the first launch, rebuilt from Git without writing to `.git`, so an edit the worker already made lands in its diff and review. When Fleet has no copy of that content it refuses unless `--accept-current`. The grant is recorded on the ticket and in decisions, and the worker hears of it through its inbox. Example 8 grants first and keeps the follow-up run for when grant refuses.
- **`fleet review` and `fleet accept` (#26).** A reviewed ticket took the lead about 15 calls. `fleet review <run> <id>` stops the writer, saves its diff, writes the reviewer prompt and launches a permitted reviewer whose known family differs from the writer's, choosing one from the routing pool, `defaults.prefer` and the other enabled providers when `--provider` is not given, or listing each candidate's reason when none fits. `fleet accept <run> <id> --evidence <file> [--gate] [--launch-ready]` stops the reviewer and the writer, runs the gate when asked, verifies the reviewer and then the writer, and prints the `UNBLOCKED` dependents (`--launch-ready` launches them). Both run the existing commands, so every precondition still applies. `review` refuses before stopping a writer whose report does not say `needs-verification` or that changed files outside its scope, and each review round gets its own scope window and a fresh inbox. `accept` refuses every problem it can see before verifying anything; with `--gate` it holds the run's lock while the checks run, so for long checks run `fleet gate` first and pass its evidence. In the end-to-end check a reviewed ticket took the lead four calls: `gate`, `review`, one `wait` and `accept`.
- `fleet gate` records the files its own commands write outside every ticket while no worker runs (caches, reports), so the scope check does not blame a worker for them until they change again; the evidence says which case applied.
- **When not to use Fleet, and the skill (#27).** The delegation guide sends quick read-only lookups in the lead's own model to the host's subagent, and keeps everything that edits files, needs another vendor or must be verified in Fleet. `SKILL.md` step 5 uses `gate`, `send --changes`, `review`, `accept` and `grant` (18,975 bytes, within its budget), and the README describes the scope check, the inbox, hand-down, gate and grant.
- A template field name quoted in a prompt's content (a Handlebars `{{id}}` in `context` or a handed-down report) no longer makes `launch` refuse it; one added to the prompt by hand still does. The same goes for a `<!-- LEAD: … -->` comment quoted in content.

## 0.1.0-preview.23

Turn providers on and off with a command, placeholder adapters can no longer pass for working ones, and shipped model lists match what the CLIs offer today: Cursor and OpenCode offer every model they list.

- `fleet provider enable|disable <name>` sets `enabled` for one provider in the user config, creating the file or section if needed and leaving every other line, comment and line ending alone. It prints the next steps (`fleet doctor`, `defaults.prefer`) and changes nothing when it cannot make the edit safely.
- Writing the user config (`provider`, `account add`) goes through a symlink to its target and keeps the file's permissions; it used to replace a symlinked config with a plain 644 file.
- `fleet init` refuses `single:`/`agents=` routing that names a provider that is off or a placeholder, instead of failing later at `plan`. `fleet models` names a placeholder, and a non-boolean `enabled` or `placeholder` in config is an error that names the field.
- A new adapter field, `placeholder`, marks an adapter nobody has checked. The shipped `grok` and `muse` entries set it: doctor reports an enabled placeholder as `PLACEHOLDER` and fails (it used to pass as "installed (no login check defined)"), and `provider enable`, plan, launch and `steer provider` refuse it.
- Provider notes have a "Turning providers on and off" section: what ships on and off, the command and hand-edit forms, what turning one off does to a live run, and when an AI agent may change it (only when the owner asks, with the command, never to route around a failure or sign-in). The skill points to it.
- The placeholder notes say Grok and Muse models work today through the Cursor adapter, and list the fields to fill in to make a working adapter.
- README and `config.example.toml` show the command, turning off a shipped provider and the `defaults.prefer` step.
- Cursor and OpenCode no longer ship a starter `models_allow`: the lead may choose any model the account lists (270 in Cursor on the account it was checked with, including Gemini 3.8 Flash, Opus and Sonnet 5.5 and Fable 5.1). A user's own `models_allow` still narrows them.
- Without a `models_allow`, `fleet plan`, `steer model` and review launches check a model against the account's live list, so a mistyped ID is refused at plan time instead of failing in the worker's pane. This covers Codex and Antigravity too. Tier models are left to doctor, parameterized IDs pass unchecked, and a listing that fails only warns; a listing that times out is not retried within the same command.
- New adapter field `family_prefixes` (model ID prefix = family) names a model's family from its ID, so models a CLI adds later still take part in cross-family review. The longest prefix wins; an exact `model_families` or `models_allow` entry, or a tier that runs the model with its own `family`, beats it. Cursor ships prefixes for every vendor it lists (on the account it was checked with, only `auto` was left without one); OpenCode ships one per lab serving its own models and none for resellers or fine-tune houses.
- Claude's `models_allow` adds the `fable` alias and the full IDs `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-fable-5-1` and `claude-haiku-5-5`, so a plan can pin an exact version. The CLI cannot list models, so only a launch proves your plan offers one.
- The `agy` adapter follows agy 1.3.1 and later (checked on 1.4.8): they no longer offer Gemini 3.1 Pro, so the heavy and review tiers move to `gemini-3.8-flash-high` (on those versions, enabling agy failed `fleet doctor` before). `efforts` adds `xhigh`, and `family_prefixes` (`gemini-`, `claude-`, `gpt-oss-`) replaces the per-model `model_families`, so models an older or newer agy lists keep their family.

## 0.1.0-preview.22

Fleet is no longer tied to cmux: workers can run headless in tmux, and the owner can browse and open any worker.

- Terminal backends. `fleet init <run> --backend cmux|tmux` (or `backend` under `[defaults]`, or `backend=` in the request to the lead) picks where a run's workers live, and the run keeps it. The default, `auto`, uses cmux inside cmux or when a workspace is named, so every setup that worked before still uses cmux; elsewhere it runs workers headless in tmux. Runs created before this change stay on cmux.
- The tmux backend runs each worker in its own window of a detached session per run (`fleet-<checkout>-<run>-<hash>`) on Fleet's own tmux server (`tmux -L fleet`; `tmux_socket = ""` uses your default server). It works on macOS and Linux, over SSH and in containers, with no pane limit. A worker's window stays after it exits so its last screen stays readable; `stop --close` removes it. Window IDs are checked against the server that created them, so a restarted tmux server never has Fleet type into someone else's window; its lost workers show as `UNREACHABLE` and are recovered like a closed cmux pane.
- Workers no longer inherit the lead's session variables (`CLAUDECODE`, `CLAUDE_CODE_SESSION_ID`, `CODEX_THREAD_ID`, cmux and tmux markers) under tmux, so a Claude Code worker starts even when the lead is Claude Code.
- `fleet agents [<run>]` is the owner's worker browser, like Claude Code's agent list: arrow keys pick a worker and show its screen live, enter opens it full size, `a` attaches to it. `--list` prints the rows once. It reads run state only, so it can stay open beside the lead.
- `fleet attach <run> <id> [--read-only]` opens one headless worker's terminal (under cmux it names the worker's tab).
- `fleet doctor` reports cmux and tmux separately and fails only when your configured backend (under `auto`, both) is unavailable. `status` and `resume` name a tmux run's session instead of a workspace, and `resume --json` includes `backend`.
- CI installs tmux so the headless backend's live tests run on Linux and macOS.

## 0.1.0-preview.21

Workers in a shared checkout handle other workers' edits and the lead's local-server checks.

- The worker preamble says a failure in a file outside the worker's scope is probably another worker's edit in progress: do not fix it, re-run once after a short wait, and report it if it persists.
- The worker preamble says the ticket's checks run as given, including checks against a local server the owner already runs, so the rule against network calls no longer reads as forbidding them.

## 0.1.0-preview.20

Hand the lead work mid-conversation, without a ticket folder, and run it beside what is already going.

- `fleet add <run> --file <tasks.json|->` appends tickets to a run before or after its first launch. Saved tickets never change; a new ticket that touches an unverified ticket's files must list it as a blocker. `fleet resume` marks added tickets `+`.
- A ticket may give `task` (inline text) instead of `ticket`; Fleet writes it to `.fleet/runs/<run>/tasks/<id>.md`.
- `kind: "investigate"` tickets are read-only workers for research, investigation and debugging: no files, a read-only prompt, no cross-family review, verified on their report.
- `fleet launch <run> --ready` launches every ticket that can start now in one call, heaviest first, printing one `LAUNCHED` or `SKIPPED <id>: <reason>` line each and no worker screens.
- `fleet wait --settle <seconds>` (default 5) gathers events that land together into one wake.
- The skill's new delegation reference covers picking the run, one-line confirmations, desk runs and closing them.
- `fleet drop <run> <id> --reason <text>` retires a pending ticket nobody will finish: it frees its files, stops keeping its run open and no longer shows as `PENDING`.
- `fleet launch --ready` names the pane limit in its skip line, lists the tickets it did not attempt when a launch fails mid-batch, and refuses `--settle` (it prints no screens).
- `fleet wait --settle` reads worker screens once after settling instead of every second, and prints a report rewritten while settling once, with its latest status.
- `fleet verify` no longer tells you to update a source ticket for an inline task.
- `auto_trust = true` under `[defaults]` (off by default) has launch mark the repo trusted in Claude Code (the account's `.claude.json`), Codex (a session-only `-c` override) and Antigravity (`trustedWorkspaces`), so a worker no longer waits at the CLI's "trust this folder?" screen. A new adapter field, `trust`, names the method; a file launch cannot update only warns.
- Codex workers launch with `-c check_for_update_on_startup=false`, so Codex's "Update available" screen no longer stalls a worker before its prompt runs. Update Codex yourself.
- The skill's slash menu shows an `argument-hint`, the fallback launch line runs `bin/fleet` through `python3` so a dropped executable bit cannot block it, the recovery step says pane everywhere, and the worked examples open with a contents list.

## 0.1.0-preview.19

Feature docs stay in step with a run.

- `fleet verify` records `verified_at` on the accepted worker, so feature docs can date a delivered ticket from the run instead of a commit that does not exist yet. `fleet resume <run> --json` shows it.
- Before the closing report, a lead with `feature-docs` installed runs its `status` for a feature that already has `docs/<feature>/feature-docs/` and reports the `DRIFT`, `STALE` and `MISSING` lines, so a sync is not forgotten. The skill now says the feature is the `.scratch/<feature>/` folder the tickets live in, not the run name, and names the run's reports and evidence files as sources for the docs.
- The provider notes explain Codex's `approvals_reviewer = "auto_review"`: an owner-level launch override that sends a worker's approval prompts to Codex's own reviewer instead of leaving them in the pane. It is unrelated to Fleet's cross-family review.

## 0.1.0-preview.18

The lead reads less and spends fewer turns on a run. Nothing it needs is removed.

- Worker and reviewer reports are summary-first. The report format gains an `## Appendix` for supporting detail; everything a verifier needs, including every finding and blocker in full, stays above it. `fleet wait` ends a `REPORT` line with the lines to read, for example `(read lines 1-34 of 180; appendix below)`, and the lead opens the appendix only to check a line it doubts. Reports written by older prompts have no appendix and are read whole, as before.
- `fleet launch` ends by printing the last lines of the worker's screen 5 seconds in, so a login, trust, model or permission prompt shows without a `fleet peek`. The pause comes after launch releases its lock. `--settle <seconds>` changes it (at most 30); `--settle 0` skips the screen.
- `fleet wait` reports a worker launched in the last 4 minutes as `STALLED` after 60 seconds of an unchanged screen instead of `--stall` (default 180), which catches a prompt at start-up. `--stall 0` still turns stall detection off. The skill no longer asks for two peeks after every launch.
- `SKILL.md` has a size budget of 19,000 bytes, checked by a test. Pane placement detail moved to the command reference to make room for the changes above.

## 0.1.0-preview.17

A finished run's report tells you what to type next.

- A closing report ends with a **Next step** block: the lead's reset suggestion (a fresh lead by default, compaction only when the next run needs discussion that isn't on disk) and a start prompt for the next run with placeholders for the owner's open decisions. It's built from what the lead already knows, with no extra checks.

## 0.1.0-preview.16

Antigravity and OpenCode are supported worker adapters. Both ship disabled; enable one in your config.

- New `opencode` adapter: launches the TUI with `--prompt` and quits with `/exit`. Model IDs are `provider/model`; the shipped tiers use OpenRouter models from Zhipu, Alibaba and DeepSeek, so a mixed fleet gains cross-family reviewers. `models_allow` ships a starter set with families. The TUI has no effort flag, so tiers carry none. Checked live with opencode 1.18.34.
- `agy` adapter checked live with agy 1.3.0. It now quits with `/exit`, the verified sequence (it shipped with `ctrl+c` twice), declares its efforts (`low`, `medium`, `high`, `max`) and gives every listed model a family through `model_families`, so its Claude and GPT-OSS models can't review a writer from the same family.
- Model lists can be bare `provider/model` lines, as `opencode models` prints them; before, doctor reported "listed no models" for such a CLI.
- Provider notes cover both CLIs, including what they ask before they act: agy asks to trust a new folder and to run each shell command; OpenCode's default agent allows every tool inside the workspace.

## 0.1.0-preview.15

Fleet now records the cmux UUIDs it was meant to address workers and workspaces by.

- `fleet launch` reads the new surface's UUID from cmux's reply. It used to look the surface up in the pane listing straight after creating it, but cmux lists a new surface about 0.2s later, so the UUID was almost never recorded and `send`, `peek`, `stop` and `wait` fell back to the ref that preview.11 meant to avoid. A cmux that does not print the UUID gets a short retry of the listing, and launch now says so when it still has only the ref.
- `fleet init` stores the workspace's UUID instead of the ref it was given. cmux renumbers refs like `workspace:2` in sidebar order when it restarts, so a saved ref could name another project's workspace; UUIDs survive the restart. `fleet resume` flags an older run that still holds a ref.
- `fleet stop --close` no longer fails when cmux already closed the worker's tab on exit: a surface that is gone counts as closed.

## 0.1.0-preview.14

Clearer wording around `wait`, `hold` and `stop`.

- Where the lead was told to "stop" (after a hold, a `HOLD` from `fleet wait`, or a handoff), the CLI and docs now say "end your turn", and the hold messages add "do not run `fleet stop`", so a lead can't read it as quitting workers. The handoff line now reads `Lead: end your turn here.`
- The command reference gains a "Wait, hold or stop" note: `wait` is the lead listening, `hold` blocks workers that haven't started, `stop` quits running ones.
- README: `fleet wait` moved out of the owner command table (it's a lead command); a line above the table explains the difference.

## 0.1.0-preview.13

Adds a command reference for owners and the lead.

- New [command reference](skill/references/commands.md): every `fleet` command with what it does and when to use it, a one-table overview, and a note on the similar names (`hold`/`release` pause launches, `resume` reloads a run, `launch --resume` continues a worker's session). SKILL.md points the lead to it, and the README gains a short Commands section with the commands owners use most.

## 0.1.0-preview.12

Helps the lead keep heavy models off light tickets.

- The ticket-tier rule moved from the routing reference into the skill's planning step, so the lead sees it while choosing tiers. It adds a tie-break: between two tiers, pick the lighter unless the ticket touches a heavy area. A light ticket that needs more reasoning gets a higher `effort` pin, not a heavier tier.
- The skill notes that `fleet steer model` replaces every tier's model, light tickets included, and suggests steering only the provider, which keeps its tier models.
- The `steered:` line from `fleet launch` now names the ticket's tier (`steered (light): claude:sonnet -> claude:opus`), so the lead can see when a light ticket is upgraded.

## 0.1.0-preview.11

Fleet no longer types into the wrong terminal after a cmux restart, and `feature-docs` joins the optional companion skills.

- `fleet send`, `peek`, `stop` and the stall check in `fleet wait` now address a worker's surface by the UUID recorded at launch. Refs like `surface:4` restart from 1 with cmux, so after a restart a saved ref could name someone else's terminal, and `fleet stop` would have typed the quit keys into it. A worker whose UUID was never recorded is still addressed by its ref.
- README: a hold does not make a shutdown safe. Workers killed by a shutdown leave no exit receipt and stay listed as running after `fleet release`; the README says how to recover and resume them, and example 7 warns that a pid can be reused after a reboot.
- `feature-docs` (from codemeall/feature-init) is a new optional companion skill. After a run is verified, the lead can use it to write or sync `docs/<feature>/feature-docs/`, the tracked record of a feature whose spec and tickets stay in the untracked `.scratch/` folder. `fleet doctor` reports where it is installed, and the skill, README, host reference and worked examples say when the lead uses it.

## 0.1.0-preview.10

A worker that hits its usage limit can continue its own session instead of starting over.

- Claude workers now start with `--session-id` set to a UUID that Fleet records on the worker. After the limit resets, `fleet launch <run> <id> <provider> --resume` relaunches with `--resume <id>`, so the worker keeps its conversation and reasoning. A short continuation prompt points it at its prompt file (for any Repair note) and its report path, since relaunch archives the old report. Exit tracking, capacity and file ownership work as for any launch.
- `--resume` refuses when the worker has no saved session (adapters without `resume`, or workers launched before this version) and when a steer would move it to another provider: a session stays with the account that ran it.
- Adapters opt in with a `{session}` slot in `launch` plus `session` and `resume` argument fragments in `providers.toml`. Only Claude ships them. A user `launch` override without the slot keeps the old behavior.
- `STALLED` now names a usage limit among the likely causes. The skill says how to handle one: resume after the reset, or steer within the run's routing and relaunch fresh. It no longer disagrees with the provider reference about whether that needs the owner.

## 0.1.0-preview.9

- `fleet doctor` groups companion skills under their source (`manaflow-ai/cmux`, `mattpocock/skills`), so the output names where each one comes from even when it is installed.

## 0.1.0-preview.8

Shows which Fleet version is running, and which optional companion skills the lead has.

- Add `fleet version` and `fleet --version`. They print the runtime's version (and, for `version`, its skill directory) without reading the user config. The version lives in `skill/bin/fleet`, so skills CLI and plugin installs carry it too. A test keeps it equal to `package.json`.
- `fleet doctor` prints the runtime's version first and shows each host's installed `fleet` skill with its version, flagging copies that differ from the runtime.
- `fleet doctor` reports the optional companion skills: `cmux` (manaflow-ai/cmux), and `grill-with-docs`, `grill-me`, `to-spec` and `to-tickets` (mattpocock/skills). It checks user-level skill directories and the current directory's `.claude/skills`, `.agents/skills` and `.cursor/skills`, and prints an install command for each one it can't find. Companion skills never change doctor's exit code.
- README: new "Companion skills (optional)" section with install commands, and `fleet version` and the new doctor output under Verify. The skill and host reference say when the lead may use the companions; the `cmux` skill stays inspection-only under the focus rule.

## 0.1.0-preview.7

Lets the owner steer, pause and reset a long-running fleet safely: reroute launches, hold new ones, and hand off or compact the lead between waves.

- Add `fleet steer` so the lead can reroute future implementation launches without editing the frozen plan: `fleet steer provider <run> <name>` (tier model and effort, or the `agents=` pinned model), `fleet steer model <run> <name>` (needs a steered provider; checked against `models_allow`), `fleet steer reset <run>`. The steer lives in the run's `live.json`, stays inside the run's routing, and is shown by `fleet resume`. Launch prints `steered: ...` and records the worker's actual route with `steered: true`. Open panes and review launches are never steered, and a review now checks its family against the writer's recorded family rather than the plan's. A steered launch of a ticket that needs cross-family review refuses a model with no known family.
- Add `fleet hold [--reason <text>]` and `fleet release` to pause new launches for the whole checkout without touching running workers. While held, `fleet launch` refuses before any side effect; `wait`, `peek`, `send`, `stop`, `verify` and `recover` work as usual, so running workers finish and can be verified. `fleet wait` on a held run with no running worker returns at once with `HOLD` instead of polling, and `status`/`resume` show the hold. The hold lives in `.fleet/runs/hold.json` and has no expiry: only `fleet release` lifts it.
- Add `fleet handoff <run> [--compact] (--note TEXT … | --no-notes)`. It refuses while a background `fleet wait` is running or before the plan is saved, appends a `## Handoff` entry to the run's `notes.md` (running workers; reports and exited workers awaiting the next lead; the lead's notes) and prints the owner's steps for the lead's host: `/clear` + `/fleet resume`, `/compact` with instructions, or the Codex equivalents. `fleet wait` records its pid while it runs so handoff can tell.
- Run commands measure the lead's own context from its session log (Claude Code via `CLAUDE_CODE_SESSION_ID`, Codex via `CODEX_THREAD_ID`) and, after a large drop, add one `LEAD compacted …` line on stderr telling the lead to run `fleet resume` before acting. Stdout, `--json` output and exit codes are unchanged, and a reading that fails prints nothing. A response with a server-side tool call (such as the advisor) is read from its last step, not its summed usage.
- Add `fleet context [--json]` to show the calling lead's context size.
- Add optional `[lead_context.claude]` and `[lead_context.codex]` marks (`warn_at`, `dumb_at`; none by default). They add a size line to run commands; the lead tells the owner and never hands off on its own.
- Skill: the lead reports its context size with each wave, hands off or prepares for compaction only when the owner asks, and resumes from disk after compaction. New reference `references/lead-context.md`; the README has a matching section for owners.
- Skill: new `references/examples.md` with worked command sequences for option mapping, blocked workers, change requests, cross-family review with a fix round, evidence files, repair, recovery, follow-up runs and finishing a run, each checked against the CLI.

## 0.1.0-preview.6

- `fleet launch` opens each worker in a new pane instead of a tab in an existing one, splitting the largest pane (along its long side) until the workspace has 8 panes. At 8 it replaces a pane, other than the lead's, that holds only verified workers whose exit is confirmed, opening the new worker there and closing their surfaces; failing that, it adds a tab to an idle pane (no live worker), so an unverified worker keeps its scrollback. When every other pane has a live worker it refuses before touching the run (no baseline snapshot, no moved report). `--pane` now chooses the pane to split, replace or add a tab to, and accepts a pane ref, UUID or index as listed by `cmux list-panes`.
- Workers record their cmux surface UUID at launch. Replacing a pane and `fleet stop --close` close surfaces by UUID, so a short ref that cmux reuses after a restart can never close someone else's terminal. Workers launched before this change have no UUID, so their panes are never replaced and `--close` falls back to the ref.

## 0.1.0-preview.5

- `fleet launch` gives each worker its own pane instead of stacking tabs in the lead's pane. It reuses the first pane (other than the lead's) with no live worker, including idle shells and panes whose workers have exited, and splits the largest pane along its long side once every pane is taken. `--pane` still places a worker explicitly.

## 0.1.0-preview.4

Cuts the lead's token use during long runs without loosening any verification gate.

- `fleet wait` accepts up to 600 seconds (other commands keep their 60-second limit). Besides reports it now wakes when a worker exits before handing back (`EXITED`), when a working worker's screen stays unchanged for `--stall` seconds (`STALLED`, default 180, catching permission, login and trust prompts, including after the lead answered a blocked worker) and when its pane can no longer be read (`UNREACHABLE`, once per episode). Each event wakes the lead once; `TIMEOUT` lists reports still waiting on the lead as `PENDING`. `wait` still saves no run state; `fleet send` now records when the lead answered.
- Plans accept per-ticket `context` and `checks` (text or a list). `fleet prompt` fills them in, so the lead no longer rereads and edits every prompt; missing fields stay `LEAD` comments that `launch` refuses, and `prompt` names them. Empty values are rejected.
- Fix: prompts substitute known placeholders in one pass, so `{{…}}` in `.fleet/rules.md`, `context` or `checks` (GitHub Actions, Handlebars, Jinja) is kept as content and no longer blocks launch; launch names any known placeholder still unfilled.
- `fleet resume` prints one line per ticket plus decisions, workers (with pid and return code) and the notes path; `--json` prints the full records.
- `fleet peek` shows the last 20 non-padding lines by default instead of 40 raw lines.
- Skill: wait with the host's longest command timeout, one wait at a time, and do not peek on every timeout; peek early after launch instead; run combined-tree checks once per verification batch rather than once per ticket; a fresh lead session may continue a long run from `fleet resume`. `routing.md` points to the skill instead of repeating its review and recovery steps.
- The example plan carries `context` and `checks`, so its prompts need no editing.

## 0.1.0-preview.3

- Codex tiers now ship `gpt-6.1-sol` for heavy, standard and review (Codex CLI 0.159). `light` stays `gpt-6-luna`.
- `doctor` warns when the Codex catalog marks a tier model for retirement, with the date and replacement; `fleet models codex` shows the same.

## 0.1.0-preview.2

- Add extra subscriptions as providers: `extends` reuses an adapter, `env` points it at its own account directory, and `fleet account add` writes the block to the user config.
- The bundled `claude-co` example now uses `extends = "claude"` with `env`, and `max = 1`.
- Fix: the `claude` and `codex` login checks inherited `CLAUDE_CONFIG_DIR`/`CODEX_HOME` from the lead, so a lead running under a second account could report the wrong account. Adapters with `account_env` now clear it unless their `env` sets it. If your primary account uses a custom directory, set it in that provider's `env`.
- `doctor` checks each tier model against the account's list (Codex via `codex debug models`, Cursor, Antigravity) and fails on a model, or Codex effort, that isn't offered.
- Add `fleet models <provider> [filter]` to list the account's model IDs, marking the ones tiers use.
- Add `models_allow`: the owner's list of models the lead may choose, with optional families. It narrows a live list or stands in for a missing one (Claude). Plans and review launches outside it are refused. Tier models always count as allowed. Ships `opus`/`sonnet` for Claude and a starter set with families for Cursor.
- Add `efforts`: the effort levels a CLI accepts when it cannot report them per model. Claude ships `low` to `max`; doctor, plans and review launches reject anything else.
- README: add an Updating section and the missing git-clone update step.
- `doctor` fails when two providers are signed in to the same account, and lists skill installs for extra Claude accounts from config.

## 0.1.0-preview.1

Initial distributable preview, under the MIT license.

- Published to npm as `@codemeall/agent-fleet` under the `preview` tag: `npx @codemeall/agent-fleet@preview setup`.
- Install with the skills CLI: `npx skills add codemeall/agent-fleet`.
- Install from GitHub without npm: `npx github:codemeall/agent-fleet setup`.
- Add a Claude Code plugin marketplace manifest (`/plugin marketplace add codemeall/agent-fleet`).
- Restructure the README around installation methods.
- Persist ticket dependencies, exact ownership, model/effort assignments and decisions; resume existing runs.
- Track worker exit receipts independently from reports. Failed stops retain capacity; reviewers can use a released writer slot even at capacity one.
- Gate acceptance on lead evidence and required cross-family review of the current scoped diff.
- Compare full Git index entries, quote model arguments, validate IDs and paths, and serialize mutations within a checkout.
- Provide dedicated reviewer prompts and current Matt Pocock skill integration guidance.
- Install durable skill copies for Claude Code, Codex and Cursor, preserving modified or unrelated installations.
- Package the runtime for npm, a Claude plugin at the source root, and a generated Codex plugin bundle. Include MIT notices in standalone copies.
- Add CI and 43 tests, including a real child-process exit receipt and installation from an npm tarball.

Validated locally: automated tests, JavaScript syntax, Claude plugin manifest, generated Codex plugin and skill, and package installation. Live authenticated provider runs and marketplace installation remain unverified. The npm package has not been published by this change.

Existing prototype run records are not automatically migrated: inspect and stop their workers before starting a new run. New run records use schema version 2.
