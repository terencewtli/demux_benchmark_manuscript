# Reviewer 1 public review: does variant consistency indicate whether a method's assignments are accurate,
# especially within C2?
# For every nucleus a method calls a singlet, compare its variant-consistency counts (computed against the
# method's assigned donor) with the truth from the ambisim droplet table:
#   correct     = true singlet, assigned the true donor
#   wrong_donor = true singlet, assigned another donor
#   doublet     = true doublet called a singlet
# Outputs (per nucleus, pooled rates, AUROC of each rate for incorrect vs correct, and method-level
# correlation of mean rates with the fraction of incorrect singlet calls across methods within a simulation).
#
# Usage: python scripts/T03a_varcon_vs_accuracy.py [outdir]
import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

simdir = '/u/home/t/terencew/project-cluo/igvf/pilot/multiome/ambient/ambisim/prop_doub'
revdir = '/u/project/cluo/terencew/claude/demux/revisions'
outdir = sys.argv[1] if len(sys.argv) > 1 else f'{revdir}/results/T03a_varcon_vs_accuracy'
os.makedirs(outdir, exist_ok=True)
cats = ['C1', 'C2', 'I1', 'I2']
rates = [f'{k}_rate' for k in cats] + ['I_rate']
modcols = {'gex': ('rna_nr_c', 'rna_nr_a'), 'atac': ('atac_nr_c', 'atac_nr_a')}

nuc = []
for exp in sorted(os.listdir(simdir)):
    if '_' not in exp or not os.path.isdir(f'{simdir}/{exp}/csv/var_consistency'):
        continue
    amb, dbl = map(int, exp.split('_'))
    for vdir in sorted(glob.glob(f'{simdir}/{exp}/csv/var_consistency/*/*')):
        mod, tmpl = vdir.split('/')[-2:]
        drop = pd.read_csv(f'{simdir}/{exp}/{tmpl}/drop_data_rand.txt', sep='\t', index_col=0)
        nc, na = modcols[mod]
        drop['a'] = drop[na] / (drop[na] + drop[nc])
        for f in sorted(glob.glob(f'{vdir}/{exp}_cov0_*.csv')):
            method = f.split('_cov0_')[1][:-4]
            if method == 'all':
                continue
            d = pd.read_csv(f, sep='\t', index_col=0)
            d.index = d.index.str.split('-').str[0]
            d = d.join(drop[['n', 'sam', 'a']], how='inner')
            d['alleles'] = d[cats].sum(1)
            d = d[d.alleles > 0]
            d['status'] = np.where(d.n == 2, 'doublet', np.where(d.sam == d.donor, 'correct', 'wrong_donor'))
            d['modality'], d['method'], d['sim'], d['ambient'], d['doublet_rate'] = mod, method, exp, amb, dbl
            nuc.append(d[['modality', 'method', 'sim', 'ambient', 'doublet_rate', 'status', 'a', 'alleles'] + cats])
    print(f'{exp} done', flush=True)
nuc = pd.concat(nuc)
nuc.index.name = 'barcode'
for k in cats:
    nuc[f'{k}_rate'] = nuc[k] / nuc.alleles
nuc['I_rate'] = (nuc.I1 + nuc.I2) / nuc.alleles
nuc.to_csv(f'{outdir}/nuclei.tsv.gz', sep='\t')
print(f'{len(nuc)} nucleus-method rows', flush=True)

# pooled rates (sum of counts / sum of alleles) by status; truth rows are all 'correct' by construction
meth = nuc[nuc.method != 'truth']
grp = ['modality', 'ambient', 'status']
pooled = meth.groupby(grp)[cats + ['alleles']].sum()
for k in cats:
    pooled[f'{k}_pct'] = 100 * pooled[k] / pooled.alleles
pooled['n_nuclei'] = meth.groupby(grp).size()
pooled.reset_index().to_csv(f'{outdir}/pooled_rates_by_status.tsv', sep='\t', index=False)

# AUROC: does a higher rate (lower for C2) flag incorrect calls? Per modality x ambient (methods pooled),
# and per modality x method (ambient 10-30%)
def auroc_rows(d, keys):
    out = []
    for key, g in d.groupby(keys):
        y = (g.status != 'correct').astype(int)
        if y.nunique() < 2:
            continue
        row = dict(zip(keys, key if isinstance(key, tuple) else (key,)))
        row.update(n=len(g), n_incorrect=int(y.sum()), pct_incorrect=100 * y.mean())
        for r in rates:
            row[f'auc_{r}'] = roc_auc_score(y, g[r])
        for st in ['wrong_donor', 'doublet']:
            s = g[g.status.isin(['correct', st])]
            ys = (s.status == st).astype(int)
            if ys.nunique() == 2:
                row[f'auc_I1_rate_{st}'] = roc_auc_score(ys, s.I1_rate)
                row[f'auc_I2_rate_{st}'] = roc_auc_score(ys, s.I2_rate)
        out.append(row)
    return pd.DataFrame(out)


auroc_rows(meth, ['modality', 'ambient']).to_csv(f'{outdir}/auroc_by_ambient.tsv', sep='\t', index=False)
auroc_rows(meth[meth.ambient.between(10, 30)], ['modality', 'method']).to_csv(
    f'{outdir}/auroc_by_method.tsv', sep='\t', index=False)

# method level: within each simulation and modality, does a method's pooled rate track its fraction of
# incorrect singlet calls?
ml = meth.groupby(['modality', 'sim', 'ambient', 'doublet_rate', 'method']).agg(
    n=('alleles', 'size'), pct_incorrect=('status', lambda s: 100 * (s != 'correct').mean()),
    **{k: (k, 'sum') for k in cats}, alleles=('alleles', 'sum')).reset_index()
for k in cats:
    ml[f'{k}_pct'] = 100 * ml[k] / ml.alleles
ml.to_csv(f'{outdir}/method_level.tsv', sep='\t', index=False)
cor = []
for (mod, sim), g in ml.groupby(['modality', 'sim']):
    if len(g) < 4 or g.pct_incorrect.nunique() < 2:
        continue
    row = dict(modality=mod, sim=sim, ambient=g.ambient.iloc[0], doublet_rate=g.doublet_rate.iloc[0], n_methods=len(g))
    for k in cats:
        row[f'rho_{k}'] = spearmanr(g[f'{k}_pct'], g.pct_incorrect).correlation
    cor.append(row)
cor = pd.DataFrame(cor)
cor.to_csv(f'{outdir}/method_level_spearman.tsv', sep='\t', index=False)

pd.set_option('display.width', 200)
print(pooled.reset_index().pivot_table(index=['modality', 'status'], columns='ambient', values='I1_pct').round(2))
print(pooled.reset_index().pivot_table(index=['modality', 'status'], columns='ambient', values='C2_pct').round(2))
print(pd.read_csv(f'{outdir}/auroc_by_ambient.tsv', sep='\t').round(3).to_string())
print(pd.read_csv(f'{outdir}/auroc_by_method.tsv', sep='\t').round(3).to_string())
print(cor.groupby(['modality', 'ambient'])[[f'rho_{k}' for k in cats]].median().round(2))
