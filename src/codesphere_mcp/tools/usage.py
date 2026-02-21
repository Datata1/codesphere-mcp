"""Usage history tools."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def get_usage_summary(
    ctx: Context,
    team_id: int,
    begin_date: str,
    end_date: str,
    limit: int = 25,
    offset: int = 0,
) -> str:
    """Get landscape service usage summary for a team.

    Shows resource usage (CPU time) per service within a date range.

    Args:
        team_id: The ID of the team.
        begin_date: Start date in ISO format (e.g., "2025-01-01").
        end_date: End date in ISO format (e.g., "2025-01-31").
        limit: Number of results per page (default 25, max 100).
        offset: Pagination offset (default 0).
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    begin = datetime.fromisoformat(begin_date)
    end = datetime.fromisoformat(end_date)
    result = await team.usage.get_landscape_summary(
        begin_date=begin,
        end_date=end,
        limit=limit,
        offset=offset,
    )
    if not result.items:
        return f"No usage data for team {team_id} between {begin_date} and {end_date}."
    lines = [
        f"Usage summary for team {team_id} ({begin_date} to {end_date}):",
        f"Total items: {result.total_items}, Page {result.current_page}/{result.total_pages}",
    ]
    for item in result.items:
        hours = item.usage_seconds / 3600
        lines.append(
            f"  - {item.resource_name}: {hours:.1f}h, "
            f"Plan: {item.plan_name}, Replicas: {item.replicas}, "
            f"Always-On: {item.always_on}"
        )
    return "\n".join(lines)


@mcp.tool()
async def get_usage_events(
    ctx: Context,
    team_id: int,
    resource_id: str,
    begin_date: str,
    end_date: str,
    limit: int = 25,
    offset: int = 0,
) -> str:
    """Get detailed usage events for a specific landscape service.

    Shows individual start/stop events with timestamps and initiators.

    Args:
        team_id: The ID of the team.
        resource_id: The resource ID (from usage summary results).
        begin_date: Start date in ISO format.
        end_date: End date in ISO format.
        limit: Number of results per page (default 25).
        offset: Pagination offset (default 0).
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    begin = datetime.fromisoformat(begin_date)
    end = datetime.fromisoformat(end_date)
    result = await team.usage.get_landscape_events(
        resource_id=resource_id,
        begin_date=begin,
        end_date=end,
        limit=limit,
        offset=offset,
    )
    if not result.items:
        return f"No events for resource {resource_id}."
    lines = [f"Events for resource {resource_id}:"]
    for event in result.items:
        lines.append(
            f"  - [{event.date.isoformat()}] {event.action.value} "
            f"by {event.initiator_email}, Service: {event.service_name}"
        )
    return "\n".join(lines)
