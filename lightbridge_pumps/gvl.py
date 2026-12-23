import json
import os
from plc_ads import PYADS_AVAILABLE, pyads

LOCAL_DEV_DRY_RUN = False


def resolve_config_secret(section_cfg, value_key, env_ref_key, default_env_name=None, fallback=None):
    """Resolve a credential or setting from its configured env var, falling back to inline value."""
    cfg = section_cfg if isinstance(section_cfg, dict) else {}
    env_var_name = (cfg.get(env_ref_key) or default_env_name or "").strip()
    if env_var_name:
        env_val = os.environ.get(env_var_name)
        if env_val is not None and env_val.strip():
            return env_val.strip()
    inline_val = cfg.get(value_key)
    if inline_val is not None and str(inline_val).strip():
        return inline_val
    return fallback
# Current project directory
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))

# Parent directory where config.json is located
PARENT_DIR = os.path.dirname(PROJECT_DIR)

def _resolve_config_path():
    """Resolve config.json path from env override, parent dir, project dir, or cwd."""
    env_path = os.environ.get("LIGHTBRIDGE_CONFIG_PATH")
    if env_path:
        if os.path.isfile(env_path):
            return env_path
        raise FileNotFoundError(f"LIGHTBRIDGE_CONFIG_PATH points to a missing file: '{env_path}'.")

    for candidate in (
        os.path.join(PARENT_DIR, "config.json"),
        os.path.join(PROJECT_DIR, "config.json"),
        os.path.join(os.getcwd(), "config.json"),
    ):
        if os.path.isfile(candidate):
            return candidate

    return None


def _load_config():
    global LOCAL_DEV_DRY_RUN
    cfg_path = _resolve_config_path()
    if cfg_path is not None:
        LOCAL_DEV_DRY_RUN = False
        with open(cfg_path, "r", encoding="utf-8") as file:
            loaded = json.load(file)
        local_cfg = os.path.join(PROJECT_DIR, "config.json")
        if (
            not os.environ.get("LIGHTBRIDGE_CONFIG_PATH")
            and os.path.abspath(cfg_path) != os.path.abspath(local_cfg)
            and os.path.isfile(local_cfg)
        ):
            with open(local_cfg, "r", encoding="utf-8") as local_file:
                local_data = json.load(local_file)
            if isinstance(loaded, dict) and isinstance(local_data, dict):
                for key, value in local_data.items():
                    if key not in loaded or loaded[key] is None:
                        loaded[key] = value
        return cfg_path, loaded

    if (
        os.environ.get("LIGHTBRIDGE_MOCK_PLC") == "1"
        and os.environ.get("LIGHTBRIDGE_MOCK_MQTT") == "1"
    ) or not PYADS_AVAILABLE:
        LOCAL_DEV_DRY_RUN = True
        pyads._mock_enabled = True
        print("⚠️ No config.json or TwinCAT ADS DLL found; running in LOCAL DEV DRY-RUN mode.")
        return None, {"mqtt": {}, "database": {}}

    LOCAL_DEV_DRY_RUN = False
    parent_cfg = os.path.join(PARENT_DIR, "config.json")
    local_cfg = os.path.join(PROJECT_DIR, "config.json")
    raise FileNotFoundError(
        f"config.json not found. Checked '{parent_cfg}' and '{local_cfg}'. "
        "On the edge/cloud machine place config.json in the parent folder (C:\\claypot\\edge\\config.json), "
        "or for local dry-run set LIGHTBRIDGE_MOCK_PLC=1 and LIGHTBRIDGE_MOCK_MQTT=1."
    )


CONFIG_JSON_PATH, config = _load_config()

_app_cfg = config.get("application") or {}
_plc_cfg = config.get("plc") or {}

client_id = int(_app_cfg.get("client_id", 15))
location_id = int(_app_cfg.get("location_id", 7))
zone_id = int(_app_cfg.get("zone_id", 11))
zone_name = ""

controller_port = int(_plc_cfg.get("controller_port", 851))  # use 801 for tc2, use 851 for tc3
plc_val_prefix = "."  # use . for tc2, use .GVL for tc3

sendMqttData = False


def validate_config():
    """Fail fast on startup if config still contains template placeholder values."""
    if LOCAL_DEV_DRY_RUN or (
        os.environ.get("LIGHTBRIDGE_MOCK_PLC") == "1"
        and os.environ.get("LIGHTBRIDGE_MOCK_MQTT") == "1"
    ):
        return

    placeholders = {
        "your-mqtt-broker-host",
        "your-mqtt-username",
        "your-mqtt-password",
        "your-rds-host",
        "your-db-user",
        "your-db-password",
    }
    bad_fields = []
    mqtt_cfg = config.get("mqtt")
    if not isinstance(mqtt_cfg, dict):
        bad_fields.append("mqtt")
    else:
        server_url = mqtt_cfg.get("server_url")
        if not isinstance(server_url, str) or not server_url.strip() or server_url.strip() in placeholders:
            bad_fields.append("mqtt.server_url")
        for key, value in mqtt_cfg.items():
            if isinstance(value, str) and value.strip() in placeholders:
                if f"mqtt.{key}" not in bad_fields:
                    bad_fields.append(f"mqtt.{key}")

    db_cfg = config.get("database")
    if db_cfg is None:
        print("⚠️ 'database' section not configured in config.json; cloud DB writes will be skipped.")
    elif not isinstance(db_cfg, dict):
        bad_fields.append("database")
    else:
        for req_key in ("host", "database"):
            val = db_cfg.get(req_key)
            if not isinstance(val, str) or not val.strip() or val.strip() in placeholders:
                bad_fields.append(f"database.{req_key}")
        resolved_db_user = resolve_config_secret(db_cfg, "user", "user_env", "DB_USER")
        if not resolved_db_user or str(resolved_db_user).strip() in placeholders:
            bad_fields.append("database.user (or DB_USER env var)")
        resolved_db_pass = resolve_config_secret(db_cfg, "password", "password_env", "DB_PASSWORD")
        if not resolved_db_pass or str(resolved_db_pass).strip() in placeholders:
            pw_env = (db_cfg.get("password_env") or "DB_PASSWORD").strip()
            bad_fields.append(f"database.password (set {pw_env} env var)")
        for key, value in db_cfg.items():
            if isinstance(value, str) and value.strip() in placeholders:
                field_name = f"database.{key}"
                if not any(b.startswith(field_name) for b in bad_fields):
                    bad_fields.append(field_name)

    plc_cfg = config.get("plc")
    if isinstance(plc_cfg, dict) and "controller_port" in plc_cfg:
        try:
            port_val = int(plc_cfg["controller_port"])
            if not (1 <= port_val <= 65535):
                bad_fields.append("plc.controller_port")
        except (TypeError, ValueError):
            bad_fields.append("plc.controller_port")

    app_cfg = config.get("application")
    if isinstance(app_cfg, dict) and "poll_interval_seconds" in app_cfg:
        try:
            if float(app_cfg["poll_interval_seconds"]) <= 0:
                bad_fields.append("application.poll_interval_seconds")
        except (TypeError, ValueError):
            bad_fields.append("application.poll_interval_seconds")

    if bad_fields:
        raise ValueError(
            "config.json has missing or placeholder values for: "
            + ", ".join(bad_fields)
            + ". Replace them with real configuration values before starting."
        )


# ============================================================
# MQTT CONFIGURATION
# ============================================================

mqtt_broker_details = dict(config.get("mqtt") or {})
_mqtt_user = resolve_config_secret(mqtt_broker_details, "user", "user_env", "MQTT_USER")
_mqtt_pass = resolve_config_secret(mqtt_broker_details, "pass", "password_env", "MQTT_PASSWORD")
if _mqtt_user is not None:
    mqtt_broker_details["user"] = _mqtt_user
if _mqtt_pass is not None:
    mqtt_broker_details["pass"] = _mqtt_pass

print("✅ MQTT configuration loaded successfully")

_email_cfg = (config.get("notifications") or {}).get("email") or {}
email_details = {
    "url": _email_cfg.get(
        "url",
        "https://l94nyfvaf3.execute-api.ap-south-1.amazonaws.com/v1/device_update_status",
    ),
    "username": resolve_config_secret(
        _email_cfg, "username", "username_env", "EMAIL_ALERT_USERNAME", fallback=""
    ),
    "password": resolve_config_secret(
        _email_cfg, "password", "password_env", "EMAIL_ALERT_PASSWORD", fallback=""
    ),
}

parameter_list = [
    {
        "device_type" : "pumps",
        "mqtt_topic" : "lightbridgepumps",
        "table" : "lightbridge_water_pumps",
        "frequency" : 3600,
        "counter" : 0,
        "controllers" : [
            {
                "controller_name": "domestic-flushing-cx",
                "controller_net_id": '192.168.20.60.1.1',
                "dbWrite" : True,
                "controllerObj": None,
                "items" : [
                            
                    {
                        "id" : "domesticPump1",
                        "name" : "Domestic Pump 1",
                        "parameters" : [
                            {
                                "PLCVariableName" : "domesticPump1RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "domesticPump1TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            {
                                "PLCVariableName" : "domesticPump1DpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "domesticPump1ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "domesticPump2",
                        "name" : "Domestic Pump 2",
                        "parameters" : [
                            {
                                "PLCVariableName" : "domesticPump2RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "domesticPump2TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                                                        {
                                "PLCVariableName" : "domesticPump2DpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "domesticPump2ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "flushingPump1",
                        "name" : "Flushing Pump 1",
                        "parameters" : [
                            {
                                "PLCVariableName" : "flushingPump1RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "flushingPump1TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            {
                                "PLCVariableName" : "flushingPump1DpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "flushingPump1ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "flushingPump2",
                        "name" : "Flushing Pump 2",
                        "parameters" : [
                            {
                                "PLCVariableName" : "flushingPump2RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "flushingPump2TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                                                        {
                                "PLCVariableName" : "flushingPump2DpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "flushingPump2ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },

                        ]
   
                    },
                 
                   
                ]
            },#end 1st controller
            {
                "controller_name": "fire-pumps-cx",
                "controller_net_id": '192.168.20.56.1.1',
                "dbWrite" : True,
                "controllerObj": None,
                "items" : [
                    {
                        "id" : "sprinklerJockeyPump",
                        "name" : "Sprinkler Jockey Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "sprinklerJockeyPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "sprinklerJockeyPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            {
                                "PLCVariableName" : "sprinklerJockeyPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "sprinklerJockeyPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "sprinklerMainPump",
                        "name" : "Sprinkler Main Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "sprinklerMainPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "sprinklerMainPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            {
                                "PLCVariableName" : "sprinklerMainPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "sprinklerMainPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "boosterPump1",
                        "name" : "Booster Pump 1",
                        "parameters" : [
                            {
                                "PLCVariableName" : "boosterPump1RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "boosterPump1TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            # {
                            #     "PLCVariableName" : "boosterPump1DpStatus",
                            #     "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                            #     "MQTTVariableName" : "DPStatus",
                            #     "columnName" : "DP_status",
                            #     #"columnName": "sensor_value",
                            #     "lastValue" : None,
                            #     "dbWrite":True,   
                            # },
                            {
                                "PLCVariableName" : "boosterPump1ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "boosterPump2",
                        "name" : "Booster Pump 2",
                        "parameters" : [
                            {
                                "PLCVariableName" : "boosterPump2RunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "boosterPump2TripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            # {
                            #     "PLCVariableName" : "boosterPump1DpStatus",
                            #     "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                            #     "MQTTVariableName" : "DPStatus",
                            #     "columnName" : "DP_status",
                            #     #"columnName": "sensor_value",
                            #     "lastValue" : None,
                            #     "dbWrite":True,   
                            # },
                            {
                                "PLCVariableName" : "boosterPump2ActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "curtainPump",
                        "name" : "curtain Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "curtainPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "curtainPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                           
                            {
                                "PLCVariableName" : "curtainPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                             {
                                "PLCVariableName" : "curtainPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
                        
   
                    },
                    {
                        "id" : "hydrantJockeyPump",
                        "name" : "Hydrant Jockey Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "hydrantJockeyPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "hydrantJockeyPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                                                        {
                                "PLCVariableName" : "hydrantJockeyPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "hydrantJockeyPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },
                    {
                        "id" : "hydrantMainPump",
                        "name" : "Hydrant Main Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "hydrantMainPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "hydrantMainPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                            {
                                "PLCVariableName" : "hydrantMainPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "hydrantMainPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },  
                    {
                        "id" : "dieselPump",
                        "name" : "Diesel Pump",
                        "parameters" : [
                            {
                                "PLCVariableName" : "dieselPumpRunStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "RunStatus",
                                "columnName" : "run_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":20
                            },
                            {
                                "PLCVariableName" : "dieselPumpTripStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "TripStatus",
                                "columnName" : "trip_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,
                                #"default_value":21
                            },
                                                        {
                                "PLCVariableName" : "dieselPumpDpStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "DPStatus",
                                "columnName" : "DP_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                            {
                                "PLCVariableName" : "dieselPumpActualStatus",
                                "PLCVariableDataType" : pyads.PLCTYPE_BOOL,
                                "MQTTVariableName" : "ActualStatus",
                                "columnName" : "actual_status",
                                #"columnName": "sensor_value",
                                "lastValue" : None,
                                "dbWrite":True,   
                            },
                        ]
   
                    },                                     
                ]
            },
                    # Controller 2 
           
        ]
    }
        ]



_mqtt_data_topic = ((config.get("mqtt") or {}).get("topics") or {}).get("data")
if _mqtt_data_topic:
    parameter_list[0]["mqtt_topic"] = _mqtt_data_topic

_db_pumps_table = ((config.get("database") or {}).get("tables") or {}).get("pumps")
if _db_pumps_table:
    parameter_list[0]["table"] = _db_pumps_table

_plc_controllers_cfg = {
    c["controller_name"]: c["controller_net_id"]
    for c in (_plc_cfg.get("controllers") or [])
    if isinstance(c, dict) and c.get("controller_name") and c.get("controller_net_id")
}
for _ctrl in parameter_list[0]["controllers"]:
    if _ctrl["controller_name"] in _plc_controllers_cfg:
        _ctrl["controller_net_id"] = _plc_controllers_cfg[_ctrl["controller_name"]]

pyads_datatype_map = {
    'REAL' : pyads.PLCTYPE_REAL,
    'BOOL' : pyads.PLCTYPE_BOOL
}

previous_temperature_reading = 0
temperature_difference_trigger = 0.005
fan_trigger_temperature = 30
fan_mode = 0 #0- auto,1-manual
fan_status=0