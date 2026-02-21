"""Team management tools."""

from __future__ import annotations

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK, TeamCreate

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def list_teams(ctx: Context) -> str:
    """List all teams the authenticated user belongs to.

    Returns a list of teams with their IDs, names, and details.
    Use the team_id from the results for other team-scoped operations.
    """
    sdk = _get_sdk(ctx)
    teams = await sdk.teams.list()
    if not teams:
        return "No teams found."
    lines = []
    for t in teams:
        lines.append(f"- Team ID: {t.id}, Name: {t.name}")
    return "\n".join(lines)


@mcp.tool()
async def get_team(ctx: Context, team_id: int) -> str:
    """Get details of a specific team.

    Args:
        team_id: The ID of the team to retrieve.
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    return team.model_dump_json(indent=2)


@mcp.tool()
async def create_team(ctx: Context, name: str, dc: int) -> str:
    """Create a new team.

    Args:
        name: The name for the new team.
        dc: The default datacenter ID. Use list_datacenters to discover available IDs.
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.create(TeamCreate(name=name, dc=dc))
    return f"Team created successfully.\n{team.model_dump_json(indent=2)}"
