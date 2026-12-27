import socket
import time

HOST_PIPPETTE = "192.168.0.150" 
HOST_POLISHER = "192.168.0.151" 
HOST_PUMPS = "192.168.0.152" 
HOST_ROTATOR_TOP = "192.168.0.153"
HOST_ROTATOR_BOTTOM = "192.168.0.154"
PORT = 5000

def send_command(cmd, host):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, PORT))
        s.sendall((cmd + "\n").encode())
        print(f"Sent: {cmd}")

# Example usage
while True:
    comando = input("Comando: ")
    instruction = comando.split(':')
    if instruction[0] == 'P':
        if instruction[1] in ['1','2','3','4','5','6','7','8','9']:
            # 1 for loading the pippete / 4 to complete the process
            # 2 for unloading the pippete
            # 3 for ejecting the tipU:1
            # 4 for homing both servos
            # 5 set lowest speed for loading
            # 6 set medium speed for loading
            # 7 set fastest speed for loading
            send_command(str(instruction[1]), HOST_PIPPETTE)
    elif instruction[0] == 'M':
        if instruction[1] in ['1','2','3','4','5','6','7','8','9']:
            # 1 for lowering the  electrodes
            # 2 for rising he electrodes
            # 3 for switching on the polisher
            # 4 for switching off the polisher
            # 5 for switching on the pump
            # 6 for switchingt off the pump
            # 7 for setting speed to the fastest
            # 8 for setting speed to the medium
            # 9 for setting the speed to the lowest
            send_command(str(instruction[1]), HOST_POLISHER)
    elif instruction[0] == 'U':
        if instruction[1] in ['1','2','3','4','5','6','7','8']:
            # 1  Lift Up
            # 2  Lift Down
            # 3  Shaker ON
            # 4  Shaker OFF
            # 5  Pumps ON (all)
            # 6  Pumps OFF (all)
            # 7  Emergency Status Check
            # 8  Stop Lift (disable both enable & direction)
            send_command(str(instruction[1]), HOST_PUMPS)
    elif instruction[0] == 'R':  # Nuevo: Rotador
        # Ejemplos:
        # R:home  → hace homing
        # R:go 90 → va a 90 grados
        if instruction[1].startswith("home"):
            send_command("home", HOST_ROTATOR_BOTTOM)
        elif instruction[1].startswith("go"):
            send_command(instruction[1], HOST_ROTATOR_BOTTOM)
    elif instruction[0] == 'T':  # Nuevo: Rotador
        # Ejemplos:
        # R:home  → hace homing
        # R:go 90 → va a 90 grados
        if instruction[1].startswith("home"):
            send_command("home", HOST_ROTATOR_TOP)
        elif instruction[1].startswith("go"):
            send_command(instruction[1], HOST_ROTATOR_TOP)
    elif instruction[0] == 'EXIT':
        break
    else:
        print("[Error] Invalid Instruction." )
#time.sleep(3)
