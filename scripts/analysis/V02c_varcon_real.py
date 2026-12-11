import os
import sys
import argparse
import numpy as np

sys.path.insert(0, '/u/project/cluo/terencew/claude/demux/revisions/scripts/varcon_fast')
import varcon_fast

### Real-data variant consistency, Methods definition (exclusive categories), fast implementation; see md/VARCON_RERUN.md.
### Genotypes: imputed variants with R2 > 0.90 in both datasets (bcftools filter -e "INFO/R2<=0.90", existing subsets):
###   fibroblast: vcf/pilot_090.vcf.gz (TOPMed r2), fresh pileups from scripts/qsub/V02b_cellsnp_fibroblast.sh
###   aorta: vcf/<pool>.090.vcf.gz (GEO GSE228428 imputed array genotypes), 2023-10-29 pileups (BAMs no longer exist;
###          pileups cover all imputed sites, counting keeps the R2 > 0.90 subset)
### Output: results/varcon_v2/real/<dataset>/<mod>/<sample>/{c1,c2,i1,i2}_df_{0,10,20}.csv (cells x donors)
### usage: python V02c_varcon_real.py --dataset fibroblast|aorta

outbase = '/u/project/cluo/terencew/claude/demux/revisions/results/varcon_v2/real'
fib = '/u/project/cluo/terencew/igvf/pilot/multiome'
aor = '/u/project/cluo/terencew/demux_benchmark/adelus_2023'
mods = ['gex', 'atac']
covs = [0, 10, 20]

### (genotype VCF, donor list, samples) per group; one VCF load per group
groups = {
    'fibroblast': [(f'{fib}/vcf/pilot_090.vcf.gz', f'{fib}/txt/donors.txt', ['20220928-IGVF-D0', '20220928-IGVF-D3'])],
    'aorta': [(f'{aor}/vcf/6H.090.vcf.gz', f'{aor}/txt/donors.txt', ['ctrl6h', 'il1b6h']),
              (f'{aor}/vcf/MT1-3.090.vcf.gz', f'{aor}/txt/MT1-3_donors.txt', ['pooled_endMT_1', 'pooled_endMT_2', 'pooled_endMT_3']),
              (f'{aor}/vcf/MT4.090.vcf.gz', f'{aor}/txt/MT4_donors.txt', ['pooled_endMT_4']),
              (f'{aor}/vcf/MT5.090.vcf.gz', f'{aor}/txt/MT5_donors.txt', ['pooled_endMT_5'])]}
pileups = {'fibroblast': f'{outbase}/pileup/fibroblast/{{mod}}/{{sample}}',
           'aorta': f'{aor}/demux/regular/varcon_cellsnp/{{mod}}/{{sample}}'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dataset', required=True, choices=list(groups))
    args = ap.parse_args()
    for vcf, donor_file, samples in groups[args.dataset]:
        donors = list(np.loadtxt(donor_file, dtype=str, ndmin=1))
        print(f'{args.dataset}: {os.path.basename(vcf)}, {len(donors)} donors, {samples}', flush=True)
        geno = varcon_fast.load_genotypes(vcf, donors)
        print(f'genotypes loaded: {len(geno)} sites', flush=True)
        for sample in samples:
            for mod in mods:
                res = varcon_fast.count(pileups[args.dataset].format(mod=mod, sample=sample), geno, covs,
                                        log=lambda x: print(f'  {sample} {mod}: {x}', flush=True))
                outdir = f'{outbase}/{args.dataset}/{mod}/{sample}'
                os.makedirs(outdir, exist_ok=True)
                for (cat, cov), df in res.items():
                    df.to_csv(f'{outdir}/{cat}_df_{cov}.csv', sep='\t')
    print('done', flush=True)


if __name__ == '__main__':
    main()
