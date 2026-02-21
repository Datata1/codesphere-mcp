"""Platform info resources — read-only metadata about Codesphere."""

from __future__ import annotations

import json

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.resource("codesphere://plans")
async def get_plans(ctx: Context) -> str:
    """Available workspace plans with CPU, RAM, SSD specs and pricing.

    Use plan IDs from this resource when creating or updating workspaces.
    """
    sdk = _get_sdk(ctx)
    plans = await sdk.metadata.list_plans()
    data = [p.model_dump(mode="json") for p in plans]
    return json.dumps(data, indent=2)


@mcp.resource("codesphere://images")
async def get_images(ctx: Context) -> str:
    """Available workspace base images.

    Base images provide the OS and pre-installed tooling for workspaces.
    """
    sdk = _get_sdk(ctx)
    images = await sdk.metadata.list_images()
    data = [img.model_dump(mode="json") for img in images]
    return json.dumps(data, indent=2)


@mcp.resource("codesphere://datacenters")
async def get_datacenters(ctx: Context) -> str:
    """Available data center locations."""
    sdk = _get_sdk(ctx)
    datacenters = await sdk.metadata.list_datacenters()
    data = [dc.model_dump(mode="json") for dc in datacenters]
    return json.dumps(data, indent=2)
