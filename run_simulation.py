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

import threading
import time
from clients import client as cl
from utils import secure_aggregation as sa
from datetime import datetime
from utils.logger import log, clear_logs, log_benchmark, log_metric
import os
import socket
import json

# ---+---+---+---+---+---+---+---+---+---+---+---+---+---
# [Simulation Parameters]
N_CLIENTS = 10 # (editable)
USE_CASE = "poll"  # "stats" or "poll" # (editable)
POLL_SLOT = 5 if USE_CASE == "poll" else 1 # (optional-editable)

# [Tor Configuration]
USE_TOR =False  # toggle this ON/OFF (editable)
HIDDEN_SERVICES = ["MixNode 1", "MixNode 2", "MixNode 3", "Aggregator"]  # multiple hidden services supported (editable)
# ---+---+---+---+---+---+---+---+---+---+---+---+---+---

# map node names to hosts
NODE_HOSTS = {
    "MixNode 1": "dqrwprinhsf6niv7bjnxetj3xiic2h2rqibvfwm7tjkhzjjtus3s4pqd.onion",
    "MixNode 2": "5w4m3yrs5fu2j6nyhhugs64bybkvgngo6tko7rtxkajmxxcmnix2ccad.onion",
    "MixNode 3": "zjzoaekxaf5jayadakf26ic7ohng53npnahdbda4uujnkqv42pt2sxqd.onion",
    "Aggregator": "qihpe5ia5atx22vowfkeiwrlazdnbbyc75qaao7wws7tzlwaopnilkad.onion",
}
TOR_CONFIG = {
    "use_tor": USE_TOR,
    "hidden_services": HIDDEN_SERVICES,
    "node_hosts": NODE_HOSTS,
}
os.environ["N_CLIENTS"] = str(N_CLIENTS)

def send_init_to_node(host, port, msg, tor_config=None):
    """Send an init message to a node."""
    try:
        if tor_config:
            s = socks.socksocket()
            s.set_proxy(socks.SOCKS5, "127.0.0.1", 9050)
            s.connect((host, port))
        else:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((host, port))
        s.sendall(json.dumps(msg).encode())
        s.close()
    except Exception as e:
        log(f"[Simulation] Failed to send init to {host}:{port} — {e}")

def broadcast_init(num_clients, tor_config):
    """Send init info to aggregator + all mixnodes."""
    node_hosts = tor_config.get("node_hosts", {})
    msg_agg = {"event": "init", "num_clients": num_clients, "tor_config": tor_config}
    send_init_to_node("127.0.0.1", 9000, msg_agg)
    send_init_to_node(node_hosts["Aggregator"], 9000, msg_agg, tor_config)

    msg_mix = {"event": "init", "tor_config": tor_config}
    for (node_id, port) in [(1, 8001), (2, 8002), (3, 8003)]:
        send_init_to_node("127.0.0.1", port, msg_mix)
        send_init_to_node(node_hosts[f"MixNode {node_id}"], port, msg_mix, tor_config)
    log_metric(node="Simulation", msg_id="init", event="init", tor_config=tor_config)
    time.sleep(0.5)

# client worker
def run_client(client_id, values, masks, tor_config):
    value = values[client_id]
    mask = masks[client_id]
    masked = sa.apply_mask(value, mask)
    log(f"[Client {client_id}] Original value: {value}")
    log(f"[Client {client_id}] Computed mask: {mask}")
    log(f"[Client {client_id}] Masked value ready: {masked}")
    log(f"[Client {client_id}] Sending to MixNode 1. Total clients ready: {N_CLIENTS}")
    cl.send_to_mixnode(masked, client_id, tor_config)

def main():
    clear_logs()

    # send initialization info to all nodes
    broadcast_init(N_CLIENTS, TOR_CONFIG)
    # generate client values and masks
    values = [cl.generate_value(USE_CASE, POLL_SLOT) for _ in range(N_CLIENTS)]
    r = sa.generate_pairwise_masks(N_CLIENTS, POLL_SLOT)
    masks = [sa.compute_client_mask(i, r) for i in range(N_CLIENTS)]

    # launch all clients
    threads = []
    for i in range(N_CLIENTS):
        t = threading.Thread(target=run_client, args=(i, values, masks, TOR_CONFIG))
        t.start()
        threads.append(t)
        time.sleep(0.1)

    for t in threads:
        t.join()

    # benchmark
    log(f"Original client values: {values}")
    log_benchmark(client_values=values, n_clients=N_CLIENTS)


if __name__ == "__main__":
    main()
