import logging
import mysql.connector
import config_loader
import gvl
import database_mongo as local_db

logger = logging.getLogger("lightbridge_pumps.aws_sync")

config = config_loader.load_config()
_aws_rds_cfg = config["aws"]["rds"]
aws_conn_params = config_loader.get_mysql_conn_params(_aws_rds_cfg)
aws_table = _aws_rds_cfg.get("table", "server_monitoring")


def sync_records():
    aws_db = None
    mycursor = None
    try:
        aws_db = mysql.connector.connect(**aws_conn_params)
        mycursor = aws_db.cursor()

        records = local_db.get_all_records()
        logger.info("Syncing local MongoDB records with AWS RDS table '%s'", aws_table)

        for x in records:
            record_id = x['_id']
            sql = (
                f"INSERT INTO {aws_table} "
                "(client_id,zone_id,device_id,device_name,param_id,param_name,value,dt,setpoint_low,setpoint_high,isAlarm) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"
            )
            val = (
                gvl.client_id,
                gvl.zone_id,
                x['device_id'],
                x['device_name'],
                x['param_id'],
                x['param_name'],
                x['value'],
                x['dt'],
                x['setpoint_low'],
                x['setpoint_high'],
                x['isAlarm'],
            )
            mycursor.execute(sql, val)
            aws_db.commit()
            logger.info("%s record inserted into AWS RDS.", mycursor.rowcount)

            local_db.delete_record_by_id(record_id)
    except mysql.connector.Error as err:
        logger.error("Error while connecting and inserting data into AWS database: %s", err)
    finally:
        if mycursor:
            mycursor.close()
        if aws_db and aws_db.is_connected():
            aws_db.close()
