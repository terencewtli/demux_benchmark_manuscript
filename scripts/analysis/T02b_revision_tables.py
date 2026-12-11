import os
import sys
import numpy as np
import pandas as pd

### Supplementary tables for revision v1: one Excel file per table (sheet "table" + sheet "description"), plus a CSV copy.
### Numbering follows the preprint (tables/preprint/media-2.xlsx, Tables S1-S9); new tables continue from S10.
### Structure (md/SUPP_TABLES.md): supplementary tables = small, readable summaries; values behind each plot = eLife figure
### source data (results/figures/csv); per-droplet outputs = Zenodo.
### S7-S9 and S11 use the variant-consistency recompute (results/varcon_v2; S8/S9 via ipynb/figures/D01a).
### usage: python T02b_revision_tables.py

revdir = '/u/project/cluo/terencew/claude/demux/revisions'
projdir = '/u/project/cluo/terencew/igvf/pilot/multiome'
aortadir = '/u/project/cluo/terencew/demux_benchmark/adelus_2023'
simdir = f'{projdir}/ambient/ambisim'
csvdir = f'{revdir}/results/figures/csv'
outdir = f'{revdir}/tables/revision_v1'
s = '20220928-IGVF-D0'
os.makedirs(outdir, exist_ok=True)
preprint = pd.read_excel(f'{revdir}/tables/preprint/media-2.xlsx', sheet_name=None)
doub_exps = list(np.loadtxt(f'{simdir}/cov_doub_test/txt/experiments.txt', dtype=str))
mux_exps = list(np.loadtxt(f'{simdir}/cov_mux_test/txt/experiments.txt', dtype=str))


def write_table(df, name, description, index=True, extra=None):
    with pd.ExcelWriter(f'{outdir}/{name}.xlsx') as w:
        df.to_excel(w, sheet_name='table', index=index)
        for sheet, x in (extra or {}).items():
            x.to_excel(w, sheet_name=sheet, index=False)
        pd.DataFrame({'description': description}).to_excel(w, sheet_name='description', index=False)
    df.to_csv(f'{outdir}/{name}.csv', index=index)
    print('wrote', name, df.shape, flush=True)


### S1: demultiplexing methods, expanded with the modes, inputs and parameters actually run (template_demux scripts)
s1 = preprint['Table_S1_demux_methods'].dropna(subset=['Genotype-based']).copy()
details = {
    'demuxlet': ('with genotypes', 'popscle dsc-pileup (ATAC: --tag-UMI "")', '--field GT', ''),
    'freemuxlet': ('without genotypes', 'popscle dsc-pileup (ATAC: --tag-UMI "")', '--nsample <n donors>, fixed --seed', ''),
    'vireo': ('with and without genotypes', 'cellSNP-lite (--minMAF 0.1 --minCOUNT 20; ATAC --UMItag None)',
              'with genotypes: -t GT -d <VCF> --callAmbientRNAs; without: -N <n donors>', ''),
    'scSplit': ('with and without genotypes', 'cellSNP-lite allele counts (replaces the original freebayes/BAM step)',
                'run -n <n donors> -e <restarts>; with genotypes: -v <VCF>', 'input = cellSNP-lite ref/alt matrices'),
    'souporcell': ('with genotypes (--known_genotypes) and without (--common_variants)', 'souporcell internal',
                   '-k <n donors> --restarts 200 --skip_remap True; ATAC --no_umi True', ''),
    'demuxalot': ('with genotypes', 'demuxalot count_snps (RNA only)', 'default Demultiplexer with ProbabilisticGenotypes from the VCF',
                  'not applicable to ATAC (no UMIs)'),
    'scAVENGERS': ('without genotypes', 'Strelka2 germline calls (chr1-22) + vartrix-compatible counts',
                   'cluster.py -k <n donors> --err_rate 0.001 --stop_criterion 0.1 --max_iter 1000; troublet doublet prior 0.5, thresholds 0.9',
                   'run directly on the Cell Ranger ATAC BAM restricted to autosomes')}
s1['Modes run'] = s1['Method'].map(lambda m: details[m][0])
s1['Allele counts from'] = s1['Method'].map(lambda m: details[m][1])
s1['Key parameters'] = s1['Method'].map(lambda m: details[m][2])
s1['Modifications'] = s1['Method'].map(lambda m: details[m][3])
write_table(s1, 'Table_S1_demux_methods', [
    'Demultiplexing methods benchmarked, with the modes and parameters used. Genotype-based modes used imputed genotypes',
    'with R2 > 0.90 (Table S14). Software versions as in the preprint; parameters from the pipeline scripts.'], index=False)


### S2: simulation design, with the ambient fraction and depth actually simulated (ATAC droplet-table column order, see text)
def sim_summary(simset, exp, design, cov):
    d = pd.read_csv(f'{simdir}/{simset}/{exp}/{s}/drop_data_rand.txt', sep='\t', index_col=0)
    d = d[d['n'] >= 1]
    rna = d['rna_nr_c'] + d['rna_nr_a']
    atac_intended = d['atac_nr_c'] + d['atac_nr_a']
    atac_sim = d['atac_nr_c'] + d['atac_nr_a'] + d['atac_nr_cp'] + d['atac_nr_ap']
    a, b = exp.split('_')
    return {'Coverage': cov, 'Experiment Type': design, 'Experiment': exp,
            'Doublet Rate': int(b) / 100 if design == 'Vary_doublet' else 0.1,
            '# multiplexed donors': 4 if design == 'Vary_doublet' else int(a),
            'Ambient RNA/DNA % (nominal)': (int(a) if design == 'Vary_doublet' else int(b)) / 100,
            'Nuclei (droplets with >= 1 cell)': len(d), 'Doublets (fraction of nuclei)': round((d['n'] == 2).mean(), 4),
            'Ambient RNA fraction (simulated, mean)': round((d['rna_nr_a'] / rna).mean(), 4),
            'Ambient DNA fraction (intended, mean)': round((d['atac_nr_a'] / atac_intended).mean(), 4),
            'Ambient DNA fraction (simulated, mean)': round(((d['atac_nr_a'] + d['atac_nr_ap']) / atac_sim).mean(), 4),
            'RNA reads per nucleus (mean)': round(rna.mean()), 'ATAC reads per nucleus (intended, mean)': round(atac_intended.mean()),
            'ATAC reads per nucleus (simulated, mean)': round(atac_sim.mean())}


rows = []
for cov, dset, mset in [('higher', 'cov_doub_test', 'cov_mux_test'), ('lower', 'prop_doub', 'mux_test')]:
    rows += [sim_summary(dset, e, 'Vary_doublet', cov) for e in doub_exps]
    rows += [sim_summary(mset, e, 'Vary_num_muxed', cov) for e in mux_exps]
s2 = pd.DataFrame(rows)
write_table(s2, 'Table_S2_sims_design', [
    'Design of the 44 simulated experiments at each coverage (88 total), with values computed from the simulated droplet tables.',
    'Nominal = the setting each experiment was named for. Because the droplet table listed ATAC read counts in an older column order',
    'than the ambisim build expected, the simulated ATAC data have lower ambient DNA fractions and higher depth than intended;',
    '"simulated" columns give what was actually generated. RNA is unaffected.'], index=False)


### S3 / S4: Cell Ranger ARC QC (published S3 held the lower-coverage values; S4 unchanged)
for name, src in [('Table_S3_sims_crarc_qc_highcov', 'table_s3_sims_crarc_qc_highcov'), ('Table_S4_sims_crarc_qc_lowcov', 'table_s4_sims_crarc_qc_lowcov')]:
    df = pd.read_csv(f'{revdir}/results/supp_tables/{src}.csv', index_col=0)
    write_table(df, name, ['Cell Ranger ARC summary metrics per simulated experiment (' + ('higher' if 'high' in name else 'lower') +
                           ' coverage).', 'Built by scripts/T02a_supp_tables.py.'])


### S5 / S6: assignments per method in the real data (current calls; donor labels as in Fig 4)
for name, ds, label in [('Table_S5_demux_fibroblast', 'ipsc', 'fibroblast'), ('Table_S6_demux_aorta', 'aorta', 'aorta')]:
    parts = []
    for mod, modname in [('gex', 'RNA'), ('atac', 'ATAC')]:
        d = pd.read_csv(f'{csvdir}/real_droplets_{ds}_{mod}.csv.gz', sep='\t', index_col=0)
        meth = [c for c in d.columns if c != 'run']
        t = d[meth].apply(lambda c: c.value_counts()).T.fillna(0).astype(int)
        t.index = [f'{m}_{modname}' for m in t.index]
        parts.append(t)
    t = pd.concat(parts).fillna(0).astype(int)
    donors = sorted([c for c in t.columns if c.startswith('donor')], key=lambda x: int(x[5:]))
    t = t[donors + [c for c in ['doublet', 'unassigned'] if c in t.columns]]
    write_table(t, name, [f'Number of droplets assigned to each donor, called doublet, or unassigned by each method in the {label}',
                          'dataset (current calls; donor labels as in Fig 4).'])


### ambisim cell types, ambisim compute, accuracy spread (R2 rec 7).
### Output stems below use the draft numbering; in the published supplement these are
### Table S14 (cell types), Table S15 (compute) and Table S4 (accuracy spread).
write_table(pd.read_csv(f'{revdir}/tables/TableSX_ambisim_celltypes.tsv', sep='\t'), 'Table_S10_ambisim_celltypes', [
    'Cell types used as ambisim templates: 7 clusters of the day 0 fibroblast library (Seurat, resolution 0.2), their frequencies,',
    'detected genes/peaks and top markers. Gene and peak probabilities are summed counts per cluster; the ambient profile is',
    'computed from empty droplets.'], index=False)
write_table(pd.read_csv(f'{revdir}/results/T01d_ambisim_runtime/ambisim_runtime_summary.tsv', sep='\t'), 'Table_S12_ambisim_compute', [
    'Wall time and peak (virtual) memory of ambisim for one 9,000-droplet 10x Multiome experiment, single core, Hoffman2 cluster.'], index=False)
write_table(pd.read_csv(f'{csvdir}/table_accuracy_spread.tsv', sep='\t'), 'Table_S13_accuracy_spread', [
    'Droplet-type and singleton-donor accuracy per method, modality and coverage across simulations: mean, minimum, maximum and',
    'standard deviation, plus the fraction of simulations in which every donor was recovered by a cluster.'], index=False)


### S14: real datasets and genotypes
def n_cells(path):
    return len(pd.read_csv(path, header=None))


rows = []
for run, label in [('20220928-IGVF-D0', 'day 0'), ('20220928-IGVF-D3', 'day 3')]:
    rows.append({'Dataset': 'fibroblast (iPSC reprogramming)', 'Library': run, 'Condition': label, 'Donors': 4,
                 'Cells (Cell Ranger ARC)': n_cells(f'{projdir}/mapping/cr_arc/igvf_ref/{run}/outs/filtered_feature_bc_matrix/barcodes.tsv.gz'),
                 'Genotypes': 'Illumina GSA-MD array, imputed on the TOPMed Imputation Server (TOPMed r2)',
                 'Variants for demultiplexing': 'R2 > 0.90', 'Variants for variant consistency': 'R2 > 0.90'})
pools = {'ctrl6h': 6, 'il1b6h': 6, 'pooled_endMT_1': 6, 'pooled_endMT_2': 6, 'pooled_endMT_3': 6, 'pooled_endMT_4': 6, 'pooled_endMT_5': 5}
for run, n in pools.items():
    rows.append({'Dataset': 'aorta (Adelus et al. 2023, GSE228428)', 'Library': run, 'Condition': run, 'Donors': n,
                 'Cells (Cell Ranger ARC)': n_cells(f'{aortadir}/mapping/cr_arc/{run}/outs/filtered_feature_bc_matrix/barcodes.tsv.gz'),
                 'Genotypes': 'imputed array genotypes from GEO GSE228428',
                 'Variants for demultiplexing': 'all imputed variants in the GEO files', 'Variants for variant consistency': 'R2 > 0.90'})
write_table(pd.DataFrame(rows), 'Table_S14_real_datasets', [
    'Real multiplexed 10x Multiome libraries and the genotypes used for genotype-based demultiplexing and variant consistency.',
    'Array name and imputation panel for the fibroblast donors from the imputation job logs; fibroblast demultiplexing R2 filter',
    'from the pipeline scripts (run logs do not record the VCF); aorta demultiplexing used the GEO imputed files without a further',
    'R2 filter (adelus_2023/scripts/demux/regular/A01c2_fix_demux.sh). Confirm before publication.'], index=False)

### S7: simulation variant consistency (exclusive categories), true donor, true singlets; same experiment sets as Fig 6B
varcondir = f'{revdir}/results/varcon_v2'
cats = ['C1', 'C2', 'I1', 'I2']
rows = []
for simset, design, exps in [('cov_doub_test', 'Vary_doublet', [f'{a}_10' for a in [0, 10, 20, 30]]),
                             ('cov_mux_test', 'Vary_num_muxed', [f'{n}_20' for n in [2, 6, 8, 10, 12, 14, 16]])]:
    for exp in exps:
        drop = pd.read_csv(f'{simdir}/{simset}/{exp}/{s}/drop_data_rand.txt', sep='\t', index_col=0, low_memory=False)
        drop = drop[drop['n'] == 1]
        amb = {'gex': (drop['rna_nr_a'] / (drop['rna_nr_a'] + drop['rna_nr_c'])).mean(),
               'atac': ((drop['atac_nr_a'] + drop['atac_nr_ap']) / drop[['atac_nr_c', 'atac_nr_a', 'atac_nr_cp', 'atac_nr_ap']].sum(1)).mean()}
        for mod in ['gex', 'atac']:
            for cov in [0, 10, 20]:
                t = pd.read_csv(f'{varcondir}/{simset}/{exp}/{mod}/truth_cov{cov}.csv', sep='\t', index_col=0)
                tot = t[cats].sum(1)
                t = t[tot > 0]
                rates = t[cats].div(t[cats].sum(1), axis=0)
                rows.append({'Experiment Type': design, 'Experiment': exp, 'Modality': {'gex': 'RNA', 'atac': 'ATAC'}[mod],
                             'SNP coverage threshold (experiment-wide depth >)': cov, 'Nuclei': len(t),
                             **{f'{c} (mean count)': round(t[c].mean(), 2) for c in cats},
                             **{f'{c} rate (mean)': round(rates[c].mean(), 5) for c in cats},
                             'Ambient fraction (simulated, mean)': round(amb[mod], 4)})
write_table(pd.DataFrame(rows), 'Table_S7_varcon_sims', [
    'Variant consistency of simulated nuclei (true singlets, scored against their true donor), higher-coverage simulations:',
    '4 donors at 10% doublets (ambient 0-30%) and 2-16 donors at 20% ambient. C1/C2/I1/I2 are mutually exclusive (Methods);',
    'rates = category / (C1 + C2 + I1 + I2) per nucleus. SNPs kept if their experiment-wide depth exceeds the threshold.',
    'ATAC ambient fractions are as simulated (see Table S2).'], index=False)

### S11: I1 error background and ambient-allele composition (lower-coverage 4-donor simulations, ambient 0-30%)
bg = pd.read_csv(f'{outdir}/S11_work/TableSY_I1_background.tsv', sep='\t')
bg['modality'] = bg['modality'].map({'gex': 'RNA', 'atac': 'ATAC'})
comp = pd.read_csv(f'{outdir}/S11_work/TableSY_ambient_composition.tsv', sep='\t')
fit = pd.read_csv(f'{outdir}/S11_work/TableSY_fit.tsv', sep='\t')
write_table(bg, 'Table_S11_I1_background', [
    'Allele-count composition of true singlets scored against their true donor, pooled over doublet rates (0-30%), by ambient level.',
    'At 0% ambient all I1 alleles come from sequencing, alignment or genotyping error (background). ambient_simulated = mean',
    'ambient fraction actually simulated (ATAC lower than nominal; Table S2). Sheet "composition": native vs ambient allele',
    'composition from a per-nucleus two-component fit (95% bootstrap CIs). Sheet "fit": I1 rate ~ simulated ambient fraction.'],
    index=False, extra={'composition': comp, 'fit': fit})

### S8 / S9: real-data variant consistency per method (current calls, varcon v2 counts; D01a fig7b_rates.csv)
### main sheet = the Fig 7B set (singlets outside the within-modality intersection, SNPs with >= 20 reads); sheet "all_sets" =
### every droplet set D01a computes, incl. published_repro (the submitted S8 values, 2024 calls and counts)
fig7b = pd.read_csv(f'{csvdir}/fig7b_rates.csv')
fig7b['Modality'] = fig7b['mod'].map({'gex': 'RNA', 'atac': 'ATAC'})
cols = {'method': 'Method', 'Modality': 'Modality', 'set': 'Droplet set', 'n_drops': 'Nuclei', 'n_with_counts': 'Nuclei with allele counts',
        'mean_depth': 'Allele counts per nucleus (mean)', **{f'{c}_rate': f'{c} rate (pooled)' for c in cats},
        **{f'{c}_mean_rate': f'{c} rate (per-nucleus mean)' for c in cats}}
for name, ds, label in [('Table_S8_varcon_fibroblast', 'ipsc', 'fibroblast'), ('Table_S9_varcon_aorta', 'aorta', 'aorta')]:
    t = fig7b[fig7b['dataset'] == ds].rename(columns=cols)[list(cols.values())].round(5)
    main = t[t['Droplet set'] == 'outside_inter'].drop(columns='Droplet set')
    write_table(main, name, [
        f'Variant consistency of nuclei assigned by each demultiplexing method in the {label} dataset, RNA and ATAC: singlets of the',
        'method outside the within-modality intersection of all methods (the Fig 7B set), scored against the donor the method assigned,',
        'at SNPs with >= 20 reads. Current calls; imputed genotypes with R2 > 0.90; C1/C2/I1/I2 mutually exclusive (Methods).',
        'Pooled rate = category / (C1 + C2 + I1 + I2) summed over nuclei (the submitted table); per-nucleus mean = mean of per-nucleus rates.',
        'Sheet "all_sets": also all singlets of each method, and published_repro (the submitted values, 2024 calls and counts).'],
        index=False, extra={'all_sets': t})
