import os
import logging
from typing import Callable

import httpx
from mcp.client.streamable_http import streamablehttp_client
from strands.tools.mcp.mcp_client import MCPClient

logger = logging.getLogger(__name__)


def _mcp_url(base_url: str) -> str:
    # The injected URL is the gateway's base URL; its MCP endpoint is at /mcp.
    return base_url.rstrip("/") + "/mcp"


def get_gateway_mcp_client() -> MCPClient | None:
    """Returns an MCP Client for AgentCore Gateway, if configured"""
    url = os.environ.get("AGENTCORE_GATEWAY_MY_GATEWAY_URL")
    if not url:
        logger.warning("Gateway URL not set — gateway tools unavailable")
        return None
    return MCPClient(lambda: streamablehttp_client(_mcp_url(url)))


class _BearerAuth(httpx.Auth):
    """Attaches the caller's current JWT to every request.

    The token is read per request rather than captured once, so a long-lived
    MCP session keeps working after the caller refreshes an expired token.
    """

    def __init__(self, get_token: Callable[[], str | None]):
        self._get_token = get_token

    def auth_flow(self, request):
        token = self._get_token()
        if token:
            request.headers["Authorization"] = f"Bearer {token}"
        yield request


def get_secure_gateway_mcp_client(get_token: Callable[[], str | None]) -> MCPClient | None:
    """Returns an MCP Client for the JWT-protected gateway, if configured.

    The gateway authorizes the end user's own Cognito token, so this client must
    be created per user — never shared across users.
    """
    url = os.environ.get("AGENTCORE_GATEWAY_MY_GATEWAY_SECURE_URL")
    if not url:
        logger.warning("Secure gateway URL not set — refund tools unavailable")
        return None
    return MCPClient(
        lambda: streamablehttp_client(_mcp_url(url), auth=_BearerAuth(get_token))
    )
