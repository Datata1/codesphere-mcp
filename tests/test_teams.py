"""Tests for team tools."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from codesphere_mcp.tools.teams import list_teams, get_team, create_team


@pytest.mark.asyncio
async def test_list_teams_returns_formatted_list(mock_ctx, mock_sdk):
    team1 = MagicMock(id=1, name="My Team")
    team2 = MagicMock(id=2, name="Other Team")
    mock_sdk.teams.list.return_value = [team1, team2]

    result = await list_teams(mock_ctx)

    assert "Team ID: 1" in result
    assert "My Team" in result
    assert "Team ID: 2" in result
    mock_sdk.teams.list.assert_awaited_once()


@pytest.mark.asyncio
async def test_list_teams_empty(mock_ctx, mock_sdk):
    mock_sdk.teams.list.return_value = []

    result = await list_teams(mock_ctx)

    assert "No teams found" in result


@pytest.mark.asyncio
async def test_get_team(mock_ctx, mock_sdk):
    team = MagicMock()
    team.model_dump_json.return_value = '{"id": 1, "name": "Test"}'
    mock_sdk.teams.get.return_value = team

    result = await get_team(mock_ctx, team_id=1)

    assert '"id": 1' in result
    mock_sdk.teams.get.assert_awaited_once_with(1)
