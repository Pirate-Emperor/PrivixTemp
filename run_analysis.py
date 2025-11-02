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

import os
import re
import subprocess
from datetime import datetime

# regex to remove ANSI escape sequences
ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def strip_ansi(text):
    return ANSI_ESCAPE.sub('', text)

def run_and_capture(cmd, out_file):
    """Run a command, capture stdout/stderr, strip ANSI codes, and append to out_file."""
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    cleaned_output = strip_ansi(result.stdout)
    with open(out_file, "a") as f:
        f.write(cleaned_output)
        f.write("\n")

def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join("results", timestamp)
    os.makedirs(out_dir, exist_ok=True)

    log_file = os.path.join(out_dir, "result.log")

    print(f"Running analysis... results will be stored in: {out_dir}")
    with open(log_file, "w") as f:
        f.write(f"===== RESULTS TIMESTAMP: {timestamp} =====\n\n")

    # [Run analyze_metrics.py]
    print("[1/4] Running analyze_metrics.py...")
    with open(log_file, "a") as f:
        f.write("===== ANALYZE METRICS =====\n")
    run_and_capture(["python", "analyze_metrics.py", "--save", out_dir], log_file)

    # [Run analyze_aggregation.py]
    print("[2/4] Running analyze_aggregation.py...")
    with open(log_file, "a") as f:
        f.write("\n===== ANALYZE AGGREGATION =====\n")
    run_and_capture(["python", "analyze_aggregation.py", "--save", out_dir], log_file)

    # [Run visualize.py]
    print("[3/4] Running visualize.py...")
    with open(log_file, "a") as f:
        f.write("\n===== VISUALIZE MIXNET =====\n")
    run_and_capture(["python", "visualize.py", "--save", out_dir], log_file)

    # [Run privacy_benchmark.py]
    print("[4/4] privacy_benchmark.py...")
    with open(log_file, "a") as f:
        f.write("\n===== PRIVACY BENCHMARK =====\n")
    run_and_capture(["python", "privacy_benchmark.py", "--save", out_dir], log_file)

    print(f"Analysis complete! Check {out_dir}/result.log and plots in {out_dir}")

if __name__ == "__main__":
    main()
