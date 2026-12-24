import pyads
import config_loader

config = config_loader.load_config()

_app_cfg = config.get("application", {})
_plc_cfg = config.get("plc", {})
_mqtt_cfg = config.get("mqtt", {})
_db_cloud_cfg = config.get("database", {}).get("cloud", {})
_email_cfg = config.get("notifications", {}).get("email", {})
_aws_api_cfg = config.get("aws", {}).get("api", {})

client_id = _app_cfg.get("client_id", 15)
location_id = _app_cfg.get("location_id", 7)
zone_id = _app_cfg.get("zone_id", 11)
zone_name = _app_cfg.get("zone_name", "")

# use 801 for tc2, use 851 for tc3
controller_port = int(_plc_cfg.get("controller_port", 851))
plc_val_prefix = _plc_cfg.get("variable_prefix", "GVL.")

sendMqttData = False

# ============================================================
# MQTT CONFIGURATION
# ============================================================

mqtt_broker_details = _mqtt_cfg

email_details = {
    'url': _aws_api_cfg.get('email_alert_url', ''),
    'username': _email_cfg.get('username', ''),
    'password': _email_cfg.get('password', ''),
}

_controllers_cfg = _plc_cfg.get("controllers", {})
_domestic_ctrl_cfg = _controllers_cfg.get("domestic-flushing-cx", {})
_fire_ctrl_cfg = _controllers_cfg.get("fire-pumps-cx", {})

parameter_list = [
    {
        "device_type" : "pumps",
        "mqtt_topic" : _mqtt_cfg.get("topics", {}).get("data", "lightbridgepumps"),
        "table" : _db_cloud_cfg.get("tables", {}).get("pumps", "lightbridge_water_pumps"),
        "frequency" : 3600,
        "counter" : 0,
        "controllers" : [
            {
                "controller_name": "domestic-flushing-cx",
                "controller_net_id": _domestic_ctrl_cfg.get("net_id", "192.168.20.60.1.1"),
                "dbWrite" : _domestic_ctrl_cfg.get("db_write", True),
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
                "controller_net_id": _fire_ctrl_cfg.get("net_id", "192.168.20.56.1.1"),
                "dbWrite" : _fire_ctrl_cfg.get("db_write", True),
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



pyads_datatype_map = {
    'REAL' : pyads.PLCTYPE_REAL,
    'BOOL' : pyads.PLCTYPE_BOOL
}

previous_temperature_reading = 0
temperature_difference_trigger = 0.005
fan_trigger_temperature = 30
fan_mode = 0 #0- auto,1-manual
fan_status=0