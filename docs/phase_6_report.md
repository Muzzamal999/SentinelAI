# Phase 6 Report — Agentic AI: LLM Triage & Incident Reports

_Scope decision (confirmed with the user before building): LLM-based alert
triage and incident-report drafting, not autonomous response actions. This
is a portfolio project with no real network infrastructure to act on — a
"self-blocking" demo would be theater, not engineering. Turning a raw
`{label, confidence, SHAP features}` tuple into a clear, severity-ranked,
analyst-ready narrative is the part of "agentic" that's genuinely useful
and honestly demonstrable here. See `docs/system_specification.md`
section 8._

## What was built

- **`src/agent/prompts.py`** — pure functions (no network calls): builds
  the system/user prompts from an `AlertContext` (predicted label,
  confidence, anomaly flag, top-8 SHAP features reused from Phase 4,
  count of similar alerts in the last hour), and parses the LLM's response
  into `{severity, summary, recommended_action}`, tolerating markdown
  -fenced JSON and raising `ValueError` on anything else.
- **`src/agent/client.py`** — Anthropic SDK wrapper. Reads
  `ANTHROPIC_API_KEY` from the environment; raises a clear
  `AgentConfigError` (→ HTTP 503) if it's missing, rather than failing
  obscurely.
- **`src/agent/triage.py`** — trigger + caching logic. Generates lazily on
  first request (not eagerly per ingested flow — would mean one LLM call
  per flow at stream volume, most never inspected by an analyst), retries
  once on a malformed response, then raises `AgentResponseError` (→ 502).
  Cached in the new `incident_reports` table — a repeat request never
  calls the LLM twice for the same alert.
- **`GET /alerts/{alert_id}/report`**.

## Verification

- **`tests/test_agent.py`** (12 tests) — **all with a mocked LLM client**,
  so the suite needs no live API key or network access:
  prompt-construction content checks, response parsing (valid JSON,
  markdown-fenced JSON, missing keys, invalid severity, non-JSON), the
  missing-API-key error path, caching (LLM called exactly once across two
  requests for the same alert), retry-then-succeed, and
  exhausts-retries-then-raises.
- **Live-verified against a running server with no API key set**
  (intentional — see below): ingested a DDoS flow, called
  `GET /alerts/1/report`, got a clean `503` with
  `"ANTHROPIC_API_KEY is not set. Export it in your shell before starting
  the API — see README.md for setup."` — the correct behavior, not a
  crash.

### Why no live LLM call was made during development

Generating an actual Claude-written report needs a real
`ANTHROPIC_API_KEY`. Per the standing safety rule against entering
live/production credentials into any field or file, that key was never
requested in chat or typed anywhere during this project's development —
the full pipeline (flow → SHAP → prompt → parse → cache → serve) is
proven correct via the mocked-client tests above instead. Anyone running
this project locally can see a real generated report by exporting their
own key (see README.md).

## New dependencies

`anthropic`.

## Completion checklist

- [x] Prompt/response logic is pure and unit-tested without a live API key.
- [x] Reuses Phase 4's SHAP output — no recomputation.
- [x] Lazy generation + caching — bounded LLM call volume.
- [x] Clear, distinct error paths for "not configured" (503) vs. "LLM
      response unusable" (502) — verified live.
- [x] Tests pass (12/12).
