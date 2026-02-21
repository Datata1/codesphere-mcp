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
    ctx: Context, workspace_id: int, profile: str = "default"
) -> str:
    """Sync a landscape profile to set up the server environment.

    This ONLY syncs the profile configuration — it does NOT start any pipeline
    stages. You MUST start the stages manually after syncing.

    REQUIRED WORKFLOW after calling deploy:
    1. deploy(workspace_id, profile) — syncs the landscape (this tool)
    2. start_pipeline_stage(workspace_id, 'prepare', profile) → wait_for_stage('prepare')
    3. start_pipeline_stage(workspace_id, 'test', profile) → wait_for_stage('test')
    4. start_pipeline_stage(workspace_id, 'run', profile) → check_deployment_health()

    IMPORTANT: The profile must exist (ci.<profile>.yml) before calling deploy.
    Use save_profile to create the profile first.

    Args:
        workspace_id: The ID of the workspace to deploy.
        profile: CI profile name (default: "default"). Must match an existing ci.<name>.yml file.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.deploy(profile=profile)
    return (
        f"Landscape synced for workspace {workspace_id} with profile '{profile}'.\n"
        f"The server environment is now configured. You MUST now start the stages:\n"
        f"1. start_pipeline_stage({workspace_id}, 'prepare', '{profile}') then wait_for_stage({workspace_id}, 'prepare')\n"
        f"2. start_pipeline_stage({workspace_id}, 'test', '{profile}') then wait_for_stage({workspace_id}, 'test')\n"
        f"3. start_pipeline_stage({workspace_id}, 'run', '{profile}') then check_deployment_health({workspace_id})"
    )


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
    profile: str = "default",
) -> str:
    """Start a specific pipeline stage with a profile.

    For multi-server (landscape) deployments, the profile name is REQUIRED
    so the platform knows which ci.<profile>.yml config to use.

    IMPORTANT workflow:
    - After saving/updating a profile, you MUST call deploy (which syncs) OR
      call start_pipeline_stage with the profile name for individual stages.
    - For the 'run' stage specifically: do NOT call wait_for_stage — the run
      stage runs indefinitely. Use check_deployment_health instead.

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to start: "prepare", "test", or "run".
        profile: CI profile name (default: "default"). Required for landscape deployments.
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    await ws.landscape.start_stage(stage, profile=profile)
    suffix = f" (profile: '{profile}')"
    if stage == "run":
        return (
            f"Pipeline stage 'run' started for workspace {workspace_id}{suffix}.\n"
            f"The run stage runs indefinitely — do NOT use wait_for_stage on it.\n"
            f"Use check_deployment_health to verify the app is serving correctly."
        )
    return f"Pipeline stage '{stage}' started for workspace {workspace_id}{suffix}."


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
    """Wait for a pipeline stage to complete (prepare or test only).

    Blocks until the stage reaches a terminal state (success, failure, or aborted).

    IMPORTANT: Do NOT use this for the 'run' stage — it runs indefinitely and
    will always time out. Use check_deployment_health to verify the run stage.

    Args:
        workspace_id: The ID of the workspace.
        stage: Pipeline stage to wait for: "prepare" or "test" (NOT "run").
        timeout: Maximum time to wait in seconds (default 300).
        poll_interval: Polling interval in seconds (default 5).
    """
    if stage == "run":
        return (
            "ERROR: Do not wait for the 'run' stage — it runs indefinitely.\n"
            "Use check_deployment_health to verify the app is serving instead."
        )
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)
    statuses = await ws.landscape.wait_for_stage(
        stage, timeout=timeout, poll_interval=poll_interval
    )
    lines = [f"Pipeline stage '{stage}' completed:"]
    for s in statuses:
        lines.append(f"- Server: {s.server}, State: {s.state.value}")
    return "\n".join(lines)


@mcp.tool()
async def check_deployment_health(
    ctx: Context,
    workspace_id: int,
    port: int = 3000,
    path: str = "/",
    expected_status: int = 200,
    expected_content: Optional[str] = None,
    timeout: int = 60,
    poll_interval: int = 5,
) -> str:
    """Check if a deployed app is healthy by probing its HTTP endpoint.

    This is the correct way to verify the 'run' stage is working.
    It polls the workspace's internal endpoint via curl until it gets the
    expected HTTP status code, or until timeout.

    The workspace dev domain follows the pattern:
    https://<workspace_id>-<port>.<datacenter_id>.codesphere.com/

    Args:
        workspace_id: The ID of the workspace.
        port: Port the app listens on (default: 3000).
        path: URL path to probe (default: "/").
        expected_status: Expected HTTP status code (default: 200).
        expected_content: Optional string that must appear in response body.
        timeout: Max seconds to wait for healthy response (default: 60).
        poll_interval: Seconds between retries (default: 5).
    """
    sdk = _get_sdk(ctx)
    ws = await sdk.workspaces.get(workspace_id)

    url = f"http://localhost:{port}{path}"

    # Build curl command that returns status code and body
    curl_cmd = f"curl -s -o /tmp/health_body.txt -w '%{{http_code}}' '{url}'"

    elapsed = 0
    last_status = None
    last_error = None

    while elapsed < timeout:
        try:
            result = await ws.execute_command(
                f"{curl_cmd} 2>/dev/null; echo; echo '---BODY---'; cat /tmp/health_body.txt 2>/dev/null"
            )
            output = result.output.strip()
            parts = output.split("---BODY---", 1)
            status_code_str = parts[0].strip()
            body = parts[1].strip() if len(parts) > 1 else ""

            try:
                status_code = int(status_code_str)
            except ValueError:
                status_code = 0

            last_status = status_code

            if status_code == expected_status:
                if expected_content and expected_content not in body:
                    last_error = f"Status {status_code} OK but expected content '{expected_content}' not found in response"
                else:
                    dev_url = f"https://{workspace_id}-{port}.app.codesphere.com{path}"
                    content_msg = ""
                    if expected_content:
                        content_msg = f"\nExpected content '{expected_content}' found in response."
                    return (
                        f"Deployment is healthy!\n"
                        f"HTTP {status_code} from localhost:{port}{path}{content_msg}\n"
                        f"Public URL: {dev_url}\n"
                        f"Response preview: {body[:500]}"
                    )
            else:
                last_error = f"Got HTTP {status_code}, expected {expected_status}"

        except Exception as e:
            last_error = str(e)

        import asyncio
        await asyncio.sleep(poll_interval)
        elapsed += poll_interval

    dev_url = f"https://{workspace_id}-{port}.app.codesphere.com{path}"
    return (
        f"Deployment health check FAILED after {timeout}s.\n"
        f"Last status: {last_status}, Last error: {last_error}\n"
        f"Expected: HTTP {expected_status} at localhost:{port}{path}\n"
        f"Public URL (may not work yet): {dev_url}\n"
        f"Use get_pipeline_status with stage='run' to debug."
    )
