import socket
import queue
import threading
import os
import time
import random

CPU_load = 50
server_running = False
port = 0

def receiveOneFrame(socket):
    buffer = b""
    while True:
        data = socket.recv(1024)
        
        # The other side has closed its sending side or closed the socket gracefully
        if not data:
            return None
            
        buffer += data
        if b"\n" in buffer:
            message , buffer =  buffer.split(b"\n", 1)
            return message.decode()  

def sum(x, y):
    return x + y

def multiply(x, y):
    return x * y
    
def handleClient(socket, addr):
    task_queue = queue.Queue()
    
    while server_running:
        request = receiveOneFrame(socket)
        
        if request is None:
            print(f"{addr} Disconnected")
            
        elif request == "":
            continue
        
        else:
            print(f"{addr}: {request}")
            try:
                randomNo = random.uniform(0.3, 3.0)
                responce = eval(request.strip(), time.sleep(randomNo))
                socket.sendall(f"{responce}\n".encode())
                
            except Exception as exc:
                socket.sendall(f"{exc}\n".encode())
   
    socket.close()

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
    print("Server listening Socket closed")
       
os.system("cls")

port = int(input("Enter Port Number: "))
threading.Thread(target=startServer, daemon=True).start()

input("Press Enter to Stop...")
server_running = False
