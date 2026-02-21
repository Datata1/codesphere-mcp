"""CI profile management tools."""

from __future__ import annotations

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK

from ..server import mcp


def _get_sdk(ctx: Context) -> CodesphereSDK:
    return ctx.request_context.lifespan_context["sdk"]


@mcp.tool()
async def list_profiles(ctx: Context, workspace_id: int) -> str:
    """List all CI pipeline profiles in a workspace.

    Profiles are ci.<name>.yml files that define prepare/test/run pipeline stages.

    Args:
        workspace_id: The ID of the workspace.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    profiles = await ws.landscape.list_profiles()
    if not profiles:
        return f"No CI profiles found in workspace {workspace_id}."
    lines = [f"CI profiles in workspace {workspace_id}:"]
    for p in profiles:
        lines.append(f"  - {p.name}")
    return "\n".join(lines)


@mcp.tool()
async def get_profile(ctx: Context, workspace_id: int, name: str) -> str:
    """Read a CI profile's YAML content.

    Args:
        workspace_id: The ID of the workspace.
        name: The profile name (without ci. prefix or .yml suffix).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    content = await ws.landscape.get_profile(name)
    return f"Profile '{name}' (ci.{name}.yml):\n\n{content}"


@mcp.tool()
async def save_profile(
    ctx: Context, workspace_id: int, name: str, yaml_content: str
) -> str:
    """Save or create a CI pipeline profile.

    The profile defines the prepare, test, and run stages for deployment.
    Use schemaVersion: v0.2 format.

    Example YAML:
    ```yaml
    schemaVersion: v0.2
    prepare:
      steps:
        - command: npm install
    test:
      steps:
        - command: npm test
    run:
      web:
        steps:
          - command: npm start
        plan: 1
        replicas: 1
        network:
          ports:
            - port: 3000
              isPublic: true
    ```

    Args:
        workspace_id: The ID of the workspace.
        name: The profile name (e.g., "production", "staging").
        yaml_content: The YAML content for the profile.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.save_profile(name, yaml_content)
    return f"Profile '{name}' saved to workspace {workspace_id} as ci.{name}.yml."


@mcp.tool()
async def delete_profile(ctx: Context, workspace_id: int, name: str) -> str:
    """Delete a CI pipeline profile.

    Args:
        workspace_id: The ID of the workspace.
        name: The profile name to delete.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.delete_profile(name)
    return f"Profile '{name}' deleted from workspace {workspace_id}."
