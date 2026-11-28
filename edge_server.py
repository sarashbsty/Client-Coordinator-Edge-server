import socket
import threading
import subprocess
import time
from collections import deque

logSize = 12
logs = deque(maxlen=logSize)
server_running = False
IP = ""
port = 0
clients = {}
client_lock = threading.Lock()

def get_active_interface_IP():
    ip = subprocess.check_output(["hostname", "-I"], text=True).strip().split()[0]
    return ip
    
def receiveOneFrame(socket, buffer=None):
    if buffer is None:
        buffer = b""
        
    while True:
        try:
            data = socket.recv(1)
        except TimeoutError:
            return "", buffer
        
        # The other side has closed its sending side or closed the socket
        if not data:
            return None, buffer
            
        buffer += data 
        if b"\n" in buffer:
            message , buffer =  buffer.split(b"\n", 1)
            return message.decode(), buffer 

def sum(x, y):
    return x + y

def multiply(x, y):
    return x * y

def substract(x, y):
    return x - y
    
def handleClient(socket, addr):
    with client_lock:
        clients[addr] = socket
    
    socket.settimeout(0.3)
    logs.append(f"{addr} Connected")
    
    buffer = b""
    while server_running:
        request, buffer = receiveOneFrame(socket, buffer)        
        if request is None:
            break            
        elif request == "":
            continue
        else:
            id, request = request.split("," , 1)
            logs.append(f"{addr}: {request}")
            try:
                responce = eval(request.strip())
                socket.sendall(f"{id},{responce}\n".encode())
                
            except Exception as exc:
                socket.sendall(f"{id},{exc}\n".encode())
   
    socket.close()
    logs.append(f"{addr} Disconnected")
    with client_lock:
            clients.pop(addr, None)

def startServer():
    global server_running
    
    listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listen_socket.bind(("0.0.0.0" , port))
    listen_socket.listen()
    listen_socket.settimeout(0.3)
    
    server_running = True
    while server_running:
        try:
            conn, addr = listen_socket.accept()
            threading.Thread(target=handleClient, args=(conn, addr), daemon=True).start()
            
        except OSError:
            continue
    
    listen_socket.close()
    logs.append("Server listening Socket closed")

def showStatus():
    while True:
        lines = [
            "================STATUS===============",
            f"IP: {IP} ",
            f"Port: {port}",
            f"Clients: {list(clients)}",
            "",
            *list(logs)
        ]

        lines.extend([""] * (logSize - len(logs)))
        lines.extend(["--------------------------------------"])

        time.sleep(0.3)

        # Save the cursor position used by the menu/input
        print("\033[s", end="", flush=True)
        
        # sets cursor to top of the terminal
        print("\033[H", end="")

        # \033[2K means first it will clear the whole 'line' in the screen and then draws the new characters
        for line in lines:
            print(f"\033[2K{line}") 

        # Restore the menu/input cursor position
        print("\033[u", end="", flush=True)
        
def main():
    global port, IP, server_running
    
    print("\033[2J\033[H" , end="") #clears Screen

    IP = get_active_interface_IP()
    port = int(input("Enter Port Number: "))

    threading.Thread(target=showStatus, daemon=True).start()
    threading.Thread(target=startServer, daemon=True).start()

    print("\033[19;1H", end="")  #set cursor to line19:col1
    input("Press Enter to Stop...")
    server_running = False
    time.sleep(1) #to wait 1sec so that other daemon threads exit gracefully

if __name__ == "__main__":
    main()