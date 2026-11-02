import socket as sock
import time
import os
import threading
import random

server_connected = False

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

def autoRequest(socket):
    commands = ["sum", "multiply", "substract"]
    while server_connected:
        x = random.randint(0,100)
        y = random.randint(0,100)
        command = "".join([random.choice(commands) , f"({x},{y})"])
        
        data = f"{command}\n"
        socket.sendall(data.encode())
        print(command)
        time.sleep(1)            
        
def receiver(socket):
    buffer = b""
    while server_connected:
        responce, buffer = receiveOneFrame(socket, buffer)
        if responce is None:
            print("\nServer Disconneted...")
            return
        
        if responce == "":
            continue
        
        else:
            print(f"Responce: {responce}")
 
os.system("cls")
 
ip_port = input("Enter IP Port address: ")
server_addr = ip_port.split(":",1)
server_addr = (server_addr[0], int(server_addr[1]))

client_socket = sock.socket(sock.AF_INET, sock.SOCK_STREAM)
client_socket.connect(server_addr)

server_connected = True

threading.Thread(target=autoRequest, args=(client_socket,), daemon=True).start()
receiver(client_socket)

server_connected = False
    
client_socket.close()



