# Figure code

Notebooks that build every figure in the revised manuscript. Several filenames date from before the figures were
renumbered, so the table below maps each final figure to the notebook that produces it rather than relying on names.

Run the processing notebooks first: they read the demultiplexing outputs and write the per-droplet and per-nucleus
tables that the figure notebooks consume. Those tables are also in the Zenodo deposit, so the figure notebooks can be
run on their own.

## Processing

| notebook | what it builds |
|---|---|
| `A01a_build_droplet_tables.ipynb` | per-droplet calls for every simulation, with the cluster-to-donor mapping applied |
| `A01b_compute_accuracies.ipynb` | droplet-type and singleton-donor accuracy per experiment |
| `A01c_covered_snps.ipynb` | SNPs covered per droplet |
| `B01a_process_real_data.ipynb` | per-droplet calls and method agreement in the fibroblast and aorta datasets |
| `C01a_process_sim_varcon.ipynb` | per-nucleus variant consistency, simulations |
| `D01a_process_real_varcon.ipynb` | per-nucleus variant consistency, real data |
| `A04a_varcon_vs_accuracy.ipynb` | per-nucleus variant consistency joined to assignment accuracy (input to Figure 6E) |

## Figures

| figure | notebook |
|---|---|
| 1 | `Figure1_cartoons.ipynb` |
| 2, 3 | `Figure2_Figure3_lineplots.ipynb` |
| 4 | `Figure4_real_demux.ipynb` |
| 5 | `Figure5_real_intersection.ipynb` |
| 6A–6D | `Figure6_varcon_sims.ipynb` |
| 6E | `Figure_SX_varcon_accuracy.ipynb` |
| 7 | `Figure7_real_varcon.ipynb` |
| S1, S2, S9, S10 | `Figure_S1_S2_S9_S10_heatmaps.ipynb` |
| S3, S4, S5 | `Figure_S3_S4_S5_summaries.ipynb` |
| S6, S7, S8 | `Figure_S6_S7_S8_inaccurate_droplets.ipynb` |
| S11 | `Figure_S11_S12_coverage.ipynb` |
| S12 | `Figure_S12_varcon_covered_snps.ipynb` (`fig_s12_varcon_snps.pdf`) |
| S13, S14, S15 | `Figure_S13_S14_S15_real.ipynb` |
| S16 | `Figure6_varcon_sims.ipynb` (`fig_s16_i1_by_accuracy.pdf`) |
| S17, S18 | `Figure_S16_S17_varcon_per_donor.ipynb` |
| S19 | `Figure_SX_cluster_recovery.ipynb` |

Notes on the names:

- `Figure_S16_S17_varcon_per_donor.ipynb` produces **S17 and S18**. The former Figure 6E moved to S16, which pushed the
  per-donor panels down by one; the notebook keeps its old name.
- `Figure_S11_S12_coverage.ipynb` also writes a `fig_s12.pdf`, counting SNPs in the demultiplexing pileup. The figure
  used in the paper is the variant-consistency pileup version from `Figure_S12_varcon_covered_snps.ipynb`.
- The `Figure_SX_*` notebooks predate the numbering of the two figures added in revision (6E and S19).
- Several notebooks also write alternative versions of a panel (`*_alt_*`, `*_published_repro`) that were used to compare
  options or to reproduce the preprint values. They are not figures in the manuscript.

Notebook outputs are cleared in this repository. `preprint/` holds the figure code as it was for the preprint, before
the analyses were rebuilt for the revision.
