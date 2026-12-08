# Opt-in SDK routing, canary rollout, and rollback

Read this file when the user asks to connect their application to a served small model
with eval-gated canary traffic, circuit-breaker protection, and rollback.

## Consent required before wiring SDK routing

Before adding `wrap(..., route=True)` or `runapprentice.langchain.route(...)` to a user's
app, tell the user plainly and wait for an explicit yes:

- Both SDK routing wrappers also capture completed frontier calls (each call's input,
  output, and request envelope) and send them to `runapprentice.com` (or their configured
  `APPRENTICE_BASE_URL`), alongside route telemetry events.
- Never capture secrets or personal data (PII). Pass an in-process `redact` callback if
  requests can contain sensitive text.
- If the user wants routing with zero payload capture to Apprentice (for example a model
  trained only on uploaded files), do not add the SDK wrapper: point `OPENAI_BASE_URL`
  directly at the served endpoint (`http://127.0.0.1:8080/v1` or their cluster service)
  and keep rollback via env/config.

## Prerequisites

1. A managed training run passed the server eval gate.
2. The small-model endpoint is running (`apprentice serve`, `mlx_lm.server`, `llama-server`,
   or `vllm`) and answers `GET /v1/models`.
3. The model has been activated in the Apprentice console (or via `POST /v1/models/{id}/activate`
   with `{"percent": 5}`) to publish a route policy.

## Wire routing in Python

### OpenAI SDK

```python
from openai import OpenAI
from runapprentice import Apprentice
from runapprentice.openai import wrap

client = Apprentice()
small = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="local")

frontier = wrap(
    OpenAI(),
    client,
    task="ticket-triage",
    route=True,
    small=small,
    small_model="default_model",  # exact model ID listed by small /v1/models
)

response = frontier.chat.completions.create(
    model="gpt-5-mini",
    messages=messages,
    apprentice_request_key="stable-request-or-user-id",  # optional: sticky bucketing
)
```

### LangChain (`ChatOpenAI` / `ChatAnthropic`)

```python
from openai import OpenAI
from runapprentice import Apprentice
from runapprentice.langchain import route

client = Apprentice()
small = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="local")

model = route(
    model,
    task="ticket-triage",
    client=client,
    small=small,
    small_model="default_model",
)
```

Pass the returned model into the existing chain before binding tools or structured output.
Both clients must be sync or both async.

## Safety guarantees and exact limits

State these accurately; never overpromise:

- **Fail-open on every error:** Policy fetch, model-name check, and event posting run off
  the request thread. Any small-model error, 30-second timeout, empty/truncated answer, or
  invalid JSON (for JSON-schema requests) falls back to the frontier model transparently.
- **Local circuit breaker:** One timeout or 5 failures in the last 10 small-model calls opens
  the breaker for 30 seconds (doubling up to 300s on failed trial calls), routing directly
  to the frontier model until a single trial call succeeds.
- **Server automatic rollback:** Triggers automatically when reported serving failures
  breach the configured failure bound (one-sided 95% lower bound > 5% with >= 20 attempts in
  the 10-minute or 60-minute window). **Honest limit:** automatic rollback acts on serving
  failures and breaker blocks; it does not detect well-formed but semantically wrong answers.
- **One-click manual rollback:** Sets traffic to 0% immediately on the server; running SDK
  processes revert to the frontier model on policy refresh (and `APPRENTICE_FORCE_FRONTIER=1`
  forces 100% frontier locally with no server round-trip).
- **What stays on the frontier model:** Streaming calls (`stream=True`), OpenAI Responses
  API calls, `.parse()` calls, requests exceeding the 32,768 UTF-8 byte context bound, and
  untrained tool lists (`tool_list_not_trained`).
- **Verify endpoint name:** The router verifies `small_model` against the small endpoint's
  `/v1/models` list before sending canary traffic. If it does not match, requests stay on
  the frontier model.
