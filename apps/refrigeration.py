"""Read-only refrigeration cart screen for both LabJack T7 units."""

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from PIL import Image, ImageTk

from core.base_app import BaseAppFrame, UPDATE_INTERVAL_MS
from core.numeric_entry import finite_number
from core.sensor import Sensor
from core.ui_builders import ensure_control_styles


class RefrigerationFrame(BaseAppFrame):
    def _build_sensors(self):
        self._cold_junction_k = None
        sensors = super()._build_sensors()
        sensors.update({
            key: Sensor(key, label, "°C", pin, self._temperature_c)
            for key, (label, pin) in self.config.THERMOCOUPLES.items()
        })
        return sensors

    def _temperature_c(self, voltage):
        return self.config.type_t_celsius(voltage, self._cold_junction_k)

    def _build_ui(self):
        ensure_control_styles(ttk.Style(self))
        self._loop_widgets = {}
        self._build_header_bar()

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=8, pady=6)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(body, width=228)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        sidebar.pack_propagate(False)
        connection = ttk.LabelFrame(sidebar, text="LabJack Connection", padding=10)
        connection.pack(fill="x", pady=(0, 6))
        ttk.OptionMenu(connection, self._connection_var, "Connect to LabJack",
                       "USB", "Ethernet", "Disconnect",
                       command=self._on_connection_choice).pack(fill="x")
        self._connection_status = ttk.Label(connection, text="Not connected")
        self._connection_status.pack(anchor="w", pady=(5, 0))
        self._build_logging(sidebar)

        diagram = ttk.LabelFrame(body, text="Piping and Instrumentation Diagram", padding=6)
        diagram.grid(row=0, column=1, sticky="nsew")
        self._pid = tk.Canvas(diagram, width=800, height=580, bg="white",
                              highlightthickness=0, borderwidth=0)
        self._pid.pack(fill="both", expand=True)
        with Image.open(self.config.PID_IMAGE) as source:
            artwork = source.convert("RGBA")
            self._diagram_image = Image.new("RGB", artwork.size, "white")
            self._diagram_image.paste(artwork, mask=artwork.getchannel("A"))
        self._diagram_item = self._pid.create_image(0, 0, anchor="nw")

        self._readouts = {}
        for key, (_, anchor) in self.config.DIAGRAM_READOUTS.items():
            sensor = self.sensors[key]
            label = sensor.label.removeprefix("Compressor ")
            if anchor == "s" and key in self.config.THERMOCOUPLES:
                label = label.replace(" ", "\n", 1)
            # Put the value field itself on the leader. The text sits on the canvas
            # so the space around the field does not mask the printed lines.
            entry = ttk.Entry(self._pid, textvariable=sensor.value_var, state="readonly",
                              justify="center", width=7, font=("Helvetica", -13))
            value = self._pid.create_window(0, 0, window=entry, anchor=anchor)
            title = self._pid.create_text(
                0, 0, text=label, fill="#263238", font=("Helvetica", -13, "bold"),
                anchor={"w": "sw", "e": "se", "s": "s"}[anchor],
                justify={"w": "left", "e": "right", "s": "center"}[anchor],
                width=84 if key in ("suction_pressure", "tc_5") else 158,
            )
            unit = self._pid.create_text(0, 0, text=sensor.unit, fill="#455a64",
                                         font=("Helvetica", -12))
            self._readouts[key] = (value, title, unit)
        self._pid.bind("<Configure>", self._resize_diagram)

    def _build_logging(self, parent):
        panel = ttk.LabelFrame(parent, text="Data Logging", padding=10)
        panel.pack(fill="x")
        panel.columnconfigure(1, weight=1)
        for row, label in enumerate(("Experiment ID", "Interval (s)", "Data points")):
            ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", pady=3)

        self._experiment_id_entry = ttk.Entry(panel, textvariable=self._experiment_id_var, width=10)
        self._experiment_id_entry.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        ttk.Spinbox(panel, from_=0.1, to=100, increment=0.1, width=7,
                    textvariable=self._log_interval_var).grid(row=1, column=1, sticky="ew", padx=(6, 0))
        ttk.Entry(panel, textvariable=self._data_point_count, width=7, state="readonly",
                  justify="center").grid(row=2, column=1, sticky="ew", padx=(6, 0))
        self._toggle_logging_btn = ttk.Checkbutton(panel, textvariable=self._logging_text_var,
                                                   style="ToggleButton", command=self._on_toggle_logging)
        self._toggle_logging_btn.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(6, 4))
        self._build_logging_options(panel).grid(row=4, column=0, columnspan=2, sticky="ew")

    def _resize_diagram(self, event):
        x0, y0, x1, y1 = self.config.DIAGRAM_BOUNDS
        width, height = x1 - x0, y1 - y0
        scale = max(0.01, min((event.width - 12) / width, (event.height - 12) / height))
        left = (event.width - width * scale) / 2 - x0 * scale
        top = (event.height - height * scale) / 2 - y0 * scale
        w, h = self.config.DIAGRAM_SIZE
        self._diagram_photo = ImageTk.PhotoImage(self._diagram_image.resize(
            (max(1, round(w * scale)), max(1, round(h * scale))), Image.Resampling.LANCZOS))
        self._pid.coords(self._diagram_item, left, top)
        self._pid.itemconfigure(self._diagram_item, image=self._diagram_photo)
        for key, (value, title, unit) in self._readouts.items():
            (x, y), anchor = self.config.DIAGRAM_READOUTS[key]
            x, y = left + x * scale, top + y * scale
            self._pid.coords(value, x, y)
            box_left, box_top, box_right, box_bottom = self._pid.bbox(value)
            self._pid.coords(title, x, box_top - 2)
            # Keep the units clear of the incoming discharge leader and the TC-5 pipe.
            unit_on_left = anchor == "e" or key == "tc_5"
            self._pid.itemconfigure(unit, anchor="e" if unit_on_left else "w")
            unit_x = box_left - 4 if unit_on_left else box_right + 4
            self._pid.coords(unit, unit_x, (box_top + box_bottom) / 2)

    def _build_logger(self):
        self._unit_op = self.config.UNIT_OP
        super()._build_logger()

    def _validate_experiment_id(self, *_args):
        self._toggle_logging_btn.configure(state="normal" if self.daq.is_connected else "disabled")

    def _on_connection_choice(self, choice):
        if choice == "Ethernet" and not self.config.ETHERNET_ADDRESS:
            address = simpledialog.askstring("Ethernet Connection", "LabJack IP address or serial number:",
                                             parent=self.winfo_toplevel())
            if address and address.strip():
                self._connect("T7", "ETHERNET", address.strip())
            else:
                self._connection_var.set("Connect to LabJack")
            return
        super()._on_connection_choice(choice)

    def _connect(self, model, connection, identifier):
        if self.daq.is_connected:
            self._disconnect()
        # The shared DAQ may previously have been used by a controller with outputs.
        self.daq.safety.safe_outputs.clear()
        try:
            self.daq.connect(model, connection, identifier)
            for channel, settings in self.config.AIN_CONFIGS.items():
                for register, value in settings.items():
                    self.daq._force_write(f"{channel}_{register}", value)
        except Exception as exc:
            self._disconnect()
            self._status_lbl.configure(text="CONNECTION FAILED", foreground="red")
            messagebox.showerror("Connection Failed", str(exc), parent=self.winfo_toplevel())
            return
        self._connection_status.configure(text="Connected")
        self._status_lbl.configure(text="CONNECTED", foreground="green")
        self._connection_var.set("USB" if connection == "USB" else "Ethernet")
        self._validate_experiment_id()

    def _disconnect(self):
        super()._disconnect()
        self._connection_var.set("Connect to LabJack")
        self._cold_junction_k = None
        for sensor in self.sensors.values():
            sensor.reset()

    def _schedule_updates(self):
        self.after(UPDATE_INTERVAL_MS, self._update_all_sensors)

    def _update_all_sensors(self):
        if not self._polling:
            return
        if self.daq.is_connected:
            try:
                self._cold_junction_k = finite_number(self.daq.read(self.config.COLD_JUNCTION_REGISTER))
            except Exception:
                self._cold_junction_k = None
            for sensor in self.sensors.values():
                try:
                    sensor.set_value(sensor.apply_calibration(self.daq.read(sensor.pin)))
                except Exception:
                    sensor.set_error()
        self.after(UPDATE_INTERVAL_MS, self._update_all_sensors)
