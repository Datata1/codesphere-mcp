"""Domain management tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def list_domains(ctx: Context, team_id: int) -> str:
    """List all custom domains for a team.

    Args:
        team_id: The ID of the team.
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    domains = await team.domains.list()
    if not domains:
        return f"No custom domains found for team {team_id}."
    lines = [f"Domains for team {team_id}:"]
    for d in domains:
        verified = "verified" if d.domain_verification_status.verified else "not verified"
        cert = "issued" if d.certificate_request_status.issued else "pending"
        lines.append(
            f"  - {d.name} (DC: {d.data_center_id}, DNS: {verified}, Cert: {cert})"
        )
    return "\n".join(lines)


@mcp.tool()
async def get_domain(ctx: Context, team_id: int, name: str) -> str:
    """Get detailed information about a specific domain.

    Includes DNS entries, verification status, certificate status, routing, and config.

    Args:
        team_id: The ID of the team.
        name: The domain name (e.g., "app.example.com").
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    domain = await team.domains.get(name)
    return domain.model_dump_json(indent=2)


@mcp.tool()
async def create_domain(ctx: Context, team_id: int, name: str) -> str:
    """Register a new custom domain for a team.

    After creation, configure DNS records and verify the domain.

    Args:
        team_id: The ID of the team.
        name: The domain name to register (e.g., "app.example.com").
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    domain = await team.domains.create(name)
    dns = domain.dns_entries
    return (
        f"Domain '{name}' created.\n\n"
        f"Configure these DNS records:\n"
        f"  A Record:     {dns.a}\n"
        f"  CNAME Record: {dns.cname}\n"
        f"  TXT Record:   {dns.txt}\n\n"
        f"After DNS propagation, use verify_domain to verify ownership."
    )


@mcp.tool()
async def update_domain_config(
    ctx: Context,
    team_id: int,
    name: str,
    restricted: Optional[bool] = None,
    max_body_size_mb: Optional[int] = None,
    max_connection_timeout_s: Optional[int] = None,
    use_regex: Optional[bool] = None,
) -> str:
    """Update a domain's configuration.

    Args:
        team_id: The ID of the team.
        name: The domain name to update.
        restricted: Whether the domain is restricted.
        max_body_size_mb: Maximum request body size in MB.
        max_connection_timeout_s: Maximum connection timeout in seconds.
        use_regex: Whether to use regex for path matching.
    """
    from codesphere import CustomDomainConfig

    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    config = CustomDomainConfig(
        restricted=restricted,
        max_body_size_mb=max_body_size_mb,
        max_connection_timeout_s=max_connection_timeout_s,
        use_regex=use_regex,
    )
    await team.domains.update(name, config)
    return f"Domain '{name}' configuration updated."


@mcp.tool()
async def update_domain_routing(
    ctx: Context,
    team_id: int,
    name: str,
    routing: dict[str, list[int]],
) -> str:
    """Update a domain's routing — map URL paths to workspace IDs.

    Args:
        team_id: The ID of the team.
        name: The domain name.
        routing: Mapping of URL paths to lists of workspace IDs.
                 Example: {"/": [123], "/api": [456]}
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    await team.domains.update_workspace_connections(name, routing)
    return f"Domain '{name}' routing updated: {routing}"


@mcp.tool()
async def verify_domain(ctx: Context, team_id: int, name: str) -> str:
    """Trigger DNS verification for a domain.

    DNS records must be configured before verification will succeed.

    Args:
        team_id: The ID of the team.
        name: The domain name to verify.
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    domain = await team.domains.get(name)
    status = await domain.verify_status()
    if status.verified:
        return f"Domain '{name}' is verified."
    else:
        reason = status.reason or "Unknown reason"
        return f"Domain '{name}' verification failed: {reason}"


@mcp.tool()
async def delete_domain(ctx: Context, team_id: int, name: str) -> str:
    """Delete a custom domain.

    Args:
        team_id: The ID of the team.
        name: The domain name to delete.
    """
    sdk = _get_sdk(ctx)
    team = await sdk.teams.get(team_id)
    domain = await team.domains.get(name)
    await domain.delete()
    return f"Domain '{name}' deleted from team {team_id}."
