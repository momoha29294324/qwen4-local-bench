#!/usr/bin/env python3
"""Donne le chemin du modèle et les options d'une ligne de kld/candidates.tsv. Usage : resolve.py NOM  -> 2 lignes : modèle, options"""
import os, sys
G = os.path.dirname(os.path.abspath(__file__)); M = os.path.join(G, 'models')
PLE = {'ref': 'ref_q8/engram/Qwen4-35B-A3B-engram-BF16.gguf_file', 'q8': 'ple_q8/engram/Qwen4-35B-A3B-engram-Q8_0.gguf_file',
       'q5_1': 'ple_q5_1/engram/Qwen4-35B-A3B-engram-Q5_1.gguf_file', 'iq4nl': 'ud_iq3_xxs/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00002-of-00002.gguf',
       'mxfp4': 'ple_mxfp4/Qwen4-35B-A3B-engram-MXFP4.gguf', 'sq2': 'ple_sq2/Qwen4-35B-A3B-engram-SignedQ2_0.gguf', 'q1': 'ple_q1/Qwen4-35B-A3B-PLE-Q1_0.gguf',
       # session 2 : tables du dossier engram/ d'Unsloth
       'bf16': 'ple_bf16/engram/Qwen4-35B-A3B-engram-BF16.gguf_file', 'e_iq4nl': 'ple_iq4nl/engram/Qwen4-35B-A3B-engram-IQ4_NL.gguf_file'}
CANDS = os.environ.get('CANDS', os.path.join(G, 'kld', 'candidates.tsv'))   # session 2 : CANDS=kld/candidates2.tsv
for l in open(CANDS if os.path.isabs(CANDS) else os.path.join(G, CANDS)):
    if l.startswith('#') or not l.strip(): continue
    name, model, opts = (l.rstrip('\n').split('\t') + [''])[:3]
    if name == sys.argv[1]:
        for k, v in PLE.items(): opts = opts.replace('{' + k + '}', os.path.join(M, v))
        print(os.path.join(M, model)); print(opts); sys.exit(0)
sys.exit('inconnu : ' + sys.argv[1])
