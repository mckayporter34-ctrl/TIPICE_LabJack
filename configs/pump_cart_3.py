"""Pump Cart #3: shared cart wiring, with a 0–12 m³/h main flow meter."""

from copy import deepcopy
from functools import partial

from configs.pump_cart import *  # Shared sensors, wiring, outputs and layout.
from configs.pump_cart import _main_flow, _temperature

UNIT_NUMBER = 3
SYSTEM_NAME = "Pump Cart #3"
LOG_FOLDER = "PumpCart3_LoggedData"

# Convert m³/h to US gallons/minute using 3.785411784 L per US gallon.
MAIN_FLOW_MAX_GPM = 12.0 * 1000.0 / (3.785411784 * 60.0)
CONTROL_LOOP_CONFIGS = deepcopy(CONTROL_LOOP_CONFIGS)
CONTROL_LOOP_CONFIGS["flowrate"].update(
    calibration=partial(_main_flow, minimum_gpm=0.0, maximum_gpm=MAIN_FLOW_MAX_GPM),
    setpoint_max=MAIN_FLOW_MAX_GPM,
)

# Each cart keeps its own cold-junction sample for the shared Type K conversion.
_cj_temp_c = [float("nan")]
SENSOR_CONFIGS = deepcopy(SENSOR_CONFIGS)
SENSOR_CONFIGS["fluid_temperature"]["calibration"] = partial(
    _temperature, cold_junction_c=_cj_temp_c,
)
