import pymongo
import datetime
from config_loader import get_config


def _get_collection():
    mongo_cfg = get_config()["mongo_database"]
    myclient = pymongo.MongoClient(mongo_cfg["uri"])
    mydb = myclient[mongo_cfg["database"]]
    return mydb[mongo_cfg["collection"]]


def insert_param_record(device_id, device_name, param_id, param_name, value, setpoint_low, setpoint_high, isAlarm):
    print("inserting record to local DB")
    mycol = _get_collection()

    dt = datetime.datetime.now()
    dt = f"{dt.year}-{dt.month}-{dt.day} {dt.hour}:{dt.minute}:{dt.second}"
    mydict = {
        "device_id": device_id,
        "device_name": device_name,
        "param_id": param_id,
        "param_name": param_name,
        "value": value,
        "dt": dt,
        "setpoint_low": setpoint_low,
        "setpoint_high": setpoint_high,
        "isAlarm": isAlarm,
    }
    x = mycol.insert_one(mydict)
    print(x.inserted_id)


def get_all_records():
    mycol = _get_collection()
    return mycol.find()


def delete_record_by_id(record_id):
    mycol = _get_collection()
    myquery = {"_id": record_id}
    mycol.delete_one(myquery)
    print("local record deleted._id:" + str(record_id))
