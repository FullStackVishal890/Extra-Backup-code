
        ####################################################################   modified#######################################

import paho.mqtt.client as mqtt
import os, urllib.parse as urlparse
import time
import json
import gvl
import ssl
from datetime import datetime

def handle_message(topic, payload):
    print(f"Received MQTT message - Topic: {topic}, Payload: {payload}")

    if topic == "centaurusLift-ask":
        print("Client requested lift data...")
        
        if payload == "send-data":
            # Set flag to trigger MQTT send - will use CACHED data immediately
            print("Setting sendMqttData flag to True - will respond with cached data")
            gvl.sendMqttData = True
            print(f"sendMqttData flag is now: {gvl.sendMqttData}")
            
        elif payload == "get-status":
            # Send connection status with cache info
            from main import last_full_refresh  # Import the global
            cache_age = (datetime.now() - last_full_refresh).total_seconds() if 'last_full_refresh' in dir() else 0
            
            status_data = {
                "status": "connected",
                "timestamp": datetime.now().isoformat(),
                "device_type": "lift",
                "data_source": "cached",
                "cache_age_seconds": round(cache_age, 1),
                "last_full_refresh": last_full_refresh.isoformat() if 'last_full_refresh' in dir() else None
            }
            publish("centaurusLift-status", json.dumps(status_data))
            print("Sent status response with cache info")
        
        elif payload == "force-refresh":
            # Force a background refresh (doesn't block the response)
            print("Force refresh requested - will refresh in background")
            gvl.force_background_refresh = True
            # Still respond with current cache
            gvl.sendMqttData = True

# Define event callbacks
def on_connect(client, userdata, flags, rc):
    print(f"MQTT Connected with result code: {rc}")
    mqttc.subscribe("centaurusLift-ask")
    print("Subscribed to: centaurusLift-ask")

def on_disconnect(client, userdata, rc):
    print(f"MQTT Disconnected with result code: {rc}")
    if rc != 0:
        print("Unexpected disconnection, attempting to reconnect...")
        time.sleep(5)
        connect()

def on_message(client, obj, msg):
    try:
        handle_message(msg.topic, msg.payload.decode('utf-8'))
    except Exception as e:
        print(f"Error handling MQTT message: {e}")

def on_publish(client, obj, mid):
    print(f"Message published with mid: {mid}")

def on_subscribe(client, obj, mid, granted_qos):
    print(f"Subscribed with mid: {mid}, QOS: {granted_qos}")

def on_log(client, obj, level, string):
    print(f"MQTT Log: {string}")

mqttc = mqtt.Client()
# Assign event callbacks
mqttc.on_message = on_message
mqttc.on_connect = on_connect
mqttc.on_publish = on_publish
mqttc.on_subscribe = on_subscribe
# Uncomment to enable debug messages
# mqttc.on_log = on_log

def connect():
    print('Connecting to MQTT broker...')
    
    isMqttConnected = False
    
    while not isMqttConnected:
        try:
            # Set username and password for MQTT
            mqttc.username_pw_set(gvl.mqtt_broker_details["user"], 
                                 gvl.mqtt_broker_details["pass"])
            
            # Set TLS
            mqttc.tls_set(tls_version=ssl.PROTOCOL_TLSv1_2)
            
            # Set last will message
            mqttc.will_set("centaurusLift-status", 
                          json.dumps({
                              "status": "offline", 
                              "timestamp": datetime.now().isoformat()
                          }),
                          qos=1, 
                          retain=True)
            
            # Establish the MQTT connection
            mqttc.connect(gvl.mqtt_broker_details["server_url"], 
                         gvl.mqtt_broker_details["port"],
                         keepalive=60)
            
            # Start the MQTT client loop
            mqttc.loop_start()
            
            isMqttConnected = True
            print("MQTT connected successfully")
            
        except Exception as e:
            print(f"Unable to connect to MQTT. Error: {e}")
            time.sleep(10)
            isMqttConnected = False

def subscribe(topic):
    try:
        result = mqttc.subscribe(topic, qos=1)
        print(f"Subscribed to {topic}")
        return result
    except Exception as e:
        print(f"Error subscribing to {topic}: {e}")
        return None

def publish(topic, message, qos=1, retain=False):
    try:
        if not isinstance(message, str):
            message = json.dumps(message)
        
        result = mqttc.publish(topic, message, qos=qos, retain=retain)
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"Published to {topic}")
            return True
        else:
            print(f"Failed to publish: {result.rc}")
            return False
            
    except Exception as e:
        print(f"Error publishing to {topic}: {e}")
        return False