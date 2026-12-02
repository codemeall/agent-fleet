# Routing and review

For parameterized model IDs containing commas, select `single:<provider>` and set `model` in the JSON plan. The conversational `agents=` shorthand is comma-separated and cannot represent commas inside an ID. Quote the same full ID when passing `launch --model`.

The lead chooses assignments; Fleet enforces the saved plan. Persist the routing mode with `init --routing` and every ticket assignment with `plan --file`. An omitted provider, tier, model, effort or family at launch takes the saved assignment. A value you pass must match it.

| Mode | Pool |
| --- | --- |
| `auto` | Enabled, authenticated adapters in `defaults.prefer` order |
| `single:<provider>` | Only the named adapter; tiers still select models |
| `agents=<provider>[:<model>],...` | Only listed adapters, with the listed model overriding tier models |

An unavailable explicit choice is a blocker to explain, not permission for a silent substitution. `prefer` is an editable ordering, not a claim about price, subscription quotas or model quality. All selected models must be checked against the account's availability.

## Ticket tiers

The plan step of the skill says when to use `heavy`, `standard` and `light`. `review` is for a dedicated read-only review of a writer's captured diff.

Some tiers run the model the owner's own CLI is set to (`follow = "cli"`: Claude's `heavy` and `review`, Codex's `heavy`, `standard` and `review`), so the model behind a tier differs between machines. `fleet doctor` shows what each tier runs here; plan by tier and let the config choose, and name a model only when the owner asks for one ([keeping models current](providers.md#keeping-models-current)).

Take consequential work first, balance ready providers without exceeding global or provider caps, and queue remaining tickets. Never raise caps merely to avoid waiting. Waves require satisfied blockers and disjoint exact file scopes (a worktree run allows overlapping files). A `needs-verification` report does not free a slot: the process must exit.

## Warm workers

A warm worker takes a follow-up ticket in the session that did an earlier one, so it does not reread the same repo instructions, spec and code. Plan it with `"after": "<id>"`, or launch with `--after <verified-id>` ([warm workers](commands.md#warm-workers)).

Keep a worker warm when:

- the follow-up is `light` or `standard`, and works in the same files or area as the earlier ticket;
- both tickets run on the same provider, model and effort, on an adapter that can resume (Claude);
- the run is shared, not a worktree run.

Start fresh instead for heavy work, for a different area, and when launch warns that the earlier session is past `warm_context_tokens` (150000 by default): context only grows, and answers degrade well before the window is full.

`warm_max` (default 4) caps the tickets one session takes, the first included. Claude Code's docs suggest 5–6 tasks per teammate; the cap stays below that because each ticket also brings its prompt, checks and review fixes. Past the cap, start the next ticket fresh; it can start a new chain.

A warm ticket still waits for the earlier one to be verified, and its reviewer is a separate session, as for any ticket. If its resume fails, relaunch it fresh without `--after`.

## Model family and review policy

`cross-heavy` (default) requires a different-family reviewer for each heavy implementation ticket. `cross-all` requires one for every ticket; `off` means lead verification alone. Record the chosen mode at run creation.

Family follows the resolved model, not the CLI. Use exact model-family mappings, matching tier metadata or the adapter's vendor prefixes (`family_prefixes`); a known single-family adapter can supply its family as a fallback. Mixed adapters require known model metadata. Use an explicit, accurate `family` in the plan or `--family` where necessary: only for a model the config puts in no family, since Fleet refuses one that contradicts what the config knows. Never invent a family solely to pass the gate.

If the allowed pool cannot provide a known different-family reviewer, tell the owner before implementation. Fleet checks this before any worker launches: `init` refuses a `cross-all` run whose routing pool could review no writer (and warns under `cross-heavy`), and `plan` and `add` refuse each ticket whose required review no provider in the pool could give, using the same test as `fleet review` without capacity. The error names the writer's family, the routing and each provider's reason. The two ways out are the owner's: enable another provider or widen the routing (a new run with `--routing`), or explicitly choose `fleet init <run> --review off --reason "<owner's words>"`. Init refuses `--review off` without `--reason` while the config asks for review, and records the reason in the run's decisions; never silently downgrade the review policy. `fleet review` still checks again when the reviewer launches. In particular, a second Claude account remains Anthropic, while two Cursor models may belong to different families.

The review sequence is in the skill's review and accept step. Review-only is a prompt contract in a shared checkout, not a security sandbox: inspect for unauthorized changes. Dependents remain blocked until the writer is verified.

Under `acceptance = "strict"`, the default for new runs, accept also refuses a ticket whose latest review lists an open high or medium finding, until a re-review no longer lists it or you accept the writer's rebuttal with `--accept-finding F<n> "<why>"`; only the owner's words accept it regardless ([the quality bar](commands.md#the-quality-bar)).

## Fan-out

`fanout` on an `investigate` ticket runs one investigator per model family on the same question ([plan](commands.md#fan-out)). Use it only for heavy or uncertain questions: a hard bug with competing hypotheses, a design question where one model's blind spot would be costly, or a finding you would otherwise doubt. It multiplies cost: each entry is a full investigator session, plus a judge when you launch one. For a routine question, one investigator is enough.

Each entry must resolve to a different known family, inside the run's routing and within `permission_ceiling`; plan refuses otherwise, as it refuses a review no provider could give. Two models of one mixed adapter count as two families only when their families are known and differ. When the reports differ, read them first; `fleet judge` adds a judge from a family none of the investigators ran on, or the lead's own when none is left, and says so.

## Best of two

`fanout` on an implement ticket, in a worktree run, has two writers from different families do the same ticket, each in its own tree; you keep one diff ([best of two](commands.md#best-of-two)). It doubles the writing cost: two full writer sessions, two gates, plus a judge. Only one diff is kept, so half of that work is set aside.

Use it only for heavy or uncertain changes:

- a change where a wrong approach is costly to find late, such as a concurrency fix, a migration path or a security check;
- a design the ticket leaves open, where seeing two working answers side by side beats arguing about one;
- code where one family has failed before, or where you would otherwise doubt the first diff.

Skip it for light and standard tickets, for changes with one obvious shape, and for shared runs. For a heavy ticket with one sound approach, [plan first](#plan-first) or a cross-family review costs less. Best-of-two takes no `plan_first`.

Pick the two families you trust most for the code. When the review mode requires review, the judge is the review of the diff you keep, so it must be of another family than the kept writer. With only two families available, the judge may share one writer's family: then it can stand as the review only for the other writer.

## Plan first

`"plan_first": true` has an implement ticket's worker write its approach (files, interfaces, test plan, risks) and wait for your approval before it edits anything ([plan first](commands.md#plan-first)). Reading a 40-line plan costs far less than reviewing a wrong diff and a repair round.

Use it for:

- heavy tickets, where a wrong approach wastes a whole implementation and its review;
- uncertain tickets: a design choice the ticket leaves open, an interface other tickets depend on, or code the worker has not seen.

Skip it for light and routine standard tickets: the wait for approval costs a lead turn and the worker's idle time. `plan_first = "heavy"` under `[defaults]` turns it on for every heavy implement ticket; a ticket opts out with `"plan_first": false`.

Approve a sound plan yourself with `fleet approve`. Add `--review` when the plan itself is the risk: a reviewer from another family reads it while the writer waits, so it needs a free slot beside the writer. Fleet never approves a plan on its own, and supervise only wakes you with `PLAN`.

## Steering

When a provider is failing, rate-limited or a poor fit mid-run, steer future implementation launches instead of rewriting the plan:

- `fleet steer provider <run> <name>` moves future implementation launches to that provider, at the tier's model and effort (or the model pinned by `agents=`). It must be inside the run's routing.
- `fleet steer model <run> <name>` then picks that provider's model; it must pass `models_allow`. It replaces every tier's model, light tickets included, so prefer steering the provider alone.
- `fleet steer reset <run>` returns to the plan's routing.

Omit the route, or pass the plan's provider and tier: `fleet launch` applies the steer, prints `steered (<tier>): …`, and records what the worker actually ran. Open panes and reviews are never steered, so cross-family review checks the writer's actual family. `fleet resume` shows an active steer.

A worker on a usage limit usually shows as `STALLED`; `fleet peek` confirms it. Stop it, then either relaunch after the reset with `--resume`, which continues the worker's own session (same provider, adapters with `resume` such as Claude), or steer within the run's routing and relaunch fresh with a Repair note (examples 6). A usage limit is not a permission denial: steering inside the run's routing needs no further approval. When neither is possible, tell the owner.

## Reading fleet usage

`fleet usage` shows how each provider, model, tier or role did across runs ([usage](commands.md#usage)). Use it to propose a routing change to the owner, never to make one on your own. It never changes routing by itself, and nothing in Fleet reads it.

- **Low first pass at a tier:** a model whose `light` tickets often need a repair, a gate round or changes should move up a tier (its `light` tickets to `standard`). One that passes nearly every `standard` ticket first time may take more of them at `light`.
- **Many gate rounds:** the worker hands back before running its checks. Name the check commands in the prompt, or move the work up a tier.
- **Many findings per round:** the writer misses what reviewers catch. Move its heavy work to another model, or turn on [plan first](#plan-first). Few findings and many review rounds point to rebuttals: read the reviewer's reports before blaming the writer.
- **Repairs without findings:** relaunches after crashes or a lead's Repair note. Read the run's decisions before drawing a conclusion.

Read small numbers with care: a group with three tickets says little, and `--all` mixes runs with different tickets and settings. Drops are listed apart and count as neither a pass nor a fail. Unknown tokens are unknown, never cheap: compare tokens only between groups whose counts are known.

## Failures and plan changes

Before any worker launches, record an unavailable adapter and any owner-authorized substitution in the plan's decisions and update assignments explicitly. After the first launch, follow the skill's rules for follow-up runs, repairs and recovery (steps 5 and 6).

Never change providers to circumvent a permission denial. Work requiring installs, secrets, network access or infrastructure changes falls outside the default worker contract; isolate and ask the owner to handle or explicitly authorize it separately.
