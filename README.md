# Edge Server Offloading by a coordinator Server

A small TCP-based edge-server offloading project built with Python sockets and threads. It contains three programs:

- **`server.py`** — the central server. It accepts client connections, queues incoming requests, processes selected requests locally, and can forward other requests to connected edge servers.
- **`edge_server.py`** — an edge worker. It listens for a connection from the central server and evaluates requests forwarded to it.
- **`client.py`** — an interactive TCP client. It connects to the central server, sends requests, and prints responses.

## 1. Requirements

- Python **3.12 or newer** is recommended.
- A terminal on Linux, or an environment that provides the `hostname -I` command.
- All machines must be able to reach one another over the network if the programs run on separate machines.

The scripts use only Python standard-library modules; no `pip install` step is required.

> **Platform note:** Both server programs obtain an IP address by running `hostname -I`. This is available on common Linux distributions and many WSL environments, but is not a portable Windows command. Run the programs in Linux/WSL, or adapt `get_active_interface_IP()` for your operating system.

## 2. Project files

Keep the three scripts in the same directory:

```text
project/
├── client.py
├── server.py
└── edge_server.py
```

Run each program in a separate terminal.

## 3. Start the system

The edge Server must be listening before you add it to the central server.

### Terminal 1 — start an edge server

```bash
python3 edge_server.py
```

The program asks for a port number. For example:

```text
Enter Port Number: 9001
```

Keep this process running. It displays its IP address, port, connected clients, and recent log entries.

### Terminal 2 — start the central server

```bash
python3 server.py
```

The central server displays a control menu. Choose **1** to start it and enter a listening port, for example:

```text
Enter Choice: 1
'----On which port? 8000
```

The central server listens on all network interfaces (`0.0.0.0`) on the selected port.

### Add the edge server

In the central server's menu, choose **2** and enter the edge server's IP address and port in `IP:PORT` format:

```text
Enter Choice: 2
Enter ip_port Address: 192.168.1.20:9001
```

Replace the example address with the IP address and port shown by the edge-server machine. The central server initiates the TCP connection to the edge server.

The central server's status display should list the connected edge server.

### Terminal 3 — start a client

```bash
python3 client.py
```

The client displays its detected IP address and asks for the central server's address:

```text
Enter Server IP Port address: 192.168.1.10:8000
```

Enter the central server's reachable IP and port, not the edge server's address.

## 4. Send requests

After connecting, enter a Python-style arithmetic expression at the client prompt:

```text
Enter Request: sum(10, 20)
Responce: 30
Enter Request: multiply(6, 7)
Responce: 42
Enter Request: substract(50, 8)
Responce: 42
```

The functions currently defined by the server and edge server are:

| Function | Example | Result |
|---|---|---:|
| `sum(x, y)` | `sum(10, 20)` | `30` |
| `multiply(x, y)` | `multiply(6, 7)` | `42` |
| `subtract(x, y)` | `substract(50, 8)` | `42` |
| `divide(x, y)` | `divide(10, 2)` | `5.0` |    


### Where requests are processed

The central server's dispatcher currently applies these rules:

- Requests containing `sum` or `substract` are sent to the central server's internal task processor.
- Other requests are sent to an available edge server, rotating through the connected edge servers.
- If no edge server is connected, requests are processed by the central server's internal task processor.
- If sending a request to an edge server raises an `OSError`, the central server puts that request onto its internal task-processing queue.

For example, `multiply(6, 7)` is sent to an edge server when one is connected. Without an edge server, it is handled locally.

## 5. Stop the programs

- **Client:** the client receiver exits when the server disconnects. To stop an active client session cleanly, stop the central server or close the client terminal.
- **Central server:** choose **3** in its menu to stop listening, or choose **0** to stop and exit.
- **Edge server:** press **Enter** in its terminal when prompted to stop.

The central server menu also provides **4 — Clear Logs**.

## 6. Network setup and troubleshooting

### Connection refused

- Confirm the destination program is running.
- Check that the IP address and port are correct.
- Start the edge server before adding it in the central server menu.
- Confirm that the machine's firewall allows inbound TCP connections on the selected ports.

### Client cannot connect

The client must connect to the central server's IP and listening port. The central server binds to `0.0.0.0`, so it listens on its available network interfaces, subject to firewall and network configuration.

### Programs are on different machines

Use the machines' mutually reachable LAN or routed IP addresses.

### Terminal display

The status displays use ANSI escape sequences to redraw the terminal. Use a terminal with ANSI escape-sequence support.
> **NOTE**: There can be glitches frequently due to which some text are erased or malformed. Use menu option **4 — Clear Logs** to fix.

## 7. Message framing and internal protocol

The programs use **newline-delimited TCP messages**. A newline (`\n`) marks the end of one complete message. TCP is a byte stream, so the receiver accumulates bytes until it finds the delimiter.

At the client-to-central-server boundary, the client sends the expression followed by a newline, for example:

```text
multiply(6, 7)\n
```

The central server associates the request with the connected client's address and forwards edge work using an identifier and expression separated by a comma:

```text
client-address,multiply(6, 7)\n
```

The edge server returns the same identifier with the result:

```text
client-address,42\n
```

The central server uses that identifier to route the result back to the corresponding client. The client receives the response as a newline-delimited message.
