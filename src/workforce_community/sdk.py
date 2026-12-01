"""Small typed HTTP client for the public API."""

import httpx


class WorkforceClient:
    def __init__(self, base_url: str, token: str):
        self.client = httpx.Client(base_url=base_url, headers={"Authorization": f"Bearer {token}"})

    def close(self):
        self.client.close()

    def _request(self, method: str, path: str, **kwargs) -> dict:
        response = self.client.request(method, path, **kwargs)
        response.raise_for_status()
        return response.json()

    def create_project(self, name: str) -> dict:
        return self._request("POST", "/api/projects", json={"name": name})

    def projects(self) -> list[dict]:
        return self._request("GET", "/api/projects")

    def roles(self) -> dict:
        return self._request("GET", "/api/roles")

    def start(self, project_id: str, objective: str, roles: list[str] | None = None) -> dict:
        return self._request(
            "POST",
            f"/api/projects/{project_id}/runs",
            json={"objective": objective, "roles": roles},
        )

    def approve(self, project_id: str, run_id: str, approval_id: str, digest: str) -> dict:
        return self._request(
            "POST",
            f"/api/projects/{project_id}/runs/{run_id}/approve",
            json={"approval_id": approval_id, "digest": digest},
        )

    def advance(self, project_id: str, run_id: str) -> dict:
        return self._request("POST", f"/api/projects/{project_id}/runs/{run_id}/advance")

    def detail(self, project_id: str, run_id: str) -> dict:
        return self._request("GET", f"/api/projects/{project_id}/runs/{run_id}")

    def runs(self, project_id: str) -> list[dict]:
        return self._request("GET", f"/api/projects/{project_id}/runs")

    def cancel(self, project_id: str, run_id: str) -> dict:
        return self._request("POST", f"/api/projects/{project_id}/runs/{run_id}/cancel")
