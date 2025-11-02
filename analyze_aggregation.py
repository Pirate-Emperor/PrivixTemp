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
from utils import secure_aggregation as sa
import statistics

BENCHMARK_LOG = "aggregation_benchmark.log"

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

def load_benchmark_entries():
    """Load all JSON entries from the benchmark log."""
    entries = []
    with open(BENCHMARK_LOG, "r") as f:
        for line in f:
            try:
                entries.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue
    return entries

def print_value_stats(values):
    """Print stats for scalar or vector values."""
    if not values:
        print("No values to analyze")
        return
    if isinstance(values[0], list):
        vector_len = len(values[0])
        print(f"Vector length per client: {vector_len}")
        for i in range(vector_len):
            ith_vals = [v[i] for v in values]
            print(f"  Element {i}: min={min(ith_vals)}, max={max(ith_vals)}, sum={sum(ith_vals)}, mean={statistics.mean(ith_vals):.2f}")
    else:
        print(f"Min: {min(values)}, Max: {max(values)}, Sum: {sum(values)}, Mean: {statistics.mean(values):.2f}")

def benchmark():
    entries = load_benchmark_entries()
    if not entries:
        print(f"{Colors.FAIL}[Benchmark] ERROR: No benchmark data found{Colors.RESET}")
        return

    # find entries
    original_values_entry = next((e for e in entries if e.get("client_values") is not None), None)
    aggregated_entry = next((e for e in entries if e.get("aggregated_result") is not None), None)

    if not original_values_entry or not aggregated_entry:
        print(f"{Colors.FAIL}[Benchmark] ERROR: Missing client values or aggregated result{Colors.RESET}")
        return

    client_values = original_values_entry["client_values"]
    masked_values = aggregated_entry.get("masked_values")
    aggregated_result = aggregated_entry.get("aggregated_result")
    n_clients = original_values_entry["n_clients"]

    print_section("Secure Aggregation Benchmark Report")
    print(f"{Colors.OKBLUE}Number of clients expected: {n_clients}{Colors.RESET}")
    print(f"{Colors.OKBLUE}Number of client values loaded: {len(client_values)}{Colors.RESET}")
    if len(client_values) != n_clients:
        print(f"{Colors.WARNING}[WARNING] Client count mismatch!{Colors.RESET}")

    # aggregation validation
    expected_agg = sa.aggregate_masked(client_values)
    print_section("Aggregation Validation")
    print(f"Expected aggregation (from original values): {expected_agg}")
    print(f"Aggregator reported aggregation         : {aggregated_result}")
    if expected_agg == aggregated_result:
        print(f"{Colors.OKGREEN}Aggregation result matches expected value{Colors.RESET}")
    else:
        print(f"{Colors.FAIL}Aggregation mismatch!{Colors.RESET}")

    # original values
    print_section("Original Client Values Stats")
    print_value_stats(client_values)

    # masked values stats
    if masked_values:
        print_section("Masked Values Stats")
        print_value_stats(masked_values)

        # to check mask bounds
        M = 2**61 - 1
        out_of_bounds = []
        if isinstance(masked_values[0], list):
            for idx, vec in enumerate(masked_values):
                if any(v < 0 or v >= M for v in vec):
                    out_of_bounds.append(idx)
        else:
            for idx, v in enumerate(masked_values):
                if v < 0 or v >= M:
                    out_of_bounds.append(idx)

        if out_of_bounds:
            print(f"{Colors.WARNING}[WARNING] Masked values out of bounds at indices: {out_of_bounds}{Colors.RESET}")

    print_section("Consistency Check")
    consistency = expected_agg == aggregated_result
    print(f"Overall consistency: {Colors.OKGREEN if consistency else Colors.FAIL}{consistency}{Colors.RESET}")
    print(f"\n{Colors.HEADER}Benchmark analysis complete{Colors.RESET}")

if __name__ == "__main__":
    benchmark()
