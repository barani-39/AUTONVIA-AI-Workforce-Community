"""Single-owner, simulated-by-default workflow engine."""

import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

from workforce_community.handoff import validate_handoff
from workforce_community.providers import Gateway, ModelRequest, ProviderError
from workforce_community.roles import CATALOG, DEFAULT_ROLES

ROLES = DEFAULT_ROLES
STATES = ("PENDING_APPROVAL", "READY", "RUNNING", "SUCCEEDED", "FAILED", "CANCELLED")


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY, name TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
                    objective TEXT NOT NULL, state TEXT NOT NULL, step INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL, roles_json TEXT NOT NULL DEFAULT '["ATLAS","SCOUT","VERA"]',
                    mode TEXT NOT NULL DEFAULT 'SIMULATED', budget_usd REAL NOT NULL DEFAULT 0,
                    reserved_usd REAL NOT NULL DEFAULT 0, reservation_usd REAL NOT NULL DEFAULT 0,
                    global_budget_usd REAL NOT NULL DEFAULT 0, request_limit INTEGER NOT NULL DEFAULT 0,
                    requests_reserved INTEGER NOT NULL DEFAULT 0, retry_slots INTEGER NOT NULL DEFAULT 1);
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
                    digest TEXT NOT NULL, decision TEXT, expires_at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id),
                    role TEXT NOT NULL, content TEXT NOT NULL, created_at REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS memory (
                    project_id TEXT NOT NULL REFERENCES projects(id), key TEXT NOT NULL,
                    value TEXT NOT NULL, PRIMARY KEY(project_id,key));
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT NOT NULL REFERENCES runs(id),
                    kind TEXT NOT NULL, detail TEXT NOT NULL, created_at REAL NOT NULL);
                CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT, 'immutable event'); END;
                CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT, 'immutable event'); END;
                CREATE TRIGGER IF NOT EXISTS messages_no_update BEFORE UPDATE ON messages
                    BEGIN SELECT RAISE(ABORT, 'immutable message'); END;
                CREATE TRIGGER IF NOT EXISTS messages_no_delete BEFORE DELETE ON messages
                    BEGIN SELECT RAISE(ABORT, 'immutable message'); END;
            """)
            existing = {row["name"] for row in db.execute("PRAGMA table_info(runs)")}
            additions = {
                "roles_json": 'TEXT NOT NULL DEFAULT \'["ATLAS","SCOUT","VERA"]\'',
                "mode": "TEXT NOT NULL DEFAULT 'SIMULATED'",
                "budget_usd": "REAL NOT NULL DEFAULT 0",
                "reserved_usd": "REAL NOT NULL DEFAULT 0",
                "reservation_usd": "REAL NOT NULL DEFAULT 0",
                "global_budget_usd": "REAL NOT NULL DEFAULT 0",
                "request_limit": "INTEGER NOT NULL DEFAULT 0",
                "requests_reserved": "INTEGER NOT NULL DEFAULT 0",
                "retry_slots": "INTEGER NOT NULL DEFAULT 1",
            }
            for name, definition in additions.items():
                if name not in existing:
                    db.execute(f"ALTER TABLE runs ADD COLUMN {name} {definition}")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise
        finally:
            db.close()

    def project(self, name: str) -> str:
        if not 1 <= len(name) <= 120:
            raise ValueError("Invalid project name")
        project_id = uuid.uuid4().hex
        with self.connect() as db:
            db.execute("INSERT INTO projects VALUES (?,?)", (project_id, name))
        return project_id

    def projects(self) -> list[dict]:
        with self.connect() as db:
            return [
                dict(row) for row in db.execute("SELECT id,name FROM projects ORDER BY rowid DESC")
            ]

    def runs(self, project_id: str) -> list[dict]:
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone():
                raise ValueError("Project not found")
            return [
                dict(row)
                for row in db.execute(
                    "SELECT id,objective,state,step,mode,created_at FROM runs WHERE project_id=? "
                    "ORDER BY created_at DESC LIMIT 100",
                    (project_id,),
                )
            ]

    def start(
        self,
        project_id: str,
        objective: str,
        roles=None,
        mode="SIMULATED",
        *,
        budget_usd=0.0,
        reservation_usd=0.0,
        global_budget_usd=0.0,
        request_limit=0,
        retry_slots=1,
    ) -> dict:
        if not 1 <= len(objective) <= 4000:
            raise ValueError("Invalid objective")
        roles = tuple(DEFAULT_ROLES if roles is None else roles)
        if (
            not 1 <= len(roles) <= 11
            or len(set(roles)) != len(roles)
            or any(role not in CATALOG for role in roles)
        ):
            raise ValueError("Invalid or repeated role")
        if mode not in ("SIMULATED", "LIVE_UNVERIFIED"):
            raise ValueError("Invalid mode")
        if mode == "LIVE_UNVERIFIED" and not (
            0 < reservation_usd * retry_slots <= budget_usd <= global_budget_usd
            and 1 <= request_limit <= 100
            and retry_slots in (1, 2)
        ):
            raise ValueError("Live mode requires bounded persistent budget")
        run_id, approval_id = uuid.uuid4().hex, uuid.uuid4().hex
        digest = hashlib.sha256(
            _canonical(
                {
                    "project": project_id,
                    "run": run_id,
                    "objective": objective,
                    "roles": roles,
                    "mode": mode,
                    "budget_usd": budget_usd,
                    "reservation_usd": reservation_usd,
                    "global_budget_usd": global_budget_usd,
                    "request_limit": request_limit,
                    "retry_slots": retry_slots,
                    "action": "advance",
                }
            ).encode()
        ).hexdigest()
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone():
                raise ValueError("Project not found")
            db.execute(
                "INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    run_id,
                    project_id,
                    objective,
                    STATES[0],
                    0,
                    time.time(),
                    json.dumps(roles),
                    mode,
                    budget_usd,
                    0,
                    reservation_usd,
                    global_budget_usd,
                    request_limit,
                    0,
                    retry_slots,
                ),
            )
            db.execute(
                "INSERT INTO approvals VALUES (?,?,?,?,?)",
                (approval_id, run_id, digest, None, time.time() + 3600),
            )
            self._event(db, run_id, "CREATED", mode)
        return {
            "id": run_id,
            "project_id": project_id,
            "state": STATES[0],
            "approval_id": approval_id,
            "approval_digest": digest,
            "mode": mode,
            "roles": roles,
        }

    def approve(self, project_id: str, run_id: str, approval_id: str, digest: str) -> None:
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            approval = db.execute(
                "SELECT * FROM approvals WHERE id=? AND run_id=?", (approval_id, run_id)
            ).fetchone()
            if (
                run["state"] != STATES[0]
                or approval is None
                or approval["decision"] is not None
                or approval["expires_at"] < time.time()
                or approval["digest"] != digest
            ):
                raise ValueError("Approval unavailable or mismatched")
            db.execute("UPDATE approvals SET decision='APPROVED' WHERE id=?", (approval_id,))
            db.execute("UPDATE runs SET state='READY' WHERE id=?", (run_id,))
            self._event(db, run_id, "APPROVED", approval_id)

    def advance(self, project_id: str, run_id: str, gateway: Gateway | None = None) -> dict:
        role, objective, previous, mode = self.claim(project_id, run_id)
        gateway = gateway or Gateway()
        if mode == "LIVE_UNVERIFIED" and gateway.provider.name == "mock":
            self.fail(project_id, run_id, "LIVE_PROVIDER_MISSING")
            raise ValueError("Live provider unavailable")
        if mode == "SIMULATED" and gateway.provider.name != "mock":
            self.fail(project_id, run_id, "MODE_MISMATCH")
            raise ValueError("Provider mode mismatch")
        try:
            result = gateway.generate(
                ModelRequest(role, CATALOG[role].instruction, objective, previous)
            )
            if result.mode != mode:
                raise ProviderError("Provider mode mismatch")
            content = validate_handoff(result.content, role)
            if json.loads(content)["disclosure"] != mode:
                raise ProviderError("Handoff mode mismatch")
        except (ProviderError, ValueError):
            self.fail(project_id, run_id, "PROVIDER_FAILED")
            raise ValueError("Provider failed") from None
        self.finish(project_id, run_id, role, content)
        return self.detail(project_id, run_id)

    def claim(self, project_id: str, run_id: str):
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            roles = json.loads(run["roles_json"])
            if run["state"] != "READY" or run["step"] >= len(roles):
                raise ValueError("Run is not ready")
            grant = db.execute(
                "SELECT decision,expires_at FROM approvals WHERE run_id=?", (run_id,)
            ).fetchone()
            if (
                grant is None
                or grant["decision"] != "APPROVED"
                or grant["expires_at"] < time.time()
            ):
                raise ValueError("Approved action is unavailable or expired")
            if run["mode"] == "LIVE_UNVERIFIED":
                reserve = run["reservation_usd"] * run["retry_slots"]
                global_reserved = db.execute(
                    "SELECT COALESCE(SUM(reserved_usd),0) FROM runs"
                ).fetchone()[0]
                if (
                    run["reserved_usd"] + reserve > run["budget_usd"]
                    or global_reserved + reserve > run["global_budget_usd"]
                    or run["requests_reserved"] + run["retry_slots"] > run["request_limit"]
                ):
                    raise ValueError("Persistent provider budget exhausted")
                db.execute(
                    "UPDATE runs SET reserved_usd=reserved_usd+?, "
                    "requests_reserved=requests_reserved+? WHERE id=?",
                    (reserve, run["retry_slots"], run_id),
                )
                self._event(db, run_id, "BUDGET_RESERVED", f"{reserve:.4f} USD maximum estimate")
            db.execute("UPDATE runs SET state='RUNNING' WHERE id=?", (run_id,))
            role = roles[run["step"]]
            self._event(db, run_id, "RUNNING", role)
            previous = db.execute(
                "SELECT content FROM messages WHERE run_id=? ORDER BY created_at DESC LIMIT 1",
                (run_id,),
            ).fetchone()
            return role, run["objective"], previous["content"] if previous else None, run["mode"]

    def finish(self, project_id: str, run_id: str, role: str, content: str):
        if not 1 <= len(content) <= 8000:
            raise ValueError("Invalid response length")
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            roles = json.loads(run["roles_json"])
            if run["state"] != "RUNNING" or roles[run["step"]] != role:
                raise ValueError("Stale completion")
            db.execute(
                "INSERT INTO messages VALUES (?,?,?,?,?)",
                (uuid.uuid4().hex, run_id, role, content, time.time()),
            )
            step = run["step"] + 1
            state = "SUCCEEDED" if step == len(roles) else "READY"
            db.execute("UPDATE runs SET step=?,state=? WHERE id=?", (step, state, run_id))
            self._event(db, run_id, state, role)

    def fail(self, project_id: str, run_id: str, code: str):
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            if run["state"] != "RUNNING":
                raise ValueError("Run is not running")
            db.execute("UPDATE runs SET state='FAILED' WHERE id=?", (run_id,))
            self._event(db, run_id, "FAILED", code)

    def recover(self, project_id: str, run_id: str):
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            if run["state"] != "RUNNING":
                raise ValueError("No interrupted attempt")
            db.execute("UPDATE runs SET state='FAILED' WHERE id=?", (run_id,))
            self._event(db, run_id, "FAILED", "INTERRUPTED_NO_REPLAY")

    def cancel(self, project_id: str, run_id: str) -> None:
        with self.connect() as db:
            run = self._run(db, project_id, run_id)
            if run["state"] not in ("PENDING_APPROVAL", "READY", "RUNNING"):
                raise ValueError("Run cannot be cancelled")
            db.execute("UPDATE runs SET state='CANCELLED' WHERE id=?", (run_id,))
            self._event(db, run_id, "CANCELLED", "owner")

    def remember(self, project_id: str, key: str, value: str) -> None:
        if not 1 <= len(key) <= 100 or len(value) > 4000:
            raise ValueError("Invalid memory")
        with self.connect() as db:
            if not db.execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone():
                raise ValueError("Project not found")
            db.execute(
                "INSERT INTO memory VALUES (?,?,?) ON CONFLICT(project_id,key) DO UPDATE SET value=excluded.value",
                (project_id, key, value),
            )

    def recall(self, project_id: str, key: str) -> str | None:
        with self.connect() as db:
            row = db.execute(
                "SELECT value FROM memory WHERE project_id=? AND key=?", (project_id, key)
            ).fetchone()
            return row["value"] if row else None

    def detail(self, project_id: str, run_id: str) -> dict:
        with self.connect() as db:
            run = dict(self._run(db, project_id, run_id))
            roles = json.loads(run["roles_json"])
            messages = [
                dict(row)
                for row in db.execute(
                    "SELECT role,content,created_at FROM messages WHERE run_id=? ORDER BY created_at",
                    (run_id,),
                )
            ]
            events = [
                dict(row)
                for row in db.execute(
                    "SELECT kind,detail,created_at FROM events WHERE run_id=? ORDER BY id",
                    (run_id,),
                )
            ]
            return {
                **run,
                "roles": roles,
                "dependencies": [
                    {"role": role, "depends_on": roles[index - 1] if index else None}
                    for index, role in enumerate(roles)
                ],
                "messages": messages,
                "events": events,
                "software_verified": False,
            }

    @staticmethod
    def _run(db, project_id: str, run_id: str):
        run = db.execute(
            "SELECT * FROM runs WHERE id=? AND project_id=?", (run_id, project_id)
        ).fetchone()
        if run is None:
            raise ValueError("Run not found")
        return run

    @staticmethod
    def _event(db, run_id: str, kind: str, detail: str):
        db.execute(
            "INSERT INTO events(run_id,kind,detail,created_at) VALUES (?,?,?,?)",
            (run_id, kind, detail, time.time()),
        )
