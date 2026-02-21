"""Workspace management tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK, EnvVar, WorkspaceCreate, WorkspaceUpdate

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def list_workspaces(ctx: Context, team_id: int) -> str:
    """List all workspaces in a team.

    Args:
        team_id: The ID of the team whose workspaces to list.
    """
    sdk = _get_sdk(ctx)
    workspaces = await sdk.workspaces.list(team_id)
    if not workspaces:
        return f"No workspaces found for team {team_id}."
    lines = []
    for ws in workspaces:
        lines.append(
            f"- ID: {ws.id}, Name: {ws.name}, Plan: {ws.plan_id}, "
            f"Replicas: {ws.replicas}, DC: {ws.data_center_id}"
        )
    return "\n".join(lines)


@mcp.tool()
async def get_workspace(ctx: Context, workspace_id: int) -> str:
    """Get detailed information about a specific workspace.

    Args:
        workspace_id: The ID of the workspace to retrieve.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    return ws.model_dump_json(indent=2)


@mcp.tool()
async def create_workspace(
    ctx: Context,
    team_id: int,
    name: str,
    plan_id: int,
    git_url: Optional[str] = None,
    base_image: Optional[str] = None,
    initial_branch: Optional[str] = None,
    clone_depth: Optional[int] = None,
    replicas: int = 1,
    is_private_repo: bool = True,
    env: Optional[list[dict[str, str]]] = None,
) -> str:
    """Create a new workspace.

    Use list_plans to discover available plan IDs and list_images for base images.

    Args:
        team_id: The team to create the workspace in.
        name: Name for the workspace.
        plan_id: The workspace plan ID (determines CPU/RAM/SSD resources).
        git_url: Optional Git repository URL to clone into the workspace.
        base_image: Optional base image ID (e.g., from list_images).
        initial_branch: Optional Git branch to checkout after cloning.
        clone_depth: Optional shallow clone depth.
        replicas: Number of replicas (default 1).
        is_private_repo: Whether the Git repo is private (default true).
        env: Optional list of environment variables as [{"name": "KEY", "value": "VAL"}].
    """
    sdk = _get_sdk(ctx)
    env_vars = [EnvVar(**e) for e in env] if env else None
    payload = WorkspaceCreate(
        team_id=team_id,
        name=name,
        plan_id=plan_id,
        git_url=git_url,
        base_image=base_image,
        initial_branch=initial_branch,
        clone_depth=clone_depth,
        replicas=replicas,
        is_private_repo=is_private_repo,
        env=env_vars,
    )
    ws = await sdk.workspaces.create(payload)
    return f"Workspace created successfully.\n{ws.model_dump_json(indent=2)}"


@mcp.tool()
async def update_workspace(
    ctx: Context,
    workspace_id: int,
    name: Optional[str] = None,
    plan_id: Optional[int] = None,
    replicas: Optional[int] = None,
    base_image: Optional[str] = None,
    vpn_config: Optional[str] = None,
    restricted: Optional[bool] = None,
) -> str:
    """Update workspace configuration.

    Only provided fields will be updated; others remain unchanged.

    Args:
        workspace_id: The ID of the workspace to update.
        name: New name for the workspace.
        plan_id: New plan ID (changes resource allocation).
        replicas: New number of replicas.
        base_image: New base image ID.
        vpn_config: VPN configuration string.
        restricted: Whether the workspace is restricted.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    update = WorkspaceUpdate(
        name=name,
        plan_id=plan_id,
        replicas=replicas,
        base_image=base_image,
        vpn_config=vpn_config,
        restricted=restricted,
    )
    await ws.update(update)
    return f"Workspace {workspace_id} updated successfully."


@mcp.tool()
async def delete_workspace(ctx: Context, workspace_id: int) -> str:
    """Delete a workspace permanently.

    This action is irreversible. The workspace and all its data will be destroyed.

    Args:
        workspace_id: The ID of the workspace to delete.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.delete()
    return f"Workspace {workspace_id} deleted successfully."


@mcp.tool()
async def get_workspace_status(ctx: Context, workspace_id: int) -> str:
    """Check if a workspace is currently running.

    Args:
        workspace_id: The ID of the workspace to check.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    status = await ws.get_status()
    state = "running" if status.is_running else "not running"
    return f"Workspace {workspace_id} is {state}."


@mcp.tool()
async def execute_command(
    ctx: Context,
    workspace_id: int,
    command: str,
    env: Optional[dict[str, str]] = None,
) -> str:
    """Execute a shell command in a workspace.

    Runs a command in the workspace's environment and returns stdout/stderr.
    Useful for inspecting files, running scripts, checking installed packages, etc.

    Args:
        workspace_id: The ID of the workspace to execute the command in.
        command: The shell command to execute.
        env: Optional additional environment variables for the command.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    result = await ws.execute_command(command, env=env)
    parts = [f"Working directory: {result.working_dir}"]
    if result.output:
        parts.append(f"Output:\n{result.output}")
    if result.error:
        parts.append(f"Errors:\n{result.error}")
    return "\n".join(parts)
