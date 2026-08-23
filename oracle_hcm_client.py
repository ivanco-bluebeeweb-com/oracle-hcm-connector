"""Safe async client for Oracle Fusion Cloud HCM REST resources."""
from __future__ import annotations

import base64
from typing import Any
from urllib.parse import urlparse

import httpx

_RESOURCE_ROOT = "/hcmRestApi/resources/latest"


class OracleHCMAPIError(RuntimeError):
    """A normalized Oracle response error safe for action results."""


def normalize_base_url(value: str) -> str:
    raw = value.strip().rstrip("/")
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.netloc:
        raise OracleHCMAPIError("Oracle Fusion HCM URL must use HTTPS and include a tenant host.")
    marker = "/hcmRestApi/resources/"
    if marker in parsed.path:
        root = raw.split(marker, 1)[0] + _RESOURCE_ROOT
    else:
        root = f"{parsed.scheme}://{parsed.netloc}{_RESOURCE_ROOT}"
    return root.rstrip("/")


def _headers(connection: dict[str, Any], effective_date: str = "") -> dict[str, str]:
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if connection.get("auth_mode") == "bearer":
        token = str(connection.get("bearer_token") or "")
        if not token:
            raise OracleHCMAPIError("No bearer token is stored for this Oracle HCM connection.")
        headers["Authorization"] = f"Bearer {token}"
    else:
        username = str(connection.get("username") or "")
        password = str(connection.get("password") or "")
        if not username or not password:
            raise OracleHCMAPIError("No Basic-auth credentials are stored for this Oracle HCM connection.")
        encoded = base64.b64encode(f"{username}:{password}".encode()).decode()
        headers["Authorization"] = f"Basic {encoded}"
    if effective_date:
        headers["Effective-Of"] = f"RangeMode=CORRECTION;RangeStartDate={effective_date}"
    return headers


def _message(response: httpx.Response) -> str:
    try:
        body = response.json()
        if isinstance(body, dict):
            return str(body.get("title") or body.get("detail") or body.get("message") or body.get("error") or response.text)
    except ValueError:
        pass
    return response.text or f"Oracle HCM returned HTTP {response.status_code}."


async def request(connection: dict[str, Any], method: str, path: str, *, params: dict[str, Any] | None = None, body: dict[str, Any] | None = None, effective_date: str = "") -> Any:
    if path.startswith("/") or "://" in path or ".." in path:
        raise OracleHCMAPIError("Invalid Oracle HCM resource path.")
    base_url = normalize_base_url(str(connection.get("base_url") or ""))
    url = f"{base_url}/{path}"
    query = {key: value for key, value in (params or {}).items() if value not in (None, "", False)}
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(method, url, params=query, json=body, headers=_headers(connection, effective_date))
    except httpx.HTTPError as exc:
        raise OracleHCMAPIError(f"Could not reach this Oracle Fusion HCM tenant: {exc}") from exc
    if response.status_code == 401:
        raise OracleHCMAPIError("Oracle HCM rejected the stored credentials or token.")
    if response.status_code == 403:
        raise OracleHCMAPIError("The connected Oracle HCM role does not have permission for this resource.")
    if response.status_code == 404:
        raise OracleHCMAPIError("This HCM resource is unavailable in this tenant, release, or role.")
    if response.status_code == 429:
        raise OracleHCMAPIError("Oracle HCM rate-limited this request. Retry shortly.")
    if response.status_code >= 400:
        raise OracleHCMAPIError(f"Oracle HCM API error ({response.status_code}): {_message(response)}")
    if response.status_code == 204 or not response.content:
        return {}
    try:
        return response.json()
    except ValueError as exc:
        raise OracleHCMAPIError("Oracle HCM returned a non-JSON response.") from exc


async def get(connection: dict[str, Any], path: str, **kwargs: Any) -> Any:
    return await request(connection, "GET", path, **kwargs)


async def post(connection: dict[str, Any], path: str, **kwargs: Any) -> Any:
    return await request(connection, "POST", path, **kwargs)


async def patch(connection: dict[str, Any], path: str, **kwargs: Any) -> Any:
    return await request(connection, "PATCH", path, **kwargs)


def rows(payload: Any) -> tuple[list[dict[str, Any]], int, bool]:
    if isinstance(payload, list):
        items = [item for item in payload if isinstance(item, dict)]
        return items, len(items), False
    if not isinstance(payload, dict):
        return [], 0, False
    values = payload.get("items", payload.get("data", []))
    items = [item for item in values if isinstance(item, dict)] if isinstance(values, list) else []
    return items, int(payload.get("count", len(items)) or 0), bool(payload.get("hasMore", False))
