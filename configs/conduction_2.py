"""Conduction Cart #2 (Sam) uses local manual heater controls."""

from configs.conduction import (
    COLD_JUNCTION_REGISTER,
    DEVICE_MANAGER_ENABLED,
    DIAGRAM_COLUMNS,
    DIAGRAM_DIVIDER_X,
    DIAGRAM_READOUTS,
    DIAGRAM_ROWS,
    FrameClass,
    LOG_COLUMNS,
    PID_IMAGE,
    WINDOW_SIZE,
)

SYSTEM_NAME = "Conduction Cart #2 (Sam)"
UNIT_OP = "Conduction2"
ETHERNET_ADDRESS = ""
LOG_FOLDER = "Conduction2_LoggedData"

THERMOCOUPLE_CHANNELS = dict.fromkeys(DIAGRAM_READOUTS, "TODO")
AIN_CONFIGS = {}
HEATER_OUTPUTS = {}
