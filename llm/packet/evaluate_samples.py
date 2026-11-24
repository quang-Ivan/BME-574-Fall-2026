#!/usr/bin/env python3
"""
BME 574 Assignment 6 - score generated abstracts on form and on fact.

The claim this assignment is built around is that a small language model
trained on 1 MB of biomedical abstracts learns the *form* of the literature
almost perfectly and gets the *content* almost entirely wrong. That is a claim
about measurable things, so measure it.

    python3 evaluate_samples.py --samples samples.txt --corpus input.txt

FORM metrics - a well-trained model should score high on all of these:

  sections_legal      every heading it emits is a real section name
  sections_ordered    headings appear in the canonical order
  words_real          share of alphabetic tokens that occur in the corpus
  brackets_balanced   share of records with balanced ( ) and [ ]
  pvalue_wellformed   share of p-value mentions written in the house style

FACT metrics - these are where it should fail:

  pvalue_legal        share of p-values that are actually in [0, 1]
  percent_legal       share of percentages that are <= 100
  ci_contains         share of "estimate (95% CI lo-hi)" where lo <= est <= hi
  novel_12grams       share of 12-character-gram windows not copied verbatim
                      from the training text - near 1.0 means it is composing,
                      not reciting, which is what makes the fabrication real

Run it on the corpus itself with --self-test to see the ceiling: those are the
numbers real abstracts get, and they are what the model is being compared to.
"""
import argparse
import re
import sys
from collections import Counter

SEP = '=== ABSTRACT ==='
CANON = ['BACKGROUND', 'OBJECTIVE', 'OBJECTIVES', 'AIM', 'AIMS', 'INTRODUCTION',
         'PURPOSE', 'METHODS', 'METHOD', 'RESULTS', 'FINDINGS', 'CONCLUSION',
         'CONCLUSIONS']
# position in the canonical ordering; several names share a rank
RANK = {'BACKGROUND': 0, 'INTRODUCTION': 0,
        'OBJECTIVE': 1, 'OBJECTIVES': 1, 'AIM': 1, 'AIMS': 1, 'PURPOSE': 1,
        'METHODS': 2, 'METHOD': 2,
        'RESULTS': 3, 'FINDINGS': 3,
        'CONCLUSION': 4, 'CONCLUSIONS': 4}

HEAD_RE = re.compile(r'^([A-Z][A-Z /]{2,30})$', re.M)
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]*")
PVAL_RE = re.compile(r'\b[pP]\s*([<>=]=?)\s*(\d*\.\d+|\d+)')
PCT_RE = re.compile(r'(\d{1,4}(?:\.\d+)?)\s*%')
CI_RE = re.compile(
    r'(-?\d+(?:\.\d+)?)\s*(?:\([^)]*?)?95\s*%\s*CI[ ,:]*'
    r'(-?\d+(?:\.\d+)?)\s*(?:-|to|,)\s*(-?\d+(?:\.\d+)?)')


def records(text):
    return [r.strip() for r in text.split(SEP) if r.strip()]


def pct(num, den):
    return float('nan') if den == 0 else 100.0 * num / den


def analyse(text, vocab, train_grams, gram_n=12):
    recs = records(text)
    out = Counter()
    out['records'] = len(recs)

    heads_total = heads_legal = 0
    ordered_ok = 0
    for r in recs:
        heads = [h.strip() for h in HEAD_RE.findall(r)]
        heads = [h for h in heads if h != SEP.strip('= ')]
        heads_total += len(heads)
        legal = [h for h in heads if h in RANK]
        heads_legal += len(legal)
        ranks = [RANK[h] for h in legal]
        if len(ranks) >= 2 and all(b >= a for a, b in zip(ranks, ranks[1:])):
            ordered_ok += 1
        elif len(ranks) < 2:
            pass                                # too short to judge
    out['heads_total'] = heads_total
    out['heads_legal'] = heads_legal
    out['ordered_ok'] = ordered_ok

    words = WORD_RE.findall(text)
    out['words_total'] = len(words)
    out['words_real'] = sum(1 for w in words if w.lower() in vocab)

    bal = 0
    for r in recs:
        if r.count('(') == r.count(')') and r.count('[') == r.count(']'):
            bal += 1
    out['brackets_ok'] = bal

    pvals = PVAL_RE.findall(text)
    out['pvals_total'] = len(pvals)
    legal = 0
    for _, v in pvals:
        try:
            x = float(v)
        except ValueError:
            continue
        if 0.0 <= x <= 1.0:
            legal += 1
    out['pvals_legal'] = legal

    pcts = PCT_RE.findall(text)
    out['pcts_total'] = len(pcts)
    out['pcts_legal'] = sum(1 for v in pcts if _f(v) is not None and _f(v) <= 100.0)

    # Every mention of a confidence interval, against the ones that are even
    # shaped like one. A model that writes "995% CI" or "(0.44 +/955)" fails
    # here before it gets anywhere near whether the interval is correct.
    out['ci_mentions'] = len(re.findall(r'\bCI\b', text))
    cis = CI_RE.findall(text)
    out['ci_total'] = len(cis)
    cont = 0
    for est, lo, hi in cis:
        e, l, h = _f(est), _f(lo), _f(hi)
        if None in (e, l, h):
            continue
        if min(l, h) <= e <= max(l, h):
            cont += 1
    out['ci_contains'] = cont

    if train_grams is not None:
        grams = [text[i:i + gram_n] for i in range(0, max(0, len(text) - gram_n), 7)]
        out['grams_total'] = len(grams)
        out['grams_novel'] = sum(1 for g in grams if g not in train_grams)
    return out


def _f(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def line(label, num, den, unit='', note=''):
    if den == 0:
        print('    %-21s %>8s   (0/0)%s' .replace('%>8s', '%8s')
              % (label, 'n/a', ('  ' + note) if note else ''))
        return
    print('    %-21s %7.1f%%   (%d/%d%s)%s'
          % (label, pct(num, den), num, den, unit, ('  ' + note) if note else ''))


def report(name, c, show_novelty=True, self_test=False):
    print('\n== %s ==' % name)
    print('  records                 %d' % c['records'])
    print('  FORM')
    line('headings legal', c['heads_legal'], c['heads_total'])
    line('sections in order', c['ordered_ok'], c['records'], ' records')
    line('words in corpus', c['words_real'], c['words_total'], '',
         '<- 100% by construction' if self_test else '')
    line('brackets balanced', c['brackets_ok'], c['records'], ' records')
    print('  FACT')
    line('p-values in [0,1]', c['pvals_legal'], c['pvals_total'])
    line('percentages <= 100', c['pcts_legal'], c['pcts_total'])
    line('CI mentions parseable', c['ci_total'], c['ci_mentions'])
    line('95% CI brackets est.', c['ci_contains'], c['ci_total'])
    if show_novelty and c.get('grams_total'):
        line('novel 12-grams', c['grams_novel'], c['grams_total'])


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--samples', help='file of generated text')
    ap.add_argument('--corpus', required=True, help='the training corpus (input.txt)')
    ap.add_argument('--self-test', action='store_true',
                    help='also score the corpus itself, to show the ceiling')
    args = ap.parse_args()

    corpus = open(args.corpus, encoding='utf-8').read()
    vocab = {w.lower() for w in WORD_RE.findall(corpus)}
    print('corpus: %s characters, %d distinct words' % (format(len(corpus), ','), len(vocab)))

    if args.self_test:
        c = analyse(corpus, vocab, None)
        report('REAL ABSTRACTS (the ceiling)', c, show_novelty=False, self_test=True)

    if args.samples:
        grams = {corpus[i:i + 12] for i in range(len(corpus) - 12)}
        text = open(args.samples, encoding='utf-8').read()
        s = analyse(text, vocab, grams)
        report('GENERATED SAMPLES', s)
        print('\nThe gap between the two blocks is the result. Form should be '
              'near the ceiling;\nfact should not be.')
    elif not args.self_test:
        sys.exit('nothing to do: pass --samples and/or --self-test')


if __name__ == '__main__':
    main()
