---
name: apprentice-capture
description: >
  Use when a user explicitly asks to record LLM calls into an Apprentice
  dataset or to optimize a prompt: "capture my calls", "record traces",
  "log these to Apprentice", "optimize this prompt". Covers Python apps
  (OpenAI, Anthropic, LangChain) and JavaScript or TypeScript apps that use
  the OpenAI or Anthropic SDK. Before adding any capture line or upload, tell the user
  that each call's input and output is sent to runapprentice.com and wait for
  an explicit yes. Never add capture silently. The line stays visible in the
  repo and comes out by deleting it. Never capture secrets or personal data
  (PII). Delegate fine-tuning to apprentice-train and serving or routing to
  apprentice-deploy.
license: MIT
compatibility: Python 3.11+ (runapprentice >=0.4.5) or Node.js 22+ (runapprentice >=0.2.0)
metadata:
  sdk_version: ">=0.4.5"
  npm_version: ">=0.2.0"
  docs_mcp: "https://docs.runapprentice.com/mcp"
---

# Capture calls and optimize the prompt

Capture is opt-in. Noticing a repeatable call, or the user agreeing that a task looks
expensive, is not permission to record it.

## Look at the repository first

Before you write a line, find the language of the file that makes the model call:

- `package.json` with `openai` or `@anthropic-ai/sdk` in its dependencies, plus a lockfile (`package-lock.json`,
  `bun.lock`, `bun.lockb`, `pnpm-lock.yaml`, `yarn.lock`): a JavaScript or TypeScript app.
  Read `references/typescript.md` before you go on. It has the line, the limits, and the checks.
- `pyproject.toml` or `requirements*.txt`: a Python app. The rest of this file covers it.

Offer the client for that language. If the JavaScript app uses something the JavaScript
package does not record yet (the OpenAI Responses API or the Vercel AI SDK), say
so plainly and do not add anything.

## Say where the data goes, and wait

Before you add a capture line, a callback, a wrapper, or an upload, say two things in plain
words and wait for an explicit yes:

1. Each recorded call's input and output is sent to **runapprentice.com** using their
   `APPRENTICE_API_KEY`.
2. Which file and call will be wrapped, and that deleting that one line stops capture.

Never capture secrets or personal data (PII): API keys, tokens, passwords, session cookies,
account or government identifiers, health details, or similar. If the payload may contain
any of that, stop and say so before asking for the yes. Redact only if the user asks, and
show them what would still be sent.

## Pick the path after they say yes

| What the user said | What to use |
|---|---|
| Yes, send inputs and outputs, and it is a Python app | **SDK.** Add the capture line in the repo, then hand back the console link |
| Yes, send inputs and outputs, and it is a JavaScript or TypeScript app | **npm package.** Follow `references/typescript.md`, then hand back the console link |
| "I don't want to sign in", "keep it local", "no account" | **CLI** `--local`, the user's own OpenAI key. Rows stay on this machine and are not sent to runapprentice.com |
| "Just optimize this prompt", rows already exist, and they agreed to any upload this step needs | **SDK.** Upload, then run |
| Already in the console | Send a deep link. Do not add capture |

Ask when they have not chosen. That choice decides whether inputs and outputs leave the machine.

The SDK is the hosted path because it returns real values instead of text to parse. The CLI
is for the no-account case. Do not mix the two in one piece of work.

## Install the right package

The package is `runapprentice`, in both languages. Write that name exactly and never guess
another one: `apprentice` on PyPI and on npm belongs to another party and has nothing to do
with this product.

Check the current version first from the registry, not from memory:
`pip index versions runapprentice` for Python, `npm view runapprentice version` for JavaScript.

Install with the project's own tool (`uv add runapprentice`, `pip install runapprentice`, or
`poetry add runapprentice` for Python; JavaScript commands are in `references/typescript.md`).
Confirm the installed Python package is ours (`pip show runapprentice` lists
`Author: Abhishek Singh` and `https://runapprentice.com`). Then run
`apprentice doctor --json` to verify setup without modifying anything.

## Add the line in the repo, where they can see it

Only after the yes. One line beside the existing model call, in the file that already makes
that call. Then say which file changed, and that deleting that one line removes capture.

```python
from runapprentice import Apprentice

client = Apprentice(api_key=os.environ["APPRENTICE_API_KEY"])
trace_id = client.capture(task="duplicate-search", input=question, output=answer)
```

If runapprentice.com cannot be reached, `capture` does not raise. The app keeps running, the
model call's own answer is unchanged, and this call is not recorded. The return value is
`None`. Say that when you add the line.

Leave the line in the repository so it shows up in review and the user can remove it by
deleting it. Never run a real flow from a throwaway script under `/tmp` and delete it. If
they only wanted a one-time upload of rows they already have, upload after they agree and do
not leave a recorder behind.

### Check that a call was recorded

Do not stop at adding the line. Run the code path once, with the user's OK if it spends money
or touches production. In a short script, call `client.flush_captures()` before it exits,
since capture sends in the background by default. Then verify with:

```bash
apprentice doctor <task> --json
apprentice captures <task> --json
apprentice status <task>
```

`apprentice captures <task> --json` reports call counts, models, and token totals without
printing prompts or replies. Give the user `https://runapprentice.com/tasks/<task>/dataset`,
where the call now shows as a raw row.

### Framework-specific capture

Same rule: name runapprentice.com and the fields that will be sent, and wait for a yes,
before adding a callback or wrapper.

- LangChain (`ChatOpenAI`, `ChatAnthropic`): `ApprenticeCallback` records calls and simple
  retriever context. [Guide](https://docs.runapprentice.com/how-to/capture-langchain.md).
  Add the callback before binding tools or structured output. Use manual `capture(...)`
  when there are multiple retrievers or custom context formatting.
- Raw OpenAI clients in Python (Chat Completions and Responses): `wrap(frontier, client, task=...)`.
  [Guide](https://docs.runapprentice.com/how-to/capture-openai.md).
- Full method list: [Python SDK reference](https://docs.runapprentice.com/reference/python-sdk.md)
  or Docs MCP (`https://docs.runapprentice.com/mcp`).

Two API details worth getting right: upload with `client.datasets.upload(...)` (there is no
`ingest()` method), and pass structured `inputs={...}` for a multi-field or templated task
rather than one rendered prompt string. For RAG, pass
`inputs={"question": question, "context": exact_context}` with the exact context the model saw.

## Feedback is what makes drift measurable

Capture records the call. Feedback records whether it worked, and that score is what the
console's Drift view charts and what decides when a retrain is worth doing. Feedback is sent
to runapprentice.com as well. Add it only after the same yes.

```python
if trace_id:                              # None when this call was not recorded; the app still ran
    client.feedback(trace_id, good=True)  # or good=False, or score=0.4
```

**Never manufacture it.** Do not add a second LLM call to grade the first, and do not infer
"looked fine" from confidence or length. Feedback does not promote a row to gold.

## Optimize

Run this when the user asks to optimize, using rows already in their account or rows they
just agreed to upload:

```python
job = client.optimize("duplicate-search").wait()
```

Hosted optimize needs **20 verified rows**, counting gold plus silver. Below that it refuses,
and the fix is verification, not more uploading.

For the no-account case, with the user's own OpenAI key:

```bash
apprentice optimize <task> --local --data examples.csv
```

Local optimize is scored as JSON extraction only, so every output must be a JSON object or
array; the CLI refuses other data before spending anything. It writes `optimized_prompt.txt`
beside `optimized_program.json` and prints where to place the prompt. `optimize --local` is never
recorded in the console and does not send rows to runapprentice.com.

## Hand back the link, every time

| Page | URL |
|---|---|
| Rows and tiers | `https://runapprentice.com/tasks/<task>/dataset` |
| Review queue | `https://runapprentice.com/tasks/<task>/review` |
| Runs | `https://runapprentice.com/tasks/<task>/runs` |
| Send to an expert | `https://runapprentice.com/tasks/<task>/collaborators` |

Say what is waiting there, not just the address: "6 rows uploaded as silver, verify them at
`https://runapprentice.com/tasks/duplicate-search/review`".

## Tiers and training rights (read before promising training)

- Uploaded rows land as **silver** (eligible for prompt optimization right away).
- Captured traces land as **raw** (must be reviewed in the console first).
- Recording a review verdict needs a signed-in console session; an API key cannot mark rows gold.
- **Optimize uses gold plus silver. Training and eval gates use gold only.**
- **Provider answers are test-only for training (`provider_answers_not_trainable`).** Captured
  frontier answers can be reviewed and used in the held-out eval gate and for prompt
  optimization, never as fine-tuning targets. Trainable gold rows come from customer-supplied
  uploads (CSV/JSONL) and human corrections of those uploads (doc-generated drafts, history
  imports, and edits of captured traces are excluded from training). Delegate training details
  to `apprentice-train`.

Do not auto-approve rows to gold to clear a threshold. Gold means a human checked it.

## After a run finishes

Read `references/use-optimized-prompt.md` when the user asks to put the optimized prompt in
their code. That edit stays on the machine: it renders a prompt locally and does not send
inputs or outputs anywhere. The artifact is not a template: `.format()` on `.text` raises
`KeyError`, and string replacement can drop the input silently. Use `.messages(**inputs)`.

## Sandbox

`Operation not permitted` on a network call means the sandbox denied it, so the request never
left the machine. A bare connection error has other causes (DNS, TLS, a proxy, a firewall, an
outage), so name the sandbox as one possibility rather than the answer. Do not bypass the
sandbox to send inputs and outputs out.
