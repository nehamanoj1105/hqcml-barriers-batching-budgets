"""Revision v2: assemble the authoritative Experiment 3 quantum raw file.
VQC rows: unchanged from v1 (results/raw_v1_original/exp3_quantum.jsonl).
QKM rows: re-executed with stratified subsampling (results/raw/exp3_qkm_v2.jsonl).
Output: results/raw/exp3_quantum_v2.jsonl (+ a provenance column)."""
import os, json
import pandas as pd
ROOT = os.path.join(os.path.dirname(__file__), '..'); RAW = os.path.join(ROOT, 'results', 'raw')
v1 = pd.read_json(os.path.join(ROOT, 'results', 'raw_v1_original', 'exp3_quantum.jsonl'), lines=True)
qk = pd.read_json(os.path.join(RAW, 'exp3_qkm_v2.jsonl'), lines=True)
vqc = v1[v1.model != 'qkm'].assign(provenance='v1_unchanged')
qk = qk.assign(provenance='v2_reexecuted_stratified')
n_old = (v1.model == 'qkm').sum()
assert len(qk) == n_old, (len(qk), n_old)
out = pd.concat([vqc, qk], ignore_index=True)
with open(os.path.join(RAW, 'exp3_quantum_v2.jsonl'), 'w') as f:
    for r in out.to_dict(orient='records'):
        f.write(json.dumps(r, default=float) + '\n')
print('VQC rows', len(vqc), 'QKM rows', len(qk))
