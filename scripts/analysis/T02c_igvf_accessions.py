import json
from typing import Tuple
import os
import re
import pandas as pd

### Table S15: IGVF data portal accessions for the fibroblast dataset (ys1 pilot, 10x Multiome, days 0 and 3).
### One sheet per file type, each listing the D0 and D3 accessions, plus an "overview" sheet of the file sets.
### Source: the portal snapshot written by the igvf/submit tracker (results/tracker/portal_*.json).
### The snapshot is a point-in-time copy; re-pull it before submission so status / controlled_access are current.
### usage: python T02c_igvf_accessions.py

revdir = '/u/project/cluo/terencew/claude/demux/revisions'
subdir = '/u/project/cluo/terencew/claude/igvf/submit'
trackdir = f'{subdir}/results/tracker'
outdir = f'{revdir}/tables/revision_v1'
name = 'Table_S15_igvf_accessions'
os.makedirs(outdir, exist_ok=True)

### the six file sets of the fibroblast dataset: four measurement sets (raw) and two analysis sets (processed)
filesets = {
    'IGVFDS0133QPCD': ('D0', 'snRNA', 'Measurement set'),
    'IGVFDS9566DFFC': ('D0', 'snATAC', 'Measurement set'),
    'IGVFDS1484FCVS': ('D3', 'snRNA', 'Measurement set'),
    'IGVFDS9719SNVI': ('D3', 'snATAC', 'Measurement set'),
    'IGVFDS2979TLFR': ('D0', 'joint', 'Analysis set'),
    'IGVFDS4379YBRX': ('D3', 'joint', 'Analysis set'),
}

### portal content_type -> (sheet name, what the file is)
sheets = {
    'reads': ('FASTQ', 'Raw sequencing reads'),
    'seqspec': ('seqspec', 'Read structure specification for each library'),
    'alignments': ('BAM', 'Cell Ranger ARC alignments; the input to every demultiplexing method'),
    'cell by gene matrix': ('matrix', 'Cell Ranger ARC raw feature-barcode matrix'),
    'fragments': ('fragments', 'Cell Ranger ARC ATAC fragments'),
    'index': ('fragments_index', 'Tabix index of the fragments file'),
    'peaks': ('peaks', 'Cell Ranger ARC ATAC peak calls'),
    'per-barcode quality report': ('per_barcode_metrics', 'Cell Ranger ARC per-barcode QC metrics (Figure S13)'),
    'barcode to donor mapping': ('demultiplexing', 'Barcode-to-donor assignments posted with the IGVF data release (ambimux). '
                                 'These are not the demultiplexing calls benchmarked in this study; those are in the Zenodo deposit.'),
}


def modality(alias: str, default: str) -> str:
    if re.search(r'_snRNA_|_gex_', alias):
        return 'snRNA'
    if re.search(r'_snATAC_|_atac_', alias):
        return 'snATAC'
    return default


def lane_read(alias: str) -> Tuple[str, str]:
    m = re.search(r'_(L\d+)_([IR]\d)$', alias)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r'_(L\d+)_seqspec$', alias)
    if m:
        return m.group(1), ''
    return '', ''


def load_files() -> pd.DataFrame:
    with open(f'{trackdir}/portal_File.json') as fh:
        records = json.load(fh)
    rows = []
    for f in records:
        acc = (f.get('file_set') or {}).get('accession')
        if acc not in filesets:
            continue
        timepoint, mod, kind = filesets[acc]
        alias = (f.get('aliases') or [''])[0]
        lane, read = lane_read(alias)
        rows.append({
            'Timepoint': timepoint,
            'Modality': modality(alias, mod),
            'Lane': lane,
            'Read': read,
            'Accession': f['accession'],
            'File format': f.get('file_format'),
            'Content type': f.get('content_type'),
            'File set': acc,
            'File set type': kind,
            'Controlled access': f.get('controlled_access'),
            'Status': f.get('status'),
            'Alias': alias,
        })
    return pd.DataFrame(rows)


def overview(files: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for acc, (timepoint, mod, kind) in filesets.items():
        sub = files[files['File set'] == acc]
        rows.append({
            'Timepoint': timepoint,
            'Assay': mod,
            'File set type': kind,
            'Accession': acc,
            'Files': len(sub),
            'Content types': ', '.join(sorted(sub['Content type'].unique())),
        })
    out = pd.DataFrame(rows).sort_values(['File set type', 'Timepoint', 'Assay'], ascending=[False, True, True])
    return out.reset_index(drop=True)


files = load_files()
cols = ['Timepoint', 'Modality', 'Lane', 'Read', 'Accession', 'File format', 'File set', 'File set type',
        'Controlled access', 'Status', 'Alias']

description = [
    'IGVF data portal accessions for the fibroblast dataset (days 0 and 3 of the iPSC reprogramming time course, '
    '10x Multiome, four multiplexed donors).',
    'Sheet "overview": the six file sets. Raw reads are in four measurement sets (one per timepoint and modality); '
    'Cell Ranger ARC outputs are in two analysis sets (one per timepoint, each taking both measurement sets as input).',
    'One sheet per file type follows, each listing the day 0 and day 3 accessions.',
    'Sheet "demultiplexing" holds the barcode-to-donor mappings posted with the IGVF data release (ambimux). '
    'They are NOT the demultiplexing calls benchmarked here: ambimux is not one of the nine benchmarked methods, '
    'and the per-droplet calls of every benchmarked method are in the Zenodo deposit.',
    'Controlled access: FASTQs and BAMs are controlled-access; processed files are open.',
    f'Portal snapshot: {trackdir}/portal_File.json. Status values are as of that snapshot and must be re-checked '
    'before publication; files still "in progress" are not yet released to the public.',
]

with pd.ExcelWriter(f'{outdir}/{name}.xlsx', engine='openpyxl') as w:
    ov = overview(files)
    ov.to_excel(w, sheet_name='overview', index=False)
    print('overview', ov.shape, flush=True)
    for content_type, (sheet, what) in sheets.items():
        sub = files[files['Content type'] == content_type][cols]
        sub = sub.sort_values(['Timepoint', 'Modality', 'Lane', 'Read']).reset_index(drop=True)
        if sub.empty:
            print('  (no files)', content_type, flush=True)
            continue
        sub.to_excel(w, sheet_name=sheet, index=False, startrow=2)
        ws = w.sheets[sheet]
        ws.cell(row=1, column=1, value=what)
        print(' ', sheet, sub.shape, flush=True)
    pd.DataFrame({'description': description}).to_excel(w, sheet_name='description', index=False)

### flat CSV copy (all files, one row each) for parity with the other supplementary tables
files.sort_values(['File set type', 'Timepoint', 'Modality', 'Content type', 'Lane', 'Read'],
                  ascending=[False, True, True, True, True, True]).to_csv(f'{outdir}/{name}.csv', index=False)
print('wrote', name, files.shape, flush=True)
