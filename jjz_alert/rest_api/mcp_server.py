"""FastAPI app.mcp()：进京证只读 MCP 工具（Streamable HTTP /mcp）。"""

from __future__ import annotations

import json
import logging
import os
from contextvars import ContextVar
from typing import TYPE_CHECKING, List, Optional

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from jjz_alert.base.plate_utils import normalize_plate_number
from jjz_alert.config.config_models import ApiTokenConfig, McpConfig
from jjz_alert.rest_api.api_auth import (
    match_request_api_token,
    unauthorized_detail,
)
from jjz_alert.service.jjz.permit_lookup import (
    PermitLookupFailure,
    lookup_permit_for_token,
)

if TYPE_CHECKING:
    from fastapi import FastAPI
    from fastmcp import FastMCP

_mcp_server: Optional["FastMCP"] = None
_current_token: ContextVar[Optional[ApiTokenConfig]] = ContextVar(
    "mcp_current_api_token", default=None
)


class PermitToolResult(BaseModel):
    """与 GET /permit 成功响应字段一致。"""

    plate: str
    type: Optional[str] = None
    type_name: Optional[str] = None
    status: str
    status_name: str
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    days_remaining: Optional[int] = None
    remaining_count: Optional[int] = None
    reject_reason: Optional[str] = None
    traffic_limited_today: Optional[bool] = None


class AllowedPlatesResult(BaseModel):
    plates: List[str] = Field(default_factory=list)


def is_mcp_registered() -> bool:
    return _mcp_server is not None


def get_mcp_config() -> McpConfig:
    from jjz_alert.config.config import config_manager

    try:
        app_config = config_manager.load_config()
        return app_config.global_config.remind.api.mcp
    except Exception:
        return McpConfig()


def is_mcp_enabled() -> bool:
    return bool(get_mcp_config().enable)


def apply_fastmcp_environment(mcp_config: McpConfig) -> None:
    """写入 Host / Origin 白名单，并刷新 FastMCP settings（避免先 import fastmcp 后改 env 不生效）。"""
    os.environ["FASTMCP_HTTP_ALLOWED_HOSTS"] = json.dumps(
        list(mcp_config.allowed_hosts or [])
    )
    os.environ["FASTMCP_HTTP_ALLOWED_ORIGINS"] = json.dumps(
        list(mcp_config.allowed_origins or [])
    )
    try:
        import fastmcp
        from fastmcp.settings import Settings

        fastmcp.settings = Settings()
    except ImportError:
        pass


def register_mcp(app: "FastAPI", *, api_enabled_checker) -> Optional["FastMCP"]:
    """在配置启用 MCP 时注册 /mcp 与工具（幂等）。"""
    global _mcp_server
    if _mcp_server is not None:
        return _mcp_server
    if not is_mcp_enabled():
        return None

    mcp_config = get_mcp_config()
    apply_fastmcp_environment(mcp_config)

    mcp = app.mcp()
    _register_tools(mcp, api_enabled_checker)
    _mcp_server = mcp
    logging.info("MCP 已启用：Streamable HTTP 路径 /mcp")
    return mcp


def _register_tools(mcp: "FastMCP", api_enabled_checker) -> None:
    from fastmcp.exceptions import ToolError

    @mcp.tool
    async def get_latest_permit(plate: str) -> PermitToolResult:
        """查询指定车牌最新一条进京证（与 GET /permit 相同）。"""
        matched = _current_token.get()
        if matched is None:
            raise ToolError("访问令牌无效")
        try:
            payload = await lookup_permit_for_token(
                matched,
                plate,
                api_enabled=api_enabled_checker(),
            )
        except PermitLookupFailure as exc:
            raise ToolError(exc.detail) from exc
        return PermitToolResult.model_validate(payload)

    @mcp.tool
    async def list_allowed_plates() -> AllowedPlatesResult:
        """返回当前 API 令牌允许查询的车牌列表（规范化后）。"""
        matched = _current_token.get()
        if matched is None:
            raise ToolError("访问令牌无效")
        if not api_enabled_checker():
            raise ToolError("REST API 已关闭，请在配置中启用后再试")
        plates = []
        seen = set()
        for raw in matched.plates or []:
            normalized = normalize_plate_number(raw)
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            plates.append(normalized)
        return AllowedPlatesResult(plates=plates)


async def mcp_bearer_auth_middleware(request: Request, call_next):
    """对 /mcp 要求与 GET /permit 相同的 Bearer 令牌；401 响应正文与 REST 一致。"""
    if not request.url.path.startswith("/mcp") or not is_mcp_registered():
        return await call_next(request)

    from jjz_alert.rest_api.api_auth import parse_bearer_token

    presented = parse_bearer_token(request.headers.get("authorization"))
    matched = match_request_api_token(request.headers.get("authorization"))
    if matched is None:
        logging.warning("进京证 MCP 被拒绝：缺少或无效的访问令牌")
        return JSONResponse(
            status_code=401,
            content={"detail": unauthorized_detail(presented)},
        )

    token = _current_token.set(matched)
    try:
        return await call_next(request)
    finally:
        _current_token.reset(token)
