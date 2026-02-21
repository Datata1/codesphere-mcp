"""Tests for deployment tools."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from codesphere_mcp.tools.deployment import (
    deploy,
    teardown,
    get_pipeline_status,
)


@pytest.mark.asyncio
async def test_deploy(mock_ctx, mock_sdk):
    ws = AsyncMock()
    ws.landscape = AsyncMock()
    mock_sdk.workspaces.get.return_value = ws

    result = await deploy(mock_ctx, workspace_id=10)

    assert "Deployment started" in result
    ws.landscape.deploy.assert_awaited_once_with(profile="default")


@pytest.mark.asyncio
async def test_deploy_with_profile(mock_ctx, mock_sdk):
    ws = AsyncMock()
    ws.landscape = AsyncMock()
    mock_sdk.workspaces.get.return_value = ws

    result = await deploy(mock_ctx, workspace_id=10, profile="production")

    assert "production" in result
    ws.landscape.deploy.assert_awaited_once_with(profile="production")


@pytest.mark.asyncio
async def test_teardown(mock_ctx, mock_sdk):
    ws = AsyncMock()
    ws.landscape = AsyncMock()
    mock_sdk.workspaces.get.return_value = ws

    result = await teardown(mock_ctx, workspace_id=10)

    assert "Teardown" in result
    ws.landscape.teardown.assert_awaited_once()
