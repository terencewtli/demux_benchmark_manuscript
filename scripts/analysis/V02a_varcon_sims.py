import os
import sys
import argparse
import numpy as np
import pandas as pd

sys.path.insert(0, '/u/project/cluo/terencew/claude/demux/revisions/scripts/varcon_fast')
import varcon_fast

### Recompute simulation variant consistency with the Methods / repo definition (mutually exclusive C1, C2, I1, I2) using
### the fast implementation, from the existing cellSNP pileups (inputs under igvf/ read only). See md/VARCON_RERUN.md.
### One task = one genotype VCF (read once): the 4-donor sets (cov_doub_test + prop_doub), or one number of donors for the
### multiplexing sets (cov_mux_test + mux_test). Outputs, per sim set / exp / modality / SNP depth threshold:
###   results/varcon_v2/<set>/<exp>/<mod>/all_cov<c>.csv    cells x (donor_C1 ... donor_I2), layout of the old *_all.csv
###   results/varcon_v2/<set>/<exp>/<mod>/truth_cov<c>.csv  true singlets: C1 C2 I1 I2 donor (counts vs the true donor)
### usage: python V02a_varcon_sims.py --task <1..n> | --list

simdir = '/u/project/cluo/terencew/igvf/pilot/multiome/ambient/ambisim'
projdir = '/u/project/cluo/terencew/igvf/pilot/multiome'
outbase = '/u/project/cluo/terencew/claude/demux/revisions/results/varcon_v2'
s = '20220928-IGVF-D0'
mods = ['gex', 'atac']
covs = [0, 10, 20]
cat_names = {'c1': 'C1', 'c2': 'C2', 'i1': 'I1', 'i2': 'I2'}


def experiments(simset):
    exps = list(np.loadtxt(f'{simdir}/{simset}/txt/experiments.txt', dtype=str))
    return [e for e in exps if all(os.path.exists(f'{simdir}/{simset}/{e}/demux/varcon_cellsnp/{m}/{s}/cellSNP.base.vcf.gz') for m in mods)]


def tasks():
    out = [('4 donors', f'{projdir}/vcf/pilot_000.vcf.gz', f'{projdir}/txt/donors.txt',
            [(x, e) for x in ['cov_doub_test', 'prop_doub'] for e in experiments(x)])]
    mux = {x: experiments(x) for x in ['cov_mux_test', 'mux_test']}
    for n in sorted({int(e.split('_')[0]) for x in mux for e in mux[x]}):
        out.append((f'{n} donors', f'{simdir}/mux_test/vcf/{n}_donors_000.vcf.gz', f'{simdir}/cov_mux_test/txt/{n}_donors.txt',
                    [(x, e) for x in mux for e in mux[x] if int(e.split('_')[0]) == n]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--task', type=int)
    ap.add_argument('--list', action='store_true')
    args = ap.parse_args()
    ts = tasks()
    if args.list or not args.task:
        for i, (name, vcf, donors, jobs) in enumerate(ts, 1):
            print(i, name, len(jobs), 'exps', os.path.basename(vcf))
        return
    name, vcf, donor_file, jobs = ts[args.task - 1]
    donors = list(np.loadtxt(donor_file, dtype=str, ndmin=1))
    print(f'task {args.task}: {name}, {len(jobs)} exps, {vcf}', flush=True)
    geno = varcon_fast.load_genotypes(vcf, donors)
    print(f'genotypes loaded: {len(geno)} sites', flush=True)
    for simset, exp in jobs:
        drop = pd.read_csv(f'{simdir}/{simset}/{exp}/{s}/drop_data_rand.txt', sep='\t', index_col=0, usecols=['RNA_BC', 'n', 'sam'])
        for mod in mods:
            outdir = f'{outbase}/{simset}/{exp}/{mod}'
            if os.path.exists(f'{outdir}/truth_cov{covs[-1]}.csv'):
                continue
            ### a few pileups are empty (mux_test 12_30 ATAC, 16_10 RNA, 16_30 ATAC; the published S12 filled these with fake counts)
            pdir = f'{simdir}/{simset}/{exp}/demux/varcon_cellsnp/{mod}/{s}'
            if os.path.getsize(f'{pdir}/cellSNP.samples.tsv') == 0 or os.path.getsize(f'{pdir}/cellSNP.base.vcf.gz') < 1000:
                print(f'  {simset} {exp} {mod}: empty pileup, skipped', flush=True)
                continue
            os.makedirs(outdir, exist_ok=True)
            try:
                res = varcon_fast.count(pdir, geno, covs, log=lambda x: print(f'  {simset} {exp} {mod}: {x}', flush=True))
            except pd.errors.EmptyDataError:
                print(f'  {simset} {exp} {mod}: empty pileup, skipped', flush=True)
                continue
            for cov in covs:
                allt = pd.concat([res[(c, cov)].add_suffix(f'_{cat_names[c]}') for c in ['c1', 'c2', 'i1', 'i2']], axis=1)
                allt.to_csv(f'{outdir}/all_cov{cov}.csv', sep='\t')
                ### true singlets, counts against the true donor
                bc = pd.Series(allt.index, index=[b.split('-')[0] for b in allt.index])
                sng = drop[(drop['n'] == 1) & drop.index.isin(bc.index)]
                rows = bc.loc[sng.index].values
                truth = pd.DataFrame({cat_names[c]: res[(c, cov)].values[res[(c, cov)].index.get_indexer(rows),
                                                                         [donors.index(x) for x in sng['sam']]]
                                      for c in ['c1', 'c2', 'i1', 'i2']}, index=rows)
                truth['donor'] = sng['sam'].values
                truth.to_csv(f'{outdir}/truth_cov{cov}.csv', sep='\t')
    print('done', flush=True)


if __name__ == '__main__':
    main()
