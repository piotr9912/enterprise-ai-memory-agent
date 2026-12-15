import os
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from recall.agent import ask, classify
from recall.store import CLIENTS, TOPICS, Conflict, Store, now

A, B, C = CLIENTS


class Memory(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "test.db"
        self.db = Store(self.file)
        self.db.init()
        env = patch.dict(os.environ, RECALL_MODEL="")
        env.start()
        self.addCleanup(env.stop)

    def test_isolation(self):
        for c, src in [(A, "OPS-142"), (B, "CED-015")]:
            self.assertEqual(ask(c, "Brak SSI", self.db)["note"]["source"], src)
        self.assertFalse(ask(C, "Missing SSI", self.db).get("note"))
        self.assertFalse(ask(A, "Cedar missing SSI", self.db).get("note"))

    def test_router(self):
        for q, t in zip(
            ["brak SSI", "cash mismatch", "błąd rozrachunku", "przekazanie zmiany"],
            TOPICS,
        ):
            self.assertEqual(classify(q), t)
        for q in [
            "weather report",
            "SSI and cash break",
            "trade",
            "cash break and failed trade",
        ]:
            self.assertFalse(classify(q))

    def test_lifecycle(self):
        db = self.db
        db.change(A, 3, "Propose", topic=TOPICS[0], source="OPS-901", body="New note")
        self.assertEqual(ask(A, "SSI", db)["note"]["id"], 1)
        with self.assertRaises(Conflict):
            db.change(A, 3, "Approve", 4)
        db.change(A, 4, "Approve", 4)
        reopened = Store(self.file)
        reopened.init()
        self.assertEqual(ask(A, "SSI", reopened)["answer"], "New note")
        self.assertEqual(db.view(A)["notes"][-1]["status"], "Superseded")
        db.change(A, 5, "Forget", 4)
        self.assertFalse(ask(A, "SSI", db).get("note"))
        self.assertNotIn("New note", str(db.view(A)))

    def test_expiry(self):
        with patch("recall.store.now", return_value=now() + timedelta(days=366)):
            self.assertFalse(ask(A, "cash break", self.db).get("note"))

    def test_rollback(self):
        with self.assertRaises(ValueError):
            self.db.change(A, 3, "Approve", 1)
        self.assertEqual(self.db.view(A)["rev"], 3)

    def test_model_failure(self):
        import httpx

        with (
            patch.dict(os.environ, RECALL_MODEL="demo"),
            patch("httpx.Client.post", side_effect=httpx.ConnectError("offline")),
        ):
            result = ask(A, "SSI", self.db)
            self.assertEqual(result["trace"][-1], "Draft unavailable")
            self.assertEqual(result["note"]["body"], result["answer"])

    def test_api(self):
        from starlette.testclient import TestClient

        from recall import __main__ as ui

        with patch.object(ui, "db", self.db), TestClient(ui.app) as client:
            self.assertEqual(client.get("/").status_code, 200)
            self.assertEqual(client.post("/ask", json={}).status_code, 400)
            headers = {"X-Recall": "1"}
            r = client.post(
                "/ask", headers=headers, json={"client": A, "question": "SSI"}
            )
            self.assertEqual(r.json()["note"]["source"], "OPS-142")
            self.assertEqual(
                client.get("/", headers={"host": "example.com"}).status_code, 403
            )
            r = client.post(
                "/memory",
                headers=headers,
                json={"client": A, "rev": 1, "action": "Forget", "id": 2},
            )
            self.assertEqual(r.status_code, 409)

    def test_mcp(self):
        import asyncio

        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        async def run():
            params = StdioServerParameters(
                command=sys.executable,
                args=["-m", "recall.mcp_server"],
                cwd=self.tmp.name,
                env={"PYTHONPATH": str(Path.cwd()), "PYTHONUTF8": "1"},
            )
            async with (
                stdio_client(params) as (read, write),
                ClientSession(read, write) as session,
            ):
                await session.initialize()
                self.assertEqual(len((await session.list_tools()).tools), 2)
                r = await session.call_tool(
                    "recall_guidance", {"client": A, "question": "SSI"}
                )
                self.assertFalse(r.isError)
                self.assertIn("OPS-142", str(r.content))

        asyncio.run(run())
