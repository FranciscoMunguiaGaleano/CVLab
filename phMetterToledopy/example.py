from toledophmetter import ToledoPhMeter
import time

TOLEDO_PH_METER_URL= "http://192.168.0.141:5005"
SERVO_URL = "192.168.0.159"
SERVO_PORT = 5000


if __name__ == "__main__":
    pHmeter = ToledoPhMeter(name="FiveEasy Plus", toledophmeter_url=TOLEDO_PH_METER_URL, servo_url=SERVO_URL, servo_port=SERVO_PORT)
    print(pHmeter.status())
    input("Press the read button...?")
    print(pHmeter.press_read_button()['message'])
    print(f"[INFO] The pH is: {pHmeter.read_ph()['pH']}")
    print(pHmeter.status())
    
