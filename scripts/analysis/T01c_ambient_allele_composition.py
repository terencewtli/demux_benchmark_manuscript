# Reviewer 1 comment (5) / advisor's "most ambient is in C2": where do native vs ambient alleles land among the
# variant-consistency categories (C1, C2, I1, I2)?
# Two-component mixture per nucleus: rate_k = (1 - a) * native_k + a * ambient_k, where a is the nucleus's true
# ambient read fraction (from the ambisim droplet table). Weighted least squares of rate_k on a, pooled over
# nuclei of the 4-donor doublet-rate simulations (doublet rate <= 30%), scored against true assignments.
# Intercept = native composition; intercept + slope = ambient composition. 95% CIs by bootstrapping simulations.
#
# Usage: python scripts/T01c_ambient_allele_composition.py [outdir_tables] [outdir_results]
import glob
import sys

import numpy as np
import pandas as pd

simdir = '/u/home/t/terencew/project-cluo/igvf/pilot/multiome/ambient/ambisim/prop_doub'
revdir = '/u/project/cluo/terencew/claude/demux/revisions'
tabdir = sys.argv[1] if len(sys.argv) > 1 else f'{revdir}/tables'
resdir = sys.argv[2] if len(sys.argv) > 2 else f'{revdir}/results/T01c_ambient_allele_composition'
max_dbl = 30
cats = ['C1', 'C2', 'I1', 'I2']
modcols = {'gex': ('rna_nr_c', 'rna_nr_a'), 'atac': ('atac_nr_c', 'atac_nr_a')}
### 2026-10-23: truth tables recomputed with exclusive categories (scripts/V02a_varcon_sims.py); ATAC ambient fraction = as
### simulated: (ambient + ambient in-peak) / all four ATAC counts (the droplet table's ATAC columns were read in another order)
varcondir = f'{revdir}/results/varcon_v2/prop_doub'

import os
os.makedirs(resdir, exist_ok=True)

nuc = []
for f in sorted(glob.glob(f'{varcondir}/*/*/truth_cov0.csv')):
    p = f.split('/')
    exp, mod, tmpl = p[-3], p[-2], '20220928-IGVF-D0'
    amb, dbl = map(int, exp.split('_'))
    if dbl > max_dbl or amb > 30:  # paper design: ambient 0-30%
        continue
    drop = pd.read_csv(f'{simdir}/{exp}/{tmpl}/drop_data_rand.txt', sep='\t', index_col=0)
    d = pd.read_csv(f, sep='\t', index_col=0)
    d.index = d.index.str.split('-').str[0]
    nc, na = modcols[mod]
    d = d.join(drop[[nc, na, 'atac_nr_cp', 'atac_nr_ap', 'n']], how='inner')
    d = d[d.n == 1]
    if mod == 'atac':
        d['a'] = (d['atac_nr_a'] + d['atac_nr_ap']) / (d['atac_nr_c'] + d['atac_nr_a'] + d['atac_nr_cp'] + d['atac_nr_ap'])
    else:
        d['a'] = d[na] / (d[na] + d[nc])
    d['alleles'] = d[cats].sum(1)
    d = d[d.alleles > 0]
    d['modality'], d['sim'], d['ambient_setting'], d['doublet'] = mod, exp, amb, dbl
    nuc.append(d[['modality', 'sim', 'ambient_setting', 'doublet', 'a', 'alleles'] + cats])
    print(f'{exp} {mod}: {len(d)} singlet nuclei joined', flush=True)
nuc = pd.concat(nuc)
nuc.index.name = 'barcode'
nuc.to_csv(f'{resdir}/nuclei.tsv.gz', sep='\t')


def fit(d):
    out = {}
    w = d.alleles.values
    x = d.a.values
    for k in cats:
        y = d[k].values / w
        slope, intercept = np.polyfit(x, y, 1, w=np.sqrt(w))
        out[k] = (100 * intercept, 100 * (intercept + slope))
    return out


rng = np.random.default_rng(1)
rows = []
for mod, d in nuc.groupby('modality'):
    est = fit(d)
    sims = d.sim.unique()
    by_sim = {s: g for s, g in d.groupby('sim')}
    boots = []
    for _ in range(200):
        pick = rng.choice(sims, size=len(sims), replace=True)
        boots.append(fit(pd.concat([by_sim[s] for s in pick])))
    for k in cats:
        for j, comp in enumerate(['native', 'ambient']):
            b = np.array([bb[k][j] for bb in boots])
            rows.append(dict(modality=mod, component=comp, category=k, pct=est[k][j],
                             ci_lo=np.percentile(b, 2.5), ci_hi=np.percentile(b, 97.5)))
    print(mod, {k: tuple(round(v, 2) for v in est[k]) for k in cats}, flush=True)
comp = pd.DataFrame(rows)
comp.to_csv(f'{resdir}/composition.tsv', sep='\t', index=False)

# binned per-nucleus rates for plotting
nuc['abin'] = (nuc.a // 0.02) * 0.02 + 0.01
binned = nuc.groupby(['modality', 'abin'])[cats + ['alleles']].sum()
binned['nuclei'] = nuc.groupby(['modality', 'abin']).size()
binned = binned[binned.nuclei >= 50].reset_index()
for k in cats:
    binned[f'{k}_pct'] = 100 * binned[k] / binned['alleles']
binned.to_csv(f'{resdir}/binned_rates.tsv', sep='\t', index=False)

# paste-ready supplementary table
lab = {'gex': 'RNA', 'atac': 'ATAC'}
t = comp.copy()
t['value'] = t.apply(lambda r: f'{r.pct:.1f} ({r.ci_lo:.1f}–{r.ci_hi:.1f})', axis=1)
t = t.pivot_table(index=['modality', 'component'], columns='category', values='value', aggfunc='first').reset_index()
t['modality'] = t.modality.map(lab)
t = t.sort_values(['modality', 'component'], ascending=[False, False])
t.to_csv(f'{tabdir}/TableSY_ambient_composition.tsv', sep='\t', index=False)
print(t.to_string(index=False))
print(f'nuclei: {nuc.groupby("modality").size().to_dict()}')
