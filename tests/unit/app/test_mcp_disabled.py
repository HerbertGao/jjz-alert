"""MCP 关闭且未注册时，/mcp 不存在。"""

import pytest
from fastapi.testclient import TestClient

import rest_api
from jjz_alert.config.config_models import ApiTokenConfig
from jjz_alert.rest_api import mcp_server
from tests.unit.app.test_permit_api import PLATE, TOKEN, _use_config


@pytest.fixture
def client():
    with TestClient(rest_api.app) as test_client:
        yield test_client


@pytest.mark.unit
def test_mcp_route_missing_when_not_registered(client, monkeypatch):
    if mcp_server.is_mcp_registered():
        pytest.skip("进程内已注册 MCP，本用例仅覆盖未注册场景")
    _use_config(monkeypatch, [ApiTokenConfig(token=TOKEN, plates=[PLATE])])
    assert not mcp_server.is_mcp_enabled()
    response = client.get("/mcp")
    assert response.status_code == 404
