"""Unit tests for GeBaseClient reconnect, redaction, and proactive token refresh."""

import asyncio
from datetime import datetime, timedelta
import logging
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from gehomesdk import (
    EVENT_TOKEN_REFRESHED,
    GeAuthFailedError,
    GeAuthTermsRequiredError,
    GeClientState,
    GeNeedsReauthenticationError,
    GeWebsocketClient,
)
from gehomesdk.clients.const import (
    CLIENT_BACKOFF_FACTOR,
    CLIENT_MAX_RETRIES,
    CLIENT_MAX_RETRY_INTERVAL,
    CLIENT_RETRY_INTERVAL,
    CLIENT_TOKEN_REFRESH_BUFFER,
)


def _make_client(**kwargs: Any) -> GeWebsocketClient:
    """Create a GeWebsocketClient configured for offline unit tests."""
    return GeWebsocketClient(
        username="user@example.com",
        password="secret",
        region="US",
        retry_interval=0.01,
        max_retry_interval=0.05,
        backoff_factor=2.0,
        **kwargs,
    )


def test_default_retry_and_refresh_constants() -> None:
    """Default retry and buffer constants should allow multiple fast SDK retries."""
    assert CLIENT_MAX_RETRIES == 3
    assert CLIENT_RETRY_INTERVAL == 5
    assert CLIENT_MAX_RETRY_INTERVAL == 60
    assert CLIENT_BACKOFF_FACTOR == 2.0
    assert CLIENT_TOKEN_REFRESH_BUFFER == 60


def test_retry_delay_exponential_backoff() -> None:
    """Exponential backoff should scale with retry count and cap at max_retry_interval."""
    client = GeWebsocketClient(
        "user@example.com",
        "secret",
        retry_interval=10.0,
        max_retry_interval=60.0,
        backoff_factor=2.0,
    )
    client._retries_since_last_connect = -1
    assert client._get_retry_delay() == 10.0
    client._retries_since_last_connect = 0
    assert client._get_retry_delay() == 20.0
    client._retries_since_last_connect = 1
    assert client._get_retry_delay() == 40.0
    client._retries_since_last_connect = 2
    assert client._get_retry_delay() == 60.0


def test_unlimited_retries_and_auth_failure_propagates() -> None:
    """max_retries=None retries transient drops and propagates fatal auth errors."""

    async def _run() -> None:
        client = _make_client(max_retries=None)

        run_calls = 0

        async def _fake_run() -> None:
            nonlocal run_calls
            run_calls += 1
            client._has_successful_connect = True
            raise GeNeedsReauthenticationError()

        refresh_calls = 0

        async def _fake_refresh() -> dict[str, str]:
            nonlocal refresh_calls
            refresh_calls += 1
            if refresh_calls < 3:
                return {"endpoint": "wss://example.com/ws?token=abc"}
            raise GeAuthTermsRequiredError("Accept updated terms")

        with (
            patch.object(client, "_async_run_client", side_effect=_fake_run),
            patch.object(client, "async_do_refresh_login_flow", side_effect=_fake_refresh),
            pytest.raises(GeAuthTermsRequiredError),
        ):
            await client.async_run_client()

        assert run_calls == 3
        assert refresh_calls == 3
        assert isinstance(client.last_error, GeAuthTermsRequiredError)
        assert client.state == GeClientState.DISCONNECTED

    asyncio.run(_run())


def test_first_connect_error_redacts_url_in_logs(caplog: Any) -> None:
    """Unhandled errors containing WSS URLs with tokens should be redacted in logs."""

    async def _run() -> None:
        client = _make_client()

        async def _boom() -> None:
            raise RuntimeError("Handshake failed for wss://api.example.com/ws?token=secret123")

        with (
            caplog.at_level(logging.WARNING, logger="gehomesdk.clients.base_client"),
            patch.object(client, "_async_run_client", side_effect=_boom),
        ):
            await client.async_run_client()

        assert "secret123" not in caplog.text
        assert isinstance(client.last_error, RuntimeError)

    asyncio.run(_run())


def test_proactive_token_refresh_and_event() -> None:
    """async_ensure_valid_token refreshes expiring tokens and emits EVENT_TOKEN_REFRESHED."""

    async def _run() -> None:
        client = _make_client()
        client._session = MagicMock()
        tokens: list[str | None] = []

        async def _on_token(tok: str | None) -> None:
            tokens.append(tok)

        client.add_event_handler(EVENT_TOKEN_REFRESHED, _on_token)

        # Still valid beyond buffer
        client._access_token = "valid-access"
        client._token_expiration_time = datetime.now() + timedelta(minutes=10)
        assert not client.is_token_expired
        assert not client.is_token_expiring_soon(buffer_seconds=60)
        assert not await client.async_ensure_valid_token(buffer_seconds=60)

        # Within buffer -> triggers proactive refresh before exact expiration
        client._token_expiration_time = datetime.now() + timedelta(seconds=30)
        assert not client.is_token_expired
        assert client.is_token_expiring_soon(buffer_seconds=60)

        async def _fake_refresh_oauth2(session: Any, refresh_token: str | None) -> dict[str, Any]:
            return {
                "access_token": "new-access",
                "refresh_token": "rotated-refresh",
                "expires_in": 3600,
            }

        with (
            patch(
                "gehomesdk.clients.base_client.async_refresh_oauth2_token",
                side_effect=_fake_refresh_oauth2,
            ),
            patch.object(
                client,
                "_async_get_wss_credentials",
                AsyncMock(return_value={"endpoint": "wss://example.com/ws?token=new"}),
            ),
        ):
            client._refresh_token = "old-refresh"
            assert await client.async_ensure_valid_token()
            assert client.refresh_token == "rotated-refresh"
            assert not client.is_token_expired
            await asyncio.sleep(0)

        assert tokens == ["rotated-refresh"]

    asyncio.run(_run())


def test_proactive_refresh_and_rotate_propagates_auth_error() -> None:
    """Fatal auth error during proactive WS rotation is recorded and propagated."""

    async def _run() -> None:
        client = _make_client()
        client._session = MagicMock()

        with patch.object(
            client,
            "async_refresh_credentials",
            AsyncMock(side_effect=GeAuthFailedError("revoked")),
        ):
            await client._proactive_refresh_and_rotate()

        assert isinstance(client.last_error, GeAuthFailedError)

        async def _fake_run_with_error() -> None:
            client._last_error = GeAuthFailedError("revoked")

        with (
            patch.object(client, "_async_run_client", side_effect=_fake_run_with_error),
            pytest.raises(GeAuthFailedError),
        ):
            await client.async_run_client()

        assert client.state == GeClientState.DISCONNECTED

    asyncio.run(_run())
