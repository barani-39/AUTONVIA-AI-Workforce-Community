# API and SDK reference

All `/api` endpoints require `Authorization: Bearer <owner token>`. Mutations use JSON; errors return an HTTP status and a short detail. The API is for a single owner and local loopback use.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/projects` | Create a project (`name`) |
| GET | `/api/projects` | List projects |
| GET | `/api/roles` | List generic role descriptions and status |
| POST | `/api/projects/{id}/runs` | Create run (`objective`, optional `roles`, `mode`) |
| GET | `/api/projects/{id}/runs` | List bounded run history |
| GET | `/api/projects/{id}/runs/{run}` | Inspect messages and audit events |
| POST | `/api/projects/{id}/runs/{run}/approve` | Decide exact action (`approval_id`, `digest`) |
| POST | `/api/projects/{id}/runs/{run}/advance` | Advance one role |
| POST | `/api/projects/{id}/runs/{run}/cancel` | Cancel pending or active run |

The Python `WorkforceClient` mirrors these operations. See `examples/quickstart.py`. A run starts with a one-hour exact digest approval, checked again when each role advances. Alpha accepts only `SIMULATED`; any live-mode request is rejected even if paid-provider environment flags are set. `software_verified` is always false.
