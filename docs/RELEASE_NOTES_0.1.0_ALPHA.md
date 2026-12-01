# v0.1.0 Alpha release notes

AUTONVIA AI Workforce Community Edition Alpha is a local, single-owner, **SIMULATED-only** framework. It offers an approval-gated workflow with eleven generic role templates, bounded ordered handoffs, project-scoped memory, an authenticated API, responsive dashboard and Python SDK.

## Included

- Deterministic offline mock provider and strict JSON handoff validation.
- Run-bound human approval with an exact digest and one-hour expiry checked when each role advances.
- SQLite state and append-only event/message guards, cancellation and interrupted-attempt recovery without automatic replay.
- Mock-tested OpenAI, Gemini, Anthropic and OpenAI-compatible adapter formats. **Real provider transport and live runs are hard-disabled.**
- Local tests, CI, example workflow, dependency notices and a genuine dashboard screenshot.

## Limits

Agent roles are generic prompts and their competence has not been evaluated. Workflows are configured sequences rather than arbitrary task graphs. The app does not generate or independently verify software, deploy services, send external messages or make paid API requests. It is for one owner on loopback, without multi-tenant isolation or production authentication controls. See [known limitations](KNOWN_LIMITATIONS.md).

## Upgrade and installation

This is the first proposed public version. Follow [README.md](../README.md) for the Python 3.12+ quick start. Earlier local development databases use additive columns; back up sensitive SQLite data before upgrading. No hosted deployment is supplied.
