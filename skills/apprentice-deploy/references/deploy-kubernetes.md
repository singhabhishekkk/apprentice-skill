# Deploy the fine-tuned model in the user's Kubernetes cluster

You are writing manifests into THEIR repo. Mirror their existing conventions: their
registry, their namespace, their ingress pattern, and their label scheme. Never invent
cluster names, namespaces, or registries. If you cannot see existing manifests, ask for one
example Deployment to mirror before writing anything.

Apprentice supports two cluster serving paths. Pick the one that matches the user's hardware
and training path.

---

## Path 1: Mac-trained Qwen3.5-4B on CPU Kubernetes (llama.cpp bundle)

Use this when the user trained locally on Apple silicon with `Qwen3.5-4B` and wants to serve
in Kubernetes with no GPU node required.

### 1. Export a checked GGUF bundle

```bash
apprentice export <task> --format gguf --json
```

Pass `--run <RUN_ID>` if the task has several finished managed runs, `--out <DIR>` to choose
the bundle folder (default `~/.apprentice/exports`), or `--base-gguf <PATH>` if the pinned
`Qwen3.5-4B-OptiQ-matched-Q8_0.gguf` is stored outside the Hugging Face cache.

Before anything is written, `apprentice export` runs `llama-server` and verifies that it
tokenizes every prompt identically to MLX and matches MLX's next token on at least 90% of
answer positions (and 99.5% where MLX was sure, probability >= 0.9) across up to 200
training/validation rows. On managed runs you can also pass `--cluster` during training
(`apprentice train <task> --local --cluster`) to score the bundle directly on the held-out
test split beside the Mac adapter.

Keep-or-pass classifier heads (`head/head.npz`) are carried, verified, calibrated, and served
on `llama.cpp` bundles alongside the adapter. Action heads on generated tool runs still return
`bundle_head_pending`.

### 2. What to write for llama.cpp

- Container running `llama-server` serving the exported bundle (base GGUF + LoRA adapter +
  pinned chat template) on port 8080 behind a `ClusterIP` Service.
- Verify the bundle hash at startup (refuse to start if the bundle manifest hash does not
  match the exported bundle).
- Honest CPU/RAM sizing for `Qwen3.5-4B-OptiQ-matched-Q8_0.gguf` (4.6 GB base):
  - Memory request/limit: **5Gi request / 6Gi limit** (measured on kind with 4 vCPU, 1 slot).
  - CPU: 4 cores recommended; expect multi-second decode latency on CPU (measured on 4 vCPU
    boxes; benchmark on the user's own node before routing latency-sensitive traffic).
- Readiness probe hitting `/health` with a generous initial delay (60s+) while the 4.6 GB
  GGUF loads into memory.

---

## Path 2: NVIDIA GPU cluster (vLLM)

Use this when the user has GPU nodes and a Hugging Face / safetensors fine-tuned model
(not a raw unexported MLX adapter).

### Precondition

At least one GPU node in the cluster. If there is none, either use Path 1 (`llama.cpp` GGUF
bundle) or state plainly that requesting a GPU node group is required before vLLM can run.

### What to write for vLLM

A standard vLLM Deployment + ClusterIP Service, following the
[official vLLM Kubernetes guide](https://docs.vllm.ai/en/latest/deployment/k8s.html):

- Image: `vllm/vllm-openai` (or the user's internal mirror).
- Command: `vllm serve <model-path>` with `--gpu-memory-utilization` (default 0.9) and
  `--max-model-len` capped to the task's context size.
- Service: `ClusterIP` on port 8000.
- GPU resources in BOTH requests and limits: `nvidia.com/gpu: "1"`.
- Readiness and liveness probes with initial delay of 60s or more.
- A PersistentVolumeClaim mounted at `/root/.cache/huggingface` so weights are not
  re-downloaded on restart.
- Shared memory: an `emptyDir` volume with `medium: Memory`.

### Honest GPU sizing (Qwen3.5-4B)

| GPU | Verdict |
|---|---|
| 24 GB (L4, A10, RTX 4090) | Comfortable: bf16 weights are ~9 GB, the rest is KV cache. |
| 16 GB | Works with AWQ 4-bit and a reduced `--max-model-len`. |
| CPU only | Use Path 1 (`apprentice export --format gguf` + `llama.cpp`), not vLLM. |

---

## Rollback

With opt-in SDK routing (`references/route-and-rollback.md`), one click in the console or
`POST /v1/models/{model_id}/rollback` flips traffic back to the frontier model with no
redeploy. Without SDK routing, flipping `OPENAI_BASE_URL` back to the frontier provider
restores the original path.
