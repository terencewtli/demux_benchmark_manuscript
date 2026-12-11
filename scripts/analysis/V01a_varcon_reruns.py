import os
import sys
import argparse
import pandas as pd

### Recompute per-method variant-consistency tables for the rerun method outputs (scripts/demux_rerun).
### A per-method table is a lookup into the method-independent {exp}_cov{c}_all.csv: for every droplet the method calls a
### singlet, the C1/C2/I1/I2 counts against the donor it assigned. Assignments come from A01a's droplet tables
### (results/figures/csv/droplets_low_doub_{mod}.csv.gz), which already map clusters to donors and use the rerun outputs.
### Inputs under igvf/ are read only; outputs go to results/varcon_rerun/prop_doub/<exp>/<mod>/<exp>_cov<c>_<method>.csv
### (same format as the originals), plus a validation table.
### Every method is rebuilt (not only the reruns) so the tables use exactly the calls behind Figs 2-3: the original tables
### came from csv/demux/individual_{mod}.csv (2024-03-07), which for ATAC souporcell (with genotypes) has ~1,900 more
### unassigned droplets per sim than merged/souporcell.csv. All other non-rerun methods rebuild byte-identical (validated).
### usage: python V01a_varcon_reruns.py [--validate-only]

simdir = '/u/project/cluo/terencew/igvf/pilot/multiome/ambient/ambisim/prop_doub'
csvdir = '/u/project/cluo/terencew/claude/demux/revisions/results/figures/csv'
outbase = '/u/project/cluo/terencew/claude/demux/revisions/results/varcon_rerun/prop_doub'
s = '20220928-IGVF-D0'
cats = ['C1', 'C2', 'I1', 'I2']
covs = [0, 10, 20]
### methods rerun in scripts/demux_rerun that have prop_doub var_consistency tables (low coverage, ATAC)
rerun = {'atac': ['scsplit_nogenos', 'scavengers']}
### methods NOT rerun: rebuilding them must reproduce the original files exactly
validate = {'atac': ['demuxlet', 'vireo', 'souporcell', 'souporcell_nogenos', 'vireo_nogenos', 'freemuxlet'],
            'gex': ['demuxlet', 'vireo', 'souporcell_nogenos']}


def load_calls(mod):
    d = pd.read_csv(f'{csvdir}/droplets_low_doub_{mod}.csv.gz', sep='\t', usecols=['barcode', 'method', 'call', 'exp'])
    ### varcon tables index barcodes as <barcode>_D0
    d['barcode'] = d['barcode'] + '_D0'
    return d


def build(all_df, calls, donors):
    sng = calls[calls['call'].isin(donors)]
    sng = sng[sng['barcode'].isin(all_df.index)]
    rows = []
    for donor, sub in sng.groupby('call'):
        tmp = all_df.loc[sub['barcode'], [f'{donor}_{c}' for c in cats]]
        tmp.columns = cats
        tmp['donor'] = donor
        rows.append(tmp)
    out = pd.concat(rows)
    return out.loc[sorted(out.index)]


def exps_with_tables(mod):
    return sorted(e for e in os.listdir(simdir)
                  if os.path.exists(f'{simdir}/{e}/csv/var_consistency/{mod}/{s}/{e}_cov0_all.csv'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--validate-only', action='store_true')
    args = ap.parse_args()

    checks = []
    for mod in ['atac', 'gex']:
        calls = load_calls(mod)
        exps = [e for e in exps_with_tables(mod) if e in set(calls['exp'])]
        print(mod, 'exps with varcon tables and A01a calls:', len(exps), exps, flush=True)
        for exp in exps:
            vdir = f'{simdir}/{exp}/csv/var_consistency/{mod}/{s}'
            ce = calls[calls['exp'] == exp]
            for cov in covs:
                all_df = pd.read_csv(f'{vdir}/{exp}_cov{cov}_all.csv', sep='\t', index_col=0)
                donors = sorted({c.rsplit('_', 1)[0] for c in all_df.columns})
                ### validation: rebuild methods that were not rerun and compare with the original files
                for method in validate[mod]:
                    f = f'{vdir}/{exp}_cov{cov}_{method}.csv'
                    if not os.path.exists(f):
                        continue
                    orig = pd.read_csv(f, sep='\t', index_col=0)
                    new = build(all_df, ce[ce['method'] == method], donors)
                    shared = orig.index.intersection(new.index)
                    same = (orig.loc[shared, cats + ['donor']].astype(str).values == new.loc[shared, cats + ['donor']].astype(str).values).all(axis=1)
                    checks.append({'mod': mod, 'exp': exp, 'cov': cov, 'method': method, 'kind': 'validate',
                                   'n_orig': len(orig), 'n_new': len(new), 'n_shared': len(shared),
                                   'n_identical': int(same.sum())})
                if args.validate_only:
                    continue
                ### rerun methods: write new tables, record how they differ from the originals
                for method in sorted(ce['method'].unique()):
                    new = build(all_df, ce[ce['method'] == method], donors)
                    outdir = f'{outbase}/{exp}/{mod}'
                    os.makedirs(outdir, exist_ok=True)
                    new.to_csv(f'{outdir}/{exp}_cov{cov}_{method}.csv', sep='\t')
                    f = f'{vdir}/{exp}_cov{cov}_{method}.csv'
                    orig = pd.read_csv(f, sep='\t', index_col=0) if os.path.exists(f) else pd.DataFrame(columns=cats + ['donor'])
                    shared = orig.index.intersection(new.index)
                    kind = 'rerun' if method in rerun.get(mod, []) else 'rebuilt'
                    checks.append({'mod': mod, 'exp': exp, 'cov': cov, 'method': method, 'kind': kind,
                                   'n_orig': len(orig), 'n_new': len(new), 'n_shared': len(shared),
                                   'n_identical': int((orig.loc[shared, 'donor'].astype(str) == new.loc[shared, 'donor'].astype(str)).sum())})
            print(mod, exp, 'done', flush=True)
    res = pd.DataFrame(checks)
    os.makedirs(outbase, exist_ok=True)
    name = 'validation_only.tsv' if args.validate_only else 'summary.tsv'
    res.to_csv(f'{outbase}/{name}', sep='\t', index=False)
    v = res[res['kind'] == 'validate']
    print('validation: tables', len(v), '| all rows identical:', int((v['n_identical'] == v['n_orig']).sum()),
          '| same n rows:', int((v['n_orig'] == v['n_new']).sum()))
    print(v.groupby(['mod', 'method'])[['n_orig', 'n_new', 'n_identical']].sum().to_string())
    r = res[res['kind'] != 'validate']
    if len(r):
        print('written tables:', len(r))
        print(r[r['cov'] == 0].groupby(['mod', 'method', 'kind'])[['n_orig', 'n_new', 'n_shared', 'n_identical']].sum().to_string())


if __name__ == '__main__':
    main()
