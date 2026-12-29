## Why

远程 AI 客户端需要通过 MCP 按现有 API 令牌查询进京证，而不改变 REST 行为或扩大写权限。

## What Changes

- 在 REST 同进程、同端口提供 Streamable HTTP MCP（路径 `/mcp`），默认关闭。
- 提供只读工具 `get_latest_permit` 与 `list_allowed_plates`，权限与 `GET /permit` 一致。
- 升级并固定 `fastapi[mcp]==0.170.1`；Host 白名单来自配置。

## Capabilities

### New Capabilities

- `mcp-query`: MCP 鉴权、工具清单与进京证只读查询。

### Modified Capabilities

（无）

## Impact

- 代码：`rest_api.py`、`jjz_alert/rest_api/`、`jjz_alert/service/jjz/permit_lookup.py`、配置解析与模板。
- 测试：`tests/unit/app/test_mcp_api.py`，现有 `test_permit_api.py` 回归。
- 依赖：`requirements.txt`、`requirements-prod.txt`。