"""Platform metadata tools."""

from __future__ import annotations

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def list_datacenters(ctx: Context) -> str:
    """List all available data center locations.

    Returns data centers with their IDs, names, cities, and country codes.
    The datacenter is automatically assigned when creating a workspace.
    """
    sdk = _get_sdk(ctx)
    datacenters = await sdk.metadata.list_datacenters()
    if not datacenters:
        return "No data centers found."
    lines = ["Available data centers:"]
    for dc in datacenters:
        lines.append(
            f"  - ID: {dc.id}, Name: {dc.name}, "
            f"Location: {dc.city}, {dc.country_code}"
        )
    return "\n".join(lines)


@mcp.tool()
async def list_plans(ctx: Context) -> str:
    """List all available workspace plans with resource specifications.

    Returns plans with CPU, GPU, RAM, SSD allocations and pricing.
    Use the plan ID when creating or updating workspaces.
    """
    sdk = _get_sdk(ctx)
    plans = await sdk.metadata.list_plans()
    if not plans:
        return "No plans found."
    lines = ["Available workspace plans:"]
    for p in plans:
        c = p.characteristics
        status = " (DEPRECATED)" if p.deprecated else ""
        lines.append(
            f"  - ID: {p.id}, Title: {p.title}{status}\n"
            f"    CPU: {c.cpu}, GPU: {c.gpu}, RAM: {c.ram}MB, "
            f"SSD: {c.ssd}GB, Temp: {c.temp_storage}GB\n"
            f"    Price: ${p.price_usd/100:.2f}/mo, "
            f"Max Replicas: {p.max_replicas}, On-Demand: {c.on_demand}"
        )
    return "\n".join(lines)


@mcp.tool()
async def list_images(ctx: Context) -> str:
    """List all available workspace base images.

    Base images determine the OS and pre-installed software in the workspace.
    Use the image ID when creating workspaces.
    """
    sdk = _get_sdk(ctx)
    images = await sdk.metadata.list_images()
    if not images:
        return "No images found."
    lines = ["Available base images:"]
    for img in images:
        lines.append(
            f"  - ID: {img.id}, Name: {img.name}, "
            f"Supported Until: {img.supported_until.strftime('%Y-%m-%d')}"
        )
    return "\n".join(lines)
