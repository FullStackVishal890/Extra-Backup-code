"""Centralized configuration loader and validator for lightbridge_airquality."""

import json
import os
from typing import Any, Dict, List, Tuple, Union

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(PROJECT_DIR, "config.json")

_PLACEHOLDER = "REPLACE_ME"
_config_cache: Dict[str, Any] | None = None

# Schema: (dotted_key_path, expected_type_or_tuple, allow_placeholder)
_REQUIRED_SCHEMA: List[Tuple[str, Union[type, Tuple[type, ...]], bool]] = [
    ("app.client_id", int, False),
    ("app.location_id", int, False),
    ("app.zone_id", int, False),
    ("app.zone_name", str, False),
    ("app.telegram_module_rel_path", str, False),
    ("plc.controller_port", int, False),
    ("plc.plc_val_prefix", str, False),
    ("plc.aqi_var_prefix", str, False),
    ("plc.availability_tag", str, False),
    ("plc.control_var_prefix", str, False),
    ("plc.lighting_auto_tag", str, False),
    ("plc.light_group_command_template", str, False),
    ("plc.retry_delay_seconds", (int, float), False),
    ("plc.poll_interval_seconds", (int, float), False),
    ("plc.parameter_list", list, False),
    ("mqtt.server_url", str, True),
    ("mqtt.port", int, True),
    ("mqtt.user", str, True),
    ("mqtt.pass", str, True),
    ("mqtt.use_tls", bool, False),
    ("mqtt.qos", int, False),
    ("mqtt.reconnect_delay_seconds", (int, float), False),
    ("mqtt.topics.ask", str, False),
    ("mqtt.topics.ask_payload", str, False),
    ("mqtt.topics.fan_command", str, False),
    ("mqtt.topics.lights_command", str, False),
    ("database.host", str, True),
    ("database.user", str, True),
    ("database.password", str, True),
    ("database.database", str, True),
    ("database.table", str, False),
    ("local_database.host", str, False),
    ("local_database.user", str, False),
    ("local_database.password", str, True),
    ("local_database.database", str, False),
    ("local_database.table", str, False),
    ("mongo_database.uri", str, False),
    ("mongo_database.database", str, False),
    ("mongo_database.collection", str, False),
    ("aws_sync_database.host", str, False),
    ("aws_sync_database.user", str, False),
    ("aws_sync_database.password", str, True),
    ("aws_sync_database.database", str, False),
    ("aws_sync_database.table", str, False),
    ("sync.db_write_interval_minutes", int, False),
    ("sync.web_send_counter_initial", int, False),
    ("sync.web_send_threshold", int, False),
    ("web_service.temperature_receipt_url", str, False),
    ("web_service.zone_data_url", str, False),
    ("web_service.param_data_send_url", str, False),
    ("web_service.verify_ssl", bool, False),
    ("alerts.previous_temperature_reading", (int, float), False),
    ("alerts.temperature_difference_trigger", (int, float), False),
    ("alerts.fan_trigger_temperature", (int, float), False),
    ("alerts.fan_mode", int, False),
    ("alerts.fan_status", int, False),
]


def _get_nested(data: Dict[str, Any], dotted_key: str) -> Any:
    """Retrieve a nested key by dot-separated path, raising KeyError with full path."""
    cur: Any = data
    parts = dotted_key.split(".")
    for idx, part in enumerate(parts):
        if not isinstance(cur, dict) or part not in cur:
            missing_path = ".".join(parts[: idx + 1])
            raise KeyError(f"Missing required configuration key: '{dotted_key}' (failed at '{missing_path}')")
        cur = cur[part]
    return cur


def _is_valid_type(value: Any, expected: Union[type, Tuple[type, ...]]) -> bool:
    """Check value type while ensuring bool is not treated as int."""
    if expected is int or (isinstance(expected, tuple) and int in expected and bool not in expected):
        if isinstance(value, bool):
            return False
    return isinstance(value, expected)


def _validate_parameter_list(param_list: List[Any]) -> None:
    """Validate structure of plc.parameter_list entries."""
    if not param_list:
        raise ValueError("Configuration key 'plc.parameter_list' must not be empty.")
    for idx, device_type_entry in enumerate(param_list):
        if not isinstance(device_type_entry, dict):
            raise TypeError(f"Configuration key 'plc.parameter_list[{idx}]' must be an object.")
        for req in ("device_type", "mqtt_topic", "table", "controllers"):
            if req not in device_type_entry:
                raise KeyError(f"Missing required configuration key: 'plc.parameter_list[{idx}].{req}'")
        if not isinstance(device_type_entry["controllers"], list) or not device_type_entry["controllers"]:
            raise ValueError(f"Configuration key 'plc.parameter_list[{idx}].controllers' must be a non-empty list.")


def validate_config(config: Dict[str, Any]) -> List[str]:
    """Validate required keys and types; return list of keys still set to REPLACE_ME."""
    if not isinstance(config, dict):
        raise TypeError("Root configuration in config.json must be a JSON object.")

    placeholder_keys: List[str] = []
    for key_path, expected_type, allow_placeholder in _REQUIRED_SCHEMA:
        value = _get_nested(config, key_path)
        if value == _PLACEHOLDER:
            if not allow_placeholder:
                raise ValueError(f"Configuration key '{key_path}' cannot use placeholder '{_PLACEHOLDER}'.")
            placeholder_keys.append(key_path)
            continue
        if not _is_valid_type(value, expected_type):
            expected_name = (
                "/".join(t.__name__ for t in expected_type)
                if isinstance(expected_type, tuple)
                else expected_type.__name__
            )
            raise TypeError(
                f"Invalid type for configuration key '{key_path}': "
                f"expected {expected_name}, got {type(value).__name__}."
            )

    _validate_parameter_list(config["plc"]["parameter_list"])
    return placeholder_keys


def load_config(config_path: str = CONFIG_PATH, reload: bool = False) -> Dict[str, Any]:
    """Load and validate config.json relative to the project directory."""
    global _config_cache
    if _config_cache is not None and not reload and config_path == CONFIG_PATH:
        return _config_cache

    if not os.path.isfile(config_path):
        raise FileNotFoundError(
            f"Configuration file not found at '{config_path}'. "
            "Copy 'config.example.json' to 'config.json' and fill in your settings."
        )

    with open(config_path, "r", encoding="utf-8") as fh:
        try:
            config = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in '{config_path}': {exc}") from exc

    placeholder_keys = validate_config(config)
    if placeholder_keys:
        print(
            "Warning: The following config.json keys still contain placeholder values "
            f"and must be configured before production use: {', '.join(placeholder_keys)}"
        )

    if config_path == CONFIG_PATH:
        _config_cache = config
    return config


def get_config() -> Dict[str, Any]:
    """Return cached configuration, loading it if necessary."""
    return load_config()


def get_mysql_conn_params(section_name: str) -> Dict[str, Any]:
    """Extract MySQL connection arguments for a given config section."""
    cfg = get_config()[section_name]
    params: Dict[str, Any] = {
        "host": cfg["host"],
        "user": cfg["user"],
        "password": cfg["password"],
        "database": cfg["database"],
    }
    if "port" in cfg:
        params["port"] = cfg["port"]
    return params
