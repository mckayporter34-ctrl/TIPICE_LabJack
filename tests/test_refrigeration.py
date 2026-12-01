"""Refrigeration channel calibration and compact monitoring layout."""

import csv
import os
import tempfile
import tkinter as tk
import unittest
from itertools import combinations
from types import SimpleNamespace
from unittest.mock import Mock, patch

from configs import refrigeration, refrigeration_2
from core.safety import SafetyState
from test_airflow import FakeAirflowDAQ
from ui_test_support import gui_root


class FakeRefrigerationDAQ(FakeAirflowDAQ):
    def read(self, pin):
        self.reads.append(pin)
        if pin == refrigeration.COLD_JUNCTION_REGISTER:
            return 298.15
        return 1.416 if pin in ("AIN0", "AIN1", "AIN2") else 1.25


class RefrigerationTests(unittest.TestCase):
    def test_workbook_channels_and_signed_pressure_spans(self):
        for config in (refrigeration, refrigeration_2):
            for key, pin, low, high, unit in (
                ("discharge_pressure", "AIN0", 0, 60, "psig"),
                ("suction_pressure", "AIN1", -14.73462, 0, "psig"),
                ("motor_current", "AIN2", 0, 10, "A"),
            ):
                with self.subTest(unit=config.SYSTEM_NAME, channel=pin):
                    sensor = config.SENSOR_CONFIGS[key]
                    self.assertEqual((sensor["pin"], sensor["unit"]), (pin, unit))
                    for voltage, expected in ((0.472, low), (1.416, (low + high) / 2), (2.360, high)):
                        self.assertAlmostEqual(sensor["calibration"](voltage), expected)
                    with self.assertRaises(ValueError):
                        sensor["calibration"](0)
            locations = ("Low Pressure Receiver", "Evaporator Inlet", "Evaporator Outlet",
                         "Condenser Inlet", "Condenser Outlet", "Compressor Outlet", "Compressor Inlet")
            for number, location in enumerate(locations, 1):
                self.assertEqual(config.THERMOCOUPLES[f"tc_{number}"],
                                 (f"TC-{number} {location}", f"AIN{number + 3}"))

    def test_type_t_gain_offset_and_cold_junction(self):
        convert = Mock(return_value=303.15)
        ljm = SimpleNamespace(tcVoltsToTemp=convert)
        with patch.dict("sys.modules", {"labjack": SimpleNamespace(ljm=ljm)}):
            self.assertAlmostEqual(refrigeration.type_t_celsius(1.25 + 51 * 0.003, 298.15), 30)
            kind, volts, cold_junction = convert.call_args.args
            self.assertEqual(kind, 6008)
            self.assertAlmostEqual(volts, 0.003)
            self.assertAlmostEqual(cold_junction, 298.15)
            with self.assertRaises(ValueError):
                refrigeration.type_t_celsius(1.25, None)

    def test_both_units_log_sensor_values_without_enabling_outputs(self):
        root = tk.Tcl()
        ljm = SimpleNamespace(tcVoltsToTemp=lambda kind, volts, cold_junction: cold_junction)
        for config in (refrigeration, refrigeration_2):
            with self.subTest(unit=config.SYSTEM_NAME), tempfile.TemporaryDirectory() as folder, \
                    patch.dict("sys.modules", {"labjack": SimpleNamespace(ljm=ljm)}), \
                    patch("core.data_logger.INFLUX_TOKEN", ""), patch("tkinter._default_root", root):
                frame = config.FrameClass.__new__(config.FrameClass)
                frame.config, frame.daq = config, FakeRefrigerationDAQ()
                frame.daq.safety.register_safe_output("DAC0")
                frame.sensors = frame._build_sensors()
                frame.loops = frame._build_control_loops()
                frame._polling = True
                frame._main_power_on = False
                frame._loop_widgets = frame._switch_vars = {}
                frame._switch_widgets = frame._manual_analog_widgets = []
                frame._connection_status, frame._status_lbl, frame._toggle_logging_btn = Mock(), Mock(), Mock()
                frame._main_power_var = tk.BooleanVar(root, False)
                frame._connection_var, frame._logging_text_var = tk.StringVar(root), tk.StringVar(root)
                frame._logging_reminder_var = tk.StringVar(root)
                frame._data_point_count = tk.IntVar(root)
                frame._log_interval_var = tk.DoubleVar(root, 1.0)
                frame._open_data_after_run_var = tk.BooleanVar(root, False)
                frame._experiment_id_var = tk.StringVar(root, "refrigeration_test")
                frame.student_id_var = tk.StringVar(root)
                frame.after, frame.after_cancel = Mock(), Mock()
                frame._build_logger()
                frame.logger._folder = folder

                frame._update_all_sensors()
                self.assertFalse(frame.daq.reads)
                frame._on_connection_choice("USB")
                self.assertEqual(frame.daq.safety.state, SafetyState.CONNECTED_SAFE)
                self.assertFalse(frame.loops)
                frame._update_all_sensors()
                self.assertCountEqual(frame.daq.reads, [config.COLD_JUNCTION_REGISTER, *config.AIN_CONFIGS])
                frame._on_toggle_logging()
                path = frame.logger.filepath
                frame._on_connection_choice("Disconnect")
                self.assertFalse(frame.logger.is_logging)
                self.assertEqual(frame.sensors["tc_7"].value_var.get(), "---")
                self.assertTrue(all(register.startswith("AIN") for register, _ in frame.daq.writes))
                self.assertEqual(frame.logger._unit_op, config.UNIT_OP)
                with open(path, newline="", encoding="utf-8") as stream:
                    row = next(csv.DictReader(stream))
                self.assertEqual(float(row["TC-7 Compressor Inlet (°C)"]), 25.0)
                self.assertEqual(float(row["Compressor Suction Pressure (psig)"]), -7.37)
                self.assertEqual(float(row["Compressor Discharge Pressure (psig)"]), 30.0)
                self.assertEqual(float(row["Motor Current (A)"]), 5.0)

    @unittest.skipUnless(os.environ.get("LABJACK_GUI_TESTS") == "1", "requires a window server")
    def test_both_units_fit_the_laptop_window(self):
        root = gui_root()
        for config in (refrigeration, refrigeration_2):
            with self.subTest(unit=config.SYSTEM_NAME):
                frame = config.FrameClass(root, config, FakeRefrigerationDAQ())
                try:
                    frame.pack(fill="both", expand=True)
                    root.deiconify()
                    for size in ("1000x700", "1320x700"):
                        root.geometry(size)
                        root.update()
                        canvas = frame._pid
                        bounds = {key: canvas.bbox(*items) for key, items in frame._readouts.items()}
                        self.assertEqual(set(bounds), set(frame.sensors))
                        for key, (value, _, _) in frame._readouts.items():
                            x, y = canvas.coords(value)
                            left, top, right, bottom = canvas.bbox(value)
                            anchor = config.DIAGRAM_READOUTS[key][1]
                            edge_points = {
                                "s": ((left + right) / 2, bottom),
                                "w": (left, (top + bottom) / 2),
                                "e": (right, (top + bottom) / 2),
                            }
                            edge_x, edge_y = edge_points[anchor]
                            self.assertAlmostEqual(x, edge_x, delta=1)
                            self.assertAlmostEqual(y, edge_y, delta=1)
                        for left, top, right, bottom in bounds.values():
                            self.assertTrue(0 <= left < right <= canvas.winfo_width())
                            self.assertTrue(0 <= top < bottom <= canvas.winfo_height())
                        for (key_a, a), (key_b, b) in combinations(bounds.items(), 2):
                            self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or
                                            a[3] <= b[1] or b[3] <= a[1], (size, key_a, a, key_b, b))
                    self.assertFalse(frame.loops)
                    self.assertFalse(hasattr(frame, "_power_switch"))
                finally:
                    frame.destroy()
                    root.withdraw()
