import socket
import time
import requests
import time

ROBOT_URL = "http://192.168.0.140:5003"
DISPENSERS_URL = "http://192.168.0.141:5003"

def send_command(cmd, host):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, 5000))
        s.sendall((cmd + "\n").encode())
        print(f"Sent: {cmd}")

def post(URL, endpoint, data=None):
    """Helper for POST requests"""
    url = f"{URL}{endpoint}"
    res = requests.post(url, json=data)
    try:
        response_json = res.json()
        print(f"[POST] {endpoint} ->", response_json)
        return response_json
    except requests.exceptions.JSONDecodeError:
        # If response is empty or not JSON, just print raw text or status
        print(f"[POST] {endpoint} -> Non-JSON response or server shutdown.")
        print("Status code:", res.status_code)
        print("Response text:", res.text)
        return None

def get(URL, endpoint):
    """Helper for GET requests"""
    url = f"{URL}{endpoint}"
    res = requests.get(url)
    print(f"[GET] {endpoint} ->", res.json())
    return res.json()

if __name__ == "__main__":
    post(ROBOT_URL, "/shutdown")
    time.sleep(5)
    post(DISPENSERS_URL, "/shutdown")
    time.sleep(5)