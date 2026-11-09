"""Read-only probe of a Carefree BT12 through an ESPHome Bluetooth proxy.

Dumps GATT services, subscribes to the comm TX characteristic, and sends
GET requests only (flags, voltage, motor current, versions, name, serial).
Never sends a motor command.

Env: PROXY_HOST, PROXY_PSK (ESPHome API encryption key), BT12_ADDR
"""
import asyncio, os, sys, time
import habluetooth
from bleak import BleakClient, BleakScanner
from bleak_retry_connector import establish_connection
from habluetooth.wrappers import HaBleakClientWrapper
from bleak_esphome import APIConnectionManager, ESPHomeDeviceConfig

PROXY_HOST = os.environ["PROXY_HOST"]
PROXY_PSK = os.environ["PROXY_PSK"]
ADDR = os.environ.get("BT12_ADDR", "30:0A:60:20:C1:51")

SVC = "02060001-50e1-405f-bab0-6bb582b4d96e"
RX  = "02060002-50e1-405f-bab0-6bb582b4d96e"
TX  = "02060003-50e1-405f-bab0-6bb582b4d96e"

def get(tag, sub):
    t = 0xC000 | tag
    return bytes([t >> 8, t & 0xFF, 1, sub, 0xFF, 0xFF])

GETS = [
    ("flags",          get(16, 1)),
    ("voltage",        get(17, 1)),
    ("motor_current",  get(19, 2)),
    ("app_version",    get(1, 1)),
    ("friendly_name",  get(3, 2)),
    ("serial",         get(3, 1)),
    ("cycle_count",    get(26, 4)),
    ("led_brightness", get(26, 3)),
]

FLAGS = {1:"windy",2:"motor_fault",3:"lost_saved_motion",4:"extend_obstructed",5:"retract_obstructed",
 6:"app_disabled",7:"ignoring_lost_motion",8:"hardware_disabled",9:"motor_overcurrent",10:"motor_running",
 11:"motor_extending",12:"motor_retracting",13:"limit_switch_reached",14:"wraparound_overcurrent",15:"pop_top_mode",
 16:"led_power_good",17:"porch_input_high",18:"ignition_retract_active",19:"ignition_lockout_active",20:"led_on",
 21:"fully_extended",22:"nudge_button_held",23:"motor_overvoltage",24:"motor_undervoltage",25:"led_rollup_enabled",
 26:"pairing_window_open",27:"at_poptop_min_extend",28:"limit_switch_detection_enabled"}

def parse(buf: bytes):
    """Walk TLV blocks; print each. Returns list of (tag_id, payload)."""
    out=[]; i=0
    while i+2 <= len(buf):
        tag = (buf[i]<<8)|buf[i+1]; i+=2
        if tag == 0xFFFF: break
        kind, tid = tag>>14, tag & 0x3FFF
        if i >= len(buf): break
        ln = buf[i]; i+=1
        payload = buf[i:i+ln]; i+=ln
        out.append((kind, tid, payload))
        desc = f"  tag={tid} kind={kind} len={ln} payload={payload.hex()}"
        if tid == 16 and len(payload) >= 9:
            w0 = int.from_bytes(payload[1:5],'big'); w1 = int.from_bytes(payload[5:9],'big')
            on = [FLAGS[b] for b in FLAGS if (w1>>b)&1]
            desc += f"\n    flags word0=0x{w0:08x} word1=0x{w1:08x} set={on}"
        elif tid == 17 and len(payload) >= 3:
            desc += f"\n    voltage raw int16={int.from_bytes(payload[1:3],'big',signed=True)}"
        elif tid == 19 and len(payload) >= 3:
            desc += f"\n    current raw int16={int.from_bytes(payload[1:3],'big',signed=True)}"
        elif tid in (1,3):
            desc += f"\n    text={payload[1:].decode('ascii','replace')!r}"
        print(desc)
    return out

class Manager(habluetooth.BluetoothManager):
    def _discover_service_info(self, service_info):  # consume adverts; nothing to dispatch
        pass

async def main():
    await Manager().async_setup()
    mgr = APIConnectionManager(ESPHomeDeviceConfig(address=PROXY_HOST, noise_psk=PROXY_PSK))
    await asyncio.wait_for(mgr.start(), 30)
    print("proxy connected")
    dev = None
    for _ in range(40):
        dev = habluetooth.get_manager().async_ble_device_from_address(ADDR, True)
        if dev: break
        await asyncio.sleep(2)
    if not dev:
        print("BT12 not seen by proxy"); await mgr.stop(); return
    print("found", dev)
    client = await establish_connection(HaBleakClientWrapper, dev, "BT12", max_attempts=4)
    try:
        print("connected; services:")
        for s in client.services:
            print(" SVC", s.uuid, s.description)
            for c in s.characteristics:
                print("   CHR", c.uuid, c.properties)
        if client.services.get_characteristic(TX) is None:
            print("comm service NOT present — stopping"); return
        def on_tx(_, data: bytearray):
            print(f"[{time.strftime('%H:%M:%S')}] TX {bytes(data).hex()}")
            try: parse(bytes(data))
            except Exception as e: print("  parse error", e)
        await client.start_notify(TX, on_tx)
        await asyncio.sleep(1)
        for name, frame in GETS:
            print(f"-> GET {name}: {frame.hex()}")
            await client.write_gatt_char(RX, frame, response=False)
            await asyncio.sleep(1.5)
        print("listening 15 s for unsolicited notifications...")
        await asyncio.sleep(15)
    finally:
        await client.disconnect()
        await mgr.stop()

asyncio.run(main())
