"""Tests for workspace tools."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from codesphere_mcp.tools.workspaces import (
    list_workspaces,
    get_workspace,
    get_workspace_status,
    execute_command,
)


@pytest.mark.asyncio
async def test_list_workspaces(mock_ctx, mock_sdk):
    ws = MagicMock(id=10, name="my-app", plan_id=1, replicas=1, data_center_id=1)
    mock_sdk.workspaces.list.return_value = [ws]

    result = await list_workspaces(mock_ctx, team_id=1)

    assert "ID: 10" in result
    assert "my-app" in result
    mock_sdk.workspaces.list.assert_awaited_once_with(1)


@pytest.mark.asyncio
async def test_list_workspaces_empty(mock_ctx, mock_sdk):
    mock_sdk.workspaces.list.return_value = []

    result = await list_workspaces(mock_ctx, team_id=1)

    assert "No workspaces found" in result


@pytest.mark.asyncio
async def test_get_workspace_status_running(mock_ctx, mock_sdk):
    ws = AsyncMock()
    status = MagicMock(is_running=True)
    ws.get_status.return_value = status
    mock_sdk.workspaces.get.return_value = ws

    result = await get_workspace_status(mock_ctx, workspace_id=10)

    assert "running" in result
    assert "not running" not in result


@pytest.mark.asyncio
async def test_execute_command(mock_ctx, mock_sdk):
    ws = AsyncMock()
    output = MagicMock(working_dir="/home/user", output="hello world", error="")
    ws.execute_command.return_value = output
    mock_sdk.workspaces.get.return_value = ws

    result = await execute_command(mock_ctx, workspace_id=10, command="echo hello")

    assert "hello world" in result
    assert "/home/user" in result
