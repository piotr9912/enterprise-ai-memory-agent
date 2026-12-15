# Recall · Enterprise AI Memory Agent

A local operations assistant for testing how an agent should handle changing guidance across sessions. Built with LangGraph, SQLite or PostgreSQL, and a read-only MCP interface. Optional local LLM via Ollama.

**The case.** Two clients are missing settlement instructions. Northstar sends an inquiry to Reference Data. Cedar uses its own onboarding desk. A new process arrives mid-shift. Can an analyst check the original source, approve a replacement and retrieve the new version the next morning?

## Run locally

Use Python 3.12–3.14. Windows users can double-click **start_windows.bat**. See [the Polish walkthrough](START_PL.md). On Linux or macOS run from the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m recall
```

The launcher binds to a free port on 127.0.0.1 and opens your browser. Set RECALL_NO_BROWSER=1 to suppress it or RECALL_PORT to select a port. Use Ctrl+C to stop. The first launch seeds five fictional notes across three clients. Run from the same directory to reuse recall.db.

## Three-minute demo

1. Ask Northstar about **Missing SSI**. Inspect OPS-142 and the decision trace. Switch to Cedar and compare CED-015.
2. On Northstar, add a Missing SSI note with source OPS-204. Ask again while it is pending. OPS-142 remains active.
3. Approve the note. Restart the app and repeat the query. OPS-204 now wins. Check Activity for the revision history.
4. Forget OPS-204. Recall withholds guidance. A superseded instruction never silently becomes active again.
5. Ask Orion about missing SSI or try an unrelated question. The assistant requests human review.

## How it works

LangGraph routes a question using cosine similarity over binary TF-IDF vectors of English and Polish examples. It requires a matching example or two overlapping terms and a minimum similarity of 0.43. A unique matched topic triggers a database lookup. Missing or ambiguous matches take the review branch. This small lexical classifier can miss paraphrases or misread negation. It does not infer general intent.

The selected client is explicit. Approved, unexpired notes are eligible through their expiry date in UTC. The response includes the verbatim text and its source label. A second read checks for changes during generation. The app persists reviewed guidance across sessions. It does not store a chat transcript. Each mutation checks the client revision and atomically updates the note and event history. A partial unique index enforces one approved row per client and topic. Review pending alternatives before approving them. Forget clears body and source in the live record. Topic, IDs and activity metadata remain. This is not secure erasure of backups or database logs.

### Optional local generation

With Ollama running locally and a local model installed, set RECALL_MODEL to the installed model name before starting. The agent sends the question and matched evidence to the loopback generate endpoint. The draft is separate, unverified and has no write tools. On failure the source remains available. Default mode uses no generative model or API key. Use fictional data only.

### PostgreSQL

Set DATABASE_URL to a dedicated PostgreSQL connection URI before starting either interface. Use a fresh database and an account with permission to create tables and indexes. Keep credentials outside Git. Existing SQLite records are not automatically copied. The same store implementation supports both engines.

### MCP over stdio

From an activated environment run `python -m recall.mcp_server`. Configure a compatible client with the absolute virtual environment Python executable, arguments `["-m", "recall.mcp_server"]` and the repository root as the working directory. Use the same DATABASE_URL when applicable. Tools are `catalog()` and `recall_guidance(client, question)`. Startup initializes the demo schema. No mutation tool is exposed. Only connect trusted clients because all fictional workspaces are selectable.

### Tests

Run `python -m unittest -v` for the local suite, including a real MCP subprocess. Run `python -m tests.postgres_check` only with DATABASE_URL pointing to an empty disposable test database. GitHub Actions covers Linux, Windows and PostgreSQL. Direct dependencies are pinned. Transitive packages may change.

### Scope

Single-user portfolio prototype. No authentication, role separation, independent approver verification or regulatory controls. Client filters are application logic. Source references are entered by users and do not verify external documents. No payment, trade or order is executed. Do not expose this service publicly or use it for financial decisions.
