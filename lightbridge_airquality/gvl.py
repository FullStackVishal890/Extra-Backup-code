import copy
import pyads
from config_loader import get_config

config = get_config()

client_id = config["app"]["client_id"]
location_id = config["app"]["location_id"]
zone_id = config["app"]["zone_id"]
zone_name = config["app"]["zone_name"]

sendMqttData = False
controller_port = config["plc"]["controller_port"]  # use 801 for tc2, use 851 for tc3
plc_val_prefix = config["plc"]["plc_val_prefix"]  # use . for tc2, use .GVL for tc3

# ============================================================
# MQTT CONFIGURATION
# ============================================================

mqtt_broker_details = config["mqtt"]
print("MQTT configuration loaded successfully")

pyads_datatype_map = {
    "REAL": pyads.PLCTYPE_REAL,
    "BOOL": pyads.PLCTYPE_BOOL,
}

parameter_list = copy.deepcopy(config["plc"]["parameter_list"])
for _device_type in parameter_list:
    for _controller in _device_type.get("controllers", []):
        for _item in _controller.get("items", []):
            for _param in _item.get("parameters", []):
                dtype_key = _param.get("PLCVariableDataType")
                if isinstance(dtype_key, str):
                    if dtype_key not in pyads_datatype_map:
                        raise ValueError(f"Unsupported PLCVariableDataType '{dtype_key}' in config.json")
                    _param["PLCVariableDataType"] = pyads_datatype_map[dtype_key]

previous_temperature_reading = config["alerts"]["previous_temperature_reading"]
temperature_difference_trigger = config["alerts"]["temperature_difference_trigger"]
fan_trigger_temperature = config["alerts"]["fan_trigger_temperature"]
fan_mode = config["alerts"]["fan_mode"]  # 0- auto, 1-manual
fan_status = config["alerts"]["fan_status"]
