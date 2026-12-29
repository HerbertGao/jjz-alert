"""
配置数据模型定义
"""

from dataclasses import dataclass, field
from typing import List, Optional, Union


@dataclass
class RedisConfig:
    """Redis配置"""

    host: str = "localhost"
    port: int = 6379
    db: int = 0
    password: Optional[str] = None
    connection_pool_size: int = 10


@dataclass
class CacheConfig:
    """缓存策略配置"""

    push_history_ttl: int = 2592000  # 推送历史缓存30天


@dataclass
class ApiTokenConfig:
    """对外查询令牌，以及该令牌允许查询的车牌。"""

    token: str
    plates: List[str] = field(default_factory=list)


@dataclass
class McpConfig:
    """MCP Streamable HTTP 配置（与 REST 同进程、同端口）。"""

    enable: bool = False
    allowed_hosts: List[str] = field(
        default_factory=lambda: [
            "localhost:8000",
            "127.0.0.1:8000",
            "[::1]:8000",
        ]
    )
    allowed_origins: List[str] = field(default_factory=list)


@dataclass
class APIConfig:
    """API服务配置"""

    enable: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    # 每个令牌只能查询自己的车牌。为空时查询接口拒绝全部请求。
    tokens: List["ApiTokenConfig"] = field(default_factory=list)
    mcp: McpConfig = field(default_factory=McpConfig)


@dataclass
class RemindConfig:
    """定时提醒配置"""

    enable: bool = True
    times: List[str] = field(default_factory=lambda: ["08:00", "12:00", "18:00"])
    api: "APIConfig" = field(default_factory=APIConfig)


@dataclass
class LogConfig:
    """日志配置"""

    level: str = "INFO"


@dataclass
class AdminConfig:
    """管理员配置"""

    notifications: List["NotificationConfig"] = field(default_factory=list)


@dataclass
class HomeAssistantConfig:
    """Home Assistant配置"""

    enabled: bool = False
    # 二选一：使用 REST API 同步或 MQTT Discovery 推送
    # 可选值: 'rest' 或 'mqtt'（默认 rest 保持向后兼容）
    integration_mode: str = "rest"

    # ========== REST 模式 ==========
    rest_url: str = "http://homeassistant.local:8123"
    rest_token: str = ""

    # 设备信息
    rest_entity_prefix: str = "jjz_alert"
    rest_device_manufacturer: str = "进京证提醒"  # 设备制造商
    rest_device_model: str = "jjz_alert"  # 设备型号

    # 错误处理
    rest_retry_count: int = 3  # 同步失败重试次数
    rest_timeout: int = 30  # 请求超时(秒)

    # ========== MQTT 模式 ==========
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: Optional[str] = None
    mqtt_password: Optional[str] = None

    mqtt_client_id: str = "jjz_alert"
    mqtt_discovery_prefix: str = "homeassistant"
    mqtt_base_topic: str = "jjz_alert"
    mqtt_qos: int = 1


@dataclass
class MessageTemplateConfig:
    """消息模板配置"""

    valid_status: Optional[str] = None
    expired_status: Optional[str] = None
    pending_status: Optional[str] = None
    approved_pending_status: Optional[str] = None
    error_status: Optional[str] = None
    traffic_reminder_prefix: Optional[str] = None
    sycs_part: Optional[str] = None
    renew_success: Optional[str] = None
    renew_failure: Optional[str] = None
    renew_token_expired: Optional[str] = None


@dataclass
class GlobalAutoRenewConfig:
    """全局自动续办配置"""

    min_delay_seconds: int = 30
    max_delay_seconds: int = 180


@dataclass
class GlobalConfig:
    """全局配置"""

    log: LogConfig = field(default_factory=LogConfig)
    admin: AdminConfig = field(default_factory=AdminConfig)
    remind: RemindConfig = field(default_factory=RemindConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)
    homeassistant: HomeAssistantConfig = field(default_factory=HomeAssistantConfig)
    message_templates: MessageTemplateConfig = field(
        default_factory=MessageTemplateConfig
    )
    auto_renew: GlobalAutoRenewConfig = field(default_factory=GlobalAutoRenewConfig)


@dataclass
class JJZConfig:
    """进京证配置"""

    token: str
    url: str


@dataclass
class JJZAccount:
    """进京证账户配置"""

    name: str
    jjz: JJZConfig


@dataclass
class AppriseUrlConfig:
    """Apprise URL 配置（支持合并选项）"""

    url: str
    batch_key: Optional[str] = None  # 非空时表示支持合并，相同 key 的消息合并


@dataclass
class NotificationConfig:
    """推送通知配置"""

    type: str  # "apprise"
    # 支持两种格式：纯字符串 URL 或 AppriseUrlConfig 对象
    urls: List[Union[str, AppriseUrlConfig]] = field(default_factory=list)
    server: Optional[str] = None


@dataclass
class AutoRenewDestinationConfig:
    """续办目的地配置"""

    area: str = ""
    area_code: str = ""
    address: str = ""
    lng: str = ""
    lat: str = ""


@dataclass
class AutoRenewAccommodationConfig:
    """续办住宿配置"""

    enabled: bool = False
    address: str = ""
    lng: str = ""
    lat: str = ""


@dataclass
class AutoRenewApplyLocationConfig:
    """续办申请地坐标配置"""

    lng: str = "116.4"
    lat: str = "39.9"


@dataclass
class AutoRenewConfig:
    """车牌级自动续办配置"""

    enabled: bool = False
    purpose: str = ""
    purpose_name: str = ""
    destination: AutoRenewDestinationConfig = field(
        default_factory=AutoRenewDestinationConfig
    )
    accommodation: AutoRenewAccommodationConfig = field(
        default_factory=AutoRenewAccommodationConfig
    )
    apply_location: AutoRenewApplyLocationConfig = field(
        default_factory=AutoRenewApplyLocationConfig
    )


@dataclass
class PlateConfig:
    """车牌配置"""

    plate: str
    display_name: Optional[str] = None
    icon: Optional[str] = None
    notifications: List[NotificationConfig] = field(default_factory=list)
    auto_renew: Optional[AutoRenewConfig] = None


@dataclass
class AppConfig:
    """应用完整配置"""

    global_config: GlobalConfig = field(default_factory=GlobalConfig)
    jjz_accounts: List[JJZAccount] = field(default_factory=list)
    plates: List[PlateConfig] = field(default_factory=list)
