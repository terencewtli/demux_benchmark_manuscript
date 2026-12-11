import pandas as pd

### Supplementary table for R2 (7): per-method spread of accuracy across simulations
### input: accuracy_per_exp.csv.gz from ipynb/figures/A01b_compute_accuracies.ipynb
### output: results/figures/csv/table_accuracy_spread.tsv
indir = '/u/project/cluo/terencew/claude/demux/revisions/results/figures/csv'

acc = pd.read_csv(f'{indir}/accuracy_per_exp.csv.gz', sep='\t')
acc['Coverage'] = acc['cov'].map({'high' : 'Higher coverage (Fig 2)', 'low' : 'Lower coverage (Fig 3)'})
acc['Modality'] = acc['mod'].map({'gex' : 'RNA', 'atac' : 'ATAC'})
acc['Method'] = acc['method'].str.replace('_nogenos', ', no genotypes')

keys = ['Coverage', 'Modality', 'method_class', 'Method']
rows = []
for metric, label in [('drop_acc', 'Droplet-type'), ('donor_acc', 'Singleton-donor')]:
    tmp = acc.groupby(keys)[metric].agg(['size', 'mean', 'min', 'max', 'std'])
    tmp.columns = [f'{label} {x}' for x in ['n simulations', 'mean', 'min', 'max', 'SD']]
    rows.append(tmp)
### donors recovered = distinct donors among singlet calls after mapping each cluster to its majority true donor
### (demux_qc.csv from A01a); < n donors means clusters were merged/split and no longer match donors one-to-one
qc = pd.read_csv(f'{indir}/demux_qc.csv', sep='\t')
qc = qc.merge(acc[['cov', 'design', 'mod', 'method', 'exp'] + keys], on=['cov', 'design', 'mod', 'method', 'exp'])
qc['frac_recovered'] = qc['n_mapped_donors'] / qc['n_donors']
rec = qc.groupby(keys).agg(**{'Simulations with all donors recovered' : ('frac_recovered', lambda x: int((x == 1).sum())),
                              'Min fraction of donors recovered' : ('frac_recovered', 'min')})
rows.append(rec)
table = pd.concat(rows, axis=1).reset_index().rename(columns={'method_class' : 'Method class'})
table = table.drop(columns=['Singleton-donor n simulations']).rename(columns={'Droplet-type n simulations' : 'n simulations'})

method_order = ['demuxlet', 'vireo', 'souporcell', 'scsplit', 'demuxalot', 'freemuxlet',
                'vireo, no genotypes', 'souporcell, no genotypes', 'scsplit, no genotypes', 'scavengers']
table['Method'] = pd.Categorical(table['Method'], method_order, ordered=True)
table['Modality'] = pd.Categorical(table['Modality'], ['RNA', 'ATAC'], ordered=True)
table = table.sort_values(['Coverage', 'Modality', 'Method']).round(3)
table.to_csv(f'{indir}/table_accuracy_spread.tsv', sep='\t', index=False)

### class-level SD (pooled over methods and simulations), quoted in the text
cls = acc.groupby(['Coverage', 'Modality', 'method_class'])[['drop_acc', 'donor_acc']].std().round(3)
cls.to_csv(f'{indir}/table_accuracy_spread_by_class.tsv', sep='\t')
print(table.to_string(index=False))
print(cls.to_string())
