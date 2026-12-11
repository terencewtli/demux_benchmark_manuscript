# Table SY (Reviewer 1, comment 5): background I1 rate from sequencing/alignment error, measured in the
# prop_doub simulations scored against the true donor assignments (0% ambient = error only).
# Usage: python scripts/T01b_table_sy_i1_floor.py [outdir] [max_doublet_pct]
# max_doublet_pct defaults to 30 to match the paper's doublet-rate design (0-30%).
import glob
import sys

import numpy as np
import pandas as pd

simdir = '/u/home/t/terencew/project-cluo/igvf/pilot/multiome/ambient/ambisim/prop_doub'
outdir = sys.argv[1] if len(sys.argv) > 1 else '/u/project/cluo/terencew/claude/demux/revisions/tables'
max_dbl = int(sys.argv[2]) if len(sys.argv) > 2 else 30

rows = []
### 2026-10-23: truth tables recomputed with exclusive categories (scripts/V02a_varcon_sims.py); ambient_simulated = mean
### ambient fraction actually simulated per nucleus (ATAC: (ambient + ambient in-peak) / all four ATAC counts)
varcondir = '/u/project/cluo/terencew/claude/demux/revisions/results/varcon_v2/prop_doub'
for f in sorted(glob.glob(f'{varcondir}/*/*/truth_cov0.csv')):
    p = f.split('/')
    exp, mod = p[-3], p[-2]
    amb, dbl = map(int, exp.split('_'))
    if dbl > max_dbl or amb > 30:  # paper design: ambient 0-30%
        continue
    d = pd.read_csv(f, sep='\t', index_col=0)
    drop = pd.read_csv(f'{simdir}/{exp}/20220928-IGVF-D0/drop_data_rand.txt', sep='\t', index_col=0, low_memory=False)
    drop = drop[drop['n'] == 1]
    if mod == 'atac':
        a = (drop['atac_nr_a'] + drop['atac_nr_ap']) / drop[['atac_nr_c', 'atac_nr_a', 'atac_nr_cp', 'atac_nr_ap']].sum(1)
    else:
        a = drop['rna_nr_a'] / (drop['rna_nr_a'] + drop['rna_nr_c'])
    tot = d[['C1', 'C2', 'I1', 'I2']].sum()
    rows.append(dict(modality=mod, ambient=amb, ambient_simulated=a.mean(), doublet=dbl, nuclei=len(d), alleles=tot.sum(), **tot.to_dict()))
per_sim = pd.DataFrame(rows)
per_sim = per_sim[per_sim.doublet <= max_dbl]
print(f'{len(per_sim)} simulation x modality tables')
per_sim.to_csv(f'{outdir}/TableSY_per_simulation.tsv', sep='\t', index=False)

# pool allele counts over doublet rates within ambient x modality
g = per_sim.groupby(['modality', 'ambient'])
tab = g[['C1', 'C2', 'I1', 'I2', 'alleles']].sum()
tab['ambient_simulated'] = g['ambient_simulated'].mean()
tab['simulations'] = g.size()
for c in ['C1', 'C2', 'I1', 'I2']:
    tab[f'{c}_pct'] = 100 * tab[c] / tab['alleles']
tab = tab.reset_index()
floor = tab[tab.ambient == 0].set_index('modality')['I1_pct']
tab['I1_background_share_pct'] = 100 * tab.modality.map(floor) / tab['I1_pct']

# linear fit per modality on per-simulation I1 rates
fits = []
for m, d in per_sim.groupby('modality'):
    slope, intercept = np.polyfit(d.ambient_simulated, d.I1 / d.alleles, 1)
    r = np.corrcoef(d.ambient_simulated, d.I1 / d.alleles)[0, 1]
    fits.append(dict(modality=m, intercept_pct=100 * intercept, slope_per_unit_ambient=slope, pearson_r=r, n=len(d)))
fits = pd.DataFrame(fits)
print(fits.round(4).to_string(index=False))
fits.to_csv(f'{outdir}/TableSY_fit.tsv', sep='\t', index=False)

out = tab[['modality', 'ambient', 'ambient_simulated', 'simulations', 'alleles', 'C1_pct', 'C2_pct', 'I1_pct', 'I2_pct', 'I1_background_share_pct']]
out = out.sort_values(['modality', 'ambient'], key=lambda s: s.map({'gex': 0, 'atac': 1}) if s.name == 'modality' else s)
out.to_csv(f'{outdir}/TableSY_I1_background.tsv', sep='\t', index=False, float_format='%.4f')
print(out.round(3).to_string(index=False))
