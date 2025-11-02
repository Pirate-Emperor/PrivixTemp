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

import re
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--save", type=str, default=None, help="Directory to save plots")
args = parser.parse_args()
save_dir = args.save
if save_dir:
    os.makedirs(save_dir, exist_ok=True)

logfile = "visualize.log"
events = []

def ts_to_seconds(ts):
    t = datetime.strptime(ts, "%H:%M:%S.%f")
    return t.hour * 3600 + t.minute * 60 + t.second + t.microsecond / 1e6

client_ids_set = set()

# parse log and collect clients
with open(logfile, "r") as f:
    for line in f:
        ts_match = re.match(r"(\d+:\d+:\d+\.\d+)", line)
        if not ts_match:
            continue
        ts = ts_match.group(1)
        t_sec = ts_to_seconds(ts)

        # Client sends to MixNode 1
        m_client = re.search(r"\[Client (\d+)\].*Sending msg_id=([\w-]+) to (MixNode \d+)", line)
        if m_client:
            client_id, msg_id, dst = m_client.groups()
            client_id = int(client_id)
            client_ids_set.add(client_id)
            events.append((t_sec, f"Client {client_id}", dst, msg_id))
            continue

        # MixNode forwards message to next hop
        m_forward = re.search(r"\[(MixNode \d+)\] Forwarded msg_id=([\w-]+) to .* at", line)
        if m_forward:
            src_mix, msg_id = m_forward.groups()
            if src_mix == "MixNode 1":
                dst = "MixNode 2"
            elif src_mix == "MixNode 2":
                dst = "MixNode 3"
            elif src_mix == "MixNode 3":
                dst = "Aggregator"
            else:
                dst = "Unknown"
            events.append((t_sec, src_mix, dst, msg_id))
            continue

        # Aggregator receives
        m_agg = re.search(r"\[Aggregator\] Received msg_id=([\w-]+) from Client (\d+)", line)
        if m_agg:
            msg_id, client_id = m_agg.groups()
            client_id = int(client_id)
            client_ids_set.add(client_id)
            events.append((t_sec, "MixNode 3", "Aggregator", msg_id))
            continue


# build nodes dynamically
client_nodes = [f"Client {i}" for i in sorted(client_ids_set)]
mix_nodes = ["MixNode 1", "MixNode 2", "MixNode 3", "Aggregator"]
nodes = client_nodes + mix_nodes
y_map = {node: i for i, node in enumerate(nodes)}


# [PLOTS]
plt.figure(figsize=(18, 10))
colors = cm.get_cmap("tab20", max(len(client_nodes), 10))  # dynamically scale colors

for t, src, dst, msg_id in events:
    client_match = re.search(r"(\d+)-", msg_id)
    client_id = int(client_match.group(1)) if client_match else 0
    y_src = y_map[src]
    y_dst = y_map[dst]
    color = colors(client_id % len(client_nodes))
    plt.arrow(t, y_src, 0, y_dst - y_src, head_width=0.02, color=color, alpha=0.8)
    plt.text(t, (y_src + y_dst)/2, f"C{client_id}", fontsize=7, color=color)

plt.yticks(list(y_map.values()), list(y_map.keys()))
plt.xlabel("Time (seconds)")
plt.title("Message Flow Through Mixnet (Client → MixNodes → Aggregator)")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()

# save or show
if save_dir:
    plt.savefig(os.path.join(save_dir, "Message_flow.png"))
    print(f"[Visualizer] Plot saved at {os.path.join(save_dir, 'Message_flow.png')}")
else:
    plt.show()
