# HostSweep benchmark & reproducibility

Everything needed to regenerate the HostSweep benchmark:
the synthetic controlled-truth libraries, the real-library panel, the
comparator commands, and the scoring code.

Large inputs and outputs are not tracked by git — the repository `.gitignore`
excludes `data/` and `results/` at any depth, along with FASTQ, BAM/SAM and
index files. Everything is regenerated from the scripts here.

---

## Layout

```
benchmark/
├── README.md                ← this file
├── accessions.csv           ← real-library panel (SRA run accessions)
├── genomes.tsv              ← background community
├── synthetic/README.md      ← ART simulation protocol, seeds, abundances
├── scripts/                 ← simulation, download, run, scoring, table and figure scripts
│   ├── 02_build_synthetic.sh            ← simulate and mix the 12 synthetic libraries
│   ├── mix_spikein.py                   ← build one controlled-truth library
│   ├── run_hostsweep.sh                 ← run HostSweep, record runtime and peak RSS
│   ├── run_comparators.sh               ← Hostile / KneadData / BMTagger
│   ├── compute_metrics.py               ← sensitivity and microbial removal from truth labels
│   ├── run_e9.sh                        ← MEGAHIT, MetaQUAST and Kraken2 downstream arm
│   ├── rebuild_per_library_from_raw.py  ← per-run tables from raw run records
│   └── make_figures.py                  ← Figures 1, 2, S1, S2
└── run/                     ← results (RESULTS.md), raw run records, figures
```

---

## Prerequisites

```bash
conda env create -f ../environment.yml
conda activate hostsweep
pip install -e ..
hostsweep --build            # T2T-CHM13v2.0, ~3 GB download + 20-40 min index build
```

Additional tools used only by the benchmark:

```bash
conda install -c bioconda sra-tools pigz art          # download + simulation
conda create -n hostile   -c bioconda hostile         # comparators live in
conda create -n kneaddata -c bioconda kneaddata       # separate environments to
conda create -n bmtagger  -c bioconda bmtagger        # avoid dependency clashes
```

---

## How truth labels work

`mix_spikein.py` rewrites every read name with an origin prefix — `HSh_` for
human, `HSb_` for microbial background — before writing the mixed library.
Every tool in the comparison preserves the read name up to the first
whitespace, so `compute_metrics.py` can recover the origin of any surviving
read without a side-car mapping. A `_labels.tsv.gz` and a `_manifest.json` are
written alongside each library for auditing.

Because the label travels in the read name, the same scoring code applies
unchanged to HostSweep's three tiers and to every comparator.

---

## Track 1 — Synthetic controlled-truth libraries

Full simulation protocol, seeds and abundance tables: [`synthetic/README.md`](synthetic/README.md).

```bash
# 1. Simulate human reads from T2T-CHM13v2.0 and a microbial background
#    (exact ART commands and seeds: synthetic/README.md)

# 2. Mix at a known human fraction
python scripts/mix_spikein.py \
    --background-r1 data/synthetic/background_R1.fastq.gz \
    --background-r2 data/synthetic/background_R2.fastq.gz \
    --human-r1      data/synthetic/human_R1.fastq.gz \
    --human-r2      data/synthetic/human_R2.fastq.gz \
    --fraction 0.05 --total-pairs 2000000 --seed 45 \
    --out-prefix data/synthetic/spike_05pct

# 3. Run HostSweep
hostsweep -1 data/synthetic/spike_05pct_R1.fastq.gz \
          -2 data/synthetic/spike_05pct_R2.fastq.gz \
          -n spike_05pct -o results/spike_05pct -t 8

# 4. Score each tier
for tier in ASSEMBLY_R1 PROFILING STRINGENT; do
    python scripts/compute_metrics.py \
        --truth-r1 data/synthetic/spike_05pct_R1.fastq.gz \
        --cleaned  results/spike_05pct/cleaned/spike_05pct_${tier}.fastq.gz \
        --tool hostsweep --tier "$tier" \
        --out results/spike_05pct/metrics_${tier}.json
done
```

For the assembly tier, pass both mates:

```bash
python scripts/compute_metrics.py \
    --truth-r1 data/synthetic/spike_05pct_R1.fastq.gz \
    --cleaned  results/spike_05pct/cleaned/spike_05pct_ASSEMBLY_R1.fastq.gz \
               results/spike_05pct/cleaned/spike_05pct_ASSEMBLY_R2.fastq.gz \
    --tool hostsweep --tier assembly
```

### Metric definitions

Host removal is the positive class:

| Term | Meaning |
|------|---------|
| TP | human read absent from the cleaned output (correctly removed) |
| FN | human read present in the cleaned output (missed contamination) |
| TN | background read present in the cleaned output (correctly kept) |
| FP | background read absent from the cleaned output (over-filtering) |

- **Sensitivity** = TP / (TP + FN)
- **False positive rate** = FP / (FP + TN)
- **Background retention** = TN / (TN + FP)

---

## Track 2 — Real SRA libraries

Real libraries have no ground truth, so they are used for runtime, peak memory
and retention — not for sensitivity.

```bash
bash scripts/download_sra.sh accessions.csv data/real
THREADS=8 bash scripts/run_hostsweep.sh data/real results/real standard
```

`run_hostsweep.sh` writes `results/real/timing.tsv` with wall-clock seconds and
peak RSS per sample (peak RSS requires GNU `time`; on macOS install `gtime`
via `brew install gnu-time`).


---

## Track 3 — Comparators

```bash
export T2T_FASTA=$CONDA_PREFIX/share/hostsweep/databases/standard/human_T2T.fasta
export BT2_INDEX=$CONDA_PREFIX/share/hostsweep/databases/standard/human_bt2
export MM2_INDEX=$CONDA_PREFIX/share/hostsweep/databases/standard/human.mmi

bash scripts/run_comparators.sh data/synthetic results/comparators hostile_default hostile_matched kneaddata bmtagger
```

KneadData, BMTagger and Hostile (matched configuration) use the same
T2T-CHM13v2.0 reference as HostSweep; Hostile (default configuration) uses its
own index. Index-construction commands for BMTagger are documented inline in
`run_comparators.sh`.

Score them with the same script:

```bash
python scripts/compute_metrics.py \
    --truth-r1 data/synthetic/spike_05pct_R1.fastq.gz \
    --cleaned results/comparators/hostile/spike_05pct/*.clean_1.fastq.gz \
    --tool hostile --tier single
```

---

## Rebuilding the reported tables and figures

```bash
python scripts/rebuild_per_library_from_raw.py \
    --evidence run/r1_r3_r4_raw/evidence/r1_results \
    --manifest run/synthetic_manifest.csv --out run
python scripts/make_figures.py --run run --out run/figures
```

The first command parses the 180 raw run records (metrics JSON and
`/usr/bin/time -v` output) into `per_library.csv`, `run_details.csv` and
`timing_summary.csv`; the second draws the manuscript and supplementary
figures. Results are summarised in `run/RESULTS.md`.

---

## Scope note

These benchmarks measure how much detectable human sequence a workflow removes
under stated conditions. They do not establish that any output is free of human
material, and no tier should be treated as certifying absence of human sequence.
