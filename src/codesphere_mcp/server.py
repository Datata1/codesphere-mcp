"""Codesphere MCP Server — core server setup with SDK lifecycle management."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from mcp.server.fastmcp import FastMCP

from codesphere import CodesphereSDK


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[dict]:
    """Manage the CodesphereSDK lifecycle.

    The SDK client is opened once and shared across all tool invocations
    via the context dict. It is closed when the server shuts down.
    """
    # Validate token is set before attempting to create the SDK
    token = os.environ.get("CS_TOKEN")
    if not token:
        raise RuntimeError(
            "CS_TOKEN environment variable is required. "
            "Set it to your Codesphere API access token."
        )

    sdk = CodesphereSDK()
    await sdk.open()
    try:
        yield {"sdk": sdk}
    finally:
        await sdk.close()


mcp = FastMCP(
    "Codesphere",
    instructions=(
        "You are an agent that manages projects on the Codesphere cloud platform. "
        "You can create workspaces, deploy applications, manage CI/CD pipelines, "
        "configure environment variables, manage custom domains, and more. "
        "Always list available teams first to get team_id, then list workspaces "
        "to get workspace_id before performing workspace-specific operations. "
        "Use the metadata tools (list_plans, list_images, list_datacenters) to "
        "discover available configurations before creating workspaces."
    ),
    lifespan=lifespan,
)


# --- Register all tools, prompts, and resources ---

from .tools import teams  # noqa: E402, F401
from .tools import workspaces  # noqa: E402, F401
from .tools import deployment  # noqa: E402, F401
from .tools import profiles  # noqa: E402, F401
from .tools import env_vars  # noqa: E402, F401
from .tools import git  # noqa: E402, F401
from .tools import logs  # noqa: E402, F401
from .tools import metadata  # noqa: E402, F401
from .tools import domains  # noqa: E402, F401
from .tools import usage  # noqa: E402, F401
from .prompts import migrate  # noqa: E402, F401
from .prompts import deploy  # noqa: E402, F401
from .prompts import troubleshoot  # noqa: E402, F401
from .resources import platform_info  # noqa: E402, F401


def main():
    """Run the MCP server."""
    mcp.run()
