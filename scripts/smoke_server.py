"""Run a real loopback server and exercise it with an independent HTTP client."""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx

from workforce_community.sdk import WorkforceClient


def main():
    token = secrets.token_urlsafe(32)
    with tempfile.TemporaryDirectory() as directory:
        with socket.socket() as bound:
            bound.bind(("127.0.0.1", 0))
            port = bound.getsockname()[1]
        env = dict(
            os.environ,
            WORKFORCE_COMMUNITY_TOKEN=token,
            WORKFORCE_COMMUNITY_DB=str(Path(directory) / "state.db"),
            WORKFORCE_COMMUNITY_PORT=str(port),
        )
        process = subprocess.Popen(
            [sys.executable, "-m", "workforce_community.cli"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        try:
            base = f"http://127.0.0.1:{port}"
            for _ in range(40):
                try:
                    if httpx.get(base + "/", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Server did not start")
            assert httpx.post(base + "/api/projects", json={"name": "x"}).status_code == 401
            with httpx.Client(base_url=base, headers={"Authorization": f"Bearer {token}"}) as raw:
                assert len(raw.get("/api/roles").json()) == 11
            client = WorkforceClient(base, token)
            try:
                project = client.create_project("smoke")
                run = client.start(project["id"], "Draft a checklist")
                client.approve(project["id"], run["id"], run["approval_id"], run["approval_digest"])
                for _ in range(3):
                    result = client.advance(project["id"], run["id"])
                assert result["state"] == "SUCCEEDED"
                assert result["software_verified"] is False
                print("Real HTTP + SDK smoke: PASS; SIMULATED; software_verified=false")
            finally:
                client.close()
            example_env = dict(env, WORKFORCE_COMMUNITY_URL=base)
            example = subprocess.run(
                [sys.executable, "examples/quickstart.py"],
                env=example_env,
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            assert "software_verified: False" in example.stdout
            print("Packaged quick-start example: PASS")
        finally:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
