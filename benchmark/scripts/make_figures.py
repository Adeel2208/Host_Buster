#!/usr/bin/env python3
"""Draw the manuscript and supplementary figures from the committed tables.

    python benchmark/scripts/make_figures.py --run benchmark/run --out benchmark/run/figures

Figure 1   workflow diagram (step numbering follows hostsweep/pipeline.py)
Figure 2   per-library accuracy and cost (per_library.csv)
Figure S1  Step 8 threshold sweep (threshold_sweep.csv)
Figure S2  downstream comparison (downstream.csv, kraken2_human_standard.csv)
"""
import argparse
import csv
import os
import statistics as st
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

TOOLS = ["hostsweep", "hostile_default", "hostile_matched", "kneaddata", "bmtagger"]
LABEL = {"hostsweep": "HostSweep", "hostile_default": "Hostile (default)",
         "hostile_matched": "Hostile (matched)", "kneaddata": "KneadData", "bmtagger": "BMTagger",
         "hostile": "Hostile"}
SHORT = {"hostsweep": "HS", "hostile_default": "H-d", "hostile_matched": "H-m",
         "kneaddata": "KD", "bmtagger": "BMT"}
COLOR = {"hostsweep": "#1f6fb2", "hostile_default": "#d9822b", "hostile_matched": "#e8b04a",
         "kneaddata": "#5b9e4d", "bmtagger": "#8e63ad", "hostile": "#d9822b"}
MISMATCH = [("SYN-IND-01", "CHS", "1%", 20000), ("SYN-NEU-02", "PUR", "10%", 200000),
            ("SYN-NEU-03", "YRI", "20%", 400000)]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False})


def read(path):
    return list(csv.DictReader(open(path)))


# ---------------------------------------------------------------- Figure 1
def figure1(out):
    fig, ax = plt.subplots(figsize=(11, 6.1))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 6.1)
    ax.axis("off")
    w, h = 1.95, 1.0

    def box(x, y, text, face="white", bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=face, ec="#333333", lw=1.6))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=9,
                fontweight="bold" if bold else "normal", linespacing=1.35)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.8, mutation_scale=12))

    xs = [0.1, 2.3, 4.5, 6.7, 8.9]
    y1, y2, y3 = 4.35, 2.55, 0.85
    ax.text(3.0, 5.72, "Pass 1: fast, paired-end", color="#1f6fb2", style="italic", fontsize=11)
    box(xs[0], y1, "Paired-end FASTQ\n(R1, R2)", face="#f2f2f2")
    box(xs[1], y1, "1  fastp\nadapters, quality,\ncomplexity, length")
    box(xs[2], y1, "2  minimap2 -ax sr\nvs T2T-CHM13v2.0;\nkeep unmapped pairs")
    box(xs[3], y1, "OUTPUT 1\nassembly-grade\npaired-end", face="#d6e7f5", bold=True)
    for i in range(3):
        arrow(xs[i] + w + 0.02, y1 + h / 2, xs[i + 1] - 0.02, y1 + h / 2)

    ax.text(2.3, 3.82, "Pass 2: sensitive, single-end; applied to Pass 1 survivors only",
            color="#2e7d32", style="italic", fontsize=11)
    box(xs[4], y2, "3  Concatenate\nR1 + R2 to\nsingle-end")
    box(xs[3], y2, "4  BBDuk\ncomplexity\n(H ≥ 0.70)")
    box(xs[2], y2, "5  BBDuk\nlength\n(L ≥ 50 bp)")
    box(xs[1], y2, "6  Bowtie2\n--very-sensitive-local\n(single-end)")
    box(xs[0], y2, "7  BBDuk entropy\nnormalisation\n(H ≥ 0.70)")
    ax.annotate("", xy=(xs[4] + w / 2, y2 + h + 0.02), xytext=(xs[3] + w + 0.02, y1 + h / 2),
                arrowprops=dict(arrowstyle="-|>", color="#555555", lw=1.8, mutation_scale=12,
                                connectionstyle="angle,angleA=0,angleB=90"))
    for a, b in [(4, 3), (3, 2), (2, 1), (1, 0)]:
        arrow(xs[a] - 0.02, y2 + h / 2, xs[b] + w + 0.02, y2 + h / 2)

    box(xs[0], y3, "OUTPUT 2\nprofiling-grade\nsingle-end", face="#dcefd8", bold=True)
    box(xs[1], y3, "8  BBDuk filter\n(H ≥ 0.85, L ≥ 90 bp;\nempirical parameters)")
    box(xs[2], y3, "OUTPUT 3\nhigh-stringency\nsingle-end", face="#e7dcf0", bold=True)
    arrow(xs[0] + w / 2, y2 - 0.02, xs[0] + w / 2, y3 + h + 0.02)
    arrow(xs[0] + w + 0.02, y3 + h / 2, xs[1] - 0.02, y3 + h / 2)
    arrow(xs[1] + w + 0.02, y3 + h / 2, xs[2] - 0.02, y3 + h / 2)
    ax.text(0.1, 0.28, "Outputs 2 and 3 reduce detectable human sequence; they do not certify its absence.",
            color="#444444", fontsize=10.5)
    fig.savefig(os.path.join(out, "figure1_workflow.png"), dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Figure 2
def figure2(run, out):
    rows = read(os.path.join(run, "per_library.csv"))
    det = read(os.path.join(run, "r1_r3_r4_raw", "csv", "r1", "run_details.csv"))
    lib = defaultdict(lambda: defaultdict(list))
    for r in rows:
        for k in ("fpr_pct", "runtime_min", "peak_mem_gb"):
            lib[(r["tool"], r["library"])][k].append(float(r[k]))
    retained = {(r["tool"], r["library"]): int(r["human_retained"]) for r in det if r["run"] == "1"}
    libs = sorted({r["library"] for r in rows})

    fig, axes = plt.subplots(1, 3, figsize=(10, 4.4), gridspec_kw={"width_ratios": [1.15, 1, 1.05]})
    ax = axes[0]
    bw = 0.16
    for i, t in enumerate(TOOLS):
        vals = [retained[(t, l)] / n * 1e5 for l, _, _, n in MISMATCH]
        ax.bar([j + (i - 2) * bw for j in range(3)], vals, bw, color=COLOR[t], label=LABEL[t])
    ax.set_xticks(range(3))
    ax.set_xticklabels([f"{l}\n{p}\n{f}" for l, p, f, _ in MISMATCH], fontsize=8)
    ax.set_ylabel("Human pairs retained\nper 100,000")
    ax.set_title("A   Missed host reads", loc="left", fontsize=10)

    ax = axes[1]
    floor = 3e-5
    for i, t in enumerate(TOOLS):
        v = [st.mean(lib[(t, l)]["fpr_pct"]) for l in libs]
        jit = [i + (k - 5.5) * 0.025 for k in range(len(v))]
        ax.scatter(jit, [max(x, floor) for x in v], s=14, color=COLOR[t], zorder=3)
        m = st.mean(v)
        if m > 0:
            ax.hlines(m, i - 0.22, i + 0.22, color="black", lw=1.2, zorder=4)
    ax.set_yscale("log")
    ax.set_ylim(floor * 0.8, 1)
    ax.set_yticks([floor, 1e-4, 1e-3, 1e-2, 1e-1, 1])
    ax.set_yticklabels(["0", "$10^{-4}$", "$10^{-3}$", "$10^{-2}$", "$10^{-1}$", "$10^{0}$"])
    ax.minorticks_off()
    ax.set_xticks(range(5))
    ax.set_xticklabels([SHORT[t] for t in TOOLS], fontsize=8)
    ax.set_ylabel("Microbial pairs removed (%)\n(zero plotted on axis floor)")
    ax.set_title("B   Over-removal", loc="left", fontsize=10)

    ax = axes[2]
    for t in TOOLS:
        ax.scatter([st.mean(lib[(t, l)]["runtime_min"]) for l in libs],
                   [st.mean(lib[(t, l)]["peak_mem_gb"]) for l in libs], s=16, color=COLOR[t], alpha=0.9)
    ax.set_xscale("log")
    ax.set_xlim(0.3, 8)
    ax.set_xticks([0.4, 1, 2, 5])
    ax.set_xticklabels(["0.4", "1", "2", "5"])
    ax.set_ylim(0, 13)
    ax.set_xlabel("Minutes per 2 M pairs")
    ax.set_ylabel("Peak memory (GB)")
    ax.set_title("C   Cost (8 threads)", loc="left", fontsize=10)

    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=5, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(os.path.join(out, "figure2_benchmark.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------- Figure S1
def figure_s1(run, out):
    rows = read(os.path.join(run, "threshold_sweep.csv"))
    names = {"SYN-CHM13-01": "SYN-CHM13-01 (0.1% human)", "SYN-CHM13-04": "SYN-CHM13-04 (5%)",
             "SYN-CHM13-07": "SYN-CHM13-07 (40%)"}
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    for libname, c in zip(names, ["#1f6fb2", "#5b9e4d", "#8e63ad"]):
        g = defaultdict(list)
        for r in rows:
            if r["library"] == libname:
                g[float(r["entropy"])].append(float(r["microbial_fpr_pct"]))
        xs = sorted(g)
        ax.plot(xs, [st.mean(g[x]) for x in xs], marker="o", color=c, label=names[libname])
    ax.axvline(0.85, color="grey", ls="--", lw=1)
    ax.text(0.853, 0.012, "default", color="grey", fontsize=8)
    ax.set_yscale("log")
    ax.set_yticks([0.01, 0.02, 0.05, 0.1, 0.2])
    ax.set_yticklabels(["0.01", "0.02", "0.05", "0.1", "0.2"])
    ax.minorticks_off()
    ax.set_xticks([0.75, 0.80, 0.85, 0.90, 0.95])
    ax.set_xlabel("Step 8 entropy threshold H")
    ax.set_ylabel("Microbial reads removed (%)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "figureS1_threshold_sweep.png"), dpi=300)
    plt.close(fig)


# ---------------------------------------------------------------- Figure S2
def figure_s2(run, out):
    ds = read(os.path.join(run, "downstream.csv"))
    k2 = read(os.path.join(run, "kraken2_human_standard.csv"))
    libs = ["SYN-CHM13-01", "SYN-CHM13-05", "SYN-NEU-03", "SRR40486826", "ERR15898346", "SRR31641567"]
    names = ["CHM13-01", "CHM13-05", "NEU-03", "Gut", "Resp.", "Blood"]
    methods = ["hostsweep", "hostile", "kneaddata"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 3.6))
    ax = axes[0]
    bw = 0.26
    for i, m in enumerate(methods):
        v = [next(int(r["reads_human"]) for r in k2 if r["library"] == l and r["method"] == m) for l in libs]
        ax.bar([j + (i - 1) * bw for j in range(6)], [max(x, 0.5) for x in v], bw,
               color=COLOR[m], label=LABEL[m])
    ax.set_yscale("log")
    ax.set_ylim(0.4, 1e5)
    ax.set_xticks(range(6))
    ax.set_xticklabels(names, fontsize=8)
    ax.set_ylabel("Reads classified as Homo sapiens\n(Kraken2 Standard; 0 on axis floor)")
    ax.set_title("A   Residual human reads", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    ax = axes[1]
    syn = libs[:3]
    for i, m in enumerate(methods):
        v = []
        for l in syn:
            r = next(r for r in ds if r["library"] == l and r["method"] == m)
            v.append(float(r["misassemblies"]) / float(r["assembled_mb_ge_1kb"]))
        ax.bar([j + (i - 1) * bw for j in range(3)], v, bw, color=COLOR[m], label=LABEL[m])
    ax.set_xticks(range(3))
    ax.set_xticklabels(names[:3], fontsize=8)
    ax.set_ylabel("Misassemblies per assembled Mb\n(contigs ≥ 1 kb)")
    ax.set_title("B   MEGAHIT misassemblies (synthetic)", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "figureS2_downstream.png"), dpi=300)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="benchmark/run")
    ap.add_argument("--out", default="benchmark/run/figures")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    figure1(a.out)
    figure2(a.run, a.out)
    figure_s1(a.run, a.out)
    figure_s2(a.run, a.out)
    print("figures written to", a.out)


if __name__ == "__main__":
    main()
