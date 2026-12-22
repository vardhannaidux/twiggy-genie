"""Calls the Commerce API as the current user."""

import json
from collections.abc import Mapping
from typing import Any

import httpx2
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel


class CommerceClient:
    def __init__(self, http: httpx2.AsyncClient) -> None:
        self._http = http

    async def call[ResponseT: BaseModel](
        self,
        response_type: type[ResponseT],
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        body: Mapping[str, Any] | None = None,
    ) -> ResponseT:
        """Make one request. Refusals become tool errors the model can read and act on."""
        token = get_access_token()
        if token is None:
            raise RuntimeError("Tools must run behind the bearer token check")
        try:
            response = await self._http.request(
                method,
                path,
                params={k: v for k, v in (params or {}).items() if v is not None},
                json=body,
                headers=_bearer(token.token),
            )
        except httpx2.TransportError as error:
            # The request may have reached the API, so do not suggest a blind retry.
            raise ToolError(
                "SERVICE_UNAVAILABLE: The ordering service did not respond. "
                "Check view_cart or track_order before trying again."
            ) from error
        if response.is_success:
            return response_type.model_validate_json(response.content)
        raise ToolError(_explain(response))

    async def knows(self, token: str) -> bool:
        response = await self._http.get("/api/me", headers=_bearer(token))
        if response.status_code == 401:
            return False
        # Any other failure is our problem. Do not tell the user their token is bad.
        response.raise_for_status()
        return True


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _explain(response: httpx2.Response) -> str:
    """Turn the API's error body into "CODE: message {details}"."""
    try:
        error = response.json()["error"]
        text = f"{error['code']}: {error['message']}"
    except (ValueError, KeyError, TypeError):
        return f"SERVICE_ERROR: The ordering service failed with status {response.status_code}."
    return f"{text} {json.dumps(error['details'])}" if error.get("details") else text


class CommerceTokenVerifier(TokenVerifier):
    """The Commerce API issues the tokens, so it alone decides which are valid."""

    def __init__(self, commerce: CommerceClient) -> None:
        self._commerce = commerce

    async def verify_token(self, token: str) -> AccessToken | None:
        if not await self._commerce.knows(token):
            return None
        return AccessToken(token=token, client_id="twiggy-user", scopes=[])
