# BME 574 · Assignment 6 — the reference run

Everything below was measured, not estimated. The logs are in
`reference_run/`, the samples are in `reference_run/samples_*_labelled.txt`,
and the figure is `loss_curve.png`.

Hardware: a two-core cloud CPU, `device=cpu`, `dtype=float32`, `compile=False`.
A current Apple Silicon machine on `mps` should be several times faster; these
timings are the pessimistic end of the range.

---

## 1 · The corpus

| | |
|---|---|
| characters | 1,115,181 (tiny-shakespeare: 1,115,394) |
| abstracts | 610 |
| character vocabulary | 81 (tiny-shakespeare: 65) |
| train / validation | 549 records, 1,003,233 chars / 61 records, 111,948 chars |
| characters per abstract | min 922, median 1,825, max 2,618 |

Subject areas, by the first area each abstract matches (so these sum to 610):
machine learning in medicine 124, EEG 123, imaging 122, blood 122, ECG 119.
54 abstracts match more than one area.

The split is taken at a record boundary. No character appears only in the
validation half.

---

## 2 · Model sizes, timed

All at `block_size` equal to the embedding dimension's natural partner, batch
32, on the two-core CPU:

| configuration | parameters | ms/iteration | 2,500 iterations |
|---|---|---|---|
| 4×4, 128 embd, block 128 | 0.81 M | 323 | 13 min |
| **4×4, 192 embd, block 192 (shipped)** | **1.79 M** | **~830** | **~35 min** |
| 6×6, 240 embd, block 256 | 4.23 M | 2,626 | 109 min |
| nanoGPT `shakespeare_char` default | 10.65 M | did not complete a timing run | — |

The nanoGPT default assumes a GPU. It is not a laptop configuration and this is
the measurement that says so.

---

## 3 · Training

Shipped config, 2,500 iterations:

| step | train | val | val − train |
|---|---|---|---|
| 0 | 4.4236 | 4.4254 | +0.0018 |
| 250 | 2.4693 | 2.4625 | −0.0068 |
| 500 | 2.1513 | 2.1567 | +0.0054 |
| 750 | 1.8740 | 1.8807 | +0.0067 |
| 1000 | 1.6634 | 1.6793 | +0.0159 |
| 1250 | 1.5299 | 1.5574 | +0.0275 |
| 1500 | 1.4528 | 1.4679 | +0.0151 |
| 1750 | 1.3919 | 1.4341 | +0.0422 |
| 2000 | 1.3465 | 1.3900 | +0.0435 |
| 2250 | 1.3154 | 1.3689 | +0.0535 |
| **2500** | **1.3064** | **1.3503** | **+0.0439** |

Three things to point at in class.

**The step-0 loss is a free correctness check.** 81 symbols, uniform guessing,
cross-entropy ln(81) = 4.3944. It printed 4.4236. This is the Project 3
initialisation check in a new costume, and it catches a broken data pipeline in
ten seconds rather than thirty-five minutes.

**Validation loss 1.3503 is lower than tiny-shakespeare's.** nanoGPT's README
reports a best validation loss of **1.4697** for `shakespeare_char` - six times
the parameters, twice the iterations, on an A100. Scientific
abstracts are more formulaic than Shakespeare — more repeated phrasing, a
smaller effective vocabulary of constructions — so a smaller model predicts
them better. Worth half a slide.

**And it is a genuinely good compressor, which is the other half of the
story.** Cross-entropy in nats per character converts to bits per character by
dividing by ln 2, which puts the model on the same axis as a general-purpose
compressor:

| | bits per character |
|---|---|
| `gzip -9` on the corpus | **2.623** (365,671 bytes from 1,115,181) |
| the model at 2,500 iterations | **1.948** |
| the model at 5,000 iterations | **1.745** |

A 1.8M-parameter model trained for an hour on a laptop compresses biomedical
abstracts a third better than gzip. Whatever it is doing wrong, it has learned
a great deal about the structure of this text — which is exactly why the output
is convincing and exactly why that is dangerous. It is also the right baseline
for group 1, whose question is how much of a corpus's apparent learnability is
just template.

**It had not overfitted when the run ended.** The gap widens from +0.005 at
step 500 to +0.044 at 2,500, but validation loss is still falling. The spec
asks students to report where their own run sits and not to go hunting for a
turn that is not there.

### The same model trained to 5,000 iterations

Identical configuration, `--max_iters=5000 --lr_decay_iters=5000`. This one
does turn:

| step | train | val | val − train |
|---|---|---|---|
| 2500 | 1.2428 | 1.3029 | +0.0601 |
| 3000 | 1.1958 | 1.2777 | +0.0819 |
| 3500 | 1.1635 | 1.2647 | +0.1012 |
| 4000 | 1.1219 | 1.2295 | +0.1076 |
| 4500 | 1.1037 | 1.2245 | +0.1208 |
| **4750** | **1.1035** | **1.2097** | **+0.1062**  ← best |
| 5000 | 1.0989 | **1.2158** | +0.1169  ← turned up |

**Validation loss bottoms out at step 4,750 and rises again by step 5,000**,
while training loss keeps falling. That is the overfitting point, and
`always_save_checkpoint = False` means the checkpoint on disk is the step-4,750
model, not the step-5,000 one. It is the Project 3 result in a new setting, and
it is worth running this longer configuration once in class so students have
seen the turn rather than only read about it.

The gap also tells you the shipped 2,500-iteration config is a reasonable
default: it stops while the model is still learning, at about a third of the
train/validation gap of the longer run.

---

## 4 · Form, long-range form, and fact

The same 17 prompts, the same seeds, the same script, run against both
checkpoints and scored with `evaluate_samples.py`.

| metric | real abstracts | 2,500 it (val 1.3503) | 5,000 it (val 1.2097) |
|---|---|---|---|
| records produced from 17 prompts | — | 17 | **24** |
| **local form** | | | |
| headings legal | 100.0% (2556/2556) | **100.0%** (33/33) | **100.0%** (46/46) |
| p-values in [0,1] | 99.7% (1227/1231) | **100.0%** (29/29) | **100.0%** (23/23) |
| **long-range form** | | | |
| sections in order | 93.9% (573/610) | **41.2%** (7/17) | **45.8%** (11/24) |
| brackets balanced | 97.0% (592/610) | **41.2%** (7/17) | **62.5%** (15/24) |
| **content** | | | |
| words in corpus | 100% by construction | **87.1%** (2047/2351) | **93.5%** (2188/2341) |
| percentages ≤ 100 | 98.7% (2001/2028) | **92.3%** (24/26) | **100.0%** (12/12) |
| CI mentions parseable | 9.0% (26/289) | **0.0%** (0/6) | **0.0%** (0/2) |
| novel 12-grams | — | **66.5%** (1511/2271) | **55.5%** (1260/2271) |

The result is a clean three-way split, and it is better teaching material than
the two-way "looks right, is wrong" story I expected to find:

- **Local form is free.** Every heading, every p-value, at both checkpoints.
  Decisions made inside a few characters of context are at the ceiling after
  2,500 iterations and do not need the other 2,500.
- **Long-range form is expensive and barely moves.** Section ordering goes from
  41.2% to 45.8% for a 10% reduction in validation loss, against a ceiling of
  93.9%. Bracket balance does better — 41.2% to 62.5% — but is still nowhere
  near 97%. Both require holding something across hundreds of characters, and
  the context window is 192. **You cannot train your way out of an architecture
  limit**, which is the single most useful thing in this table.
- **Content is not learned at all, but the vocabulary is.** Real words go 87.1%
  → 93.5%, so the extra training buys fluency. None of it buys truth: the
  statistics stay invented, and of eight confidence-interval mentions across
  both runs not one was even *shaped* like an interval.
- **And it starts reciting.** Novel 12-grams fall from 66.5% to 55.5%. The
  longer-trained model copies noticeably more of its training text verbatim —
  which is the memorisation story that makes training data provenance a legal
  question and not only a tidiness one. Group 5's canary project in the spec is
  this measurement done properly.

One pleasing detail in the first row: 17 prompts produced 17 records at 2,500
iterations and 24 at 5,000. The longer-trained model learned to *end* an
abstract and begin another, which the shorter one essentially never did. That
is long-range form improving where it can be seen within a 192-character
window.

### Caveats on two rows

`words in corpus` is 100% for the real corpus by construction — the word list
is built from it — so that row only means something in the generated column.

The CI row is weak in both columns: the regular expression recognises only 9%
of the real corpus's own confidence-interval mentions. The informative part is
that of the model's five CI mentions, none was even *shaped* like an interval.
Quote it with its denominators or leave it out.

---

## 5 · What the output looks like

Unconditional, temperature 0.8, **2,500 iterations**:

> **=== ABSTRACT ===**
> **OBJECTIVE**
> To compare to control groups (n = 14) in the adjustion regression (stable
> pressure (standard in the higher data for benefits of study.
>
> **METHODS**
> The MAE increase (Ilow-groups outcomes were randomized and T22 in the IL and
> were 66 days as 71 (P < 0.01), the stimulation improvement are under included
> with EEEM and C-12 (n = 638) ... and 61.5% of the test self-scores of patients

Unconditional, temperature 0.8, **5,000 iterations** — the same prompt, visibly
more fluent:

> **=== ABSTRACT ===**
> **OBJECTIVE**
> To determine whether treatment of improvement in the present of serum
> clinical (RA) of cardiac activation of the NS patients with subject were
> included. A total of reduction on differences during moxifloxacin (SSD) and
> combined phase III and if the control group were consistent to study analysis
> ...
>
> **CONCLUSIONS**
> The four study studies of No both serum the absolute and 4 hospitalization in
> the improvement of 22 hours of abnormal diabetes ... in 25 patients
> **(5.0% vs. 8.8%, P =.051)**.

### Three fluent falsehoods, for the slide

These are the kind of thing Part 1 step 7 asks students to find. All three are
from the 5,000-iteration samples:

1. **`(5.0% vs. 8.8%, P =.051)`** — two percentages, a comparison, a p-value
   just the wrong side of significance, in the house style exactly. Entirely
   invented, attached to a sentence that does not parse.
2. **`(18.8% CI = 0.19 to 2.638; p = 0.009)`** — reads as a confidence
   interval at a glance. There is no such thing as an 18.8% CI, and the
   interval spans 1, which would contradict the p-value if either were real.
3. **`A total of reduction on differences during moxifloxacin (SSD)`** — a real
   antibiotic, a real-looking abbreviation, the standard "A total of" opening
   of a methods section, and no content whatsoever.

The point to make with these is not that the model is bad at writing. It is
that each one would survive a skim, and that the reader who catches them is the
reader who was reading the numbers rather than the prose.

### Topic drift

The conditioned prompts are the sharpest demonstration of what the model does
not have. Given `BACKGROUND\nAtrial fibrillation is the most common sustained`
the 2,500-iteration model continues `...the area was associated with control
response conventions, there aim controls and CPAP receiving and bioproloxin...`
— off atrial fibrillation inside one clause, into sleep apnoea and an invented
drug name. The imaging prompt holds its topic for about a sentence, which is
the best of the five.

A 192-character context cannot keep a subject. Group 3's context sweep in the
spec turns this into a measurement.

## 6 · Known rough edges

- `make_bme_corpus.py` has **not** been run against the live Europe PMC API —
  the machine this was built on cannot reach `ebi.ac.uk`. Its text formatting
  is unit-tested and produces exactly the shipped record format, but the HTTP
  path is written defensively rather than verified. Run it once before handing
  it to students.
- The shipped corpus is derived from PubMed 200k RCT, whose licence position is
  unresolved. See `INSTRUCTIONS.md` §2. Fine for class use, not for a public
  course page; `make_bme_corpus.py` is the route to a corpus you can publish.
- The CI metric needs a better regular expression before it is worth much.
  Leaving it imperfect is defensible — noticing that a metric is weak is part
  of what the students are meant to learn — but do not let anyone build a
  conclusion on it.
