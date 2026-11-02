# Departures from the planned benchmark protocol

Each entry states what was planned, what was done and how it affects interpretation.

## Affecting reported values

| ID | Planned | Done | Effect |
|---|---|---|---|
| D1 | Background simulated at 50× | 200× | 50× gives ~730,000 pairs, fewer than the 1,998,000 needed for the 0.1% library. Measured pool: 2,921,080 pairs. Composition and abundances unchanged. |
| D2 | Human reads simulated at `-f 5` | `-f 0.2` | Yields ~2.07 M pairs, 2.5× the largest draw (800,000). Truth labels unaffected. |
| D3 | 25 full pipeline runs per sweep library | Steps 0–7 once, Step 8 re-run 25 times on cached Output 2 | Step 8 is the only step reading H and L. Checked read-for-read against a full run on SYN-CHM13-01 and SYN-CHM13-04; not checked on SYN-CHM13-07. |
| D4 | metaSPAdes for downstream assembly | MEGAHIT 1.2.9 | metaSPAdes needed more memory than available. Absolute contiguity is not comparable with metaSPAdes values; between-method comparisons use one assembler and identical settings. |
| D5 | Kraken2 Standard database | Standard (86 GB, build 20250402) for reported values; Standard-8 also run | Standard-8 detects fewer human reads and is kept only as a lower bound (`kraken2_human.csv`). |
| D6 | CheckM2 on all assemblies | CheckM2 on the 11 metaSPAdes assemblies that completed | A co-assembly scored as one genome; contamination exceeds 100% on diverse libraries. Not used to rank methods. |
| D7 | SRA terms "human urogenital metagenome", "human respiratory tract metagenome" | Nearest terms that return qualifying runs (vaginal, urinary tract, lung, nasopharyngeal, sputum) | Category labels follow the SRA organism names in `accessions_verified.csv`. |
| D17 | Runtime and memory from the first host | Not used | The first host had an 11 GB ceiling and swapped. All reported runtime and memory comes from the single-session run (R1) with no swap activity. |
| D22 | Common preprocessing for all tools | Each tool run as normally invoked | Microbial removal includes each tool's own trimming (HostSweep: fastp; KneadData: Trimmomatic; Hostile, BMTagger: none). HostSweep scored on single-end Output 2, comparators on paired output. |

## Inputs and provenance

| ID | Change | Reason |
|---|---|---|
| D8 | Three background accessions corrected to the specified organisms: *L. acidophilus* NCFM → GCF_000011985.1; *B. thetaiotaomicron* VPI-5482 → GCF_000011065.1; *B. longum* NCC2705 → GCF_000007525.1 | The accessions first listed resolved to other organisms. |
| D9 | Mismatch donor HG00514 replaced by HG00438 | HG00514 has no HPRC Year 1 assembly. All three donors are HPRC Year 1 `f1_assembly_v2` primary-maternal haplotypes, hifiasm v0.14. |
| D10 | Real-library panel rebuilt from SRA queries (30 runs, 28 BioProjects) | Earlier accessions failed verification against SRA run metadata; none was retained. |
| D16 | Reference independence of donor assemblies established from provenance (de novo hifiasm, contig/scaffold level; HG00621 excluded) | A soft-masking test cannot separate CHM13-derived from de novo sequence: T2T-CHM13v2.0 itself is 40.3% lowercase. |

## Environment and tools

| ID | Change |
|---|---|
| D11 | Conda environment created with `--override-channels -c conda-forge -c bioconda`; exact resolution in `record/conda_explicit.txt`. |
| D12 | `multiqc` not installed (not used for any result). |
| D14 | Hostile 2.0.2 run in two configurations: default index, and `--aligner bowtie2 --index` with the T2T-CHM13v2.0 index used by HostSweep. |
| D19 | KneadData run with `_JAVA_OPTIONS=-Xmx8g`; the bioconda Trimmomatic wrapper otherwise caps the heap at 1 GB and fails. |
| D20 | DeconSeq not benchmarked (not installable from bioconda). BMTagger package version not recorded. |

## Data-integrity events

| ID | Event | Handling |
|---|---|---|
| I1 | Two concurrent writers corrupted one synthetic library during construction | Files deleted unread; library rebuilt; `02_build_synthetic.sh` now takes an exclusive lock. |
| I2 | MetaQUAST without `-r` downloaded a different reference set for each method on real libraries | Genome fraction and misassemblies blanked for real libraries; `run_e9.sh` uses `--max-ref-number 0`. |
| I3 | Kraken2 `reads_total` parsed from the wrong report line | Recomputed from the reports; `reads_human` was unaffected. Original kept as `kraken2_human_uncorrected_I3.csv`. |
| I4 | metaSPAdes `spades-hammer` crashed or hung on 7 of 18 pairs | Up to three attempts per pair; failures recorded, not estimated. The metaSPAdes arm is exploratory. |
| I5 | The HostSweep rows of the derived per-run tables (`per_library.csv`, `run_details.csv`, `timing_summary.csv`) did not match the raw R1 run records | All 180 rows are now regenerated from the raw records by `scripts/rebuild_per_library_from_raw.py`. The regenerated HostSweep accuracy matches the independent ablation run (`ablation.csv`, dual-pass) on 12 of 12 libraries. |
