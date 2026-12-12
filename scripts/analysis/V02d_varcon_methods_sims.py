import os
import sys
import pandas as pd

sys.path.insert(0, '/u/project/cluo/terencew/claude/demux/revisions/scripts')
from V01a_varcon_reruns import build, cats

### Per-method variant consistency tables for the lower-coverage doublet simulations (new Fig 6E, Table S10 inputs), from the
### recomputed per-donor tables (V02a, exclusive categories) and the A01a calls (same calls as Figs 2-3, reruns included).
### Same lookup as V01a; output layout as the original per-method files:
###   results/varcon_v2/prop_doub/<exp>/<mod>/<exp>_cov<c>_<method>.csv  (C1 C2 I1 I2 donor; index <barcode>)
### usage: python V02d_varcon_methods_sims.py

base = '/u/project/cluo/terencew/claude/demux/revisions/results/varcon_v2/prop_doub'
csvdir = '/u/project/cluo/terencew/claude/demux/revisions/results/figures/csv'
covs = [0, 10, 20]

n = 0
for mod in ['gex', 'atac']:
    calls = pd.read_csv(f'{csvdir}/droplets_low_doub_{mod}.csv.gz', sep='\t', usecols=['barcode', 'method', 'call', 'exp'])
    for exp in sorted(set(calls['exp'])):
        if not os.path.exists(f'{base}/{exp}/{mod}/all_cov0.csv'):
            print('no recomputed table:', exp, mod)
            continue
        ce = calls[calls['exp'] == exp]
        for cov in covs:
            all_df = pd.read_csv(f'{base}/{exp}/{mod}/all_cov{cov}.csv', sep='\t', index_col=0)
            donors = sorted({c.rsplit('_', 1)[0] for c in all_df.columns})
            for method in sorted(ce['method'].unique()):
                build(all_df, ce[ce['method'] == method], donors).to_csv(f'{base}/{exp}/{mod}/{exp}_cov{cov}_{method}.csv', sep='\t')
                n += 1
    print(mod, 'done', flush=True)
print('wrote', n, 'per-method tables')
