import os
import socket
import threading
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from .agent import ask
from .store import CLIENTS, Conflict, Store

web = Path(__file__).parent / "web"
db = Store()


@asynccontextmanager
async def lifespan(app):
    db.init()
    yield


async def home(request):
    return FileResponse(web / "index.html")


async def api(request):
    try:
        if request.method == "GET":
            view = await run_in_threadpool(
                db.view, request.query_params.get("client", CLIENTS[0])
            )
            return JSONResponse({**view, "model": bool(os.getenv("RECALL_MODEL"))})
        if (
            request.headers.get("x-recall") != "1"
            or int(request.headers.get("content-length", "0")) > 12000
        ):
            return JSONResponse({"error": "Invalid request."}, 400)
        data = await request.json()
        if request.url.path == "/ask":
            return JSONResponse(
                await run_in_threadpool(ask, data["client"], data["question"], db)
            )
        await run_in_threadpool(db.change, **data)
        return JSONResponse({"ok": True})
    except (ValueError, KeyError, TypeError) as e:
        return JSONResponse(
            {"error": str(e) if isinstance(e, ValueError) else "Invalid request."},
            409 if isinstance(e, Conflict) else 400,
        )


app = Starlette(
    lifespan=lifespan,
    routes=[
        Route("/", home),
        Route("/memory", api, methods=["GET", "POST"]),
        Route("/ask", api, methods=["POST"]),
        Mount("/static", app=StaticFiles(directory=web)),
    ],
)


async def local(request, call_next):
    host = request.headers.get("host", "")
    if (
        host.split(":")[0] not in ("localhost", "127.0.0.1", "testserver")
        or request.headers.get("origin", "http://" + host) != "http://" + host
    ):
        return JSONResponse({"error": "Use the local URL."}, 403)
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
    )
    return r


app.add_middleware(BaseHTTPMiddleware, dispatch=local)

if __name__ == "__main__":
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", int(os.getenv("RECALL_PORT", "0"))))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        print("Recall running at", url, flush=True)
        if not os.getenv("RECALL_NO_BROWSER"):
            threading.Timer(1.3, webbrowser.open, args=[url]).start()
        uvicorn.Server(uvicorn.Config(app, access_log=False)).run(sockets=[sock])
