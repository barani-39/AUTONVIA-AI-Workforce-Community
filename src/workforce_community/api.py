"""Authenticated local API and dashboard."""

import os
import secrets
from importlib.resources import files

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from workforce_community.core import Store
from workforce_community.providers import Gateway
from workforce_community.roles import CATALOG


class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class RunInput(BaseModel):
    objective: str = Field(min_length=1, max_length=4000)
    roles: list[str] | None = None
    mode: str = "SIMULATED"


class ApprovalInput(BaseModel):
    approval_id: str
    digest: str


def create_app(db_path: str | None = None, token: str | None = None) -> FastAPI:
    owner_token = token or os.environ.get("WORKFORCE_COMMUNITY_TOKEN", "")
    if len(owner_token) < 32:
        raise ValueError("WORKFORCE_COMMUNITY_TOKEN must be at least 32 characters")
    store = Store(db_path or os.environ.get("WORKFORCE_COMMUNITY_DB", "community.db"))
    gateway = Gateway()  # Alpha release lock: no environment flag can enable paid inference.
    app = FastAPI(title="AUTONVIA AI Workforce Community", version="0.1.0")

    async def authorized(authorization: str = Header(default="")):
        if not authorization.startswith("Bearer ") or not secrets.compare_digest(
            authorization[7:], owner_token
        ):
            raise HTTPException(401, "Unauthorized")

    def fail(error: ValueError):
        raise HTTPException(409, str(error)) from None

    @app.get("/", response_class=HTMLResponse)
    async def dashboard():
        return files("workforce_community").joinpath("dashboard.html").read_text()

    @app.post("/api/projects", dependencies=[Depends(authorized)])
    async def project(body: ProjectInput):
        return {"id": store.project(body.name), "name": body.name}

    @app.get("/api/projects", dependencies=[Depends(authorized)])
    async def projects():
        return store.projects()

    @app.get("/api/projects/{project_id}/runs", dependencies=[Depends(authorized)])
    async def runs(project_id: str):
        try:
            return store.runs(project_id)
        except ValueError as error:
            fail(error)

    @app.get("/api/roles", dependencies=[Depends(authorized)])
    async def roles():
        return {
            name: {"domain": role.domain, "instruction": role.instruction, "status": role.status}
            for name, role in CATALOG.items()
        }

    @app.post("/api/projects/{project_id}/runs", dependencies=[Depends(authorized)])
    async def start(project_id: str, body: RunInput):
        try:
            if body.mode != "SIMULATED":
                raise ValueError("Only SIMULATED mode is available in Alpha")
            return store.start(project_id, body.objective, body.roles)
        except ValueError as error:
            fail(error)

    @app.post(
        "/api/projects/{project_id}/runs/{run_id}/approve", dependencies=[Depends(authorized)]
    )
    async def approve(project_id: str, run_id: str, body: ApprovalInput):
        try:
            store.approve(project_id, run_id, body.approval_id, body.digest)
            return store.detail(project_id, run_id)
        except ValueError as error:
            fail(error)

    @app.post(
        "/api/projects/{project_id}/runs/{run_id}/advance", dependencies=[Depends(authorized)]
    )
    async def advance(project_id: str, run_id: str):
        try:
            return store.advance(project_id, run_id, gateway)
        except ValueError as error:
            fail(error)

    @app.post("/api/projects/{project_id}/runs/{run_id}/cancel", dependencies=[Depends(authorized)])
    async def cancel(project_id: str, run_id: str):
        try:
            store.cancel(project_id, run_id)
            return store.detail(project_id, run_id)
        except ValueError as error:
            fail(error)

    @app.get("/api/projects/{project_id}/runs/{run_id}", dependencies=[Depends(authorized)])
    async def detail(project_id: str, run_id: str):
        try:
            return store.detail(project_id, run_id)
        except ValueError as error:
            fail(error)

    return app
