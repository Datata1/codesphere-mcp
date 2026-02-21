"""Environment variable tools."""

from __future__ import annotations

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def get_env_vars(ctx: Context, workspace_id: int) -> str:
    """Get all environment variables for a workspace.

    Args:
        workspace_id: The ID of the workspace.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    env_vars = await ws.env_vars.get()
    if not env_vars:
        return f"No environment variables set for workspace {workspace_id}."
    lines = [f"Environment variables for workspace {workspace_id}:"]
    for ev in env_vars:
        lines.append(f"  {ev.name}={ev.value}")
    return "\n".join(lines)


@mcp.tool()
async def set_env_vars(
    ctx: Context, workspace_id: int, env_vars: list[dict[str, str]]
) -> str:
    """Set or update environment variables for a workspace.

    Replaces the entire set of environment variables. Include all variables
    you want to keep, plus any new ones.

    Args:
        workspace_id: The ID of the workspace.
        env_vars: List of env vars, each as {"name": "KEY", "value": "VAL"}.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.env_vars.set(env_vars)
    names = ", ".join(e["name"] for e in env_vars)
    return f"Environment variables set for workspace {workspace_id}: {names}"


@mcp.tool()
async def delete_env_vars(
    ctx: Context, workspace_id: int, names: list[str]
) -> str:
    """Delete environment variables from a workspace.

    Args:
        workspace_id: The ID of the workspace.
        names: List of environment variable names to delete.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.env_vars.delete(names)
    return f"Deleted environment variables from workspace {workspace_id}: {', '.join(names)}"
