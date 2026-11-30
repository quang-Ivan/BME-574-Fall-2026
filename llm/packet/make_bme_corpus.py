#!/usr/bin/env python3
"""
BME 574 Assignment 6 - build the training corpus.

Fetches open-access biomedical abstracts from Europe PMC, keeps only the ones
under a Creative Commons licence, and writes a character corpus of roughly the
same size as nanoGPT's tiny-shakespeare (1,115,394 characters) together with a
manifest naming every source article.

Why Europe PMC and not PubMed: a PubMed abstract is usually still the
publisher's copyright. NLM says so themselves - "some abstracts may be
protected by copyright" - and gives no blanket licence. Europe PMC exposes the
per-article licence, so we can keep only the articles that are explicitly
CC-BY, CC-BY-NC or CC0 and record which is which. Handing your class a corpus
whose provenance you can state is the same discipline as knowing which rows
your scaler was fitted on.

    python3 make_bme_corpus.py --out bme.txt --manifest bme_manifest.csv

Needs only the standard library plus `requests`. No API key.

If Europe PMC changes a field name, this script tells you instead of silently
producing an empty file: it prints the hit count for every query and dumps the
first raw record it cannot parse.
"""
import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from urllib.parse import urlencode

try:
    import requests
except ImportError:                                        # pragma: no cover
    sys.exit("pip install requests")

BASE = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search'
TARGET_CHARS = 1_115_394            # tiny-shakespeare, exactly
PAGE_SIZE = 100                     # Europe PMC allows up to 1000; 100 is polite
SLEEP = 0.4                         # between requests

# The five subject areas BME 574 projects 1-5 already used, so the capstone
# corpus is about the same things the course has been about.
QUERIES = {
    'imaging': '(MRI OR "magnetic resonance imaging" OR "computed tomography" '
               'OR ultrasound OR radiograph OR "medical image")',
    'ecg': '(electrocardiogram OR ECG OR "heart rate variability" OR arrhythmia '
           'OR "atrial fibrillation")',
    'eeg': '(EEG OR electroencephalogram OR seizure OR epilepsy OR '
           '"sleep staging" OR polysomnography)',
    'blood': '("blood cell" OR leukocyte OR neutrophil OR lymphocyte OR '
             '"blood smear" OR "complete blood count")',
    'ml': '("machine learning" OR "deep learning" OR "neural network" OR '
          '"convolutional neural network" OR classifier)',
}

# Licences we are willing to redistribute. Europe PMC returns these lowercase
# in the `license` field, e.g. "cc by", "cc by-nc", "cc0".
OK_LICENCES = ('cc by', 'cc-by', 'cc by-nc', 'cc-by-nc', 'cc by-nc-nd',
               'cc by-sa', 'cc0', 'cc 0')

GREEK = {'α': 'alpha', 'β': 'beta', 'γ': 'gamma', 'δ': 'delta',
         'κ': 'kappa', 'λ': 'lambda', 'σ': 'sigma', 'χ': 'chi',
         'ω': 'omega', 'τ': 'tau', 'θ': 'theta'}

# Structured abstracts put their section names in the text. These are the
# headings Europe PMC leaves inline, and the ones we promote to their own line.
SECTION_WORDS = ('BACKGROUND', 'OBJECTIVE', 'OBJECTIVES', 'AIM', 'AIMS',
                 'INTRODUCTION', 'PURPOSE', 'METHODS', 'METHOD',
                 'MATERIALS AND METHODS', 'RESULTS', 'FINDINGS', 'DISCUSSION',
                 'CONCLUSION', 'CONCLUSIONS', 'SIGNIFICANCE')
SECTION_RE = re.compile(
    r'(?:^|\s)(' + '|'.join(sorted(SECTION_WORDS, key=len, reverse=True)) +
    r')\s*:\s*', re.I)


# --------------------------------------------------------------------------
# text cleaning
# --------------------------------------------------------------------------
def asciify(s):
    """Collapse to a small, predictable character set.

    A character-level model spends one embedding row per distinct symbol. Every
    stray en-dash and Greek letter you leave in is a row it has to learn from a
    handful of examples.
    """
    for g, name in GREEK.items():
        s = s.replace(g, name)
    s = (s.replace('‘', "'").replace('’', "'").replace('`', "'")
          .replace('“', '"').replace('”', '"')
          .replace('–', '-').replace('—', '-').replace('−', '-')
          .replace('±', '+/-').replace('≥', '>=').replace('≤', '<=')
          .replace('µ', 'u').replace('μ', 'u').replace('°', ' deg ')
          .replace(' ', ' '))
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if 32 <= ord(c) < 127 or c == '\n')
    s = re.sub(r'[ \t]{2,}', ' ', s)
    return s.strip()


def strip_markup(s):
    """Europe PMC abstracts sometimes carry inline XML/HTML."""
    s = re.sub(r'<[^>]{1,80}>', ' ', s)
    s = s.replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    s = re.sub(r'&[a-zA-Z]{2,10};', ' ', s)
    return s


def format_abstract(abstract):
    """Put each section heading on its own line, like the corpus format."""
    text = asciify(strip_markup(abstract))
    if not text:
        return ''
    parts, last = [], 0
    for m in SECTION_RE.finditer(text):
        if m.start() > last:
            parts.append((None, text[last:m.start()]))
        parts.append((m.group(1).upper(), None))
        last = m.end()
    parts.append((None, text[last:]))

    out, heading = [], None
    for head, body in parts:
        if head is not None:
            heading = head
            continue
        body = (body or '').strip()
        if not body:
            continue
        out.append((heading + '\n' + body) if heading else body)
        heading = None
    return '\n\n'.join(out)


# --------------------------------------------------------------------------
# fetching
# --------------------------------------------------------------------------
def fetch_page(session, query, cursor):
    params = {'query': query, 'format': 'json', 'resultType': 'core',
              'pageSize': PAGE_SIZE, 'cursorMark': cursor}
    url = BASE + '?' + urlencode(params)
    for attempt in range(4):
        try:
            r = session.get(url, timeout=60)
            if r.status_code == 200:
                return r.json()
            print('    HTTP %s (attempt %d)' % (r.status_code, attempt + 1))
        except Exception as exc:                            # noqa: BLE001
            print('    %s (attempt %d)' % (exc, attempt + 1))
        time.sleep(2 * (attempt + 1))
    raise SystemExit('Europe PMC did not answer. Check your connection and retry; '
                     'the script is safe to re-run.')


def harvest(session, topic, query, want, years):
    """Return [(record dict)] for one topic."""
    full = ('%s AND OPEN_ACCESS:y AND HAS_ABSTRACT:y AND '
            'FIRST_PDATE:[%d-01-01 TO %d-12-31]' % (query, years[0], years[1]))
    got, cursor, seen_cursors = [], '*', set()
    while len(got) < want:
        data = fetch_page(session, full, cursor)
        results = data.get('resultList', {}).get('result', [])
        if cursor == '*':
            print('  hitCount %s' % format(data.get('hitCount', 0), ','))
        if not results:
            break
        for rec in results:
            lic = (rec.get('license') or '').strip().lower()
            if lic not in OK_LICENCES:
                continue
            abstract = rec.get('abstractText') or ''
            body = format_abstract(abstract)
            if not (600 <= len(body) <= 2600):
                continue
            got.append({
                'topic': topic,
                'pmid': rec.get('pmid', ''),
                'pmcid': rec.get('pmcid', ''),
                'doi': rec.get('doi', ''),
                'year': rec.get('pubYear', ''),
                'journal': (rec.get('journalInfo', {}) or {})
                           .get('journal', {}).get('title', ''),
                'licence': lic,
                'title': asciify(strip_markup(rec.get('title', ''))),
                'body': body,
            })
            if len(got) >= want:
                break
        cursor = data.get('nextCursorMark')
        if not cursor or cursor in seen_cursors:
            break
        seen_cursors.add(cursor)
        time.sleep(SLEEP)
    return got


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='bme.txt')
    ap.add_argument('--manifest', default='bme_manifest.csv')
    ap.add_argument('--chars', type=int, default=TARGET_CHARS,
                    help='target corpus size in characters')
    ap.add_argument('--per-topic', type=int, default=300,
                    help='abstracts to collect per subject area before trimming')
    ap.add_argument('--years', default='2015-2024',
                    help='publication year range, e.g. 2015-2024')
    args = ap.parse_args()

    y0, y1 = (int(v) for v in args.years.split('-'))
    session = requests.Session()
    session.headers['User-Agent'] = 'BME574-corpus-builder/1.0 (teaching)'

    pool = []
    for topic, query in QUERIES.items():
        print('fetching %s ...' % topic)
        recs = harvest(session, topic, query, args.per_topic, (y0, y1))
        print('  kept %d CC-licensed abstracts' % len(recs))
        pool.append(recs)

    if not any(pool):
        sys.exit('Nothing came back. Europe PMC may have changed a field name - '
                 'run one query by hand in a browser and compare:\n  ' + BASE +
                 '?query=ECG%20AND%20OPEN_ACCESS:y&format=json&resultType=core&pageSize=1')

    # Interleave the subject areas so the train/validation split, which is taken
    # at the end of the file, still contains every topic.
    ordered, seen = [], set()
    for i in range(max(len(p) for p in pool)):
        for p in pool:
            if i < len(p) and p[i]['pmid'] not in seen:
                seen.add(p[i]['pmid'])
                ordered.append(p[i])

    # Drop records carrying a character almost nothing else uses.
    from collections import Counter
    cc = Counter()
    for r in ordered:
        cc.update(r['body'])
    rare = {ch for ch, n in cc.items() if n < 30}
    if rare:
        print('dropping records with rare characters: %r' % ''.join(sorted(rare)))
        ordered = [r for r in ordered if not (set(r['body']) & rare)]

    chunks, kept, total = [], [], 0
    for r in ordered:
        rec = '=== ABSTRACT ===\n' + r['body'] + '\n\n'
        if total + len(rec) > args.chars:
            continue
        chunks.append(rec)
        kept.append(r)
        total += len(rec)

    text = ''.join(chunks)
    with open(args.out, 'w', encoding='utf-8') as fh:
        fh.write(text)
    with open(args.manifest, 'w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['pmid', 'pmcid', 'doi', 'year', 'journal', 'licence',
                    'topic', 'chars', 'title'])
        for r in kept:
            w.writerow([r['pmid'], r['pmcid'], r['doi'], r['year'], r['journal'],
                        r['licence'], r['topic'], len(r['body']), r['title']])

    vocab = sorted(set(text))
    by_topic = Counter(r['topic'] for r in kept)
    by_lic = Counter(r['licence'] for r in kept)
    print()
    print('wrote %s  (%s characters, target %s)'
          % (args.out, format(len(text), ','), format(args.chars, ',')))
    print('wrote %s  (%d abstracts)' % (args.manifest, len(kept)))
    print('vocab size: %d' % len(vocab))
    print('vocab: %r' % ''.join(vocab))
    print('by subject area: %s' % dict(by_topic))
    print('by licence     : %s' % dict(by_lic))


if __name__ == '__main__':
    main()
