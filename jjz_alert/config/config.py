"""
JJZ-Alert 配置管理模块

支持结构化配置及环境变量覆盖
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Union

import yaml

from jjz_alert.base.plate_utils import normalize_plate_number
from jjz_alert.config.config_models import (
    RedisConfig,
    CacheConfig,
    APIConfig,
    ApiTokenConfig,
    McpConfig,
    RemindConfig,
    LogConfig,
    AdminConfig,
    HomeAssistantConfig,
    MessageTemplateConfig,
    GlobalAutoRenewConfig,
    GlobalConfig,
    JJZConfig,
    JJZAccount,
    AppriseUrlConfig,
    NotificationConfig,
    AutoRenewDestinationConfig,
    AutoRenewAccommodationConfig,
    AutoRenewApplyLocationConfig,
    AutoRenewConfig,
    PlateConfig,
    AppConfig,
)

# 导出所有配置模型
__all__ = [
    "RedisConfig",
    "CacheConfig",
    "APIConfig",
    "ApiTokenConfig",
    "RemindConfig",
    "LogConfig",
    "AdminConfig",
    "HomeAssistantConfig",
    "MessageTemplateConfig",
    "GlobalConfig",
    "JJZConfig",
    "JJZAccount",
    "NotificationConfig",
    "PlateConfig",
    "AppConfig",
    "ConfigManager",
    "config_manager",
    "get_redis_config",
    "get_cache_config",
    "get_homeassistant_config",
    "get_plates",
    "get_jjz_accounts",
    "get_admin_notifications",
]


# =============================================================================
# 配置加载和解析
# =============================================================================


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_file: str = "config.yaml"):
        self.config_file = config_file
        self._config: Optional[AppConfig] = None
        self._raw_config: Optional[Dict] = None

    def load_config(self, force_reload: bool = False) -> AppConfig:
        """加载配置文件"""
        if self._config is None or force_reload:
            self._load_from_file()
        return self._config

    def reload_config(self) -> AppConfig:
        """强制重新加载配置文件"""
        return self.load_config(force_reload=True)

    def _load_from_file(self):
        """从文件加载配置"""
        try:
            if not Path(self.config_file).exists():
                logging.warning(f"配置文件 {self.config_file} 不存在，使用默认配置")
                self._config = AppConfig()
                return

            with open(self.config_file, "r", encoding="utf-8") as f:
                self._raw_config = yaml.safe_load(f) or {}

            self._config = self._parse_structured_config(self._raw_config)
            logging.info(f"成功加载配置文件: {self.config_file}")

        except Exception as e:
            logging.error(f"加载配置文件失败: {e}")
            self._config = AppConfig()

    def _parse_structured_config(self, raw_config: Dict) -> AppConfig:
        """解析配置格式"""
        config = AppConfig()

        # 解析全局配置
        if "global" in raw_config:
            global_data = raw_config["global"]

            # 定时提醒配置（含 API 配置）
            if "remind" in global_data:
                remind_data = global_data["remind"]
                # 基础 remind
                config.global_config.remind = RemindConfig(
                    enable=remind_data.get("enable", True),
                    times=remind_data.get("times", ["08:00", "12:00", "18:00"]),
                )
                # 嵌套的 API 配置（host/port/enable）
                if isinstance(remind_data.get("api"), dict):
                    api_data = remind_data.get("api", {})
                    existing_api = config.global_config.remind.api
                    mcp_data = api_data.get("mcp")
                    mcp_config = existing_api.mcp
                    if isinstance(mcp_data, dict):
                        allowed_hosts = mcp_data.get("allowed_hosts")
                        if allowed_hosts is None:
                            hosts = list(mcp_config.allowed_hosts)
                        elif isinstance(allowed_hosts, list):
                            hosts = [
                                str(item).strip()
                                for item in allowed_hosts
                                if str(item).strip()
                            ]
                        else:
                            logging.warning(
                                "global.remind.api.mcp.allowed_hosts 必须是列表，已忽略该字段"
                            )
                            hosts = list(mcp_config.allowed_hosts)
                        allowed_origins = mcp_data.get("allowed_origins")
                        if allowed_origins is None:
                            origins = list(mcp_config.allowed_origins)
                        elif isinstance(allowed_origins, list):
                            origins = [
                                str(item).strip()
                                for item in allowed_origins
                                if str(item).strip()
                            ]
                        else:
                            logging.warning(
                                "global.remind.api.mcp.allowed_origins 必须是列表，已忽略该字段"
                            )
                            origins = list(mcp_config.allowed_origins)
                        mcp_config = McpConfig(
                            enable=bool(mcp_data.get("enable", mcp_config.enable)),
                            allowed_hosts=hosts,
                            allowed_origins=origins,
                        )
                    config.global_config.remind.api = APIConfig(
                        enable=api_data.get("enable", existing_api.enable),
                        host=api_data.get("host", existing_api.host),
                        port=api_data.get("port", existing_api.port),
                        tokens=self._parse_api_tokens(api_data.get("tokens")),
                        mcp=mcp_config,
                    )

            # Redis配置
            if "redis" in global_data:
                redis_data = global_data["redis"]
                config.global_config.redis = RedisConfig(
                    host=redis_data.get("host", "localhost"),
                    port=redis_data.get("port", 6379),
                    db=redis_data.get("db", 0),
                    password=redis_data.get("password"),
                    connection_pool_size=redis_data.get("connection_pool_size", 10),
                )

            # 缓存配置
            if "cache" in global_data:
                cache_data = global_data["cache"]
                config.global_config.cache = CacheConfig(
                    push_history_ttl=cache_data.get("push_history_ttl", 2592000)
                )

            # Home Assistant配置
            if "homeassistant" in global_data:
                ha_data = global_data["homeassistant"]

                # 验证 Home Assistant 配置的完整性
                ha_enabled = ha_data.get("enabled", False)
                if ha_enabled:
                    integration_mode = ha_data.get("integration_mode", "rest")
                    validation_failed = False

                    # REST 模式必需字段验证
                    if integration_mode == "rest":
                        if "rest_url" not in ha_data:
                            logging.error(
                                "Home Assistant 配置错误: REST 模式已启用，但缺少 'rest_url' 字段。"
                                "请在配置文件的 global.homeassistant 中添加 'rest_url' 字段。"
                            )
                            validation_failed = True
                        if "rest_token" not in ha_data:
                            logging.error(
                                "Home Assistant 配置错误: REST 模式已启用，但缺少 'rest_token' 字段。"
                                "请在配置文件的 global.homeassistant 中添加 'rest_token' 字段。"
                            )
                            validation_failed = True

                    # MQTT 模式必需字段验证
                    elif integration_mode == "mqtt":
                        if "mqtt_host" not in ha_data:
                            logging.error(
                                "Home Assistant 配置错误: MQTT 模式已启用，但缺少 'mqtt_host' 字段。"
                                "请在配置文件的 global.homeassistant 中添加 'mqtt_host' 字段。"
                            )
                            validation_failed = True

                    # 如果验证失败，禁用 Home Assistant
                    if validation_failed:
                        logging.warning(
                            "由于配置验证失败，Home Assistant 集成已被禁用。"
                            "请修复配置错误后重新启动应用。"
                        )
                        ha_enabled = False

                config.global_config.homeassistant = HomeAssistantConfig(
                    enabled=ha_enabled,
                    integration_mode=ha_data.get("integration_mode", "rest"),
                    # ========== REST 模式 ==========
                    rest_url=ha_data.get("rest_url", "http://homeassistant.local:8123"),
                    rest_token=ha_data.get("rest_token", ""),
                    rest_entity_prefix=ha_data.get("rest_entity_prefix", "jjz_alert"),
                    rest_device_manufacturer=ha_data.get(
                        "rest_device_manufacturer", "进京证提醒"
                    ),
                    rest_device_model=ha_data.get("rest_device_model", "jjz_alert"),
                    rest_retry_count=ha_data.get("rest_retry_count", 3),
                    rest_timeout=ha_data.get("rest_timeout", 30),
                    # ========== MQTT 模式 ==========
                    mqtt_host=ha_data.get("mqtt_host", "localhost"),
                    mqtt_port=ha_data.get("mqtt_port", 1883),
                    mqtt_username=ha_data.get("mqtt_username"),
                    mqtt_password=ha_data.get("mqtt_password"),
                    mqtt_client_id=ha_data.get("mqtt_client_id", "jjz_alert"),
                    mqtt_discovery_prefix=ha_data.get(
                        "mqtt_discovery_prefix", "homeassistant"
                    ),
                    mqtt_base_topic=ha_data.get("mqtt_base_topic", "jjz_alert"),
                    mqtt_qos=ha_data.get("mqtt_qos", 1),
                )

            # 消息模板配置
            if "message_templates" in global_data:
                template_data = global_data["message_templates"]
                config.global_config.message_templates = MessageTemplateConfig(
                    valid_status=template_data.get("valid_status"),
                    expired_status=template_data.get("expired_status"),
                    pending_status=template_data.get("pending_status"),
                    approved_pending_status=template_data.get(
                        "approved_pending_status"
                    ),
                    error_status=template_data.get("error_status"),
                    traffic_reminder_prefix=template_data.get(
                        "traffic_reminder_prefix"
                    ),
                    sycs_part=template_data.get("sycs_part"),
                    renew_success=template_data.get("renew_success"),
                    renew_failure=template_data.get("renew_failure"),
                    renew_token_expired=template_data.get("renew_token_expired"),
                )

            # 自动续办全局配置
            if "auto_renew" in global_data:
                ar_data = global_data["auto_renew"]
                if "time_window_start" in ar_data or "time_window_end" in ar_data:
                    logging.warning(
                        "global.auto_renew.time_window_start / time_window_end 已废弃，"
                        "将被忽略；请改用 min_delay_seconds / max_delay_seconds"
                    )

                def _coerce_delay(key: str, default: int) -> int:
                    raw = ar_data.get(key, default)
                    try:
                        return int(raw)
                    except (TypeError, ValueError):
                        logging.warning(
                            f"global.auto_renew.{key} 无法解析为整数 (got {raw!r})，"
                            f"已退回默认值 {default}；如需自定义请在配置中给出非负整数"
                        )
                        return default

                config.global_config.auto_renew = GlobalAutoRenewConfig(
                    min_delay_seconds=_coerce_delay("min_delay_seconds", 30),
                    max_delay_seconds=_coerce_delay("max_delay_seconds", 180),
                )

            # 管理员配置
            if "admin" in global_data and "notifications" in global_data["admin"]:
                for notif_data in global_data["admin"]["notifications"]:
                    notification = self._parse_notification_config(notif_data)
                    config.global_config.admin.notifications.append(notification)

            # 日志配置
            if "log" in global_data:
                log_data = global_data["log"]
                config.global_config.log = LogConfig(
                    level=log_data.get("level", "INFO")
                )

        # 解析进京证账户
        if "jjz_accounts" in raw_config:
            for account_data in raw_config["jjz_accounts"]:
                if "jjz" in account_data:
                    jjz_data = account_data["jjz"]
                    jjz_config = JJZConfig(token=jjz_data["token"], url=jjz_data["url"])
                    account = JJZAccount(
                        name=account_data.get("name", "未知账户"), jjz=jjz_config
                    )
                    config.jjz_accounts.append(account)

        # 解析车牌配置
        if "plates" in raw_config:
            for plate_data in raw_config["plates"]:
                plate_config = PlateConfig(
                    plate=plate_data["plate"],
                    display_name=plate_data.get("display_name"),
                    icon=plate_data.get("icon"),  # 添加图标字段解析
                )

                # 解析推送配置
                if "notifications" in plate_data:
                    for notif_data in plate_data["notifications"]:
                        notification = self._parse_notification_config(notif_data)
                        plate_config.notifications.append(notification)

                # 解析自动续办配置
                if "auto_renew" in plate_data:
                    plate_config.auto_renew = self._parse_auto_renew_config(
                        plate_data["auto_renew"]
                    )

                config.plates.append(plate_config)

        # 应用环境变量覆盖
        self._apply_env_overrides(config)

        return config

    def _parse_api_tokens(self, raw_tokens) -> List[ApiTokenConfig]:
        """解析查询令牌。空令牌会被丢弃，重复令牌合并车牌范围。

        不记录令牌原文。
        """
        if raw_tokens is None:
            return []
        if not isinstance(raw_tokens, list):
            logging.warning("global.remind.api.tokens 必须是列表，已忽略该配置")
            return []

        plates_by_token: Dict[str, List[str]] = {}
        order: List[str] = []
        for item in raw_tokens:
            if not isinstance(item, dict):
                logging.warning("查询令牌配置项格式无效，已忽略")
                continue
            secret = item.get("token")
            if not isinstance(secret, str):
                logging.warning("查询令牌必须是字符串，已忽略")
                continue
            secret = secret.strip()
            if not secret:
                logging.warning("已忽略空的查询令牌")
                continue

            plates = self._parse_api_token_plates(item.get("plates"))
            if secret in plates_by_token:
                logging.warning("检测到重复的查询令牌，已合并其车牌范围")
                for plate in plates:
                    if plate not in plates_by_token[secret]:
                        plates_by_token[secret].append(plate)
                continue

            order.append(secret)
            plates_by_token[secret] = plates

        return [
            ApiTokenConfig(token=secret, plates=plates_by_token[secret])
            for secret in order
        ]

    def _parse_api_token_plates(self, raw_plates) -> List[str]:
        if raw_plates is None:
            return []
        if isinstance(raw_plates, str):
            raw_plates = [raw_plates]
        if not isinstance(raw_plates, list):
            logging.warning("查询令牌的 plates 必须是列表，已忽略无效项")
            return []

        plates: List[str] = []
        for item in raw_plates:
            if not isinstance(item, str):
                continue
            plate = normalize_plate_number(item)
            if plate and plate not in plates:
                plates.append(plate)
        return plates

    def _parse_auto_renew_config(self, ar_data: Dict) -> AutoRenewConfig:
        """解析车牌级自动续办配置"""
        dest_data = ar_data.get("destination") or {}
        accom_data = ar_data.get("accommodation") or {}
        loc_data = ar_data.get("apply_location") or {}

        # 防御 YAML 八进制解析：010 → 8, 03 → 3，需要零填充回原始格式
        raw_purpose = ar_data.get("purpose", "")
        purpose = str(raw_purpose).zfill(2) if raw_purpose != "" else ""
        raw_area_code = dest_data.get("area_code", "")
        area_code = str(raw_area_code).zfill(3) if raw_area_code != "" else ""

        return AutoRenewConfig(
            enabled=ar_data.get("enabled", False),
            purpose=purpose,
            purpose_name=ar_data.get("purpose_name", ""),
            destination=AutoRenewDestinationConfig(
                area=dest_data.get("area", ""),
                area_code=area_code,
                address=dest_data.get("address", ""),
                lng=str(dest_data.get("lng", "")),
                lat=str(dest_data.get("lat", "")),
            ),
            accommodation=AutoRenewAccommodationConfig(
                enabled=accom_data.get("enabled", False),
                address=accom_data.get("address", ""),
                lng=str(accom_data.get("lng", "")),
                lat=str(accom_data.get("lat", "")),
            ),
            apply_location=AutoRenewApplyLocationConfig(
                lng=str(loc_data.get("lng", "116.4")),
                lat=str(loc_data.get("lat", "39.9")),
            ),
        )

    def _parse_notification_config(self, notif_data: Dict) -> NotificationConfig:
        """解析推送配置"""
        notification = NotificationConfig(type=notif_data["type"])

        if notif_data["type"] == "apprise":
            # Apprise配置 - 支持两种格式：纯字符串或带 batch_key 的对象
            raw_urls = notif_data.get("urls", [])
            parsed_urls = []
            for url_item in raw_urls:
                parsed_url = self._parse_apprise_url(url_item)
                if parsed_url:
                    parsed_urls.append(parsed_url)
            notification.urls = parsed_urls

        return notification

    def _parse_apprise_url(self, url_item) -> Optional[Union[str, AppriseUrlConfig]]:
        """
        解析单个 Apprise URL 配置

        支持两种格式：
        1. 纯字符串: "barks://..."
        2. 对象格式: {"url": "barks://...", "batch_key": "family"}
        """
        if isinstance(url_item, str):
            # 纯字符串格式，保持向后兼容
            return url_item
        elif isinstance(url_item, dict):
            # 对象格式，转换为 AppriseUrlConfig
            url = url_item.get("url")
            if not url:
                logging.warning(f"Apprise URL 配置缺少 url 字段: {url_item}")
                return None
            batch_key = url_item.get("batch_key")
            return AppriseUrlConfig(url=url, batch_key=batch_key)
        else:
            logging.warning(f"无效的 Apprise URL 配置格式: {url_item}")
            return None

    def _apply_env_overrides(self, config: AppConfig):
        """应用环境变量覆盖"""
        # Redis配置覆盖
        if os.getenv("REDIS_HOST"):
            config.global_config.redis.host = os.getenv("REDIS_HOST")
        if os.getenv("REDIS_PORT"):
            config.global_config.redis.port = int(os.getenv("REDIS_PORT"))
        if os.getenv("REDIS_DB"):
            config.global_config.redis.db = int(os.getenv("REDIS_DB"))
        if os.getenv("REDIS_PASSWORD"):
            config.global_config.redis.password = os.getenv("REDIS_PASSWORD")

        # 日志级别覆盖
        if os.getenv("LOG_LEVEL"):
            config.global_config.log.level = os.getenv("LOG_LEVEL").upper()


# =============================================================================
# 全局配置管理器实例
# =============================================================================

# 全局配置管理器实例
config_manager = ConfigManager()


# =============================================================================
# 接口函数
# =============================================================================


def get_redis_config() -> RedisConfig:
    """获取Redis配置"""
    config = config_manager.load_config()
    return config.global_config.redis


def get_cache_config() -> CacheConfig:
    """获取缓存配置"""
    config = config_manager.load_config()
    return config.global_config.cache


def get_homeassistant_config() -> HomeAssistantConfig:
    """获取Home Assistant配置"""
    config = config_manager.load_config()
    return config.global_config.homeassistant


def get_plates() -> List[PlateConfig]:
    """获取车牌配置列表"""
    config = config_manager.load_config()
    return config.plates


def get_jjz_accounts() -> List[JJZAccount]:
    """获取进京证账户列表"""
    config = config_manager.load_config()
    return config.jjz_accounts


def get_admin_notifications() -> List[NotificationConfig]:
    """获取管理员推送配置"""
    config = config_manager.load_config()
    return config.global_config.admin.notifications
