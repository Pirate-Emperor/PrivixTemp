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
import math
import argparse
import os
import random
from datetime import datetime
from statistics import mean, median, stdev
from collections import defaultdict, Counter
from utils import secure_aggregation as sa

METRICS_FILE = "visualize_metrics.log"
BENCH_FILE = "aggregation_benchmark.log"

def load_json_lines(path):
    items = []
    if not os.path.exists(path):
        print(f"[WARN] {path} not found")
        return items
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                items.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"[WARN] skipping invalid JSON line {i} in {path}: {e}")
    return items

def safe_mean(xs):
    return mean(xs) if xs else None

def bits_of_entropy_from_set_size(q):
    if q is None or q <= 0:
        return 0.0
    return math.log2(q)

metrics = load_json_lines(METRICS_FILE)
bench = load_json_lines(BENCH_FILE)

# extract required structures
events_by_msg = defaultdict(list)
for ev in metrics:
    mid = ev.get("msg_id")
    if not mid:
        continue
    events_by_msg[mid].append(ev)

bench_client_values = None
bench_masked_values = None
bench_agg_result = None
bench_n_clients = None
for ent in bench:
    if ent.get("client_values") is not None:
        bench_client_values = ent.get("client_values")
        bench_n_clients = ent.get("n_clients")
    if ent.get("masked_values") is not None:
        bench_masked_values = ent.get("masked_values")
        bench_agg_result = ent.get("aggregated_result")

# [Metric 1: Correctness check]
correctness = {}
if bench_client_values is not None and bench_agg_result is not None:
    expected = sa.aggregate_masked(bench_client_values)
    correctness["expected"] = expected
    correctness["aggregator_reported"] = bench_agg_result
    correctness["match"] = (expected == bench_agg_result)
else:
    correctness["error"] = "missing client_values or aggregated_result in benchmark log"

# [Metric 2: Anonymity-set sizes]
anonymity_sizes = []
batch_sizes = []
per_node_queue = defaultdict(list)

for mid, evs in events_by_msg.items():
    for ev in evs:
        q = ev.get("queue_len")
        if q is not None:
            per_node_queue[ev.get("node")].append(q)
            anonymity_sizes.append(q)

entropy_bits = [bits_of_entropy_from_set_size(q) for q in anonymity_sizes if q is not None]

anonymity_summary = {
    "observations": len(anonymity_sizes),
    "avg_set_size": safe_mean(anonymity_sizes),
    "median_set_size": median(anonymity_sizes) if anonymity_sizes else None,
    "max_set_size": max(anonymity_sizes) if anonymity_sizes else None,
    "avg_entropy_bits": safe_mean(entropy_bits),
    "median_entropy_bits": median(entropy_bits) if entropy_bits else None,
}

per_node_queue_summary = {}
for node, qlist in per_node_queue.items():
    if qlist:
        per_node_queue_summary[node] = {
            "count": len(qlist),
            "avg": mean(qlist),
            "max": max(qlist),
            "median": median(qlist),
        }

# [Metric 3: Timing correlation (linkability proxy)]
pairs = []
total_n = 0
for mid, evs in events_by_msg.items():
    sent_ts = None
    agg_recv_ts = None
    client_id = None
    for ev in evs:
        if ev.get("event") == "sent":
            sent_ts = ev.get("sent_ts")
            client_id = ev.get("client_id")
            total_n += 1
        if ev.get("node") == "Aggregator" and ev.get("event") == "received":
            agg_recv_ts = ev.get("recv_ts")
    if sent_ts and agg_recv_ts:
        pairs.append((sent_ts, agg_recv_ts, client_id))

timing_corr_summary = {}
if pairs:
    try:
        sent_times = [p[0] for p in pairs]
        agg_times = [p[1] for p in pairs]

        def ranks(xs):
            sr = sorted((v, i) for i, v in enumerate(xs))
            r = [0] * len(xs)
            for rank, (_, idx) in enumerate(sr, 1):
                r[idx] = rank
            return r

        r_sent = ranks(sent_times)
        r_agg = ranks(agg_times)

        n = len(r_sent)
        mean_rs = mean(r_sent)
        mean_ra = mean(r_agg)
        num = sum((rs - mean_rs) * (ra - mean_ra) for rs, ra in zip(r_sent, r_agg))
        den = math.sqrt(sum((rs - mean_rs) ** 2 for rs in r_sent) * sum((ra - mean_ra) ** 2 for ra in r_agg))
        spearman = num / den if den != 0 else 0.0
        timing_corr_summary = {"n_pairs": total_n, "spearman_rank_corr": spearman}
    except Exception as e:
        timing_corr_summary = {"error": str(e)}
else:
    timing_corr_summary = {"note": "no (sent,agg) pairs found in metrics"}

# [Metric 4: Mask low-bits uniformity heuristic (chi-square)]
mask_stats = {}
if bench_masked_values:
    flat_values = []
    for v in bench_masked_values:
        if isinstance(v, list):
            for sub in v:
                if isinstance(sub, (int, float)):
                    flat_values.append(int(sub))
        elif isinstance(v, (int, float)):
            flat_values.append(int(v))

    if not flat_values:
        mask_stats = {"error": "no numeric elements in masked values"}
    else:
        lowbits = [(val & 0xFFFF) for val in flat_values]
        BIN_COUNT = 256
        bin_counts = [0] * BIN_COUNT
        for lb in lowbits:
            b = (lb * BIN_COUNT) // 65536
            bin_counts[b] += 1
        total = len(lowbits)
        expected = total / BIN_COUNT
        chi_sq = sum(((c - expected) ** 2) / expected for c in bin_counts if expected > 0)
        mask_stats = {
            "n_masked": total,
            "bins": BIN_COUNT,
            "chi_square_low16bits": chi_sq,
            "chi_sq_per_bin": chi_sq / BIN_COUNT,
        }

# [Metric 5: Dropout / robustness simulation]
dropout_summary = {}
if bench_client_values and bench_masked_values:
    n = len(bench_client_values)
    assert len(bench_masked_values) == n, "masked/clients length mismatch"
    trials = []
    for k in [1, 2, max(1, n // 10), max(1, n // 2)]:
        matches = 0
        TR = 20 if n > 50 else 100
        for _ in range(TR):
            removed = set(random.sample(range(n), k))
            remain_vals = [v for i, v in enumerate(bench_client_values) if i not in removed]
            expected_remain = sa.aggregate_masked(remain_vals)
            remain_masked = [v for i, v in enumerate(bench_masked_values) if i not in removed]
            agg_from_masked = sa.aggregate_masked(remain_masked)
            matches += 1 if agg_from_masked == expected_remain else 0
        trials.append({"k": k, "trials": TR, "matches": matches, "match_rate": matches / TR})
    dropout_summary = {"n_clients": n, "trial_results": trials}

# [Metric 6: Tor overhead detection]
tor_info = {"detected": False, "summary": None}
init_events = [
    e for e in metrics if e.get("event") == "init" or (e.get("node") and "init" in (e.get("message") or "").lower())
]
if init_events:
    tor_enabled = None
    hidden = None
    for e in init_events:
        if e.get("tor_config"):
            tor_enabled = e["tor_config"].get("use_tor")
            hidden = e["tor_config"].get("hidden_services")
            if not hidden: 
                tor_enabled = False 
            break
    if tor_enabled is not None:
        tor_info = {"detected": bool(tor_enabled), "tor_enabled": tor_enabled, "hidden_services": hidden}

# report format
report = {
    "timestamp": datetime.utcnow().isoformat(),
    "correctness": correctness,
    "anonymity": anonymity_summary,
    "per_node_queue_summary": per_node_queue_summary,
    "timing_correlation": timing_corr_summary,
    "mask_lowbits_test": mask_stats,
    "dropout_simulation": dropout_summary,
    "tor_info": tor_info,
}

def pretty_print_report(r):
    print("\n=== PRIVACY & CRYPTO BENCHMARK REPORT ===\n")
    print("-> Correctness / Aggregation check")
    if "error" in r["correctness"]:
        print("  ERROR:", r["correctness"]["error"])
    else:
        print(f"  Expected aggregate: {r['correctness']['expected']}")
        print(f"  Aggregator reported: {r['correctness']['aggregator_reported']}")
        print(f"  Match: {r['correctness']['match']}")
    print()

    print("-> Anonymity / unlinkability proxies")
    a = r["anonymity"]
    print(f"  Observations (queue_len samples): {a['observations']}")
    print(f"  Avg anonymity set size: {a['avg_set_size']:.2f} (median {a['median_set_size']})")
    print(f"  Avg entropy (bits): {a['avg_entropy_bits']:.2f}")
    print("  Per-node queue summary:")
    for n, s in r["per_node_queue_summary"].items():
        print(f"    {n}: count={s['count']}, avg={s['avg']:.2f}, max={s['max']}, median={s['median']}")
    print()

    print("-> Timing leakage (rank correlation)")
    tc = r["timing_correlation"]
    if tc.get("n_pairs"):
        print(f"  N pairs: {tc['n_pairs']}, Spearman rank corr: {tc['spearman_rank_corr']:.3f}")
        print("  (closer to 1 = strong timing linkability; closer to 0 = low direct timing link)")
    else:
        print("  No timing pairs found or insufficient data.")
    print()

    print("-> Mask randomness heuristic (low bits chi-square)")
    m = r["mask_lowbits_test"]
    if m:
        if "error" in m:
            print(f"  Error: {m['error']}")
        else:
            print(f"  Examined {m['n_masked']} masked values, {m['bins']} bins, chi-square={m['chi_square_low16bits']:.2f}")
            print("  (large chi-square indicates deviation from uniformity in low 16 bits)")
    else:
        print("  No masked values available for test")
    print()

    # print("-> Dropout / robustness simulation")
    # dr = r["dropout_simulation"]
    # if dr and dr.get("trial_results"):
    #     for t in dr["trial_results"]:
    #         print(f"  remove k={t['k']}: match_rate={t['match_rate']:.2%} over {t['trials']} trials")
    # print()

    print("-> Tor info (detected via logs)")
    if r["tor_info"].get("detected"):
        print(f"  Tor enabled: {r['tor_info']}")
    else:
        print("  No Tor configuration detected in logs (or not logged)")
    print("\n=== END REPORT ===\n")

pretty_print_report(report)

# save JSON summary (via arguments)
parser = argparse.ArgumentParser()
parser.add_argument("--save", type=str, default=None, help="Directory to save plots")
args = parser.parse_args()
save_dir = args.save

outname = f"privacy_summary_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
if save_dir:
    os.makedirs(save_dir, exist_ok=True)
    outname = os.path.join(save_dir, outname)

with open(outname, "w", encoding="utf-8") as fo:
    json.dump(report, fo, indent=2)
print(f"[INFO] JSON summary written to {outname}")
