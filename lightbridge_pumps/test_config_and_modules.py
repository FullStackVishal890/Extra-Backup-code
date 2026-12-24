import json
import os
import pytest

import config_loader
import database
import database_mongo
import gvl
import local_to_aws_data_sync
import main
import mqtt_service
import plc
import web_service


def test_config_json_is_valid():
    config_path = os.path.join(config_loader.PROJECT_DIR, "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    assert isinstance(raw, dict)
    for section in ("application", "plc", "mqtt", "database", "aws", "notifications", "network", "logging"):
        assert section in raw


def test_no_real_secrets_in_config_json():
    config_path = os.path.join(config_loader.PROJECT_DIR, "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        text = f.read()
    assert "Claypot#2202$" not in text
    assert "pwd_email_alerts_user" not in text
    assert '"password": "root"' not in text
    assert "${CLOUD_DB_PASSWORD}" in text
    assert "${LOCAL_DB_PASSWORD}" in text
    assert "${MQTT_PASSWORD}" in text
    assert "${AWS_RDS_PASSWORD}" in text
    assert "${EMAIL_ALERT_PASSWORD}" in text


def test_validate_config_non_secrets():
    cfg = config_loader.load_config(reload=True)
    missing = config_loader.validate_config(cfg, require_secrets=False)
    assert missing == []


def test_validate_config_raises_on_missing_secrets(monkeypatch):
    for var in (
        "MQTT_SERVER_URL",
        "MQTT_USER",
        "MQTT_PASSWORD",
        "CLOUD_DB_HOST",
        "CLOUD_DB_USER",
        "CLOUD_DB_PASSWORD",
        "CLOUD_DB_NAME",
        "LOCAL_DB_USER",
        "LOCAL_DB_PASSWORD",
        "EMAIL_ALERT_USERNAME",
        "EMAIL_ALERT_PASSWORD",
    ):
        monkeypatch.delenv(var, raising=False)

    cfg = config_loader.load_config(reload=True)
    with pytest.raises(config_loader.ConfigError) as exc_info:
        config_loader.validate_config(cfg, require_secrets=True)
    assert "Missing required configuration values" in str(exc_info.value)


def test_validate_config_succeeds_when_env_set(monkeypatch):
    env_vars = {
        "MQTT_SERVER_URL": "broker.example.com",
        "MQTT_USER": "mqtt_user",
        "MQTT_PASSWORD": "mqtt_password",
        "CLOUD_DB_HOST": "cloud.db.local",
        "CLOUD_DB_USER": "cloud_user",
        "CLOUD_DB_PASSWORD": "cloud_password",
        "CLOUD_DB_NAME": "cloud_db",
        "LOCAL_DB_USER": "local_user",
        "LOCAL_DB_PASSWORD": "local_password",
        "EMAIL_ALERT_USERNAME": "email_user",
        "EMAIL_ALERT_PASSWORD": "email_password",
    }
    for k, v in env_vars.items():
        monkeypatch.setenv(k, v)

    cfg = config_loader.load_config(reload=True)
    missing = config_loader.validate_config(cfg, require_secrets=True)
    assert missing == []


def test_invalid_json_raises_config_error(tmp_path):
    bad_file = tmp_path / "bad_config.json"
    bad_file.write_text("{invalid json", encoding="utf-8")
    with pytest.raises(config_loader.ConfigError):
        config_loader.load_config(config_path=str(bad_file))


def test_missing_file_raises_config_error(tmp_path):
    with pytest.raises(config_loader.ConfigError):
        config_loader.load_config(config_path=str(tmp_path / "nonexistent.json"))


def test_gvl_and_plc_mappings_preserved():
    assert gvl.client_id == 15
    assert gvl.location_id == 7
    assert gvl.zone_id == 11
    assert gvl.controller_port == 851
    assert gvl.parameter_list[0]["mqtt_topic"] == "lightbridgepumps"
    assert gvl.parameter_list[0]["table"] == "lightbridge_water_pumps"
    controllers = gvl.parameter_list[0]["controllers"]
    assert controllers[0]["controller_net_id"] == "192.168.20.60.1.1"
    assert controllers[1]["controller_net_id"] == "192.168.20.56.1.1"
    assert len(controllers[0]["items"]) == 4
    assert len(controllers[1]["items"]) == 8


def test_database_table_names_and_conn_params():
    assert database.local_table == "local_lightbridge_water_pumps"
    assert database.cloud_table == "lightbridge_water_pumps"
    assert database.alerts_table == "lightbridge_alerts"
    assert "tables" not in database.cloud_conn_params
    assert "tables" not in database.local_conn_params
    assert local_to_aws_data_sync.aws_table == "server_monitoring"
    assert database_mongo._mongo_cfg["database"] == "octopus"
    assert database_mongo._mongo_cfg["collection"] == "octopus-server-room-monitoring-log"


def test_mqtt_handle_message_triggers_send():
    gvl.sendMqttData = False
    mqtt_service.handle_message("lightbridgepumps-ask", "send-data")
    assert gvl.sendMqttData is True
    gvl.sendMqttData = False


def test_web_service_urls_loaded():
    assert web_service.ZONE_DATA_URL.endswith("/v1/bms-zone-data")
    assert web_service.PARAM_DATA_SEND_URL.endswith("/v1/bms-param-data")
    assert web_service.TEMPERATURE_RECIEPT_URL.endswith("/v1/receive-temperature-data")
    assert main.ALERT_TOPIC == "lightbridge_alerts"
    assert plc._availability_var == "GVL.controller_available"
