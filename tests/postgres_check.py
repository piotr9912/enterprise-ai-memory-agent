"""Run against an empty disposable Postgres database only."""

import os

from recall.agent import ask
from recall.store import CLIENTS, TOPICS, Store

assert os.environ["DATABASE_URL"]
db = Store()
db.init()
a = CLIENTS[0]
assert db.view(a)["rev"] == 3
db.change(a, 3, "Propose", topic=TOPICS[1], source="PG-1", body="Review")
db.change(a, 4, "Approve", 4)
assert ask(a, "cash break", Store())["answer"] == "Review"
db.change(a, 5, "Forget", 4)
assert not ask(a, "cash break", db).get("note")
print("PostgreSQL OK")
