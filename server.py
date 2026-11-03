import socket as sock
import threading
import os
import time
import random
from collections import deque
import queue

#Shared Variables
clients = {}
edge_servers = {}
server_running = False
port = 0
logs = deque(maxlen=6)

#shared Buffers
request_buff = queue.Queue()
responce_buff = queue.Queue()

#locks
client_lock = threading.Lock()
edge_lock = threading.Condition()
                
# returns one complete decoded message and buffer    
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

def multiplexer():
    while True:
        with edge_lock:
            while not edge_servers:
                edge_lock.wait()
            
        for edge_addr in list(edge_servers):
            edge_socket = edge_servers.get(edge_addr)
            if edge_socket is None:
                continue
            id, request = request_buff.get()
            try:
                edge_socket.sendall(f"{id},{request}\n".encode())

            except OSError:
                logs.append(f"Multiplexing Failed on [{edge_addr}]")      
        
def demultiplexer():
    while True:
        client_addr, payload = responce_buff.get()
        with client_lock:
            client_socket = clients.get(client_addr)
            
        if client_socket is None:
            logs.append(f"{client_addr} doesnot Exist")
        else:
            try:
                client_socket.sendall(f"{payload}\n".encode())
                responce_buff.task_done()
            except OSError:
                logs.append(f"Demultiplexing failed on ({client_addr})")
                        
def handleClient(client_socket, client_addr):
    
    client_addr = f"{client_addr[0]}:{client_addr[1]}"
    logs.append(f"({client_addr}) Connected")
    client_socket.settimeout(3)
    
    with client_lock:
        clients[client_addr] = client_socket
        
    try:
        client_buffer = b""
        while server_running:
            
            #unblocks after 1 sec and returns "" if no bytes arrived 
            request, client_buffer = receiveOneFrame(client_socket, client_buffer)           
            if request is None:
                break            
            elif request == "":
                continue
                
            logs.append(f"({client_addr}) Requested \"{request}\"")
            
            #handleTask
            offload = False
            with edge_lock:
                if edge_servers:
                    offload = True
             
            if offload:
                request_buff.put((client_addr, request.strip()))
                
            else:
                try:
                    responce = eval(request.strip())
                except Exception as e:
                    responce = e
                finally:
                    logs.append(f"Responded: {responce}")
                    client_socket.sendall(f"{responce}\n".encode())                    
            
    except OSError as exc:
        logs.append(f"{exc} ({client_addr})")
            
    finally:
        client_socket.close()
        logs.append(f"({client_addr}) Disconnected")
        with client_lock:
            clients.pop(client_addr, None)

def handleEdgeServer(edge_socket, edge_addr):    
    with edge_lock:
        edge_servers[edge_addr] = edge_socket
        edge_lock.notify()
        
    logs.append(f"[{edge_addr}] Connected")
    
    try:
        buffer = b""
        while server_running:
            responce, buffer = receiveOneFrame(edge_socket, buffer)
            
            if responce is None:
                raise ConnectionResetError("socket closed by Remote Host")
                
            elif responce == "":
                continue
                
            else:
                id, payload = responce.split(",", 1)
                responce_buff.put((id, payload))
                logs.append(f"[{edge_addr}] Responded \"{(id, payload)}\"")
            
    except Exception as e:
        logs.append(f"{e} [{edge_addr}]")
    
    finally:
        logs.append(f"Disconnected [{edge_addr}]")
        with edge_lock:
            edge_servers.pop(edge_addr, None)
            
def startServer():
    global server_running
    
    listen_socket = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
    listen_socket.bind(("0.0.0.0" , port))
    listen_socket.listen()
    listen_socket.settimeout(0.3)
    server_running = True
    
    logs.append(f"Server listening on port {port}.....")
    while server_running:
        try:          
            client_socket, client_addr = listen_socket.accept()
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
            F"IP:           {sock.gethostbyname(sock.gethostname()) if server_running else "NULL"}",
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

def main():
    global server_running, port
    
    os.system("cls")
    threading.Thread(target=showStatus, daemon=True).start() 
    threading.Thread(target=multiplexer, daemon=True).start()
    threading.Thread(target=demultiplexer, daemon=True).start()
    
    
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
                    edge_socket = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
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
                break

if __name__ == "__main__":
    main()
