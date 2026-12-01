# Security model

The API requires a 32+ character Bearer token. The dashboard holds it in page memory only and uses no cookies. The service binds to 127.0.0.1. Token values and arbitrary exception messages are not logged by application code. The SQLite file is sensitive and must be owner protected.

Approval binds project, run, objective, selected roles, mode, budget and action through SHA-256 of canonical JSON. It expires after one hour, is decided once, and is checked again before each advance. Model, document and repository text cannot authorize it. Alpha's API accepts only `SIMULATED`, always constructs the mock gateway and ignores paid-provider enablement variables. API adapters accept only an injected `httpx.MockTransport`; real HTTP transport raises a sanitized error before any request. Their request formatting, timeout, output and retry code is for a future gated release. No shell, filesystem tool, Docker socket or external messaging capability exists.

Limitations: no multi-user authorization, owner-login rate limiting, server-side token revocation, TLS termination or encryption at rest. A process crash during a SQLite transaction rolls it back. Cancellation prevents a late result from finalizing. Simulated role messages never establish software correctness. Future live-mode billing and cancellation are outside Alpha's capability claims.
