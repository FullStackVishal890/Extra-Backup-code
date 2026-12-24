import logging
import requests
import config_loader
import gvl

logger = logging.getLogger("lightbridge_pumps.web_service")

config = config_loader.load_config()
_api_cfg = config["aws"]["api"]
_network_cfg = config.get("network", {})

TEMPERATURE_RECIEPT_URL = _api_cfg["temperature_receipt_url"]
ZONE_DATA_URL = _api_cfg["zone_data_url"]
PARAM_DATA_SEND_URL = _api_cfg["param_data_url"]
REQUEST_TIMEOUT = int(_network_cfg.get("request_timeout_seconds", 15))
VERIFY_SSL = bool(_network_cfg.get("verify_ssl", False))


def get_zone_data():
    logger.info("Connecting to AWS for zone data (client=%s, location=%s, zone=%s)", gvl.client_id, gvl.location_id, gvl.zone_id)
    data_json = {"client_id": gvl.client_id, "location_id": gvl.location_id, "zone_id": gvl.zone_id}
    r = requests.post(url=ZONE_DATA_URL, json=data_json, verify=VERIFY_SSL, timeout=REQUEST_TIMEOUT)
    data = r.json()

    if 'dataAvailable' not in data or not data['dataAvailable']:
        logger.warning("No data is available from the AWS server")
        return False

    gvl.zone_name = data['data']['zone_name']
    gvl.controller_net_id = data['data']['controller_address']
    gvl.controller_port = data['data']['controller_port']

    if 'mqttData' not in data['data']:
        logger.warning("MQTT Data not available from AWS. Cannot continue without MQTT")
        return False
    gvl.mqtt_broker_details = data['data']['mqttData']

    if 'parameter_list' not in data['data']:
        logger.warning("Devices and Parameters data (parameter_list) is not available from AWS.")
        return False
    gvl.parameter_list = data['data']['parameter_list']

    return True


def send_param_data(param_id, param_value):
    logger.info("Sending param data to AWS (%s)", param_id)
    data_json = {"param_id": param_id, "param_value": param_value}
    requests.post(
        url=PARAM_DATA_SEND_URL,
        json=data_json,
        headers={'Connection': 'close'},
        timeout=REQUEST_TIMEOUT,
    )


def send_device_type_data(payload):
    logger.info("Sending device type data to AWS")
    logger.debug("%s", payload)


def sendMail(subject, body, recipients):
    data = {
        "quantumEmailAlert": True,
        "username": gvl.email_details["username"],
        "password": gvl.email_details["password"],
        "emailSubject": subject,
        "emailBody": body,
        "recipients": recipients,
    }
    try:
        response = requests.post(
            gvl.email_details["url"],
            json=data,
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        logger.info("Email sent successfully.")
    except requests.RequestException as exc:
        logger.error("Error while sending email: %s", exc)
