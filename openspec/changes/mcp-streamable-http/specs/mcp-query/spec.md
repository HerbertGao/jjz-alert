# MCP 进京证只读查询

## ADDED Requirements

### Requirement: MCP 默认关闭

系统 MUST 读取 `global.remind.api.mcp.enable`；为 `false` 时 MUST NOT 注册 `/mcp` 路由。

#### Scenario: 开关关闭

- **WHEN** `mcp.enable` 为 false
- **THEN** 对 `/mcp` 的请求 MUST 返回 404

### Requirement: Bearer 鉴权与 REST 一致

对 `/mcp` 的每个 HTTP 请求 MUST 携带有效 `Authorization: Bearer` 令牌；无效时 MUST 返回 401 且 JSON `detail` 与 `GET /permit` 相同，且 MUST NOT 附带 `WWW-Authenticate`。

#### Scenario: 无令牌

- **WHEN** 请求未带 Authorization
- **THEN** 响应为 401，`detail` 为「缺少访问令牌」

### Requirement: 工具范围

启用 MCP 时 MUST 仅暴露 `get_latest_permit(plate)` 与 `list_allowed_plates()`；`get_latest_permit` 成功字段 MUST 与 `GET /permit` 相同；车牌越权 MUST 返回「无权查询该车牌」且不请求上游。

#### Scenario: 越权车牌

- **WHEN** 令牌未绑定该车牌
- **THEN** 工具返回错误且上游查询未执行