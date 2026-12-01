"""Conduction diagram placement, hidden readings, and manual heater commands."""

from itertools import combinations
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from PIL import Image

from apps.conduction import ConductionFrame
from configs import conduction, conduction_2, pump_cart
from core.safety import SafetyState
from test_airflow import FakeAirflowDAQ


class ConductionTests(unittest.TestCase):
    def test_both_carts_have_one_bottom_up_readout_per_probe(self):
        counts = (1, 2, 2, 3, 2, 3, 2, 2)
        for cart in (conduction, conduction_2):
            self.assertEqual(cart.WINDOW_SIZE, pump_cart.WINDOW_SIZE)
            labels = []
            for case, count in enumerate(counts, 1):
                case_labels = [f"{case}.{probe}" for probe in range(1, count + 1)]
                heights = [cart.DIAGRAM_READOUTS[label][2][1] for label in case_labels]
                self.assertEqual(heights, sorted(heights, reverse=True))
                labels.extend(case_labels)
            self.assertEqual(set(cart.THERMOCOUPLE_CHANNELS), set(labels))
            self.assertEqual(set(cart.THERMOCOUPLE_CHANNELS.values()), {"TODO"})
        self.assertEqual(set(conduction.HEATER_OUTPUTS), set(range(1, 9)))
        self.assertTrue(all(output["pin"] == "TODO" for output in conduction.HEATER_OUTPUTS.values()))
        self.assertFalse(conduction_2.HEATER_OUTPUTS)

    def test_diagram_buttons_align_with_corner_joins_and_no_overlap(self):
        frame = object.__new__(ConductionFrame)
        frame.config = conduction
        frame._pid = Mock()
        frame._diagram_item = "diagram"
        frame._readouts = {label: (label, Mock()) for label in conduction.DIAGRAM_READOUTS}
        frame._readout_lines = {label: f"line_{label}" for label in conduction.DIAGRAM_READOUTS}
        columns = (
            ("1.1", "2.1", "2.2"), ("3.1", "3.2", "4.1", "4.2", "4.3"),
            ("5.1", "5.2", "6.1", "6.2", "6.3"), ("7.1", "7.2", "8.1", "8.2"),
        )
        rows = (
            ("1.1", "3.2", "5.2", "7.2"), ("3.1", "5.1", "7.1"),
            ("2.2", "4.3", "6.3", "8.2"), ("4.2", "6.2"), ("2.1", "4.1", "6.1", "8.1"),
        )
        bent_labels = set(rows[1] + rows[4])
        with Image.open(conduction.PID_IMAGE) as image:
            frame._diagram_image = image
            for _, _, start, end in conduction.DIAGRAM_READOUTS.values():
                self.assertEqual(image.getpixel(start), (0, 71, 186, 255))
                self.assertEqual(image.getpixel(end), (0, 71, 186, 255))
            for width, height in ((1284, 510), (964, 510)):
                frame._pid.coords.reset_mock()
                frame._pid.itemconfigure.reset_mock()
                with patch("apps.conduction.ImageTk.PhotoImage") as photo:
                    frame._resize_diagram(SimpleNamespace(width=width, height=height))
                positions = {call.args[0]: call.args[1:] for call in frame._pid.coords.call_args_list}
                widths = {call.args[0]: call.kwargs["width"] for call in frame._pid.itemconfigure.call_args_list
                          if "width" in call.kwargs}
                left, top = positions["diagram"]
                resized_width, resized_height = photo.call_args.args[0].size
                divider_x = left + conduction.DIAGRAM_DIVIDER_X * resized_width / image.width
                bounds = []
                for label, line in frame._readout_lines.items():
                    x, y = positions[label]
                    start_x, start_y, join_x, join_y = positions[line]
                    _, _, (blue_x, blue_y), _ = conduction.DIAGRAM_READOUTS[label]
                    self.assertAlmostEqual(start_x, left + blue_x * resized_width / image.width)
                    self.assertAlmostEqual(start_y, top + blue_y * resized_height / image.height)
                    right, lower = x + widths[label], y + frame.READOUT_HEIGHT
                    self.assertTrue(0 <= x < right <= width)
                    self.assertTrue(0 <= y < lower <= height)
                    self.assertEqual(join_x, x)
                    if label in bent_labels:
                        self.assertEqual(join_y, y)
                    else:
                        self.assertLess(y, join_y)
                        self.assertLess(join_y, lower)
                    if label in columns[2]:
                        self.assertLess(right, divider_x)
                    bounds.append((x, y, right, lower))
                for column in columns:
                    self.assertEqual(len({positions[label][0] for label in column}), 1)
                for row in rows:
                    self.assertEqual(len({positions[label][1] for label in row}), 1)
                for a, b in combinations(bounds, 2):
                    self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    def test_readings_stay_hidden_until_their_own_button_is_pressed(self):
        root = tk.Tcl()
        frame = object.__new__(ConductionFrame)
        frame.config = SimpleNamespace(THERMOCOUPLE_CHANNELS={"1.1": "AIN4", "2.1": "AIN5"},
                                       COLD_JUNCTION_REGISTER=conduction.COLD_JUNCTION_REGISTER)
        frame.daq = FakeAirflowDAQ()
        frame.daq.connect()
        frame.daq.read = Mock(side_effect=lambda pin: 298.15 if pin == "TEMPERATURE_DEVICE_K" else 0.002)
        frame._polling = True
        frame.after = Mock()
        frame._revealed = set()
        frame._readouts = {"1.1": (1, Mock()), "2.1": (2, Mock())}
        convert = Mock(return_value=303.15)
        with patch("tkinter._default_root", root), patch.dict(
                "sys.modules", {"labjack": SimpleNamespace(ljm=SimpleNamespace(tcVoltsToTemp=convert))}):
            frame.sensors = frame._build_sensors()
            frame._update_all_sensors()
            hidden = frame._readouts["1.1"][1]
            hidden.configure.assert_not_called()
            self.assertEqual(frame.sensors["2.1"].value_var.get(), "30.0")
            convert.assert_called_with(6004, 0.002, 298.15)
            frame._toggle_temperature("1.1")
            hidden.configure.assert_called_once_with(text="1.1  30.0 °C")
            frame._readouts["2.1"][1].configure.assert_not_called()
            frame._toggle_temperature("1.1")
            hidden.configure.assert_called_with(text="1.1  Show")

    def test_set_all_and_individual_commands_require_valid_setpoints_and_mapped_outputs(self):
        frame = object.__new__(ConductionFrame)
        frame.config = SimpleNamespace(HEATER_OUTPUTS=conduction.HEATER_OUTPUTS, AIN_CONFIGS={})
        frame.daq = FakeAirflowDAQ()
        frame._active_heaters = {}
        frame._heater_setpoints = dict.fromkeys(conduction.HEATER_OUTPUTS, 0.0)
        frame._heater_popup, frame._heater_status, frame._set_all_field = Mock(), Mock(), Mock()
        frame._heater_fields = {case: Mock() for case in conduction.HEATER_OUTPUTS}
        frame._revealed, frame.sensors = set(), {}
        frame.logger = SimpleNamespace(is_logging=False)
        frame._status_lbl, frame._connection_var, frame._validate_experiment_id = Mock(), Mock(), Mock()
        frame._connect("T7", "USB", "ANY")
        self.assertEqual(frame.daq.safety.state, SafetyState.CONNECTED_SAFE)
        frame._set_all_field.get.return_value = "42.5"
        frame._apply_heaters(set_all=True)
        self.assertEqual(set(frame._heater_setpoints.values()), {42.5})
        self.assertEqual(frame.daq.writes, [])

        frame.config.HEATER_OUTPUTS = {
            case: {"pin": f"TEST_OUTPUT_{case}", "signal_at_4_ma": 1.0, "signal_at_20_ma": 5.0}
            for case in conduction.HEATER_OUTPUTS
        }
        off = [(output["pin"], 1.0) for output in frame.config.HEATER_OUTPUTS.values()]
        frame._connect("T7", "USB", "ANY")
        self.assertEqual(frame.daq.writes, off)
        self.assertEqual(set(frame._heater_setpoints.values()), {0.0})
        frame._set_all_field.get.return_value = "50"
        frame._apply_heaters(set_all=True)
        self.assertEqual(frame.daq.writes[8:], [(pin, 3.0) for pin, _ in off])
        frame._set_all_field.get.return_value = "101"
        frame._apply_heaters(set_all=True)
        self.assertEqual(len(frame.daq.writes), 16)
        for case, field in frame._heater_fields.items():
            field.get.return_value = str(case * 10)
        frame._apply_heaters()
        self.assertAlmostEqual(frame.daq.writes[-1][1], 4.2)

        write = frame.daq.write

        def fail_on_second_output(pin, value):
            if pin == off[1][0]:
                raise OSError("Output unavailable")
            write(pin, value)

        frame.daq.write = Mock(side_effect=fail_on_second_output)
        with patch("apps.conduction.messagebox.showerror") as error:
            frame._apply_heaters()
        error.assert_called_once()
        self.assertFalse(frame.daq.is_connected)
        self.assertEqual(frame.daq.writes[-8:], off)
        self.assertEqual(set(frame._heater_setpoints.values()), {0.0})
