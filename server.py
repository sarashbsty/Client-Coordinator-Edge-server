#This project use "\n" as the delimiter to indicate a complete message.

import socket
import threading
import os
import time
from collections import deque
import queue
import subprocess

#Shared Variables
clients = {}
edge_servers = {}
server_running = False
port = 0
logs = deque(maxlen=6)
IP = ""

#shared Buffers
request_buff = queue.Queue()
responce_buff = queue.Queue()
task_processor_queue = queue.Queue()

#locks
client_lock = threading.Lock()
edge_lock = threading.Lock()

def sum(x, y):
    return x + y

def multiply(x, y):
    return x * y

def substract(x, y):
    return x - y
                
def receiveOneFrame(socket, buffer=None):   # returns one complete decoded message and buffer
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

def dispatch_requests():  #Distributes request to internal task processors and edge_servers
    server_selector = -1
    while True:
        id, request = request_buff.get()

        if "sum" in request or "substract" in request: #send low cost processing to internal task processor
            task_processor_queue.put((id, request))
            continue

        with edge_lock:
            servers = list(edge_servers.items())
            
        if not servers:    #forward all request to task_processo() when no edge_server available
            task_processor_queue.put((id, request))
            continue
                
        server_selector = (server_selector + 1) % len(servers)
        edge_addr, edge_socket = servers[server_selector]

        try:
            edge_socket.sendall(f"{id},{request}\n".encode())
        except OSError:
            logs.append(f"Failed to dispatch request to [{edge_addr}]. Reverting to Task processor..")
            task_processor_queue.put((id, request))
    
def route_responses():   #send responces to respective clients
    while True:
        client_addr, payload = responce_buff.get()
        with client_lock:
            client_socket = clients.get(client_addr)
            
        if client_socket is None:
            logs.append(f"{client_addr} doesnot Exist")
        else:
            try:
                client_socket.sendall(f"{payload}\n".encode())
            except OSError:
                logs.append(f"Failed to route to ({client_addr})")

def task_processor():   #Internal task processing unit
    while True:
        id, task = task_processor_queue.get()
        try:
            payload = eval(task)
        except Exception as e:
            payload = e
        responce_buff.put((id, payload))
        logs.append(f"Task Processor Responded: ({id, payload})")
                        
def handleClient(client_socket, client_addr):   #receives client's request and put into request buffer
    with client_lock:
        clients[client_addr] = client_socket
        
    logs.append(f"({client_addr}) Connected")
    
    try:
        buffer = b""
        while server_running:
            request, buffer = receiveOneFrame(client_socket, buffer)           
            if request is None:
                break            
            elif request == "":
                continue
            else:     
                logs.append(f"({client_addr}) Requested \"{request}\"")
                request_buff.put((client_addr, request.strip()))
                        
    except OSError as exc:
        logs.append(f"{exc} ({client_addr})")
            
    finally:
        client_socket.close()
        logs.append(f"({client_addr}) Disconnected")
        with client_lock:
            clients.pop(client_addr, None)

def handleEdgeServer(edge_socket, edge_addr):   #receives edge_server's responce and put into responce buffer
    with edge_lock:
        edge_servers[edge_addr] = edge_socket
        
    logs.append(f"[{edge_addr}] Connected")
    
    try:
        buffer = b""
        while server_running:
            responce, buffer = receiveOneFrame(edge_socket, buffer)            
            if responce is None:
                break                
            elif responce == "":
                continue                
            else:
                id, payload = responce.split(",", 1)
                responce_buff.put((id, payload))
                logs.append(f"[{edge_addr}] Responded \"{(id, payload)}\"")
            
    except Exception as e:
        logs.append(f"{e} [{edge_addr}]")
    
    finally:
        edge_socket.close()
        logs.append(f"Disconnected [{edge_addr}]")
        with edge_lock:
            edge_servers.pop(edge_addr, None)
            
def startServer():
    global server_running
    
    listen_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listen_socket.bind(("0.0.0.0" , port))
    listen_socket.listen()
    listen_socket.settimeout(0.3)
    server_running = True
    
    logs.append(f"Server listening on port {port}.....")
    while server_running:
        try:          
            client_socket, client_addr = listen_socket.accept()
            client_socket.settimeout(0.3)
            client_addr = f"{client_addr[0]}:{client_addr[1]}"
            threading.Thread(target=handleClient , args=(client_socket , client_addr) , daemon=True).start()
            
        except OSError:
            continue
    
    listen_socket.close()
    logs.append("Server listening socket Closed")
        
def showStatus():
    while True:
        time.sleep(0.3)
        
        # Save the cursor position used by the menu/input
        print("\033[s", end="", flush=True)

        # sets cursor to top of the terminal
        print("\033[H", end="")
        
        lines = [
            "========== SERVER STATUS ==========",
            f"Status:       {'Running' if server_running else 'Stopped'}",
            F"IP:           {IP if server_running else "NULL"}",
            f"Port:         {port if server_running else "NULL"}",
            f"Clients:      {list(clients)}",
            f"Edge Server:  {list(edge_servers)}",
            "",
            *list(logs)
        ]
        
        lines.extend([""] * (15 - len(lines))) 
      
        # \033[2K means first it will clear the whole 'line' and draws the new characters
        for line in lines:
            print(f"\033[2K{line}") 

        # Restore the menu/input cursor position
        print("\033[u", end="", flush=True)

def get_active_interface_IP():
    ip = subprocess.check_output(
        ["hostname", "-I"], text=True
    ).strip().split()[0]
    return ip

def main():
    global server_running, port, IP
    
    IP = get_active_interface_IP()
    
    print("\033[2J\033[H" , end="") #clear screen and set cursor to line1, col1
    threading.Thread(target=showStatus, daemon=True).start() 
    threading.Thread(target=dispatch_requests, daemon=True).start()
    threading.Thread(target=route_responses, daemon=True).start()
    threading.Thread(target=task_processor, daemon = True).start()
       
    while True:
        # sets cursor to line 13, col 1 and then clears everything from here till bottom
        print("\033[16;1H\033[J", end="") 
        print("========= SERVER CONTROL =========")
        print("1. Start Server")
        print("2. Add Edge Server")
        print("3. Stop Server")
        print("4. Clear Logs")
        print("0. exit")
        choice = int(input("Enter Choice: "))
        while choice < 0 or choice > 4:
            choice = int(input("Wrong Choice Given, Enter again: "))
        
        match choice:
            case 1:     
                if server_running:
                    print("'----Server is already Running...")
                    time.sleep(1)
                else:
                    port = int(input("'----On which port? "))
                    threading.Thread(target=startServer, daemon=True).start()
            
            case 2:
                try:
                    if not server_running:
                        raise Exception("Start Server First...")
                    edge_host_port = input("Enter ip_port Address: ")
                    edge_ip, edge_port = edge_host_port.split(':',1)
                    edge_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    edge_socket.settimeout(1)
                    edge_socket.connect((edge_ip , int(edge_port)))
                    threading.Thread(target=handleEdgeServer, args=(edge_socket, edge_host_port), daemon=True).start()
       
                except Exception as exc:
                    print(f"{exc}...", end="")
                    input()
                     
            case 3:
                if server_running:
                    server_running = False
                else:
                    print("'----Server is already Stopped")
                    time.sleep(1)
            
            case 4:
                logs.clear()
                        
            case 0: 
                if server_running:
                    server_running = False
                print("Exiting....")
                time.sleep(1)
                break

if __name__ == "__main__":
    main()
