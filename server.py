import socket as sock
import threading
import os
import time
import random
from collections import deque

#Shared Variables
clients = []
edge_server = []
server_running = False
port = 0
logs = deque(maxlen=6)
client_lock = threading.Lock()
server_lock = threading.Lock()

def main():
    global server_running, port, edge_server, logs
    
    os.system("cls")
    threading.Thread(target=showStatus, daemon=True).start() 
    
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
                    host_port = input("Enter ip_port Address: ")
                    ip, port = host_port.split(':',1)
                    
                    edge_socket = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
                    edge_socket.settimeout(5)
                    edge_socket.connect((ip , int(port)))
                        
                    with server_lock:
                        edge_server.append((edge_socket, host_port))
                    logs.append(f"[{host_port}] Connected")
                        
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
                
# returns one complete decoded message    
def receiveOneFrame(socket):
    buffer = b""
    while True:
        try:
            data = socket.recv(1024)
        except TimeoutError:
            return ""
        
        # The other side has closed its sending side or closed the socket
        if not data:
            return None
            
        buffer += data 
        if b"\n" in buffer:
            message , buffer =  buffer.split(b"\n", 1)
            return message.decode()             
        
def doTask(edge_socket, edge_addr, request):
    try:
        edge_socket.sendall(f"{request}\n".encode())
        responce = receiveOneFrame(edge_socket)
        logs.append(f"{edge_addr} Responded: {responce}")
        
    except ValueError:
        try:
            edge_socket.sendall("Incorrect Data Arrived\n".encode())            
        except OSError:
            pass
        finally:
            logs.append(f"Incorrect Data Given by edge server: {edge_addr}")
        
    except OSError as exc:
        with server_lock:
            if (edge_socket, edge_addr) in edge_server:
                edge_server.remove((edge_socket, edge_addr))
        logs.append(f"{exc}")
                
def handleClient(client_socket, client_addr):
    global clients, logs
    
    client_addr = f"{client_addr[0]}:{client_addr[1]}"
    logs.append(f"({client_addr}) Connected")
    client_socket.settimeout(1)
    
    with client_lock:
        clients.append((client_socket , client_addr))
        
    try:
        while server_running:
            
            #unblocks after 1 sec and returns "" if no bytes arrived 
            request = receiveOneFrame(client_socket)           
            
            if request is None:
                break            
            
            elif request == "":
                continue
                
            logs.append(f"({client_addr}) Requested \"{request}\"")
            
            #handleTask
            with server_lock:
                edge_socket, edge_addr = random.choice(edge_server)
            
            edge_socket.sendall(f"{request}\n".encode())
            responce = receiveOneFrame(edge_socket)
                        
            if responce is None:
                client_socket.sendall("No responce from Edge Server\n".encode())
                logs.append(f"Edge Server {edge_addr} didnot Respond..")
                #then, need to remove the edge server
            
            elif responce == '':
                continue
                
            else:
                logs.append(f"[{edge_addr}] Responded \"{responce}\"")
                client_socket.sendall(f"{responce}\n".encode())
                
    except ValueError:
        try:
            client_socket.sendall("Incorrect Data Arrived\n".encode())
        except OSError:
            pass
        logs.append(f"Incorrect Data Given by client: {client_addr}")
            
    except OSError as exc:
        logs.append(f"{exc}")
            
    finally:
        client_socket.close()
        logs.append(f"({client_addr}) Disconnected")
        with client_lock:
            if (client_socket , client_addr) in clients:
                clients.remove((client_socket , client_addr))
    
def startServer():
    global logs, server_running
    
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
            f"Clients:      {[tup[1] for tup in clients]}",
            f"Edge Server:  {[tup[1] for tup in edge_server]}",
            "",
            *list(logs)
        ]
        
        lines.extend([""] * (15 - len(lines))) 
      
        # \033[2K means first it will clear the whole 'line' and draws the new characters
        for line in lines:
            print(f"\033[2K{line}") 

        # Restore the menu/input cursor position
        print("\033[u", end="", flush=True)

if __name__ == "__main__":
    main()
