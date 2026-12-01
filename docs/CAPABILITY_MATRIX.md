# Capability matrix

| Capability | Current status | Limit |
| --- | --- | --- |
| Eleven role definitions | Implemented | Generic prompts; competence unevaluated |
| Bounded orchestration | Implemented | Chosen sequence of up to eleven distinct roles; no recursive delegation or DAG |
| Agent communication | Implemented | Previous strict JSON handoff passed as untrusted data; invalid output fails |
| Scoped memory | Implemented | Project-key SQLite store; API exposure pending |
| Human approval | Implemented | One exact initial action; no per-step approvals |
| Authentication | Implemented | Single-owner Bearer token |
| Dashboard | Implemented | Responsive run flow, step view, approval and history |
| Python SDK | Implemented | Core run endpoints |
| API-based live inference | Deferred | OpenAI, Gemini, Anthropic and compatible protocol adapters are mock-tested; real HTTP transport is hard-disabled in Alpha |
| Software verification | Not implemented | Always false |
| Multi-tenant isolation | Not claimed | Single owner |
