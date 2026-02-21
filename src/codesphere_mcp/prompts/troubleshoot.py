"""Troubleshoot prompt — debug failing deployments."""

from __future__ import annotations

from typing import Optional

from ..server import mcp


@mcp.prompt()
def troubleshoot(workspace_id: int, stage: Optional[str] = None) -> str:
    """Debug a failing deployment on Codesphere.

    Systematically investigates workspace status, pipeline state, and logs
    to identify and resolve deployment issues.

    Args:
        workspace_id: The workspace to troubleshoot.
        stage: Optional specific stage to focus on ("prepare", "test", or "run").
    """
    stage_focus = (
        f"\nFocus on the '{stage}' stage specifically."
        if stage
        else "\nCheck all stages: prepare, test, and run."
    )

    return f"""You are troubleshooting workspace {workspace_id} on Codesphere.{stage_focus}

Follow this systematic approach:

1. **Gather overview**
   - Call `get_workspace` for workspace {workspace_id} to see its configuration
   - Call `get_workspace_status` to check if it's running
   - Call `get_git_head` to verify the deployed code version

2. **Check pipeline status**
   - Call `get_pipeline_status` for each stage: "prepare", "test", "run"
   - Identify which stage is failing (state = "failure" or "aborted")
   - Note which specific step within the stage failed

3. **Collect logs**
   - For the failing stage, call `collect_stage_logs` with the failing step number
   - For run-stage issues, also try `collect_server_logs` for specific servers
   - Look for error messages, stack traces, missing dependencies, port conflicts

4. **Check configuration**
   - Call `get_env_vars` to verify environment variables are set correctly
   - Call `list_profiles` and `get_profile` to review the CI configuration
   - Verify the profile's commands, ports, and plans are correct

5. **Common issues to check**
   - Missing environment variables or secrets
   - Wrong Node/Python version in base image
   - Port conflicts or wrong port configuration
   - Missing build dependencies in prepare stage
   - Test failures blocking deployment
   - Insufficient resources (plan too small)

6. **Propose fixes**
   - Suggest specific changes to the profile, env vars, or workspace config
   - Offer to apply fixes using the appropriate tools
   - If needed, suggest re-deploying after changes

Present findings clearly with the root cause and recommended fix.
"""
