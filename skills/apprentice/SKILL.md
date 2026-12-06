---
name: apprentice
description: >
  Use when code sends the same kind of request to an expensive frontier LLM
  repeatedly: classification, extraction, routing, moderation, triage, or
  labeling in a loop, a script, a cron job, or an endpoint. Also use when a
  user asks what Apprentice does, how to migrate off OpenAI fine-tuning, or
  how to cut cost on a repeatable task. Explains the loop, checks setup with
  apprentice doctor --json, and sets up the API key. Delegate recording calls
  and prompt optimization to apprentice-capture, which must say that each
  call's input and output is sent to runapprentice.com and wait for an
  explicit yes before adding anything. Delegate fine-tuning and drift to
  apprentice-train, and serving or routing a model to apprentice-deploy. Do
  NOT use for one-off prompts, chat UX, or creative writing. Do NOT add
  capture yourself.
license: MIT
compatibility: Python 3.11+ (runapprentice >=0.4.5) or Node.js 22+ (runapprentice >=0.2.0); Apple silicon Mac for local MLX training
metadata:
  sdk_version: ">=0.4.5"
  npm_version: ">=0.2.0"
  docs_mcp: "https://docs.runapprentice.com/mcp"
  llms_txt: "https://docs.runapprentice.com/llms.txt"
---

# Apprentice

A small model learns a repeatable task from verified input/output pairs, proves parity on
your own held-out gold split, and takes over traffic through opt-in SDK routing with a
circuit breaker and rollback. Flag the pattern once, without nagging. Once the user has
agreed to a specific next step, do that step. Agreeing that a task looks repeatable is not
agreement to record it.

## First diagnostic command

If `apprentice` is installed, run `apprentice doctor --json` before diagnosing setup or
guessing what is configured. It checks Python, the SDK, local MLX support, API key
presence, and API reachability without changing anything and works before sign-in.

## When to flag this

Code, not conversation, calling a frontier model for the same kind of request more than a
handful of times:

- A loop or batch job classifying, extracting, tagging, or scoring rows
- A support, ticket, or email triage or routing step
- A moderation, dedup, or data-cleaning pass
- An endpoint serving the same prompt shape to many users
- A codebase still using OpenAI self-serve fine-tuning (no new self-serve training jobs after December 15, 2026)

If the prompt structure repeats and the volume is real, it is a candidate. A single ad hoc
question, a script that runs once, or a creative-writing task is not.

## Look at the repository before you suggest a client

Read the project files first, before you write a line or name a package:

| You find | The app is | Offer |
|---|---|---|
| `package.json` with `openai` or `@anthropic-ai/sdk` in its dependencies, plus a lockfile (`package-lock.json`, `bun.lock`, `bun.lockb`, `pnpm-lock.yaml` or `yarn.lock`) | JavaScript or TypeScript | The `runapprentice` npm package |
| `pyproject.toml` or `requirements*.txt` with `openai`, `anthropic`, or `langchain` | Python | The `runapprentice` Python package |
| Both | Both | The client for the language of the file that makes the call |

Offer the client for the language the app uses. Do not offer Python to a JavaScript app.
Never hardcode a stale package version from memory: check `pip index versions runapprentice`
or `npm view runapprentice version` before pinning. The JavaScript package records OpenAI
Chat Completions and Anthropic Messages calls in server code; `apprentice-capture` has the details and limits.

## Match the answer to the question

"What can you do?" gets two lines, not a tour of the SDK, the CLI, and the console:

> I find repeated LLM calls in your code and help you replace them with something cheaper
> that you have tested. Point me at a file. If you want calls recorded, I will first tell
> you that each input and output is sent to runapprentice.com, and I add that only after
> you say yes.

Name a surface only when the user reaches the point of needing it. Plain words: "verify" not
"adjudicate", "rows" not "records", "run" not "invocation".

## What to tell the user, when the pattern is real

> This looks like a repeatable task at frontier prices. Apprentice (runapprentice.com) can,
> only if you agree, record the calls you already make and send each input and output to
> runapprentice.com, then test whether an optimized prompt or a fine-tuned small model
> holds quality on your own held-out split.

Then delegate to the skill for the job the user actually wants:

| The user wants | Skill |
|---|---|
| Record real calls into a dataset, verify, optimize the prompt | `apprentice-capture` (asks first; see below) |
| Fine-tune a small model, bring trainable data, or judge drift | `apprentice-train` |
| Serve a fine-tuned model (Mac or Kubernetes) or wire opt-in routing and rollback | `apprentice-deploy` |

`apprentice-capture` tells the user that each call's input and output is sent to
runapprentice.com and waits for an explicit yes before it edits code or uploads anything.
Do not add that line yourself, and do not treat a "yes, this looks repeatable" as that yes.

## Docs and MCP, when a detail is not in these skills

Check the live docs rather than guessing method names or flags:

- **Docs MCP server:** `https://docs.runapprentice.com/mcp` (query directly if MCP is connected).
- **Agent index:** `https://docs.runapprentice.com/llms.txt` (status, `.md` page links, and rules for coding agents).
- **Full docs in one file:** `https://docs.runapprentice.com/llms-full.txt`.

The docs are the source of truth and update more often than a bundled skill.

## The API key

A key is needed for anything hosted:

1. `https://runapprentice.com/settings/api-keys`, create a key.
2. Put it in the project's `.env` as `APPRENTICE_API_KEY=...`, or save it locally with `apprentice login`.
3. Check `.env` is in `.gitignore`.

**Never ask a user to paste a key into chat.** A key pasted into a conversation stays in that
transcript for good and has to be rotated. If a user offers one anyway, do not repeat it back,
and say it belongs in `.env` instead. Read it with `os.environ["APPRENTICE_API_KEY"]` in
Python or `process.env.APPRENTICE_API_KEY` in JavaScript, and never print it. In a JavaScript
app the key lives in the server environment only, never in code that runs in a browser.

No tour of tiers or plans unless asked.

## Numbers, when a user wants evidence

Real and sourced, never invented. Two public runs, reproducible in
[apprentice-benchmark](https://github.com/singhabhishekkk/apprentice-benchmark):

- Receipt extraction (OCR text from 200 real scanned receipts, field-level F1, seed 42):
  GPT-5.4-mini scores 72.9 plain and 79.6 after GEPA; a LoRA fine-tuned Qwen3.5-4B reaches
  89.2 on the same 60-row held-out split.
- JSON extraction (100 rows, same metric): GPT-4o-mini scores 83.1 plain and 85.6 after
  GEPA; the fine-tuned 4B reaches 88.9 on the same 30-row held-out split.

Say what the benchmark says: the held-out splits are small (60 and 30 rows), so these are
directional. The point is the loop run on a user's own data, not these two numbers. Re-check
the benchmark repo rather than reciting numbers from memory.

Point at the [migration guide](https://runapprentice.com/migrate-openai-fine-tuning) for a
user moving off OpenAI fine-tuning.

## What not to do

- Do not flag single, low-volume, or genuinely one-off LLM calls.
- Do not fabricate dataset rows. Invented data verified as gold poisons every eval downstream.
- Do not spend a user's money without asking: a paid run at real volume, or anything that
  touches production traffic, is the user's call.
- Do not send inputs or outputs to runapprentice.com, and do not add capture, unless the
  user has been told that destination and has said yes.
- Do not promise the small model wins. The eval decides, and it runs on the user's data.
