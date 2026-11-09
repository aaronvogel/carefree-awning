"""Constants for the Carefree BT12 awning integration."""
from __future__ import annotations

DOMAIN = "carefree_bt12"

# Advertised identity service (also DFU). Not used for commands.
UUID_ADV_SERVICE = "71dc0001-9247-11e7-abc4-cec278b6b50a"

# Comm service: write frames to RX, receive frames on TX notifications.
UUID_COMM_SERVICE = "02060001-50e1-405f-bab0-6bb582b4d96e"
UUID_RX = "02060002-50e1-405f-bab0-6bb582b4d96e"
UUID_TX = "02060003-50e1-405f-bab0-6bb582b4d96e"

# Tag kinds (top two bits of the u16 tag)
KIND_SET = 2
KIND_GET = 3
TERMINATOR = 0xFFFF

# Tag IDs
TAG_VERSION = 1
TAG_MAC = 2
TAG_STRING = 3
TAG_COMMAND = 5
TAG_DEVICE_ID = 6
TAG_FLAGS = 16
TAG_VOLTAGE = 17
TAG_CURRENT = 19
TAG_COUNT = 26

# Sub-IDs
SUB_VERSION_APP = 1
SUB_STRING_SERIAL = 1
SUB_STRING_NAME = 2
SUB_FLAGS_SYSTEM = 1
SUB_VOLTAGE_INPUT = 1
SUB_CURRENT_MOTOR = 2
SUB_COUNT_LED = 3
SUB_COUNT_CYCLES = 4

# Motor commands (tag 5, one payload byte)
CMD_STOP = 0
CMD_EXTEND = 1
CMD_RETRACT = 2
CMD_BUMP_A = 6
CMD_BUMP_B = 7

# Bit positions in the second status word (bit 0 = LSB)
FLAG_BITS: dict[str, int] = {
    "windy": 1,
    "motor_fault": 2,
    "lost_saved_motion": 3,
    "extend_obstructed": 4,
    "retract_obstructed": 5,
    "app_disabled": 6,
    "ignoring_lost_motion": 7,
    "hardware_disabled": 8,
    "motor_overcurrent": 9,
    "motor_running": 10,
    "motor_extending": 11,
    "motor_retracting": 12,
    "limit_switch_reached": 13,
    "wraparound_overcurrent": 14,
    "pop_top_mode": 15,
    "led_power_good": 16,
    "porch_input_high": 17,
    "ignition_retract_active": 18,
    "ignition_lockout_active": 19,
    "led_on": 20,
    "fully_extended": 21,
    "nudge_button_held": 22,
    "motor_overvoltage": 23,
    "motor_undervoltage": 24,
    "led_rollup_enabled": 25,
    "pairing_window_open": 26,
    "at_poptop_min_extend": 27,
    "limit_switch_detection_enabled": 28,
}

# Polling
POLL_IDLE_SECONDS = 30
POLL_ACTIVE_SECONDS = 2
# Drop the BLE connection after this much idle time so the phone app can connect.
IDLE_DISCONNECT_SECONDS = 20
RESPONSE_TIMEOUT = 4.0
