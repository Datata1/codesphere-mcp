"""Git tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def get_git_head(ctx: Context, workspace_id: int) -> str:
    """Get the current Git HEAD commit hash for a workspace.

    Args:
        workspace_id: The ID of the workspace.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    head = await ws.git.get_head()
    return f"Workspace {workspace_id} HEAD: {head.head}"


@mcp.tool()
async def git_pull(
    ctx: Context,
    workspace_id: int,
    remote: Optional[str] = None,
    branch: Optional[str] = None,
) -> str:
    """Pull the latest changes from the Git remote.

    Args:
        workspace_id: The ID of the workspace.
        remote: Optional remote name (default: origin).
        branch: Optional branch name to pull.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.git.pull(remote=remote, branch=branch)
    parts = [f"Git pull completed for workspace {workspace_id}"]
    if remote:
        parts.append(f"from {remote}")
    if branch:
        parts.append(f"branch {branch}")
    return " ".join(parts) + "."
