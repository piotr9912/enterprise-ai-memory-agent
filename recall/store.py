"""One casebook per client. Mutations serialize on that client's revision."""

import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta

CLIENTS = ("Northstar Capital", "Cedar Partners", "Orion Asset Management")
TOPICS = ("Missing SSI", "Cash break", "Failed trade", "Shift handover")
SEED = (
    (
        0,
        0,
        "Check the approved instruction register. If the record is missing, open a ticket with Reference Data and attach the trade ID. Keep settlement on hold.",
        "OPS-142",
    ),
    (
        0,
        1,
        "Compare the ledger and custodian statement by currency and value date. Route the unmatched entry to Cash Control.",
        "REC-031",
    ),
    (
        0,
        2,
        "Check the custodian status and failure reason. Assign the case to Settlements and record the next review time.",
        "SET-088",
    ),
    (
        1,
        0,
        "Escalate missing instructions to the Cedar onboarding desk. Include the account alias and request an independent review.",
        "CED-015",
    ),
    (
        2,
        3,
        "Record each open case, its owner and the next checkpoint. Ask the incoming shift to confirm receipt.",
        "ORI-211",
    ),
)
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS clients (client TEXT PRIMARY KEY, rev INTEGER NOT NULL)",
    """CREATE TABLE IF NOT EXISTS notes (
    client TEXT REFERENCES clients, id INTEGER, topic TEXT NOT NULL, body TEXT NOT NULL,
    source TEXT NOT NULL, expires TEXT NOT NULL, status TEXT NOT NULL, created TEXT NOT NULL,
    PRIMARY KEY(client,id))""",
    """CREATE UNIQUE INDEX IF NOT EXISTS one_active ON notes(client,topic)
    WHERE status='Approved'""",
    """CREATE TABLE IF NOT EXISTS events (
    client TEXT REFERENCES clients, rev INTEGER, note INTEGER, action TEXT, stamp TEXT,
    PRIMARY KEY(client,rev))""",
)


def now():
    return datetime.now(UTC)


class Conflict(ValueError):
    pass


class Store:
    def __init__(self, path=None):
        self.url = os.getenv("DATABASE_URL") if path is None else None
        self.path = path or "recall.db"
        self.engine = "PostgreSQL" if self.url else "SQLite"

    @contextmanager
    def connect(self):
        if self.url:
            import psycopg
            from psycopg.rows import dict_row

            db = psycopg.connect(self.url, row_factory=dict_row)
        else:
            db = sqlite3.connect(self.path, timeout=10)
            db.row_factory = sqlite3.Row
        with closing(db), db:

            def sql(query, args=()):
                return db.execute(query.replace("?", "%s") if self.url else query, args)

            yield sql

    def init(self):
        with self.connect() as sql:
            for stmt in SCHEMA:
                sql(stmt)
            for i, client in enumerate(CLIENTS):
                if not sql(
                    "INSERT INTO clients VALUES (?,0) ON CONFLICT DO NOTHING", (client,)
                ).rowcount:
                    continue
                rev = 0
                for c, t, body, src in SEED:
                    if c != i:
                        continue
                    rev += 1
                    stamp = now()
                    sql(
                        "INSERT INTO notes VALUES (?,?,?,?,?,?,?,?)",
                        (
                            client,
                            rev,
                            TOPICS[t],
                            body,
                            src,
                            str(stamp.date() + timedelta(days=365)),
                            "Approved",
                            stamp.isoformat(),
                        ),
                    )
                    sql(
                        "INSERT INTO events VALUES (?,?,?,?,?)",
                        (client, rev, rev, "Demo approved", stamp.isoformat()),
                    )
                sql("UPDATE clients SET rev=? WHERE client=?", (rev, client))

    def view(self, client):
        if client not in CLIENTS:
            raise ValueError("Choose a demo client.")
        with self.connect() as sql:
            sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
                if self.url
                else "BEGIN"
            )
            rev = sql("SELECT rev FROM clients WHERE client=?", (client,)).fetchone()[
                "rev"
            ]
            notes = [
                dict(r)
                for r in sql(
                    "SELECT * FROM notes WHERE client=? ORDER BY id DESC", (client,)
                )
            ]
            events = [
                dict(r)
                for r in sql(
                    "SELECT * FROM events WHERE client=? ORDER BY rev DESC LIMIT 50",
                    (client,),
                )
            ]
        for n in notes:
            if n["status"] in ("Pending", "Approved") and n["expires"] < str(
                now().date()
            ):
                n["status"] = "Expired"
        return {
            "client": client,
            "rev": rev,
            "notes": notes,
            "events": events,
            "engine": self.engine,
            "clients": CLIENTS,
            "topics": TOPICS,
        }

    def change(
        self, client, rev, action, id=None, topic="", body="", source="", days=90
    ):
        if client not in CLIENTS or type(rev) != int:
            raise ValueError("Invalid client or revision.")
        stamp = now()
        with self.connect() as sql:
            if not sql(
                "UPDATE clients SET rev=rev+1 WHERE client=? AND rev=?", (client, rev)
            ).rowcount:
                raise Conflict("Memory changed. Refresh before continuing.")
            if action == "Propose":
                if topic not in TOPICS or type(days) != int or not 1 <= days <= 365:
                    raise ValueError("Choose a topic and 1–365 days.")
                if not all(
                    isinstance(s, str) and 0 < len(s.strip()) <= limit
                    for s, limit in [(body, 600), (source, 64)]
                ):
                    raise ValueError("Enter a note and source reference.")
                id = rev + 1
                sql(
                    "INSERT INTO notes VALUES (?,?,?,?,?,?,?,?)",
                    (
                        client,
                        id,
                        topic,
                        body.strip(),
                        source.strip(),
                        str(stamp.date() + timedelta(days=days)),
                        "Pending",
                        stamp.isoformat(),
                    ),
                )
            else:
                if type(id) != int:
                    raise ValueError("Select a note.")
                n = sql(
                    "SELECT * FROM notes WHERE client=? AND id=?", (client, id)
                ).fetchone()
                if not n:
                    raise ValueError("Unknown note.")
                if (
                    action == "Approve"
                    and n["status"] == "Pending"
                    and n["expires"] >= str(stamp.date())
                ):
                    sql(
                        "UPDATE notes SET status='Superseded' WHERE client=? AND topic=? AND status='Approved'",
                        (client, n["topic"]),
                    )
                    sql(
                        "UPDATE notes SET status='Approved' WHERE client=? AND id=?",
                        (client, id),
                    )
                elif action == "Forget" and n["status"] != "Forgotten":
                    sql(
                        "UPDATE notes SET status='Forgotten',body='',source='' WHERE client=? AND id=?",
                        (client, id),
                    )
                else:
                    raise ValueError("Invalid transition or expired note.")
            sql(
                "INSERT INTO events VALUES (?,?,?,?,?)",
                (client, rev + 1, id, action, stamp.isoformat()),
            )
