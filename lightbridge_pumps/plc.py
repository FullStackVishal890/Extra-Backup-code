import logging
import time
import pyads
import config_loader
import gvl

logger = logging.getLogger("lightbridge_pumps.plc")

config = config_loader.load_config()
_plc_cfg = config["plc"]
_availability_var = _plc_cfg.get("availability_variable", "GVL.controller_available")
_reconnect_delay = int(_plc_cfg.get("reconnect_delay_seconds", 10))

plc_in = ''
plc_out = ''


def check_controller_availability():
    global plc_in
    global plc_out
    isControllerAvailable = False
    while not isControllerAvailable:
        try:
            for allcontroller in gvl.parameter_list[0]["controllers"]:
                logger.info(
                    "Trying to connect to Lightbridge Pumps controller on %s, port %s",
                    allcontroller["controller_net_id"],
                    gvl.controller_port,
                )
                plc_in = pyads.Connection(allcontroller["controller_net_id"], gvl.controller_port)
                plc_out = pyads.Connection(allcontroller["controller_net_id"], gvl.controller_port)
                plc_in.open()
                plc_out.open()
                isControllerAvailable = plc_in.read_by_name(_availability_var, pyads.PLCTYPE_BOOL)
                logger.info("Controller %s availability: %s", allcontroller["controller_net_id"], isControllerAvailable)
        except Exception as exc:
            logger.error("Unable to connect to controller: %s", exc)
            time.sleep(_reconnect_delay)


def setLightingAuto(x):
    plc_out.write_by_name('GVL.lightingOctopusAuto', x, pyads.PLCTYPE_BOOL)


def startLightGroup(num):
    plc_out.write_by_name('GVL.light_group_' + str(num) + '_command', False, pyads.PLCTYPE_BOOL)
    logger.info("Starting Light group %s", num)


def stopLightGroup(num):
    plc_out.write_by_name('GVL.light_group_' + str(num) + '_command', True, pyads.PLCTYPE_BOOL)
    logger.info("Stopping Light Group %s", num)
