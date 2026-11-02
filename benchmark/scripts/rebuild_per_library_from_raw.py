#!/usr/bin/env python3
"""Rebuild the per-run benchmark tables from raw run records.

Inputs (one directory per synthetic library under --evidence):
    metrics_<tool>_run<N>.json   output of compute_metrics.py
    <tool>_run<N>.time           output of /usr/bin/time -v
    <tool>_run<N>.swap           pswpin/pswpout deltas from /proc/vmstat

Outputs (written to --out):
    run_details.csv     one row per timed run (180 rows)
    per_library.csv     the per-run table used for Table 1 and Table S4
    timing_summary.csv  per-tool runtime and memory summary

Usage:
    python benchmark/scripts/rebuild_per_library_from_raw.py \
        --evidence benchmark/run/r1_r3_r4_raw/evidence/r1_results \
        --manifest benchmark/run/synthetic_manifest.csv \
        --out benchmark/run
"""
import argparse
import csv
import glob
import json
import os
import re
import statistics as st
from collections import defaultdict

TOOLS = ["hostsweep", "hostile_default", "hostile_matched", "kneaddata", "bmtagger"]


def parse_time(path):
    text = open(path).read()

    def grab(pattern, cast=float, default=None):
        m = re.search(pattern, text)
        return cast(m.group(1)) if m else default

    wall = grab(r"Elapsed \(wall clock\) time \(h:mm:ss or m:ss\): (\S+)", str)
    secs = sum(float(x) * 60 ** i for i, x in enumerate(reversed(wall.split(":"))))
    return {
        "wall_clock_s": round(secs, 2),
        "peak_rss_gb": round(grab(r"Maximum resident set size \(kbytes\): (\d+)", int) / 1024 ** 2, 4),
        "time_swaps": grab(r"Swaps: (\d+)", int, 0),
        "major_page_faults": grab(r"Major \(requiring I/O\) page faults: (\d+)", int, 0),
        "user_s": grab(r"User time \(seconds\): ([\d.]+)"),
        "sys_s": grab(r"System time \(seconds\): ([\d.]+)"),
        "cpu_pct": grab(r"Percent of CPU this job got: (\d+)%", int),
        "exit_status": grab(r"Exit status: (\d+)", int, 0),
    }


def parse_swap(path):
    if not os.path.exists(path):
        return {"pswpin_pages": "", "pswpout_pages": ""}
    kv = dict(tok.split("=") for tok in open(path).read().split())
    return {"pswpin_pages": int(kv.get("pswpin_pages", 0)),
            "pswpout_pages": int(kv.get("pswpout_pages", 0))}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()

    manifest = {r["library"]: r for r in csv.DictReader(open(a.manifest))}
    details = []
    for lib in sorted(os.listdir(a.evidence)):
        for mj in sorted(glob.glob(os.path.join(a.evidence, lib, "metrics_*_run*.json"))):
            tool, run = re.match(r".*metrics_(.+)_run(\d+)\.json$", mj).groups()
            m = json.load(open(mj))
            t = parse_time(os.path.join(a.evidence, lib, f"{tool}_run{run}.time"))
            s = parse_swap(os.path.join(a.evidence, lib, f"{tool}_run{run}.swap"))
            details.append({
                "library": lib, "tool": tool, "run": int(run), "threads": a.threads,
                "exit_status": t["exit_status"], "scored": "yes",
                "wall_clock_s": t["wall_clock_s"], "peak_rss_gb": t["peak_rss_gb"],
                "time_swaps": t["time_swaps"], "major_page_faults": t["major_page_faults"],
                **s, "user_s": t["user_s"], "sys_s": t["sys_s"], "cpu_pct": t["cpu_pct"],
                "human_retained": m["false_negatives_human_retained"],
                "microbial_removed": m["false_positives_background_removed"],
                "sensitivity_pct": m["sensitivity"], "fpr_pct": m["false_positive_rate"],
            })
    details.sort(key=lambda r: (r["library"], TOOLS.index(r["tool"]), r["run"]))

    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "run_details.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(details[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(details)

    per_lib_fields = ["library", "category", "condition", "tool", "run", "pairs_m", "host_pct",
                      "sensitivity_pct", "fpr_pct", "runtime_min", "peak_mem_gb"]
    with open(os.path.join(a.out, "per_library.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=per_lib_fields, lineterminator="\n")
        w.writeheader()
        for r in details:
            man = manifest[r["library"]]
            cond = "synthetic_matched" if man["human_source"] == "T2T-CHM13v2.0" else "synthetic_mismatch"
            w.writerow({
                "library": r["library"], "category": "synthetic", "condition": cond,
                "tool": r["tool"], "run": r["run"],
                "pairs_m": f"{int(man['total_pairs']) / 1e6:g}",
                "host_pct": f"{float(man['realised_fraction']) * 100:.1f}",
                "sensitivity_pct": r["sensitivity_pct"], "fpr_pct": r["fpr_pct"],
                "runtime_min": round(r["wall_clock_s"] / 60, 4), "peak_mem_gb": r["peak_rss_gb"],
            })

    summary = []
    for tool in TOOLS:
        rows = [r for r in details if r["tool"] == tool]
        by_lib = defaultdict(list)
        for r in rows:
            by_lib[r["library"]].append(r["wall_clock_s"] / 60)
        mins = [r["wall_clock_s"] / 60 for r in rows]
        lib_means = [st.mean(v) for v in by_lib.values()]
        summary.append({
            "tool": tool, "n_runs": len(rows), "n_libraries": len(by_lib),
            "wall_min_mean": round(st.mean(lib_means), 4),
            "wall_min_sd_between_libraries": round(st.stdev(lib_means), 4),
            "wall_min_sd_within_library_mean": round(st.mean(st.stdev(v) for v in by_lib.values()), 4),
            "wall_min_min": round(min(mins), 4), "wall_min_max": round(max(mins), 4),
            "peak_rss_gb_mean": round(st.mean(r["peak_rss_gb"] for r in rows), 4),
            "peak_rss_gb_max": round(max(r["peak_rss_gb"] for r in rows), 4),
            "runs_with_swap_activity": sum(1 for r in rows if (r["pswpin_pages"] or 0) + (r["pswpout_pages"] or 0) > 0),
        })
    with open(os.path.join(a.out, "timing_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(summary)

    print(f"{len(details)} runs -> {a.out}/run_details.csv, per_library.csv, timing_summary.csv")


if __name__ == "__main__":
    main()
