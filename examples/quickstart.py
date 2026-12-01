"""Run after starting the local server; reads the token from the environment."""

import os

from workforce_community.sdk import WorkforceClient

client = WorkforceClient(
    os.environ.get("WORKFORCE_COMMUNITY_URL", "http://127.0.0.1:8765"),
    os.environ["WORKFORCE_COMMUNITY_TOKEN"],
)
try:
    project = client.create_project("SDK example")
    run = client.start(project["id"], "Create a launch checklist")
    print("SIMULATED run:", run["id"])
    client.approve(project["id"], run["id"], run["approval_id"], run["approval_digest"])
    for _ in range(3):
        result = client.advance(project["id"], run["id"])
    print(result["state"], "software_verified:", result["software_verified"])
finally:
    client.close()
