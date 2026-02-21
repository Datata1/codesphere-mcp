"""Migrate project prompt — guides migrating an existing repo to Codesphere."""

from __future__ import annotations

from typing import Optional

from ..server import mcp


@mcp.prompt()
def migrate_project(git_url: str, language: Optional[str] = None) -> str:
    """Step-by-step guide to migrate an existing project to Codesphere.

    Helps analyze a repository and set up a complete deployment on Codesphere,
    including workspace creation, CI profile configuration, and deployment.

    Args:
        git_url: The Git repository URL to migrate.
        language: Optional hint about the primary language/framework.
    """
    lang_hint = f"\nThe project uses: {language}" if language else ""

    return f"""You are migrating a project to the Codesphere platform.

Repository: {git_url}{lang_hint}

Follow these steps:

1. **Discover available resources**
   - Call `list_teams` to find the target team
   - Call `list_plans` to see available workspace plans (CPU/RAM/SSD)
   - Call `list_images` to see available base images

2. **Create the workspace**
   - Call `create_workspace` with:
     - The `team_id` from step 1
     - The `git_url`: {git_url}
     - An appropriate `plan_id` based on the project's needs
     - A suitable `base_image` for the language/framework
   - Wait for the workspace to be ready using `get_workspace_status`

3. **Analyze the project**
   - Use `execute_command` to inspect the repository:
     - `ls -la` to see the file structure
     - `cat package.json` / `cat requirements.txt` / `cat Cargo.toml` etc.
     - Check for existing CI configs, Dockerfiles, or deployment configs
   - Determine the build steps, test commands, and run commands

4. **Configure the CI profile**
   - Based on analysis, create a `ci.default.yml` profile using `save_profile`
   - Include prepare steps (install dependencies), test steps, and run configuration
   - Configure appropriate ports, environment variables, and resource plans

5. **Set up environment variables**
   - Use `set_env_vars` for any required configuration (database URLs, API keys, etc.)

6. **Deploy**
   - Call `deploy` to start the full pipeline
   - Monitor with `get_pipeline_status` and `wait_for_stage`
   - Check logs with `collect_stage_logs` if any stage fails

7. **Verify**
   - Check workspace status and logs
   - Optionally set up a custom domain with `create_domain`

Report progress and any issues at each step. If a step fails, investigate using
logs and status tools before proceeding.
"""
