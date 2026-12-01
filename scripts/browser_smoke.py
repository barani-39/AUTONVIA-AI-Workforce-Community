"""Optional real Chrome check with its own disposable loopback server."""

import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from playwright.sync_api import sync_playwright


def main():
    with tempfile.TemporaryDirectory() as directory:
        with socket.socket() as bound:
            bound.bind(("127.0.0.1", 0))
            port = bound.getsockname()[1]
        token = "x" * 32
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
                    if httpx.get(base, timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Local server did not start")
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(channel="chrome", headless=True)
                page = browser.new_page(viewport={"width": 390, "height": 844})
                page.goto(base)
                assert "SIMULATED" in page.locator(".badge").inner_text()
                page.locator("#token").fill(token)
                page.locator("#create").click()
                page.get_by_text("PENDING_APPROVAL", exact=False).first.wait_for()
                page.locator("#approve").click()
                page.get_by_text("READY", exact=False).first.wait_for()
                for _ in range(3):
                    page.locator("#advance").click()
                    page.wait_for_timeout(100)
                page.get_by_text("SUCCEEDED", exact=False).first.wait_for()
                assert "software verified: false" in page.locator("#status").inner_text()
                page.locator("#load").click()
                assert page.locator("#history button").count() >= 1
                if len(sys.argv) == 3 and sys.argv[1] == "--screenshot":
                    page.set_viewport_size({"width": 1200, "height": 800})
                    page.screenshot(path=sys.argv[2], full_page=True)
                print("Responsive Chrome dashboard workflow: PASS")
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    main()
