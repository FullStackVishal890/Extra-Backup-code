# database.py
import mysql.connector
from datetime import datetime, timedelta
import asyncio
from mysql.connector import pooling
import gvl
import json
import os



CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
with open(CONFIG_PATH, 'r') as f:
    config = json.load(f)

DB_CONFIG = {
    "host": config["database"]["host"],
    "port": config["database"].get("port", 3306),
    "user": config["database"]["user"],
    "password": config["database"]["password"],
    "database": config["database"]["database"],
    "pool_name": "lift_pool",
    "pool_size": 5,
    "autocommit": False
}

class LiftDatabase:
    def __init__(self):
        self.connection_pool = None
        self.connection = None
        self.cursor = None
        self.batch_buffer = []
        self.BATCH_SIZE = 50
        self.init_connection_pool()
        self.create_table_if_not_exists()
    
    def init_connection_pool(self):
        """Create a connection pool"""
        try:
            if not self.connection_pool:
                self.connection_pool = mysql.connector.pooling.MySQLConnectionPool(**DB_CONFIG)
                print("✅ Database connection pool created")
            # Get initial connection
            self.get_connection()
        except Exception as e:
            print(f"❌ Database connection pool failed: {e}")
            self.connection_pool = None
    
    def get_connection(self):
        """Get connection from pool"""
        if self.connection_pool:
            try:
                if self.connection is None or not self.connection.is_connected():
                    self.connection = self.connection_pool.get_connection()
                    self.cursor = self.connection.cursor()
                    print("✅ Database connection acquired")
            except Exception as e:
                print(f"Error getting connection: {e}")
                self.connection = None
                self.cursor = None
    
    def ensure_connection(self):
        """Ensure we have an active connection"""
        if self.connection is None or not self.connection.is_connected():
            self.get_connection()
    
    def create_table_if_not_exists(self):
        """Create centaurus_Lifts table if it doesn't exist"""
        self.ensure_connection()
        if not self.connection:
            print("Cannot create table: No database connection")
            return
        
        try:
            create_table_query = """
            CREATE TABLE IF NOT EXISTS centaurus_Lifts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                lift_name VARCHAR(100) NOT NULL,
                lift_mode INT,
                dt DATETIME NOT NULL,
                INDEX idx_lift_name (lift_name),
                INDEX idx_dt (dt)
            )
            """
            self.cursor.execute(create_table_query)
            self.connection.commit()
            print("✅ Table 'centaurus_Lifts' ready")
        except Exception as e:
            print(f"Error creating table: {e}")
    
    def add_to_batch(self, lift_name, lift_mode):
        """Add a record to batch buffer"""
        current_time = datetime.now()
        self.batch_buffer.append((lift_name, lift_mode, current_time))
        
        if len(self.batch_buffer) >= self.BATCH_SIZE:
            self.flush_batch()
    
    def flush_batch(self):
        """Insert all buffered records in a single batch operation"""
        if not self.batch_buffer:
            return
        
        self.ensure_connection()
        if not self.connection:
            print("Cannot flush batch: No database connection")
            return
        
        try:
            insert_query = """
            INSERT INTO centaurus_Lifts (lift_name, lift_mode, dt)
            VALUES (%s, %s, %s)
            """
            
            self.cursor.executemany(insert_query, self.batch_buffer)
            self.connection.commit()
            print(f"✅ Batch inserted {len(self.batch_buffer)} records")
            
            self.batch_buffer.clear()
            
        except Exception as e:
            print(f"Error in batch insert: {e}")
            try:
                self.connection.rollback()
            except:
                pass
    
    def insert_lift_data(self, lift_name, lift_mode):
        """Insert a single lift's data on mode change"""
        # Don't insert None values
        if lift_mode is None:
            return
        self.add_to_batch(lift_name, lift_mode)
        print(f"📊 Queued for DB on mode change: {lift_name} | Mode: {lift_mode}")
    
    def insert_all_lifts_data(self, lifts_data):
        """Insert data for all lifts at once (10-minute snapshot)"""
        if not lifts_data:
            print("No lift data to insert")
            return False
        
        self.ensure_connection()
        if not self.connection:
            print("Cannot insert: No database connection")
            return False
        
        try:
            insert_query = """
            INSERT INTO centaurus_Lifts (lift_name, lift_mode, dt)
            VALUES (%s, %s, %s)
            """
            current_time = datetime.now()
            # Filter out None values
            data_to_insert = [(lift_name, lift_mode if lift_mode is not None else -99, current_time) 
                            for lift_name, lift_mode in lifts_data]
            
            self.cursor.executemany(insert_query, data_to_insert)
            self.connection.commit()
            print(f"📊 10-min batch insert: {len(lifts_data)} lifts at {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
            return True
            
        except Exception as e:
            print(f"Error in hourly bulk insert: {e}")
            try:
                self.connection.rollback()
            except:
                pass
            return False
    
    def get_current_lift_modes(self):
        """Get current lift_mode for all lifts from gvl"""
        try:
            lifts_data = []
            
            for device in gvl.parameter_list:
                for wing in device.get("wings", []):
                    for lobby in wing.get("liftlobbies", []):
                        for lift in lobby.get("lifts", []):
                            lift_name = lift["lift_name"]
                            lift_mode_value = None
                            
                            for param in lift.get("params", []):
                                if "LiftMode" in param.get("param_name", ""):
                                    lift_mode_value = param.get("lastStatus")
                                    break
                            
                            lifts_data.append((lift_name, lift_mode_value))
            
            return lifts_data
        except Exception as e:
            print(f"Error getting lift modes: {e}")
            return []
    
    def force_flush(self):
        """Force flush any pending batch inserts"""
        self.flush_batch()
    
    def close(self):
        """Close database connection properly"""
        self.force_flush()
        
        if self.cursor:
            self.cursor.close()
        if self.connection and self.connection.is_connected():
            self.connection.close()
            print("Database connection closed")

# Global database instance
db_instance = None

def get_db():
    """Get or create single database instance"""
    global db_instance
    if db_instance is None:
        db_instance = LiftDatabase()
    return db_instance

async def hourly_lifts_data_insertion():
    """Insert lift data to database every 10 minutes"""
    db = get_db()
    last_insertion_minute = -1
    
    while True:
        try:
            dt = datetime.now()
            current_minute = dt.minute
            
            if current_minute % 10 == 0 and current_minute != last_insertion_minute:
                print(f"📊 Starting 10-minute batch collection at {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Use gvl.parameter_list directly
                lifts_batch_data = []
                
                for device in gvl.parameter_list:
                    for wing in device.get("wings", []):
                        for lobby in wing.get("liftlobbies", []):
                            for lift in lobby.get("lifts", []):
                                lift_name = lift["lift_name"]
                                for param in lift.get("params", []):
                                    if "LiftMode" in param.get("param_name", ""):
                                        current_value = param.get("lastStatus")
                                        lifts_batch_data.append((lift_name, current_value if current_value is not None else -99))
                                        break
                
                if lifts_batch_data:
                    success = db.insert_all_lifts_data(lifts_batch_data)
                    if success:
                        last_insertion_minute = current_minute
                        print(f"✅ 10-minute batch completed: {len(lifts_batch_data)} records")
                    else:
                        print("❌ 10-minute batch insertion failed")
                
                await asyncio.sleep(60)  # Wait 1 minute to avoid double insert
            else:
                await asyncio.sleep(30)
                
        except Exception as e:
            print(f"Error in 10-minute insertion: {e}")
            await asyncio.sleep(30)

def flush_pending_records():
    """Utility function to manually flush any pending records"""
    db = get_db()
    db.force_flush()




# import mysql.connector
# from datetime import datetime, timedelta
# import asyncio
# from mysql.connector import pooling
# import gvl

# # Database configuration
# DB_CONFIG = {
#     "host": "claypot-db-instance.ci3ywfy1btrn.ap-south-1.rds.amazonaws.com",
#     "user": "claypot_db_user",
#     "password": "Claypot#2202$",
#     "database": "centaurus_db",
#     "pool_name": "lift_pool",
#     "pool_size": 1,  # Single connection for all operations
#     "autocommit": False  # Manual commit for batch operations
# }

# class LiftDatabase:
#     def __init__(self):
#         self.connection_pool = None
#         self.connection = None
#         self.cursor = None
#         self.batch_buffer = []  # Buffer for batch inserts
#         self.BATCH_SIZE = 50  # Insert after 50 records or on flush
#         self.init_connection_pool()
#         self.create_table_if_not_exists()
    
#     def init_connection_pool(self):
#         """Create a connection pool (single connection)"""
#         try:
#             self.connection_pool = mysql.connector.pooling.MySQLConnectionPool(**DB_CONFIG)
#             print("✅ Database connection pool created")
#             # Get the initial connection
#             self.get_connection()
#         except Exception as e:
#             print(f"❌ Database connection pool failed: {e}")
#             self.connection_pool = None
    
#     def get_connection(self):
#         """Get connection from pool (reuses same connection)"""
#         if self.connection_pool:
#             try:
#                 if self.connection is None or not self.connection.is_connected():
#                     self.connection = self.connection_pool.get_connection()
#                     self.cursor = self.connection.cursor()
#                     print("✅ Database connection acquired")
#             except Exception as e:
#                 print(f"Error getting connection: {e}")
#                 self.connection = None
#                 self.cursor = None
    
#     def ensure_connection(self):
#         """Ensure we have an active connection"""
#         if self.connection is None or not self.connection.is_connected():
#             self.get_connection()
    
#     def create_table_if_not_exists(self):
#         """Create centaurus_Lifts table if it doesn't exist"""
#         self.ensure_connection()
#         if not self.connection:
#             print("Cannot create table: No database connection")
#             return
        
#         try:
#             create_table_query = """
#             CREATE TABLE IF NOT EXISTS centaurus_Lifts (
#                 id INT AUTO_INCREMENT PRIMARY KEY,
#                 lift_name VARCHAR(100) NOT NULL,
#                 lift_mode INT,
#                 dt DATETIME NOT NULL,
#                 INDEX idx_lift_name (lift_name),
#                 INDEX idx_dt (dt)
#             )
#             """
#             self.cursor.execute(create_table_query)
#             self.connection.commit()
#             print("✅ Table 'centaurus_Lifts' ready")
#         except Exception as e:
#             print(f"Error creating table: {e}")
    
#     def add_to_batch(self, lift_name, lift_mode):
#         """Add a record to batch buffer for later insertion"""
#         current_time = datetime.now()
#         self.batch_buffer.append((lift_name, lift_mode, current_time))
        
#         # Auto-flush when batch reaches size limit
#         if len(self.batch_buffer) >= self.BATCH_SIZE:
#             self.flush_batch()
    
#     def flush_batch(self):
#         """Insert all buffered records in a single batch operation"""
#         if not self.batch_buffer:
#             return
        
#         self.ensure_connection()
#         if not self.connection:
#             print("Cannot flush batch: No database connection")
#             return
        
#         try:
#             insert_query = """
#             INSERT INTO centaurus_Lifts (lift_name, lift_mode, dt)
#             VALUES (%s, %s, %s)
#             """
            
#             # Execute batch insert
#             self.cursor.executemany(insert_query, self.batch_buffer)
#             self.connection.commit()
#             print(f"✅ Batch inserted {len(self.batch_buffer)} records to database")
            
#             # Clear buffer after successful insert
#             self.batch_buffer.clear()
            
#         except Exception as e:
#             print(f"Error in batch insert: {e}")
#             try:
#                 self.connection.rollback()
#             except:
#                 pass
    
#     def insert_lift_data(self, lift_name, lift_mode):
#         """
#         Insert a single lift's data (uses batching internally)
#         This is for mode-change events - they get batched together
#         """
#         self.add_to_batch(lift_name, lift_mode)
#         print(f"📊 Queued for batch: {lift_name} | Mode: {lift_mode}")
    
#     def insert_all_lifts_data(self, lifts_data):
#         """
#         Insert data for all lifts at once (bulk batch insert)
#         lifts_data: list of tuples [(lift_name, lift_mode), ...]
#         This is for hourly snapshots - inserts all at once
#         """
#         self.ensure_connection()
#         if not self.connection:
#             return False
        
#         if not lifts_data:
#             print("No lift data to insert")
#             return False
        
#         try:
#             insert_query = """
#             INSERT INTO centaurus_Lifts (lift_name, lift_mode, dt)
#             VALUES (%s, %s, %s)
#             """
#             current_time = datetime.now()
#             data_to_insert = [(lift_name, lift_mode, current_time) for lift_name, lift_mode in lifts_data]
            
#             # Single batch insert for all lifts
#             self.cursor.executemany(insert_query, data_to_insert)
#             self.connection.commit()
#             print(f"📊 Hourly batch insert: {len(lifts_data)} lifts recorded at {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
#             return True
            
#         except Exception as e:
#             print(f"Error in hourly bulk insert: {e}")
#             try:
#                 self.connection.rollback()
#             except:
#                 pass
#             return False
    
#     def get_current_lift_modes(self):
#         """Get current lift_mode for all lifts from gvl"""
#         try:
#             import gvl
#             lifts_data = []
            
#             for device in gvl.parameter_list:
#                 for wing in device.get("wings", []):
#                     for lobby in wing.get("liftlobbies", []):
#                         for lift in lobby.get("lifts", []):
#                             lift_name = lift["lift_name"]
#                             lift_mode_value = None
                            
#                             # Find LiftMode parameter
#                             for param in lift.get("params", []):
#                                 if "LiftMode" in param.get("param_name", ""):
#                                     lift_mode_value = param.get("lastStatus")
#                                     break
                            
#                             if lift_mode_value is not None:
#                                 lifts_data.append((lift_name, lift_mode_value))
#                             else:
#                                 lifts_data.append((lift_name, None))
            
#             return lifts_data
#         except Exception as e:
#             print(f"Error getting lift modes from gvl: {e}")
#             return []
    
#     def force_flush(self):
#         """Force flush any pending batch inserts"""
#         self.flush_batch()
    
#     def close(self):
#         """Close database connection properly"""
#         # Flush any remaining records before closing
#         self.force_flush()
        
#         if self.cursor:
#             self.cursor.close()
#         if self.connection and self.connection.is_connected():
#             self.connection.close()
#             print("Database connection closed")

# # Global database instance (singleton)
# db_instance = None

# def get_db():
#     """Get or create single database instance (reuses same connection)"""
#     global db_instance
#     if db_instance is None:
#         db_instance = LiftDatabase()
#     return db_instance

# async def hourly_lifts_data_insertion():
#     """Insert lift data to database every 10 minutes using batch insertion"""
#     db = get_db()
#     last_insertion_minute = -1
    
#     while True:
#         try:
#             dt = datetime.now()
#             current_minute = dt.minute
            
#             if current_minute % 10 == 0 and current_minute != last_insertion_minute:
#                 print(f"📊 Starting 10-minute batch collection at {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                
#                 # Collect all lift modes
#                 lifts_batch_data = []
                
#                 for device in gvl.parameter_list:
#                     for wing in device.get("wings", []):
#                         for lobby in wing.get("liftlobbies", []):
#                             for lift in lobby.get("lifts", []):
#                                 lift_name = lift["lift_name"]
#                                 for param in lift.get("params", []):
#                                     if "LiftMode" in param.get("param_name", ""):
#                                         current_value = param.get("lastStatus")
#                                         lifts_batch_data.append((lift_name, current_value if current_value is not None else -99))
#                                         break  # Found LiftMode
                
#                 # Single batch insert for all lifts
#                 if lifts_batch_data:
#                     db.insert_all_lifts_data(lifts_batch_data)
#                     # Optionally force flush if you want immediate commit
#                     # db.force_flush()
                
#                 last_insertion_minute = current_minute
                
#                 # Wait 1 minute to avoid multiple inserts in same minute window
#                 await asyncio.sleep(60)
#             else:
#                 # Wait until next check
#                 await asyncio.sleep(30)
                
#         except Exception as e:
#             print(f"Error in 10-minute insertion: {e}")
#             await asyncio.sleep(30)


# def flush_pending_records():
#     """Utility function to manually flush any pending records"""
#     db = get_db()
#     db.force_flush()