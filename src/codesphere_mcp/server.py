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
        "configure environment variables, manage custom domains, and more.\n\n"
        "DISCOVERY WORKFLOW:\n"
        "1. Always list_teams first to get team_id.\n"
        "2. Use list_plans, list_images, list_datacenters to discover available configs.\n"
        "3. Use list_workspaces to find existing workspaces.\n\n"
        "DEPLOYMENT WORKFLOW (multi-server / landscape — this is the default):\n"
        "1. Create workspace (create_workspace).\n"
        "2. Write app files via execute_command.\n"
        "3. Create CI profile via save_profile with structured parameters "
        "(services list with plan, ports, steps; prepare_steps; test_steps). "
        "Do NOT write raw YAML — the tool generates validated YAML automatically.\n"
        "4. Deploy using deploy(workspace_id, profile='default'). "
        "This syncs the profile and runs prepare → test → run automatically.\n"
        "5. Do NOT use wait_for_stage on the 'run' stage — it runs indefinitely.\n"
        "6. Instead, use check_deployment_health(workspace_id, port, path) to verify "
        "the app is serving HTTP 200 with the expected content.\n\n"
        "ALTERNATIVE (manual stage control):\n"
        "- start_pipeline_stage(workspace_id, stage, profile='default') — always pass profile name.\n"
        "- wait_for_stage for 'prepare' and 'test' only.\n"
        "- For 'run', use check_deployment_health instead of wait_for_stage.\n\n"
        "UPDATING A RUNNING APP:\n"
        "- After changing files or the profile, call deploy again with the profile name. "
        "This re-syncs the profile and redeploys.\n\n"
        "PUBLIC URL PATTERN: https://<workspace_id>-<port>.app.codesphere.com/"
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
