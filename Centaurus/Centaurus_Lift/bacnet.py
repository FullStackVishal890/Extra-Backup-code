import asyncio
import BAC0

# bacstart = BAC0.start(ip="172.30.5.54/24") 
# print("backstart ==",backstart)
async def bacnet_available(ip="172.30.5.54/24"):
    """Check if BACnet connection can be established."""
    try:
        async with BAC0.start(ip=ip) as bacnet:
            # Try a basic broadcast or self-check to confirm connection
            devices = await bacnet.whois()
            if devices:
                print(f"✅ BACnet connected — {len(devices)} devices found.")
                return True
            else:
                print("⚠️ BACnet connected but no devices found.")
                return False
    except Exception as e:
        print(f"❌ BACnet connection failed: {e}")
        return False