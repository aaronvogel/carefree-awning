"""List everything the ESPHome proxy hears for N seconds. Env: PROXY_HOST, PROXY_PSK, SECS"""
import asyncio, os, habluetooth
from bleak_esphome import APIConnectionManager, ESPHomeDeviceConfig
class M(habluetooth.BluetoothManager):
    def _discover_service_info(self, s): pass
async def main():
    await M().async_setup()
    mgr = APIConnectionManager(ESPHomeDeviceConfig(address=os.environ["PROXY_HOST"], noise_psk=os.environ["PROXY_PSK"]))
    await asyncio.wait_for(mgr.start(), 30)
    await asyncio.sleep(int(os.environ.get("SECS","20")))
    for si in sorted(habluetooth.get_manager().async_discovered_service_info(True), key=lambda s: s.rssi, reverse=True):
        print(f"{si.address} rssi={si.rssi} name={si.name!r} svc={si.service_uuids} mfr={ {k:v.hex() for k,v in si.manufacturer_data.items()} } sd={ {k:v.hex() for k,v in si.service_data.items()} }")
    await mgr.stop()
asyncio.run(main())
