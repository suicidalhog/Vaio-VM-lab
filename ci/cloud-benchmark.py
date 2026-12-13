#!/usr/bin/env python3
"""Cloud gaming observations, NOT local GPU benchmarking. Standard library only."""
import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

KEYS = ("game", "provider", "plan", "region", "client", "connection", "scenario",
        "stream_resolution", "target_stream_fps")
METRICS = ("stream_fps", "network_rtt_ms", "packet_loss_pct", "bitrate_mbps",
           "server_game_fps", "decode_ms")
FIELDS = ("session_id",) + KEYS + ("elapsed_s",) + METRICS

def analyze(rows):
    sessions = {}
    for i, row in enumerate(rows, 2):
        sid = row["session_id"].strip()
        group = tuple(row[k].strip() for k in KEYS)
        if not sid or not all(group):
            raise ValueError(f"row {i}: missing session or comparison fields")
        t = float(row["elapsed_s"])
        if not math.isfinite(t) or t < 0:
            raise ValueError(f"row {i}: invalid elapsed_s")
        session = sessions.setdefault(sid, {"group": group, "samples": {}})
        if session["group"] != group or t in session["samples"]:
            raise ValueError(f"row {i}: inconsistent session or duplicate timestamp")
        sample = {}
        for k in METRICS:
            raw = row.get(k, "").strip()
            if not raw:
                continue
            v = float(raw)
            if not math.isfinite(v) or v < 0 or (k == "packet_loss_pct" and v > 100):
                raise ValueError(f"row {i}: invalid {k}")
            sample[k] = v
        if not sample:
            raise ValueError(f"row {i}: no measured metric")
        session["samples"][t] = sample
    groups = defaultdict(list)
    for sid, s in sessions.items():
        times = sorted(s["samples"])
        span = times[-1] - times[0]
        metrics = {}
        for k in METRICS:
            values = [r[k] for r in s["samples"].values() if k in r]
            if values:
                metrics[k] = {"median": round(statistics.median(values), 3),
                              "samples": len(values)}
        item = {"session_id": sid, "duration_s": span, "samples": len(times),
                "eligible_for_comparison": span >= 120 and len(times) >= 5,
                "metrics": metrics}
        groups[s["group"]].append(item)
    result = []
    for key, items in sorted(groups.items()):
        eligible = [s for s in items if s["eligible_for_comparison"]]
        comparisons = {}
        for k in METRICS:
            values = [s["metrics"][k]["median"] for s in eligible
                      if k in s["metrics"] and s["metrics"][k]["samples"] >= 5]
            if len(values) >= 3:
                comparisons[k] = {"median_of_session_medians": round(statistics.median(values), 3),
                                  "sessions": len(values)}
        result.append({"conditions": dict(zip(KEYS, key)), "sessions": items,
                       "comparable_metrics": comparisons})
    return {"kind": "cloud_stream_observations", "not_local_gpu_benchmark": True,
            "notes": ["Stream FPS is not server game FPS.",
                      "Network RTT is not input-to-photon latency.",
                      "Blank metrics are unavailable, never zero.",
                      "No estimate of local Vega 8 performance."],
            "groups": result}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv", type=Path, nargs="?")
    p.add_argument("--template", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    if a.template:
        with a.template.open("x", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(FIELDS)
        return
    if not a.csv:
        p.error("provide CSV or --template")
    with a.csv.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not set(FIELDS).issubset(reader.fieldnames or []):
            p.error("CSV does not match template")
        result = analyze(reader)
    data = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    if a.output:
        a.output.write_text(data+"\n", encoding="utf-8")
    else:
        print(data)

if __name__ == "__main__":
    main()
