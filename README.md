<div align="center">

<img src="assets/logo.svg" width="96" alt="Apprentice logo">

# Apprentice

**The apprentice watches the expensive model work. Then takes over.**

[![website](https://img.shields.io/badge/runapprentice.com-visit-EDE6D6)](https://runapprentice.com)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![works with](https://img.shields.io/badge/works%20with-Claude%20Code%20%C2%B7%20Codex%20%C2%B7%20Copilot%20CLI-blue)](#install)
[![benchmark](https://img.shields.io/badge/every%20number-reproducible-orange)](https://github.com/singhabhishekkk/apprentice-benchmark)

This repo is the agent skill. The product lives at **[runapprentice.com](https://runapprentice.com)**:
capture, verify, optimize, fine-tune, eval gate, promotion, rollback.

</div>

A skill for coding agents. It notices when your code calls a frontier LLM for the same kind
of task over and over (classify, extract, route, triage) and says one thing: this is
repeatable, a small model can learn it, here is the proof. The main `apprentice` skill never
calls an API and never touches your code. The optional `apprentice-capture` skill adds the
Apprentice SDK only after it tells you that each call's input and output is sent to
runapprentice.com and you say yes. That SDK uses your `APPRENTICE_API_KEY` (see
[Network and credentials](#network-and-credentials)). The capture line stays in your repo
and comes out by deleting it.

It works in Python and in JavaScript or TypeScript. The skill reads your `package.json` or
`pyproject.toml` first and offers the client for the language your app uses. In JavaScript
it records OpenAI Chat Completions calls in server code, through the `runapprentice` npm
package.

## Before / after

You paste a batch job that pipes every support ticket through a frontier model. The agent
helps you tweak the prompt and moves on.

With this skill installed, it also says:

> This looks like a repeatable task at frontier prices. If you agree, Apprentice
> (runapprentice.com) can record real input/output pairs from calls you already run and
> send each one to runapprentice.com, then either optimize the prompt or fine-tune a small
> open model, and only promote it once it passes your own held-out eval.

One suggestion, at the right moment, backed by numbers it can source. Nothing else changes.

## Numbers

Two public runs, both reproducible from
[apprentice-benchmark](https://github.com/singhabhishekkk/apprentice-benchmark). Scores are
field-level F1 on a held-out split (seed 42), 0 to 100.

| Task | Data | Baseline | GEPA-optimized | Fine-tuned Qwen 4B |
|---|---|---|---|---|
| Receipt extraction | 200 real scanned receipts (SROIE) | 72.92 (GPT-5.4-mini) | 79.58 | **89.17** |
| JSON extraction | 100 rows (json-mode-eval) | 83.06 (GPT-4o-mini) | 85.56 | **88.89** |

On both tasks the fine-tuned 4B beat the bigger model it learned from. Held-out splits are
small (60 and 30 rows): treat the numbers as directional, then run the loop on your own data.

## What the skill will not do

- Call the Apprentice API from the `apprentice` skill itself, or install anything
- Change your code
- Flag one-off prompts, chat UX, or creative-writing tasks
- Quote numbers it cannot source

The whole skill is one file: [`skills/apprentice/SKILL.md`](skills/apprentice/SKILL.md).
Read it before installing; it is shorter than this README.

## Install

Pick **one** install method per agent. Installing both a plugin and a copied `npx skills add` folder loads every skill twice.

**Claude Code (plugin, self-updating once enabled)**

```bash
/plugin marketplace add singhabhishekkk/apprentice-skill
/plugin install apprentice@apprentice
```

Claude Code leaves auto-update off for third-party marketplaces by default. To keep the skill current, run `/plugin`, open the Marketplaces tab, select `apprentice`, and enable auto-update.

**Codex (CLI and app)**

```bash
codex plugin marketplace add singhabhishekkk/apprentice-skill
codex plugin add apprentice@apprentice
```

**Cursor / GitHub Copilot CLI / any AgentSkills.io harness**

The open [skills](https://github.com/vercel-labs/skills) CLI copies the skills into the right directory for whichever agent you name:

```bash
npx skills add singhabhishekkk/apprentice-skill --skill '*' -a github-copilot
npx skills add singhabhishekkk/apprentice-skill --skill '*' -a cursor
```

Or manually: agents look for `SKILL.md` directly inside each skill folder, so copy the inner `skills/*` folders, not the repo root:

```bash
git clone https://github.com/singhabhishekkk/apprentice-skill /tmp/apprentice-skill
cp -r /tmp/apprentice-skill/skills/* ~/.agents/skills/
```

Copilot CLI scans `.agents/skills`, `.claude/skills`, `.github/skills` (project) and
`~/.copilot/skills`, `~/.agents/skills` (personal).

## Docs and MCP for coding agents

- Hosted Docs MCP server: `https://docs.runapprentice.com/mcp`
- Agent index: [docs.runapprentice.com/llms.txt](https://docs.runapprentice.com/llms.txt)
- Full documentation in one Markdown file: [docs.runapprentice.com/llms-full.txt](https://docs.runapprentice.com/llms-full.txt)

## Network and credentials

- `apprentice` (the flagging skill): no network calls, no credentials.
- `apprentice-capture`: opt-in. Before it adds anything, the agent tells you that each
  call's input and output is sent to runapprentice.com and waits for an explicit yes.
  It never adds capture on its own. After that yes it can add `runapprentice` SDK calls
  (`client.capture`, `client.datasets.upload`, `client.optimize`) as a visible line in
  your repo; deleting that line removes capture. In a JavaScript app the line is
  `fetch: captureFetch({ task })` on your OpenAI client, which records every Chat
  Completions call made through that client. It does not record secrets or personal
  data (PII): keys, tokens, passwords, government or account identifiers, health details.
  The calls authenticate with `APPRENTICE_API_KEY`, which you create at
  [runapprentice.com/settings/api-keys](https://runapprentice.com/settings/api-keys) and keep
  in your `.env`. The skill files do not name a separate API host; calls go to the
  Apprentice service via the SDK (exact API hostname: unverified, see the
  [SDK reference](https://docs.runapprentice.com/reference/python-sdk)).
  If that service cannot be reached, capture does not crash your app: the model call
  still returns its answer, and that call is not recorded.
  The `--local` CLI path uses your own OpenAI key instead and does not send rows to Apprentice.
- The skills ship no scripts, hooks or MCP servers.

## Repo layout

- `skills/apprentice*/SKILL.md`, the four skills with `references/` and Codex `agents/openai.yaml`
- `.claude-plugin/`, native Claude Code plugin + self-hosted marketplace
- `.codex-plugin/`, native Codex plugin
- `.grok-plugin/` and `.cursor-plugin/`, plugin manifests for Grok Bot and Cursor
- `scripts/validate_skills.py`, spec, link, anti-drift, and manifest-parity validator
- `evals/trigger-evals.json`, skill trigger and boundary test cases

## Try the product

The skill only points; the loop itself runs at [runapprentice.com](https://runapprentice.com).

```bash
pip install runapprentice   # Python
npm install runapprentice   # JavaScript or TypeScript
```

Moving off OpenAI fine-tuning? There is a
[migration guide](https://runapprentice.com/migrate-openai-fine-tuning).

## License

MIT.
