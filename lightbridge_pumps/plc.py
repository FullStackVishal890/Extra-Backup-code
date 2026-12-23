from contextlib import suppress
import os
import time
import gvl
from plc_ads import PYADS_AVAILABLE, PYADS_IMPORT_ERROR, pyads

for allcontroller in gvl.parameter_list[0]["controllers"]:
    print("##", allcontroller["controller_net_id"])

plc_in = ""
plc_out = ""
print("==>", gvl.parameter_list[0]["controllers"][0]["controller_net_id"])
print("-->", gvl.controller_port)


def check_controller_availability():
    """Verify all configured Lightbridge PLC controllers are reachable without leaking ADS handles."""
    if not PYADS_AVAILABLE and os.environ.get("LIGHTBRIDGE_MOCK_PLC") != "1" and not gvl.LOCAL_DEV_DRY_RUN:
        raise RuntimeError(
            "Beckhoff TwinCAT ADS ('TcAdsDll.dll') is not available on this machine "
            f"(original error: {PYADS_IMPORT_ERROR}). Install TwinCAT ADS for live PLC access, "
            "or set LIGHTBRIDGE_MOCK_PLC=1 to simulate PLC reads locally."
        )
    if gvl.LOCAL_DEV_DRY_RUN or os.environ.get("LIGHTBRIDGE_MOCK_PLC") == "1":
        print("⚠️ PLC check running in MOCK/DRY-RUN mode (no live TwinCAT ADS connection).")
    plc_cfg = (gvl.config.get("plc") or {}) if isinstance(getattr(gvl, "config", None), dict) else {}
    availability_var = plc_cfg.get("availability_var", "GVL.controller_available")
    is_controller_available = False
    router_failures = 0
    max_router_retries = int(plc_cfg.get("max_router_retries", 3))
    retry_delay = int(plc_cfg.get("retry_delay_seconds", 10))
    while not is_controller_available:
        print(
            f"Trying to connect to lightbridge Pumps controller on "
            f"{gvl.parameter_list[0]['controllers'][0]['controller_net_id']}, port:{gvl.controller_port}"
        )
        all_available = True
        try:
            for controller in gvl.parameter_list[0]["controllers"]:
                conn = None
                try:
                    conn = pyads.Connection(controller["controller_net_id"], gvl.controller_port)
                    conn.open()
                    available = bool(conn.read_by_name(availability_var, pyads.PLCTYPE_BOOL))
                    print(f"{controller['controller_net_id']} available={available}")
                    if not available:
                        all_available = False
                finally:
                    if conn is not None:
                        with suppress(Exception):
                            conn.close()

            router_failures = 0
            is_controller_available = all_available
            if not is_controller_available:
                print(f"...controller reported unavailable, retrying in {retry_delay}s")
                time.sleep(retry_delay)
        except Exception as exc:
            print(f"...unable to connect to controller: {exc}")
            if "AMS router" in str(exc):
                router_failures += 1
                if router_failures >= max_router_retries:
                    raise RuntimeError(
                        "TwinCAT AMS router is not running. Start the TwinCAT System Service "
                        "for live PLC access, or set LIGHTBRIDGE_MOCK_PLC=1 for local testing."
                    ) from exc
                print(
                    "⚠️ TwinCAT AMS router is not running. Start the TwinCAT System Service "
                    f"for live PLC access, or set LIGHTBRIDGE_MOCK_PLC=1 for local testing "
                    f"(retrying {router_failures}/{max_router_retries})..."
                )
            is_controller_available = False
            time.sleep(retry_delay)


def setLightingAuto(x):
    plc_out.write_by_name("GVL.lightingOctopusAuto", x, pyads.PLCTYPE_BOOL)


def startLightGroup(num):
    plc_out.write_by_name("GVL.light_group_" + str(num) + "_command", False, pyads.PLCTYPE_BOOL)
    print("starting Light group " + str(num))


def stopLightGroup(num):
    plc_out.write_by_name("GVL.light_group_" + str(num) + "_command", True, pyads.PLCTYPE_BOOL)
    print("stopping Light Group " + str(num))
