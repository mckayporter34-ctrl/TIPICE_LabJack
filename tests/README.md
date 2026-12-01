# Regression checks

Run setup first and use the project's virtual environment for all checks.
The compatibility baseline is Python 3.9.12; newer Python versions are also
accepted. On Windows, replace `.venv/bin/python` below with
`.\.venv\Scripts\python.exe`.

Run the controller-input and CSV-writer tests without a window server:

```sh
.venv/bin/python -m unittest discover -s tests -v
```

Run the full suite, including actual Tkinter widgets with fake LabJack I/O, from a
desktop session with Tkinter and Pillow installed:

```sh
LABJACK_GUI_TESTS=1 .venv/bin/python -m unittest discover -s tests -v
```

In PowerShell, set `$env:LABJACK_GUI_TESTS = '1'` before running the same Python
command. These tests never connect to a LabJack or require its drivers.
Temporary CSV files are created outside apparatus log folders and removed.

Coverage includes the registered apparatus configurations and the standalone Pump
Cart prototype: manual setpoint editing, AUTO locking against typing and spinbox arrows,
power cycling, packed-column selection, numeric input messages and partial edits,
and orange He cylinders on both catalytic units. Logging checks cover invalid
tuning, failed sensor/source callbacks, NaN/infinity, UI-thread ownership,
recovery, row counts, rapid restart, file-open/write failures, and cleanup.

The suite includes headless checks and desktop checks that run only with
`LABJACK_GUI_TESTS=1`. The injected invalid values and disk-full exception
intentionally produce warning
and error log output; the final unittest result determines success.
Physical control performance and apparatus commissioning were not tested.

`test_runtime.py` verifies that Python 3.9.12 and newer versions are accepted,
older versions are rejected, and both application entry points reject
an incompatible runtime before loading GUI or hardware dependencies.

## Airflow checks

`test_airflow.py` adds six checks for the workbook's channel ranges, Type T
conversion arguments, complete input logging, ΔP and temperature overlays, entrance-pressure
placement, standard-window fit, manual/AUTO states, valve command bounds, shutdown,
and failed cold-junction compensation. Three use real Tk widgets with fake I/O:

```sh
LABJACK_GUI_TESTS=1 .venv/bin/python -m unittest discover -s tests -p test_airflow.py -v
```

No test connects to lab hardware or a real historian. Hardware gain, valve transfer function, and
control tuning still require commissioning on the apparatus.

## Non-Newtonian checks

`test_nonnewtonian.py` checks the legacy channel/calibration mapping, dashboard
registration, 0–10 V manual/PID output limits, continued 0–5 V scaling for existing
systems, pump gating, invalid inputs, and AUTO sensor/output failures. Desktop
tests also cover P&ID overlay placement, themes, active-low pump start/stop,
reconnect, shutdown, configuration failure, and CSV logging:

```sh
LABJACK_GUI_TESTS=1 .venv/bin/python -m unittest discover -s tests -p test_nonnewtonian.py -v
```

Unit #2 checks cover the workbook channel assignments, 0–45 GPM and 0–50 inches
WC scaling, direct AIN0–AIN1 differential Type K conversion and cold-junction compensation,
0–5 V manual/AUTO valve output, active-high pump behavior, shutdown/faults,
P&ID layout, Ethernet address prompting, CSV logging, and both dashboard dropdown
launch targets using the Small Pipe/Large Pipe labels and current apparatus image.
Unit #1 retains its separate active-low pump and 0–10 V speed output.
Both units also check immediate control/logging access with the pump OFF,
Unit #1 pump-speed gating, independent Unit #2 manual valve positioning,
paused AUTO flow control while stopped, red/green pump status above the pump,
centered temperature/flow boxes, and removal of the lower voltage-mapping text.
Layout assertions also cover the aligned output/pressure readouts, setpoint/mode
and measurement/manual controls, centered PID fields, and apparatus-image tiles.

`test_development_layout.py` builds all three development screens at three Tk
font scales in both Forest themes and standard ttk. On Windows it also checks
the available Windows themes. It checks readout separation, control sizing, and
scroll access at a smaller window size. See
[Windows GUI checks](../docs/windows-gui-checks.md) for the native Windows test
procedure and the limits of macOS font-scale simulation.

`test_sensor.py` checks optional exponential smoothing, the 5-second step
response with irregular sample intervals, retained calculation precision,
unfiltered defaults, and resets after errors. Unit #2's headless integration
checks verify that one thermocouple sample feeds the filtered display and both
temperature CSV columns, and that read failures and reconnects clear history.

## Development selector and historian integration

`test_dashboard.py` checks cancellation and incorrect passwords, unlocking with
`dietcoke`, locking again on return to the main selector, blocked direct launches,
and return navigation from the development control panels. The desktop test
checks the three main cards, four development cards, and top navigation buttons.

The logger tests also check UI-thread snapshots, timestamped run labels that
stay fixed during a logging session, skipped bad
historian channels, and continued CSV logging during a slow historian failure.
Historian clients are mocked and GUI tests disable external historian writes.

`test_device_manager.py` checks USB/Ethernet connections without a Student ID or
checkout/release/heartbeat requests for all development units. Main systems retain
required IDs and checkout, including declined/accepted session takeovers,
ownership heartbeats, shutdown, rejected requests, and network outages. These checks
run without a window server, lab hardware, or a real device-manager API.

## Pump Carts #1–4

`test_pump_cart.py` covers development-only registration for all four carts, the single
main-flow PID, workbook channel/range mapping, Type K temperature through the
InAmp module on AIN1 with cold-junction failure/recovery checks,
TODO calibration handling, complete fit without scrollbars at 1366×768 and
1320×700 in Forest light/dark and standard ttk, all eight ΔP readouts, separate
manual pump speed/valve commands, export-resolution-independent layout,
flow-dash corners and open ends, main versus bypass
feedback, AIN7 pump pressure and calibrated AIN4 motor power in watts,
CSV contents and shutdown/fault behavior. Additional checks cover carts #2–4's
0–12 m³/h to GPM conversion at 4, 12 and 20 mA, low-signal errors, unchanged
sensor wiring/calibrations, separate cold-junction samples, cart labels,
52.83 GPM setpoint limits, selector launch targets, GPM CSV output and separate
historian tags. Sensor-to-CSV checks for all four carts also run headlessly.
Hardware and historian I/O
are fake. See [Pump Cart notes](../docs/pump-cart.md).
