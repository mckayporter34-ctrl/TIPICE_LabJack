# configs/__init__.py
# Central registry for all apparatus configurations available in the system.

AVAILABLE_CONFIGS = {
    "shell_tube_hx": {
        "title": "Shell & Tube Heat Exchangers",
        "subtitle": "Shell & Tube Heat Exchanger Units",
        "image": "images/STHX_main.jpg",
        "active": True,
        "accent": "#2f81f7",  # blue
        "units": [
            {"name": "Unit #1", "module": "configs.shell_tube_hx_1"},
            {"name": "Unit #2", "module": "configs.shell_tube_hx_2"},
            {"name": "Unit #3", "module": "configs.shell_tube_hx_3"}
        ]
    },
    "catalytic_methanation": {
        "title": "Catalytic Methanation",
        "subtitle": "LabJack T7 Control Panel",
        "image": "images/Catmeth_main.jpg",
        "active": True,
        "accent": "#2f81f7",  # blue
        "units": [
            {"name": "Unit #1", "module": "configs.catalytic_methanation_1"},
            {"name": "Unit #2", "module": "configs.catalytic_methanation_2"}
        ]
    },
    "packed_columns": {
        "title": "Packed Column",
        "subtitle": "1 Unit  ·  LabJack T7",
        "image": "images/Packedcol_main_apparatus.jpg",
        "active": True,
        "accent": "#2f81f7",  # blue
        "units": [
            {"name": " ", "module": "configs.packed_columns"}
        ]
    },
    "nonnewtonian": {
        "development": True,
        "title": "Non-Newtonian Fluids",
        "subtitle": "Flow Measurement and Control",
        "image": "images/Non_Newtonian_Apparatus.png",
        "active": True,
        "accent": "#2f81f7",
        "units": [
            {"name": "Unit #1 (Small Pipe)", "module": "configs.nonnewtonian_1"},
            {"name": "Unit #2 (Large Pipe)", "module": "configs.nonnewtonian_2"}
        ]
    },
    "pump_cart": {
        "development": True,
        "title": "Pump Cart",
        "subtitle": "Main Flow Control and Pressure Drops",
        "image": "images/Pumpcart_main.jpg",
        "active": True,
        "accent": "#2f81f7",
        "units": [
            {"name": "Unit #1", "module": "configs.pump_cart"},
            {"name": "Unit #2", "module": "configs.pump_cart_2"},
            {"name": "Unit #3", "module": "configs.pump_cart_3"},
            {"name": "Unit #4", "module": "configs.pump_cart_4"},
        ],
    },
    "refrigeration": {
        "development": True,
        "title": "Refrigeration",
        "subtitle": "Temperature, Pressure and Motor Current",
        "image": "PI diagrams/Refigeration_Carts_V1png.png",
        "active": True,
        "accent": "#2f81f7",
        "units": [
            {"name": "Unit #1 (Lisa)", "module": "configs.refrigeration"},
            {"name": "Unit #2 (Homer)", "module": "configs.refrigeration_2"},
        ],
    },
    "conduction": {
        "development": True,
        "title": "Conduction Carts",
        "subtitle": "Temperature Measurements",
        "image": "PI diagrams/Conduction_Carts.png",
        "active": True,
        "accent": "#2f81f7",
        "units": [
            {"name": "Cart #1 (Frodo)", "module": "configs.conduction"},
            {"name": "Cart #2 (Sam)", "module": "configs.conduction_2"},
        ],
    },
    "airflow": {
        "development": True,
        "title": "Air Flow Meters",
        "subtitle": "Airflow Measurement and Control",
        "image": "images/Air_Flow_Apparatus.png",
        "active": True,
        "accent": "#2f81f7",
        "units": [
            {"name": " ", "module": "configs.airflow"}
        ]
    }
}
