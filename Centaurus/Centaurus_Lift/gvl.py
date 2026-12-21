import json
# import pyads
from datetime import datetime
import os

client_id = 15
location_id=7
zone_id=11
zone_name=''

# controller_net_id="5.103.233.84.1.1"
controller_port = 851 # use 801 for tc2, use 851 for tc3
plc_val_prefix = '.' # use . for tc2, use .GVL for tc3

last_successful_bacnet_read = datetime.now()
bacnet_connection_status = True  # Track connection status
stale_data_alert_sent = False    # Prevent alert spam
STALE_DATA_THRESHOLD = 1800      # 30 minutes in seconds

# mqtt_broker_details = {
#     'server_url' : 'mqtt://fortuitous-optician.cloudmqtt.com',
#     'user' : 'geopcxoy',
#     'pass' : 'osn07Rx4Eu-C',
#     'port' : 1883,
#     'ssl_port' : 8883,
#     'websockets_port' : 443
# }
sendMqttData = False
force_background_refresh = False

# Load the shared config.json from parent folder


config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
with open(config_path, 'r') as f:
    config = json.load(f)

mqtt_broker_details = config['mqtt']

email_details = {
    'url' : 'https://l94nyfvaf3.execute-api.ap-south-1.amazonaws.com/v1/device_update_status',
    'username' : 'quantum_email_alerts_username',
    'password' : 'pwd_email_alerts_user'
}

parameter_list = [
    {
        "device_type": "lift",
        "mqtt_topic": "centaurusLift",
        "table": "centaurusLift",
        "frequency": 3600,
        "counter": 0,
        "wings": [
            {
                "wing": "A",
                "liftlobbies": [
                    # {
                    #     "liftlobby_name": "Fire Lift Lobby",
                    #     "lifts": [
                    #         {
                    #             "lift_name": "A Wing Fire Lift 57",
                    #             "params": [
                    #                 {
                    #                     "param_name": "HC.AFL5.FL57.A.ActualPosition",
                    #                     "bacnet_obj_type_name": "analog-value",
                    #                     "bacnet_obj_instance": 1,
                    #                     "MQTTVariableName": "HC.AFL5.FL57.A.ActualPosition",
                    #                     "lastStatus": None,
                    #                     "columnName": "Actual_Position",
                    #                     "lift_property": "ActualPosition"
                    #                 },
                    #                 {
                    #                     "param_name": "HC.AFL5.FL57.A.Deck0.CarLoad",
                    #                     "bacnet_obj_type_name": "analog-value",
                    #                     "bacnet_obj_instance": 2,
                    #                     "MQTTVariableName": "HC.AFL5.FL57.A.Deck0.CarLoad",
                    #                     "lastStatus": None,
                    #                     "columnName": "Car_Load",
                    #                     "lift_property": "CarLoad"
                    #                 },
                    #                 {
                    #                     "param_name": "HC.AFL5.FL57.A.Deck0.DoorMode.Side1",
                    #                     "bacnet_obj_type_name": "analog-value",
                    #                     "bacnet_obj_instance": 3,
                    #                     "MQTTVariableName": "HC.AFL5.FL57.A.Deck0.DoorMode.Side1",
                    #                     "lastStatus": None,
                    #                     "columnName": "Door_Mode",
                    #                     "lift_property": "DoorMode.Side1"
                    #                 },
                    #                 {
                    #                     "param_name": "HC.AFL5.FL57.A.LiftMode",
                    #                     "bacnet_obj_type_name": "analog-value",
                    #                     "bacnet_obj_instance": 4,
                    #                     "MQTTVariableName": "HC.AFL5.FL57.A.LiftMode",
                    #                     "lastStatus": None,
                    #                     "columnName": "Lift_Mode",
                    #                     "lift_property": "LiftMode"
                    #                 },
                    #                 {
                    #                     "param_name": "HC.AFL5.FL57.A.MovingDirection",
                    #                     "bacnet_obj_type_name": "analog-value",
                    #                     "bacnet_obj_instance": 5,
                    #                     "MQTTVariableName": "HC.AFL5.FL57.A.MovingDirection",
                    #                     "lastStatus": None,
                    #                     "columnName": "Moving_Direction",
                    #                     "lift_property": "MovingDirection"
                    #                 }
                    #             ]
                    #         }
                    #     ]
                    # },
                    {
                        "liftlobby_name": "Low Rise Lobby AA to AH",
                        "lifts": [
                            {
                                "lift_name": "A Low Rise Lift A",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.A.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 6,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.A.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.A.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 7,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.A.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.A.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 8,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.A.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.A.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 9,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.A.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.A.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 10,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.A.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift B",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.B.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 11,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.B.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.B.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 12,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.B.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.B.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 13,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.B.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.B.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 14,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.B.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.B.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 15,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.B.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift C",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.C.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 16,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.C.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.C.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 17,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.C.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.C.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 18,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.C.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.C.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 19,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.C.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.C.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 20,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.C.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift D",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.D.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 21,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.D.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.D.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 22,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.D.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.D.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 23,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.D.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.D.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 24,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.D.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.D.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 25,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.D.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift E",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.E.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 26,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.E.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.E.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 27,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.E.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.E.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 28,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.E.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.E.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 29,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.E.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.E.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 30,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.E.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift F",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.F.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 31,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.F.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.F.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 32,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.F.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.F.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 33,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.F.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.F.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 34,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.F.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.F.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 35,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.F.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift G",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.G.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 36,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.G.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.G.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 37,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.G.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.G.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 38,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.G.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.G.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 39,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.G.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.G.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 40,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.G.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Low Rise Lift H",
                                "params": [
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.H.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 41,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.H.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.H.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 42,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.H.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.H.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 43,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.H.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.H.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 44,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.H.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ALowrise.AAtoAH1.H.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 45,
                                        "MQTTVariableName": "HC.ALowrise.AAtoAH1.H.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "Parking Lobby APL1 to APL28",
                        "lifts": [
                            {
                                "lift_name": "A Parking Lift A",
                                "params": [
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.A.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 46,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.A.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.A.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 47,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.A.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.A.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 48,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.A.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.A.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 49,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.A.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.A.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 50,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.A.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Parking Lift B",
                                "params": [
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.B.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 51,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.B.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.B.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 52,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.B.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AParking.APL1toAPL28.B.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 53,
                                        "MQTTVariableName": "HC.AParking.APL1toAPL28.B.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "Service Lift Lobby SL1 to SL25",
                        "lifts": [
                            {
                                "lift_name": "A Service Lift 1",
                                "params": [
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL1.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 54,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL1.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL1.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 55,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL1.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL1.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 56,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL1.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL1.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 57,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL1.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL1.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 58,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL1.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A Service Lift 2",
                                "params": [
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL2.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 59,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL2.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL2.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 60,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL2.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL2.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 61,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL2.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL2.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 62,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL2.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.ASL1toASL2.SL1toSL25.SL2.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 63,
                                        "MQTTVariableName": "HC.ASL1toASL2.SL1toSL25.SL2.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "High Rise Lobby I to P",
                        "lifts": [
                            {
                                "lift_name": "A High Rise Lift I",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.I.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 64,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.I.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.I.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 65,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.I.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.I.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 66,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.I.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.I.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 67,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.I.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.I.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 68,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.I.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift J",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.J.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 69,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.J.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.J.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 70,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.J.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.J.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 71,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.J.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.J.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 72,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.J.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.J.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 73,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.J.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift L",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.L.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 74,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.L.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.L.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 75,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.L.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.L.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 76,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.L.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.L.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 77,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.L.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.L.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 78,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.L.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift M",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.M.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 79,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.M.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.M.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 80,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.M.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.M.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 81,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.M.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.M.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 82,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.M.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.M.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 83,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.M.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift N",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.N.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 84,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.N.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.N.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 85,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.N.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.N.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 86,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.N.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.N.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 87,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.N.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.N.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 88,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.N.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift O",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.O.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 89,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.O.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.O.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 90,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.O.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.O.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 91,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.O.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.O.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 92,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.O.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.O.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 93,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.O.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "A High Rise Lift P",
                                "params": [
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.P.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 94,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.P.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.P.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 95,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.P.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.P.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 96,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.P.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.P.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 97,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.P.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.AwingHighrise.AItoAP2.P.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 98,
                                        "MQTTVariableName": "HC.AwingHighrise.AItoAP2.P.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            {
                "wing": "B",
                "liftlobbies": [
                    {
                        "liftlobby_name": "Low Rise Lobby BA to BH",
                        "lifts": [
                            {
                                "lift_name": "B Low Rise Lift A",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.A.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 99,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.A.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.A.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 100,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.A.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.A.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 101,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.A.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.A.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 102,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.A.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.A.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 103,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.A.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift B",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.B.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 104,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.B.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.B.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 105,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.B.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.B.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 106,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.B.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.B.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 107,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.B.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.B.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 108,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.B.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift C",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 109,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 110,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 111,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.DriveMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 112,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.DriveMode",
                                        "lastStatus": None,
                                        "columnName": "Drive_Mode",
                                        "lift_property": "DriveMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 113,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.C.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 114,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.C.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift D",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.D.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 115,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.D.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.D.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 116,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.D.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.D.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 117,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.D.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.D.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 118,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.D.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift E",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.E.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 119,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.E.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.E.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 120,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.E.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.E.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 121,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.E.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.E.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 122,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.E.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.E.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 123,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.E.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift F",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.F.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 124,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.F.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.F.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 125,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.F.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.F.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 126,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.F.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.F.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 127,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.F.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.F.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 128,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.F.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift G",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.G.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 129,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.G.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.G.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 130,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.G.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.G.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 131,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.G.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.G.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 132,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.G.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.G.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 133,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.G.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Low Rise Lift H",
                                "params": [
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.H.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 134,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.H.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.H.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 135,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.H.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.H.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 136,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.H.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.H.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 137,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.H.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BLowrise.BAtoBH4.H.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 138,
                                        "MQTTVariableName": "HC.BLowrise.BAtoBH4.H.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "Service Lift Lobby SL1 to SL29",
                        "lifts": [
                            {
                                "lift_name": "B Service Lift 1",
                                "params": [
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL1.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 139,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL1.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL1.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 140,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL1.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL1.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 141,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL1.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL1.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 142,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL1.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL1.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 143,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL1.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Service Lift 2",
                                "params": [
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL2.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 144,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL2.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL2.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 145,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL2.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL2.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 146,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL2.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL2.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 147,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL2.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.BSL1toBSL2.SL1toSL29.SL2.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 148,
                                        "MQTTVariableName": "HC.BSL1toBSL2.SL1toSL29.SL2.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "B Wing Fire Lift",
                        "lifts": [
                            {
                                "lift_name": "B Wing Fire Lift 412",
                                "params": [
                                    {
                                        "param_name": "HC.Bwing.FL412.A.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 149,
                                        "MQTTVariableName": "HC.Bwing.FL412.A.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.Bwing.FL412.A.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 150,
                                        "MQTTVariableName": "HC.Bwing.FL412.A.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.Bwing.FL412.A.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 151,
                                        "MQTTVariableName": "HC.Bwing.FL412.A.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.Bwing.FL412.A.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 152,
                                        "MQTTVariableName": "HC.Bwing.FL412.A.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.Bwing.FL412.A.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 153,
                                        "MQTTVariableName": "HC.Bwing.FL412.A.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "High Rise Lobby I to P",
                        "lifts": [
                            {
                                "lift_name": "B High Rise Lift I",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.I.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 154,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.I.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.I.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 155,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.I.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.I.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 156,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.I.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.I.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 157,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.I.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.I.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 158,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.I.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift J",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.J.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 159,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.J.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.J.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 160,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.J.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.J.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 161,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.J.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.J.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 162,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.J.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.J.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 163,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.J.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift K",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.K.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 164,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.K.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.K.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 165,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.K.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.K.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 166,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.K.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.K.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 167,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.K.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.K.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 168,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.K.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift L",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.L.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 169,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.L.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.L.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 170,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.L.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.L.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 171,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.L.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.L.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 172,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.L.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.L.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 173,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.L.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift M",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.M.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 174,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.M.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.M.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 175,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.M.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.M.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 176,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.M.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.M.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 177,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.M.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.M.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 178,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.M.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift N",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.N.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 179,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.N.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.N.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 180,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.N.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.N.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 181,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.N.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.N.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 182,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.N.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.N.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 183,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.N.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift O",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.O.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 184,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.O.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.O.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 185,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.O.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.O.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 186,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.O.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.O.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 187,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.O.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.O.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 188,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.O.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B High Rise Lift P",
                                "params": [
                                    {
                                        "param_name": "HC.highrise.BItoBP3.P.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 189,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.P.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.P.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 190,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.P.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.P.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 191,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.P.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.P.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 192,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.P.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.highrise.BItoBP3.P.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 193,
                                        "MQTTVariableName": "HC.highrise.BItoBP3.P.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "liftlobby_name": "Parking Lobby BPL1 to BPL213",
                        "lifts": [
                            {
                                "lift_name": "B Parking Lift A",
                                "params": [
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.A.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 194,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.A.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.A.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 195,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.A.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.A.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 196,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.A.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.A.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 197,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.A.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.A.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 198,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.A.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            },
                            {
                                "lift_name": "B Parking Lift B",
                                "params": [
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.B.ActualPosition",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 199,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.B.ActualPosition",
                                        "lastStatus": None,
                                        "columnName": "Actual_Position",
                                        "lift_property": "ActualPosition"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.B.Deck0.CarLoad",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 200,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.B.Deck0.CarLoad",
                                        "lastStatus": None,
                                        "columnName": "Car_Load",
                                        "lift_property": "CarLoad"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.B.Deck0.DoorMode.Side1",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 201,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.B.Deck0.DoorMode.Side1",
                                        "lastStatus": None,
                                        "columnName": "Door_Mode",
                                        "lift_property": "DoorMode.Side1"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.B.LiftMode",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 202,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.B.LiftMode",
                                        "lastStatus": None,
                                        "columnName": "Lift_Mode",
                                        "lift_property": "LiftMode"
                                    },
                                    {
                                        "param_name": "HC.Parking.BPL1toBPL213.B.MovingDirection",
                                        "bacnet_obj_type_name": "analog-value",
                                        "bacnet_obj_instance": 203,
                                        "MQTTVariableName": "HC.Parking.BPL1toBPL213.B.MovingDirection",
                                        "lastStatus": None,
                                        "columnName": "Moving_Direction",
                                        "lift_property": "MovingDirection"
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        ]
    }
]


current_lift_state = {
    "device_type": "lift",
    "timestamp": datetime.now().isoformat(),
    "source": "live-bacnet",
    "data": []  # Will contain wings data structure
}

def initialize_current_state():
    """Initialize the current state object from parameter_list structure"""
    global current_lift_state
    
    wings_data = []
    
    # Assuming parameter_list[0] contains the device
    if parameter_list and len(parameter_list) > 0:
        for wing in parameter_list[0].get("wings", []):
            wing_obj = {
                "wing": wing["wing"],
                "liftlobbies": []
            }
            
            for lobby in wing.get("liftlobbies", []):
                lobby_obj = {
                    "liftlobby_name": lobby["liftlobby_name"],
                    "lifts": []
                }
                
                for lift in lobby.get("lifts", []):
                    lift_obj = {
                        "lift_name": lift["lift_name"],
                        "params": {},
                        "timestamp": datetime.now().isoformat()
                    }
                    
                    # Initialize params with None values
                    for param in lift.get("params", []):
                        lift_obj["params"][param["lift_property"]] = None
                    
                    lobby_obj["lifts"].append(lift_obj)
                
                wing_obj["liftlobbies"].append(lobby_obj)
            
            wings_data.append(wing_obj)
    
    current_lift_state["data"] = wings_data
    current_lift_state["timestamp"] = datetime.now().isoformat()
    
    print("Current lift state initialized")

def update_lift_param(lift_name, param_property, value):
    """Update a specific parameter in the current state"""
    global current_lift_state
    
    for wing in current_lift_state["data"]:
        for lobby in wing["liftlobbies"]:
            for lift in lobby["lifts"]:
                if lift["lift_name"] == lift_name:
                    if param_property in lift["params"]:
                        lift["params"][param_property] = value
                        lift["timestamp"] = datetime.now().isoformat()
                        return True
    return False

def get_current_state():
    """Get the current lift state with updated timestamp"""
    global current_lift_state
    current_lift_state["timestamp"] = datetime.now().isoformat()
    return current_lift_state

# pyads_datatype_map = {
#     'REAL' : pyads.PLCTYPE_REAL,
#     'BOOL' : pyads.PLCTYPE_BOOL
# }

previous_temperature_reading = 0
temperature_difference_trigger = 0.005
fan_trigger_temperature = 30
fan_mode = 0 #0- auto,1-manual
fan_status=0