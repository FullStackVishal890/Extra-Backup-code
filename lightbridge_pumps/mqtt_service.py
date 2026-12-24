import logging
import ssl
import time
import paho.mqtt.client as mqtt
import config_loader
import gvl

logger = logging.getLogger("lightbridge_pumps.mqtt")

config = config_loader.load_config()
_mqtt_cfg = config["mqtt"]
_topics_cfg = _mqtt_cfg["topics"]
_ask_topic = _topics_cfg["ask"]
_ask_payload = _topics_cfg.get("ask_payload", "send-data")
_qos = int(_mqtt_cfg.get("qos", 0))
_reconnect_delay = int(_mqtt_cfg.get("reconnect_delay_seconds", 10))


def handle_message(topic, payload):
    if topic == _ask_topic:
        logger.info("Request for data from client on topic '%s'", topic)
        if payload == _ask_payload:
            gvl.sendMqttData = True


def on_connect(client, userdata, flags, rc):
    logger.info("MQTT connected with result code: %s", rc)
    mqttc.subscribe(_ask_topic, qos=_qos)


def on_disconnect(client, userdata, rc):
    logger.warning("MQTT disconnected (rc=%s), reconnecting...", rc)
    connect()


def on_message(client, obj, msg):
    handle_message(msg.topic, msg.payload.decode('utf-8'))


def on_publish(client, obj, mid):
    pass


def on_subscribe(client, obj, mid, granted_qos):
    logger.info("Subscribed: mid=%s qos=%s", mid, granted_qos)


def on_log(client, obj, level, string):
    logger.debug("MQTT log: %s", string)


if hasattr(mqtt, "CallbackAPIVersion"):
    mqttc = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
else:
    mqttc = mqtt.Client()

mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_disconnect = on_disconnect
mqttc.on_publish = on_publish
mqttc.on_subscribe = on_subscribe


def connect():
    isMqttConnected = False
    while not isMqttConnected:
        try:
            user = gvl.mqtt_broker_details.get("user", "")
            password = gvl.mqtt_broker_details.get("pass", "")
            if user:
                mqttc.username_pw_set(user, password)

            if gvl.mqtt_broker_details.get("tls_enabled", True):
                mqttc.tls_set(tls_version=ssl.PROTOCOL_TLSv1_2)

            mqttc.connect(
                gvl.mqtt_broker_details["server_url"],
                int(gvl.mqtt_broker_details["port"]),
            )
            mqttc.loop_start()
            isMqttConnected = True
        except Exception as exc:
            logger.error("Unable to connect to MQTT broker: %s", exc)
            time.sleep(_reconnect_delay)
            isMqttConnected = False


def subscribe(topic):
    mqttc.subscribe(topic, _qos)


def publish(topic, message):
    mqttc.publish(topic, message, qos=_qos)
