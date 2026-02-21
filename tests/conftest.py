"""Shared test fixtures."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest


@pytest.fixture
def mock_sdk():
    """Create a mock CodesphereSDK instance."""
    sdk = AsyncMock()
    sdk.teams = AsyncMock()
    sdk.workspaces = AsyncMock()
    sdk.metadata = AsyncMock()
    return sdk


@pytest.fixture
def mock_ctx(mock_sdk):
    """Create a mock MCP Context with SDK in lifespan context."""
    ctx = MagicMock()
    ctx.request_context.lifespan_context = {"sdk": mock_sdk}
    return ctx
