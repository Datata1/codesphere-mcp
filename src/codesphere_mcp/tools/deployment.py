"""Deployment and pipeline tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def deploy(
    ctx: Context, workspace_id: int, profile: Optional[str] = None
) -> str:
    """Deploy a workspace (runs prepare → test → run pipeline stages).

    This triggers a full deployment. If a profile name is given, it uses
    the corresponding ci.<profile>.yml configuration file.

    Args:
        workspace_id: The ID of the workspace to deploy.
        profile: Optional CI profile name (e.g., "production", "staging").
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.deploy(profile=profile)
    suffix = f" with profile '{profile}'" if profile else ""
    return f"Deployment started for workspace {workspace_id}{suffix}."


@mcp.tool()
async def teardown(ctx: Context, workspace_id: int) -> str:
    """Tear down all deployed services in a workspace.

    Stops and removes all running landscape services.

    Args:
        workspace_id: The ID of the workspace to tear down.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.teardown()
    return f"Teardown initiated for workspace {workspace_id}."


@mcp.tool()
async def scale_services(
    ctx: Context, workspace_id: int, services: dict[str, int]
) -> str:
    """Scale services up or down in a workspace.

    Args:
        workspace_id: The ID of the workspace.
        services: A mapping of service name to desired replica count.
                  Example: {"web": 3, "worker": 2}
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.scale(services)
    pairs = ", ".join(f"{k}={v}" for k, v in services.items())
    return f"Scaling applied for workspace {workspace_id}: {pairs}"


@mcp.tool()
async def start_pipeline_stage(
    ctx: Context,
    workspace_id: int,
    stage: str,
    profile: Optional[str] = None,
) -> str:
    """Start a specific pipeline stage.

    Stages are: 'prepare' (install deps), 'test' (run tests), 'run' (start services).

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to start: "prepare", "test", or "run".
        profile: Optional CI profile name.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.start_stage(stage, profile=profile)
    return f"Pipeline stage '{stage}' started for workspace {workspace_id}."


@mcp.tool()
async def stop_pipeline_stage(
    ctx: Context, workspace_id: int, stage: str
) -> str:
    """Stop a running pipeline stage.

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to stop: "prepare", "test", or "run".
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.stop_stage(stage)
    return f"Pipeline stage '{stage}' stopped for workspace {workspace_id}."


@mcp.tool()
async def get_pipeline_status(
    ctx: Context, workspace_id: int, stage: str
) -> str:
    """Get the current status of a pipeline stage.

    Returns status for each server/replica including state, start/finish times,
    and individual step statuses.

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to check: "prepare", "test", or "run".
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    statuses = await ws.landscape.get_stage_status(stage)
    if not statuses:
        return f"No pipeline status available for stage '{stage}'."
    lines = []
    for s in statuses:
        line = f"- Server: {s.server}, Replica: {s.replica}, State: {s.state.value}"
        if s.started_at:
            line += f", Started: {s.started_at}"
        if s.finished_at:
            line += f", Finished: {s.finished_at}"
        if s.steps:
            step_details = []
            for i, step in enumerate(s.steps):
                step_details.append(f"    Step {i+1}: {step.state.value}")
            line += "\n" + "\n".join(step_details)
        lines.append(line)
    return "\n".join(lines)


@mcp.tool()
async def wait_for_stage(
    ctx: Context,
    workspace_id: int,
    stage: str,
    timeout: float = 300.0,
    poll_interval: float = 5.0,
) -> str:
    """Wait for a pipeline stage to complete.

    Blocks until the stage reaches a terminal state (success, failure, or aborted).

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to wait for: "prepare", "test", or "run".
        timeout: Maximum time to wait in seconds (default 300).
        poll_interval: Polling interval in seconds (default 5).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    statuses = await ws.landscape.wait_for_stage(
        stage, timeout=timeout, poll_interval=poll_interval
    )
    lines = [f"Pipeline stage '{stage}' completed:"]
    for s in statuses:
        lines.append(f"- Server: {s.server}, State: {s.state.value}")
    return "\n".join(lines)
