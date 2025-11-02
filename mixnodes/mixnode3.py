"""
Author: Rahul Kumar Singh
Version: v1.0 – October 2025
License: All Rights Reserved – No Use Permitted

Copyright (c) 2025 Rahul Kumar Singh. All rights reserved.
Any use of this code for research, education, commercial, or other purposes is strictly prohibited without explicit written permission from the author.

Disclaimer:
This code is strictly private and confidential.
It is not intended for experimentation, production, or any form of deployment.
Unauthorized copying, modification, or distribution is prohibited.
"""

import socket
import threading
import time
import random
import json
import os
import socks
from datetime import datetime
from utils.logger import log, log_metric

# [CONFIG]
PORT = int(os.getenv("MIXNODE3_PORT", 8003))
TOR_PORT = int(os.getenv("MIXNODE3_TOR_PORT", 9050))
NEXT_HOP = (os.getenv("NEXT_HOST", "127.0.0.1"), int(os.getenv("NEXT_PORT1", 9000)))
NODE_ID = os.getenv("NODE_NAME", "MixNode 3")
NEXT_NODE_ID = os.getenv("NNODE_NAME", "Aggregator")

BATCH_TIME = float(os.getenv("BATCH_TIME", "1.0"))
MIN_HOLD = float(os.getenv("MIN_HOLD", "0.5"))
MIN_JITTER = float(os.getenv("MIN_JITTER", "0.05"))
MAX_JITTER = float(os.getenv("MAX_JITTER", "0.25"))
COVER_RATE = float(os.getenv("COVER_RATE", "0.2"))
FIXED_PAYLOAD_LEN = int(os.getenv("FIXED_PAYLOAD_LEN", "256"))

queue_lock = threading.Lock()
msg_queue = []
TOR_CONFIG = None
USE_TOR = False


def now():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def pad_message(msg):
    encoded = json.dumps(msg).encode()
    diff = FIXED_PAYLOAD_LEN - len(encoded)
    if diff > 0:
        msg["_pad"] = "0" * diff
    return msg


def create_socket(host, port, use_tor=False, tor_port=TOR_PORT):
    """Create a normal or Tor SOCKS5 socket."""
    if use_tor:
        s = socks.socksocket()
        s.set_proxy(socks.SOCKS5, "127.0.0.1", tor_port)
        s.bind((host, port))
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
    return s


def handle_client(conn, addr):
    """Receive message or init message."""
    data = conn.recv(8192)
    conn.close()
    if not data:
        return
    try:
        msg = json.loads(data.decode())

        # init message
        if msg.get("event") == "init":
            global TOR_CONFIG, USE_TOR
            TOR_CONFIG = msg.get("tor_config", {})
            hidden_services = TOR_CONFIG.get("hidden_services", [])
            USE_TOR = TOR_CONFIG.get("use_tor", False) and NEXT_NODE_ID in hidden_services
            log(f"[{NODE_ID}] Received init. Tor enabled={USE_TOR}, hidden={NODE_ID in hidden_services}")
            return

        arrival = time.time()
        with queue_lock:
            msg_queue.append((msg, arrival))
        log(f"[{NODE_ID}] Received msg from client {msg.get('client_id')} (queue={len(msg_queue)}) at {now()}")
        log_metric(node=NODE_ID, msg_id=msg.get("msg_id"), client_id=msg.get("client_id"),
                   event="received", recv_ts=arrival, queue_len=len(msg_queue), dummy=msg.get("dummy", False))

    except Exception as e:
        log(f"[{NODE_ID}] Error decoding message: {e}")


def forward_message(msg):
    """Forward a single message to next hop, possibly over Tor."""
    next_host, next_port = NEXT_HOP
    use_tor = USE_TOR
    try:
        if use_tor:
            node_hosts = TOR_CONFIG.get("node_hosts", [])
            next_host = node_hosts[NEXT_NODE_ID]
            s = socks.socksocket()
            s.set_proxy(socks.SOCKS5, "127.0.0.1", TOR_PORT)
            s.connect((next_host, next_port))
        else:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((next_host, next_port))

        s.sendall(json.dumps(msg).encode())
        s.close()

        log(f"[{NODE_ID}] Forwarded msg_id={msg.get('msg_id', '?')} to {NEXT_HOP} "
            f"({'Tor' if use_tor else 'TCP'}) at {now()}")
        log_metric(node=NODE_ID, msg_id=msg.get("msg_id"), client_id=msg.get("client_id"),
                   event="forwarded", sent_ts=time.time(), dummy=msg.get("dummy", False))
    except Exception as e:
        log(f"[{NODE_ID}] ERROR forwarding to next hop {NEXT_HOP}: {e}")


def batch_worker():
    """Periodically process queue: hold, shuffle, jitter, send."""
    while True:
        time.sleep(BATCH_TIME)
        nowt = time.time()
        ready = []
        with queue_lock:
            still_waiting = []
            for msg, arr_t in msg_queue:
                if nowt - arr_t >= MIN_HOLD:
                    ready.append(msg)
                else:
                    still_waiting.append((msg, arr_t))
            msg_queue[:] = still_waiting

        if not ready:
            log(f"[{NODE_ID}] No eligible messages at {now()} (queue={len(msg_queue)})")
            continue

        random.shuffle(ready)
        log(f"[{NODE_ID}] Shuffled batch of {len(ready)} messages at {now()}")

        for msg in ready:
            msg = pad_message(msg)
            jitter = random.uniform(MIN_JITTER, MAX_JITTER)
            threading.Timer(jitter, forward_message, args=(msg,)).start()
            log(f"[{NODE_ID}] Scheduled msg with jitter={jitter:.3f}s at {now()}")


def cover_traffic_worker():
    """Generate dummy cover messages periodically."""
    if COVER_RATE <= 0:
        return
    interval = 1.0 / COVER_RATE
    counter = 0
    while True:
        time.sleep(interval)
        dummy = {
            "dummy": True,
            "msg_id": f"cover-{NODE_ID}-{counter}",
            "client_id": None,
            "sent_ts": time.time(),
            "value": None
        }
        with queue_lock:
            msg_queue.append((dummy, time.time()))
        counter += 1
        log(f"[{NODE_ID}] Injected cover msg {dummy['msg_id']} at {now()}")


def server():
    """Start mixnode listener."""
    global USE_TOR, TOR_CONFIG
    TOR_CONFIG = TOR_CONFIG or {}
    use_tor = TOR_CONFIG.get("use_tor", False)
    hidden_services = TOR_CONFIG.get("hidden_services", [])
    node_hosts = TOR_CONFIG.get("node_hosts", [])

    host = "127.0.0.1"
    if NODE_ID in hidden_services:
        use_tor = True
        host = node_hosts[NODE_ID]

    s = create_socket(host, PORT, use_tor=use_tor)
    s.listen(100)
    log(f"[{NODE_ID}] Running on port {PORT} "
        f"({'Tor hidden service' if use_tor else 'TCP'}), next hop {NEXT_HOP}")

    threading.Thread(target=batch_worker, daemon=True).start()
    threading.Thread(target=cover_traffic_worker, daemon=True).start()
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    server()
