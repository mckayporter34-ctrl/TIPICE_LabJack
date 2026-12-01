"""Refrigeration Unit #2 (Homer); shares Unit #1's I/O and diagram."""

from configs.refrigeration import (
    AIN_CONFIGS,
    COLD_JUNCTION_REGISTER,
    DEVICE_MANAGER_ENABLED,
    DIAGRAM_BOUNDS,
    DIAGRAM_READOUTS,
    DIAGRAM_SIZE,
    FrameClass,
    LOG_COLUMNS,
    PID_IMAGE,
    SENSOR_CONFIGS,
    THERMOCOUPLES,
    WINDOW_SIZE,
    type_t_celsius,
)

SYSTEM_NAME = "Refrigeration #2 (Homer)"
UNIT_OP = "Refrigeration2"
ETHERNET_ADDRESS = ""
LOG_FOLDER = "Refrigeration2_LoggedData"
