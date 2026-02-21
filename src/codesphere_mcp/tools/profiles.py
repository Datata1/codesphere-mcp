"""CI profile management tools."""

from __future__ import annotations

from typing import Optional

from mcp.server.fastmcp import Context

from codesphere import CodesphereSDK
from codesphere.resources.workspace.landscape.schemas import ProfileBuilder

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
    ctx: Context,
    workspace_id: int,
    name: str,
    services: list[dict],
    prepare_steps: Optional[list[dict]] = None,
    test_steps: Optional[list[dict]] = None,
) -> str:
    """Save a CI pipeline profile using structured parameters.

    Do NOT pass raw YAML. Instead, provide structured data and the tool
    will generate valid YAML automatically.

    Args:
        workspace_id: The ID of the workspace.
        name: Profile name (e.g. "production", "staging"). Alphanumeric, dash, underscore only.
        services: List of service configs. Each service dict must have:
            - name (str, required): Service name (e.g. "web", "api")
            - steps (list[dict], required): Run commands. Each has "command" (str, required) and optional "name" (str).
            - plan (int, required): Compute plan ID. Use list_plans to find available IDs.
            - replicas (int, optional): Number of replicas. Default 1.
            - ports (list[dict], optional): Each has "port" (int, required) and "public" (bool, default false).
            - paths (list[dict], optional): Each has "port" (int), "path" (str), and optional "strip_path" (bool).
              If omitted and there are public ports, a default path "/" → first public port is auto-added.
            - health_endpoint (str, optional): Health check URL, e.g. "http://localhost:3000/".
            - env (dict, optional): Environment variables as key-value pairs.
        prepare_steps: Optional list of prepare stage commands. Each dict has "command" (str, required) and optional "name" (str).
        test_steps: Optional list of test stage commands. Same format as prepare_steps.

    Example services param:
        [
            {
                "name": "web",
                "steps": [{"command": "node index.js", "name": "Start server"}],
                "plan": 1,
                "replicas": 1,
                "ports": [{"port": 3000, "public": true}],
                "health_endpoint": "http://localhost:3000/"
            }
        ]

    Example prepare_steps param:
        [
            {"command": "npm install", "name": "Install dependencies"},
            {"command": "npm run build", "name": "Build"}
        ]
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)

    # Build profile using the SDK's validated ProfileBuilder
    builder = ProfileBuilder()

    # Add prepare steps
    if prepare_steps:
        prepare = builder.prepare()
        for step in prepare_steps:
            prepare.add_step(step["command"], name=step.get("name"))
        prepare.done()

    # Add test steps
    if test_steps:
        test = builder.test()
        for step in test_steps:
            test.add_step(step["command"], name=step.get("name"))
        test.done()

    # Add services
    for svc in services:
        svc_name = svc["name"]
        plan_id = svc["plan"]
        replicas = svc.get("replicas", 1)

        service_builder = builder.add_reactive_service(svc_name)
        service_builder.plan(plan_id)
        service_builder.replicas(replicas)

        # Add run steps
        for step in svc.get("steps", []):
            service_builder.add_step(step["command"], name=step.get("name"))

        # Add ports
        public_ports = []
        for port_cfg in svc.get("ports", []):
            is_public = port_cfg.get("public", False)
            service_builder.add_port(
                port_cfg["port"], public=is_public
            )
            if is_public:
                public_ports.append(port_cfg["port"])

        # Add paths — auto-create a default "/" path for the first public port
        # if the agent didn't provide any paths
        explicit_paths = svc.get("paths", [])
        if explicit_paths:
            for path_cfg in explicit_paths:
                service_builder.add_path(
                    path_cfg["path"],
                    path_cfg["port"],
                    strip_path=path_cfg.get("strip_path"),
                )
        elif public_ports:
            # Default: route "/" to the first public port
            service_builder.add_path("/", public_ports[0])

        # Health endpoint
        if svc.get("health_endpoint"):
            service_builder.health_endpoint(svc["health_endpoint"])

        # Environment variables
        if svc.get("env"):
            service_builder.envs(svc["env"])

        service_builder.done()

    # Build and save the validated profile
    profile_config = builder.build()
    await ws.landscape.save_profile(name, profile_config)

    # Return the generated YAML so the agent can verify it
    yaml_output = profile_config.to_yaml()
    return (
        f"Profile '{name}' saved to workspace {workspace_id} as ci.{name}.yml.\n\n"
        f"Generated YAML:\n```yaml\n{yaml_output}```"
    )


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
