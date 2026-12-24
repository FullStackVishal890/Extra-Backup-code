import datetime
import logging
import pymongo
import config_loader

logger = logging.getLogger("lightbridge_pumps.database_mongo")

config = config_loader.load_config()
_mongo_cfg = config["database"]["mongo"]


def _get_collection():
    client = pymongo.MongoClient(_mongo_cfg["uri"])
    db = client[_mongo_cfg["database"]]
    return db[_mongo_cfg["collection"]]


def insert_param_record(device_id, device_name, param_id, param_name, value, setpoint_low, setpoint_high, isAlarm):
    logger.info("Inserting record to local MongoDB")
    mycol = _get_collection()

    dt = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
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
    logger.debug("Inserted MongoDB record id: %s", x.inserted_id)


def get_all_records():
    mycol = _get_collection()
    return mycol.find()


def delete_record_by_id(record_id):
    mycol = _get_collection()
    mycol.delete_one({"_id": record_id})
    logger.debug("Local MongoDB record deleted _id: %s", record_id)
