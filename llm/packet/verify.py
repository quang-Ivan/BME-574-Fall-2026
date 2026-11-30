#!/usr/bin/env python3
"""Cross-check every number quoted in the packet against the real artefacts."""
import os
import re
import subprocess
import sys

ROOT = '/home/claude/work/llm'
PACKET = os.path.join(ROOT, 'packet')
fails, checks = [], 0


def ck(desc, ok, detail=''):
    global checks
    checks += 1
    if not ok:
        fails.append('%s  %s' % (desc, detail))


docs = {}
for name in ('INSTRUCTIONS.md', 'A6_SPEC.md', 'RESULTS.md', 'PRIMER.md'):
    docs[name] = open(os.path.join(ROOT, 'materials', name), encoding='utf-8').read()
import glob as _glob
for _g in sorted(_glob.glob(os.path.join(ROOT, 'materials', 'groups', '*.md'))):
    docs['groups/' + os.path.basename(_g)] = open(_g, encoding='utf-8').read()
ALL = '\n'.join(docs.values())

# ---- corpus facts --------------------------------------------------------
corpus = open(os.path.join(PACKET, 'bme_abstracts/input.txt'), encoding='utf-8').read()
ck('corpus length 1,115,181', len(corpus) == 1115181, len(corpus))
ck('records 610', corpus.count('=== ABSTRACT ===') == 610,
   corpus.count('=== ABSTRACT ==='))
ck('vocab 81', len(set(corpus)) == 81, len(set(corpus)))
ck('shakespeare 1,115,394 quoted', '1,115,394' in ALL)
ck('corpus size quoted', '1,115,181' in ALL)

man = open(os.path.join(PACKET, 'bme_abstracts/corpus_manifest.csv'),
           encoding='utf-8').read().strip().split('\n')
ck('manifest rows == records', len(man) - 1 == 610, len(man) - 1)

topics = {}
for row in man[1:]:
    t = row.split(',')[1].split('|')[0]
    topics[t] = topics.get(t, 0) + 1
for t, n in topics.items():
    ck('topic count %s=%d quoted' % (t, n), str(n) in ALL, '%s=%d' % (t, n))

# ---- training logs -------------------------------------------------------
STEP = re.compile(r'^step (\d+): train loss ([\d.]+), val loss ([\d.]+)', re.M)
for log, label in (('train_small.log', '2500'), ('train_5000.log', '5000')):
    rows = STEP.findall(open(os.path.join(ROOT, log), encoding='utf-8').read())
    rows = [(int(a), float(b), float(c)) for a, b, c in rows]
    for s, t, v in rows:
        if label == '2500' or (s >= 2500 and s % 500 == 0) or s == 4750:
            ck('%s log step %d train %.4f in docs' % (label, s, t),
               ('%.4f' % t) in ALL, '%.4f' % t)
            ck('%s log step %d val %.4f in docs' % (label, s, v),
               ('%.4f' % v) in ALL, '%.4f' % v)
    best = min(rows, key=lambda r: r[2])
    if label == '5000':
        ck('best val at step 4750', best[0] == 4750, best[0])
        ck('best val 1.2097', abs(best[2] - 1.2097) < 1e-9, best[2])
        ck('turn-up quoted', '4,750' in ALL)
        ck('final val 1.2158 > best', rows[-1][2] > best[2],
           '%.4f vs %.4f' % (rows[-1][2], best[2]))

# ---- ln(vocab) -----------------------------------------------------------
import math
ck('ln(81)=4.3944', abs(math.log(81) - 4.3944) < 1e-4, math.log(81))
ck('4.394 quoted', '4.394' in ALL)
ck('step-0 loss 4.4236 quoted', '4.4236' in ALL)

# ---- evaluator numbers ---------------------------------------------------
os.chdir(os.path.join(ROOT, 'nanoGPT'))
for samples, label in (('samples_2500.txt', '2500'), ('samples_5000.txt', '5000')):
    out = subprocess.run([sys.executable, '-I', 'evaluate_samples.py',
                          '--corpus', 'data/bme_abstracts/input.txt',
                          '--samples', samples, '--self-test'],
                         capture_output=True, text=True).stdout
    gen = out.split('== GENERATED SAMPLES ==')[1]
    for m in re.finditer(r'(\S[^%]*?)\s+([\d.]+)%\s+\((\d+)/(\d+)', gen):
        label_txt, p, a, b = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        ck('%s %s %s%% (%s/%s) in docs' % (label, label_txt, p, a, b),
           ('%s/%s' % (a, b)) in ALL or label_txt.startswith('records'),
           '%s %s/%s' % (label_txt, a, b))
    if label == '2500':
        # Inverse direction, which is the one that matters: every fraction the
        # documents quote must actually appear in the evaluator's output.
        out5 = subprocess.run([sys.executable, '-I', 'evaluate_samples.py',
                               '--corpus', 'data/bme_abstracts/input.txt',
                               '--samples', 'samples_5000.txt', '--self-test'],
                              capture_output=True, text=True).stdout
        measured = set(re.findall(r'\((\d+/\d+)', out + out5))
        globals()['MEASURED'] = measured
        for name, doc in docs.items():
            for frac in re.findall(r'\((\d+/\d+)\)', doc):
                ck('%s quotes (%s) which is measured' % (name, frac),
                   frac in measured, frac)

# ---- word-form claims in the spec ("33 times out of 33") -----------------
os.chdir(ROOT)
WORDY = re.compile(r'(?<![$\\w])(\d+)\s+(?:times|abstracts)?\s*out of\s+(\d+)'
                   r'|(?<![$\\w])(\d+)\s+of\s+(\d+)\b')
for name, doc in docs.items():
    for m in WORDY.finditer(doc):
        a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        ctx = doc[max(0, m.start() - 2):m.end() + 8]
        if '$' in ctx or '\u00d7' in ctx or 'x' in ctx[len(ctx) - 8:]:
            continue                      # "$48 of 8xH100" is not a fraction
        ck('%s word-form claim %s/%s is measured' % (name, a, b),
           '%s/%s' % (a, b) in MEASURED, '%s/%s' % (a, b))

# ---- gzip baseline -------------------------------------------------------
import gzip as _gz
_raw = open(os.path.join(PACKET, 'bme_abstracts/input.txt'), 'rb').read()
_bits = 8 * len(_gz.compress(_raw, 9)) / len(_raw)
ck('gzip 2.623 bits/char', abs(_bits - 2.623) < 0.002, '%.4f' % _bits)
ck('gzip figure quoted', '2.623' in ALL)
for nats, bits in ((1.3503, 1.948), (1.2097, 1.745)):
    ck('%.4f nats -> %.3f bits' % (nats, bits),
       abs(nats / math.log(2) - bits) < 0.001, '%.4f' % (nats / math.log(2)))
    ck('%.3f bits quoted' % bits, ('%.3f' % bits) in ALL)

# ---- primer and brief teaching numbers ----------------------------------
PRIMER = docs['PRIMER.md']
G = {k: v for k, v in docs.items() if k.startswith('groups/')}
GALL = '\n'.join(G.values())

# loss -> probability
for nats, prob in ((4.4236, 0.012), (1.3503, 0.259), (1.2097, 0.298)):
    ck('exp(-%.4f) = %.3f' % (nats, prob), abs(math.exp(-nats) - prob) < 0.001,
       '%.4f' % math.exp(-nats))
    ck('%.3f quoted in primer' % prob, ('%.3f' % prob) in PRIMER)

# corpus-derived structure figures
_txt = open(os.path.join(PACKET, 'bme_abstracts/input.txt'), encoding='utf-8').read()
_recs = [r for r in _txt.split('=== ABSTRACT ===') if r.strip()]
_perrec = len(_txt) / len(_recs)
ck('chars per record 1828', abs(_perrec - 1828.2) < 1.0, '%.1f' % _perrec)
ck('1,828 quoted', '1,828' in PRIMER and '1,828' in GALL)
ck('192/record = 10.5%', abs(100 * 192 / _perrec - 10.5) < 0.1, '%.2f' % (100*192/_perrec))

_heads = [m.start() for m in re.finditer(
    r'\n(BACKGROUND|OBJECTIVE|METHODS|RESULTS|CONCLUSIONS)\n', _txt)]
_gaps = [b - a for a, b in zip(_heads, _heads[1:]) if 0 < b - a < 5000]
_mean = sum(_gaps) / len(_gaps)
ck('mean heading gap 436', abs(_mean - 436) < 1.5, '%.1f' % _mean)
ck('436 quoted', '436' in PRIMER and '436' in GALL)
VIS = {64: 0.3, 128: 3.2, 192: 12.0, 256: 25.5, 384: 49.6, 512: 67.6, 768: 90.3}
for bs, want in VIS.items():
    got = 100 * sum(1 for g in _gaps if g <= bs) / len(_gaps)
    ck('visibility at block %d = %.1f%%' % (bs, want), abs(got - want) < 0.1, '%.2f' % got)
    ck('%.1f%% quoted' % want, ('%.1f' % want) in PRIMER)

# sentence length
_sents = [x for x in re.split(r'(?<=[.])\s+', ' '.join(r.strip() for r in _recs))
          if 20 < len(x) < 1000]
_ms = sum(len(x) for x in _sents) / len(_sents)
ck('mean sentence 149', abs(_ms - 149) < 1.0, '%.1f' % _ms)
ck('149 quoted', '149' in PRIMER)
ck('192 = 1.3 sentences', abs(192 / _ms - 1.3) < 0.05, '%.2f' % (192 / _ms))

# BPE figures (vocabulary vendored locally; students fetch their own)
ck('229,269 BPE tokens quoted', '229,269' in PRIMER and '229,269' in GALL)
ck('4.86 chars/token quoted', '4.86' in PRIMER and '4.86' in GALL)
ck('1115181/229269 = 4.86', abs(1115181 / 229269 - 4.86) < 0.005,
   '%.4f' % (1115181 / 229269))
ck('192 BPE tokens ~ 934 chars', abs(192 * 1115181 / 229269 - 934) < 2,
   '%.0f' % (192 * 1115181 / 229269))
ck('934 quoted', '934' in PRIMER and '934' in GALL)
for word, n in (('thrombocytopenia', 7), ('echocardiography', 5),
                ('dermatofibroma', 4), ('neutrophil', 3)):
    ck('%s token count in docs' % word, word in PRIMER and word in GALL)

# compression
for b, byts in ((2.623, 365671), (1.948, 271556), (1.745, 243280)):
    # the quoted byte figure comes from the exact rate; recomputing it from the
    # 3-decimal bits/char is good to about +/-140 bytes, so allow that
    ck('%.3f bits -> %s bytes' % (b, format(byts, ',')),
       abs(b * len(_txt) / 8 - byts) < 150, '%.0f' % (b * len(_txt) / 8))
    ck('%s bytes quoted' % format(byts, ','), format(byts, ',') in PRIMER)

# every brief has the required sections
for name, doc in G.items():
    for heading in ('The trap', 'Where you have freedom', 'Minimum viable result'):
        ck('%s has "%s"' % (name, heading), heading.lower() in doc.lower(), heading)

# ---- packet completeness -------------------------------------------------
want = ['INSTRUCTIONS.md', 'A6_SPEC.md', 'RESULTS.md', 'PRIMER.md',
        'UV_SETUP.md', 'pyproject.toml', 'loss_curve.png',
        'groups/GROUP_1_DATA.md', 'groups/GROUP_2_TOKENISATION.md',
        'groups/GROUP_3_CONTEXT.md', 'groups/GROUP_4_SCALE.md',
        'groups/GROUP_5_PRIVACY.md', 'groups/GROUP_6_MEASUREMENT.md',
        'generate.py', 'evaluate_samples.py', 'make_bme_corpus.py',
        'train_bme_abstracts.py', 'build_corpus_from_pubmedrct.py',
        'bme_abstracts/input.txt', 'bme_abstracts/prepare.py',
        'bme_abstracts/corpus_manifest.csv',
        'reference_run/train_2500.log', 'reference_run/train_5000.log',
        'reference_run/samples_2500_labelled.txt',
        'reference_run/samples_5000_labelled.txt']
for w in want:
    ck('packet has %s' % w, os.path.exists(os.path.join(PACKET, w)), w)

# ---- scripts compile -----------------------------------------------------
for s in ('generate.py', 'evaluate_samples.py', 'make_bme_corpus.py',
          'build_corpus_from_pubmedrct.py', 'bme_abstracts/prepare.py'):
    r = subprocess.run([sys.executable, '-m', 'py_compile',
                        os.path.join(PACKET, s)], capture_output=True)
    ck('compiles %s' % s, r.returncode == 0, r.stderr.decode()[:200])

print('%d checks, %d failures' % (checks, len(fails)))
for f in fails:
    print('  FAIL  ' + f)
sys.exit(1 if fails else 0)
