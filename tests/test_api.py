from fastapi.testclient import TestClient

from workforce_community.api import create_app


def test_auth_project_scope_and_complete_api(tmp_path):
    client = TestClient(create_app(str(tmp_path / "state.db"), "x" * 32))
    assert client.post("/api/projects", json={"name": "demo"}).status_code == 401
    headers = {"Authorization": "Bearer " + "x" * 32}
    first = client.post("/api/projects", json={"name": "one"}, headers=headers).json()["id"]
    second = client.post("/api/projects", json={"name": "two"}, headers=headers).json()["id"]
    run = client.post(
        f"/api/projects/{first}/runs", json={"objective": "demo"}, headers=headers
    ).json()
    assert (
        client.get(f"/api/projects/{second}/runs/{run['id']}", headers=headers).status_code == 409
    )
    assert client.get(f"/api/projects/{second}/runs", headers=headers).json() == []
    assert len(client.get("/api/projects", headers=headers).json()) == 2
    assert (
        client.post(f"/api/projects/{first}/runs/{run['id']}/advance", headers=headers).status_code
        == 409
    )
    response = client.post(
        f"/api/projects/{first}/runs/{run['id']}/approve",
        headers=headers,
        json={"approval_id": run["approval_id"], "digest": run["approval_digest"]},
    )
    assert response.status_code == 200
    for _ in range(3):
        response = client.post(f"/api/projects/{first}/runs/{run['id']}/advance", headers=headers)
        assert response.status_code == 200
    assert response.json()["state"] == "SUCCEEDED"
    assert response.json()["software_verified"] is False
    assert len(client.get("/api/roles", headers=headers).json()) == 11
    assert (
        client.get(f"/api/projects/{first}/runs", headers=headers).json()[0]["state"] == "SUCCEEDED"
    )


def test_live_mode_disabled_and_cross_project_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("WORKFORCE_ENABLE_PAID", "true")
    monkeypatch.setenv("WORKFORCE_PROVIDER", "openai")
    client = TestClient(create_app(str(tmp_path / "state.db"), "y" * 32))
    headers = {"Authorization": "Bearer " + "y" * 32}
    first = client.post("/api/projects", json={"name": "one"}, headers=headers).json()["id"]
    second = client.post("/api/projects", json={"name": "two"}, headers=headers).json()["id"]
    assert (
        client.post(
            f"/api/projects/{first}/runs",
            headers=headers,
            json={"objective": "x", "mode": "LIVE_UNVERIFIED"},
        ).status_code
        == 409
    )
    run = client.post(
        f"/api/projects/{first}/runs", headers=headers, json={"objective": "x"}
    ).json()
    response = client.post(
        f"/api/projects/{second}/runs/{run['id']}/approve",
        headers=headers,
        json={"approval_id": run["approval_id"], "digest": run["approval_digest"]},
    )
    assert response.status_code == 409
    assert (
        client.get(f"/api/projects/{first}/runs/{run['id']}", headers=headers).json()["state"]
        == "PENDING_APPROVAL"
    )
