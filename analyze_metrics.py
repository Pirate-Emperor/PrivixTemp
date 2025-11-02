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

import json
from collections import defaultdict
import statistics
import matplotlib.pyplot as plt
import argparse
import os

METRICS_FILE = "visualize_metrics.log"

class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    RESET = "\033[0m"
    BOLD = "\033[1m"

def print_section(title):
    print(f"\n{Colors.BOLD}{title}{Colors.RESET}")
    print("-" * len(title))

def main(save_dir=None):
    # load metrics
    events = []
    with open(METRICS_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                events.append(json.loads(line))
            except Exception as e:
                print(f"Skipping invalid line: {e}")

    from collections import defaultdict
    msg_events = defaultdict(list)
    for ev in events:
        msg_events[ev["msg_id"]].append(ev)

    # compute metrics
    end_to_end_latencies = []
    per_hop_latencies = defaultdict(list)
    queue_sizes = defaultdict(list)
    total_messages = 0
    delivered_messages = 0
    dummy_messages = 0

    prev_ts_per_msg = {}

    for msg_id, evs in msg_events.items():
        evs_sorted = sorted(evs, key=lambda x: x["time"])
        sent_ts = None
        recv_ts_agg = None
        dummy = False

        for ev in evs_sorted:
            node = ev.get("node")
            if ev.get("queue_len") is not None:
                queue_sizes[node].append(ev["queue_len"])
            if ev.get("dummy"):
                dummy = True
                dummy_messages += 1
            if ev["event"] == "sent":
                sent_ts = ev.get("sent_ts")
                if not dummy:
                    total_messages += 1
                prev_ts_per_msg[msg_id] = sent_ts
            elif ev["event"] == "received":
                recv_ts = ev.get("recv_ts")
                if msg_id in prev_ts_per_msg:
                    latency = recv_ts - prev_ts_per_msg[msg_id]
                    if latency >= 0:
                        per_hop_latencies[node].append(latency)
                    prev_ts_per_msg[msg_id] = recv_ts
                if node == "Aggregator" and not dummy:
                    recv_ts_agg = recv_ts

        if sent_ts and recv_ts_agg:
            latency = recv_ts_agg - sent_ts
            if latency >= 0:
                end_to_end_latencies.append(latency)
                delivered_messages += 1

    def summarize(name, values):
        if not values:
            return f"{name}: No data"
        return f"{name}: mean={statistics.mean(values):.3f}s, min={min(values):.3f}s, max={max(values):.3f}s"

    # [PRINT REPORT]
    print_section("MIXNET METRICS SUMMARY")
    print(f"Total messages sent (non-dummy): {total_messages}")
    # print(f"Delivered messages to Aggregator: {delivered_messages}")
    delivery_rate = delivered_messages / total_messages if total_messages else 0
    # print(f"Delivery rate: {Colors.OKGREEN if delivery_rate==1 else Colors.WARNING}{delivery_rate*100:.1f}%{Colors.RESET}")
    print(f"Total dummy messages: {dummy_messages}")

    print_section("End-to-End Latency (Client -> Aggregator)")
    print(summarize("E2E latency", end_to_end_latencies))

    print_section("Per-Hop Latency (MixNodes)")
    for node, lat_list in per_hop_latencies.items():
        print(summarize(node, lat_list))

    print_section("Queue Statistics per Node")
    for node, qlist in queue_sizes.items():
        if qlist:
            print(f"{node}: avg={statistics.mean(qlist):.1f}, max={max(qlist)}")

    print_section("Latency Distribution Summary")
    if end_to_end_latencies:
        print(f"Median E2E latency: {statistics.median(end_to_end_latencies):.3f}s")
        print(f"Std dev E2E latency: {statistics.stdev(end_to_end_latencies):.3f}s")

    print(f"\n{Colors.HEADER}Metrics analysis complete{Colors.RESET}")

    # [PLOTS/FIGURE_IMG]
    if end_to_end_latencies:
        plt.figure(figsize=(10, 5))
        plt.hist(end_to_end_latencies, bins=20, color='skyblue', edgecolor='black')
        plt.title("End-to-End Latency Distribution (Client -> Aggregator)")
        plt.xlabel("Latency (s)")
        plt.ylabel("Number of Messages")
        plt.grid(True)
        if save_dir:
            plt.savefig(os.path.join(save_dir, "e2e_latency.png"))
        else:
            plt.show()

    for node, lat_list in per_hop_latencies.items():
        if lat_list:
            plt.figure(figsize=(10, 4))
            plt.hist(lat_list, bins=20, color='lightgreen', edgecolor='black')
            plt.title(f"Per-Hop Latency Distribution at {node}")
            plt.xlabel("Latency (s)")
            plt.ylabel("Number of Messages")
            plt.grid(True)
            if save_dir:
                plt.savefig(os.path.join(save_dir, f"{node}_latency.png"))
            else:
                plt.show()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--save", help="Save plots to specified directory instead of showing them.", default=None)
    args = parser.parse_args()
    main(save_dir=args.save)
