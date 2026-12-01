"""Conduction Cart #1 (Frodo) and diagram settings shared by both carts.

I/O source: Development/New_system_implementation.xlsx, "Concduction Carts".
"""

from pathlib import Path

from apps.conduction import ConductionFrame

FrameClass = ConductionFrame
SYSTEM_NAME = "Conduction Cart #1 (Frodo)"
UNIT_OP = "Conduction1"
WINDOW_SIZE = "1320x700"
DEVICE_MANAGER_ENABLED = False
ETHERNET_ADDRESS = ""
LOG_FOLDER = "Conduction1_LoggedData"
PID_IMAGE = str(Path(__file__).resolve().parents[1] / "PI diagrams" / "Conduction_Carts.png")

# The four columns and five rows use the supplied PNG's pixel coordinates.
# Bent leaders join the top-left corner. The other leaders join the left edge.
DIAGRAM_COLUMNS = (634, 1765, 2840, 4028)
DIAGRAM_ROWS = ((146, "side"), (319, "corner"), (1184, "side"),
                (1336, "side"), (1440, "corner"))
DIAGRAM_DIVIDER_X = 3272

# Each entry gives its grid column and row, then the start and end of the original
# blue segment outside the case. Within each case, .1 is the lowest thermocouple.
DIAGRAM_READOUTS = {
    "1.1": (0, 0, (600, 187), (685, 186)),
    "2.1": (0, 4, (600, 1399), (727, 1480)),
    "2.2": (0, 2, (600, 1227), (722, 1226)),
    "3.1": (1, 1, (1730, 280), (1832, 345)),
    "3.2": (1, 0, (1730, 106), (1811, 106)),
    "4.1": (1, 4, (1730, 1411), (1809, 1535)),
    "4.2": (1, 3, (1730, 1308), (1791, 1307)),
    "4.3": (1, 2, (1730, 1146), (1784, 1146)),
    "5.1": (2, 1, (2815, 291), (2900, 345)),
    "5.2": (2, 0, (2815, 106), (2902, 106)),
    "6.1": (2, 4, (2815, 1409), (2879, 1504)),
    "6.2": (2, 3, (2815, 1308), (2922, 1307)),
    "6.3": (2, 2, (2815, 1147), (2932, 1146)),
    "7.1": (3, 1, (3993, 287), (4084, 345)),
    "7.2": (3, 0, (3993, 107), (4085, 106)),
    "8.1": (3, 4, (3993, 1401), (4102, 1471)),
    "8.2": (3, 2, (3993, 1232), (4102, 1231)),
}

# Assign the Type K voltage inputs and their AIN settings during commissioning.
THERMOCOUPLE_CHANNELS = dict.fromkeys(DIAGRAM_READOUTS, "TODO")
AIN_CONFIGS = {}
COLD_JUNCTION_REGISTER = "TEMPERATURE_DEVICE_K"
LOG_COLUMNS = {f"TC {label} (°C)": ("sensor", label) for label in DIAGRAM_READOUTS}

# Each heater uses 4–20 mA. Set the LabJack register and the two calibrated
# register values that produce 4 mA (0%) and 20 mA (100%) at the heater.
HEATER_OUTPUTS = {
    case: {"pin": "TODO", "signal_at_4_ma": None, "signal_at_20_ma": None}
    for case in range(1, 9)
}
