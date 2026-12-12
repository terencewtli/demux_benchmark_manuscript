# Benchmarking genotype-based demultiplexing methods in multiplexed snRNA/snATAC data

This repository contains all code relevant to the following manuscript:

Li, Terence, Marcus Alvarez, Cuining Liu, Kevin Abuhanna, Yu Sun, Jason Ernst, Kathrin Plath, Brunilda Balliu, Chongyuan Luo, and Noah Zaitlen. "The impact of ambient contamination on demultiplexing methods for single-nucleus multiome experiments." bioRxiv (2025).

Elife reviewed preprint:
[https://elifesciences.org/reviewed-preprints/106769
](https://elifesciences.org/reviewed-preprints/106769)

bioRxiv:
[https://www.biorxiv.org/content/10.1101/2025.02.06.636969v1.full.pdf
](https://www.biorxiv.org/content/10.1101/2025.02.06.636969v1.full.pdf)

## Structure of repository

| directory | contents |
|---|---|
| `docker/` | A docker recipe file and README documenting how to use ambisim with docker. |
| `example/` | An example of running ambisim on a toy example. |
| `ipynb/` | Jupyter notebooks used to process data and produce figures. `ipynb/figures/README.md` maps each figure to its notebook; `ipynb/figures/preprint/` holds the figure code as it was for the preprint. |
| `scripts/` | Bash scripts for running ambisim and the demultiplexing methods (`ambisim/`, `template_demux/`, `real_data/`), and the Python scripts that build the supplementary tables and the variant-consistency analyses (`analysis/`). |

## Data

Per-droplet demultiplexing calls, per-nucleus variant consistency, the simulation inputs and cell-type profiles, the
values plotted in every figure panel and the supplementary tables are deposited at Zenodo:
[https://doi.org/10.5281/zenodo.25074907](https://doi.org/10.5281/zenodo.25074907)

Sequencing reads and alignments for the fibroblast dataset are on the IGVF data portal (accessions in Supplementary
Table S13). The aorta data are from GEO GSE228428 (Adelus et al.).

## Variant consistency

See [https://github.com/terencewtli/variant_consistency](https://github.com/terencewtli/variant_consistency) for details.
