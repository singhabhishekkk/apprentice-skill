# Changelog

## 0.3.3
- Updated `apprentice-deploy/SKILL.md` and `apprentice-deploy/references/route-and-rollback.md` to disclose that SDK routing (`wrap(..., route=True)` and `runapprentice.langchain.route(...)`) also captures completed frontier calls (inputs, outputs, and request envelopes) to `runapprentice.com`, and to require explicit user consent (and mention the `redact` callback or direct `OPENAI_BASE_URL` alternative) before adding either wrapper.

## 0.3.2
- Aligned `apprentice-train`, `apprentice-capture`, and `references/training-data-sources.md` with `training_answers.py`: trainable gold rows today come from plain customer uploads and corrections of those uploads, while captured provider traces, edits of captured traces, doc-generated drafts, and history imports stay excluded from fine-tuning (still usable for prompt optimization and eval-gate benchmarking).
- Updated `apprentice-train` and `apprentice-deploy/references/deploy-kubernetes.md` to reflect shipped 16e keep-or-pass classifier head (`head/head.npz`) support on `llama.cpp` GGUF bundles.

## 0.3.1
- Updated `apprentice` and `apprentice-capture` (including `references/typescript.md`) to cover `runapprentice` npm `>=0.2.0` with Anthropic Messages capture (`@anthropic-ai/sdk` via `captureFetch`) alongside OpenAI Chat Completions.
- Added `apprentice convert-pairs <file.jsonl>` to `skills/apprentice-train/references/training-data-sources.md` for migrating OpenAI fine-tuning JSONL datasets.
- Noted `optimized_prompt.txt` output for `apprentice optimize --local` in `skills/apprentice-capture/SKILL.md`.

## 0.3.0
- Aligned all four skills with Release 1.0 capabilities: opt-in SDK traffic routing (`wrap(..., route=True)` and LangChain `route(...)`), local circuit breaker, automatic rollback on serving failures, `apprentice serve`, `apprentice export --format gguf` + `train --cluster` for CPU Kubernetes `llama.cpp` pods, and `apprentice doctor --json` as the first diagnostic command.
- Documented Decisions v17 training rights (`provider_answers_not_trainable`) across `apprentice-capture`, `apprentice-train`, and new `skills/apprentice-train/references/training-data-sources.md` (including the OpenAI fine-tuning Dec 15 cutoff migration flow).
- Added `skills/apprentice-deploy/references/route-and-rollback.md` and updated `deploy-kubernetes.md` to cover both CPU `llama.cpp` GGUF bundles and GPU vLLM manifests.
- Added AgentSkills.io 2026 frontmatter (`compatibility`, `metadata` with SDK/npm versions and Docs MCP URL `https://docs.runapprentice.com/mcp`) and deterministic explicit-only invocation guards for `apprentice-deploy` (`disable-model-invocation: true` + `skills/apprentice-deploy/agents/openai.yaml` for Codex).
- Added `scripts/validate_skills.py` (frontmatter, links, version parity, em-dash, and anti-drift validator) and `evals/trigger-evals.json` (11-case trigger and boundary eval set).
- Updated `README.md` install guidance to warn against duplicate plugin + copied skill installs and note Claude Code third-party auto-update.

## 0.2.0
- `apprentice` and `apprentice-capture` read the repository first (`package.json` and its lockfile, `pyproject.toml`, `requirements*.txt`) and offer the client for the language the app uses. Before, every app was offered Python.
- New `apprentice-capture/references/typescript.md`: the `runapprentice` npm package for OpenAI Chat Completions in server code on Node.js 22 or later. Install with the project's own package manager, the one `fetch: captureFetch({ task })` line, the key from `APPRENTICE_API_KEY` in the server environment, and the limits: no Responses API, Anthropic SDK or Vercel AI SDK yet, no redact option, and short scripts must `await capture.flush()`.
- The consent step is the same for JavaScript, plus one line on scope: the hook records every Chat Completions call made through that client.
- A check after wiring: for JavaScript, the counts from `flush()` and the task link; for Python, `apprentice status <task>` and the task link.
- The package name is written exactly, and the agent checks the registry for the current version and confirms the installed package is ours.
- `apprentice-train` says that calls captured from a JavaScript app train the same way, through the console or the Python CLI.

## 0.1.2
- `apprentice-deploy` serves a Mac-trained model the way it was trained: the full `mlx_lm.server` command with `enable_thinking` off, the adapter folder, and a test request before any code changes. It also says the two edits a switch needs: model name `"default_model"`, because the server applies the adapter only under that name, and the row's input as one user message with no system prompt.
- `apprentice-train` runs local training the way an agent should: detached, with the user's live watch command, status polling, and the coded errors (needs `runapprentice` 0.4.4).
- `apprentice-train` asks the user how much memory training may use (low, medium, high or auto) before starting, in words a person understands, and no longer claims a higher tier is faster.
- `apprentice-train` leaves `--effort` off by default, since it is auto-detected from memory, and names `--effort low` as the fix for an out-of-memory error.
- `apprentice-train` hands the user the run's live console page (`console_url`) when an API key is set.

## 0.1.1
- `apprentice-capture` is opt-in. Before any capture line or upload, the agent says that each call's input and output is sent to runapprentice.com and waits for an explicit yes. Capture is a visible line in the repo and is removed by deleting it. Secrets and personal data are not captured. If the service cannot be reached, the app keeps running and that call is not recorded.
- The same ask is stated in the other three skills, the README, and the submission notes wherever capture is described.

## 0.1.0
- First release: four skills (apprentice, capture, train, deploy).
- Manifests for Claude Code, Codex, Grok and Cursor.
