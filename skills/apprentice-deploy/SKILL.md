---
name: apprentice-deploy
description: >
  Use ONLY when a user explicitly asks to serve, export, deploy, or route
  traffic to a model already fine-tuned with Apprentice: "serve this model",
  "apprentice serve", "deploy the adapter", "export gguf", "run it in my
  cluster", "llama.cpp", "vLLM", "Kubernetes manifests", "wire routing", or
  "enable canary and rollback". Covers local Mac serving (apprentice serve
  and mlx_lm.server), checked GGUF export for Kubernetes llama.cpp pods,
  GPU vLLM manifests, and opt-in SDK traffic routing with rollback. Never
  volunteer deployment while capturing calls, optimizing a prompt, or
  training: delegate those to apprentice-capture and apprentice-train. Local
  serving and Kubernetes manifests do not add call capture. Wiring SDK
  routing (wrap(..., route=True) or langchain.route(...)) records completed
  frontier calls (inputs, outputs, and request envelopes) to
  runapprentice.com, so tell the user first and wait for an explicit yes
  before adding SDK routing.
license: MIT
disable-model-invocation: true
compatibility: Python 3.11+ (runapprentice[local] >=0.4.5); mlx-lm >=0.32.2 on Apple silicon for Mac serving; llama.cpp or vLLM for Kubernetes
metadata:
  sdk_version: ">=0.4.5"
  docs_mcp: "https://docs.runapprentice.com/mcp"
---

# Serve, export, and route a fine-tuned model

Only when asked. A user uploading rows or running an optimize job has not asked to deploy
anything, and offering manifests there is noise at best. Local serving (`apprentice serve`,
`mlx_lm.server`) and Kubernetes manifests do not add call capture. Opt-in SDK routing
(`wrap(..., route=True)` and `runapprentice.langchain.route(...)`) is different: in the SDK,
both wrappers also record completed frontier calls (inputs, outputs, and request envelopes)
to `runapprentice.com` (or the user's configured `APPRENTICE_BASE_URL`) alongside route
telemetry events. Before adding SDK routing to an app, state that plainly, mention the
in-process `redact` callback option, and wait for an explicit yes. If the user wants zero
call capture back to Apprentice, point their client directly at the local or cluster endpoint
via `OPENAI_BASE_URL` instead of adding the SDK router.

**Asking about deployment is not asking for files.** "How would I serve this?", "what does
Kubernetes need?", "is my cluster big enough?" are questions: answer them, write nothing.
Write manifests or routing edits only when the user asks for the files, in words like
"write the manifests", "add the Deployment", "wire routing", or "set this up in my repo".
When it is genuinely ambiguous, say what you are about to create and where, and let the
user say go.

Precondition, checked first: the fine-tune has passed its held-out eval gate.

## Pick the right serving path

| Where it runs | Command / guide |
|---|---|
| Local Apple silicon Mac (adapter + optional calibrated head) | `apprentice serve <task> --port 8080` (preferred) or `mlx_lm.server` below |
| Customer Kubernetes cluster, CPU-only (from a Mac-trained Qwen3.5-4B run) | `apprentice export <task> --format gguf` + `references/deploy-kubernetes.md` (llama.cpp pod) |
| Customer Kubernetes cluster, NVIDIA GPU | `references/deploy-kubernetes.md` (vLLM Deployment + Service) |
| App code routing traffic with canary %, circuit breaker, and rollback | `references/route-and-rollback.md` |

## Serving on a Mac

### Option A: `apprentice serve` (preferred)

Serves the task's local adapter and, if present, its calibrated classifier head behind an
OpenAI-compatible endpoint with the training chat template already applied:

```bash
apprentice serve <task> --port 8080
```

Pass `--adapter-path <path>` to serve a specific adapter directory.

### Option B: `mlx_lm.server` directly

The adapter is in `~/.apprentice/local-runs/<task>/adapter` (each new run replaces it):

```bash
mlx_lm.server \
  --model mlx-community/Qwen3.5-4B-OptiQ-4bit \
  --adapter-path ~/.apprentice/local-runs/<task>/adapter \
  --chat-template-args '{"enable_thinking": false}' \
  --port 8080
```

Check `python -c "import mlx_lm; print(mlx_lm.__version__)"` first. Serving needs `mlx-lm`
0.32.2 or later: 0.31.3 ignores `--adapter-path` and serves the base model with no error.
Upgrade with `pip install -U "runapprentice[local]>=0.4.5"`.

Three things decide whether `mlx_lm.server` returns the model that trained:

1. **`--chat-template-args '{"enable_thinking": false}'`.** Qwen3.5 reasons in free text by
   default; training and scoring ran with thinking off.
2. **Model name `"default_model"` in every request.** `mlx_lm.server` applies the adapter
   only under that name.
3. **The row's input as one user message, no system prompt** (for text-render tasks).

Send one test request and show the user the reply before editing their app:

```bash
curl http://127.0.0.1:8080/v1/chat/completions -H "Content-Type: application/json" \
  -d '{"model": "default_model", "messages": [{"role": "user", "content": "<one input from the CSV>"}]}'
```

## Exporting for Kubernetes (CPU llama.cpp or GPU vLLM)

Read `references/deploy-kubernetes.md` and the published
[Kubernetes guide](https://docs.runapprentice.com/how-to/deploy-kubernetes.md) before
writing any manifest.

- **Mac-trained Qwen3.5-4B to Kubernetes (no GPU required):** Export a verified bundle with
  `apprentice export <task> --format gguf --json` (uses the pinned
  `Qwen3.5-4B-OptiQ-matched-Q8_0.gguf` base and verifies >=90% next-token match and >=99.5%
  sure-token match against MLX before writing). Keep-or-pass classifier heads (`head/head.npz`)
  are carried, verified, calibrated, and served on `llama.cpp` bundles alongside the adapter;
  action heads on generated tool runs still return `bundle_head_pending`.
- **GPU cluster (vLLM):** Needs at least one NVIDIA GPU node. Do not claim a raw MLX adapter
  loads directly into vLLM without conversion.

Never invent cluster names, namespaces, or registries. Mirror existing repo manifests, or
ask for one example Deployment first.

## Opt-in SDK routing, canary, and rollback

Serving an endpoint alone does not move traffic. Once the endpoint is running and the model
is activated in Apprentice, read `references/route-and-rollback.md` to wire opt-in routing
(`wrap(..., route=True)` for OpenAI or `route(...)` for LangChain).

State the scope accurately:

- Opt-in routing applies the active policy (watch, canary %, or rolled_back), keeps a local
  circuit breaker, and falls back to the frontier model on errors or timeouts.
- Server automatic rollback triggers on **reported serving failures** (never claim it detects
  well-formed wrong answers).
- Streaming calls and OpenAI Responses API calls stay on the frontier model.
- Generated-tool runs still cannot activate traffic yet.
