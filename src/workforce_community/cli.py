"""Local-only server entry point."""

import os

import uvicorn

from workforce_community.api import create_app


def main():
    port = int(os.environ.get("WORKFORCE_COMMUNITY_PORT", "8765"))
    if not 1 <= port <= 65535:
        raise ValueError("Invalid local port")
    uvicorn.run(create_app(), host="127.0.0.1", port=port)


if __name__ == "__main__":
    main()
