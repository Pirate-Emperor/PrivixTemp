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

from datetime import datetime
import shutil
import json
import os
import glob
import subprocess
import sys

PID = os.getpid()

LOG_NAME = "simulation"
METRICS_NAME = "metrics"
LOG_FILE = f"{LOG_NAME}_{PID}.log"
VIS_LOG_FILE = "visualize.log"
METRICS_FILE = f"{METRICS_NAME}_{PID}.log"
VIS_METRICS_FILE = f"visualize_{METRICS_NAME}.log"
BENCHMARK_FILE = "aggregation_benchmark.log"

def log(msg, metrics=False):
    """
    Timestamped log. Writes to stdout and simulation.log.
    Optionally logs key events to metrics.log for performance/reliability analysis.
    """
    timestamped_msg = f"{datetime.now().strftime('%H:%M:%S.%f')[:-3]} - {msg}"
    print(timestamped_msg, flush=True)

    with open(LOG_FILE, "a") as f:
        f.write(timestamped_msg + "\n")
    if metrics:
        with open(METRICS_FILE, "a") as f:
            f.write(timestamped_msg + "\n")

def log_metric(node, msg_id, client_id=None, event=None, sent_ts=None, recv_ts=None, queue_len=None, dummy=False, tor_config=None):
    """Structured metrics log for reliability/latency"""
    metric = {
        "time": datetime.now().isoformat(timespec='milliseconds'),
        "node": node,
        "msg_id": msg_id,
        "client_id": client_id,
        "event": event,          # "init", "received", "forwarded", "sent", "dummy"
        "sent_ts": sent_ts,
        "recv_ts": recv_ts,
        "queue_len": queue_len,
        "dummy": dummy,
        "tor_config": tor_config
    }
    with open(METRICS_FILE, "a") as f:
        f.write(json.dumps(metric) + "\n")

def log_benchmark(client_values=None, masked_values=None, aggregated_result=None, n_clients=None):
    """
    Logs detailed benchmark info for secure aggregation.
    """
    timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]

    # optional consistency check
    consistency_check = None
    if client_values is not None and aggregated_result is not None:
        if isinstance(aggregated_result, int):
            consistency_check = sum(client_values) == aggregated_result
        elif isinstance(aggregated_result, list): # for poll
            summed = [sum(vals) for vals in zip(*client_values)]
            consistency_check = summed == aggregated_result

    entry = {
        "timestamp": timestamp,
        "n_clients": n_clients,
        "client_values": client_values,
        "masked_values": masked_values,
        "aggregated_result": aggregated_result,
        "consistency_check": consistency_check
    }

    with open(BENCHMARK_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

    print(f"{timestamp} - Logged benchmark for {n_clients or 'unknown'} clients, consistency={consistency_check}")



def snapshot_log():
    """
    Merge all PID-specific logs into combined visualization files.
    """
    try:
        sim_files = sorted(glob.glob(f"{LOG_NAME}_*.log"))
        with open(VIS_LOG_FILE, "w") as out:
            for f in sim_files:
                with open(f, "r") as infile:
                    shutil.copyfileobj(infile, out)

        metrics_files = sorted(glob.glob(f"{METRICS_NAME}_*.log"))
        with open(VIS_METRICS_FILE, "w") as out:
            for f in metrics_files:
                with open(f, "r") as infile:
                    shutil.copyfileobj(infile, out)

        print(f"[Visualizer] Merged {len(sim_files)} simulation logs and {len(metrics_files)} metrics logs into snapshot files.")
        print("[Visualizer] Launching post-analysis (run_analysis.py)...")
        subprocess.Popen([sys.executable, "run_analysis.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("[Visualizer] Analysis started in background.")
    except Exception as e:
        print(f"[Visualizer] Failed to merge logs: {e}")

def clear_logs():
    open(LOG_FILE, "w").close()
    open(VIS_LOG_FILE, "w").close()
    open(METRICS_FILE, "w").close()
    open(VIS_METRICS_FILE, "w").close()
    open(BENCHMARK_FILE, "w").close()
    for f in glob.glob(f"{LOG_NAME}_*.log") + glob.glob(f"{METRICS_NAME}_*.log"):
        try:
            os.remove(f)
        except Exception as e:
            print(f"[Logger] Failed to remove {f}: {e}")