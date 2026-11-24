#!/usr/bin/env python3
"""
BME 574 Assignment 6 - draw a standard battery of samples from a trained model.

nanoGPT's own sample.py does the generating; this just runs it over a fixed set
of prompts and temperatures and collects the output into one file, so that
evaluate_samples.py has something consistent to score and so that two groups
comparing results are comparing the same thing.

    python3 generate.py --out_dir out-bme-abstracts --device cpu \
                        --samples samples.txt

What it draws:

  unconditional   the record delimiter alone: the model invents an abstract
                  from nothing. This is the headline demonstration.
  conditioned     a real opening clause from each of the five subject areas.
                  The model has to continue a sentence someone else started.
  temperature     the same unconditional prompt at 0.3, 0.8 and 1.2, which is
                  the knob between reciting and raving.

Run it from inside the nanoGPT directory.
"""
import argparse
import os
import subprocess
import tempfile
import sys

SEP = '=== ABSTRACT ==='

CONDITIONED = [
    (SEP + '\nBACKGROUND\nAtrial fibrillation is the most common sustained',
     'ecg'),
    (SEP + '\nOBJECTIVE\nTo evaluate whether a convolutional neural network can',
     'ml'),
    (SEP + '\nMETHODS\nPatients underwent magnetic resonance imaging of the',
     'imaging'),
    (SEP + '\nBACKGROUND\nContinuous electroencephalogram monitoring in patients with',
     'eeg'),
    (SEP + '\nRESULTS\nThe mean neutrophil count was',
     'blood'),
]


def run(args, start, temperature, num_samples, max_new_tokens, seed):
    # nanoGPT's configurator.py parses every --flag=value by splitting on '=',
    # and expects exactly two pieces. Our prompts contain '=== ABSTRACT ===',
    # so passing them inline raises
    #     ValueError: too many values to unpack (expected 2)
    # sample.py's documented escape hatch is to read the prompt from a file.
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False,
                                     encoding='utf-8') as fh:
        fh.write(start)
        prompt_path = fh.name
    cmd = [sys.executable, 'sample.py',
           '--out_dir=%s' % args.out_dir,
           '--device=%s' % args.device,
           '--dtype=float32',
           '--seed=%d' % seed,
           '--num_samples=%d' % num_samples,
           '--max_new_tokens=%d' % max_new_tokens,
           '--temperature=%s' % temperature,
           '--top_k=%d' % args.top_k,
           '--start=FILE:%s' % prompt_path]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
    finally:
        os.unlink(prompt_path)
    if res.returncode != 0:
        print(res.stdout[-2000:])
        print(res.stderr[-2000:], file=sys.stderr)
        raise SystemExit('sample.py failed - are you in the nanoGPT directory, '
                         'and does %s/ckpt.pt exist?' % args.out_dir)
    # sample.py prints its configuration banner first, then each sample
    # followed by a line of dashes. Drop the banner lines so the scorer only
    # ever sees generated text.
    noise = ('Overriding:', 'number of parameters', 'Loading meta',
             'No meta.pkl found')
    lines = [l for l in res.stdout.splitlines()
             if not l.startswith(noise)]
    body = '\n'.join(lines)
    chunks = [c.strip() for c in body.split('---------------') if c.strip()]
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out_dir', default='out-bme-abstracts')
    ap.add_argument('--device', default='cpu',
                    help="cpu, mps (Apple Silicon) or cuda")
    ap.add_argument('--samples', default='samples.txt')
    ap.add_argument('--top_k', type=int, default=200)
    ap.add_argument('--max_new_tokens', type=int, default=900)
    ap.add_argument('--n', type=int, default=6,
                    help='unconditional samples to draw')
    args = ap.parse_args()

    if not os.path.exists('sample.py'):
        raise SystemExit('run this from inside the nanoGPT directory')

    out, pretty = [], []

    print('unconditional, temperature 0.8 ...')
    for c in run(args, SEP + '\n', 0.8, args.n, args.max_new_tokens, 1337):
        out.append(c)
        pretty.append(('unconditional  T=0.8', c))

    print('conditioned on a real opening clause ...')
    # A different seed per prompt. With one shared seed and prompts of similar
    # length the continuations come out correlated - two different prompts
    # drift into the same sentence - which makes the topic-drift comparison
    # meaningless.
    for i, (start, topic) in enumerate(CONDITIONED):
        for c in run(args, start, 0.8, 1, args.max_new_tokens, 1337 + 11 * i):
            out.append(c)
            pretty.append(('conditioned    %-9s T=0.8' % topic, c))

    print('temperature sweep ...')
    for t in (0.3, 0.8, 1.2):
        for c in run(args, SEP + '\n', t, 2, args.max_new_tokens, 2024):
            out.append(c)
            pretty.append(('temperature    T=%.1f' % t, c))

    # the plain file, for evaluate_samples.py
    with open(args.samples, 'w', encoding='utf-8') as fh:
        fh.write('\n\n'.join(out))

    # a labelled copy, for reading and for the report
    labelled = os.path.splitext(args.samples)[0] + '_labelled.txt'
    with open(labelled, 'w', encoding='utf-8') as fh:
        for label, c in pretty:
            fh.write('#' * 72 + '\n# %s\n' % label + '#' * 72 + '\n\n')
            fh.write(c + '\n\n')

    total = sum(len(c) for c in out)
    print('\nwrote %s  (%d samples, %s characters)'
          % (args.samples, len(out), format(total, ',')))
    print('wrote %s  (the same samples, labelled)' % labelled)


if __name__ == '__main__':
    main()
