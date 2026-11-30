#!/usr/bin/env python3
"""Build a ~1.1 MB structured-abstract corpus from the PubMed RCT dump.

Filtered to the five subject areas the BME 574 projects already used:
imaging, ECG, EEG, blood-cell counts, and machine learning in medicine.

Usage:  python3 build_fixture.py <raw_dir> <out.txt> <out_manifest.csv>
"""
import re
import sys
import unicodedata
from collections import Counter

RAW, OUT, MAN = sys.argv[1], sys.argv[2], sys.argv[3]
TARGET_CHARS = 1_115_394          # tiny-shakespeare, exactly

SECTIONS = ['BACKGROUND', 'OBJECTIVE', 'METHODS', 'RESULTS', 'CONCLUSIONS']

TOPICS = {
    'imaging': r'\b(MRI|magnetic resonance|CT scan|computed tomograph\w*|ultrasound|'
               r'sonograph\w*|radiograph\w*|X-ray|tomograph\w*|echocardiograph\w*|'
               r'PET scan|imaging)\b',
    'ecg': r'\b(ECG|EKG|electrocardiogra\w*|QT interval|QTc|arrhythmi\w*|'
           r'heart rate variability|atrial fibrillation|sinus rhythm)\b',
    'eeg': r'\b(EEG|electroencephalogra\w*|seizure\w*|epilep\w*|'
           r'evoked potential\w*|polysomnograph\w*|sleep stage\w*)\b',
    'blood': r'\b(leukocyte\w*|leucocyte\w*|neutrophil\w*|lymphocyte\w*|monocyte\w*|'
             r'eosinophil\w*|basophil\w*|platelet\w*|h[ae]moglobin|'
             r'blood count|erythrocyte\w*|white cell\w*)\b',
    'ml': r'\b(machine learning|deep learning|neural network\w*|classifier\w*|'
          r'random forest|support vector|predictive model\w*|algorithm\w*|'
          r'logistic regression|area under the curve|AUC|ROC curve)\b',
}
TOPIC_RE = {k: re.compile(v, re.I) for k, v in TOPICS.items()}


def detokenize(s):
    """Undo the dataset's whitespace tokenisation."""
    s = s.replace(' ', ' ')
    s = re.sub(r'\s+([,;:.!?%])', r'\1', s)          # ' ,' -> ','
    s = re.sub(r'\(\s+', '(', s)                      # '( ' -> '('
    s = re.sub(r'\s+\)', ')', s)                      # ' )' -> ')'
    s = re.sub(r'\[\s+', '[', s)
    s = re.sub(r'\s+\]', ']', s)
    s = re.sub(r'(\d)\.(\s+)(\d)', r'\1.\3', s)       # '18 .0' -> '18.0'
    s = re.sub(r"\s+'s\b", "'s", s)
    s = re.sub(r'\s*/\s*', '/', s)
    s = re.sub(r'\s{2,}', ' ', s)
    return s.strip()


GREEK = {'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta',
         'κ': 'kappa', 'λ': 'lambda', 'σ': 'sigma', 'χ': 'chi',
         'ω': 'omega', 'τ': 'tau', 'θ': 'theta'}


def asciify(s):
    """Keep the character vocabulary small and predictable."""
    for g, name in GREEK.items():
        s = s.replace(g, name)
    s = (s.replace('‘', "'").replace('’', "'").replace('`', "'")
          .replace('“', '"').replace('”', '"')
          .replace('–', '-').replace('—', '-')
          .replace('±', '+/-').replace('≥', '>=').replace('≤', '<=')
          .replace('µ', 'u').replace('μ', 'u').replace('°', ' deg '))
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if ord(c) < 128)
    s = re.sub(r'\s{2,}', ' ', s)
    return s


def read_abstracts(path):
    """Yield (pmid, [(label, sentence), ...])."""
    pmid, rows = None, []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.rstrip('\n')
            if line.startswith('###'):
                if pmid and rows:
                    yield pmid, rows
                pmid, rows = line[3:].strip(), []
            elif '\t' in line:
                label, sent = line.split('\t', 1)
                if label in SECTIONS:
                    rows.append((label, sent))
    if pmid and rows:
        yield pmid, rows


def render(rows):
    """Group consecutive sentences under their section heading."""
    out, order = [], []
    merged = {}
    for label, sent in rows:
        if label not in merged:
            merged[label] = []
            order.append(label)
        merged[label].append(detokenize(sent))
    for label in order:
        body = ' '.join(merged[label])
        body = asciify(body)
        if body:
            out.append(label + '\n' + body)
    return '\n\n'.join(out)


def main():
    seen, records = set(), []
    counts = Counter()
    for split in ('train', 'dev', 'test'):
        for pmid, rows in read_abstracts(f'{RAW}/{split}.txt'):
            if pmid in seen:
                continue
            seen.add(pmid)
            labels = [l for l, _ in rows]
            # require a real structure: at least methods + results + conclusions
            if not {'METHODS', 'RESULTS', 'CONCLUSIONS'} <= set(labels):
                continue
            body = render(rows)
            if not (600 <= len(body) <= 2600):
                continue
            hits = [t for t, rx in TOPIC_RE.items() if rx.search(body)]
            if not hits:
                continue
            records.append((pmid, hits, body))
            for h in hits:
                counts[h] += 1

    # Drop records that carry a character almost nothing else uses. A char-level
    # model spends an embedding row on every symbol in the vocabulary, and a
    # symbol seen five times in a megabyte is a row it can never learn.
    charcount = Counter()
    for _, _, body in records:
        charcount.update(body)
    rare = {ch for ch, n in charcount.items() if n < 30}
    if rare:
        print('dropping rare characters: %r' % ''.join(sorted(rare)))
        records = [r for r in records if not (set(r[2]) & rare)]
        print('records after rare-character drop: %d' % len(records))

    # interleave topics so train/val splits both see every subject area
    by_topic = {t: [] for t in TOPICS}
    for rec in records:
        by_topic[rec[1][0]].append(rec)
    ordered, i = [], 0
    while any(by_topic.values()):
        for t in TOPICS:
            if by_topic[t]:
                ordered.append(by_topic[t].pop())
        i += 1

    def select(pool):
        chunks, total, kept = [], 0, []
        for pmid, hits, body in pool:
            rec = '=== ABSTRACT ===\n' + body + '\n\n'
            if total + len(rec) > TARGET_CHARS:
                continue
            chunks.append(rec)
            kept.append((pmid, hits, len(body)))
            total += len(rec)
        return ''.join(chunks), kept

    # Re-apply the rare-character rule to the selection itself, topping the
    # corpus back up each time, until every surviving symbol is common enough
    # for the model to have a chance of learning it.
    for _ in range(8):
        text, kept = select(ordered)
        cc = Counter(text)
        rare2 = {ch for ch, n in cc.items() if n < 20}
        if not rare2:
            break
        print('selection pass: dropping %r' % ''.join(sorted(rare2)))
        ordered = [r for r in ordered if not (set(r[2]) & rare2)]
    with open(OUT, 'w', encoding='utf-8') as fh:
        fh.write(text)
    with open(MAN, 'w', encoding='utf-8') as fh:
        fh.write('pmid,topics,chars\n')
        for pmid, hits, n in kept:
            fh.write('%s,%s,%d\n' % (pmid, '|'.join(hits), n))

    vocab = sorted(set(text))
    print('abstracts matched : %d' % len(records))
    print('abstracts kept    : %d' % len(kept))
    print('characters        : %d  (shakespeare %d)' % (len(text), TARGET_CHARS))
    print('vocab size        : %d' % len(vocab))
    print('vocab             : %r' % ''.join(vocab))
    print('topic counts (all matches, abstracts may match several):')
    for t, c in counts.most_common():
        print('   %-8s %5d' % (t, c))
    kc = Counter(h for _, hs, _ in kept for h in hs)
    print('topic counts (kept):')
    for t, c in kc.most_common():
        print('   %-8s %5d' % (t, c))


main()
