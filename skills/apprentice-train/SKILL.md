---
name: apprentice-train
description: >
  Use when a user is ready to fine-tune a small model, asks what training
  needs, wants to migrate off OpenAI fine-tuning, or asks about drift: says
  "fine-tune", "distill", "train a small model", "LoRA", "train --local",
  "train --cluster", or asks how many rows training takes. Local MLX training
  on Apple silicon is the path that works; hosted GPU training is not shipped
  yet. For a user still deciding whether a cheaper model could work, use
  apprentice. Delegate recording calls and prompt optimization to
  apprentice-capture (which tells the user data goes to runapprentice.com and
  waits for an explicit yes). Delegate serving, cluster export, and opt-in
  traffic routing to apprentice-deploy. Do not add capture yourself.
license: MIT
compatibility: Python 3.11+ (runapprentice[local] >=0.4.5), Apple silicon Mac (M-series, native ARM Python)
metadata:
  sdk_version: ">=0.4.5"
  docs_mcp: "https://docs.runapprentice.com/mcp"
---

# Fine-tune a small model

Training is the second half of the product. Run `apprentice doctor --json` first to check
native ARM Python, `mlx-lm`, memory, and API key status without changing anything.

## Gold only and training rights (hit this first)

Training reads **trainable gold rows only**: human-verified rows whose answers are allowed
to train a model. Silver counts for prompt optimization and never for training.

| Path | Rows needed |
|---|---|
| Hosted optimize | 20 verified (gold + silver) |
| Local training (`--local --data`) | Enough rows in your CSV to fill a batch after the held-out split (treated as gold) |
| Managed local training (console-gated) | Trainable gold rows plus a held-out gold test split (checked by the server gate) |
| Hosted GPU training | Not shipped yet (do not send a user to `client.train(task)`) |

**Critical rule (`provider_answers_not_trainable`):** Recorded frontier-provider answers are
**test-only**. They verify quality in the held-out eval gate and optimize prompts, never supply
fine-tuning targets. Trainable gold rows today come from two sources:

1. **Customer-supplied uploads** (uploaded CSV or OpenAI fine-tuning JSONL converted to `input,output`, or passed directly via `--data`; excludes `history_import` uploads).
2. **Human corrections of customer uploads** (a reviewer edits an uploaded pair in the review queue).

Captured traces (`source="trace"`), human edits of captured traces (ancestry walks back to the
trace), doc-generated drafts (`source="synthetic"`, currently written by a frontier model), and
history imports are all excluded from fine-tuning, even after human verification. Clean customer
inputs remain yours; only provider outputs and edits derived from them are blocked.

Read `references/training-data-sources.md` when a user hits `provider_answers_not_trainable`
or is migrating from OpenAI fine-tuning (self-serve training cutoff: December 15, 2026).

Calls captured from a JavaScript or TypeScript app land as raw rows too and follow the same
review and Python CLI training path. There is no JavaScript training command.

Do not auto-approve rows to gold. Gold means a human checked it.

## Local training on Apple silicon

Hosted GPU training is not shipped yet: `client.train(task)` raises `NotImplementedError`
because no hosted GPU trainer is configured. Tell the user plainly and use local Mac MLX
training instead.

Local training is free and runs on the user's own Apple silicon Mac via `mlx-lm`:

```bash
apprentice train <task> --local --data examples.csv
```

Or from Python:

```python
client.train_local("duplicate-search", data="examples.csv")
```

The default base is `Qwen3.5-4B` (`mlx-community/Qwen3.5-4B-OptiQ-4bit`, Apache-2.0), LoRA
fine-tuned. Managed captured runs also support `--base qwen` or `--base gemma` (Gemma 4 E4B).

Add `--cluster` on a managed run (`apprentice train <task> --local --cluster`) to also export
a checked `llama.cpp` GGUF bundle (including keep-or-pass classifier heads `head/head.npz`)
before the test and score it on the same test rows (requires `llama-server` on `PATH`;
generated tool runs with an action head still return `bundle_head_pending`).

### Running it as an agent

A run can take an hour, longer than your command timeout. Never run it in the foreground.
Needs `runapprentice` 0.4.5 or later (check latest with `pip index versions runapprentice`).

1. **Ask the user how much memory training may use, before you start.** Their Mac is theirs,
   so they choose; do not pick silently. Show them this:

   > Training can use a little or a lot of your Mac's memory. All three choices make the
   > same model with the same quality.
   > - **Low**: uses the least memory, so other apps stay usable. Best for Macs under 64 GB.
   > - **Medium**: uses more memory. For Macs with 64 GB or more.
   > - **High**: uses the most memory. For Macs with 96 GB or more.
   > - **Auto** (default): picks for this Mac's memory.
   >
   > Any choice keeps the GPU busy, so games and video editing will be slower while it runs.

   If they say auto or do not mind, omit `--effort`. Otherwise pass `--effort low|medium|high`.
2. Start it detached with JSON output:
   ```bash
   apprentice train <task> --local --data examples.csv --detach --json
   ```
   Useful flags: `--keep-awake` (prevents idle sleep), `--fresh` (ignore prior checkpoints),
   `--epochs N` (1 to 100 passes). Control a live run with `apprentice pause <task> --json`
   and `apprentice resume <task> --json`.
3. Hand back `watch_command` (`apprentice logs --follow <task>`) and `console_url` (when an
   API key is set). Stopping `logs --follow` does not stop training.
4. Poll with `apprentice local-status --json <task>` and report one plain line:
   "Training is 49% done, about 27 minutes left."
5. When `state` is `completed`, report the score, `adapter_path`, `serve_command`, and
   `request_note`. When `failed` or `stopped`, quote `message` and `remediation`.

Errors on stderr carry `code`, `retryable`, and sometimes `remediation`. Exit code 4 with
`code: "busy"` means another run from this user account holds the GPU: report which task
holds it and wait. On `code: "out_of_memory"`, offer `--effort low`.

**`--effort` sets memory use, not quality.** All tiers train the same model on the same
examples for the same passes. Do not promise a higher tier is faster.

Run history: `train --local` reaches the console when an API key is set, and never otherwise.

## Reading the result

The number that matters is the held-out score, not the training loss. Managed runs are scored
by the server eval gate against the user's current frontier setup on held-out gold rows.

Never promise the small model wins. The eval decides on the user's own data.

## Promotion and takeover

Once a managed run passes the eval gate, activating the model publishes a route policy
(starting at a canary percentage such as 5%). Apps that wire opt-in SDK routing
(`wrap(..., route=True)` for OpenAI or `route(...)` for LangChain) follow that policy,
protect calls with a local circuit breaker, and fall back to the frontier model on errors or
rollback. Activation alone does not change an app that has not wired routing.

## Drift, once a model is live

Capture (only after explicit user consent via `apprentice-capture`) records calls; feedback
records whether replies worked and feeds the console's Drift view. The retrain trigger is a
real drop in quality on live traffic, not a calendar date. Do not add capture or feedback from
this skill.

## Serving and routing

Once a fine-tune passes its eval, delegate serving, Kubernetes export, and opt-in routing to
`apprentice-deploy`.
