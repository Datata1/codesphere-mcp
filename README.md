# codesphere-mcp

MCP server for the [Codesphere](https://codesphere.com) cloud platform. Enables AI agents to create, deploy, and manage projects on Codesphere.

## Features

- **41 tools** covering teams, workspaces, deployments, CI profiles, env vars, git, logs, metadata, domains, and usage
- **3 guided prompts** for project migration, deployment, and troubleshooting
- **3 resources** exposing platform metadata (plans, images, datacenters)
- **Dual transport** — stdio (local) and Streamable HTTP (remote)

## Quick Start

```bash
# Clone and install
git clone <repo-url> && cd codesphere-mcp
uv sync

# Set your API token
export CS_TOKEN=your-codesphere-api-token

# Run (stdio mode for Claude Desktop / VS Code)
uv run codesphere-mcp
```

## Configuration

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `CS_TOKEN` | Yes | — | Codesphere API access token |
| `CS_BASE_URL` | No | `https://codesphere.com/api` | API base URL |

Copy `.env.example` to `.env` for local development.

## Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "codesphere": {
      "command": "uv",
      "args": ["--directory", "/path/to/codesphere-mcp", "run", "codesphere-mcp"],
      "env": { "CS_TOKEN": "your-token" }
    }
  }
}
```

## VS Code

Add to `.vscode/settings.json` or user settings:

```json
{
  "mcp": {
    "servers": {
      "codesphere": {
        "command": "uv",
        "args": ["--directory", "/path/to/codesphere-mcp", "run", "codesphere-mcp"],
        "env": { "CS_TOKEN": "your-token" }
      }
    }
  }
}
```

## Development

```bash
uv sync                        # Install deps
CS_TOKEN=test uv run pytest    # Run tests
```

## Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for the full design document.
