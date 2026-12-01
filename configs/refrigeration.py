"""Refrigeration Unit #1 (Lisa) and shared settings for both carts.

I/O and spans: Development/New_system_implementation.xlsx, Refrigeration Carts.
"""

from functools import partial
from pathlib import Path

from apps.refrigeration import RefrigerationFrame
from core.numeric_entry import finite_number

FrameClass = RefrigerationFrame
SYSTEM_NAME = "Refrigeration #1 (Lisa)"
UNIT_OP = "Refrigeration1"
WINDOW_SIZE = "1320x700"
DEVICE_MANAGER_ENABLED = False
ETHERNET_ADDRESS = ""
LOG_FOLDER = "Refrigeration1_LoggedData"
PID_IMAGE = str(Path(__file__).resolve().parents[1] / "PI diagrams" / "Refigeration_Carts_V1png.png")

# Each two-channel LJTick-CurrentShunt serves a pair of inputs (AIN0/1, AIN2/3).
SHUNT_VOLTS_PER_MA = 0.118
PSI_PER_INHG = 0.491154

# Match the lab's InAmp3 settings. Verify gain, offset and CJC at commissioning.
INAMP_GAIN = 51.0
INAMP_OFFSET_V = 1.25
COLD_JUNCTION_REGISTER = "TEMPERATURE_DEVICE_K"


def _current_loop_value(voltage, low, high):
    current = finite_number(voltage) / SHUNT_VOLTS_PER_MA
    if current < 3.6:
        raise ValueError("Current loop signal below 3.6 mA")
    return low + (current - 4.0) * (high - low) / 16.0


def type_t_celsius(voltage, cold_junction_k):
    if cold_junction_k is None:
        raise ValueError("No cold-junction temperature")
    from labjack import ljm

    thermocouple_v = (finite_number(voltage) - INAMP_OFFSET_V) / INAMP_GAIN
    return ljm.tcVoltsToTemp(6008, thermocouple_v, finite_number(cold_junction_k)) - 273.15


SENSOR_CONFIGS = {
    "discharge_pressure": {
        "label": "Compressor Discharge Pressure", "unit": "psig", "pin": "AIN0",
        "calibration": partial(_current_loop_value, low=0, high=60),
    },
    "suction_pressure": {
        "label": "Compressor Suction Pressure", "unit": "psig", "pin": "AIN1",
        # 4 mA is 30 inHg vacuum and 20 mA is atmospheric pressure.
        "calibration": partial(_current_loop_value, low=-30 * PSI_PER_INHG, high=0),
    },
    "motor_current": {
        "label": "Motor Current", "unit": "A", "pin": "AIN2",
        "calibration": partial(_current_loop_value, low=0, high=10),
    },
}
THERMOCOUPLES = {
    "tc_1": ("TC-1 Low Pressure Receiver", "AIN4"),
    "tc_2": ("TC-2 Evaporator Inlet", "AIN5"),
    "tc_3": ("TC-3 Evaporator Outlet", "AIN6"),
    "tc_4": ("TC-4 Condenser Inlet", "AIN7"),
    "tc_5": ("TC-5 Condenser Outlet", "AIN8"),
    "tc_6": ("TC-6 Compressor Outlet", "AIN9"),
    "tc_7": ("TC-7 Compressor Inlet", "AIN10"),
}
AIN_CONFIGS = {
    **{sensor["pin"]: {"NEGATIVE_CH": 199, "RANGE": 10.0, "RESOLUTION_INDEX": 1}
       for sensor in SENSOR_CONFIGS.values()},
    **{pin: {"NEGATIVE_CH": 199, "RANGE": 10.0, "RESOLUTION_INDEX": 8}
       for _, pin in THERMOCOUPLES.values()},
}
LOG_COLUMNS = {
    **{f"{label} (°C)": ("sensor", key) for key, (label, _) in THERMOCOUPLES.items()},
    **{f"{sensor['label']} ({sensor['unit']})": ("sensor", key)
       for key, sensor in SENSOR_CONFIGS.items()},
}

# Layout coordinates use the updated PNG's 2652 × 1890 crop.
# Inlet and outlet placements follow the flow arrows on the supplied P&ID.
DIAGRAM_SIZE = (2652, 1890)
DIAGRAM_BOUNDS = (-20, -225, DIAGRAM_SIZE[0] + 20, DIAGRAM_SIZE[1] + 20)
DIAGRAM_READOUTS = {
    # The midpoint of this edge of the value box sits on the printed dash.
    "tc_1": ((1090, 33), "s"),
    "tc_2": ((1384, 352), "w"),
    "tc_3": ((1382, 793), "w"),
    "tc_4": ((1570, 1262), "s"),
    "tc_5": ((2449, 1149), "s"),
    "tc_6": ((899, 1717), "w"),
    "tc_7": ((893, 1522), "w"),
    "motor_current": ((373, 1599), "s"),
    "suction_pressure": ((2257, 619), "w"),
    "discharge_pressure": ((1986, 541), "e"),
}
