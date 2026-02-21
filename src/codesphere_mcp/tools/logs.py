"""Log collection tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


def _format_log_entries(entries: list) -> str:
    """Format log entries into readable text."""
    if not entries:
        return "No log entries found."
    lines = []
    for entry in entries:
        prefix = ""
        if entry.timestamp:
            prefix += f"[{entry.timestamp}] "
        if entry.kind:
            prefix += f"[{entry.kind}] "
        lines.append(f"{prefix}{entry.get_text()}")
    return "\n".join(lines)


@mcp.tool()
async def collect_stage_logs(
    ctx: Context,
    workspace_id: int,
    stage: str,
    step: int,
    max_entries: Optional[int] = 200,
    timeout: Optional[float] = 30.0,
) -> str:
    """Collect logs from a pipeline stage.

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage: "prepare", "test", or "run".
        step: The step number (1-indexed) within the stage.
        max_entries: Maximum number of log entries to return (default 200).
        timeout: Timeout in seconds for collecting logs (default 30).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    entries = await ws.logs.collect(
        stage=stage, step=step, max_entries=max_entries, timeout=timeout
    )
    header = f"Logs for workspace {workspace_id}, stage '{stage}', step {step}:"
    return f"{header}\n{_format_log_entries(entries)}"


@mcp.tool()
async def collect_server_logs(
    ctx: Context,
    workspace_id: int,
    step: int,
    server: str,
    max_entries: Optional[int] = 200,
    timeout: Optional[float] = 30.0,
) -> str:
    """Collect logs from a specific server in a Multi Server Deployment.

    Args:
        workspace_id: The ID of the workspace.
        step: The step number within the run stage.
        server: The server name (from pipeline status).
        max_entries: Maximum number of log entries to return (default 200).
        timeout: Timeout in seconds (default 30).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    entries = await ws.logs.collect_server(
        step=step, server=server, max_entries=max_entries, timeout=timeout
    )
    header = f"Server logs for workspace {workspace_id}, server '{server}', step {step}:"
    return f"{header}\n{_format_log_entries(entries)}"


@mcp.tool()
async def collect_replica_logs(
    ctx: Context,
    workspace_id: int,
    step: int,
    replica: str,
    max_entries: Optional[int] = 200,
    timeout: Optional[float] = 30.0,
) -> str:
    """Collect logs from a specific replica in a Multi Server Deployment.

    Args:
        workspace_id: The ID of the workspace.
        step: The step number within the run stage.
        replica: The replica identifier (from pipeline status).
        max_entries: Maximum number of log entries to return (default 200).
        timeout: Timeout in seconds (default 30).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    entries = await ws.logs.collect_replica(
        step=step, replica=replica, max_entries=max_entries, timeout=timeout
    )
    header = f"Replica logs for workspace {workspace_id}, replica '{replica}', step {step}:"
    return f"{header}\n{_format_log_entries(entries)}"
