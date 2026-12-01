"""Conduction cart temperatures and optional manual heater controls."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageTk

from core.base_app import BaseAppFrame, DEFAULT_EXPERIMENT_ID, UPDATE_INTERVAL_MS
from core.numeric_entry import finite_number
from core.safety import SafetyState
from core.sensor import Sensor
from core.ui_builders import ensure_control_styles


class ConductionFrame(BaseAppFrame):
    READOUT_WIDTH = 94
    READOUT_HEIGHT = 24
    LEADER_COLOR = "#0047ba"

    def _build_sensors(self):
        self._cold_junction_k = None
        return {
            label: Sensor(label, label, "°C", "" if pin == "TODO" else pin, self._temperature_c)
            for label, pin in self.config.THERMOCOUPLE_CHANNELS.items()
        }

    def _temperature_c(self, voltage):
        from labjack import ljm

        return ljm.tcVoltsToTemp(
            6004, finite_number(voltage), finite_number(self._cold_junction_k)
        ) - 273.15

    def _build_ui(self):
        style = ttk.Style(self)
        ensure_control_styles(style)
        style.configure("Conduction.TButton", font=("Helvetica", -12), padding=(4, 0))
        style.configure("Conduction.Compact.TButton", font=("Helvetica", -10), padding=(1, 0))
        self._loop_widgets = {}
        self._active_heaters = {}
        self._heater_setpoints = dict.fromkeys(self.config.HEATER_OUTPUTS, 0.0)
        self._heater_popup = None
        self._heater_status = tk.StringVar(self)
        self._connection_choice = "Connect to LabJack"
        self._build_header_bar()

        body = ttk.Frame(self, padding=(8, 6))
        body.pack(fill="both", expand=True)
        toolbar = ttk.Frame(body)
        toolbar.pack(fill="x", pady=(0, 6))
        ttk.OptionMenu(toolbar, self._connection_var, "Connect to LabJack",
                       "USB", "Ethernet", "Disconnect",
                       command=self._on_connection_choice).pack(side="left")
        pending = sum(not sensor.is_configured() for sensor in self.sensors.values())
        if pending:
            ttk.Label(toolbar, text=f"{pending} thermocouple channels pending").pack(side="left", padx=12)
        if self.config.HEATER_OUTPUTS:
            ttk.Button(toolbar, text="Heater Setpoints", command=self._open_heater_popup).pack(side="right")
        self._build_logging(body)
        self._build_diagram(body)

    def _build_logging(self, parent):
        panel = ttk.LabelFrame(parent, text="Data Logging", padding=(8, 4))
        panel.pack(side="bottom", fill="x", pady=(6, 0))
        ttk.Label(panel, text="Experiment ID").grid(row=0, column=0, sticky="w")
        self._experiment_id_entry = ttk.Entry(panel, textvariable=self._experiment_id_var, width=14)
        self._experiment_id_entry.grid(row=0, column=1, padx=(6, 14))
        ttk.Label(panel, text="Interval (s)").grid(row=0, column=2, sticky="w")
        ttk.Spinbox(panel, from_=0.1, to=100, increment=0.1, width=6,
                    textvariable=self._log_interval_var).grid(row=0, column=3, padx=(6, 14))
        ttk.Label(panel, text="Data points").grid(row=0, column=4, sticky="w")
        ttk.Label(panel, textvariable=self._data_point_count, width=5).grid(row=0, column=5, padx=(6, 8))
        self._toggle_logging_btn = ttk.Checkbutton(panel, textvariable=self._logging_text_var,
                                                   style="ToggleButton", command=self._on_toggle_logging)
        self._toggle_logging_btn.grid(row=0, column=6, padx=(0, 10))
        self._build_logging_options(panel).grid(row=0, column=7, sticky="w")

    def _build_diagram(self, parent):
        diagram = ttk.LabelFrame(parent, text="Thermocouple Measurements", padding=6)
        diagram.pack(fill="both", expand=True)
        self._pid = tk.Canvas(diagram, width=900, height=410, bg="white", highlightthickness=0)
        self._pid.pack(fill="both", expand=True)
        with Image.open(self.config.PID_IMAGE) as source:
            artwork = source.convert("RGBA")
            self._diagram_image = Image.new("RGB", artwork.size, "white")
            self._diagram_image.paste(artwork, mask=artwork.getchannel("A"))
        # The canvas redraws the exposed ends so they can meet the aligned boxes.
        diagram_draw = ImageDraw.Draw(self._diagram_image)
        for _, _, (start_x, start_y), (end_x, end_y) in self.config.DIAGRAM_READOUTS.values():
            diagram_draw.rectangle((start_x, min(start_y, end_y) - 8,
                                    end_x + 8, max(start_y, end_y) + 8), fill="white")
        self._diagram_item = self._pid.create_image(0, 0, anchor="nw")
        self._readouts = {}
        self._readout_lines = {}
        self._revealed = set()
        for label in self.config.DIAGRAM_READOUTS:
            self._readout_lines[label] = self._pid.create_line(0, 0, 0, 0, fill=self.LEADER_COLOR,
                                                               capstyle="round")
            button = ttk.Button(self._pid, text=f"{label}  Show", style="Conduction.TButton",
                                command=lambda key=label: self._toggle_temperature(key))
            item = self._pid.create_window(0, 0, window=button, anchor="nw",
                                           width=self.READOUT_WIDTH, height=self.READOUT_HEIGHT)
            self._readouts[label] = (item, button)
        self._pid.bind("<Configure>", self._resize_diagram)

    def _resize_diagram(self, event):
        width, height = self._diagram_image.size
        scale = max(0.01, min((event.width - 20) / width, (event.height - 20) / height))
        resized = round(width * scale), round(height * scale)
        left, top = (event.width - resized[0]) / 2, (event.height - resized[1]) / 2
        scale_x, scale_y = resized[0] / width, resized[1] / height
        self._diagram_photo = ImageTk.PhotoImage(
            self._diagram_image.resize(resized, Image.Resampling.LANCZOS), master=self._pid)
        self._pid.coords(self._diagram_item, left, top)
        self._pid.itemconfigure(self._diagram_item, image=self._diagram_photo)
        column_x = [round(left + x * scale_x) for x in self.config.DIAGRAM_COLUMNS]
        # Keep all boxes the same width and clear of the forced-convection divider.
        divider_x = left + self.config.DIAGRAM_DIVIDER_X * scale_x
        box_width = min(self.READOUT_WIDTH, max(1, int(divider_x - column_x[2] - 3)))
        button_style = "Conduction.Compact.TButton" if box_width < 90 else "Conduction.TButton"
        for label, (column, row, (start_x, start_y), _) in self.config.DIAGRAM_READOUTS.items():
            item, button = self._readouts[label]
            row_y, join = self.config.DIAGRAM_ROWS[row]
            box_x, box_y = column_x[column], round(top + row_y * scale_y)
            leader_y = top + start_y * scale_y
            if join == "corner":
                join_y = box_y
            else:
                box_y -= self.READOUT_HEIGHT // 2
                join_y = min(max(leader_y, box_y + 2), box_y + self.READOUT_HEIGHT - 2)
            line = self._readout_lines[label]
            self._pid.coords(line, left + start_x * scale_x, leader_y, box_x, join_y)
            self._pid.itemconfigure(line, width=max(1, 8 * scale_y))
            self._pid.coords(item, box_x, box_y)
            self._pid.itemconfigure(item, width=box_width)
            button.configure(style=button_style)

    def _toggle_temperature(self, label):
        if label in self._revealed:
            self._revealed.remove(label)
        else:
            self._revealed.add(label)
        self._update_readout(label)

    def _update_readout(self, label):
        sensor = self.sensors[label]
        text = "Show"
        if label in self._revealed:
            if sensor.raw_value is not None:
                text = f"{sensor.value_var.get()} {sensor.unit}"
            elif not sensor.is_configured():
                text = "No input"
            else:
                text = sensor.value_var.get()
        _, button = self._readouts[label]
        button.configure(text=f"{label}  {text}")

    def _build_logger(self):
        self._unit_op = self.config.UNIT_OP
        super()._build_logger()

    def _validate_experiment_id(self, *_args):
        exp_id = self._experiment_id_var.get().strip()
        ready = (self.daq.is_connected and exp_id not in ("", DEFAULT_EXPERIMENT_ID)
                 and any(sensor.is_configured() for sensor in self.sensors.values()))
        self._toggle_logging_btn.configure(state="normal" if ready else "disabled")

    def _on_connection_choice(self, choice):
        if choice == "Ethernet" and not self.config.ETHERNET_ADDRESS:
            address = simpledialog.askstring("Ethernet Connection", "LabJack IP address or serial number:",
                                             parent=self.winfo_toplevel())
            if address and address.strip():
                self._connect("T7", "ETHERNET", address.strip())
            else:
                self._connection_var.set(self._connection_choice)
            return
        super()._on_connection_choice(choice)

    def _connect(self, model, connection, identifier):
        if self.daq.is_connected:
            self._disconnect()
        self.daq.safety.safe_outputs.clear()
        try:
            outputs = self._configured_heater_outputs()
            self.daq.connect(model, connection, identifier)
            for pin, off, _ in outputs.values():
                self.daq.safety.register_safe_output(pin, off)
            for pin, off, _ in outputs.values():
                self.daq._force_write(pin, off)
            for channel, settings in self.config.AIN_CONFIGS.items():
                for register, value in settings.items():
                    self.daq._force_write(f"{channel}_{register}", value)
            if outputs:
                self.daq.safety.transition_to(SafetyState.ENABLED)
                self._active_heaters = outputs
                self._reset_heater_setpoints()
        except Exception as exc:
            self._disconnect()
            self._status_lbl.configure(text="CONNECTION FAILED", foreground="red")
            messagebox.showerror("Connection Failed", str(exc), parent=self.winfo_toplevel())
            return
        self._status_lbl.configure(text="CONNECTED", foreground="green")
        self._connection_choice = "USB" if connection == "USB" else "Ethernet"
        self._connection_var.set(self._connection_choice)
        self._update_heater_status()
        self._validate_experiment_id()

    def _disconnect(self):
        self.daq.disconnect()
        self.daq.safety.safe_outputs.clear()
        if self.logger.is_logging:
            self._stop_logging()
        self._active_heaters.clear()
        self._reset_heater_setpoints()
        self._connection_choice = "Connect to LabJack"
        self._connection_var.set(self._connection_choice)
        self._status_lbl.configure(text="DISCONNECTED", foreground="red")
        self._validate_experiment_id()
        self._cold_junction_k = None
        self._revealed.clear()
        for label, sensor in self.sensors.items():
            sensor.reset()
            self._update_readout(label)

    def _schedule_updates(self):
        self._sensor_poll_id = self.after(UPDATE_INTERVAL_MS, self._update_all_sensors)

    def _update_all_sensors(self):
        if not self._polling:
            return
        if self.daq.is_connected and any(sensor.is_configured() for sensor in self.sensors.values()):
            try:
                self._cold_junction_k = finite_number(self.daq.read(self.config.COLD_JUNCTION_REGISTER))
            except Exception:
                self._cold_junction_k = None
            for label, sensor in self.sensors.items():
                if sensor.is_configured():
                    try:
                        sensor.set_value(sensor.apply_calibration(self.daq.read(sensor.pin)), decimals=1)
                    except Exception:
                        sensor.set_error()
                    if label in self._revealed:
                        self._update_readout(label)
        self._schedule_updates()

    def _configured_heater_outputs(self):
        outputs = {}
        for case, output in self.config.HEATER_OUTPUTS.items():
            pin = output["pin"]
            off, full = output["signal_at_4_ma"], output["signal_at_20_ma"]
            if pin in ("", "TODO") or off is None or full is None:
                return {}
            outputs[case] = pin, finite_number(off), finite_number(full)
        if len({pin.upper() for pin, _, _ in outputs.values()}) != len(outputs):
            raise ValueError("Assign a different LabJack output to each heater.")
        return outputs

    def _open_heater_popup(self):
        if self._heater_popup is not None:
            self._heater_popup.lift()
            return
        popup = self._heater_popup = tk.Toplevel(self)
        popup.title("Manual Heater Setpoints")
        popup.transient(self.winfo_toplevel())
        popup.resizable(False, False)
        popup.protocol("WM_DELETE_WINDOW", self._close_heater_popup)
        panel = ttk.Frame(popup, padding=14)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Heater power (0–100%)").grid(row=0, column=0, columnspan=4, sticky="w")
        self._heater_fields = {}
        for index, (case, value) in enumerate(self._heater_setpoints.items()):
            column, row = divmod(index, 4)
            ttk.Label(panel, text=f"Case #{case}").grid(row=row + 1, column=2 * column, sticky="w", padx=(0, 6))
            field = tk.StringVar(popup, value=f"{value:g}")
            self._heater_fields[case] = field
            ttk.Entry(panel, textvariable=field, width=8).grid(
                row=row + 1, column=2 * column + 1, sticky="ew", padx=(0, 12), pady=3)
        ttk.Separator(panel).grid(row=5, column=0, columnspan=4, sticky="ew", pady=8)
        ttk.Label(panel, text="All heaters (%)").grid(row=6, column=0, sticky="w", padx=(0, 6))
        self._set_all_field = ttk.Entry(panel, width=8)
        self._set_all_field.grid(row=6, column=1, sticky="ew", padx=(0, 12))
        self._set_all_field.bind("<Return>", lambda _: self._apply_heaters(set_all=True))
        ttk.Button(panel, text="Set All", command=lambda: self._apply_heaters(set_all=True)).grid(
            row=6, column=2, columnspan=2, sticky="ew")
        ttk.Label(panel, textvariable=self._heater_status, wraplength=280).grid(
            row=7, column=0, columnspan=4, sticky="w", pady=10)
        ttk.Button(panel, text="Apply", command=self._apply_heaters).grid(row=8, column=2, sticky="ew")
        ttk.Button(panel, text="Close", command=self._close_heater_popup).grid(row=8, column=3, sticky="ew")
        self._update_heater_status()
        self._set_all_field.focus_set()

    def _close_heater_popup(self):
        self._heater_popup.destroy()
        self._heater_popup = None

    def _update_heater_status(self):
        if self._active_heaters:
            self._heater_status.set("LabJack heater outputs ready.")
        elif self.daq.is_connected:
            self._heater_status.set("LabJack heater output assignments pending.")
        else:
            self._heater_status.set("LabJack disconnected.")

    def _reset_heater_setpoints(self):
        self._heater_setpoints = dict.fromkeys(self._heater_setpoints, 0.0)
        if self._heater_popup is not None:
            for field in self._heater_fields.values():
                field.set("0")
            self._set_all_field.delete(0, "end")
        self._update_heater_status()

    def _apply_heaters(self, set_all=False):
        entries = dict.fromkeys(self._heater_fields, self._set_all_field.get()) if set_all else {
            case: field.get() for case, field in self._heater_fields.items()
        }
        setpoints = {}
        for case, entry in entries.items():
            try:
                value = finite_number(entry)
                if not 0 <= value <= 100:
                    raise ValueError
            except (TypeError, ValueError, OverflowError):
                label = "All heaters" if set_all else f"Case #{case}"
                self._heater_status.set(f"{label}: enter a number from 0 to 100%.")
                return
            setpoints[case] = value

        outputs = self._active_heaters if self.daq.is_connected and self.daq.safety.can_write() else {}
        try:
            for case, (pin, off, full) in outputs.items():
                self.daq.write(pin, off + (full - off) * setpoints[case] / 100)
        except Exception as exc:
            self._disconnect()
            messagebox.showerror("Heater Output Failed", str(exc), parent=self._heater_popup)
            return
        self._heater_setpoints = setpoints
        for case, value in setpoints.items():
            self._heater_fields[case].set(f"{value:g}")
        self._heater_status.set("Setpoints applied." if outputs else
                                "Setpoints saved in this window. LabJack outputs unavailable.")

    def destroy(self):
        if hasattr(self, "_sensor_poll_id"):
            self.after_cancel(self._sensor_poll_id)
        super().destroy()
