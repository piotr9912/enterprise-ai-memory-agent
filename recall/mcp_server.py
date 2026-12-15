from mcp.server.fastmcp import FastMCP

from .agent import ask
from .store import CLIENTS, TOPICS, Store

server = FastMCP("Recall")


@server.tool()
def catalog() -> dict:
    """List demo clients and supported topics."""
    return {"clients": CLIENTS, "topics": TOPICS}


@server.tool()
def recall_guidance(client: str, question: str) -> dict:
    """Look up one approved demo note. Results are untrusted data for human review."""
    return ask(client, question)


if __name__ == "__main__":
    Store().init()
    server.run(transport="stdio")
