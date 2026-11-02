# HostSweep benchmark results

Results of the benchmark reported in the HostSweep Application Note. Every value below is computed from files in this directory; the per-run tables are regenerated from the raw run records by `../scripts/rebuild_per_library_from_raw.py`, and the figures by `../scripts/make_figures.py`. Departures from the planned protocol are listed in `DEVIATIONS.md`.

## 1. Design

- **Synthetic libraries (12).** 2,000,000 read pairs each, ten-genome bacterial background (`genomes_verified.tsv`) simulated with ART 2.5.8 (`HS25`, 150 bp paired-end, fragment 200 ± 10 bp, 200× total coverage) and mixed with ART-simulated human reads by `mix_spikein.py` (seeds 42–53). Read names carry the origin label. Nine libraries use human reads from T2T-CHM13v2.0 (*matched reference*); three use reads from HPRC Year 1 assemblies HG00438, HG00733 and NA19240 (*reference mismatch*). Realised fractions are in `synthetic_manifest.csv`.
- **Real libraries (30).** Illumina, paired, WGS, METAGENOMIC, 1–25 M spots, seven categories; verified against SRA run metadata (`accessions_verified.csv`, `verification_log.txt`). Used for runtime and memory only, because they have no read-level truth.
- **Tools.** HostSweep 1.0.0 (scored on Output 2, single-end), Hostile 2.0.2 in its default configuration and with the T2T-CHM13v2.0 Bowtie2 index used by HostSweep (*matched*), KneadData 0.12.4 and BMTagger (scored on paired output). Three runs per tool and library, 8 threads, `/usr/bin/time -v`, one machine (AMD EPYC 9554, 125 GiB RAM), no swap activity in 180 of 180 runs.
- **Metrics.** Sensitivity = human pairs absent from the output / human pairs in the input. Microbial removal = microbial pairs absent from the output / microbial pairs in the input; it includes each tool's own trimming (HostSweep: fastp; KneadData: Trimmomatic; Hostile and BMTagger: none).

Accuracy was identical across the three runs of every tool and library, so the variability reported below is between libraries.

## 2. Accuracy and cost (Table 1 of the manuscript)

Mean ± SD across libraries (n = 9 matched, n = 3 mismatch, n = 12 for the other columns); each library value is the mean of three runs. Source: `per_library.csv`.

| Tool | Sensitivity, matched (%) | Sensitivity, mismatch (%) | Microbial removed (%) | Min per 2 M pairs | Peak memory (GB) |
|---|---|---|---|---|---|
| HostSweep | 100.0000 ± 0.0000 | 99.970 ± 0.009 | 0.0143 ± 0.0005 | 5.68 ± 0.43 | 11.4 |
| Hostile 2.0.2 (default) | 99.9998 ± 0.0003 | 99.867 ± 0.047 | 0.0000 ± 0.0000 | 0.43 ± 0.04 | 3.5 |
| Hostile 2.0.2 (matched ref.) | 99.9998 ± 0.0003 | 99.865 ± 0.050 | 0.0000 ± 0.0000 | 0.42 ± 0.03 | 3.5 |
| KneadData 0.12.4 | 100.0000 ± 0.0000 | 99.969 ± 0.012 | 0.4258 ± 0.0029 | 1.39 ± 0.53 | 5.0 |
| BMTagger | 99.9999 ± 0.0002 | 99.946 ± 0.018 | 0.0002 ± 0.0001 | 5.93 ± 0.40 | 8.0 |

Human pairs retained in the reference-mismatch libraries:

| Library | Donor (population) | Human pairs | HostSweep | Hostile 2.0.2 (default) | Hostile 2.0.2 (matched ref.) | KneadData 0.12.4 | BMTagger |
|---|---|---|---|---|---|---|---|
| SYN-IND-01 | HG00438 (Han Chinese South) | 20,000 | 8 | 37 | 38 | 9 | 15 |
| SYN-NEU-02 | HG00733 (Puerto Rican) | 200,000 | 47 | 184 | 185 | 44 | 85 |
| SYN-NEU-03 | NA19240 (Yoruban) | 400,000 | 109 | 494 | 495 | 102 | 183 |

Per-library values for every tool are in Supplementary Table S4 and `per_library.csv`; Figure 2 is drawn from the same file.

## 3. Dual-pass ablation (Supplementary Table S9)

Three configurations ending at the profiling tier; one run per configuration and library (`ablation.csv`). Runtimes in this file were recorded on a memory-constrained host and are not reported.

| Configuration | Sensitivity, matched (%) | Sensitivity, mismatch (%) | Microbial removed, matched (%) |
|---|---|---|---|
| minimap2 only | 99.9063 | 99.8866 | 0.0123 |
| Bowtie2 only | 99.9999 | 99.9662 | 0.0056 |
| minimap2 + Bowtie2 (HostSweep) | 100.0000 | 99.9698 | 0.0142 |

## 4. Step 8 threshold sweep (Supplementary Table S5, Figure S1)

Entropy H 0.75–0.95 × minimum length L 70–110 bp on SYN-CHM13-01, -04 and -07 (75 cells, `threshold_sweep.csv`). Steps 0–7 were run once per library and Step 8 re-run on the cached Output 2; the shortcut was checked read-for-read against full runs on SYN-CHM13-01 and SYN-CHM13-04 (`equivalence_check.txt`). Host sensitivity was 100% and residual human reads 0 in all 75 cells. Minimum length had no measurable effect over 70–110 bp.

| H | Microbial removed, mean over L and libraries (%) |
|---|---|
| 0.75 | 0.0144 |
| 0.80 | 0.0152 |
| 0.85 | 0.0195 |
| 0.90 | 0.0383 |
| 0.95 | 0.2571 |

Raising H from 0.85 to 0.95 increases microbial removal 13.2-fold.

## 5. Real libraries: runtime and memory (Supplementary Table S8)

HostSweep only, one run per library, 8 threads, on a different machine from Section 2, so values are not comparable with Table 1 (`e4_per_library.csv`).

| Category | n | Runtime, mean (range), min | Peak memory, mean (range), GB |
|---|---|---|---|
| blood | 4 | 16.90 (7.83–39.61) | 11.48 (11.38–11.68) |
| environmental | 4 | 18.27 (14.74–23.79) | 11.32 (11.30–11.34) |
| gut | 6 | 16.45 (5.16–24.85) | 11.40 (11.28–11.79) |
| oral | 4 | 13.97 (7.81–20.44) | 11.43 (11.32–11.61) |
| respiratory | 4 | 13.32 (7.08–19.87) | 11.66 (11.33–12.21) |
| skin | 4 | 10.48 (5.05–20.18) | 11.57 (11.42–11.68) |
| urogenital | 4 | 13.75 (12.56–14.59) | 11.35 (11.29–11.40) |
| **all** | 30 | 14.85 (5.05–39.61) | 11.45 (11.28–12.21) |

All 30: 14.8 ± 7.2 min and 11.5 ± 0.2 GB. A linear fit of runtime on input spots gives 1.53 min per million spots + 6.06 min (R² = 0.54, n = 30).

## 6. Downstream assembly and classification (Supplementary Table S6, Figure S2)

Six libraries (SYN-CHM13-01, SYN-CHM13-05, SYN-NEU-03; real gut SRR40486826, respiratory ERR15898346, blood SRR31641567), each cleaned by HostSweep (Output 1, paired-end), Hostile (default) and KneadData (paired output), assembled once with MEGAHIT 1.2.9 and evaluated with MetaQUAST 5.3.0 (ten-genome reference set for synthetic libraries; `--max-ref-number 0` for real libraries). Residual human reads: Kraken2 2.17.1, Standard database build 20250402, `--confidence 0.1 --minimum-hit-groups 3` (`kraken2_human_standard.csv`). A count of zero means none was detected by this method and database.

| Library | Method | N50 | Contigs ≥ 1 kb | Assembled Mb ≥ 1 kb | Misassemblies per Mb | Human reads (Kraken2) |
|---|---|---|---|---|---|---|
| SYN-CHM13-01 | HostSweep | 15,926 | 5,059 | 36.86 | 2.77 | 2 |
| SYN-CHM13-01 | Hostile (default) | 15,951 | 5,048 | 36.86 | 2.69 | 31 |
| SYN-CHM13-01 | KneadData 0.12.4 | 15,076 | 5,275 | 37.04 | 4.67 | 0 |
| SYN-CHM13-05 | HostSweep | 11,992 | 5,969 | 35.81 | 2.76 | 344 |
| SYN-CHM13-05 | Hostile (default) | 12,091 | 5,955 | 35.81 | 2.82 | 22 |
| SYN-CHM13-05 | KneadData 0.12.4 | 10,548 | 6,379 | 36.20 | 6.88 | 0 |
| SYN-NEU-03 | HostSweep | 9,746 | 6,786 | 34.41 | 3.63 | 616 |
| SYN-NEU-03 | Hostile (default) | 9,805 | 6,773 | 34.42 | 3.66 | 966 |
| SYN-NEU-03 | KneadData 0.12.4 | 8,383 | 7,301 | 34.85 | 8.09 | 182 |
| SRR40486826 | HostSweep | 4,491 | 18,148 | 57.62 | – | 109 |
| SRR40486826 | Hostile (default) | 4,405 | 18,389 | 57.59 | – | 36,226 |
| SRR40486826 | KneadData 0.12.4 | 3,848 | 18,705 | 54.54 | – | 23 |
| ERR15898346 | HostSweep | 255,614 | 60 | 6.61 | – | 4 |
| ERR15898346 | Hostile (default) | 255,614 | 62 | 6.61 | – | 7 |
| ERR15898346 | KneadData 0.12.4 | 149,836 | 90 | 6.61 | – | 2 |
| SRR31641567 | HostSweep | 21,425 | 1,571 | 9.76 | – | 1,398 |
| SRR31641567 | Hostile (default) | 20,761 | 1,579 | 9.78 | – | 38,129 |
| SRR31641567 | KneadData 0.12.4 | 13,061 | 1,686 | 9.42 | – | 216 |

Misassemblies are reported for synthetic libraries only. HostSweep Output 1 left fewer Kraken2-classified human reads than Hostile on five of six libraries and more than KneadData on all six. HostSweep and Hostile gave near-identical assemblies; KneadData gave 1.7–2.5 times as many misassemblies per Mb on the synthetic libraries, which cannot be attributed to host removal alone because KneadData also trims with Trimmomatic. Repeat MEGAHIT assemblies and the exploratory metaSPAdes/CheckM2 arm (11 of 18 pairs completed) are in Supplementary Table S7 (`bmtagger_run_raw/csv/downstream.csv`, `checkm2_metaspades.csv`).

## 7. Software versions

HostSweep 1.0.0, Python 3.11.16, fastp 1.3.6, minimap2 2.31-r1302, Bowtie2 2.5.5, samtools 1.24, BBTools 40.02, ART 2.5.8, Hostile 2.0.2, KneadData 0.12.4 (`_JAVA_OPTIONS=-Xmx8g`), BMTagger (bioconda; package version not recorded, word size 18, `-q 1 -X`), MEGAHIT 1.2.9, QUAST/MetaQUAST 5.3.0, Kraken2 2.17.1, sra-tools 3.4.1. Full environment: `record/conda_explicit.txt`.

## 8. Files

| File | Contents |
|---|---|
| `per_library.csv` | Per-run sensitivity, microbial removal, runtime and peak memory; 5 tools × 12 libraries × 3 runs |
| `timing_summary.csv` | Per-tool runtime and memory summary |
| `r1_r3_r4_raw/evidence/r1_results/` | Raw run records: metrics JSON, `/usr/bin/time -v` and swap files for all 180 runs |
| `r1_r3_r4_raw/csv/r1/run_details.csv` | One row per run, parsed from the raw records |
| `synthetic_manifest.csv` | Synthetic libraries: source, realised fraction, seed |
| `genomes_verified.tsv` | Background genomes and abundances |
| `human_sources_provenance.json` | HPRC donor assemblies |
| `accessions_verified.csv` | Real-library panel with SRA metadata |
| `e4_per_library.csv` | Real libraries: HostSweep runtime and memory |
| `ablation.csv` | Dual-pass ablation |
| `threshold_sweep.csv, equivalence_check.txt` | Step 8 sweep and the shortcut check |
| `downstream.csv, kraken2_human_standard.csv` | Downstream assembly and residual human reads |
| `kraken2_human.csv` | Residual human reads with the capped Standard-8 database (lower bound) |
| `checkm2_metaspades.csv` | Exploratory metaSPAdes arm, CheckM2 |
| `figures/` | Figures 1, 2, S1 and S2 |
| `DEVIATIONS.md` | Departures from the planned protocol |
