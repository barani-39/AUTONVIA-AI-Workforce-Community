# Contributing

Propose changes through issues and pull requests. Describe the user-visible behavior, the affected trust boundary, and how you verified the change. Keep the `SIMULATED` disclosure accurate; never claim an agent is competent or software is verified without independent evidence. Keep all live and paid provider paths disabled in Alpha.

Use Python 3.12+ and the README quick start. Before a pull request, run `ruff check .`, `ruff format --check .`, `pytest`, and `python scripts/smoke_server.py`. Add focused tests for state, authorization, scope and provider boundary changes. Avoid changes that add shell, host filesystem, Docker socket or production credential access to agents.

Never submit credentials, private prompts, customer data, proprietary code or production artifacts. Follow [SECURITY.md](SECURITY.md) for private vulnerability reports and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) for participation standards. Contributions are reviewed by maintainer barani-39; submitting a pull request does not guarantee acceptance.
