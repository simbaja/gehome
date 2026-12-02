"""Unit tests for GeAppliance client delegation helpers."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

from gehomesdk import GeAppliance


def test_appliance_async_request_features_delegates_correctly() -> None:
    """GeAppliance.async_request_features should call client.async_request_features."""

    async def _run() -> None:
        client = MagicMock()
        client.client_priority = 1
        client.async_request_features = AsyncMock()
        client.async_request_update = AsyncMock()

        appliance = GeAppliance("11:22:33:44:55:66", client)
        await appliance.async_request_features()

        client.async_request_features.assert_awaited_once_with(appliance)
        client.async_request_update.assert_not_called()

    asyncio.run(_run())
