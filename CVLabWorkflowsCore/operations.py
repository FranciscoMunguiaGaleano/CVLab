"""Instrument operations for one supervised run. Importing creates no clients."""

import logging
import json
import math
import os
import re
from io import BytesIO, StringIO
from math import trunc

import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image
import requests

from cvlab.devices import (
    Arm,
    SolidDispenser,
    Mixer,
    Capper,
    SyringePump,
    TopCarousel,
    BottomCarousel,
    Echem,
    Camera,
    ToledoPhMeter,
)
from cvlab.utils.config import load_config
from cvlab.utils.timing import instrument_wait


logger = logging.getLogger(__name__)

LIQUIDS_CHANNELS = {1: "I2", 2: "I3", 3: "I4", 4: "I5", 5: "I6"}


class Station:
    def __init__(self, backend, simulation):
        self.wait = instrument_wait(simulation)
        self.TOP_CAROUSEL_CONF = (
            backend / "data" / "routines" / "top_carousel" / "top_carousel.json"
        )
        self.BOTTOM_CAROUSEL_CONF = (
            backend / "data" / "routines" / "bottom_carousel" / "bottom_carousel.json"
        )
        self.ARM_ROUTINES_PATH = backend / "data" / "routines" / "arm"
        self.ECHEM_ROUTINES_PATH = backend / "data" / "routines" / "echem"
        self.PIPETTE_ROUTINES_PATH = backend / "data" / "routines" / "pipette"

        self.liquid = {
            "liquid_id": "water",
            "volume": 1000,  # uL
            "source_port": "I2",
            "destination_port": "O1",
            "waste_port": "O3",
        }

        config = load_config(
            backend / "data" / "conf" / ("conf_dummy.json" if simulation else "devices_urls.json")
        )
        if config is None:
            raise ValueError("Could not load the device configuration")

        self.arm = Arm(
            name="Arm",
            arm_url=config.ARM_URL,
            arm_aux_url=config.PLC_URL,
            arm_aux_port=config.PLC_PORT,
        )
        self.echem = Echem(
            name="Echem",
            echem_url=config.ECHEM_URL,
            echem_aux_url=config.ECHEM_AUX_URL,
            echem_aux_port=config.ECHEM_AUX_PORT,
            pipette_url=config.PIPETTE_URL,
            pipette_aux_url=config.PIPETTE_AUX_URL,
            pipette_aux_port=config.PIPETTE_AUX_PORT,
            plc_url=config.PLC_URL,
            plc_port=config.PLC_PORT,
            stirrer_url=config.STIRRER_URL,
            stirrer_port=config.STIRRER_PORT,
        )

        self.pipette_bot = Echem(
            name="Echem",
            echem_url=config.ECHEM_URL,
            echem_aux_url=config.ECHEM_AUX_URL,
            echem_aux_port=config.ECHEM_AUX_PORT,
            pipette_url=config.PIPETTE_URL,
            pipette_aux_url=config.PIPETTE_AUX_URL,
            pipette_aux_port=config.PIPETTE_AUX_PORT,
            plc_url=config.PLC_URL,
            plc_port=config.PLC_PORT,
            stirrer_url=config.STIRRER_URL,
            stirrer_port=config.STIRRER_PORT,
        )

        self.capper = Capper(
            name="Capper", capper_url=config.PLC_URL, capper_port=config.PLC_PORT,
            simulation=simulation,
        )
        self.mixer = Mixer(
            name="Mixer",
            mixer_url=config.PLC_URL,
            mixer_port=config.PLC_PORT,
            mixer_aux_url=config.PUMPS_URL,
            mixer_aux_port=config.PUMPS_PORT,
        )
        self.solids_dispenser = SolidDispenser(
            name="Quantos",
            solid_dispenser_url=config.SOLIDS_URL,
            solid_dispenser_aux_url=config.PLC_URL,
            solid_dispenser_aux_port=config.PLC_PORT,
        )

        self.liquids_dispenser = SyringePump(
            name="Liquids Pump",
            syringe_pump_url=config.LIQUIDS_URL,
            syringe_pump_aux_url=config.PLC_URL,
            syringe_pump_aux_port=config.PLC_PORT,
        )
        self.top_carousel = TopCarousel(
            name="Top Carousel",
            carousel_url=config.TOP_CAROUSEL_URL,
            carousel_port=config.TOP_CAROUSEL_PORT,
            conf_file=self.TOP_CAROUSEL_CONF,
        )

        self.bottom_carousel = BottomCarousel(
            name="Bottom Carousel",
            carousel_url=config.BOTTOM_CAROUSEL_URL,
            carousel_port=config.BOTTOM_CAROUSEL_PORT,
            aux_carousel_pump_url=config.PUMPS_URL,
            aux_carousel_pump_port=config.PUMPS_PORT,
            aux_carousel_purger_url=config.PLC_URL,
            aux_carousel_purger_port=config.PLC_PORT,
            conf_file=self.BOTTOM_CAROUSEL_CONF,
        )
        self.ph_toledo_meter = ToledoPhMeter(
            name="EasyPluspHmeter",
            toledophmeter_url=config.TOLEDO_PH_METER_URL,
            servo_url=config.SERVO_URL,
            servo_port=config.SERVO_PORT,
            simulation=simulation,
        )

        self.camera = Camera(name="EchemCamera", camera_url=config.CAMERA_URL)
        self.POTENTIOSTATS_URL = (
            config.POTENTIOSTASTS_URL
            if simulation
            else "http://192.168.0.142:8080/api/v1/potentiostat"
        )

    def run_cyclic_voltammetry(
        self,
        potentiostat_id=1,
        i_range=5,
        start_potential=0,
        potential_vertex=1,
        scan_rate=100,
        cycles=1,
        increment=0.01,
        show_plot=True,
        file_name="CV.png",
    ):
        """
        Ejecuta una medición de Cyclic Voltammetry.

        Retorna:
            df : pandas.DataFrame
            data : list[dict]
        """

        endpoint = f"{self.POTENTIOSTATS_URL}/{potentiostat_id}/cyclic_voltammetry"
        plot_endpoint = f"{self.POTENTIOSTATS_URL}/{potentiostat_id}/cyclic_voltammetry/plot"

        logger.debug("Requesting cyclic voltammetry")

        params = {
            "i_range": i_range,
            "start_potential": start_potential,
            "potential_vertex": potential_vertex,
            "scan_rate": scan_rate,
            "cycles": cycles,
            "increment": increment,
        }

        # Execute CV measurement
        response = requests.post(endpoint, params=params)
        response.raise_for_status()

        logger.debug("Potentiostat HTTP status: %s", response.status_code)

        # Read CSV
        csv_text = response.text
        df = pd.read_csv(StringIO(csv_text))

        # Convert to list of dictionaries
        data = df.to_dict(orient="records")

        # Download plot image
        img_response = requests.get(plot_endpoint)
        img_response.raise_for_status()

        # Save the actual image
        if file_name:
            with open(file_name, "wb") as f:
                f.write(img_response.content)

        # Display the actual image
        if show_plot:
            img = Image.open(BytesIO(img_response.content))

            plt.figure(figsize=(6, 4))
            plt.imshow(img)
            plt.axis("off")
            plt.show()
            plt.close()

        return df, data

    def truncate_float(self, number, digits):
        factor = 10**digits
        return trunc(number * factor) / factor

    def load_arm_routine(self, name):
        path = os.path.join(self.ARM_ROUTINES_PATH, name)
        if not os.path.isfile(path):
            logger.error("Routine not found: %s", path)
        try:
            with open(path, "r") as f:
                data = json.load(f)
            gcodes = data.get("GCODES", [])
            return gcodes
        except Exception:
            logger.exception("Could not load routine %s", name)
            return

    def load_echem_routine(self, name):
        path = os.path.join(self.ECHEM_ROUTINES_PATH, name)
        if not os.path.isfile(path):
            logger.error("Routine not found: %s", path)
        try:
            with open(path, "r") as f:
                data = json.load(f)
            gcodes = data.get("GCODES", [])
            return gcodes
        except Exception:
            logger.exception("Could not load routine %s", name)
            return

    def load_pipette_routine(self, name):
        path = os.path.join(self.PIPETTE_ROUTINES_PATH, name)
        if not os.path.isfile(path):
            logger.error("Routine not found: %s", path)
        try:
            with open(path, "r") as f:
                data = json.load(f)
            gcodes = data.get("GCODES", [])
            return gcodes
        except Exception:
            logger.exception("Could not load routine %s", name)
            return

    # ---------------------------------------------------
    # Helpers Pipette bot
    # ---------------------------------------------------
    def get_current_pipette_position(
        self,
    ):
        """
        Reads current XYZ position from robot status.
        """
        msg = self.pipette_bot.pipette_arm_status()
        pattern = r"X(?P<X>-?\d+(?:\.\d+)?)Y(?P<Y>-?\d+(?:\.\d+)?)Z(?P<Z>-?\d+(?:\.\d+)?)"
        match = re.search(pattern, msg["response"])
        if match:
            X = self.truncate_float(float(match.group("X")), 3)
            Y = self.truncate_float(float(match.group("Y")), 3)
            Z = self.truncate_float(float(match.group("Z")), 3)
        return X, Y, Z

    def extract_axis_pipette(self, gcode, axis):
        """
        Extract axis from GCODE.

        Example:
            extract_axis("G1 X10 Y20", "X")
        """
        match = re.search(rf"{axis}(-?\d+\.?\d*)", gcode)
        if match:
            return float(match.group(1))
        return None

    def ensure_feedrate_pipette(self, gcode, default_feedrate=500):
        """
        Automatically add feedrate if missing.
        """
        if gcode.startswith("G1") and "F" not in gcode:
            gcode += f" F{default_feedrate}"
        return gcode

    def update_pipette_cached_position(self, gcode):
        """
        Updates cached arm coordinates from G1 commands.
        """
        if not gcode.startswith("G1"):
            return
        x = self.extract_axis_pipette(gcode, "X")
        y = self.extract_axis_pipette(gcode, "Y")
        z = self.extract_axis_pipette(gcode, "Z")
        if x is not None:
            self.pipette_bot.pipette_arm_set_X_axis(self.truncate_float(x, 3))
        if y is not None:
            pass
        if z is not None:
            self.pipette_bot.pipette_arm_set_Z_axis(self.truncate_float(z, 3))

    def process_special_pipette_commands(self, gcode):
        """
        Handles custom M commands.
        """
        # def pipette_home(self): return self._pipette.pipette_aux.homing_servos()
        # def pipette_eject_tip(self): return self._pipette.pipette_aux.eject_tip()
        # def pipette_preload(self): return self._pipette.pipette_aux.preload_pipette()
        # def pipette_load(self): return self._pipette.pipette_aux.load_pipette()
        # def pipette_unload(self): return self._pipette.pipette_aux.unload_pipette()
        # def pipette_set_speed(self, speed): return self._pipette.pipette_aux.set_speed(speed)
        command = gcode.strip()
        if command == "M101":

            self.pipette_bot.pipette_preload()
            return {"ok": True, "message": "[INFO] Pre-loading pipette"}
        elif command == "M102":
            self.pipette_bot.pipette_load()
            return {"ok": True, "message": "[INFO] Loading pipette"}
        elif command == "M103":
            self.pipette_bot.pipette_unload()
            return {"ok": True, "message": "[INFO] Dispensing"}
        elif command == "M104":
            self.pipette_bot.pipette_eject_tip()
            return {"ok": True, "message": "[INFO] Ejecting tip"}
        return None

    def send_pipette_robot_gcode(self, gcode):
        """
        Centralized GCODE handler.
        Features:
        - Handles M10n/M20n
        - Injects feedrate automatically
        - Updates cached XYZ
        """
        # Handle custom commands first
        special = self.process_special_pipette_commands(gcode)
        if special:
            return special
        # Ensure feedrate exists
        gcode = self.ensure_feedrate_pipette(gcode)
        # Send to robot
        self.pipette_bot.pipette_arm_send_gcode(gcode)

        # Update cached XYZ
        self.update_pipette_cached_position(gcode)
        return {"ok": True, "gcode": gcode}

    def execute_routine_pipette_robot(self, routine):
        gcodes = self.load_pipette_routine(routine)
        for gcode in gcodes:
            self.send_pipette_robot_gcode(gcode)
            self.pipette_bot.pipette_wait_until_idle()
            self.wait(0.1)
            self.pipette_bot.pipette_wait_until_idle()
            self.wait(0.1)
            self.pipette_bot.pipette_wait_until_idle()
            self.wait(0.1)

    def home_pipette(
        self,
    ):
        self.pipette_bot.pipette_arm_home()
        self.pipette_bot.pipette_wait_until_idle()
        self.wait(0.1)
        self.pipette_bot.pipette_wait_until_idle()
        self.wait(0.1)
        self.pipette_bot.pipette_wait_until_idle()
        # pipette_bot.pipette_arm_home();pipette_bot.pipette_wait_until_idle()
        # pipette_bot.pipette_arm_home();pipette_bot.pipette_wait_until_idle()
        self.pipette_bot.pipette_arm_set_X_axis(0.0)
        self.pipette_bot.pipette_arm_set_Z_axis(0.0)

    # ---------------------------------------------------
    # Helpers Arm
    # ---------------------------------------------------

    def get_current_position_arm(
        self,
    ):
        """
        Reads current XYZ position from robot status.
        """

        status = self.arm.status()["response"]

        X = self.truncate_float(float(status.split("X")[1].split("Y")[0]), 3)
        Y = self.truncate_float(float(status.split("Y")[1].split("Z")[0]), 3)
        Z = self.truncate_float(float(status.split("Z")[1].split("GRIPPER")[0]), 3)

        return X, Y, Z

    def extract_axis_arm(self, gcode, axis):
        """
        Extract axis from GCODE.

        Example:
            extract_axis("G1 X10 Y20", "X")
        """

        match = re.search(rf"{axis}(-?\d+\.?\d*)", gcode)

        if match:
            return float(match.group(1))

        return None

    def ensure_feedrate_arm(self, gcode, default_feedrate=500):
        """
        Automatically add feedrate if missing.
        """

        if gcode.startswith("G1") and "F" not in gcode:
            gcode += f" F{default_feedrate}"

        return gcode

    def update_cached_position_arm(self, gcode):
        """
        Updates cached arm coordinates from G1 commands.
        """

        if not gcode.startswith("G1"):
            return

        x = self.extract_axis_arm(gcode, "X")
        y = self.extract_axis_arm(gcode, "Y")
        z = self.extract_axis_arm(gcode, "Z")

        if x is not None:
            self.arm.X_axis = self.truncate_float(x, 3)

        if y is not None:
            self.arm.Y_axis = self.truncate_float(y, 3)

        if z is not None:
            self.arm.Z_axis = self.truncate_float(z, 3)

    def process_special_commands_arm(self, gcode):
        """
        Handles custom M commands.
        """

        command = gcode.strip()

        if command == "M100":
            self.wait(5)
            self.arm.open_gripper()
            self.wait(1.5)

            return {"ok": True, "message": "[INFO] Gripper open"}

        elif command == "M200":
            self.wait(5)
            self.arm.close_gripper()
            self.wait(1.5)

            return {"ok": True, "message": "[INFO] Gripper closed"}

        return None

    def send_robot_gcode_arm(self, gcode):
        """
        Centralized GCODE handler.

        Features:
        - Handles M100/M200
        - Injects feedrate automatically
        - Updates cached XYZ
        """

        # Handle custom commands first
        special = self.process_special_commands_arm(gcode)

        if special:
            return special

        # Ensure feedrate exists
        gcode = self.ensure_feedrate_arm(gcode)

        # Send to robot
        response = self.arm.send_gcode(gcode)

        # Update cached XYZ
        self.update_cached_position_arm(gcode)
        return response

    def execute_routine_arm(self, routine):
        gcodes = self.load_arm_routine(routine)
        for gcode in gcodes:
            self.send_robot_gcode_arm(gcode)
            self.arm.wait_until_idle()
            self.wait(0.1)
            self.arm.wait_until_idle()
            self.wait(0.1)
            self.arm.wait_until_idle()
            self.wait(0.1)

    def home_arm(
        self,
    ):
        self.arm.home()
        self.arm.wait_until_idle()
        self.arm.home()
        self.arm.wait_until_idle()
        self.arm.home()
        self.arm.wait_until_idle()
        self.arm.X_axis = 0.0
        self.arm.Y_axis = 0.0
        self.arm.Z_axis = 0.0

    # ---------------------------------------------------
    # Helpers echem TODO
    # ---------------------------------------------------

    def get_current_position_echem(
        self,
    ):
        """
        Reads current XYZ position from robot status.
        """

        msg = self.echem.status()
        pattern = r"X(?P<X>-?\d+(?:\.\d+)?)Y(?P<Y>-?\d+(?:\.\d+)?)Z(?P<Z>-?\d+(?:\.\d+)?)"
        match = re.search(pattern, msg["response"])
        if match:
            X = self.truncate_float(float(match.group("X")), 3)
            Y = self.truncate_float(float(match.group("Y")), 3)
            Z = self.truncate_float(float(match.group("Z")), 3)

        return X, Y, Z

    def extract_axis_echem(self, gcode, axis):
        """
        Extract axis from GCODE.

        Example:
            extract_axis("G1 X10 Y20", "X")
        """

        match = re.search(rf"{axis}(-?\d+\.?\d*)", gcode)

        if match:
            return float(match.group(1))

        return None

    def ensure_feedrate_echem(self, gcode, default_feedrate=500):
        """
        Automatically add feedrate if missing.
        """

        if gcode.startswith("G1") and "F" not in gcode:
            gcode += f" F{default_feedrate}"

        return gcode

    def update_cached_position_echem(self, gcode):
        """
        Updates cached arm coordinates from G1 commands.
        """

        if not gcode.startswith("G1"):
            return

        x = self.extract_axis_echem(gcode, "X")
        y = self.extract_axis_echem(gcode, "Y")
        z = self.extract_axis_echem(gcode, "Z")

        if x is not None:
            self.echem.X_axis = self.truncate_float(x, 3)

        if y is not None:
            self.echem.Y_axis = self.truncate_float(y, 3)

        if z is not None:
            self.echem.Z_axis = self.truncate_float(z, 3)

    def process_special_commands_echem(self, gcode):
        """
        Handles custom M commands.
        """

        command = gcode.strip()

        if command == "M101":
            self.echem.raise_electrodes()

            return {"ok": True, "message": "[INFO] Electrodes raised"}

        elif command == "M201":
            self.echem.lower_electrodes()

            return {"ok": True, "message": "[INFO] Electrodes lowered"}

        return None

    def send_robot_gcode_echem(self, gcode):
        """
        Centralized GCODE handler.

        Features:
        - Handles M10n/M20n
        - Injects feedrate automatically
        - Updates cached XYZ
        """

        # Handle custom commands first
        special = self.process_special_commands_echem(gcode)

        if special:
            return special

        # Ensure feedrate exists
        gcode = self.ensure_feedrate_echem(gcode)

        # Send to robot
        response = self.echem.send_gcode(gcode)

        # Update cached XYZ
        self.update_cached_position_echem(gcode)

        return response

    def home_echem(
        self,
    ):
        # send_robot_gcode_echem("G1 X10.0 Y0.0 Z0.0");echem.wait_until_idle()
        self.echem.home()
        self.echem.wait_until_idle()
        # send_robot_gcode_echem("G1 X11.0 Y0.0 Z0.0");echem.wait_until_idle()
        # echem.home();echem.wait_until_idle()
        # send_robot_gcode_echem("G1 X11.0 Y0.0 Z0.0");echem.wait_until_idle()

        # send_robot_gcode_echem("G1 X11.0 Y0.0 Z0.0");echem.wait_until_idle()
        self.echem.X_axis = 0.0
        self.echem.Y_axis = 0.0
        self.echem.Z_axis = 0.0

    def execute_routine_echem(self, routine):
        gcodes = self.load_echem_routine(routine)
        for gcode in gcodes:

            self.send_robot_gcode_echem(gcode)
            self.echem.wait_until_idle()
            self.wait(0.2)
            self.echem.wait_until_idle()
            self.wait(0.2)
            self.echem.wait_until_idle()
            self.wait(0.2)

    def semicircle_g1(self, start, end, direction=1, segments=20, feed=500):
        """
        Dibuja un semicírculo desde start hasta end usando solamente G1.

        start/end: (x, y, z)
        direction:
            1  -> semicírculo por un lado
            -1 -> semicírculo por el otro lado
        segments: número de pequeños segmentos
        """

        x1, y1, z = start
        x2, y2, _ = end

        # Centro del círculo = punto medio entre start y end
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2

        # Radio
        radius = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2) / 2

        # Ángulo inicial
        start_angle = math.atan2(y1 - cy, x1 - cx)

        # Semicírculo = 180 grados
        angle_step = direction * math.pi / segments

        for i in range(1, segments + 1):
            angle = start_angle + angle_step * i

            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)

            gcode = f"G1 X{x:.3f} Y{y:.3f} Z{z:.3f} F{feed}"

            self.send_robot_gcode_echem(gcode)
            # echem.wait_until_idle()

    def polish_electrode(self, electrode_id=1, passes=10):
        """
        electrode_id 1 to 3 available
        """
        logger.info(f"Polishing electrode {electrode_id} for {passes} passes.")
        E_OFFS = {1: [0, 0, 20], 2: [50, 0, 49.5], 3: [100, 0, 49.5]}
        x_offset = E_OFFS[electrode_id][0]
        y_offset = E_OFFS[electrode_id][1]
        z_offset = E_OFFS[electrode_id][2]
        logger.info("Homing echem...")
        self.home_echem()
        self.echem.wait_until_idle()
        p1 = (5 + x_offset, 1.0 + y_offset, 0.0 + z_offset)
        p2 = (8 + x_offset, 6.0 + y_offset, 0.0 + z_offset)
        p3 = (5 + x_offset, 6.0 + y_offset, 0.0 + z_offset)
        p4 = (8 + x_offset, 1.0 + y_offset, 0.0 + z_offset)
        # below the electrode
        logger.info(f"Moving polishing disc below electrode {electrode_id}")
        gcode = f"G1 X{p2[0]} Y{p2[1]} Z{p2[2]-2} F500"
        self.send_robot_gcode_echem(gcode)
        self.echem.wait_until_idle()
        # touching the electrode
        logger.info(f"Approaching polishing disc towards electrode {electrode_id}")
        gcode = f"G1 X{p2[0]} Y{p2[1]} Z{p2[2]} F500"
        self.send_robot_gcode_echem(gcode)
        self.echem.wait_until_idle()
        for pass_n in range(0, passes):
            logger.info(f"Polishing electrode pass number: {pass_n+1}")
            # P1 -> P2
            gcode = f"G1 X{p2[0]} Y{p2[1]} Z{p2[2]} F500"
            self.send_robot_gcode_echem(gcode)
            # echem.wait_until_idle()
            # P2 -> P3 semicircle
            self.semicircle_g1(p2, p3, direction=1, segments=10)
            # P3 -> P4
            gcode = f"G1 X{p4[0]} Y{p4[1]} Z{p4[2]} F500"
            self.send_robot_gcode_echem(gcode)
            # echem.wait_until_idle()
            # P4 -> P1 semicircle
            self.semicircle_g1(p4, p1, direction=-1, segments=10)
            self.echem.wait_until_idle()
        logger.info(f"Moving polishing disc below electrode {electrode_id}")
        gcode = f"G1 X{p1[0]} Y{p1[1]} Z{p1[2]-2} F500"
        self.send_robot_gcode_echem(gcode)
        self.echem.wait_until_idle()
        logger.info(f"Polishing routine of electrode {electrode_id} finished")
        self.home_echem()
        self.echem.wait_until_idle()

    def wash_electrodes(self, cycles=20, electrode_id=1):
        TIMES = {1: [1, 1, 1, 1], 2: [1, 1, 1, 1], 3: [1, 1, 1, 1]}
        logger.info(f"Washing electrodes for {cycles} cycles")
        self.echem.turn_washers_on()
        self.wait(TIMES[electrode_id][0])
        self.echem.turn_washers_off()
        self.wait(TIMES[electrode_id][1])
        for cycle in range(0, cycles):
            self.echem.turn_washers_on()
            self.wait(TIMES[electrode_id][2])
            self.echem.turn_washers_off()
            self.wait(TIMES[electrode_id][3])
        logger.info("Washing electrodes cycle finished.")

    def stirr_samples(self, cycles=20, sample_slot_id=2):
        TIMES = {1: [1.5, 1, 1.2, 1], 2: [1.1, 1.1, 0.8, 1.4], 3: [1.1, 1, 1, 1]}
        logger.info(f"Stirring samples for {cycles} cycles")
        self.echem.turn_stirrers_on()
        self.wait(TIMES[sample_slot_id][0])
        self.echem.turn_stirrers_off()
        self.wait(TIMES[sample_slot_id][1])
        for cycle in range(0, cycles):
            self.echem.turn_stirrers_on()
            self.wait(TIMES[sample_slot_id][2])
            self.echem.turn_stirrers_off()
            self.wait(TIMES[sample_slot_id][3])
        logger.info("Stirring samples cycle finished.")

    def fill_washing_vials(self, carousel_slot=1):
        logger.info(f"Filling vials of carousel slot {carousel_slot}")
        self.bottom_carousel.move_absolute(str(9))
        self.wait(20)
        logger.info("Filling washing vials")
        self.bottom_carousel.turn_pumps_on()
        self.wait(22)
        self.bottom_carousel.turn_pumps_off()
        self.bottom_carousel.move_absolute(str(carousel_slot))
        self.wait(0)

    def prime_lines(self, source_port=1):
        return

    def degassing_sample(self, degassing_time=5):
        logger.info(f"Degassing sample for {degassing_time} seconds")
        self.echem.purger_on()
        self.wait(degassing_time)
        self.echem.purger_off()
        self.wait(0.1)
        logger.info("Degassing completed")
        return

    def prepare_sample(
        self,
        carousel_slot=0,
        solids={1: ["NaCl", 10, "Salt"], 2: ["Ferrocinade", 1, "Analyte"]},
        liquids={1: ["Water", 10, "Solvent"]},
        mix_ultrasound=False,
        mixing_time=60,
        experiment={},
        only_electrolyte=False,
    ):
        weight_salt = 0.0
        weight_analyte = 0.0

        # Electrolite preparation workflow introduction

        logger.info(f"Preparing an electrolite from carousel slot {carousel_slot} with: ")
        for key in solids:
            logger.info(f"{solids[key][1]} mg of {solids[key][0]}")
        logger.info("and")
        for key in liquids:
            logger.info(f"{liquids[key][1]} mL of {liquids[key][0]}")
        logger.info("Homing arm")
        if mix_ultrasound:
            logger.info(f"Mixing sample in ultrasound bath for {mixing_time} seconds")
        self.home_arm()
        logger.info("Homing echem")
        self.home_echem()
        logger.info("Homing bottom carousel")
        self.bottom_carousel.home()
        self.wait(10)
        logger.info(f"Moving bottom carousel to position {carousel_slot}")
        self.bottom_carousel.move_absolute(str(carousel_slot))
        self.wait(10)

        # Filling washing vials

        self.fill_washing_vials(carousel_slot=carousel_slot)

        # Vial in quantos

        logger.info("Move robot to idle position.")
        self.execute_routine_arm("idle.json")
        logger.info("Opening quantos door")
        self.solids_dispenser.open_side_doors()
        self.solids_dispenser.open_front_door()
        self.wait(3)
        logger.info("Moving vial to quantos.")
        self.execute_routine_arm("pick_vial_from_bottom_carousel.json")
        self.execute_routine_arm("place_vial_in_quantos.json")

        # Solids dispensing TODO put in a for loop

        logger.info(
            f"Inserting cartridge number {experiment['salt']['cartridge_pos']} with {experiment['salt']['sample_id']} in quantos."
        )
        self.execute_routine_arm(
            f"pick_cartridge_from_tower_{experiment['salt']['cartridge_pos']}.json"
        )
        self.execute_routine_arm("idle.json")
        logger.info("Closing quantos doors.")
        self.solids_dispenser.close_side_doors()
        self.solids_dispenser.close_front_door()
        self.wait(5)
        logger.info("Dispensing.")
        self.wait(5)
        self.solids_dispenser.lock_dosing_head()
        # set antiestatic on
        # tare
        self.solids_dispenser.tare_balance()
        # Dispense a sample.
        # Expects JSON:
        # solids={1:["NaCl",10, "Salt"],2:["Ferrocynade",1, "Analyte"]}
        data = {"sample_id": solids[1][0], "mass": solids[1][1]}
        self.solids_dispenser.dispense(data)
        # get weight
        weight_salt = self.solids_dispenser.get_sample_data()
        logger.info(f"Dispensed: {weight_salt}")
        self.solids_dispenser.unlock_dosing_head()
        # set antiestatic off
        logger.info("Opening quantos doors.")
        self.solids_dispenser.open_side_doors()
        self.solids_dispenser.open_front_door()
        self.wait(3)
        logger.info(
            f"Returning cartridge number {experiment['salt']['cartridge_pos']} with {experiment['salt']['sample_id']} to tower."
        )
        self.execute_routine_arm(
            f"place_cartridge_in_tower_{experiment['salt']['cartridge_pos']}.json"
        )
        if not only_electrolyte:

            logger.info(
                f"Inserting cartridge number {experiment['analyte']['cartridge_pos']} with {experiment['analyte']['sample_id']} in quantos."
            )
            self.execute_routine_arm(
                f"pick_cartridge_from_tower_{experiment['analyte']['cartridge_pos']}.json"
            )
            self.execute_routine_arm("idle.json")
            logger.info("Closing quantos doors.")
            self.solids_dispenser.close_side_doors()
            self.solids_dispenser.close_front_door()
            self.wait(5)
            logger.info("Dispensing.")
            self.wait(5)
            self.solids_dispenser.lock_dosing_head()
            # set antiestatic on
            # tare
            self.solids_dispenser.tare_balance()
            # Dispense a sample.
            # Expects JSON:
            # solids={1:["NaCl",10, "Salt"],2:["Ferrocynade",1, "Analyte"]}
            data = {"sample_id": solids[2][0], "mass": solids[2][1]}
            self.solids_dispenser.dispense(data)
            # get weight
            weight_analyte = self.solids_dispenser.get_sample_data()
            logger.info(f"Dispensed: {weight_analyte}")
            self.solids_dispenser.unlock_dosing_head()
            # set antiestatic off
            logger.info("Opening quantos doors.")
            self.solids_dispenser.open_side_doors()
            self.solids_dispenser.open_front_door()
            self.wait(3)
            logger.info(
                f"Returning cartridge number {experiment['analyte']['cartridge_pos']} with {experiment['salt']['sample_id']} to tower."
            )
            self.execute_routine_arm(
                f"place_cartridge_in_tower_{experiment['analyte']['cartridge_pos']}.json"
            )

        # LIQUID DISPENSING TODO put in a for loop

        logger.info("Moving vial to capper.")
        self.execute_routine_arm("pick_vial_from_quantos.json")
        self.execute_routine_arm("place_vial_in_capper.json")
        logger.info("Dispensing liquid.")
        # capper.hold_vial()
        self.liquids_dispenser.piston_to_dispense_position()
        self.wait(5)
        logger.debug("Pump status: %s", self.liquids_dispenser.status())
        self.wait(0.3)
        logger.debug("Pump valve: %s", self.liquids_dispenser.get_valve_pos())
        self.wait(0.3)
        self.liquid["liquid_id"] = liquids[1][2]
        self.liquid["volume"] = liquids[1][1] * 1000
        self.liquid["source_port"] = LIQUIDS_CHANNELS[1]
        logger.info(
            f"Dispensing {liquids[1][1]*1000} uL of {liquids[1][2]} from port {LIQUIDS_CHANNELS[1]}"
        )
        self.liquids_dispenser.dispense(self.liquid)
        self.wait(0.3)
        self.liquids_dispenser.move_home()
        self.wait(0.3)
        self.liquids_dispenser.piston_to_home_position()
        self.wait(5)
        # capper.release_vial()
        self.execute_routine_arm("pick_vial_from_capper.json")

        # Mixing

        if mix_ultrasound:
            logger.info("Moving vial to mixer.")
            self.execute_routine_arm("place_vial_in_mixer_2.json")
            self.execute_routine_arm("idle.json")
            logger.info("Mixing.")
            self.mixer.lower_lift()
            self.wait(15)
            self.mixer.turn_ultrasound_bath_on()
            self.wait(mixing_time)
            self.mixer.turn_ultrasound_bath_off()
            self.mixer.raise_lift()
            self.wait(15)
            self.execute_routine_arm("pick_vial_from_mixer_1.json")

        # Sample to carousel

        logger.info("Moving vial to bottom carousel.")
        self.execute_routine_arm("idle.json")
        self.execute_routine_arm("place_vial_in_bottom_carousel.json")
        self.execute_routine_arm("idle.json")
        self.home_arm()
        weights = [weight_salt, weight_analyte]
        return weights

    def prepare_blank(
        self,
        carousel_slot=0,
        solids={1: ["NaCl", 10, "Salt"], 2: ["Ferrocinade", 1, "Analyte"]},
        liquids={1: ["Water", 10, "Solvent"]},
        mix_ultrasound=False,
        mixing_time=60,
        experiment={},
        only_electrolyte=False,
    ):
        weight_salt = 0.0
        weight_analyte = 0.0

        # Electrolite preparation workflow introduction

        logger.info(f"Preparing an electrolite from carousel slot {carousel_slot} with: ")
        for key in solids:
            logger.info(f"{solids[key][1]} mg of {solids[key][0]}")
        logger.info("and")
        for key in liquids:
            logger.info(f"{liquids[key][1]} mL of {liquids[key][0]}")
        logger.info("Homing arm")
        if mix_ultrasound:
            logger.info(f"Mixing sample in ultrasound bath for {mixing_time} seconds")
        self.home_arm()
        logger.info("Homing echem")
        self.home_echem()
        logger.info("Homing bottom carousel")
        self.bottom_carousel.home()
        self.wait(10)
        logger.info(f"Moving bottom carousel to position {carousel_slot}")
        self.bottom_carousel.move_absolute(str(carousel_slot))
        self.wait(10)

        # Filling washing vials

        logger.info(f"Filling vials of carousel slot {carousel_slot}")
        self.bottom_carousel.move_absolute(str(10))
        self.wait(20)
        logger.info("Filling washing vials")
        self.bottom_carousel.turn_pumps_on()
        self.wait(22)
        self.bottom_carousel.turn_pumps_off()
        self.bottom_carousel.move_absolute(str(carousel_slot))
        self.wait(0)

        # Vial in quantos

        logger.info("Move robot to idle position.")
        self.execute_routine_arm("idle.json")
        logger.info("Opening quantos door")
        self.solids_dispenser.open_side_doors()
        self.solids_dispenser.open_front_door()
        self.wait(3)
        logger.info("Moving vial to quantos.")
        self.execute_routine_arm("pick_vial_from_bottom_carousel.json")
        self.execute_routine_arm("place_vial_in_quantos.json")

        # Solids dispensing TODO put in a for loop

        logger.info(
            f"Inserting cartridge number {experiment['salt']['cartridge_pos']} with {experiment['salt']['sample_id']} in quantos."
        )
        self.execute_routine_arm(
            f"pick_cartridge_from_tower_{experiment['salt']['cartridge_pos']}.json"
        )
        self.execute_routine_arm("idle.json")
        logger.info("Closing quantos doors.")
        self.solids_dispenser.close_side_doors()
        self.solids_dispenser.close_front_door()
        self.wait(5)
        logger.info("Dispensing.")
        self.wait(5)
        self.solids_dispenser.lock_dosing_head()
        # set antiestatic on
        # tare
        self.solids_dispenser.tare_balance()
        # Dispense a sample.
        # Expects JSON:
        # solids={1:["NaCl",10, "Salt"],2:["Ferrocynade",1, "Analyte"]}
        data = {"sample_id": solids[1][0], "mass": solids[1][1]}
        self.solids_dispenser.dispense(data)
        # get weight
        weight_salt = self.solids_dispenser.get_sample_data()
        logger.info(f"Dispensed: {weight_salt}")
        self.solids_dispenser.unlock_dosing_head()
        # set antiestatic off
        logger.info("Opening quantos doors.")
        self.solids_dispenser.open_side_doors()
        self.solids_dispenser.open_front_door()
        self.wait(3)
        logger.info(
            f"Returning cartridge number {experiment['salt']['cartridge_pos']} with {experiment['salt']['sample_id']} to tower."
        )
        self.execute_routine_arm(
            f"place_cartridge_in_tower_{experiment['salt']['cartridge_pos']}.json"
        )
        if not only_electrolyte:

            logger.info(
                f"Inserting cartridge number {experiment['analyte']['cartridge_pos']} with {experiment['analyte']['sample_id']} in quantos."
            )
            self.execute_routine_arm(
                f"pick_cartridge_from_tower_{experiment['analyte']['cartridge_pos']}.json"
            )
            self.execute_routine_arm("idle.json")
            logger.info("Closing quantos doors.")
            self.solids_dispenser.close_side_doors()
            self.solids_dispenser.close_front_door()
            self.wait(5)
            logger.info("Dispensing.")
            self.wait(5)
            self.solids_dispenser.lock_dosing_head()
            # set antiestatic on
            # tare
            self.solids_dispenser.tare_balance()
            # Dispense a sample.
            # Expects JSON:
            # solids={1:["NaCl",10, "Salt"],2:["Ferrocynade",1, "Analyte"]}
            data = {"sample_id": solids[2][0], "mass": solids[2][1]}
            self.solids_dispenser.dispense(data)
            # get weight
            weight_analyte = self.solids_dispenser.get_sample_data()
            logger.info(f"Dispensed: {weight_analyte}")
            self.solids_dispenser.unlock_dosing_head()
            # set antiestatic off
            logger.info("Opening quantos doors.")
            self.solids_dispenser.open_side_doors()
            self.solids_dispenser.open_front_door()
            self.wait(3)
            logger.info(
                f"Returning cartridge number {experiment['analyte']['cartridge_pos']} with {experiment['salt']['sample_id']} to tower."
            )
            self.execute_routine_arm(
                f"place_cartridge_in_tower_{experiment['analyte']['cartridge_pos']}.json"
            )

        # LIQUID DISPENSING TODO put in a for loop

        logger.info("Moving vial to capper.")
        self.execute_routine_arm("pick_vial_from_quantos.json")
        self.execute_routine_arm("place_vial_in_capper.json")
        logger.info("Dispensing liquid.")
        # capper.hold_vial()
        self.liquids_dispenser.piston_to_dispense_position()
        self.wait(5)
        logger.debug("Pump status: %s", self.liquids_dispenser.status())
        self.wait(0.3)
        logger.debug("Pump valve: %s", self.liquids_dispenser.get_valve_pos())
        self.wait(0.3)
        self.liquid["liquid_id"] = liquids[1][2]
        self.liquid["volume"] = liquids[1][1] * 1000
        self.liquid["source_port"] = LIQUIDS_CHANNELS[1]
        logger.info(
            f"Dispensing {liquids[1][1]*1000} uL of {liquids[1][2]} from port {LIQUIDS_CHANNELS[1]}"
        )
        self.liquids_dispenser.dispense(self.liquid)
        self.wait(0.3)
        self.liquids_dispenser.move_home()
        self.wait(0.3)
        self.liquids_dispenser.piston_to_home_position()
        self.wait(5)
        # capper.release_vial()
        self.execute_routine_arm("pick_vial_from_capper.json")

        # Mixing

        if mix_ultrasound:
            logger.info("Moving vial to mixer.")
            self.execute_routine_arm("place_vial_in_mixer_2.json")
            self.execute_routine_arm("idle.json")
            logger.info("Mixing.")
            self.mixer.lower_lift()
            self.wait(15)
            self.mixer.turn_ultrasound_bath_on()
            self.wait(mixing_time)
            self.mixer.turn_ultrasound_bath_off()
            self.mixer.raise_lift()
            self.wait(15)
            self.execute_routine_arm("pick_vial_from_mixer_1.json")

        # Sample to carousel

        logger.info("Moving vial to bottom carousel.")
        self.execute_routine_arm("idle.json")
        self.execute_routine_arm("place_vial_in_bottom_carousel.json")
        self.execute_routine_arm("idle.json")
        self.home_arm()
        weights = [weight_salt, weight_analyte]
        return weights

    def analise_sample(
        self,
        echem_slot=2,
        cv_file_name="",
        mixing=True,
        cv_params={
            "potentiostat_id": 1,
            "i_range": 5,
            "start_potential": 0,
            "potential_vertex": 1,
            "scan_rate": 100,
            "cycles": 1,
            "increment": 0.01,
            "show_plot": True,
        },
        mixing_params={"mixing_type": "stirrer", "mixing_time_s": 300},
        purging_params={"purging_time_s": 180},
        experiment_type="analyte_in_electrolye",
        purging_during_cv=False,
    ):

        # Moving rack from carousel to echem

        logger.info("Moving rack to echem.")
        self.execute_routine_arm("pick_rack_from_bottom_carousel.json")
        self.execute_routine_arm(f"place_rack_in_{echem_slot}.json")

        # Mixing

        if mixing_params["mixing_type"] == "stirrer":
            self.stirr_samples(
                cycles=int(mixing_params["mixing_time_s"] / 2.5)
            )  # each cycle takes 2.5 secs

        # Measuring Ph

        logger.info("Setting ph measurement.")
        self.execute_routine_echem("ph_measurement.json")
        logger.info("Picking ph Probe")
        self.execute_routine_arm("pick_ph_probe.json")
        logger.info(f"Measuring ph in rack {echem_slot}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}.json")
        self.stirr_samples(cycles=3, sample_slot_id=echem_slot)
        self.ph_toledo_meter.press_read_button()
        self.wait(3)
        msg = self.ph_toledo_meter.read_ph()
        self.wait(2)
        ph_before = msg["pH"]
        temp_before = msg["temperature_C"]
        logger.info(f"Measurement done: {ph_before}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}_out.json")

        # Washing Ph probe

        logger.info("Washing ph probe.")
        self.execute_routine_arm(f"wash_ph_probe_be_in_rack_{echem_slot}.json")
        logger.info("Returning ph probe")
        self.execute_routine_arm("place_ph_probe.json")
        self.execute_routine_echem("idle.json")
        self.home_echem()
        if experiment_type == "analyte_in_electrolye":

            # Washing  Electrodes

            logger.info("Washing electrodes.")
            self.execute_routine_echem("wash_electrodes.json")
            self.wash_electrodes(cycles=10, electrode_id=echem_slot)
            self.execute_routine_echem("wash_electrodes_out.json")
            self.execute_routine_echem("ph_measurement.json")
            logger.info("Drying electrodes")
            self.echem.dryer_on()
            self.wait(10)
            self.echem.dryer_off()
            self.wait(0.1)
            self.execute_routine_echem("idle.json")
            self.home_echem()
            self.execute_routine_echem("idle.json")

        # PHOTO BEFORE EXPERIMENT OF ELECTRODES

        logger.info("Sinking electrodes in cell.")
        self.execute_routine_echem("cv_start_position.json")
        self.degassing_sample(degassing_time=purging_params["purging_time_s"])
        if purging_during_cv:
            self.echem.purger_on()
            self.wait(0.1)

        # CV Test logic

        try:
            logger.info("Executing CV test...")
            df, data = self.run_cyclic_voltammetry(
                potentiostat_id=3,
                i_range=cv_params["i_range"],
                start_potential=cv_params["start_potential"],
                potential_vertex=cv_params["potential_vertex"],
                scan_rate=cv_params["scan_rate"],
                cycles=cv_params["cycles"],
                increment=cv_params["increment"],
                show_plot=cv_params["show_plot"],
                file_name=cv_file_name,
            )
            V = df["Potential"].values
            I = df["Current"].values
            C = df["Cycle"].values
            logger.info("CV test done.")
        except Exception as e:
            logger.error(f"Not possible to connect with potentiostat: {e}")

            logger.info("Original CV configuration:")
            logger.info(f"       i_range={cv_params['i_range']}")
            logger.info(f"       start_potential={cv_params['start_potential']}")
            logger.info(f"       potential_vertex={cv_params['potential_vertex']}")
            logger.info(f"       scan_rate={cv_params['scan_rate']}")
            logger.info(f"       cycles={cv_params['cycles']}")
            logger.info(f"       increment={cv_params['increment']}")
            logger.info(f"       show_plot={cv_params['show_plot']}")
            logger.info(f"       file_name={cv_file_name}")
            while True:
                repeat = input("\nDo you want to repeat the CV test? (Y/N): ").strip().upper()

                if repeat == "N":
                    logger.info("CV test cancelled.")
                    break

                if repeat != "Y":
                    logger.error("Please enter Y or N.")
                    continue

                logger.info("\nEnter new values. Press ENTER to keep the current value.")

                try:

                    cv_params["start_potential"] = float(
                        input(f"start_potential [{cv_params['start_potential']}]: ")
                        or cv_params["start_potential"]
                    )
                    cv_params["potential_vertex"] = float(
                        input(f"potential_vertex [{cv_params['potential_vertex']}]: ")
                        or cv_params["potential_vertex"]
                    )

                    file_name = input(f"file_name [{cv_file_name}]: ").strip()
                    if file_name:
                        cv_file_name = file_name

                    logger.info("\nNew CV configuration:")
                    logger.info(f"       i_range={cv_params['i_range']}")
                    logger.info(f"       start_potential={cv_params['start_potential']}")
                    logger.info(f"       potential_vertex={cv_params['potential_vertex']}")
                    logger.info(f"       scan_rate={cv_params['scan_rate']}")
                    logger.info(f"       cycles={cv_params['cycles']}")
                    logger.info(f"       increment={cv_params['increment']}")
                    logger.info(f"       show_plot={cv_params['show_plot']}")
                    logger.info(f"       file_name={cv_file_name}")
                    logger.info("Executing CV test...")
                    df, data = self.run_cyclic_voltammetry(
                        potentiostat_id=3,
                        i_range=cv_params["i_range"],
                        start_potential=cv_params["start_potential"],
                        potential_vertex=cv_params["potential_vertex"],
                        scan_rate=cv_params["scan_rate"],
                        cycles=cv_params["cycles"],
                        increment=cv_params["increment"],
                        show_plot=cv_params["show_plot"],
                        file_name=cv_file_name,
                    )
                    V = df["Potential"].values
                    I = df["Current"].values
                    C = df["Cycle"].values
                    logger.info("CV test done.")
                    break

                except Exception as e:
                    logger.error(f"CV test failed: {e}")
                    logger.info(
                        "The current configuration will be used as reference for the next attempt."
                    )

        self.echem.purger_off()
        self.wait(0.1)
        self.execute_routine_echem("cv_end_position.json")
        self.execute_routine_echem("idle.json")
        self.home_echem()

        # measruing Ph after the test

        logger.info("Setting ph measurement.")
        self.execute_routine_echem("ph_measurement.json")
        if experiment_type == "analyte_in_electrolye":
            self.echem.dryer_on()
            self.wait(10)
            self.echem.dryer_off()
            self.wait(0.1)
        logger.info("Picking ph Probe")
        self.execute_routine_arm("pick_ph_probe.json")
        logger.info(f"Measuring ph in rack {echem_slot}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}.json")
        self.stirr_samples(cycles=3, sample_slot_id=1)
        self.ph_toledo_meter.press_read_button()
        self.wait(3)
        msg = self.ph_toledo_meter.read_ph()
        self.wait(2)
        ph_after = msg["pH"]
        temp_after = msg["temperature_C"]
        logger.info(f"Measurement done: {ph_after}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}_out.json")
        logger.info("Washing ph probe.")
        self.execute_routine_arm(f"wash_ph_probe_ae_in_rack_{echem_slot}.json")
        logger.info("Returning ph probe")
        self.execute_routine_arm("place_ph_probe.json")
        self.execute_routine_echem("idle.json")
        self.home_echem()
        return V, I, C, ph_before, ph_after, temp_before, temp_after

    def analise_blank(
        self,
        echem_slot=2,
        cv_file_name="",
        mixing=True,
        cv_params={
            "potentiostat_id": 1,
            "i_range": 5,
            "start_potential": 0,
            "potential_vertex": 1,
            "scan_rate": 100,
            "cycles": 1,
            "increment": 0.01,
            "show_plot": True,
        },
        mixing_params={"mixing_type": "stirrer", "mixing_time_s": 300},
        purging_params={"purging_time_s": 180},
        experiment_type="analyte_in_electrolye",
        purging_during_cv=False,
    ):

        # Moving rack from carousel to echem

        logger.info("Moving rack to echem.")
        self.execute_routine_arm("pick_rack_from_bottom_carousel.json")
        self.execute_routine_arm(f"place_rack_in_{echem_slot}.json")

        # Mixing

        if mixing_params["mixing_type"] == "stirrer":
            self.stirr_samples(
                cycles=int(mixing_params["mixing_time_s"] / 2.5)
            )  # each cycle takes 2.5 secs

        # Measuring Ph

        logger.info("Setting ph measurement.")
        self.execute_routine_echem("ph_measurement.json")
        logger.info("Picking ph Probe")
        self.execute_routine_arm("pick_ph_probe.json")
        logger.info(f"Measuring ph in rack {echem_slot}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}.json")
        self.stirr_samples(cycles=3, sample_slot_id=echem_slot)
        self.ph_toledo_meter.press_read_button()
        self.wait(3)
        msg = self.ph_toledo_meter.read_ph()
        self.wait(2)
        ph_before = msg["pH"]
        temp_before = msg["temperature_C"]
        logger.info(f"Measurement done: {ph_before}")
        self.execute_routine_arm(f"measure_ph_in_rack_{echem_slot}_out.json")

        # Washing Ph probe

        logger.info("Washing ph probe.")
        self.execute_routine_arm(f"wash_ph_probe_be_in_rack_{echem_slot}.json")
        logger.info("Returning ph probe")
        self.execute_routine_arm("place_ph_probe.json")
        self.execute_routine_echem("idle.json")
        self.home_echem()
        # if experiment_type == "analyte_in_electrolye":

        # Washing  Electrodes

        logger.info("Washing electrodes.")
        self.execute_routine_echem("wash_electrodes.json")
        self.wash_electrodes(cycles=10, electrode_id=echem_slot)
        self.execute_routine_echem("wash_electrodes_out.json")
        self.execute_routine_echem("ph_measurement.json")
        logger.info("Drying electrodes")
        self.echem.dryer_on()
        self.wait(10)
        self.echem.dryer_off()
        self.wait(0.1)
        self.execute_routine_echem("idle.json")
        self.home_echem()
        self.execute_routine_echem("idle.json")

        # PHOTO BEFORE EXPERIMENT OF ELECTRODES

        logger.info("Sinking electrodes in cell.")
        self.execute_routine_echem("cv_start_position.json")
        self.degassing_sample(degassing_time=purging_params["purging_time_s"])
        if purging_during_cv:
            self.echem.purger_on()
            self.wait(0.1)

        # CV Test logic

        try:
            logger.info("Executing CV test...")
            df, data = self.run_cyclic_voltammetry(
                potentiostat_id=3,
                i_range=cv_params["i_range"],
                start_potential=cv_params["start_potential"],
                potential_vertex=cv_params["potential_vertex"],
                scan_rate=cv_params["scan_rate"],
                cycles=5,
                increment=cv_params["increment"],
                show_plot=cv_params["show_plot"],
                file_name=cv_file_name,
            )
            V = df["Potential"].values
            I = df["Current"].values
            C = df["Cycle"].values
            logger.info("CV test done.")
        except Exception as e:
            logger.error(f"Not possible to connect with potentiostat: {e}")

            logger.info("Original CV configuration:")
            logger.info(f"       i_range={cv_params['i_range']}")
            logger.info(f"       start_potential={cv_params['start_potential']}")
            logger.info(f"       potential_vertex={cv_params['potential_vertex']}")
            logger.info(f"       scan_rate={cv_params['scan_rate']}")
            logger.info(f"       cycles={cv_params['cycles']}")
            logger.info(f"       increment={cv_params['increment']}")
            logger.info(f"       show_plot={cv_params['show_plot']}")
            logger.info(f"       file_name={cv_file_name}")
            while True:
                repeat = input("\nDo you want to repeat the CV test? (Y/N): ").strip().upper()

                if repeat == "N":
                    logger.info("CV test cancelled.")
                    break

                if repeat != "Y":
                    logger.error("Please enter Y or N.")
                    continue

                logger.info("\nEnter new values. Press ENTER to keep the current value.")

                try:

                    cv_params["start_potential"] = float(
                        input(f"start_potential [{cv_params['start_potential']}]: ")
                        or cv_params["start_potential"]
                    )
                    cv_params["potential_vertex"] = float(
                        input(f"potential_vertex [{cv_params['potential_vertex']}]: ")
                        or cv_params["potential_vertex"]
                    )

                    file_name = input(f"file_name [{cv_file_name}]: ").strip()
                    if file_name:
                        cv_file_name = file_name

                    logger.info("\nNew CV configuration:")
                    logger.info(f"       i_range={cv_params['i_range']}")
                    logger.info(f"       start_potential={cv_params['start_potential']}")
                    logger.info(f"       potential_vertex={cv_params['potential_vertex']}")
                    logger.info(f"       scan_rate={cv_params['scan_rate']}")
                    logger.info("       cycles= 5")
                    logger.info(f"       increment={cv_params['increment']}")
                    logger.info(f"       show_plot={cv_params['show_plot']}")
                    logger.info(f"       file_name={cv_file_name}")
                    logger.info("Executing CV test...")
                    df, data = self.run_cyclic_voltammetry(
                        potentiostat_id=3,
                        i_range=cv_params["i_range"],
                        start_potential=cv_params["start_potential"],
                        potential_vertex=cv_params["potential_vertex"],
                        scan_rate=cv_params["scan_rate"],
                        cycles=5,
                        increment=cv_params["increment"],
                        show_plot=cv_params["show_plot"],
                        file_name=cv_file_name,
                    )
                    V = df["Potential"].values
                    I = df["Current"].values
                    C = df["Cycle"].values
                    logger.info("CV test done.")
                    break

                except Exception as e:
                    logger.error(f"CV test failed: {e}")
                    logger.info(
                        "The current configuration will be used as reference for the next attempt."
                    )

        self.echem.purger_off()
        self.wait(0.1)
        self.execute_routine_echem("cv_end_position.json")
        self.execute_routine_echem("idle.json")
        self.home_echem()

        # Washing  Electrodes

        logger.info("Washing electrodes.")
        self.execute_routine_echem("wash_electrodes.json")
        self.wash_electrodes(cycles=10, electrode_id=echem_slot)
        self.execute_routine_echem("wash_electrodes_out.json")
        self.execute_routine_echem("ph_measurement.json")
        logger.info("Drying off electrodes")
        self.echem.dryer_on()
        self.wait(10)
        self.echem.dryer_off()
        self.wait(0.1)
        self.execute_routine_echem("idle.json")
        self.home_echem()
        ph_after = None
        temp_after = None
        return V, I, C, ph_before, ph_after, temp_before, temp_after

    def photograph_electrode(self, electrode_number=1, file_name=""):
        """Photograph an electrode and save the image to file_name."""
        # Move camera under the requested electrode

        self.execute_routine_echem(f"camera_under_electrode_{electrode_number}.json")
        self.wait(3)
        # Capture image from Flask camera API
        electrode_photo = self.camera.capture()
        self.wait(2)
        self.execute_routine_echem("zero.json")
        # Save JPEG bytes to the requested file
        with open(file_name, "wb") as f:
            f.write(electrode_photo)
        # execute_routine_echem("idle.json")
        self.home_echem()

        return file_name

    def cast_working_electrode(self, electrode_num=2, carousel_slot=0, mixing_time=60, mixing=True):
        logger.info("Homing top carousel.")
        self.top_carousel.home()
        self.wait(10)
        logger.info(f"Moving top carousel to position {carousel_slot}.")
        self.top_carousel.move_absolute(str(2))
        self.wait(5)
        self.top_carousel.move_absolute(str(carousel_slot))
        self.wait(3)

        logger.info("Homing echem.")
        self.home_echem()
        logger.info("Raising electrodes")
        self.pipette_bot.lower_electrodes()
        self.wait(2)
        logger.info("Homing pipette")
        self.home_pipette()
        logger.info("Homing arm")
        self.home_arm()
        logger.info("Picking vial from top carousel.")
        self.execute_routine_arm("pick_vial_from_top_carousel.json")
        if mixing:
            # move vial to mixer
            logger.info("Placing vial in mixer")
            self.execute_routine_arm(f"place_vial_in_mixer_{electrode_num}.json")
            logger.info("Lowering lift.")
            self.mixer.lower_lift()
            self.wait(15)
            logger.info("Sonicating.")
            self.mixer.turn_ultrasound_bath_on()
            self.wait(mixing_time)
            self.mixer.turn_ultrasound_bath_off()
            self.wait(0.5)
            logger.info("Raising lift.")
            self.mixer.raise_lift()
            self.wait(15)
            # pick vial from mixer
            logger.info("Picking vial from mixer")
            self.execute_routine_arm(f"pick_vial_from_mixer_{electrode_num}.json")
        # place vial in capper
        logger.info("Placing vial in capper")
        self.execute_routine_arm("place_vial_in_capper.json")

        logger.info("Uncapping vial.")
        self.capper.hold_vial()
        self.wait(2)
        self.capper.uncap()
        self.wait(3)
        self.capper.release_vial()
        self.wait(2)
        # pick vial from capper
        logger.info("Picking uncapped vial")
        self.execute_routine_arm("pick_vial_from_capper.json")
        # place vial in top carousel
        logger.info("Placing vial in carousel")
        self.execute_routine_arm("place_vial_in_top_carousel.json")
        # move top carousel to sampling position
        logger.info("Carousel to sampling position")
        self.top_carousel.move_absolute("sampling")
        self.wait(10)
        logger.info("Picking tip.")
        # move echem to under tip 00
        self.execute_routine_echem("under_pipette_tip_00.json")
        # pick tip
        self.execute_routine_pipette_robot("pick_tip_00.json")
        # home pipette to increase precision
        self.home_pipette()
        self.home_echem()
        logger.info("Sampling material")
        # move pipette over sampling vial
        self.execute_routine_pipette_robot("above_sampling_vial.json")
        # pre load pipette
        self.pipette_bot.pipette_preload()
        # move pipette tip inside vial
        self.execute_routine_pipette_robot("inside_sampling_vial.json")
        # load
        self.pipette_bot.pipette_load()
        self.wait(5)
        # move pipette over sampling vial
        self.execute_routine_pipette_robot("above_sampling_vial.json")
        # move pipette over  electrode 2
        logger.info("Casting electrode")
        self.execute_routine_pipette_robot(f"above_electrode_{electrode_num}.json")
        # move echem electrode under pipette
        self.execute_routine_echem("casting_position.json")
        # sample
        self.pipette_bot.pipette_unload()
        self.wait(1)
        logger.info("Disposing tip")
        # move pipette over tips deposit
        self.execute_routine_echem("under_pipette_disposal.json")
        self.execute_routine_pipette_robot("above_tips_deposit.json")
        # eject tip
        self.pipette_bot.pipette_eject_tip()
        self.wait(2)
        # move vial to zero
        self.execute_routine_pipette_robot("zero.json")
        self.execute_routine_echem("zero.json")
        # move carousel to pos 0
        logger.info(f"Moving top carousel to position {carousel_slot}.")
        self.top_carousel.move_absolute(str(carousel_slot))
        self.wait(10)
        # prick vial from top carousel
        logger.info("Picking uncapped vial from carousel.")
        self.execute_routine_arm("pick_vial_from_top_carousel.json")
        # place vial in capper
        logger.info("Placing uncapped vial in capper")
        self.execute_routine_arm("place_vial_in_capper.json")
        # Capping
        logger.info("Capping")
        self.capper.hold_vial()
        self.wait(2)
        self.capper.cap()
        self.wait(3)
        self.capper.release_vial()
        self.wait(1)
        # pcik vial from capper
        logger.info("picking vial from capper")
        self.execute_routine_arm("pick_vial_from_capper.json")
        # place vial in top carousel
        logger.info("Placing vial in top carousel")
        self.execute_routine_arm("place_vial_in_top_carousel.json")
        # home arm
        logger.info("Homing everything")

        # home pipette
        self.home_pipette()
        # home echem

    def polish(self, image_dir, echem_slot=2):

        # POLISHING? YES POLISH no? continue

        while True:
            answer = input(f"[WARNING] Polish electrode {echem_slot} (y/n)")
            if answer == "y" or answer == "Y":
                logger.info(f"Polishing electrode {echem_slot} ")

                # moving echem to wtting disc position
                self.execute_routine_echem("wetting_disc.json")
                # wetting for 3 secs
                self.echem.polisher_dropper_on()
                self.wait(11)
                self.echem.polisher_dropper_off()
                self.wait(0.1)
                self.polish_electrode(electrode_id=2, passes=10)
                # washing and drying routine again
                self.home_echem()
                logger.info("Washing electrodes.")
                self.execute_routine_echem("wash_electrodes.json")
                self.wash_electrodes(cycles=20, electrode_id=echem_slot)
                self.execute_routine_echem("wash_electrodes_out.json")
                self.execute_routine_echem("ph_measurement.json")
                logger.info("Drying electrodes")
                self.echem.dryer_on()
                self.wait(10)
                self.echem.dryer_off()
                self.wait(0.1)
                self.execute_routine_echem("idle.json")
                self.home_echem()
                self.home_echem()
                self.photograph_electrode(
                    electrode_number=2, file_name=image_dir / "electrode_after_polishing.png"
                )
                break
            elif answer == "n" or answer == "N":
                logger.warning(f"Electrode {echem_slot} not polished.")
                break
