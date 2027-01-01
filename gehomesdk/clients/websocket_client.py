import asyncio
import contextlib
import json
import logging
import ssl
import time

from aiohttp import ClientError, ClientTimeout
from websockets.asyncio.client import ClientConnection, connect
from websockets.protocol import State
from websockets.exceptions import WebSocketException, ConnectionClosed
from typing import Any
from collections.abc import AsyncIterator, AsyncIterable

from ..erd import ErdCode, ErdCodeType
from ..exception import (
    GeAuthFailedError,
    GeDuplicateApplianceError,
    GeGeneralServerError,
    GeNeedsReauthenticationError,
    GeNotAuthenticatedError,
    GeRequestError,
)
from ..ge_appliance import GeAppliance
from ..redact import redact_identifier, redact_payload, redact_urls_in_text

from .async_helpers import CancellableAsyncIterator
from .base_client import GeBaseClient
from .const import (
    API_URL,
    CLIENT_BACKOFF_FACTOR,
    CLIENT_MAX_RETRIES,
    CLIENT_MAX_RETRY_INTERVAL,
    CLIENT_RETRY_INTERVAL,
    CLIENT_TOKEN_REFRESH_BUFFER,
    EVENT_ADD_APPLIANCE, 
    EVENT_APPLIANCE_NOTIFICATION_RECEIVED,
    EVENT_APPLIANCE_STATE_CHANGE,
    EVENT_APPLIANCE_UPDATE_RECEIVED,
    EVENT_COMMAND_RESPONSE,
    EVENT_GOT_APPLIANCE_LIST,
    EVENT_GOT_APPLIANCE_FEATURES,
)
from .states import GeClientState

ALL_ERD = "allErd"
API_HOST = API_URL[8:]  # Drop the https://
LIST_APPLIANCES = "List-appliances"
REQUEST_FEATURES = "Request-features"
REQUEST_MESSAGES = "Request-messages"
SEND_COMMAND = "sendCommand"
SET_ERD = "setErd"

KEEPALIVE_TIMEOUT = 30
LIST_APPLIANCES_FREQUENCY = 600

# How long polled values are ignored for an ERD after a command was accepted.
# The service answers polls from a cache that keeps the old value until the
# appliance publishes the new one; a refrigerator was seen to take almost 4
# minutes. The limit lets a command that the appliance never applies show up.
COMMAND_CONFIRMATION_TIMEOUT = 300

# Bounds the WSS-credentials fetch below. This is a small JSON API call, not
# a login page, so it doesn't need the caller's session-wide default (which
# for Home Assistant's shared session is a 300s total timeout).
WSS_CREDENTIALS_TIMEOUT = ClientTimeout(total=15)

_LOGGER = logging.getLogger(__name__)

async def WebsocketAsyncIterableAdapter(source: AsyncIterable[str | bytes]) -> AsyncIterator[str]:
    async for msg in source:
        if isinstance(msg, bytes):
            yield msg.decode()
        if isinstance(msg, str):
            yield msg
        else:
            raise TypeError("Unknown message format received.")

class GeWebsocketClient(GeBaseClient):
    """
    Client for GE's Websocket pseudo-MQTT API.
    """
    client_priority = 2  # This should be the primary client

    def __init__(
            self, 
            username: str, 
            password: str, 
            region: str = "US", 
            event_loop: asyncio.AbstractEventLoop | None = None, 
            keepalive: int | None = KEEPALIVE_TIMEOUT, 
            list_frequency: int | None = LIST_APPLIANCES_FREQUENCY, 
            ssl_context: ssl.SSLContext | None = None,
            refresh_token: str | None = None,
            max_retries: int | None = CLIENT_MAX_RETRIES,
            retry_interval: float = CLIENT_RETRY_INTERVAL,
            max_retry_interval: float = CLIENT_MAX_RETRY_INTERVAL,
            backoff_factor: float = CLIENT_BACKOFF_FACTOR,
            proactive_token_refresh: bool = True,
            token_refresh_buffer: float = CLIENT_TOKEN_REFRESH_BUFFER,
            ):
        super().__init__(
            username,
            password,
            region,
            event_loop,
            refresh_token=refresh_token,
            max_retries=max_retries,
            retry_interval=retry_interval,
            max_retry_interval=max_retry_interval,
            backoff_factor=backoff_factor,
            token_refresh_buffer=token_refresh_buffer,
        )
        self._endpoint: str | None = None
        self._socket: ClientConnection | None = None
        self._pending_erds: dict[tuple[str, str], str]  = {}
        # When to stop waiting for an appliance to publish a commanded ERD
        self._unconfirmed_erds: dict[tuple[str, str], float] = {}
        self._keepalive_timeout: int | None = keepalive
        self._keepalive_fut: asyncio.Future | None = None
        self._list_frequency: int | None = list_frequency
        self._list_fut: asyncio.Future | None = None
        self._proactive_token_refresh = proactive_token_refresh
        # Built lazily in _async_ensure_ssl_context(): ssl.create_default_context()
        # reads the system trust store from disk and is synchronous, so calling
        # it here would block the event loop for however long that disk read
        # takes -- Home Assistant's own blocking-call detector flags exactly
        # this call when it happens on the loop thread.
        self._ssl_context = ssl_context

    @property
    def available(self) -> bool:
        """ Indicates whether the client is available for sending/receiving commands """
        return self._socket is not None and self._socket.state == State.OPEN

    async def _async_ensure_ssl_context(self) -> ssl.SSLContext:
        """Build the default SSL context off the event loop thread, if needed."""
        if self._ssl_context is None:
            self._ssl_context = await asyncio.get_running_loop().run_in_executor(
                None, ssl.create_default_context
            )
        return self._ssl_context

    async def _async_do_full_login_flow(self) -> dict[str,str]:
        """Perform a complete login flow, returning credentials."""

        _LOGGER.debug('Getting OAuth2 token')
        await self._async_get_oauth2_token()

        _LOGGER.debug('Getting WS credentials')
        return await self._async_get_wss_credentials()
    
    async def _async_do_refresh_login_flow(self) -> dict[str, str]:
        """Perform a refresh login flow, returning credentials"""

        _LOGGER.debug('Refreshing OAuth2 token')
        await self._async_refresh_oauth2_token()

        _LOGGER.debug('Getting WS credentials')
        return await self._async_get_wss_credentials()

    async def _async_get_wss_credentials(self) -> dict[str,str]:
        """Get WSS credentials"""

        await self._set_state(GeClientState.AUTHORIZING_CLIENT)

        if not self._session:
            raise GeAuthFailedError("Valid session required.")
        if not self._access_token:
            raise GeAuthFailedError("Valid access token required.")

        uri = f'{API_URL}/v1/websocket'
        auth_header = { 'Authorization': 'Bearer ' + self._access_token }
        async with self._session.get(
            uri, headers=auth_header, timeout=WSS_CREDENTIALS_TIMEOUT
        ) as resp:
            if 400 <= resp.status < 500:
                raise GeAuthFailedError(await resp.text())
            if resp.status >= 500:
                raise GeGeneralServerError(await resp.text())
            return await resp.json()
        
    @property
    def endpoint(self) -> str:
        try:
            return self.credentials['endpoint']
        except (TypeError, KeyError):
            raise GeNotAuthenticatedError

    @property
    def websocket(self) -> ClientConnection | None:
        return self._socket

    def _initialize_event_handlers(self):
        super()._initialize_event_handlers()
        self.add_event_handler(EVENT_APPLIANCE_STATE_CHANGE, self._maybe_trigger_appliance_init_event)

    async def _async_run_client(self) -> None:
        """Run the client."""
        try:
            await self._set_state(GeClientState.CONNECTING)

            try:
                ssl_context = await self._async_ensure_ssl_context()
                async with connect(self.endpoint, ssl=ssl_context) as ws:
                    self._socket = ws

                    self._setup_futures()
                    await self._subscribe_all()
                    await self._set_connected()
                    await self._get_appliance_list()

                    async for message in CancellableAsyncIterator(WebsocketAsyncIterableAdapter(ws), self._disconnect_requested):
                        try:
                            await self._process_message(message)
                        except GeRequestError:
                            _LOGGER.exception("Could not process request")

            except WebSocketException as err:
                _LOGGER.error(
                    "Unknown error reading socket: %s",
                    redact_urls_in_text(str(err)),
                )
            except RuntimeError as err:
                #do nothing if it's a StopAsyncIteration, we just stopped the iteration
                #as part of the disconnect
                if not isinstance(err.__cause__, StopAsyncIteration):
                    raise             
            except asyncio.CancelledError:
                # Re-raise if this task itself is being cancelled (e.g., owner shutdown);
                # swallowing it would cause async_run_client() to sleep and reconnect.
                # Non-task-cancelling CancelledError from an internal future is still absorbed.
                task = asyncio.current_task()
                if task is not None and task.cancelling():
                    raise

        finally:
            await self._teardown_futures()
            await self._disconnect()
            
    async def _send_api_request(
        self,
        method: str,
        path: str,
        msg_id: str,
        body: dict[str, Any] | None = None,
    ) -> None:
        """Build and send a `websocket#api` request frame."""
        msg_dict: dict[str, Any] = {
            "kind": "websocket#api",
            "action": "api",
            "host": API_HOST,
            "method": method,
            "path": path,
            "id": msg_id,
        }
        if body is not None:
            msg_dict["body"] = body
        await self._send_dict(msg_dict)

    async def async_send_command(
        self, appliance: GeAppliance, cmd: str, data: list[Any] | None = None
    ) -> None:
        '''
        Send command via websocket
        '''
        if data is None:
            data = []

        mac_addr = appliance.mac_addr

        request_body = {
            "kind": "appliance#control",
            "userId": self.user_id,
            "applianceId": appliance.mac_addr,
            "command": cmd,
            "data": data,
            "ackTimeout": 10,
            "delay": 0,
        }

        await self._send_api_request(
            "POST",
            f"/v1/appliance/{mac_addr}/control/{cmd}",
            f"{mac_addr}-{SEND_COMMAND}-{cmd}",
            body=request_body,
        )

    async def async_set_erd_value(self, appliance: GeAppliance, erd_code: ErdCodeType, erd_value: Any) -> None:
        if isinstance(erd_code, ErdCode):
            raw_erd_code = erd_code.value
        else:
            raw_erd_code = erd_code
        raw_erd_code = raw_erd_code.upper().replace("0X", "0x")

        mac_addr = appliance.mac_addr

        request_body = {
            "kind": "appliance#erdListEntry",
            "userId": self.user_id,
            "applianceId": appliance.mac_addr,
            "erd": raw_erd_code,
            "value": erd_value,
            "ackTimeout": 10,
            "delay": 0,
        }

        self._pending_erds[(mac_addr, raw_erd_code)] = erd_value
        await self._send_api_request(
            "POST",
            f"/v1/appliance/{mac_addr}/erd/{raw_erd_code}",
            f"{mac_addr}-{SET_ERD}-{raw_erd_code}",
            body=request_body,
        )

    async def async_request_update(self, appliance: GeAppliance) -> None:
        """Request an appliance send a full update."""
        _LOGGER.debug("Requesting update for client %s", redact_identifier(appliance.mac_addr))
        await self._send_api_request(
            "GET",
            f"/v1/appliance/{appliance.mac_addr}/erd",
            f"{appliance.mac_addr}-{ALL_ERD}",
        )

    async def async_request_message(self, appliance: GeAppliance) -> None:
        """Request an appliance get notification history"""
        _LOGGER.debug(
            "Requesting notification history for client %s",
            redact_identifier(appliance.mac_addr),
        )
        await self._send_api_request(
            "GET",
            f"/v1/appliance/{appliance.mac_addr}/message",
            f"{appliance.mac_addr}-{REQUEST_MESSAGES}",
        )

    async def async_request_features(self, appliance: GeAppliance) -> None:
        """Request an appliance send features."""
        _LOGGER.debug("Requesting features for client %s", redact_identifier(appliance.mac_addr))
        await self._send_api_request(
            "GET",
            f"/v1/appliance/{appliance.mac_addr}/feature",
            REQUEST_FEATURES,
        )

    def _setup_futures(self) -> None:
        loop = self.loop
        if self._keepalive_timeout and (self._keepalive_fut is None or self._keepalive_fut.done()):
            self._keepalive_fut = loop.create_task(self._keep_alive(self._keepalive_timeout))
        if self._list_frequency and (self._list_fut is None or self._list_fut.done()):
            self._list_fut = loop.create_task(self._refresh_appliances(self._list_frequency))

    async def _teardown_futures(self) -> None:
        for fut in (self._keepalive_fut, self._list_fut):
            if fut is not None:
                fut.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    try:
                        await asyncio.wait_for(fut, timeout=3.0)
                    except Exception:
                        # swallow exceptions during teardown, but log unexpected ones
                        _LOGGER.debug("Background task raised during teardown", exc_info=True)
        self._keepalive_fut = None
        self._list_fut = None

    async def _close_socket(self, *, clear: bool = False, quiet: bool = False) -> None:
        """Close the active WebSocket if open, optionally clearing the reference."""
        ws = self._socket
        if ws is not None and ws.state != State.CLOSED:
            try:
                await ws.close()
            except Exception as err:
                if not quiet:
                    _LOGGER.warning("Error closing websocket: %s", redact_urls_in_text(str(err)))
        if clear:
            self._socket = None

    async def _disconnect(self) -> None:
        """Disconnect and cleanup."""
        await self._close_socket(clear=True)

    async def _process_pending_erd(self, message_id: str) -> None:
        id_parts = message_id.split("-")
        if id_parts[1] != SET_ERD:
            raise ValueError("Invalid message id")
        mac_addr = id_parts[0]
        raw_erd_code = id_parts[2]
        erd_value = self._pending_erds.get((mac_addr, raw_erd_code))
        if erd_value is not None:
            _LOGGER.debug("")
            try:
                # Set before the update, whose event handlers may request a poll
                self._unconfirmed_erds[self._erd_key(mac_addr, raw_erd_code)] = (
                    time.monotonic() + COMMAND_CONFIRMATION_TIMEOUT
                )
                await self._update_appliance_state(mac_addr, {raw_erd_code: erd_value})
            except KeyError:
                pass

    @staticmethod
    def _erd_key(mac_addr: str, erd_code: str) -> tuple[str, str]:
        """Identify an ERD of an appliance regardless of the case used in a message."""
        return mac_addr.upper(), erd_code.lower()

    def _is_awaiting_confirmation(self, mac_addr: str, erd_code: str) -> bool:
        """Whether an accepted command makes the polled value of an ERD unreliable."""
        key = self._erd_key(mac_addr, erd_code)
        deadline = self._unconfirmed_erds.get(key)
        if deadline is None:
            return False
        if time.monotonic() < deadline:
            return True
        del self._unconfirmed_erds[key]
        return False

    async def _process_message(self, message: str) -> None:
        """
        Process an incoming message.
        """
        message_dict: dict[str, Any] = json.loads(message)
        try:
            kind = message_dict['kind']
        except KeyError:
            if _LOGGER.isEnabledFor(logging.DEBUG):
                _LOGGER.debug("Could not get message kind, skipping message: %s", redact_payload(message_dict))
            return

        #if we have a response that indicates success, check it
        if not message_dict.get("success", True) or message_dict.get("code", 200) != 200:
            if message_dict.get("code") in [401,403] or message_dict.get("reason") == "Access token expired":
                raise GeNeedsReauthenticationError
            raise GeRequestError(message, message_dict.get("code"), message_dict.get("reason"))

        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug("WSS Message received: %s", redact_payload(message_dict))
        kind_lower = kind.lower()
        if kind_lower == "publish#erd":
            await self._process_erd_update(message_dict)
        elif kind_lower.startswith("publish#alert") or kind_lower in (
            "publish#message",
            "publish#notification",
        ):
            await self._process_notification_push(message_dict)
        elif kind_lower == "websocket#api":
            try:
                message_id = message_dict["id"]
            except KeyError:
                return
            body = message_dict.get("body")
            body_kind = body.get("kind") if isinstance(body, dict) else None
            if message_id == LIST_APPLIANCES:
                await self._process_appliance_list(message_dict)
            elif message_id == REQUEST_FEATURES:
                await self._process_appliance_features(message_dict)
            elif f"-{SET_ERD}-" in message_id:
                await self._process_pending_erd(message_id)
            elif f"-{SEND_COMMAND}-" in message_id:
                await self._process_command_response(message_dict)
            elif f"-{REQUEST_MESSAGES}" in message_id or body_kind == "appliance#messageList":
                await self._process_appliance_messages(message_dict)
            elif f"-{ALL_ERD}" in message_id:
                await self._process_cache_update(message_dict)
            else:
                if _LOGGER.isEnabledFor(logging.DEBUG):
                    _LOGGER.debug("Unknown message received: %s", redact_payload(message_dict))

        #added per #867 in websocket project        
        await asyncio.sleep(0)

    async def _process_appliance_list(self, message_dict: dict) -> None:
        """
        Process the appliance list.

        These messages should take the form::

            {"kind": "websocket#api",
             "id": "List-appliances",
             "request":{...},
             "success": True,
             "code": 200,
             "body": {
                "kind": "appliance#applianceList",
                "userId": "USER_ID",
                "items":[
                    {"applianceId": "MAC_ADDR_1",
                     "type": "TYPE_1",
                     "brand": "Unknown",
                     "jid":"<MAC_ADDR_1>_<USER_ID>",
                     "nickname":"NICKNAME",
                     "online":"ONLINE"
                    },
                    ...,
                ],
            }

        :param message_dict:
        """
        body = message_dict["body"]
        if body.get("kind") != "appliance#applianceList":
            raise ValueError("Not an applianceList")
        items = body["items"]
        for item in items:
            mac_addr = item["applianceId"].upper()
            online = item['online'].upper() == "ONLINE"

            #if we already have the appliance, just update it's online status
            if mac_addr in self.appliances:
                await self._set_appliance_availability(self.appliances[mac_addr], online)
                continue

            await self._add_appliance(mac_addr, online)
        await self.async_event(EVENT_GOT_APPLIANCE_LIST, items)

    async def _process_appliance_features(self, message_dict: dict) -> None:
        """
        Process the appliance features.

        These messages should take the form::

            {"kind": "websocket#api",
             "id": "Request-features",
             "request":{...},
             "success": True,
             "code": 200,
             "body": {
                "kind": "appliance#applianceFeature",
                "userId": "USER_ID",
                "applianceId": "APPLIANCE_MAC",
                "features":[
                    "CLOTHES_WASHER_V1_SMART_DISPENSE",
                     "CLOTHES_WASHER_V1_WASHER_LINK",
                     "MORE_FEATURES_IF_AVAILABLE"
                    ],
                },
            }

        :param message_dict:
        """
        body = message_dict["body"]
        if body.get("kind") != "appliance#applianceFeature":
            raise ValueError("Not an applianceFeature")
        items = body["features"]
        mac_addr = body["applianceId"].upper()
        _LOGGER.debug("Received features %s for %s", items, redact_identifier(mac_addr))
        if mac_addr in self.appliances:
            await self._set_appliance_features(self.appliances[mac_addr], items)        

        await self.async_event(EVENT_GOT_APPLIANCE_FEATURES, items)

    async def _process_cache_update(self, message_dict: dict) -> None:
        """
        Process an appliance's full cache update.
        
        These messages should take the form::

            {
                "body": {
                    "applianceId": "MAC_ADDRESS",
                    "items": [
                        {"erd": "ERD_CODE_1", "time": "UPDATE_TIMESTAMP_1", "value": "VALUE_1"},
                        ...,
                        {"erd": "ERD_CODE_N", "time": "UPDATE_TIMESTAMP_N", "value": "VALUE_N"},
                    ],
                    "kind": "appliance#erdList",
                    "userId": "USER_ID"
                },
                "code": 200,
                "id": "<MAC_ADDRESS>-allErd",
                "kind": "websocket#api",
                "request": {...},
                "success": True,
            }

        Values of ERDs that were just commanded are skipped, because the cache can
        still hold the value from before the command.
        """
        body = message_dict["body"]
        if body.get("kind") != "appliance#erdList":
            raise ValueError("Not an erdList")
        mac_addr = body["applianceId"].upper()
        updates = {
            i["erd"]: i["value"]
            for i in body["items"]
            if not self._is_awaiting_confirmation(mac_addr, i["erd"])
        }
        await self._update_appliance_state(mac_addr, updates)

    async def _process_command_response(self, message_dict: dict[str, Any]) -> None:
        """Process a response to a websocket command."""
        message_id = str(message_dict.get("id", ""))
        parts = message_id.split("-", 2)
        mac_addr = parts[0].upper() if parts else ""
        cmd = parts[2] if len(parts) > 2 else ""
        body = message_dict.get("body")
        appliance = self.appliances.get(mac_addr)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug(
                "Command response for %s (%s): %s",
                redact_identifier(mac_addr),
                cmd,
                redact_payload(body),
            )
        await self.async_event(EVENT_COMMAND_RESPONSE, [appliance, cmd, body])

    async def _process_appliance_messages(self, message_dict: dict[str, Any]) -> None:
        """Process notification/message history returned by GET /v1/appliance/{mac}/message."""
        body = message_dict.get("body")
        if not isinstance(body, dict):
            return
        mac_addr = str(body.get("applianceId") or "").upper()
        if not mac_addr:
            message_id = str(message_dict.get("id", ""))
            mac_addr = message_id.split("-", 1)[0].upper()
        appliance = self.appliances.get(mac_addr)
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug(
                "Received notification history for %s: %s",
                redact_identifier(mac_addr),
                redact_payload(body),
            )
        await self.async_event(EVENT_APPLIANCE_NOTIFICATION_RECEIVED, [appliance, body])

    async def _process_notification_push(self, message_dict: dict[str, Any]) -> None:
        """Process an incoming push alert/notification message."""
        item = message_dict.get("item")
        body = message_dict.get("body")
        source = item if isinstance(item, dict) else (body if isinstance(body, dict) else message_dict)
        mac_addr = str(
            source.get("applianceId") or message_dict.get("applianceId") or ""
        ).upper()
        appliance = self.appliances.get(mac_addr) if mac_addr else None
        if _LOGGER.isEnabledFor(logging.DEBUG):
            _LOGGER.debug(
                "Received push notification for %s: %s",
                redact_identifier(mac_addr),
                redact_payload(message_dict),
            )
        await self.async_event(EVENT_APPLIANCE_NOTIFICATION_RECEIVED, [appliance, message_dict])

    async def _process_erd_update(self, message_dict: dict) -> None:
        """
        Process an ERD update (pseudo-HTTP PUBLISH).

        These messages should be in the form::

            {
                "item": {
                    "applianceId": "MAC_ADDRESS",
                    "erd": "ERD_CODE",
                    "time": "UPDATE_TIMESTAMP",
                    "value": "SOME_VALUE",
                },
                "resource": "/appliance/<MAC_ADDRESS>/erd/<ERD_CODE>",
                "kind": "publish#erd",
                "userId":"USER_ID"
            }

        :param message_dict: dict, the json-decoded message.
        """
        item = message_dict["item"]
        mac_addr = item["applianceId"].upper()
        update = {item['erd']: item['value']}
        # The appliance itself reported this value, so the cache is current again
        self._unconfirmed_erds.pop(self._erd_key(mac_addr, item['erd']), None)
        await self._update_appliance_state(mac_addr, update)

    async def _update_appliance_state(self, mac_addr: str, updates: dict[ErdCodeType, str]) -> None:
        """Update appliance state, performing callbacks if necessary."""
        try:
            appliance = self.appliances[mac_addr]
        except KeyError:
            return
        state_changes = appliance.update_erd_values(updates)
        if state_changes:
            await self.async_event(EVENT_APPLIANCE_STATE_CHANGE, [appliance, state_changes])
        await self.async_event(EVENT_APPLIANCE_UPDATE_RECEIVED, [appliance, updates])

    async def _send_dict(self, msg_dict: dict[str, Any]) -> None:
        """JSON encode a dictionary and send it."""
        payload = json.dumps(msg_dict)
        try:
            #if there's no socket, assume the connection is closed
            if self.websocket is None or self.websocket.state != State.OPEN:
                _LOGGER.info("WebSocket is not open. Cannot send message.")
                return
            
            #send the payload
            if _LOGGER.isEnabledFor(logging.DEBUG):
                _LOGGER.debug("Sending payload %s", redact_payload(msg_dict))
            await self.websocket.send(payload)

            #added per #867 in websocket project   
            await asyncio.sleep(0)

        except ConnectionClosed:
            _LOGGER.info("Tried to send a message, but connection already closed.")

    async def _proactive_refresh_and_rotate(self) -> None:
        """Refresh expiring credentials and trigger an immediate socket rotation."""
        if self._session is None:
            return
        _LOGGER.debug("Proactively refreshing credentials before token expiry")
        try:
            await self.async_refresh_credentials()
        except GeAuthFailedError as err:
            # Record fatal auth error and close the socket so async_run_client() propagates it.
            self._last_error = err
            await self._close_socket(quiet=True)
            return
        except (ClientError, asyncio.TimeoutError, GeGeneralServerError, GeRequestError) as err:
            _LOGGER.warning(
                "Proactive credential refresh failed, will retry later: %s",
                redact_urls_in_text(str(err)),
            )
            return

        self._reconnect_immediately = True
        await self._close_socket(quiet=True)

    async def _keep_alive(self, keepalive: int = KEEPALIVE_TIMEOUT) -> None:
        """Send periodic pings to keep the connection alive."""
        refresh_buffer = max(self._token_refresh_buffer, float(keepalive))
        while self.available:
            await asyncio.sleep(keepalive)
            if self.available:
                if self._proactive_token_refresh and self.is_token_expiring_soon(
                    buffer_seconds=refresh_buffer
                ):
                    await self._proactive_refresh_and_rotate()
                    return
                _LOGGER.debug("Sending keepalive ping")
                await self._send_ping()

    async def _refresh_appliances(self, frequency: int = LIST_APPLIANCES_FREQUENCY) -> None:
        """Refresh the appliances list to detect changes over time."""
        while self.available:
            await asyncio.sleep(frequency)
            if self.available:
                _LOGGER.debug("Refreshing appliance list/state")
                await self._get_appliance_list()

    async def _subscribe_all(self) -> None:
        """Subscribe to all appliances."""
        msg_dict = {"kind": "websocket#subscribe", "action": "subscribe", "resources": ["/appliance/*/erd/*"]}
        await self._send_dict(msg_dict)   

    async def _subscribe_appliances(self, appliances: list[GeAppliance]) -> None:
        """Subscribe to a list of appliances."""
        msg_dict = {
            "kind": "websocket#subscribe",
            "action": "subscribe",
            "resources": [f"/appliance/{appliance.mac_addr}/erd/*" for appliance in appliances]
        }
        await self._send_dict(msg_dict)

    async def _get_appliance_list(self) -> None:
        """Request the list of appliances on this account."""
        await self._send_api_request("GET", "/v1/appliance", LIST_APPLIANCES)

    async def _send_ping(self) -> None:
        """Send a ping."""
        msg_dict = {
            "kind": "websocket#ping",
            "id": "keepalive-ping",
            "action": "ping",
        }
        await self._send_dict(msg_dict)

    async def _add_appliance(self, mac_addr: str, set_online: bool = True) -> None:
        """Add an appliance to the registry and request an update."""
        mac_addr = mac_addr.upper()
        if mac_addr in self.appliances:
            raise GeDuplicateApplianceError(f'Trying to add duplicate appliance {mac_addr}')
        new_appliance = GeAppliance(mac_addr, self)
        if set_online:
            new_appliance.set_available()

        _LOGGER.debug("Adding appliance %s", redact_identifier(mac_addr))
        self.appliances[mac_addr] = new_appliance
        await self.async_event(EVENT_ADD_APPLIANCE, new_appliance)
        await self.async_request_update(new_appliance)
        await self.async_request_features(new_appliance)
