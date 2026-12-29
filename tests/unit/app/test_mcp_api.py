"""MCP Streamable HTTP：鉴权、工具与 Host 白名单。"""

import json
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import rest_api
from jjz_alert.config.config_models import ApiTokenConfig, AppConfig, McpConfig
from jjz_alert.rest_api import mcp_server
from jjz_alert.service.jjz.jjz_service import jjz_service
from jjz_alert.service.jjz.jjz_status import JJZStatus
from tests.unit.app.test_permit_api import (
    OTHER_PLATE,
    OTHER_TOKEN,
    PLATE,
    TOKEN,
    _config_with_tokens,
    _mock_lookup,
    _status,
    _use_config,
    traffic_lookup,
)

MCP_ACCEPT = "application/json, text/event-stream"
TEST_ALLOWED_HOSTS = [
    "testserver",
    "localhost:8000",
    "127.0.0.1:8000",
    "[::1]:8000",
]


def _config_with_mcp(tokens, *, enable: bool = True) -> AppConfig:
    config = _config_with_tokens(tokens)
    config.global_config.remind.api.mcp = McpConfig(
        enable=enable,
        allowed_hosts=list(TEST_ALLOWED_HOSTS),
        allowed_origins=[],
    )
    return config


def _sse_data(response_text: str) -> dict:
    for line in response_text.splitlines():
        if line.startswith("data: "):
            return json.loads(line[6:])
    raise AssertionError(f"未找到 SSE data 行: {response_text!r}")


def _mcp_headers(token: str = TOKEN, host: str = "testserver", **extra) -> dict:
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": MCP_ACCEPT,
        "Content-Type": "application/json",
        "Host": host,
    }
    headers.update(extra)
    return headers


def _mcp_post(client: TestClient, body: dict, **headers) -> dict:
    response = client.post("/mcp", json=body, headers=_mcp_headers(**headers))
    assert response.status_code == 200, response.text
    return _sse_data(response.text)


def _mcp_session(client: TestClient, token: str = TOKEN, **headers) -> None:
    _mcp_post(
        client,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "unit-test", "version": "1"},
            },
        },
        token=token,
        **headers,
    )
    client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}},
        headers=_mcp_headers(token=token, **headers),
    )


@pytest.fixture
def client():
    with TestClient(rest_api.app) as test_client:
        yield test_client


@pytest.mark.unit
class TestMcpDisabled:
    def test_mcp_route_missing_when_not_registered(self, client, monkeypatch):
        _use_config(
            monkeypatch,
            [ApiTokenConfig(token=TOKEN, plates=[PLATE])],
        )
        assert mcp_server._mcp_server is None
        response = client.get("/mcp")
        assert response.status_code == 404


@pytest.mark.unit
class TestMcpEnabled:
    @classmethod
    @pytest.fixture(scope="class", autouse=True)
    def _register_mcp_once(cls):
        if mcp_server._mcp_server is not None:
            yield
            return
        original_load = rest_api.config_manager.load_config
        config = _config_with_mcp(
            [ApiTokenConfig(token=TOKEN, plates=[PLATE, OTHER_PLATE])]
        )
        rest_api.config_manager.load_config = (
            lambda force_reload=False: config  # type: ignore[method-assign]
        )
        try:
            mcp_server.register_mcp(
                rest_api.app, api_enabled_checker=rest_api.is_api_enabled
            )
            yield
        finally:
            rest_api.config_manager.load_config = original_load

    @pytest.fixture(autouse=True)
    def _patch_config(self, monkeypatch):
        _use_config(
            monkeypatch,
            [ApiTokenConfig(token=TOKEN, plates=[PLATE, OTHER_PLATE])],
        )

    def test_unauthorized_matches_rest(self, client):
        for headers in ({}, {"Authorization": "Bearer wrong-token"}):
            response = client.post(
                "/mcp",
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "t", "version": "1"},
                    },
                },
                headers={
                    "Accept": MCP_ACCEPT,
                    "Content-Type": "application/json",
                    "Host": "testserver",
                    **headers,
                },
            )
            assert response.status_code == 401
            assert response.json() == {
                "detail": (
                    "缺少访问令牌" if "Authorization" not in headers else "访问令牌无效"
                )
            }
            assert "www-authenticate" not in {
                k.lower() for k in response.headers.keys()
            }

    def test_tools_list_only_expected_tools(self, client):
        _mcp_session(client)
        payload = _mcp_post(
            client, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
        )
        names = sorted(tool["name"] for tool in payload["result"]["tools"])
        assert names == ["get_latest_permit", "list_allowed_plates"]

    def test_get_latest_permit_matches_rest(self, client, monkeypatch, traffic_lookup):
        _mock_lookup(monkeypatch, _status(sycs="6", reject_reason=""))
        traffic_lookup.return_value = None

        rest_response = client.get(
            "/permit",
            params={"plate": PLATE},
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        assert rest_response.status_code == 200

        _mcp_session(client)
        payload = _mcp_post(
            client,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "get_latest_permit",
                    "arguments": {"plate": PLATE},
                },
            },
        )
        structured = payload["result"]["structuredContent"]
        assert structured == rest_response.json()

    def test_out_of_scope_plate_does_not_query_upstream(self, client, monkeypatch):
        lookup = _mock_lookup(monkeypatch, _status())
        out_of_scope_plate = "京C00000"
        _mcp_session(client)
        payload = _mcp_post(
            client,
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "get_latest_permit",
                    "arguments": {"plate": out_of_scope_plate},
                },
            },
            token=TOKEN,
        )
        assert payload["result"]["isError"] is True
        assert payload["result"]["content"][0]["text"] == "无权查询该车牌"
        lookup.assert_not_called()

    def test_list_allowed_plates_for_token(self, client, monkeypatch):
        config = _config_with_mcp(
            [
                ApiTokenConfig(token=TOKEN, plates=[PLATE]),
                ApiTokenConfig(token=OTHER_TOKEN, plates=[OTHER_PLATE]),
            ]
        )
        monkeypatch.setattr(
            rest_api.config_manager, "load_config", lambda force_reload=False: config
        )
        _mcp_session(client, token=OTHER_TOKEN)
        payload = _mcp_post(
            client,
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "list_allowed_plates", "arguments": {}},
            },
            token=OTHER_TOKEN,
        )
        structured = payload["result"]["structuredContent"]
        assert structured["plates"] == [OTHER_PLATE]

    def test_rejects_host_not_on_whitelist(self, client):
        response = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "t", "version": "1"},
                },
            },
            headers=_mcp_headers(host="evil.example:8000"),
        )
        assert response.status_code == 421
