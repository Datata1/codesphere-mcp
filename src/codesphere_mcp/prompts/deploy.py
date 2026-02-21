"""Deploy project prompt — guided deployment assistance."""

from __future__ import annotations

from typing import Optional

from ..server import mcp


@mcp.prompt()
def deploy_project(workspace_id: int, profile: Optional[str] = None) -> str:
    """Guided deployment assistance for a Codesphere workspace.

    Walks through checking workspace readiness, deploying, and verifying success.

    Args:
        workspace_id: The workspace to deploy.
        profile: Optional CI profile name to use.
    """
    profile_note = (
        f"\nUse profile: '{profile}'" if profile else "\nUse the default profile."
    )

    return f"""You are deploying workspace {workspace_id} on Codesphere.{profile_note}

Follow these steps:

1. **Pre-flight checks**
   - Call `get_workspace_status` for workspace {workspace_id}
   - Call `get_workspace` to review the current configuration
   - Call `list_profiles` to check available CI profiles
   - If a profile is specified, review it with `get_profile`

2. **Deploy**
   - Call `deploy` with workspace_id={workspace_id}{f' and profile="{profile}"' if profile else ''}
   - This triggers prepare → test → run stages sequentially

3. **Monitor progress**
   - Use `get_pipeline_status` to check each stage
   - Use `wait_for_stage` to wait for completion of each stage
   - If a stage fails, use `collect_stage_logs` to investigate

4. **Verify deployment**
   - Check `get_pipeline_status` for the 'run' stage
   - Verify all services are in 'success' state
   - Optionally test endpoints with `execute_command` (e.g., curl)

5. **Troubleshoot if needed**
   - Use `collect_stage_logs` or `collect_server_logs` for error details
   - Check `get_env_vars` to verify configuration
   - Check `get_git_head` to verify the correct code version

Report the deployment result clearly, including any failures and their causes.
"""
