# -*- coding: utf-8 -*-
"""取 Fig 2 所需数据并落盘：TECR/对照蛋白（蛋白层）、TECR mRNA、MSI 状态
输出：fig2_data.csv
"""
import csv, json, os, urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
API = 'https://www.cbioportal.org/api'
STUDY = 'coad_cptac_2019'
PROT = f'{STUDY}_protein_quantification'
MRNA = f'{STUDY}_rna_seq_v2_mrna'

GENES = {'TECR': 9524, 'CEACAM5': 1048, 'TGFBI': 7045,
         'GAPDH': 2597, 'ACTB': 60, 'MMP7': 4316}


def post(path, payload):
    req = urllib.request.Request(API + path,
                                 data=json.dumps(payload).encode('utf-8'),
                                 headers={'Content-Type': 'application/json',
                                          'Accept': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode('utf-8'))


def get(path):
    req = urllib.request.Request(API + path, headers={'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode('utf-8'))


# 蛋白
rows = post(f'/molecular-profiles/{PROT}/molecular-data/fetch?projection=SUMMARY',
            {'entrezGeneIds': list(GENES.values()), 'sampleListId': f'{STUDY}_all'})
eid2name = {v: k for k, v in GENES.items()}
prot = {}
for r in rows:
    g = eid2name.get(r['entrezGeneId'])
    if g and r.get('value') is not None:
        prot.setdefault(r['sampleId'], {})[g] = r['value']

# mRNA
mrows = post(f'/molecular-profiles/{MRNA}/molecular-data/fetch?projection=SUMMARY',
             {'entrezGeneIds': [9524], 'sampleListId': f'{STUDY}_all'})
mrna = {r['sampleId']: r['value'] for r in mrows if r.get('value') is not None}

# MSI
clin = get(f'/studies/{STUDY}/clinical-data?clinicalDataType=SAMPLE&projection=SUMMARY')
msi = {c['sampleId']: c['value'] for c in clin if c['clinicalAttributeId'] == 'MSI_STATUS'}

samples = sorted(prot)
out = os.path.join(BASE, 'fig2_data.csv')
with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['sampleId'] + list(GENES.keys()) + ['TECR_mrna', 'MSI'])
    for s in samples:
        w.writerow([s] + [prot[s].get(g, '') for g in GENES] +
                   [mrna.get(s, ''), msi.get(s, '')])
print('samples =', len(samples), '| 有 mRNA =', sum(1 for s in samples if s in mrna))
print('MSI 分布:', {v: sum(1 for s in samples if msi.get(s) == v) for v in set(msi.values())})
print('written:', out)
