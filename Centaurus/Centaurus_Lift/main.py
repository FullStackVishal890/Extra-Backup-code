############################################################################################################################################
# import pyads
import threading
import mqtt_service as mqtt
import json
import gvl
import asyncio
import BAC0
import sys, os
import time
from datetime import datetime, timedelta
import database as db

sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'telegram'))

try:
    print("will try to import telegram")
    import telegram_send_message
except Exception as e:
    print("Telegram Exception:")
    print(e)
    print("telegram exception ended")

# Global variables
lifts_in_fault = []
fault_list_email_sent = False
target_ip = "172.30.5.52"
previous_fault_list = []

# Initialize the current state
gvl.initialize_current_state()

# Database tracking
previous_lift_modes = {}


async def update_single_bacnet_point(param, lift_name):
    """Update a single BACnet point and store in current state"""
    try:
        async with BAC0.start(ip="172.30.5.109/24") as bacnet:
            obj_type = param.get("bacnet_obj_type_name")
            obj_instance = param.get("bacnet_obj_instance")
            param_name = param.get("param_name")
            lift_property = param.get("lift_property")
            
            # Read the value
            if "LiftMode" in param_name:
                current_value = param.get("lastStatus")
                param["lastValue"] = current_value
                fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
                param["lastStatus"] = fresh_value
            else:
                fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
                param["lastStatus"] = fresh_value
            
            # Update the current state with the new value
            if fresh_value is not None:
                gvl.update_lift_param(lift_name, lift_property, fresh_value)
            
            return fresh_value
            
    except Exception as e:
        print(f"Error updating {param.get('param_name', 'unknown')}: {e}")
        return None


async def continuous_bacnet_monitor():
    """Continuous BACnet monitoring with incremental updates"""
    
    print("Starting continuous BACnet monitoring...")
    
    # Collect all points for incremental updates
    all_points = []
    for device in gvl.parameter_list:
        for wing in device.get("wings", []):
            for lobby in wing.get("liftlobbies", []):
                for lift in lobby.get("lifts", []):
                    lift_name = lift["lift_name"]
                    for param in lift.get("params", []):
                        all_points.append((param, lift_name))
    
    print(f"Total BACnet points to monitor: {len(all_points)}")
    point_index = 0
    
    while True:
        try:
            current_time = datetime.now()
            
            # Check for MQTT request - respond with current data
            if gvl.sendMqttData:
                print("MQTT request detected - sending data")
                await send_lift_data_via_mqtt()
                gvl.sendMqttData = False
                continue
            
            # Regular incremental update (one point at a time)
            param, lift_name = all_points[point_index]
            await update_single_bacnet_point(param, lift_name)
            
            # Check for lift mode changes after each update
            check_lift_mode_changes()
            
            # Move to next point
            point_index = (point_index + 1) % len(all_points)
            
            # Small delay between updates
            await asyncio.sleep(0.2)
            
        except Exception as e:
            print(f"Error in BACnet monitor: {e}")
            await asyncio.sleep(1)


def check_lift_mode_changes():
    """Check for LiftMode changes, update fault list, and send smart notifications"""
    global lifts_in_fault, fault_list_email_sent, previous_fault_list
    
    current_fault_lifts = []
    fault_list_changed = False
    added_lifts = []
    removed_lifts = []
    
    # First, collect all current lift modes
    for device in gvl.parameter_list:
        for wing in device.get("wings", []):
            for lobby in wing.get("liftlobbies", []):
                for lift in lobby.get("lifts", []):
                    lift_name = lift["lift_name"]
                    
                    for param in lift.get("params", []):
                        if "LiftMode" in param.get("param_name", ""):
                            current_value = param.get("lastStatus")
                            last_value = param.get("lastValue")
                            
                            # Check if value has changed
                            if last_value is not None and current_value is not None and current_value != last_value:
                                print(f"🔄 LiftMode changed for {lift_name}: {last_value} → {current_value}")
                                gvl.sendMqttData = True
                                fault_list_changed = True
                                
                                # Insert to database on mode change
                                db.get_db().insert_lift_data(lift_name, current_value)
                                
                                # Update lastValue
                                param["lastValue"] = current_value
                            
                            # Initialize lastValue if None (first run)
                            elif last_value is None and current_value is not None:
                                param["lastValue"] = current_value
                            
                            # Add to current fault list if in fault mode (value 1 indicates fault)
                            if current_value == 1:
                                current_fault_lifts.append(lift_name)
    
    # Compare with previous fault list to find changes
    current_fault_set = set(current_fault_lifts)
    previous_fault_set = set(previous_fault_list)
    
    # Find added and removed lifts
    added_lifts = list(current_fault_set - previous_fault_set)
    removed_lifts = list(previous_fault_set - current_fault_set)
    
    # Check if fault list has changed
    if current_fault_set != previous_fault_set:
        fault_list_changed = True
        print(f"📊 Fault list changed - Current: {current_fault_lifts}")
        print(f"   Added: {added_lifts}, Removed: {removed_lifts}")
        
        # Update global fault list
        lifts_in_fault = current_fault_lifts.copy()
        previous_fault_list = current_fault_lifts.copy()
        
        # Reset email sent flag since list changed
        fault_list_email_sent = False
    
    # Send notifications based on changes
    if fault_list_changed:
        if added_lifts and not removed_lifts:
            # Only new lifts added, no recoveries
            if len(current_fault_lifts) == len(added_lifts):
                # First fault(s) - send initial alert
                send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, None)
            else:
                # Additional faults added to existing list
                send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, None)
        
        elif removed_lifts and not added_lifts:
            # Lifts recovered, no new faults
            if current_fault_lifts:
                # Still have some faults, send update
                send_consolidated_lift_fault_email(current_fault_lifts, None, removed_lifts)
            else:
                # All lifts recovered - send all-clear message
                send_all_clear_notification(removed_lifts)
        
        elif added_lifts and removed_lifts:
            # Both additions and recoveries
            send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, removed_lifts)
        
        # Publish MQTT alert notification
        if len(current_fault_lifts) > 0:
            mqtt.publish("centaurus_lift_alerts", "new-alert-notification")
            print("📡 Lift alert MQTT notification sent")
    
    # Reset consolidated email flag if no lifts in fault
    elif len(current_fault_lifts) == 0 and fault_list_email_sent:
        fault_list_email_sent = False


def send_consolidated_lift_fault_email(fault_lifts, added_lifts=None, removed_lifts=None):
    """Send consolidated email for lifts in fault state with change summary"""
    global fault_list_email_sent
    
    if not fault_lifts:
        return
    
    if fault_list_email_sent:
        print("Consolidated email already sent for current fault state")
        return
    
    current_time = datetime.now()
    formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
    formatted_hr_min = current_time.strftime('%H:%M')
    
    # Build email based on what changed
    if added_lifts or removed_lifts:
        subject = "Centaurus Lifts Fault/Service Alert - Updated"
    else:
        subject = "Centaurus Lifts Fault/Service Alert"
    
    # Create lift list with each lift in separate row
    lifts_table_rows = ""
    for lift in fault_lifts:
        lifts_table_rows += f"<tr><td style='padding:10px;background-color:orange;color:#fff;border:1px solid #ddd;text-align:center;'>{lift}</td></tr>"
    
    email_message = f"<html><body>"
    email_message += f"<h3 style='color:black;'>Lift Fault/Service/Maintenance Alert @ {formatted_hr_min}</h3>"
    
    # Add change summary
    if added_lifts:
        email_message += f"<p style='color:red;'><strong>⚠️ New lifts in fault:</strong> {', '.join(added_lifts)}</p>"
    if removed_lifts:
        email_message += f"<p style='color:green;'><strong>✅ Lifts recovered:</strong> {', '.join(removed_lifts)}</p>"
    
    email_message += f"<br/><strong>Currently affected lifts ({len(fault_lifts)}):</strong><br/>"
    email_message += f"<table id='octopus-table' border='1' bordercolor='#fff' cellspacing='0' cellpadding='15' style='border-radius:15px;width:50%;'>"
    email_message += f"<tr style='background-color:green;color:#fff;text-align:center;'>"
    email_message += f"<th colspan='1'>Lift Fault/Service Alert</th>"
    email_message += f"</tr>"
    email_message += lifts_table_rows
    email_message += f"</table>"
    email_message += f"<br/><br/><img id='kidsImg' style='width:300px;height:auto;align:center;' src='https://www.octopus-automation.com/apps/eqi/images/kids.png'/>"
    email_message += f"&nbsp; &nbsp; <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;align:center;'/>"
    email_message += f"<h5>'CLEANER ENVIRONMENT FOR FUTURE GENERATIONS'</h5>"
    email_message += f"<span class='smallText lighText' style='font-size:.9em;color:grey;'>This is an automated email from the Octopus system. Please do not reply to this email.</span>"
    email_message += f"</body></html>"
    
    recipients = "ruturaj@claypottechnologies.com"
    
    try:
        import web_service as ws
        ws.sendMail(subject, email_message, recipients)
        print(f"📧 Consolidated email sent: {subject}")
        
        # Also send Telegram notification with change summary
        telegram_message = f"🚨 *Lift Fault Alert Update* @ {formatted_hr_min}\n\n"
        
        if added_lifts:
            telegram_message += f"⚠️ *New faults:* {', '.join(added_lifts)}\n\n"
        if removed_lifts:
            telegram_message += f"✅ *Recovered:* {', '.join(removed_lifts)}\n\n"
        
        telegram_message += f"📋 *Currently affected ({len(fault_lifts)}):*\n"
        for lift in fault_lifts:
            telegram_message += f"• {lift}\n"
        
        telegram_message += f"\n<i>* Automated alert from Octopus system @ {formatted_time} *</i>"
        telegramImg = 'lift.jpg'
        telegram_send_message.send_to_telegram(telegram_message, telegramImg, "-1001640441317")
        
        fault_list_email_sent = True
        
    except Exception as e:
        print(f"Error sending email: {e}")


def send_all_clear_notification(recovered_lifts):
    """Send notification when all lifts are back to normal"""
    global fault_list_email_sent
    
    current_time = datetime.now()
    formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
    formatted_hr_min = current_time.strftime('%H:%M')
    
    subject = "✅ Centaurus Lifts - ALL SYSTEMS NORMAL"
    
    email_message = f"""
    <html>
    <body>
        <h3 style='color:green;'>✅ All Lifts Back to Normal Operation @ {formatted_hr_min}</h3>
        <p><strong>Good News!</strong> All previously affected lifts have recovered:</p>
        <ul>
    """
    
    for lift in recovered_lifts:
        email_message += f"<li style='color:green;'>{lift}</li>\n"
    
    email_message += f"""
        </ul>
        <p>System is now operating normally.</p>
        <br/>
        <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;'/>
        <h5>'CLEANER ENVIRONMENT FOR FUTURE GENERATIONS'</h5>
        <span class='smallText lighText' style='font-size:.9em;color:grey;'>This is an automated email from the Octopus system. Please do not reply to this email.</span>
    </body>
    </html>
    """
    
    recipients = "ruturaj@claypottechnologies.com"
    
    try:
        import web_service as ws
        ws.sendMail(subject, email_message, recipients)
        print(f"📧 ALL CLEAR email sent")
        
        # Telegram notification
        telegram_message = f"✅ *ALL LIFTS NORMAL* @ {formatted_hr_min}\n\n"
        telegram_message += f"All previously affected lifts have recovered:\n"
        for lift in recovered_lifts:
            telegram_message += f"• {lift}\n"
        telegram_message += f"\n<i>* System back to normal operation @ {formatted_time} *</i>"
        
        telegram_send_message.send_to_telegram(telegram_message, None, "-1001640441317")
        
        fault_list_email_sent = True
        
    except Exception as e:
        print(f"Error sending all-clear notification: {e}")


async def send_lift_data_via_mqtt():
    """Send current lift data via MQTT"""
    try:
        print("Sending lift state via MQTT...")
        
        # Get the current state from cache
        data_sendable = gvl.get_current_state()
        
        # Publish to MQTT
        mqtt.publish(gvl.parameter_list[0]["mqtt_topic"], json.dumps(data_sendable))
        print(f"Lift state sent via MQTT at {datetime.now().strftime('%H:%M:%S')}")
        
        return True
        
    except Exception as e:
        print(f"Error sending MQTT data: {e}")
        return False


async def fetch_initial_bacnet_data():
    """Fetch all BACnet data once at startup to initialize"""
    try:
        async with BAC0.start(ip="172.30.5.109/24") as bacnet:
            print("Performing initial BACnet fetch...")
            
            for device in gvl.parameter_list:
                for wing in device.get("wings", []):
                    for lobby in wing.get("liftlobbies", []):
                        for lift in lobby.get("lifts", []):
                            lift_name = lift["lift_name"]
                            for param in lift.get("params", []):
                                obj_type = param.get("bacnet_obj_type_name")
                                obj_instance = param.get("bacnet_obj_instance")
                                param_name = param.get("param_name")
                                lift_property = param.get("lift_property")
                                
                                try:
                                    if "LiftMode" in param_name:
                                        current_value = param.get("lastStatus")
                                        param["lastValue"] = current_value
                                        
                                        fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
                                        param["lastStatus"] = fresh_value
                                    else:
                                        fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
                                        param["lastStatus"] = fresh_value
                                    
                                    # Update current state
                                    if fresh_value is not None:
                                        gvl.update_lift_param(lift_name, lift_property, fresh_value)
                                    
                                except Exception as e:
                                    print(f"Error reading {param_name}: {e}")
                                    param["lastStatus"] = None
                                
                                # Small delay between reads
                                await asyncio.sleep(0.05)
            
            print(f"Initial BACnet data fetch complete")
            return True
            
    except Exception as e:
        print(f"❌ BACnet connection failed: {e}")
        return False


async def main():
    print("Starting Centaurus Lift Monitoring System...")
    print("Mode: Continuous BACnet monitoring")
    
    # Connect to MQTT
    mqtt.connect()
    print("MQTT connected")
    
    # Initialize database
    print("Initializing database...")
    lift_db = db.get_db()
    
    # Initialize previous lift modes from current state
    global previous_lift_modes
    lifts_data = lift_db.get_current_lift_modes()
    previous_lift_modes = {lift_name: lift_mode for lift_name, lift_mode in lifts_data if lift_mode is not None}
    print(f"Initialized tracking for {len(previous_lift_modes)} lifts")
    
    # Initialize previous fault list for tracking
    global previous_fault_list
    previous_fault_list = []
    
    # Start 10-minute database insertion task
    print("Starting 10-minute database insertion task...")
    asyncio.create_task(db.hourly_lifts_data_insertion())
    
    # Initial BACnet data fetch
    print("Fetching initial BACnet data...")
    await fetch_initial_bacnet_data()
    
    # Initialize fault list
    check_lift_mode_changes()
    
    # Start continuous BACnet monitoring
    monitor_task = asyncio.create_task(continuous_bacnet_monitor())
    print("BACnet monitoring started")
    
    # Keep the main thread alive
    try:
        await asyncio.gather(monitor_task)
    except KeyboardInterrupt:
        print("Program terminated by user")
    except Exception as e:
        print(f"Program error: {e}")
    finally:
        # Close database connection on exit
        lift_db.close()


if __name__ == "__main__":
    asyncio.run(main())



# ############################################################################################################################################
# # import pyads
# import threading
# import mqtt_service as mqtt
# import json
# import gvl
# import asyncio
# import BAC0
# import sys, os
# import time
# from datetime import datetime, timedelta
# from datetime import timedelta
# import database as db

# sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'telegram'))

# try:
#     print("will try to import telegram")
#     import telegram_send_message
# except Exception as e:
#     print("Telegram Exception:")
#     print(e)
#     print("telegram exception ended")

# # Global variables
# lifts_in_fault = []
# fault_list_email_sent = False
# target_ip = "172.30.5.52"
# previous_fault_list = []  # Add this line for fault tracking

# # Cache management
# last_full_refresh = datetime.now()
# refresh_in_progress = False
# last_mqtt_send = datetime.now()
# BACKGROUND_REFRESH_INTERVAL = 30
# CACHE_MAX_AGE = 10

# # Cache management
# last_full_refresh = datetime.now()
# refresh_in_progress = False
# last_mqtt_send = datetime.now()
# BACKGROUND_REFRESH_INTERVAL = 30  # Full refresh every 30 seconds
# CACHE_MAX_AGE = 10  # Maximum cache age in seconds before warning

# # Initialize the current state
# gvl.initialize_current_state()

# lifts_in_fault = []
# fault_list_email_sent = False
# target_ip = "172.30.5.52"

# # Database tracking
# previous_lift_modes = {} 


# async def check_stale_data():
#     """Check if data is stale and set to -99 if needed"""
#     current_time = datetime.now()
#     time_since_last_read = (current_time - gvl.last_successful_bacnet_read).total_seconds()
    
#     # Check if data is stale (no successful read for 30 minutes)
#     if time_since_last_read > gvl.STALE_DATA_THRESHOLD:
        
#         # Set all values to -99 if not already done
#         if gvl.bacnet_connection_status:  # Only do this once when crossing threshold
#             await set_all_values_to_minus_99()
#             gvl.bacnet_connection_status = False
        
#         # Send alert email if not already sent for this stale period
#         if not gvl.stale_data_alert_sent:
#             await send_stale_data_alert(time_since_last_read)
#             gvl.stale_data_alert_sent = True
    
#     return time_since_last_read

# async def send_stale_data_alert(stale_seconds):
#     """Send email alert when data is stale"""
#     current_time = datetime.now()
#     formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
    
#     subject = "⚠️ CRITICAL: BACnet Connection Lost - Lift Data Stale"
    
#     email_message = f"""
#     <html>
#     <body>
#         <h3 style='color:red;'>BACnet Connection Alert - No Fresh Data</h3>
#         <p><strong>Time:</strong> {formatted_time}</p>
#         <p><strong>Issue:</strong> No successful BACnet reads for {stale_seconds/60:.1f} minutes</p>
#         <p><strong>Status:</strong> All lift values have been set to -99 to indicate stale data</p>
#         <p><strong>Action Required:</strong> Please check BACnet connection to {target_ip}</p>
#         <br/>
#         <p><strong>Affected System:</strong> Centaurus Lift Monitoring</p>
#         <br/>
#         <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;'/>
#         <p><em>This is an automated alert from Octopus system</em></p>
#     </body>
#     </html>
#     """
    
#     recipients = "pratikyadav6895@gmail.com,ruturajraut2000@gmail.com, gautam@claypot.in"
    
#     try:
#         import web_service as ws
#         # Uncomment when web_service email is configured
#         ws.sendMail(subject, email_message, recipients)
#         print(f"⚠️ STALE DATA ALERT EMAIL SENT: {subject}")
        
#         # Also send Telegram notification
#         telegram_message = f"⚠️ *BACnet Connection Lost*\n\nNo fresh data received for {stale_seconds/60:.1f} minutes.\nAll lift values set to -99.\n\nPlease check connection to {target_ip}\n\n_{formatted_time}_"
        
#         try:
#             import telegram_send_message
#             telegram_send_message.send_to_telegram(telegram_message, None, "-1001640441317")
#         except:
#             print("Telegram notification failed")
            
#     except Exception as e:
#         print(f"Error sending stale data alert: {e}")

# async def send_bacnet_recovery_alert():
#     """Send alert when BACnet connection is restored"""
#     current_time = datetime.now()
#     formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
    
#     subject = "✅ BACnet Connection Restored - Lift Data Fresh"
    
#     email_message = f"""
#     <html>
#     <body>
#         <h3 style='color:green;'>BACnet Connection Restored</h3>
#         <p><strong>Time:</strong> {formatted_time}</p>
#         <p><strong>Status:</strong> Successfully reading fresh BACnet data again</p>
#         <p><strong>Action:</strong> Lift values are now being updated with real data</p>
#         <br/>
#         <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;'/>
#         <p><em>This is an automated alert from Octopus system</em></p>
#     </body>
#     </html>
#     """
    
#     recipients = "pratikyadav6895@gmail.com,ruturajraut2000@gmail.com"
    
#     try:
#         import web_service as ws
#         ws.sendMail(subject, email_message, recipients)
#         print(f"✅ RECOVERY ALERT EMAIL SENT: {subject}")
        
#         telegram_message = f"✅ *BACnet Connection Restored*\n\nSuccessfully reading fresh data again.\n\n_{formatted_time}_"
        
#         try:
#             import telegram_send_message
#             telegram_send_message.send_to_telegram(telegram_message, None, "-1001640441317")
#         except:
#             print("Telegram notification failed")
            
#     except Exception as e:
#         print(f"Error sending recovery alert: {e}")

# async def set_all_values_to_minus_99():
#     """Set all lift parameter values to -99 when BACnet is down"""
#     print(f"⚠️ Setting all lift values to -99 due to stale data (no updates for 30 minutes)")
    
#     for device in gvl.parameter_list:
#         for wing in device.get("wings", []):
#             for lobby in wing.get("liftlobbies", []):
#                 for lift in lobby.get("lifts", []):
#                     lift_name = lift["lift_name"]
#                     for param in lift.get("params", []):
#                         lift_property = param.get("lift_property")
                        
#                         # Set the value to -99 in both param and current state
#                         param["lastStatus"] = -99
#                         gvl.update_lift_param(lift_name, lift_property, -99)
    
#     print("✅ All lift values set to -99")



# # async def update_single_bacnet_point(param, lift_name):
# #     """Update a single BACnet point and store in current state"""
# #     try:
# #         async with BAC0.start(ip="172.30.5.109/24") as bacnet:
# #             obj_type = param.get("bacnet_obj_type_name")
# #             obj_instance = param.get("bacnet_obj_instance")
# #             param_name = param.get("param_name")
# #             lift_property = param.get("lift_property")
            
# #             # Read the value
# #             if "LiftMode" in param_name:
# #                 # Store current value as "lastValue" before reading new
# #                 current_value = param.get("lastStatus")
# #                 param["lastValue"] = current_value
                
# #                 # Read fresh value
# #                 fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
# #                 param["lastStatus"] = fresh_value
# #             else:
# #                 # Read other parameters
# #                 fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
# #                 param["lastStatus"] = fresh_value
            
# #             # Update the current state with the new value
# #             gvl.update_lift_param(lift_name, lift_property, fresh_value)
            
# #             return fresh_value
            
# #     except Exception as e:
# #         print(f"Error updating {param.get('param_name', 'unknown')}: {e}")
# #         return None

# async def update_single_bacnet_point(param, lift_name):
#     """Update a single BACnet point and store in current state"""
#     try:
#         async with BAC0.start(ip="172.30.5.109/24") as bacnet:
#             obj_type = param.get("bacnet_obj_type_name")
#             obj_instance = param.get("bacnet_obj_instance")
#             param_name = param.get("param_name")
#             lift_property = param.get("lift_property")
            
#             # Read the value
#             if "LiftMode" in param_name:
#                 current_value = param.get("lastStatus")
#                 param["lastValue"] = current_value
#                 fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
#                 param["lastStatus"] = fresh_value
#             else:
#                 fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
#                 param["lastStatus"] = fresh_value
            
#             # If we got a valid value (not None), update the timestamp and connection status
#             if fresh_value is not None:
#                 gvl.last_successful_bacnet_read = datetime.now()
                
#                 # If connection was previously down, send recovery alert
#                 if not gvl.bacnet_connection_status:
#                     gvl.bacnet_connection_status = True
#                     gvl.stale_data_alert_sent = False
#                     print(f"✅ BACnet connection restored at {gvl.last_successful_bacnet_read.strftime('%H:%M:%S')}")
#                     asyncio.create_task(send_bacnet_recovery_alert())
            
#             # Update the current state with the new value
#             gvl.update_lift_param(lift_name, lift_property, fresh_value)
            
#             return fresh_value
            
#     except Exception as e:
#         print(f"Error updating {param.get('param_name', 'unknown')}: {e}")
        
#         # Mark connection as down if we get an error
#         if gvl.bacnet_connection_status:
#             gvl.bacnet_connection_status = False
#             print(f"⚠️ BACnet connection lost at {datetime.now().strftime('%H:%M:%S')}")
        
#         return None

# async def background_full_refresh():
#     """Full refresh in background without blocking MQTT"""
#     global last_full_refresh, refresh_in_progress
#     print("Starting background full refresh...")
    
#     try:
#         async with BAC0.start(ip="172.30.5.109/24") as bacnet:
#             # Update all points in background
#             for device in gvl.parameter_list:
#                 for wing in device.get("wings", []):
#                     for lobby in wing.get("liftlobbies", []):
#                         for lift in lobby.get("lifts", []):
#                             lift_name = lift["lift_name"]
#                             for param in lift.get("params", []):
#                                 try:
#                                     # Read value
#                                     obj_type = param.get("bacnet_obj_type_name")
#                                     obj_instance = param.get("bacnet_obj_instance")
#                                     param_name = param.get("param_name")
#                                     lift_property = param.get("lift_property")
                                    
#                                     if "LiftMode" in param_name:
#                                         current_value = param.get("lastStatus")
#                                         param["lastValue"] = current_value
#                                         fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
#                                     else:
#                                         fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
                                    
#                                     # Update cache
#                                     if fresh_value is not None:
#                                         param["lastStatus"] = fresh_value
#                                         gvl.update_lift_param(lift_name, lift_property, fresh_value)
                                    
#                                 except Exception as e:
#                                     print(f"Error in background refresh for {param.get('param_name', 'unknown')}: {e}")
                                
#                                 # Small delay between reads to avoid overwhelming BACnet
#                                 await asyncio.sleep(0.1)
        
#         last_full_refresh = datetime.now()
#         print(f"Background full refresh complete at {last_full_refresh.strftime('%H:%M:%S')}")
        
#     except Exception as e:
#         print(f"Background refresh failed: {e}")
#     finally:
#         refresh_in_progress = False

# # async def continuous_bacnet_monitor():
# #     """Background updates with cache - instant MQTT responses"""
# #     global last_full_refresh, refresh_in_progress
    
# #     print("Starting continuous BACnet monitoring with background cache updates...")
    
# #     # Collect all points for incremental updates
# #     all_points = []
# #     for device in gvl.parameter_list:
# #         for wing in device.get("wings", []):
# #             for lobby in wing.get("liftlobbies", []):
# #                 for lift in lobby.get("lifts", []):
# #                     lift_name = lift["lift_name"]
# #                     for param in lift.get("params", []):
# #                         all_points.append((param, lift_name))
    
# #     print(f"Total BACnet points to monitor: {len(all_points)}")
# #     point_index = 0
    
# #     while True:
# #         try:
# #             current_time = datetime.now()
            
# #             # Check if we need periodic full refresh
# #             if (current_time - last_full_refresh).total_seconds() > BACKGROUND_REFRESH_INTERVAL:
# #                 if not refresh_in_progress:
# #                     print(f"Triggering background full refresh (last: {last_full_refresh.strftime('%H:%M:%S')})")
# #                     refresh_in_progress = True
# #                     asyncio.create_task(background_full_refresh())
            
# #             # Check for MQTT request - respond IMMEDIATELY with cache!
# #             if gvl.sendMqttData:
# #                 print("MQTT request detected - sending cached data immediately")
# #                 await send_lift_data_via_mqtt()
# #                 gvl.sendMqttData = False
# #                 last_mqtt_send = current_time
# #                 continue  # Don't delay for point update
            
# #             # Regular incremental update (one point at a time)
# #             param, lift_name = all_points[point_index]
# #             await update_single_bacnet_point(param, lift_name)
            
# #             # Check for lift mode changes after each update
# #             check_lift_mode_changes()
            
# #             # Move to next point
# #             point_index = (point_index + 1) % len(all_points)
            
# #             # Small delay between updates
# #             await asyncio.sleep(0.2)  # 200ms between point updates
            
# #         except Exception as e:
# #             print(f"Error in BACnet monitor: {e}")
# #             await asyncio.sleep(1)

# async def continuous_bacnet_monitor():
#     """Background updates with cache - instant MQTT responses"""
#     global last_full_refresh, refresh_in_progress, last_successful_bacnet_read
    
#     print("Starting continuous BACnet monitoring with background cache updates...")
    
#     # Collect all points for incremental updates
#     all_points = []
#     for device in gvl.parameter_list:
#         for wing in device.get("wings", []):
#             for lobby in wing.get("liftlobbies", []):
#                 for lift in lobby.get("lifts", []):
#                     lift_name = lift["lift_name"]
#                     for param in lift.get("params", []):
#                         all_points.append((param, lift_name))
    
#     print(f"Total BACnet points to monitor: {len(all_points)}")
#     point_index = 0
#     stale_check_counter = 0  # Counter to check stale data periodically
    
#     while True:
#         try:
#             current_time = datetime.now()
            
#             # Check for stale data every 60 iterations (~ every 12 seconds with 0.2s delay)
#             stale_check_counter += 1
#             if stale_check_counter >= 60:
#                 await check_stale_data()
#                 stale_check_counter = 0
            
#             # Check if we need periodic full refresh
#             if (current_time - last_full_refresh).total_seconds() > BACKGROUND_REFRESH_INTERVAL:
#                 if not refresh_in_progress:
#                     print(f"Triggering background full refresh (last: {last_full_refresh.strftime('%H:%M:%S')})")
#                     refresh_in_progress = True
#                     asyncio.create_task(background_full_refresh())
            
#             # Check for MQTT request - respond IMMEDIATELY with cache!
#             if gvl.sendMqttData:
#                 print("MQTT request detected - sending cached data immediately")
#                 await send_lift_data_via_mqtt()
#                 gvl.sendMqttData = False
#                 last_mqtt_send = current_time
#                 continue  # Don't delay for point update
            
#             # Regular incremental update (one point at a time)
#             param, lift_name = all_points[point_index]
#             await update_single_bacnet_point(param, lift_name)
            
#             # Check for lift mode changes after each update
#             check_lift_mode_changes()
            
#             # Move to next point
#             point_index = (point_index + 1) % len(all_points)
            
#             # Small delay between updates
#             await asyncio.sleep(0.2)  # 200ms between point updates
            
#         except Exception as e:
#             print(f"Error in BACnet monitor: {e}")
#             await asyncio.sleep(1)

# # def check_lift_mode_changes():
# #     """Check for LiftMode changes and update fault list"""
# #     global lifts_in_fault, fault_list_email_sent
    
# #     current_fault_lifts = []
# #     fault_list_changed = False
    
# #     for device in gvl.parameter_list:
# #         for wing in device.get("wings", []):
# #             wing_name = wing["wing"]
# #             for lobby in wing.get("liftlobbies", []):
# #                 lobby_name = lobby["liftlobby_name"]
# #                 for lift in lobby.get("lifts", []):
# #                     lift_name = lift["lift_name"]
                    
# #                     for param in lift.get("params", []):
# #                         if "LiftMode" in param.get("param_name", ""):
# #                             current_value = param.get("lastStatus")
# #                             last_value = param.get("lastValue")
                            
# #                             # Check if value has changed
# #                             if last_value is not None and current_value is not None and current_value != last_value:
# #                                 print(f"LiftMode changed for {lift_name}: {last_value} → {current_value}")
# #                                 gvl.sendMqttData = True  # Trigger MQTT update on change
# #                                 fault_list_changed = True
                                
# #                                 # Update lastValue with current value for next comparison
# #                                 param["lastValue"] = current_value
                            
# #                             # Initialize lastValue if None (first run)
# #                             elif last_value is None and current_value is not None:
# #                                 param["lastValue"] = current_value
                            
# #                             # Add to current fault list if in fault mode (value 1 indicates fault)
# #                             if current_value == 1:
# #                                 current_fault_lifts.append(lift_name)
    
# #     # Check if fault list has changed
# #     if set(current_fault_lifts) != set(lifts_in_fault):
# #         lifts_in_fault = current_fault_lifts.copy()
# #         fault_list_changed = True
# #         print(f"Fault list updated: {lifts_in_fault}")
        
# #         # Reset consolidated email flag since list changed
# #         fault_list_email_sent = False
    
# #     # Send consolidated email if multiple lifts are in fault
# #     if len(lifts_in_fault) > 1 and not fault_list_email_sent:
# #         send_consolidated_lift_fault_email(lifts_in_fault)
    
# #     # Reset consolidated email flag if no lifts in fault
# #     elif len(lifts_in_fault) == 0:
# #         fault_list_email_sent = False
    
# #     # Publish MQTT alert notification if fault list changed
# #     if fault_list_changed and (len(lifts_in_fault) > 0):
# #         mqtt.publish("centaurus_lift_alerts", "new-alert-notification")
# #         print("Lift alert MQTT notification sent")

# #below id the code including data insertion on change

# def check_lift_mode_changes():
#     """Check for LiftMode changes, update fault list, and send smart notifications"""
#     global lifts_in_fault, fault_list_email_sent, previous_fault_list
    
#     current_fault_lifts = []
#     fault_list_changed = False
#     current_modes = {}
#     added_lifts = []
#     removed_lifts = []
    
#     # First, collect all current lift modes
#     for device in gvl.parameter_list:
#         for wing in device.get("wings", []):
#             for lobby in wing.get("liftlobbies", []):
#                 for lift in lobby.get("lifts", []):
#                     lift_name = lift["lift_name"]
                    
#                     for param in lift.get("params", []):
#                         if "LiftMode" in param.get("param_name", ""):
#                             current_value = param.get("lastStatus")
#                             last_value = param.get("lastValue")
                            
#                             # Store current mode
#                             if current_value is not None:
#                                 current_modes[lift_name] = current_value
                            
#                             # Check if value has changed
#                             if last_value is not None and current_value is not None and current_value != last_value:
#                                 print(f"🔄 LiftMode changed for {lift_name}: {last_value} → {current_value}")
#                                 gvl.sendMqttData = True
#                                 fault_list_changed = True
                                
#                                 # Insert to database on mode change
#                                 db.get_db().insert_lift_data(lift_name, current_value)
                                
#                                 # Update lastValue
#                                 param["lastValue"] = current_value
                            
#                             # Initialize lastValue if None (first run)
#                             elif last_value is None and current_value is not None:
#                                 param["lastValue"] = current_value
                            
#                             # Add to current fault list if in fault mode (value 1 indicates fault)
#                             if current_value == 1:
#                                 current_fault_lifts.append(lift_name)
    
#     # Compare with previous fault list to find changes
#     current_fault_set = set(current_fault_lifts)
#     previous_fault_set = set(previous_fault_list)
    
#     # Find added and removed lifts
#     added_lifts = list(current_fault_set - previous_fault_set)
#     removed_lifts = list(previous_fault_set - current_fault_set)
    
#     # Check if fault list has changed
#     if current_fault_set != previous_fault_set:
#         fault_list_changed = True
#         print(f"📊 Fault list changed - Current: {current_fault_lifts}")
#         print(f"   Added: {added_lifts}, Removed: {removed_lifts}")
        
#         # Update global fault list
#         lifts_in_fault = current_fault_lifts.copy()
#         previous_fault_list = current_fault_lifts.copy()
        
#         # Reset email sent flag since list changed
#         fault_list_email_sent = False
    
#     # Send notifications based on changes
#     if fault_list_changed:
#         if added_lifts and not removed_lifts:
#             # Only new lifts added, no recoveries
#             if len(current_fault_lifts) == len(added_lifts):
#                 # First fault(s) - send initial alert
#                 send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, None)
#             else:
#                 # Additional faults added to existing list
#                 send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, None)
        
#         elif removed_lifts and not added_lifts:
#             # Lifts recovered, no new faults
#             if current_fault_lifts:
#                 # Still have some faults, send update
#                 send_consolidated_lift_fault_email(current_fault_lifts, None, removed_lifts)
#             else:
#                 # All lifts recovered - send all-clear message
#                 send_all_clear_notification(removed_lifts)
        
#         elif added_lifts and removed_lifts:
#             # Both additions and recoveries
#             send_consolidated_lift_fault_email(current_fault_lifts, added_lifts, removed_lifts)
        
#         # Publish MQTT alert notification
#         if len(current_fault_lifts) > 0:
#             mqtt.publish("centaurus_lift_alerts", "new-alert-notification")
#             print("📡 Lift alert MQTT notification sent")
    
#     # Reset consolidated email flag if no lifts in fault
#     elif len(current_fault_lifts) == 0 and fault_list_email_sent:
#         fault_list_email_sent = False


# def send_consolidated_lift_fault_email(fault_lifts, added_lifts=None, removed_lifts=None):
#     """Send consolidated email for lifts in fault state with change summary"""
#     global fault_list_email_sent
    
#     if not fault_lifts:
#         return
    
#     if fault_list_email_sent:
#         print("Consolidated email already sent for current fault state")
#         return
    
#     current_time = datetime.now()
#     formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
#     formatted_hr_min = current_time.strftime('%H:%M')
    
#     # Build email based on what changed
#     if added_lifts or removed_lifts:
#         subject = "Centaurus Lifts Fault/Service Alert - Updated"
#     else:
#         subject = "Centaurus Lifts Fault/Service Alert"
    
#     # Create lift list with each lift in separate row
#     lifts_table_rows = ""
#     for lift in fault_lifts:
#         lifts_table_rows += f"<tr><td style='padding:10px;background-color:orange;color:#fff;border:1px solid #ddd;text-align:center;'>{lift}</td></tr>"
    
#     email_message = f"<html><body>"
#     email_message += f"<h3 style='color:black;'>Lift Fault/Service/Maintenance Alert @ {formatted_hr_min}</h3>"
    
#     # Add change summary
#     if added_lifts:
#         email_message += f"<p style='color:red;'><strong>⚠️ New lifts in fault:</strong> {', '.join(added_lifts)}</p>"
#     if removed_lifts:
#         email_message += f"<p style='color:green;'><strong>✅ Lifts recovered:</strong> {', '.join(removed_lifts)}</p>"
    
#     email_message += f"<br/><strong>Currently affected lifts ({len(fault_lifts)}):</strong><br/>"
#     email_message += f"<table id='octopus-table' border='1' bordercolor='#fff' cellspacing='0' cellpadding='15' style='border-radius:15px;width:50%;'>"
#     email_message += f"<tr style='background-color:green;color:#fff;text-align:center;'>"
#     email_message += f"<th colspan='1'>Lift Fault/Service Alert</th>"
#     email_message += f"</table>"
#     email_message += lifts_table_rows
#     email_message += f"</table>"
#     email_message += f"<br/><br/><img id='kidsImg' style='width:300px;height:auto;align:center;' src='https://www.octopus-automation.com/apps/eqi/images/kids.png'/>"
#     email_message += f"&nbsp; &nbsp; <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;align:center;'/>"
#     email_message += f"<h5>'CLEANER ENVIRONMENT FOR FUTURE GENERATIONS'</h5>"
#     email_message += f"<span class='smallText lighText' style='font-size:.9em;color:grey;'>This is an automated email from the Octopus system. Please do not reply to this email.</span>"
#     email_message += f"</body></html>"
    
#     recipients = "pratikyadav6895@gmail.com,ruturajraut2000@gmail.com"
    
#     try:
#         import web_service as ws
#         ws.sendMail(subject, email_message, recipients)
#         print(f"📧 Consolidated email sent: {subject}")
        
#         # Also send Telegram notification with change summary
#         telegram_message = f"🚨 *Lift Fault Alert Update* @ {formatted_hr_min}\n\n"
        
#         if added_lifts:
#             telegram_message += f"⚠️ *New faults:* {', '.join(added_lifts)}\n\n"
#         if removed_lifts:
#             telegram_message += f"✅ *Recovered:* {', '.join(removed_lifts)}\n\n"
        
#         telegram_message += f"📋 *Currently affected ({len(fault_lifts)}):*\n"
#         for lift in fault_lifts:
#             telegram_message += f"• {lift}\n"
        
#         telegram_message += f"\n<i>* Automated alert from Octopus system @ {formatted_time} *</i>"
#         telegramImg = 'lift.jpg'
#         telegram_send_message.send_to_telegram(telegram_message, telegramImg, "-1001640441317")
        
#         fault_list_email_sent = True
        
#     except Exception as e:
#         print(f"Error sending email: {e}")

# def send_all_clear_notification(recovered_lifts):
#     """Send notification when all lifts are back to normal"""
#     global fault_list_email_sent
    
#     current_time = datetime.now()
#     formatted_time = current_time.strftime('%a, %d %B %Y %H:%M:%S')
#     formatted_hr_min = current_time.strftime('%H:%M')
    
#     subject = "✅ Centaurus Lifts - ALL SYSTEMS NORMAL"
    
#     email_message = f"""
#     <html>
#     <body>
#         <h3 style='color:green;'>✅ All Lifts Back to Normal Operation @ {formatted_hr_min}</h3>
#         <p><strong>Good News!</strong> All previously affected lifts have recovered:</p>
#         <ul>
#     """
    
#     for lift in recovered_lifts:
#         email_message += f"<li style='color:green;'>{lift}</li>\n"
    
#     email_message += f"""
#         </ul>
#         <p>System is now operating normally.</p>
#         <br/>
#         <img id='logoImg' src='https://www.octopus-automation.com/apps/eqi/images/octopus-logo-dark-hoh.png' style='width:150px;height:auto;'/>
#         <h5>'CLEANER ENVIRONMENT FOR FUTURE GENERATIONS'</h5>
#         <span class='smallText lighText' style='font-size:.9em;color:grey;'>This is an automated email from the Octopus system. Please do not reply to this email.</span>
#     </body>
#     </html>
#     """
    
#     recipients = "pratikyadav6895@gmail.com,ruturajraut2000@gmail.com"
    
#     try:
#         import web_service as ws
#         ws.sendMail(subject, email_message, recipients)
#         print(f"📧 ALL CLEAR email sent")
        
#         # Telegram notification
#         telegram_message = f"✅ *ALL LIFTS NORMAL* @ {formatted_hr_min}\n\n"
#         telegram_message += f"All previously affected lifts have recovered:\n"
#         for lift in recovered_lifts:
#             telegram_message += f"• {lift}\n"
#         telegram_message += f"\n<i>* System back to normal operation @ {formatted_time} *</i>"
        
#         telegram_send_message.send_to_telegram(telegram_message, None, "-1001640441317")
        
#         fault_list_email_sent = True
        
#     except Exception as e:
#         print(f"Error sending all-clear notification: {e}")

# async def send_lift_data_via_mqtt():
#     """Send current lift data via MQTT - INSTANT RESPONSE using cache"""
#     try:
#         print("Sending cached lift state via MQTT (instant response)...")
        
#         # Get the current state from cache
#         data_sendable = gvl.get_current_state()
        
#         # Calculate cache age
#         cache_age = (datetime.now() - last_full_refresh).total_seconds()
        
#         # Add metadata about data freshness
#         data_sendable["cache_info"] = {
#             "age_seconds": round(cache_age, 1),
#             "last_full_refresh": last_full_refresh.isoformat(),
#             "freshness": "fresh" if cache_age < CACHE_MAX_AGE else "stale"
#         }
        
#         # Debug: print sample data
#         if data_sendable.get("data") and len(data_sendable["data"]) > 0:
#             first_wing = data_sendable["data"][0]
#             if first_wing.get("liftlobbies") and len(first_wing["liftlobbies"]) > 0:
#                 first_lobby = first_wing["liftlobbies"][0]
#                 if first_lobby.get("lifts") and len(first_lobby["lifts"]) > 0:
#                     first_lift = first_lobby["lifts"][0]
#                     print(f"Sample data for {first_lift['lift_name']}: {first_lift['params']}")
        
#         # Publish to MQTT
#         mqtt.publish(gvl.parameter_list[0]["mqtt_topic"], json.dumps(data_sendable))
#         print(f"Cached lift state sent via MQTT at {datetime.now().strftime('%H:%M:%S')} (cache age: {cache_age:.1f}s)")
        
#         return True
        
#     except Exception as e:
#         print(f"Error sending MQTT data: {e}")
#         return False

# async def fetch_initial_bacnet_data():
#     """Fetch all BACnet data once at startup to initialize the cache"""
#     global last_full_refresh
#     try:
#         async with BAC0.start(ip="172.30.5.109/24") as bacnet:
#             print("Performing initial full BACnet fetch...")
            
#             for device in gvl.parameter_list:
#                 for wing in device.get("wings", []):
#                     for lobby in wing.get("liftlobbies", []):
#                         for lift in lobby.get("lifts", []):
#                             lift_name = lift["lift_name"]
#                             for param in lift.get("params", []):
#                                 obj_type = param.get("bacnet_obj_type_name")
#                                 obj_instance = param.get("bacnet_obj_instance")
#                                 param_name = param.get("param_name")
#                                 lift_property = param.get("lift_property")
                                
#                                 try:
#                                     if "LiftMode" in param_name:
#                                         current_value = param.get("lastStatus")
#                                         param["lastValue"] = current_value
                                        
#                                         fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} eventState')
#                                         param["lastStatus"] = fresh_value
#                                     else:
#                                         fresh_value = await bacnet.read(f'{target_ip} {obj_type} {obj_instance} presentValue')
#                                         param["lastStatus"] = fresh_value
                                    
#                                     # Update current state
#                                     if fresh_value is not None:
#                                         gvl.update_lift_param(lift_name, lift_property, fresh_value)
                                    
#                                 except Exception as e:
#                                     print(f"Error reading {param_name}: {e}")
#                                     param["lastStatus"] = None
                                
#                                 # Small delay between reads
#                                 await asyncio.sleep(0.05)
            
#             last_full_refresh = datetime.now()
#             print(f"Initial BACnet data fetch complete at {last_full_refresh.strftime('%H:%M:%S')}")
#             return True
            
#     except Exception as e:
#         print(f"❌ BACnet connection failed: {e}")
#         return False

# # Main execution function
# # async def main():
# #     print("Starting Centaurus Lift Monitoring System...")
# #     print("Mode: Cache + Background updates (instant MQTT responses)")
# #     print(f"Background refresh interval: {BACKGROUND_REFRESH_INTERVAL} seconds")
# #     print(f"Cache max age: {CACHE_MAX_AGE} seconds")
    
# #     # Connect to MQTT
# #     mqtt.connect()
# #     print("MQTT connected")
    
# #     # Initial BACnet data fetch
# #     print("Fetching initial BACnet data...")
# #     await fetch_initial_bacnet_data()
    
# #     # Initialize fault list
# #     check_lift_mode_changes()
    
# #     # Start continuous BACnet monitoring (background updates)
# #     monitor_task = asyncio.create_task(continuous_bacnet_monitor())
# #     print("BACnet background monitoring started")
    
# #     # Keep the main thread alive
# #     try:
# #         await asyncio.gather(monitor_task)
# #     except KeyboardInterrupt:
# #         print("Program terminated by user")
# #     except Exception as e:
# #         print(f"Program error: {e}")


# # below is the code including data insertion
# async def main():
#     print("Starting Centaurus Lift Monitoring System...")
#     print("Mode: Cache + Background updates (instant MQTT responses)")
#     print(f"Background refresh interval: {BACKGROUND_REFRESH_INTERVAL} seconds")
#     print(f"Cache max age: {CACHE_MAX_AGE} seconds")
    
#     # Connect to MQTT
#     mqtt.connect()
#     print("MQTT connected")
    
#     # Initialize database
#     print("Initializing database...")
#     lift_db = db.get_db()
    
#     # Initialize previous lift modes from current state
#     global previous_lift_modes
#     lifts_data = lift_db.get_current_lift_modes()
#     previous_lift_modes = {lift_name: lift_mode for lift_name, lift_mode in lifts_data if lift_mode is not None}
#     print(f"Initialized tracking for {len(previous_lift_modes)} lifts")
    
#     # Initialize previous fault list for tracking
#     global previous_fault_list
#     previous_fault_list = []
    
#     # Start 10-minute database insertion task
#     print("Starting 10-minute database insertion task...")
#     asyncio.create_task(db.hourly_lifts_data_insertion())
    
#     # Initial BACnet data fetch
#     print("Fetching initial BACnet data...")
#     await fetch_initial_bacnet_data()
    
#     # Initialize fault list
#     check_lift_mode_changes()
    
#     # Start continuous BACnet monitoring (background updates)
#     monitor_task = asyncio.create_task(continuous_bacnet_monitor())
#     print("BACnet background monitoring started")
    
#     # Keep the main thread alive
#     try:
#         await asyncio.gather(monitor_task)
#     except KeyboardInterrupt:
#         print("Program terminated by user")
#     except Exception as e:
#         print(f"Program error: {e}")
#     finally:
#         # Close database connection on exit
#         lift_db.close()

# # Run the main async function

# if __name__ == "__main__":
#     asyncio.run(main())