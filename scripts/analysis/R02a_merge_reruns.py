import os
import sys
import pandas as pd

### rerun outputs -> same merged/{mod}/{sample}/{method}.csv format as template_demux/new_organize_demux.py
### usage: python R02a_merge_reruns.py  (writes results/demux_rerun/<simdir>/<exp>/merged/<mod>/<sample>/<method>.csv)
rerundir = '/u/project/cluo/terencew/claude/demux/revisions/results/demux_rerun'
s = '20220928-IGVF-D0'

def merge_scsplit(indir):
    ### scsplit drops unassigned barcodes from the result, so start from all barcodes in P_s_c
    barcodes = pd.read_csv(f'{indir}/scSplit_P_s_c.csv', sep=',', header=0, index_col=0).index
    mod = pd.DataFrame(index=barcodes)
    mod['donor_id'] = 'unassigned'
    results = pd.read_csv(f'{indir}/scSplit_result.csv', sep='\t', header=0, index_col=0)
    mask = mod.index.isin(results.index)
    mod.loc[mask, 'donor_id'] = results['Cluster']
    mod['donor_id'] = [x.replace('SNG-', '') for x in mod['donor_id']]
    mod.loc[['DBL' in x for x in mod['donor_id']], 'donor_id'] = 'doublet'
    mod.index.name = None
    return mod

def merge_souporcell(indir):
    mod = pd.read_csv(f'{indir}/clusters.tsv', sep='\t', index_col=0)
    mod.loc[mod['status'] == 'doublet', 'assignment'] = 'doublet'
    mod.loc[mod['status'] == 'unassigned', 'assignment'] = 'unassigned'
    return mod.rename(columns={'assignment' : 'donor_id'})

def merge_scavengers(indir):
    mod = pd.read_csv(f'{indir}/clusters.final.tsv', sep='\t')
    ### troublet output index is (barcode, status); same fix as new_organize_demux.py
    mod['assignment'] = mod['barcode']
    mod['barcode'] = [x[0] for x in mod.index]
    mod['status'] = [x[1] for x in mod.index]
    mod.index = mod['barcode']
    mod.loc[mod['status'] == 'doublet', 'assignment'] = 'doublet'
    mod.loc[mod['status'] == 'unassigned', 'assignment'] = 'unassigned'
    return mod.rename(columns={'assignment' : 'donor_id'})

checks = {'scsplit_nogenos' : ('scSplit_result.csv', merge_scsplit),
          'souporcell' : ('clusters.tsv', merge_souporcell),
          'scavengers' : ('clusters.final.tsv', merge_scavengers)}

n = 0
for simdir in sorted(os.listdir(rerundir)):
    for exp in sorted(os.listdir(f'{rerundir}/{simdir}')):
        for method, (done_file, fn) in checks.items():
            for mod in ['gex', 'atac']:
                indir = f'{rerundir}/{simdir}/{exp}/{method}/{mod}/{s}'
                if not os.path.exists(f'{indir}/{done_file}'):
                    continue
                outdir = f'{rerundir}/{simdir}/{exp}/merged/{mod}/{s}'
                os.makedirs(outdir, exist_ok=True)
                merged = fn(indir)
                merged.to_csv(f'{outdir}/{method}.csv', sep='\t', header=True, index=True)
                counts = merged['donor_id'].value_counts()
                print(simdir, exp, mod, method, merged.shape[0], 'labels:', dict(counts))
                n += 1
print('merged', n, 'outputs')
sys.exit(0 if n > 0 else 1)
