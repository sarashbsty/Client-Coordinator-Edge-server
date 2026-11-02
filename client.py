import socket as sock
import time
import os
import threading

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

def EnterRequest(socket):
    while True:
        request = input("Enter Request: ")
        data = f"{request}\n"
        socket.sendall(data.encode()) 
        time.sleep(0.2)
        
def receiver(socket):
    buffer = b""
    while True:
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

threading.Thread(target=EnterRequest, args=(client_socket,), daemon=True).start()
receiver(client_socket)
    
client_socket.close()



