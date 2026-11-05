import socket
import queue
import threading
import os
import time
import random

CPU_load = 50
server_running = False
port = 0
    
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
    task_queue = queue.Queue()
    
    buffer = b""
    while server_running:
        request, buffer = receiveOneFrame(socket, buffer)        
        if request is None:
            print(f"{addr} Disconnected")
            break            
        elif request == "":
            continue
        else:
            id, request = request.split("," , 1)
            
            print(f"{addr}: {request}")
            try:
                randomNo = random.uniform(0.3, 3.0)
                responce = eval(request.strip())
                socket.sendall(f"{id},{responce}\n".encode())
                
            except Exception as exc:
                socket.sendall(f"{id},{exc}\n".encode())
   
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


'''
def recv_exact(sock, size):
    data = bytearray()

    while len(data) < size:
        chunk = sock.recv(size - len(data))

        if not chunk:
            raise ConnectionError("Connection closed")

        data.extend(chunk)

    return bytes(data)


def receive_message(sock):
    header = recv_exact(sock, 4)

    message_length = int.from_bytes(header, "big")

    return recv_exact(sock, message_length)
'''