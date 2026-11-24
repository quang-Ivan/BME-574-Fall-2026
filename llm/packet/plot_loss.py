#!/usr/bin/env python3
"""Plot the training/validation loss curves from nanoGPT logs."""
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

STEP = re.compile(r'^step (\d+): train loss ([\d.]+), val loss ([\d.]+)', re.M)


def read(path):
    txt = open(path, encoding='utf-8', errors='replace').read()
    rows = [(int(s), float(t), float(v)) for s, t, v in STEP.findall(txt)]
    rows.sort()
    return rows


logs = sys.argv[1:-1]
out = sys.argv[-1]

fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
colors = ['#1F3864', '#C1121F']

for ax, (lo, hi), title in zip(
        axes, [(0.9, 4.6), (1.05, 1.45)],
        ['The whole run', 'The end of the longer run, where it turns']):
    for (path, c) in zip(logs, colors):
        rows = read(path)
        if not rows:
            continue
        steps = [r[0] for r in rows]
        label = {'train_small.log': '2,500 iters',
                 'train_5000.log': '5,000 iters'}.get(
                     path.split('/')[-1], path.split('/')[-1])
        ax.plot(steps, [r[1] for r in rows], color=c, lw=1.8,
                label='%s  train' % label)
        ax.plot(steps, [r[2] for r in rows], color=c, lw=1.8, ls='--',
                label='%s  val' % label)
    ax.set_ylim(lo, hi)
    ax.set_xlabel('iteration')
    ax.set_ylabel('cross-entropy loss (nats/char)')
    ax.set_title(title, fontsize=10)
    ax.grid(alpha=0.25, lw=0.6)
    ax.legend(fontsize=7.5, framealpha=0.9)

# mark the overfitting point of the longer run
_rows = read(logs[-1]) if len(logs) > 1 else []
if _rows:
    _best = min(_rows, key=lambda r: r[2])
    axes[1].plot([_best[0]], [_best[2]], 'o', color='#C1121F', ms=6, zorder=5)
    axes[1].annotate('best val %.4f\nat step %d, then it turns up'
                     % (_best[2], _best[0]),
                     xy=(_best[0], _best[2]), xytext=(-168, 52),
                     textcoords='offset points', fontsize=7.5, color='#C1121F',
                     arrowprops=dict(arrowstyle='->', color='#C1121F', lw=0.9))

axes[0].axhline(4.3944, color='#5A5A66', lw=1.0, ls=':')
axes[0].annotate('ln(81) = 4.394 - uniform guessing over the 81-character vocabulary',
                 xy=(0.05, 0.86), xycoords='axes fraction', fontsize=7.5,
                 color='#5A5A66')

fig.suptitle('BME 574 Assignment 6 - character GPT on 1.1 MB of biomedical '
             'abstracts', fontsize=11, y=0.99)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(out, dpi=170)
print('wrote', out)
for path in logs:
    rows = read(path)
    if rows:
        best = min(rows, key=lambda r: r[2])
        print('%-22s final step %4d  train %.4f  val %.4f  |  best val %.4f at step %d'
              % (path.split('/')[-1], rows[-1][0], rows[-1][1], rows[-1][2],
                 best[2], best[0]))
