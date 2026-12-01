# Known limitations

- The role descriptions are basic templates, not evaluated professional agents. Workflow dependencies are a bounded sequence; there is no arbitrary DAG or recursive delegation.
- Live provider HTTP adapters are tested with mock transports only. Alpha rejects live runs and refuses real provider transport. Persisted estimated reservations are code for a future gated release, not a qualified billing system. Actual provider billing has not been reconciled.
- Cancellation prevents a late response from finalizing a cancelled run. It cannot interrupt an HTTP request already in flight; the 15-second client timeout bounds each attempt. A configured retry can make two attempts for 429/503 responses.
- An interrupted RUNNING attempt needs explicit `Store.recover` and becomes FAILED without replay. No automatic retry or resume is available.
- One owner token protects all projects. Project scoping prevents accidental cross-project access but is not multi-tenant isolation. No rate limiter protects the owner login, and no TLS termination or at-rest encryption is provided.
- The dashboard shows current status and history, with a fixed set of role sequences. The token is held only in page memory; a refresh requires re-entry.
- No generated code execution, software QA verification, benchmarks, deployments, or business metrics exist.
