"""REST / MCP 共用的 API 令牌解析与匹配。"""

import logging
from typing import List, Optional

from jjz_alert.config.api_tokens import match_api_token
from jjz_alert.config.config import config_manager
from jjz_alert.config.config_models import ApiTokenConfig


def parse_bearer_token(authorization: Optional[str]) -> str:
    if not authorization:
        return ""
    scheme, _, credential = authorization.partition(" ")
    if scheme.lower() != "bearer" or not credential:
        return ""
    return credential.strip()


def unauthorized_detail(presented: str) -> str:
    if not presented:
        return "缺少访问令牌"
    return "访问令牌无效"


def load_api_token_entries() -> List[ApiTokenConfig]:
    try:
        app_config = config_manager.load_config()
        configured = app_config.global_config.remind.api.tokens
    except Exception as exc:
        logging.error("读取查询令牌配置失败: %s", type(exc).__name__)
        configured = []
    return [item for item in configured or [] if isinstance(item, ApiTokenConfig)]


def match_request_api_token(authorization: Optional[str]) -> Optional[ApiTokenConfig]:
    presented = parse_bearer_token(authorization)
    tokens = load_api_token_entries()
    return match_api_token(presented, tokens)
