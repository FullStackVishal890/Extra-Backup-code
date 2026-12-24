import json
import logging
import logging.handlers
import os
import re
from typing import Any, Dict, List, Optional

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    load_dotenv = None

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(PROJECT_DIR, "config.json")
ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::([^}]*))?\}")

_cached_config: Optional[Dict[str, Any]] = None


class ConfigError(Exception):
    """Raised when configuration loading or validation fails."""


def _load_dotenv_if_available() -> None:
    if load_dotenv is not None:
        env_path = os.path.join(PROJECT_DIR, ".env")
        if os.path.isfile(env_path):
            load_dotenv(env_path, override=False)


def get_config_path(config_path: Optional[str] = None) -> str:
    if config_path:
        return config_path
    return os.environ.get("LIGHTBRIDGE_CONFIG_PATH") or DEFAULT_CONFIG_PATH


def _resolve_env_placeholders(value: Any) -> Any:
    if isinstance(value, str):
        def _replace(match: re.Match) -> str:
            var_name = match.group(1)
            default_val = match.group(2)
            env_val = os.environ.get(var_name)
            if env_val is not None and env_val != "":
                return env_val
            if default_val is not None:
                return default_val
            return ""

        return ENV_PATTERN.sub(_replace, value)
    if isinstance(value, dict):
        return {k: _resolve_env_placeholders(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env_placeholders(item) for item in value]
    return value


def load_config(config_path: Optional[str] = None, reload: bool = False) -> Dict[str, Any]:
    """Load config.json, resolve ${ENV_VAR} placeholders, and cache the result."""
    global _cached_config
    if _cached_config is not None and not reload and config_path is None:
        return _cached_config

    _load_dotenv_if_available()
    path = get_config_path(config_path)

    if not os.path.isfile(path):
        raise ConfigError(f"Configuration file not found: {path}")

    try:
        with open(path, "r", encoding="utf-8") as file:
            raw_config = json.load(file)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in configuration file '{path}': {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Unable to read configuration file '{path}': {exc}") from exc

    if not isinstance(raw_config, dict):
        raise ConfigError(f"Configuration root in '{path}' must be a JSON object.")

    resolved = _resolve_env_placeholders(raw_config)
    if config_path is None:
        _cached_config = resolved
    return resolved


def _get_nested(config: Dict[str, Any], dotted_key: str) -> Any:
    current: Any = config
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def validate_config(config: Dict[str, Any], require_secrets: bool = True) -> List[str]:
    """Validate required configuration keys. Raises ConfigError if any are missing."""
    required_keys = [
        "application.name",
        "application.client_id",
        "application.location_id",
        "application.zone_id",
        "plc.controller_port",
        "plc.variable_prefix",
        "plc.polling_interval_seconds",
        "plc.controllers",
        "mqtt.port",
        "mqtt.topics.data",
        "mqtt.topics.alerts",
        "mqtt.topics.ask",
        "database.cloud.port",
        "database.cloud.tables.pumps",
        "database.cloud.tables.alerts",
        "database.local.port",
        "database.local.tables.pumps",
        "aws.api.email_alert_url",
        "notifications.email.recipients",
    ]

    secret_or_env_keys = [
        "mqtt.server_url",
        "mqtt.user",
        "mqtt.pass",
        "database.cloud.host",
        "database.cloud.user",
        "database.cloud.password",
        "database.cloud.database",
        "database.local.host",
        "database.local.user",
        "database.local.password",
        "database.local.database",
        "notifications.email.username",
        "notifications.email.password",
    ]

    keys_to_check = list(required_keys)
    if require_secrets:
        keys_to_check.extend(secret_or_env_keys)

    missing: List[str] = []
    for key in keys_to_check:
        val = _get_nested(config, key)
        if val is None or (isinstance(val, str) and val.strip() == ""):
            missing.append(key)

    if missing:
        raise ConfigError(
            "Missing required configuration values: "
            + ", ".join(missing)
            + ". Check config.json and your .env file (see .env.example)."
        )

    return missing


def get_mysql_conn_params(db_section: Dict[str, Any]) -> Dict[str, Any]:
    """Extract only mysql.connector.connect()-compatible connection parameters."""
    allowed_keys = ("host", "port", "user", "password", "database", "connection_timeout")
    return {k: db_section[k] for k in allowed_keys if k in db_section and db_section[k] != ""}


def setup_logging(config: Dict[str, Any]) -> logging.Logger:
    """Configure application logging with rotating file and console handlers."""
    log_cfg = config.get("logging", {})
    log_dir = log_cfg.get("directory", "logs")
    if not os.path.isabs(log_dir):
        log_dir = os.path.join(PROJECT_DIR, log_dir)
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, log_cfg.get("filename", "lightbridge_pumps.log"))
    level_name = str(log_cfg.get("level", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    max_bytes = int(log_cfg.get("max_bytes", 5242880))
    backup_count = int(log_cfg.get("backup_count", 5))

    logger = logging.getLogger("lightbridge_pumps")
    logger.setLevel(level)

    if not logger.handlers:
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        logger.addHandler(stream_handler)

    return logger
