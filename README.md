# AUTONVIA AI Workforce Community Edition

**v0.1.0 Alpha candidate · local, single-owner · SIMULATED only**

An approval-gated framework for trying bounded multi-agent workflows on your own machine. It includes eleven generic role templates, a deterministic mock provider, structured handoffs, project-scoped memory, an authenticated API, a browser dashboard, and a Python SDK. Agent competence has **not** been evaluated. The framework does **not** generate or verify software.

The OpenAI, Gemini, Anthropic and OpenAI-compatible adapters are **mock-tested protocol code**. Alpha hard-disables real provider transport: environment flags cannot turn on paid or live requests. No local AI model or consumer subscription is required.

![Genuine local dashboard showing a completed simulated workflow](docs/images/dashboard-alpha.png)

## How it works

```mermaid
flowchart LR
  U[Owner in dashboard or SDK] --> A[Authenticated API]
  A --> S[SQLite state machine]
  S --> H[Exact human approval]
  H --> G[Mock provider]
  G --> T[Strict role handoff]
  T --> S
  S --> E[Project-scoped history and audit]
```

The default sequence is ATLAS → SCOUT → VERA. Choose a sequence of up to eleven distinct roles. The next role receives the previous handoff as **untrusted data**. Each transition and audit event commits atomically; provider work happens between transactions. The run always reports `software_verified: false`.

## Quick start

Requires Python 3.12 or newer. From this repository:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade "pip>=26.2,<27"
python -m pip install -e ".[dev]"
$env:WORKFORCE_COMMUNITY_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
workforce-community
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765), paste the token, create a simulated run, review its exact digest, approve, and advance each role. The token stays in that browser tab's memory. In another terminal with the same token, run `python examples/quickstart.py` to try the SDK.

On Unix, use `source .venv/bin/activate` and `export WORKFORCE_COMMUNITY_TOKEN=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')` before `workforce-community`.

The SQLite file defaults to `community.db`. Set `WORKFORCE_COMMUNITY_DB` to choose an owner-protected location. The server binds to loopback. To reproduce the Windows/Python 3.12 dependency resolution used for Alpha qualification, install `requirements-dev.lock` in a fresh environment and then run `python -m pip install --no-deps -e .`. The lock pins versions but not wheel hashes.

## What Alpha supports

| Area | Actual status |
| --- | --- |
| Eleven named roles | Generic prompts; unevaluated |
| Workflow | Up to eleven distinct roles in a configured sequence; previous handoff is the next dependency |
| Inference | Deterministic mock only; HTTP adapters mock-tested and real transport hard-disabled |
| Approvals and audit | Run-bound digest, one-hour expiry checked at execution, append-only event/message records |
| Interfaces | Authenticated API, responsive dashboard, Python SDK and example |
| Software verification | Not implemented; always false |

See the [architecture](docs/ARCHITECTURE.md), [API and SDK reference](docs/API_SDK.md), [security model](docs/SECURITY_MODEL.md), [capability matrix](docs/CAPABILITY_MATRIX.md), [limitations](docs/KNOWN_LIMITATIONS.md), and [roadmap](docs/ROADMAP.md).

## Test it

```powershell
ruff check .
ruff format --check .
pytest
python scripts/smoke_server.py
```

The smoke script starts a disposable loopback server and runs the independent HTTP client, SDK and packaged example. `scripts/browser_smoke.py` optionally checks the responsive dashboard with an existing Chrome installation and Playwright Python. All automated provider tests use mock transports and make no paid requests.

## Contribute and report security issues

Read [CONTRIBUTING.md](CONTRIBUTING.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), and [SECURITY.md](SECURITY.md). Avoid putting secrets, customer data or proprietary prompts in issues or pull requests. Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).
