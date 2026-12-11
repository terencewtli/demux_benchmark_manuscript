# Reviewer 2 public (3): ambisim compute requirements.
# Parses ambisim run logs for read counts and the wall time of the ambisim call (first `time` result after the
# "num. RNA reads" line), and joins peak virtual memory from SGE accounting.
#  - paper: run_cov_doub_test (job 2210367, 4 donors; task 5 was killed and rerun as job 2222765.1)
#  - pool_design: ambisim_final (8 donors) and ambisim_n16 (16 donors), Sept 2026, same template and settings
# Usage: python scripts/T01d_ambisim_runtime.py [outdir]
import glob
import re
import subprocess
import sys

import pandas as pd

acctdir = '/u/systems/UGE8.6.4/hoffman2/common'
outdir = sys.argv[1] if len(sys.argv) > 1 else '/u/project/cluo/terencew/claude/demux/revisions/results/T01d_ambisim_runtime'
paperlog = '/u/project/cluo/terencew/igvf/pilot/multiome/scripts/ambient/ambisim/run_cov_doub_test/logs'
pdlog = '/u/project/cluo/terencew/claude/project_ideas/pool_design'
sources = [
    ('paper (4 donors)', f'{paperlog}/A01a_run_wrapper.2210367.*', ['accounting-2024-03', 'accounting-2024-04']),
    ('paper (4 donors)', f'{paperlog}/A01a_run_wrapper.2222765.*', ['accounting-2024-03', 'accounting-2024-04']),
    ('pool_design (8 donors)', f'{pdlog}/ambisim_final/logs/A01a_run_simulation.*', ['accounting-2026-09', 'accounting']),
    ('pool_design (16 donors)', f'{pdlog}/ambisim_n16/logs/A01a_*', ['accounting-2026-09', 'accounting']),
]


def minutes(s):
    m, sec = re.match(r'(\d+)m([\d.]+)s', s).groups()
    return int(m) + float(sec) / 60


acct_cache = {}


def maxvmem(job, task, files):
    for fn in files:
        key = (fn, job)
        if key not in acct_cache:
            out = subprocess.run(['qacct', '-f', f'{acctdir}/{fn}', '-j', job], capture_output=True, text=True).stdout
            d = {}
            for block in out.split('=' * 62):
                t = re.search(r'^taskid\s+(\d+)', block, re.M)
                v = re.search(r'^maxvmem\s+([\d.]+)([GM])', block, re.M)
                if t and v:
                    d[int(t.group(1))] = float(v.group(1)) / (1024 if v.group(2) == 'M' else 1)
            acct_cache[key] = d
        if task in acct_cache[key]:
            return acct_cache[key][task]
    return None


rows = []
for label, pattern, accts in sources:
    for f in sorted(glob.glob(pattern)):
        parts = f.split('.')
        job, task = parts[-2], int(parts[-1])
        txt = open(f, errors='replace').read()
        reads = re.search(r'num\. RNA reads = (\d+), num\. ATAC reads = (\d+)', txt)
        if not reads or 'Killed' in txt:
            continue
        after = txt[reads.end():]
        t = re.search(r'^real\t(\S+)', after, re.M)
        if not t:
            continue
        rows.append(dict(source=label, log=f.split('/')[-1], rna_reads=int(reads.group(1)),
                         atac_reads=int(reads.group(2)), ambisim_min=minutes(t.group(1)),
                         maxvmem_gb=maxvmem(job, task, accts)))
runs = pd.DataFrame(rows)
runs['reads_total_M'] = (runs.rna_reads + runs.atac_reads) / 1e6
runs['M_reads_per_min'] = runs.reads_total_M / runs.ambisim_min
runs.to_csv(f'{outdir}/ambisim_runs.tsv', sep='\t', index=False)
summ = runs.groupby('source').agg(runs=('log', 'size'), reads_M_median=('reads_total_M', 'median'),
                                  minutes_median=('ambisim_min', 'median'), minutes_min=('ambisim_min', 'min'),
                                  minutes_max=('ambisim_min', 'max'), maxvmem_gb_median=('maxvmem_gb', 'median'),
                                  maxvmem_gb_max=('maxvmem_gb', 'max'), M_reads_per_min=('M_reads_per_min', 'median'))
summ.to_csv(f'{outdir}/ambisim_runtime_summary.tsv', sep='\t')
print(summ.round(2).to_string())
