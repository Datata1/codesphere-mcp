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
        "4. Sync landscape: deploy(workspace_id, profile='default'). "
        "This ONLY syncs the profile config — it does NOT start any stages!\n"
        "5. Start prepare: start_pipeline_stage(workspace_id, 'prepare', profile='default') "
        "then wait_for_stage(workspace_id, 'prepare').\n"
        "6. Start test: start_pipeline_stage(workspace_id, 'test', profile='default') "
        "then wait_for_stage(workspace_id, 'test').\n"
        "7. Start run: start_pipeline_stage(workspace_id, 'run', profile='default') "
        "then check_deployment_health(workspace_id, port) — do NOT wait_for_stage on 'run'.\n\n"
        "CRITICAL RULES:\n"
        "- NEVER call wait_for_stage without calling start_pipeline_stage first.\n"
        "- ALWAYS pass the profile name to start_pipeline_stage.\n"
        "- NEVER wait_for_stage on 'run' — it runs forever. Use check_deployment_health.\n"
        "- deploy() only syncs — you must start stages yourself after syncing.\n\n"
        "UPDATING A RUNNING APP:\n"
        "- After changing files or the profile, call deploy again to re-sync, "
        "then start_pipeline_stage for each stage again.\n\n"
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
