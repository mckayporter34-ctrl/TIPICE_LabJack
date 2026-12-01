# TIPICE LabJack Control System

This repository contains the software for controlling and monitoring various laboratory apparatuses in the BYU Chemical Engineering Lab using LabJack T7 hardware.

## Architecture

For the Pi session API, process-data relay, and staged desktop rollout, see
[Historian relay deployment](docs/historian-relay.md).

The logging controls show database upload status separately from the local CSV
sample count. The database count increases only after InfluxDB acknowledges a
sample; the last successful upload time is shown in the computer's local time.
Missing credentials/dependencies, upload errors, and failed/dropped sample counts
are displayed there. Failed uploads are not automatically replayed; the local CSV
retains the captured data when database writes fail. Counts reset for each run.
After stopping, allow pending uploads to finish before starting another run.

Each new database run ID includes the chosen experiment name, local date/time,
and a UUID, so simultaneous runs on different PCs do not share a tag. Existing
run IDs are unchanged. Desktop and Pi polling apparatus tags share the mapping
in `core/unit_ops.py`: `STHX1`–`STHX3`, `CatMeth1`–`CatMeth2`, `PC`, and `NNF1`.
Only future Pi polling writes use these canonical tags; queries for older Pi
data must still include the legacy names. Deploy the shared `core` package
alongside the historian script.

The development selector includes **Pump Cart → Units #1–4**, sized for a
1366×768 laptop display with a single main-flow PID and animated P&ID.
Carts #2–4 use 4–20 mA = 0–12 m³/h main flow meters and display/log GPM
(0–52.83 GPM). All four carts share the same sensor wiring and other calibrations.
See [Pump Cart notes](docs/pump-cart.md) for label positions, channels and TODOs.

The system is built with a modular architecture:
- `main.py`: The entry point for the application. It launches a unified dashboard where users can select which apparatus to control.
- `configs/`: Contains configuration files for each apparatus (e.g., Packed Column, Pump Cart, Shell & Tube Heat Exchanger, Catalytic Methanation). These dictate the UI layout, sensor mappings, and control loops for the specific setup.
- `core/`: Contains the core logic that is shared across all modules, including:
  - `base_app.py`: The foundation for the GUI control panels.
  - `labjack_interface.py`: Handles communication with the LabJack T7 devices.
  - `sensor.py`: Defines sensor scaling, optional exponential filtering, and raw readings.
  - `control_loop.py`, `pid_controller.py`: Logic for automated control.
  - `data_logger.py`: Handles data logging to CSV.
  - `ui_builders.py`: Reusable UI components.

## Prerequisites: LabJack LJM Software

Before running this application, you **must** install the official LabJack LJM software (drivers) on your operating system. The Python library (`labjack-ljm`) is merely a wrapper and will fail if the underlying OS drivers are missing.

- **Windows**: Download and install the [LabJack LJM Installer for Windows](https://labjack.com/pages/support?doc=/software-driver/installer-downloads/ljm-software-installers-t4-t7-digit/#windows).
- **macOS**: Download and install the [LabJack LJM Installer for macOS](https://labjack.com/pages/support?doc=/software-driver/installer-downloads/ljm-software-installers-t4-t7-digit/#mac-os-x).
- **Linux**: Download and install the [LabJack LJM Installer for Linux](https://labjack.com/pages/support?doc=/software-driver/installer-downloads/ljm-software-installers-t4-t7-digit/#linux).

Ensure the device is powered and connected (via USB or Ethernet) before launching the software.

## Setup & Running Instructions

**Python 3.9.12 is the lab compatibility baseline.** Python 3.9.12 and newer
versions are accepted. Existing lab environments using Python 3.9.12 can be
reused; there is no Python 3.14 requirement. New installations need Python with
Tkinter support (included in the standard Windows and macOS installers).
The `.python-version` file selects 3.9.12 for compatible version managers.

The setup scripts create a virtual environment and install the dependencies
listed in `requirements.txt`. Setup and launch both check the environment's
Python version, and direct application startup checks it before importing GUI
or LabJack dependencies. An incompatible environment is never upgraded in place.
On Python 3.9, requirements select Pillow below 12 and NumPy below 2.1; pip
selects compatible releases of the remaining dependencies using their Python
version metadata.

### On Windows

1. Use the installed Python 3.9.12 or newer. For a new installation, include the
   Python launcher or add Python to PATH. Setup prefers `py -3.9`, then checks
   `python3.9`, `python`, and `py -3`, accepting versions at or above 3.9.12.
2. Double-click `setup.bat` (or run it in the command prompt).
3. To start the GUI, double-click `run.bat`.

Both batch files locate the project from their own location, including when
started from a shortcut or another working directory. Development GUI layout
and Windows verification details are in [Windows GUI checks](docs/windows-gui-checks.md).

### On macOS / Linux

1. Use Python 3.9.12 or newer with Tkinter. Setup prefers `python3.9` on PATH,
   then checks `python3` and `python` for a compatible version.
2. Open a terminal in the project directory and run the setup script:
   ```bash
   ./setup.sh
   ```
3. To start the GUI, run:
   ```bash
   ./run.sh
   ```

### Updating an existing lab installation

Updating the source code does not change the Python version inside `.venv`.
If `.venv` already uses Python 3.9.12 or newer, run setup again to install the
current requirements, then launch normally. A Python 3.14 environment remains
compatible and does not need rebuilding.

If the environment is older than 3.9.12 or you want to switch a Python 3.14
environment back to the lab's Python 3.9.12, close the application and rename
the old environment first. Ensure Python 3.9.12 is installed and selected by
`py -3.9` (Windows) or `python3.9` (macOS/Linux), then run setup again.
For example, from the project directory in Windows PowerShell:

```powershell
Rename-Item .venv .venv-old
.\setup.bat
.\.venv\Scripts\python.exe --version
.\run.bat
```

On macOS/Linux:

```sh
mv .venv .venv-old
./setup.sh
.venv/bin/python --version
./run.sh
```

Use `.venv-old-2`, etc. if `.venv-old` already exists; these backups are ignored
by Git. The version check should report Python 3.9.12 or newer. Only rename
`.venv`; configurations, local credentials, and recorded data stay in their
existing locations. Run setup again when dependencies change. A compatible
environment is reused.

## Legacy Code

Older standalone versions of the code and legacy scripts have been moved to the `Archive/` directory to keep the main repository clean.

## Development systems

The main selector shows the Shell & Tube Heat Exchangers, Catalytic Methanation,
and Packed Column. Use the **Development** button at the top of the selector and
enter `dietcoke` to access Airflow, Non-Newtonian Fluids, Pump Carts,
Refrigeration Carts, and Conduction Carts. An incorrect password
or Cancel leaves the selector locked. **Back to Main Selector** locks the
development section again; returning from a development control panel keeps you
in that section until you leave it or close the application.

This password is an operator access gate in the desktop interface. Anyone with
access to the source code can change it.

Development units have `DEVICE_MANAGER_ENABLED = False` in their
configurations. They connect without a Student ID or device-manager
checkout/release requests. Other systems keep device-manager checkout enabled
by default.

For managed systems, a busy-machine prompt allows the operator to take over
another session. While connected, the app checks session ownership every three
seconds and disconnects if the device manager reports a different owner.
Development systems skip checkout, release, and session heartbeat requests.

Selector titles, unit labels, image paths, and launch modules are assigned in
`configs/__init__.py`. The Non-Newtonian card uses
`images/Non_Newtonian_Apparatus.png`. Each control panel's P&ID is assigned
separately by `PID_IMAGE` in its apparatus configuration.

## Airflow System

In **Development**, choose **Launch Unit** on the **Air Flow Meters** card. It uses the
supplied airflow P&ID, with ΔP readings on the canvas and
entrance pressures in the panel below. See [airflow setup and channel mapping](docs/airflow.md)
for the workbook mapping and hardware settings to verify before commissioning.

## Non-Newtonian Fluids

Select **Unit #1 (Small Pipe)** or **Unit #2 (Large Pipe)** in the
**Non-Newtonian Fluids** dropdown on the Development selector.
Each supplied P&ID shows live temperature, pressure drop, flow and
output command. Unit #1 controls pump speed with 0–10 V; Unit #2 controls a
0–5 V valve to regulate 0–45 GPM flow. Unit #2 reads a Type K thermocouple
directly across AIN0–AIN1, applies a 5-second exponential filter to the display,
and logs both filtered and raw temperatures in °C. See the
[Non-Newtonian setup and operation guide](docs/nonnewtonian.md) for channel
assignments, operation and initial tuning settings.

## Refrigeration Carts

Open **Development → Refrigeration** and select **Unit #1 (Lisa)** or **Unit #2
(Homer)**. The P&ID shows TC-1 through TC-7 with their locations, compressor
suction and discharge pressure in psig, and motor current in A. Data logging
is available after connecting over USB or Ethernet.

Both carts use AIN0–AIN2 for the 4–20 mA signals and AIN4–AIN10 for the Type T
thermocouples. Pressure and current use the LJTick-CurrentShunt response of
0.472–2.360 V. The suction transmitter's 30–0 inHg vacuum span becomes
−14.73–0 psig. The thermocouple conversion uses the lab's 51× InAmp3 setting,
1.25 V offset, and the T7 internal temperature as an estimate for the cold
junction. Check the installed shunts, amplifier settings, and cold-junction
temperature on each cart during commissioning.

## Conduction Carts

Open **Development → Conduction Carts** and select **Cart #1 (Frodo)** or
**Cart #2 (Sam)**. Click a thermocouple's button to show or hide its temperature
in °C. The label gives the case number followed by the sensor number, counted
from the bottom of the case. The display starts with every reading hidden.

On Frodo, open **Heater Setpoints** to apply individual manual power settings or
use **Set All** to apply the same percentage to all eight heaters. Sam uses
the cart's physical heater controls. Both carts' thermocouple channels and
Frodo's heater registers and 4–20 mA output calibration are pending in the cart
configurations.

## Historian logging

Local CSV logging also supports the InfluxDB historian. Each run captures the
Experiment ID with a date, time, and UUID suffix. The run label stays fixed
throughout the logging session. Network writes run separately so a historian
outage does not stop local CSV capture.

The tracked `.historian.local.json` enables relay mode and specifies the Pi API
address. Managed desktop apps send readings through the Pi and do not need an
InfluxDB token. Keep credentials out of this tracked file. Environment variables
override its settings.

For direct-mode clients and the repository's `Historian/Historian.py`, set
`INFLUX_TOKEN` privately in the environment. `INFLUX_URL`, `INFLUX_ORG`, and
`INFLUX_BUCKET` also accept environment overrides. Development apparatuses use
direct mode and require their own database credentials for uploads. Local CSV
logging continues when database uploads are unavailable.

See [historian relay deployment](docs/historian-relay.md) for the separate Pi
service and desktop rollout instructions.
