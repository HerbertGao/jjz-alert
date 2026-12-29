# MCP Streamable HTTP 设计摘要

实现采用 FastAPI `app.mcp()`，外层 HTTP 中间件复用 `match_api_token`（401 正文与 REST 一致）；业务查询抽取为 `lookup_permit_for_token`。Host/Origin 白名单在调用 `app.mcp()` 前写入 `FASTMCP_HTTP_ALLOWED_*` 环境变量。详见仓库 PR 与已确认的独立设计文档。