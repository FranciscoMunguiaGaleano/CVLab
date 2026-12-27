import requests
import time

class OptaRelayController:
    def __init__(self, ip):
        self.base_url = f"http://{ip}"

    def _send(self, path):
        try:
            url = self.base_url + path
            print(f"Sending request: {url}")
            r = requests.get(url, timeout=3)
            r.raise_for_status()
            print(f" → OK ({r.status_code})")
            return True
        except Exception as e:
            print(f"Error sending {path}: {e}")
            return False

    # --- Low-level control ---
    def on(self, n):  
        return self._send(f"/main{n}")
    def off(self, n): 
        return self._send(f"/mainoff{n}")
    def ext_on(self, n):  
        return self._send(f"/ext{n}")
    def ext_off(self, n): 
        return self._send(f"/offext{n}")

    # --- High-level device actions ---
    # /1 for gripper on/off (open/close)
    def gripper_open(self): 
        print("[Gripper] Opening...")
        return self.off(4)
    def gripper_close(self): 
        print("[Gripper] Closing...")
        return self.on(4)

    # /2 for cartridgeHolder on turns clockwise off turns anticlockwise
    def cartridge_turn_cw(self): 
        print("[Cartridge Holder] Turning clockwise...")
        return self.ext_off(3)
    def cartridge_turn_ccw(self): 
        print("[Cartridge Holder] Turning anticlockwise...")
        return self.ext_on(3)

    # /3 for capperCapHolder on holds the cap off unholds the cap
    def capper_cap_hold(self): 
        print("[Capper Cap Holder] Holding cap...")
        return self.ext_on(4)
    def capper_cap_release(self): 
        print("[Capper Cap Holder] Releasing cap...")
        return self.ext_off(4)

    # /4 for capperVialHolder on holds the vial off unhold the vial
    def capper_vial_hold(self): 
        print("[Capper Vial Holder] Holding vial...")
        return self.ext_on(5)
    def capper_vial_release(self): 
        print("[Capper Vial Holder] Releasing vial...")
        return self.ext_off(5)

    # /ext1 for capperCapLift on lifts the cap off lowers the cap
    def capper_lift_up(self): 
        print("[Capper Lift] Raising cap...")
        return self.ext_off(6)
    def capper_lift_down(self): 
        print("[Capper Lift] Lowering cap...")
        return self.ext_on(6)

    # /ext2 for dispensing on put the piston at dispensing position off return the piston to home
    def dispensing_position(self): 
        print("[Dispensing] Moving piston to dispensing position...")
        return self.ext_on(7)
    def dispensing_home(self): 
        print("[Dispensing] Returning piston to home position...")
        return self.ext_off(7)

    # /ext3 for PurgerMain on for on off for off
    def purger_main_on(self): 
        print("[Purger Main] ON")
        return self.on(1)
    def purger_main_off(self): 
        print("[Purger Main] OFF")
        return self.off(1)

    # /ext4 for Dryer turns dryer on or off
    def dryer_on(self): 
        print("[Dryer] ON")
        return self.on(2)
    def dryer_off(self): 
        print("[Dryer] OFF")
        return self.off(2)

    # /ext5 for PurguerStock on for on off for off
    def purger_stock_on(self): 
        print("[Purger Stock] ON")
        return self.on(3)
    def purger_stock_off(self): 
        print("[Purger Stock] OFF")
        return self.off(3)


# === Example usage ===
if __name__ == "__main__":
    opta = OptaRelayController("192.168.0.158")

    # Example test sequence (modify freely)
    time.sleep(3)
    #opta.dryer_off(); time.sleep(5)
    opta.gripper_open(); time.sleep(5)
    opta.gripper_close(); time.sleep(5)
    opta.cartridge_turn_ccw(); time.sleep(5)
    opta.cartridge_turn_cw(); time.sleep(5)
    opta.capper_vial_hold(); time.sleep(1)
    opta.capper_lift_down(); time.sleep(1)
    opta.capper_cap_hold(); time.sleep(1)
    opta.capper_lift_up(); time.sleep(5)
    opta.dispensing_position() ; time.sleep(5)
    opta.dispensing_home() ; time.sleep(5)
    opta.capper_lift_down(); time.sleep(1)
    opta.capper_cap_release(); time.sleep(1)
    opta.capper_vial_release(); time.sleep(1)
    ##TESTED##
    opta.purger_stock_on();time.sleep(2)
    opta.purger_stock_off()
    opta.purger_main_on();time.sleep(2)
    opta.purger_main_off()
    #opta.dryer_on(); time.sleep(2)
    #opta.dryer_off()

