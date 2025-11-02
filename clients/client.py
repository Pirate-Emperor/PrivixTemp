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
import random
import json
import uuid
import time
import socks
from datetime import datetime
from utils import secure_aggregation as sa
from utils.logger import log, log_metric


def create_socket(host, port, use_tor=False, tor_port=9050):
    """Creates a TCP or Tor SOCKS5 socket depending on config."""
    if use_tor:
        s = socks.socksocket()
        s.set_proxy(socks.SOCKS5, "127.0.0.1", tor_port)
        s.connect((host, port))
    else:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((host, port))
    return s


def generate_value(use_case="stats", n_options=5):
    if use_case == "stats":
        return random.randint(0, 100)
    elif use_case == "poll":
        vec = [0] * n_options
        vec[random.randint(0, n_options - 1)] = 1
        return vec


def send_to_mixnode(value, client_id, tor_config, default_host="127.0.0.1", default_port=8001):
    """Send masked value to MixNode1, with Tor routing if required."""
    use_tor = False
    hidden_services = tor_config.get("hidden_services", [])
    node_hosts = tor_config.get("node_hosts", {})

    # determine destination
    host = default_host
    if "MixNode 1" in hidden_services and tor_config.get("use_tor", False):
        use_tor = True
        host = node_hosts.get("MixNode 1", default_host)

    msg = {
        "client_id": client_id,
        "msg_id": f"{client_id}-{uuid.uuid4().hex[:6]}",
        "sent_ts": time.time(),
        "value": value
    }

    data = json.dumps(msg).encode()
    log(f"[Client {client_id}] Sending msg_id={msg['msg_id']} to MixNode 1 ({host}) "
        f"{'(via Tor)' if use_tor else '(via TCP)'}")
    log_metric(node=f"Client {client_id}", msg_id=msg["msg_id"],
               client_id=client_id, event="sent", sent_ts=msg["sent_ts"])

    try:
        s = create_socket(host, default_port, use_tor=use_tor)
        s.sendall(data)
        s.close()
    except Exception as e:
        log(f"[Client {client_id}] ERROR sending to MixNode 1 ({host}): {e}")


if __name__ == "__main__":
    value = generate_value("stats")
    dummy_tor_cfg = {
        "use_tor": True,
        "hidden_services": ["MixNode 1", "Aggregator"],
        "node_hosts": {"MixNode 1": "mixnode1hidden.onion"}
    }
    send_to_mixnode(value, 0, dummy_tor_cfg)
