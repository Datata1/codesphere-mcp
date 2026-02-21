# Codesphere MCP Server — Architecture Plan

## 1. Overview

An MCP (Model Context Protocol) server that wraps the Codesphere Python SDK, enabling AI agents to interact with the Codesphere platform. The agent can develop, deploy, maintain, and migrate projects on Codesphere.

## 2. Stack & Tooling

| Component | Choice | Rationale |
|-----------|--------|-----------|
| **Language** | Python 3.13 | SDK requires >=3.12.9 |
| **Project mgmt** | `uv` | Fast, lockfile, single tool for venv + deps + scripts |
| **MCP framework** | `mcp[cli]` (FastMCP) | Official Python MCP SDK with built-in stdio + Streamable HTTP |
| **SDK** | `codesphere` from PyPI (v1.0.0) | Existing async SDK for the Codesphere Public API |
| **Testing** | `pytest` + `pytest-asyncio` | Async-native testing |
| **Packaging** | `src/` layout via `pyproject.toml` | Standard Python packaging |

## 3. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        MCP Clients                              │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐    │
│  │ Claude       │  │ VS Code      │  │ Remote Clients     │    │
│  │ Desktop      │  │ Copilot      │  │ (Streamable HTTP)  │    │
│  │ (stdio)      │  │ (stdio)      │  │                    │    │
│  └──────┬───────┘  └──────┬───────┘  └────────┬───────────┘    │
└─────────┼──────────────────┼──────────────────┼────────────────┘
          │                  │                  │
          ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                    codesphere-mcp (Python, uv)                  │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Transport Layer                              │   │
│  │   ┌──────────────────┐  ┌─────────────────────────┐      │   │
│  │   │ stdio transport  │  │ Streamable HTTP transport│      │   │
│  │   └──────────────────┘  └─────────────────────────┘      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              FastMCP Server Core                          │   │
│  │              (server.py + lifespan)                        │   │
│  └──────────────────────────────────────────────────────────┘   │
│                              │                                  │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────────────┐    │
│  │   Tools      │ │   Prompts    │ │   Resources          │    │
│  │  (10 groups) │ │  (3 guided   │ │  (platform metadata) │    │
│  │              │ │   workflows) │ │                      │    │
│  └──────┬───────┘ └──────────────┘ └──────────────────────┘    │
└─────────┼──────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│              codesphere SDK (PyPI, v1.0.0)                      │
│  ┌──────────────────┐  ┌──────────────────┐                    │
│  │ CodesphereSDK    │  │ HTTP Client      │                    │
│  │ (async ctx mgr)  │──│ (aiohttp/httpx)  │──── HTTPS ───────►│
│  └──────────────────┘  └──────────────────┘     Codesphere API │
└─────────────────────────────────────────────────────────────────┘
```

## 4. Project File Structure

```
codesphere-mcp/
├── pyproject.toml              # uv project config, deps, scripts
├── uv.lock                     # Lockfile (auto-generated)
├── .env.example                # Template for CS_TOKEN config
├── README.md
├── ARCHITECTURE.md             # This file
│
├── src/
│   └── codesphere_mcp/
│       ├── __init__.py
│       ├── __main__.py         # Entry point: `uv run codesphere-mcp`
│       ├── server.py           # FastMCP server setup + lifespan
│       │
│       ├── tools/
│       │   ├── __init__.py     # Re-exports all tool registration fns
│       │   ├── teams.py        # list, get, create teams
│       │   ├── workspaces.py   # CRUD + status + execute command
│       │   ├── deployment.py   # deploy, teardown, scale, pipeline stages
│       │   ├── profiles.py     # CI profile management
│       │   ├── env_vars.py     # get, set, delete env vars
│       │   ├── git.py          # head, pull
│       │   ├── logs.py         # collect stage/server/replica logs
│       │   ├── metadata.py     # plans, images, datacenters
│       │   ├── domains.py      # domain management + routing
│       │   └── usage.py        # usage history (landscape summary/events)
│       │
│       ├── prompts/
│       │   ├── __init__.py
│       │   ├── migrate.py      # migrate-project prompt
│       │   ├── deploy.py       # deploy-project prompt
│       │   └── troubleshoot.py # troubleshoot prompt
│       │
│       └── resources/
│           ├── __init__.py
│           └── platform_info.py # codesphere:// resource URIs
│
└── tests/
    ├── conftest.py             # Shared fixtures (mock SDK)
    ├── test_teams.py
    ├── test_workspaces.py
    └── test_deployment.py
```

## 5. SDK API Surface (Complete Reference)

### 5.1 CodesphereSDK Client

```python
from codesphere import CodesphereSDK

async with CodesphereSDK() as sdk:
    sdk.teams       # TeamsResource
    sdk.workspaces  # WorkspacesResource
    sdk.metadata    # MetadataResource
```

**Configuration** (via env vars with `CS_` prefix or `.env` file):
- `CS_TOKEN` (required) — API access token
- `CS_BASE_URL` (optional) — defaults to `https://codesphere.com/api`

### 5.2 Teams

| SDK Method | Returns |
|------------|---------|
| `sdk.teams.list()` | `List[Team]` |
| `sdk.teams.get(team_id)` | `Team` |
| `sdk.teams.create(TeamCreate)` | `Team` |

**Team** has sub-managers:
- `team.domains` → `TeamDomainManager`
- `team.usage` → `TeamUsageManager`

### 5.3 Workspaces

| SDK Method | Returns |
|------------|---------|
| `sdk.workspaces.list(team_id)` | `List[Workspace]` |
| `sdk.workspaces.get(workspace_id)` | `Workspace` |
| `sdk.workspaces.create(WorkspaceCreate)` | `Workspace` |
| `workspace.update(WorkspaceUpdate)` | `None` |
| `workspace.delete()` | `None` |
| `workspace.get_status()` | `WorkspaceStatus` |
| `workspace.wait_until_running(timeout, poll_interval)` | `None` |
| `workspace.execute_command(command, env)` | `CommandOutput` |

**WorkspaceCreate fields:**
- `team_id`, `name`, `plan_id` (required)
- `base_image`, `is_private_repo`, `replicas`, `git_url`, `initial_branch`, `clone_depth`, `source_workspace_id`, `welcome_message`, `vpn_config`, `restricted`, `env`

**WorkspaceUpdate fields:**
- `plan_id`, `base_image`, `name`, `replicas`, `vpn_config`, `restricted`

**Workspace sub-managers:**
- `workspace.env_vars` → `WorkspaceEnvVarManager`
- `workspace.landscape` → `WorkspaceLandscapeManager`
- `workspace.git` → `WorkspaceGitManager`
- `workspace.logs` → `WorkspaceLogManager`

### 5.4 Environment Variables

| SDK Method | Returns |
|------------|---------|
| `workspace.env_vars.get()` | `List[EnvVar]` |
| `workspace.env_vars.set(env_vars)` | `None` |
| `workspace.env_vars.delete(names)` | `None` |

**EnvVar:** `name: str`, `value: str`

### 5.5 Deployment / Landscape

| SDK Method | Returns |
|------------|---------|
| `workspace.landscape.deploy(profile?)` | `None` |
| `workspace.landscape.teardown()` | `None` |
| `workspace.landscape.scale(services)` | `None` |
| `workspace.landscape.start_stage(stage, profile?)` | `None` |
| `workspace.landscape.stop_stage(stage)` | `None` |
| `workspace.landscape.get_stage_status(stage)` | `PipelineStatusList` |
| `workspace.landscape.wait_for_stage(stage, timeout, poll_interval, server?)` | `PipelineStatusList` |

**Pipeline stages:** `prepare`, `test`, `run`
**Pipeline states:** `waiting`, `running`, `success`, `failure`, `aborted`

### 5.6 CI Profiles

| SDK Method | Returns |
|------------|---------|
| `workspace.landscape.list_profiles()` | `ResourceList[Profile]` |
| `workspace.landscape.get_profile(name)` | `str` (YAML) |
| `workspace.landscape.save_profile(name, config)` | `None` |
| `workspace.landscape.delete_profile(name)` | `None` |

**ProfileConfig** structure (YAML/Pydantic):
```yaml
schemaVersion: v0.2
prepare:
  steps:
    - command: "npm install"
test:
  steps:
    - command: "npm test"
run:
  web:                        # ReactiveServiceConfig
    steps:
      - command: "npm start"
    plan: 1
    replicas: 1
    network:
      ports:
        - port: 3000
          isPublic: true
  db:                         # ManagedServiceConfig
    provider: postgres
    plan: small
```

### 5.7 Git

| SDK Method | Returns |
|------------|---------|
| `workspace.git.get_head()` | `GitHead` (head: str) |
| `workspace.git.pull(remote?, branch?)` | `None` |

### 5.8 Logs

| SDK Method | Returns |
|------------|---------|
| `workspace.logs.collect(stage, step, max_entries?, timeout?)` | `List[LogEntry]` |
| `workspace.logs.collect_server(step, server, max_entries?, timeout?)` | `List[LogEntry]` |
| `workspace.logs.collect_replica(step, replica, max_entries?, timeout?)` | `List[LogEntry]` |

**LogEntry:** `timestamp`, `kind` (I/E), `data`

### 5.9 Metadata

| SDK Method | Returns |
|------------|---------|
| `sdk.metadata.list_datacenters()` | `List[Datacenter]` |
| `sdk.metadata.list_plans()` | `List[WsPlan]` |
| `sdk.metadata.list_images()` | `List[Image]` |

**Datacenter:** `id`, `name`, `city`, `country_code`
**WsPlan:** `id`, `price_usd`, `title`, `deprecated`, `characteristics` (CPU/GPU/RAM/SSD), `max_replicas`
**Image:** `id`, `name`, `supported_until`

### 5.10 Domains

| SDK Method | Returns |
|------------|---------|
| `team.domains.list()` | `List[Domain]` |
| `team.domains.get(name)` | `Domain` |
| `team.domains.create(name)` | `Domain` |
| `team.domains.update(name, CustomDomainConfig)` | `Domain` |
| `team.domains.update_workspace_connections(name, routing)` | `Domain` |
| `domain.verify_status()` | `DomainVerificationStatus` |
| `domain.delete()` | `None` |

**Domain fields:** `name`, `team_id`, `data_center_id`, `workspaces` (routing map), `certificate_request_status`, `dns_entries` (A/CNAME/TXT), `domain_verification_status`, `custom_config`

### 5.11 Usage

| SDK Method | Returns |
|------------|---------|
| `team.usage.get_landscape_summary(begin_date, end_date, limit?, offset?)` | `UsageSummaryResponse` |
| `team.usage.get_landscape_events(resource_id, begin_date, end_date, ...)` | `UsageEventsResponse` |

## 6. MCP Tool Inventory

### 6.1 Team Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `list_teams` | — | List all teams the user belongs to |
| `get_team` | `team_id: int` | Get details of a specific team |
| `create_team` | `name: str` | Create a new team |

### 6.2 Workspace Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `list_workspaces` | `team_id: int` | List all workspaces in a team |
| `get_workspace` | `workspace_id: int` | Get workspace details |
| `create_workspace` | `team_id, name, plan_id, git_url?, base_image?, ...` | Create a new workspace |
| `update_workspace` | `workspace_id, name?, plan_id?, replicas?, ...` | Update workspace config |
| `delete_workspace` | `workspace_id: int` | Delete a workspace |
| `get_workspace_status` | `workspace_id: int` | Check if workspace is running |
| `execute_command` | `workspace_id: int, command: str, env?: dict` | Execute a shell command in the workspace |

### 6.3 Deployment Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `deploy` | `workspace_id: int, profile?: str` | Trigger a full deployment |
| `teardown` | `workspace_id: int` | Tear down all services |
| `scale_services` | `workspace_id: int, services: dict[str, int]` | Scale services up/down |
| `start_pipeline_stage` | `workspace_id, stage, profile?` | Start prepare/test/run stage |
| `stop_pipeline_stage` | `workspace_id, stage` | Stop a pipeline stage |
| `get_pipeline_status` | `workspace_id, stage` | Get current pipeline status |
| `wait_for_stage` | `workspace_id, stage, timeout?, poll_interval?` | Wait for stage completion |

### 6.4 Profile Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `list_profiles` | `workspace_id: int` | List CI profiles (ci.*.yml) |
| `get_profile` | `workspace_id, name` | Read profile YAML content |
| `save_profile` | `workspace_id, name, yaml_content` | Save/create a CI profile |
| `delete_profile` | `workspace_id, name` | Delete a CI profile |

### 6.5 Env Var Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `get_env_vars` | `workspace_id: int` | List all environment variables |
| `set_env_vars` | `workspace_id, env_vars: list[{name, value}]` | Set/update env vars |
| `delete_env_vars` | `workspace_id, names: list[str]` | Delete env vars by name |

### 6.6 Git Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `get_git_head` | `workspace_id: int` | Get current HEAD commit |
| `git_pull` | `workspace_id, remote?, branch?` | Pull latest changes |

### 6.7 Log Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `collect_stage_logs` | `workspace_id, stage, step, max_entries?, timeout?` | Collect pipeline stage logs |
| `collect_server_logs` | `workspace_id, step, server, max_entries?, timeout?` | Collect server-specific logs |
| `collect_replica_logs` | `workspace_id, step, replica, max_entries?, timeout?` | Collect replica-specific logs |

### 6.8 Metadata Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `list_datacenters` | — | List available data centers |
| `list_plans` | — | List workspace plans with specs |
| `list_images` | — | List available base images |

### 6.9 Domain Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `list_domains` | `team_id: int` | List all custom domains |
| `get_domain` | `team_id, name` | Get domain details + DNS/cert status |
| `create_domain` | `team_id, name` | Register a new domain |
| `update_domain_config` | `team_id, name, config` | Update domain settings |
| `update_domain_routing` | `team_id, name, routing` | Map paths → workspaces |
| `verify_domain` | `team_id, name` | Trigger DNS verification |
| `delete_domain` | `team_id, name` | Remove a domain |

### 6.10 Usage Tools
| MCP Tool | Parameters | Description |
|----------|-----------|-------------|
| `get_usage_summary` | `team_id, begin_date, end_date, limit?, offset?` | Get resource usage summary |
| `get_usage_events` | `team_id, resource_id, begin_date, end_date, ...` | Get detailed usage events |

## 7. MCP Prompts

| Prompt | Arguments | Description |
|--------|-----------|-------------|
| `migrate-project` | `git_url: str, language?: str` | Step-by-step guide to migrate an existing repo to Codesphere |
| `deploy-project` | `workspace_id: int` | Guided deployment assistance |
| `troubleshoot` | `workspace_id: int, stage?: str` | Debug failing deployments using logs and status |

## 8. MCP Resources

| Resource URI | Description |
|-------------|-------------|
| `codesphere://plans` | Workspace plan catalog (CPU/RAM/SSD specs & pricing) |
| `codesphere://images` | Available base images with support dates |
| `codesphere://datacenters` | Datacenter locations |

## 9. Running the Server

### stdio (Local IDE integration)
```bash
uv run codesphere-mcp
```

### Streamable HTTP (Remote / multi-client)
```bash
uv run codesphere-mcp --transport streamable-http --port 8000
```

### Claude Desktop configuration
```json
{
  "mcpServers": {
    "codesphere": {
      "command": "uv",
      "args": ["--directory", "/path/to/codesphere-mcp", "run", "codesphere-mcp"],
      "env": { "CS_TOKEN": "your-token-here" }
    }
  }
}
```

### VS Code MCP configuration
```json
{
  "mcp": {
    "servers": {
      "codesphere": {
        "command": "uv",
        "args": ["--directory", "/path/to/codesphere-mcp", "run", "codesphere-mcp"],
        "env": { "CS_TOKEN": "your-token-here" }
      }
    }
  }
}
```

## 10. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| **One SDK instance per server lifetime** | `CodesphereSDK` is an async context manager — create once in `lifespan`, share via context |
| **Workspace-scoped tools take `workspace_id`** | Agent must specify which workspace to operate on (no hidden state) |
| **Logs use `collect()` not `stream()`** | MCP tools return results, not streams; collect with timeout + max entries, return as text |
| **Profile config as YAML string** | Agents can generate YAML using the ProfileBuilder pattern or raw strings |
| **Separate tool modules per domain** | Clean separation, easy to enable/disable tool groups, testable in isolation |
| **`src/` layout** | Prevents accidental imports from project root, standard Python packaging practice |
| **`uv` for everything** | Single tool for venv, deps, lockfile, and script running |

## 11. Future Considerations

- **Webhook support**: Listen for deployment status changes via SSE
- **Multi-workspace orchestration**: Higher-level tools that operate across workspaces
- **Caching layer**: Cache metadata (plans, images, DCs) to reduce API calls
- **Rate limiting**: Respect Codesphere API rate limits with backoff
- **Tool filtering**: Allow users to enable/disable tool groups via config
- **Auth rotation**: Support token refresh for long-running HTTP servers
