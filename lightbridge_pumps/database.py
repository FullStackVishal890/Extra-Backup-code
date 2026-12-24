import logging
import mysql.connector
from datetime import datetime
import config_loader

logger = logging.getLogger("lightbridge_pumps.database")

config = config_loader.load_config()
_db_cfg = config["database"]

# Cloud database connection parameters
cloud_conn_params = config_loader.get_mysql_conn_params(_db_cfg["cloud"])

# Local database connection parameters
local_conn_params = config_loader.get_mysql_conn_params(_db_cfg["local"])

# Table names
local_table = _db_cfg["local"]["tables"]["pumps"]
cloud_table = _db_cfg["cloud"]["tables"]["pumps"]
alerts_table = _db_cfg["cloud"]["tables"]["alerts"]


def insert_record(data):
    mydb = None
    mycursor = None
    try:
        mydb = mysql.connector.connect(**cloud_conn_params)
        mycursor = mydb.cursor()

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sql = (
            f"INSERT INTO {cloud_table} "
            "(pump_id,pump_name,run_status,trip_status,dt,DP_status,actual_status) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)"
        )

        if 'run_status' in data:
            dp_status = False if data['id'] in ('boosterPump1', 'boosterPump2') else data.get('DP_status', False)
            val = (
                data['id'],
                data['name'],
                data['run_status'],
                data['trip_status'],
                timestamp,
                dp_status,
                data['actual_status'],
            )
        else:
            dp_status = (
                False
                if data['item_id'] in ('boosterPump1', 'boosterPump2')
                else data['parameters'].get('DPStatus', False)
            )
            val = (
                data['item_id'],
                data['item_name'],
                data['parameters']['RunStatus'],
                data['parameters']['TripStatus'],
                timestamp,
                dp_status,
                data['parameters']['ActualStatus'],
            )

        mycursor.execute(sql, val)
        mydb.commit()
        logger.info("%s record inserted into cloud table '%s'.", mycursor.rowcount, cloud_table)
    except Exception as exc:
        logger.error("Error while inserting data to the cloud database: %s", exc)
        local_insert_record(data)
    finally:
        if mycursor:
            mycursor.close()
        if mydb:
            mydb.close()


def local_insert_record(data):
    mydb = None
    mycursor = None
    try:
        mydb = mysql.connector.connect(**local_conn_params)
        mycursor = mydb.cursor()

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sql = (
            f"INSERT INTO {local_table} "
            "(pump_id,pump_name,run_status,trip_status,dt,DP_status,actual_status) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s)"
        )

        if 'run_status' in data:
            dp_status = False if data['id'] in ('boosterPump1', 'boosterPump2') else data.get('DP_status', False)
            val = (
                data['id'],
                data['name'],
                data['run_status'],
                data['trip_status'],
                timestamp,
                dp_status,
                data['actual_status'],
            )
        else:
            dp_status = (
                False
                if data['item_id'] in ('boosterPump1', 'boosterPump2')
                else data['parameters'].get('DPStatus', False)
            )
            val = (
                data['item_id'],
                data['item_name'],
                data['parameters']['RunStatus'],
                data['parameters']['TripStatus'],
                timestamp,
                dp_status,
                data['parameters']['ActualStatus'],
            )

        mycursor.execute(sql, val)
        mydb.commit()
        logger.info("%s record inserted locally into '%s'.", mycursor.rowcount, local_table)
    except Exception as exc:
        logger.error("Error while inserting data to the local database: %s", exc)
    finally:
        if mycursor:
            mycursor.close()
        if mydb:
            mydb.close()


def get_previous_em_records():
    mydb = None
    mycursor = None
    try:
        mydb = mysql.connector.connect(**cloud_conn_params)
        mycursor = mydb.cursor()

        sql = "SELECT kwh FROM quantum_electric_meters WHERE meter_id='em5' and kwh>0 ORDER BY id desc LIMIT 1"
        mycursor.execute(sql)
        x = mycursor.fetchall()
        em5PrevKwh = x[0][0]

        sql = "SELECT kwh FROM quantum_electric_meters WHERE meter_id='em6' and kwh>0 ORDER BY id desc LIMIT 1"
        mycursor.execute(sql)
        x = mycursor.fetchall()
        em6PrevKwh = x[0][0]

        sql = "SELECT kwh FROM quantum_electric_meters WHERE meter_id='em8' and kwh>0 ORDER BY id desc LIMIT 1"
        mycursor.execute(sql)
        x = mycursor.fetchall()
        em8PrevKwh = x[0][0]

        return [em5PrevKwh, em6PrevKwh, em8PrevKwh]
    except Exception as exc:
        logger.error("Error while retrieving em5,em6,em8 data from database: %s", exc)
        return [0, 0, 0]
    finally:
        if mycursor:
            mycursor.close()
        if mydb:
            mydb.close()


def insert_air_quality_record(data):
    mydb = None
    mycursor = None
    try:
        mydb = mysql.connector.connect(**cloud_conn_params)
        mycursor = mydb.cursor()

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sql = "INSERT INTO quantum_air_quality(loc,dt,temp,rh,co2,pm25,pm10,tvoc) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)"
        val = (data["id"], timestamp, data["temp"], data["rh"], data["co2"], data["pm25"], data["pm10"], data["tvoc"])
        mycursor.execute(sql, val)
        mydb.commit()
        return True
    except Exception as exc:
        logger.error("Error while inserting Air Quality data to the database: %s", exc)
        return False
    finally:
        if mycursor:
            mycursor.close()
        if mydb:
            mydb.close()


def transfer_and_delete_data(local_conn_params, cloud_conn_params, local_table, cloud_table):
    local_conn = None
    cloud_conn = None
    local_cursor = None
    cloud_cursor = None
    try:
        local_conn = mysql.connector.connect(**local_conn_params)
        local_cursor = local_conn.cursor()

        local_cursor.execute(f"SELECT COUNT(*) FROM {local_table}")
        record_count = local_cursor.fetchone()[0]

        if record_count == 0:
            logger.debug("No local records to transfer from '%s'.", local_table)
            return

        local_cursor.execute(f"SELECT * FROM {local_table}")
        rows = local_cursor.fetchall()

        cloud_conn = mysql.connector.connect(**cloud_conn_params)
        cloud_cursor = cloud_conn.cursor()

        column_names = [i[0] for i in local_cursor.description if i[0] != 'id']
        columns = ', '.join(column_names)
        placeholders = ', '.join(['%s'] * len(column_names))

        sql_insert_query = f"INSERT INTO {cloud_table} ({columns}) VALUES ({placeholders})"
        filtered_rows = [
            tuple(row[i] for i in range(len(row)) if local_cursor.description[i][0] != 'id')
            for row in rows
        ]
        cloud_cursor.executemany(sql_insert_query, filtered_rows)
        cloud_conn.commit()
        logger.info("%s records inserted into cloud database '%s'.", cloud_cursor.rowcount, cloud_table)

        local_cursor.execute(f"DELETE FROM {local_table}")
        local_conn.commit()
        logger.info("All records deleted from local table '%s'.", local_table)
    except mysql.connector.Error as error:
        logger.error("Error transferring local data to cloud: %s", error)
    finally:
        if local_cursor:
            local_cursor.close()
        if local_conn and local_conn.is_connected():
            local_conn.close()
        if cloud_cursor:
            cloud_cursor.close()
        if cloud_conn and cloud_conn.is_connected():
            cloud_conn.close()


def insert_pump_trip_alert(msg, level):
    mydb = None
    mycursor = None
    try:
        mydb = mysql.connector.connect(**cloud_conn_params)
        mycursor = mydb.cursor()

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sql = f"INSERT INTO {alerts_table} (dt,type,message,ack) VALUES (%s,%s,%s,%s)"
        val = (timestamp, level, msg, 0)
        mycursor.execute(sql, val)
        mydb.commit()
        logger.info("%s alert record inserted into '%s'.", mycursor.rowcount, alerts_table)
        return True
    except Exception as exc:
        logger.error("Error while inserting data to the alert table: %s", exc)
        return False
    finally:
        if mycursor:
            mycursor.close()
        if mydb:
            mydb.close()
