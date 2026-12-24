import json
import os
import sys
import time
from datetime import datetime

import pyads

import config_loader
import database as db
import gvl
import mqtt_service as mqtt
import plc
import web_service as ws

config = config_loader.load_config()
logger = config_loader.setup_logging(config)

_telegram_cfg = config.get("notifications", {}).get("telegram", {})
_telegram_module_rel = _telegram_cfg.get("module_path", "../telegram")
_telegram_module_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), _telegram_module_rel))
if _telegram_module_dir not in sys.path:
    sys.path.append(_telegram_module_dir)

telegram_send_message = None
if _telegram_cfg.get("enabled", True):
    try:
        import telegram_send_message as _tsm

        telegram_send_message = _tsm
        logger.info("Telegram module imported and connected.")
    except Exception as exc:
        logger.warning("Telegram module unavailable (%s). Telegram alerts will be skipped.", exc)

_plc_cfg = config["plc"]
_mqtt_topics = config["mqtt"]["topics"]
_email_cfg = config["notifications"]["email"]
_sync_cfg = config["database"]["sync"]
_app_cfg = config["application"]

PLC_VAR_PREFIX = _plc_cfg.get("variable_prefix", "GVL.")
POLLING_INTERVAL = float(_plc_cfg.get("polling_interval_seconds", 1))
HOURLY_SYNC_MINUTE = int(_sync_cfg.get("hourly_sync_minute", 0))
ALERT_TOPIC = _mqtt_topics.get("alerts", "lightbridge_alerts")
ALERT_PAYLOAD = _mqtt_topics.get("alert_payload", "new-alert-notification")
CRITICAL_ALERT_PUMPS = set(
    _app_cfg.get(
        "critical_alert_pumps",
        ["Hydrant Main Pump", "Sprinkler Main Pump", "Booster Pump 1", "Booster Pump 2", "Diesel Pump"],
    )
)

web_send_counter = 300
web_send_threshold = 300
dbWritten = False
previous_tripstatus = None


def _send_telegram_alert(message_body: str, formatted_time: str) -> None:
    if not _telegram_cfg.get("enabled", True) or telegram_send_message is None:
        return
    chat_id = _telegram_cfg.get("chat_id", "")
    if not chat_id:
        logger.warning("Telegram chat_id is not configured; skipping Telegram alert.")
        return
    telegram_message = (
        f"{message_body}\n\n"
        f"<i>* This is an automated AI message by Octopus @ {formatted_time} *</i>"
    )
    telegram_img = _telegram_cfg.get("image_path", "pump.jpg")
    try:
        telegram_send_message.send_to_telegram(telegram_message, telegram_img, chat_id)
    except Exception as exc:
        logger.error("Failed to send Telegram alert: %s", exc)


def _build_trip_email_html(dynamic_content: str) -> str:
    banner_url = _email_cfg.get("banner_image_url", "")
    logo_url = _email_cfg.get("logo_image_url", "")
    return (
        "<html><body>"
        "<table id='octopus-table' border='1' bordercolor='#fff' cellspacing='0' cellpadding='15' style='border-radius:15px'>"
        "<tr style='background-color:black;color:#fff' class='tableheader'>"
        "<th colspan='3'>Pump  trip alert</th>"
        "</tr>"
        f"<tr><td style='background-color:orange;color:#fff'><b>{dynamic_content}</b></td></tr>"
        "</table>"
        f"<br/><br/><img id='kidsImg' style='width:300px;height:auto;align:center;' src='{banner_url}'/>"
        f"&nbsp; &nbsp; <img id='logoImg' src='{logo_url}' style='width:150px;height:auto;align:center;'/>"
        "<h5>'CLEANER ENVIRONMENT FOR FUTURE GENERATIONS'</h5>"
        "<span class='smallText lighText' style='font-size:.9em;color:grey;'>"
        "This is an automated email from the Octopus system. Please do not reply to this email."
        "</span>"
        "</body></html>"
    )


def data_retrieval_repeater():
    global dbWritten
    global web_send_counter
    global web_send_threshold

    while True:
        dt = datetime.now()
        current_time = datetime.now()
        formatted_time = current_time.strftime("%a, %d %B %Y")
        formatted_hr_min = current_time.strftime("%I:%M %p")

        complete_database_set = []
        mqtt_obj = {"device_type": gvl.parameter_list[0]["device_type"], "items": []}

        for device_type in gvl.parameter_list:
            data_sendable = {
                "device_type": device_type["device_type"],
                "data": {},
            }
            complete_database_data = []

            for controller in gvl.parameter_list[0]["controllers"]:
                plcObj = None
                try:
                    plcObj = pyads.Connection(controller["controller_net_id"], gvl.controller_port)
                    plcObj.open()
                except Exception as exc:
                    logger.error(
                        "Error connecting to controller %s: %s",
                        controller["controller_net_id"],
                        exc,
                    )
                    continue

                try:
                    for item in controller['items']:
                        hasPumpTripStatusChanged = False
                        hasPumpRunStatusChanged = False
                        mqtt_item_data = {"item_id": item["id"], "item_name": item["name"], "parameters": {}}
                        item_table_data = {"id": item["id"], "name": item["name"]}
                        field_list = []
                        value_list = []

                        for param in item['parameters']:
                            try:
                                x = plcObj.read_by_name(
                                    PLC_VAR_PREFIX + param["PLCVariableName"],
                                    param["PLCVariableDataType"],
                                )
                                mqtt_item_data['parameters'][param["MQTTVariableName"]] = x

                                if "columnName" in param and param["columnName"] == "trip_status":
                                    if x != param['lastValue'] and param['lastValue'] is not None:
                                        gvl.sendMqttData = True
                                        if x is True:
                                            subject = _email_cfg.get("trip_subject", "Lightbridge pump trip alert")
                                            rStatusbody = f" has tripped @ {formatted_hr_min}"
                                            db.insert_pump_trip_alert(f"{item['name']} has tripped", 1)
                                        else:
                                            subject = _email_cfg.get("trip_reverted_subject", "Lightbridge pump trip reverted")
                                            rStatusbody = f" which had tripped before has been reverted to normal status @ {formatted_hr_min} "
                                            db.insert_pump_trip_alert(f"{item['name']} trip status has been reset", 3)

                                        mqtt.publish(ALERT_TOPIC, ALERT_PAYLOAD)
                                        dynamic_content = f"{item['name']} {rStatusbody} on {formatted_time}"
                                        email_body = _build_trip_email_html(dynamic_content)
                                        recipients = _email_cfg.get("recipients", "")
                                        ws.sendMail(subject, email_body, recipients)
                                        _send_telegram_alert(dynamic_content, formatted_time)
                                        hasPumpTripStatusChanged = True

                                    param['lastValue'] = x

                                elif "columnName" in param and param["columnName"] == "actual_status":
                                    if x != param['lastValue'] and param['lastValue'] is not None:
                                        gvl.sendMqttData = True
                                        rStatus = " switched ON" if x is True else " switched OFF"
                                        _send_telegram_alert(f"{item['name']} {rStatus}", formatted_time)
                                        hasPumpRunStatusChanged = True

                                    param['lastValue'] = x
                                    if "columnName" in param:
                                        item_table_data[param["columnName"]] = x

                                if param["dbWrite"] and "columnName" in param:
                                    item_table_data[param["columnName"]] = x
                                    field_list.append(param["columnName"])
                                    value_list.append(x)
                            except Exception as exc:
                                logger.error("Error reading %s: %s", param['PLCVariableName'], exc)

                        mqtt_obj["items"].append(mqtt_item_data)

                        if item.get("dbWrite"):
                            complete_database_set.append(item_table_data)
                        data_sendable["data"] = mqtt_obj

                        if hasPumpTripStatusChanged:
                            db.insert_record(item_table_data)
                            logger.info("Trip status changed for %s", item_table_data.get("name"))
                            hasPumpTripStatusChanged = False

                        if hasPumpRunStatusChanged:
                            db.insert_record(item_table_data)
                            actualstatus = item_table_data['actual_status']
                            if actualstatus:
                                pump_name = item_table_data['name']
                                alert_level = 1 if pump_name in CRITICAL_ALERT_PUMPS else 3
                                db.insert_pump_trip_alert(f"{pump_name} has started", alert_level)
                            else:
                                db.insert_pump_trip_alert(f"{item_table_data['name']} switched OFF", 3)
                            mqtt.publish(ALERT_TOPIC, ALERT_PAYLOAD)
                            hasPumpRunStatusChanged = False

                        complete_database_data.append(item_table_data)
                finally:
                    if plcObj is not None:
                        try:
                            plcObj.close()
                        except Exception:
                            pass

            if dt.minute == HOURLY_SYNC_MINUTE:
                if not dbWritten:
                    db.transfer_and_delete_data(
                        db.local_conn_params,
                        db.cloud_conn_params,
                        db.local_table,
                        db.cloud_table,
                    )
                    for meter in mqtt_obj['items']:
                        db.insert_record(meter)
                        dbWritten = True
            else:
                dbWritten = False

            if gvl.sendMqttData:
                logger.info("Sending MQTT data to topic '%s'", device_type['mqtt_topic'])
                mqtt.publish(device_type['mqtt_topic'], json.dumps(data_sendable))
                gvl.sendMqttData = False

        time.sleep(POLLING_INTERVAL)


def main():
    try:
        config_loader.validate_config(config, require_secrets=True)
    except config_loader.ConfigError as exc:
        logger.critical("Startup configuration error: %s", exc)
        sys.exit(1)

    logger.info("Starting %s (%s)", _app_cfg.get("name"), _app_cfg.get("environment"))
    plc.check_controller_availability()
    mqtt.connect()
    data_retrieval_repeater()


if __name__ == "__main__":
    main()
