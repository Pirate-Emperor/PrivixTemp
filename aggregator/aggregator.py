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
import json
import time
import socks  # PySocks for Tor routing
from datetime import datetime
from utils import secure_aggregation as sa
from utils.logger import log, snapshot_log, log_metric, log_benchmark

RECEIVED = []
LOCK = threading.Lock()
N_CLIENTS = None  # set via init
TOR_CONFIG = None  # will be filled from init message


def handle_client(conn, addr):
    data = conn.recv(8192)
    conn.close()
    if not data:
        return

    recv_ts = time.time()
    try:
        msg = json.loads(data.decode())

        # init message
        if msg.get("event") == "init":
            global N_CLIENTS, TOR_CONFIG
            N_CLIENTS = msg.get("num_clients")
            TOR_CONFIG = msg.get("tor_config", {})
            use_tor = TOR_CONFIG.get("use_tor", False)
            hidden_services = TOR_CONFIG.get("hidden_services", [])
            log(f"[Aggregator] Received init. Expecting {N_CLIENTS} clients. "
                f"Tor enabled={use_tor}, hidden_services={hidden_services}")
            return

        # ignore dummy messages
        if msg.get("dummy"):
            log(f"[Aggregator] Ignored dummy message {msg.get('msg_id')} from {addr}")
            return

        # normal client message
        client_id = msg.get("client_id")
        value = msg.get("value")
        sent_ts = msg.get("sent_ts", None)
        latency = (recv_ts - sent_ts) if sent_ts else None

        with LOCK:
            RECEIVED.append(value)

        if latency:
            log(f"[Aggregator] Received msg_id={msg.get('msg_id')} from Client {client_id}. "
                f"Latency={latency:.3f}s. Total received: {len(RECEIVED)}")
            log_metric(node="Aggregator", msg_id=msg.get('msg_id'),
                       client_id=client_id, event="received",
                       sent_ts=sent_ts, recv_ts=recv_ts, dummy=msg.get("dummy", False))
        else:
            log(f"[Aggregator] Received value from Client {client_id}. "
                f"Total received: {len(RECEIVED)}")

    except Exception as e:
        log(f"[Aggregator] Error decoding message from {addr}: {e}")


def compute_aggregate():
    """Perform aggregation once all client values have arrived."""
    while True:
        time.sleep(1)
        if N_CLIENTS is None:
            continue

        with LOCK:
            if len(RECEIVED) >= N_CLIENTS:
                first = RECEIVED[0]
                agg = sa.aggregate_masked(RECEIVED)
                ts = datetime.now().strftime('%H:%M:%S.%f')[:-3]
                if isinstance(first, int):
                    log(f"[Aggregator] All clients received ({len(RECEIVED)}). Aggregated numeric stats at {ts}")
                    log(f"[Aggregator] Individual masked stats: {RECEIVED}")
                    log(f"[Aggregator] Aggregated numeric stats: {agg}")
                else:
                    log(f"[Aggregator] All clients received ({len(RECEIVED)}). Aggregated poll vectors at {ts}")
                    log(f"[Aggregator] Individual masked poll vectors: {RECEIVED}")
                    log(f"[Aggregator] Aggregated poll totals: {agg}")

                log_benchmark(masked_values=RECEIVED.copy(), aggregated_result=agg, n_clients=N_CLIENTS)
                snapshot_log()
                RECEIVED.clear()


def create_socket(host, port, use_tor=False, tor_port=9050):
    """Create a normal or Tor SOCKS5 socket."""
    if use_tor:
        s = socks.socksocket()
        s.set_proxy(socks.SOCKS5, "127.0.0.1", tor_port)
        s.bind(("", port))
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, port))
    return s


def server():
    global TOR_CONFIG
    TOR_CONFIG = TOR_CONFIG or {}
    use_tor = TOR_CONFIG.get("use_tor", False)
    hidden_services = TOR_CONFIG.get("hidden_services", [])
    node_hosts = TOR_CONFIG.get("node_hosts", {})

    host = "127.0.0.1"
    port = 9000
    if "Aggregator" in hidden_services or node_hosts.get("Aggregator", "").endswith(".onion"):
        use_tor = True

    s = create_socket(host, port, use_tor=use_tor)
    s.listen(100)
    log(f"[Aggregator] Running on port {port} "
        f"({'Tor hidden service' if use_tor else 'TCP'})")

    threading.Thread(target=compute_aggregate, daemon=True).start()
    while True:
        conn, addr = s.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    server()
