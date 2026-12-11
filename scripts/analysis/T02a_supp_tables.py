import os
import sys
import numpy as np
import pandas as pd

### Supplementary tables as one Excel file each (sheet "table" + sheet "description").
### Replaces igvf/.../ipynb/final_figures/Figure7/0?_get_tables_for_manuscript.ipynb, which had two copy bugs:
###   - table_s3 (higher-coverage Cell Ranger QC) and table_s4 (lower-coverage) are identical, and both hold the LOWER-coverage
###     values (verified: the rebuilt lower-coverage table matches both files exactly) -> table_s3 was wrong
###   - the aorta variant-consistency table (table_s8) pivoted the fibroblast data -> identical to table_s7
### Variant-consistency tables are added once the recompute is done (md/VARCON_RERUN.md).
### usage: python T02a_supp_tables.py

projdir = '/u/project/cluo/terencew/igvf/pilot/multiome'
simdir = f'{projdir}/ambient/ambisim'
olddir = f'{projdir}/csv/final_figures/tables'
outdir = '/u/project/cluo/terencew/claude/demux/revisions/results/supp_tables'
s = '20220928-IGVF-D0'
os.makedirs(outdir, exist_ok=True)

doub_exps = list(np.loadtxt(f'{simdir}/cov_doub_test/txt/experiments.txt', dtype=str))
mux_exps = list(np.loadtxt(f'{simdir}/cov_mux_test/txt/experiments.txt', dtype=str))


def crarc_qc(doub_set, mux_set):
    ### Cell Ranger ARC summary.csv per simulated experiment, same columns and order as the original notebook
    doub = pd.concat([pd.read_csv(f'{simdir}/{doub_set}/{e}/cr_arc/{s}/outs/summary.csv').set_axis([e]) for e in doub_exps])
    mux = pd.concat([pd.read_csv(f'{simdir}/{mux_set}/{e}/cr_arc/{s}/outs/summary.csv').set_axis([e]) for e in mux_exps])
    doub['type'] = 'Vary_doublet'
    mux['type'] = 'Vary_num_muxed'
    doub['amb_rate'] = [x.split('_')[0] for x in doub.index]
    doub['doublet_rate'] = [x.split('_')[1] for x in doub.index]
    doub['num_donors'] = 4
    mux['amb_rate'] = [x.split('_')[1] for x in mux.index]
    mux['doublet_rate'] = 10
    mux['num_donors'] = [x.split('_')[0] for x in mux.index]
    return pd.concat([doub, mux])


def write_xlsx(df, name, description):
    with pd.ExcelWriter(f'{outdir}/{name}.xlsx') as w:
        df.to_excel(w, sheet_name='table')
        pd.DataFrame({'description': description}).to_excel(w, sheet_name='description', index=False)
    df.to_csv(f'{outdir}/{name}.csv')
    print('wrote', name, df.shape)


### higher-coverage QC (the published table_s3 held the lower-coverage values)
s3 = crarc_qc('cov_doub_test', 'cov_mux_test')
old = pd.read_csv(f'{olddir}/table_s3_sims_crarc_qc.csv', index_col=0)

write_xlsx(s3, 'table_s3_sims_crarc_qc_highcov',
           ['Cell Ranger ARC summary metrics for each higher-coverage simulated experiment (44 experiments).',
            'The preprint version of this table contained the lower-coverage metrics by mistake; corrected in revision.',
            'Vary_doublet: 4 donors, ambient 0-30%, doublet rate 0-30%; Vary_num_muxed: 2-16 donors, ambient 0-30%, 10% doublets.',
            'Experiment name = <ambient %>_<doublet %> (Vary_doublet) or <number of donors>_<ambient %> (Vary_num_muxed).'])

### lower-coverage QC (was a copy of the higher-coverage table)
s4 = crarc_qc('prop_doub', 'mux_test')
print('published table_s3/s4 == rebuilt lower-coverage table:', s4.astype(str).values.tolist() == old.astype(str).values.tolist())
print('published table_s3 == rebuilt higher-coverage table:', s3.astype(str).values.tolist() == old.astype(str).values.tolist())
write_xlsx(s4, 'table_s4_sims_crarc_qc_lowcov',
           ['Cell Ranger ARC summary metrics for each lower-coverage simulated experiment (44 experiments, same designs as the',
            'higher-coverage set). Unchanged from the preprint.'])
