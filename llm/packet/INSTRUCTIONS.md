# BME 574 · Assignment 6 — running the model

Everything here is measured on the corpus and the configuration shipped with
this packet. Where a number depends on your machine it says so.

---

## 1 · What is in the packet

| file | what it is |
|---|---|
| `bme_abstracts/input.txt` | the corpus — 1,115,181 characters of biomedical abstracts |
| `bme_abstracts/prepare.py` | turns the corpus into `train.bin`, `val.bin`, `meta.pkl` |
| `bme_abstracts/corpus_manifest.csv` | one row per source abstract |
| `train_bme_abstracts.py` | the nanoGPT training config, sized for a laptop |
| `generate.py` | draws the standard battery of samples |
| `evaluate_samples.py` | scores samples on form and on fact |
| `make_bme_corpus.py` | rebuilds a corpus from Europe PMC, CC-licensed only |
| `A6_SPEC.md` | the assignment as the students see it |

The corpus is **1,115,181 characters**, against tiny-shakespeare's 1,115,394 —
deliberately the same size, so that every published nanoGPT number for
`shakespeare_char` is a fair comparison.

---

## 2 · The corpus

610 structured abstracts, filtered to the five subject areas the course has
already used:

| subject area | abstracts |
|---|---|
| machine learning in medicine | 124 |
| EEG, seizures, sleep | 123 |
| imaging (MRI, CT, ultrasound, radiography) | 122 |
| blood cells and counts | 122 |
| ECG and arrhythmia | 119 |

An abstract is filed under the first subject area it matches, so these sum to
610. Many match more than one - 54 of the 610 do - which is why the five areas
overlap rather than partition.

Each record looks like this, and the delimiter is what you prompt with:

```
=== ABSTRACT ===
BACKGROUND
Atrial fibrillation is the most common sustained arrhythmia...

METHODS
A total of 125 patients were randomised 1:1...

RESULTS
The mean difference between treatment arms (95% CI) was 10.9 (4.8-18.0),
p < 0.001...

CONCLUSIONS
...
```

The character vocabulary is **81 symbols** (tiny-shakespeare has 65). Every
symbol that occurred fewer than 20 times in the corpus was removed along with
the records containing it, because a character-level model spends an embedding
row on every distinct symbol and a row it sees five times in a megabyte is a
row it cannot learn.

### Provenance, and why it matters here

The shipped corpus is derived from the **PubMed 200k RCT** dataset
(Dernoncourt & Lee, IJCNLP 2017), which is built on the MEDLINE/PubMed
baseline. That dataset ships without a licence file, and NLM's own position is
that "some abstracts may be protected by copyright". For teaching a class this
sits in the same place as the cardiotocography CSV in Project 3: fine to use
with the class, not something to post publicly.

**If you want a corpus you can redistribute, run `make_bme_corpus.py`.** It
pulls from Europe PMC, keeps only articles whose `license` field is CC-BY,
CC-BY-NC or CC0, and writes a manifest naming every article, its journal, its
DOI and its licence. It needs plain internet access and no API key:

```bash
pip install requests
python3 make_bme_corpus.py --out input.txt --manifest corpus_manifest.csv
```

It takes a few minutes, prints the hit count for each of the five queries, and
produces exactly the same record format, so everything downstream is unchanged.
Drop the resulting `input.txt` into `data/bme_abstracts/` and re-run
`prepare.py`.

> I could not run that script from the machine I built this on — the sandbox
> blocks `ebi.ac.uk` — so it is written defensively rather than verified
> against a live response: it filters licences from the returned `license`
> field rather than in the query string, retries, and if nothing comes back it
> prints a single URL for you to open in a browser and compare. Run it once
> before you hand it to students.

---

## 3 · Setup

### Get the right repository — there are three with similar names

This packet targets **nanoGPT**. Karpathy has three repositories that people
reach for and only one of them is this one:

| repository | what it is | has `train.py` at the root? |
|---|---|---|
| **`karpathy/nanoGPT`** | **the one this packet uses** | **yes** |
| `karpathy/minGPT` | the older teaching repo; a library under `mingpt/`, with examples in `projects/chargpt/` | no |
| `karpathy/nanochat` | the full ChatGPT-clone pipeline, built for an 8×H100 node | no — `scripts/base_train.py` |

**If `ls` shows no `train.py`, you have the wrong repository.** nanochat in
particular looks right and is not: its README quotes $48 of 8×H100 time for one
run, which is not a laptop.

```bash
git clone https://github.com/karpathy/nanoGPT.git
cd nanoGPT
ls train.py sample.py configurator.py model.py config/   # all five must exist
```

Then the environment. **`UV_SETUP.md` has the uv recipe**, which is the one to
use: copy the packet's `pyproject.toml` into the nanoGPT directory and run
`uv venv --python 3.12 && uv sync`. If you would rather use pip:

```bash
pip install torch numpy tiktoken matplotlib   # tiktoken is imported by
                                              # sample.py even for character
                                              # models; matplotlib is only for
                                              # plot_loss.py
```

nanoGPT's README also lists `transformers`, `datasets`, `wandb` and `tqdm`.
None of them is needed here - see `UV_SETUP.md` §2 for which lazy import each
one sits behind.

No git, or git refusing to write its lock files on a synced folder? Take the
tarball instead — you do not need the history:

```bash
mkdir nanoGPT && cd nanoGPT
curl -L https://codeload.github.com/karpathy/nanoGPT/tar.gz/refs/heads/master \
  | tar -xz --strip-components=1
```

Then copy the packet in:

```bash
mkdir -p data/bme_abstracts
cp /path/to/packet/bme_abstracts/input.txt      data/bme_abstracts/
cp /path/to/packet/bme_abstracts/prepare.py     data/bme_abstracts/
cp /path/to/packet/train_bme_abstracts.py       config/
cp /path/to/packet/generate.py .
cp /path/to/packet/evaluate_samples.py .
```

### Apple Silicon

Use `--device=mps`. Two things to know:

- `compile=False` is already set in the config. `torch.compile` does not help
  on MPS and often fails outright.
- `dtype='float32'` is already set. MPS support for bfloat16 is uneven across
  torch versions and a silent dtype problem looks like a model that will not
  learn.

If `mps` throws, fall back to `--device=cpu`. On an M-series chip the CPU path
is slower but not painfully so at this model size.

---

## 4 · Prepare the data

```bash
python3 data/bme_abstracts/prepare.py
```

Expected output:

```
length of dataset in characters: 1,115,181
records (abstracts): 610
characters per record: min 922  median 1825  max 2618
train: 549 records, 1,003,233 characters
val  : 61 records, 111,948 characters
vocab size: 81
train has 1,003,233 tokens
val has 111,948 tokens
wrote train.bin, val.bin, meta.pkl
```

**The split is taken at a record boundary, not at a character offset.** This is
the one change from nanoGPT's `shakespeare_char/prepare.py` and it is the
Project 1 leakage rule in its language-model form: if you cut in the middle of
an abstract, the first half is in training and the second half is in
validation, and the validation loss flatters you because the model has already
read the opening of the passage it is being scored on. The abstracts were also
interleaved across subject areas when the corpus was built, so the last 10% of
the file is not all one topic.

---

## 5 · Train

```bash
python3 train.py config/train_bme_abstracts.py --device=mps
```

(drop `--device` to use the `cpu` default in the config.)

### The configuration, and why it is not nanoGPT's

| | shipped config | nanoGPT `shakespeare_char` |
|---|---|---|
| layers | 4 | 6 |
| heads | 4 | 6 |
| embedding | 192 | 384 |
| context | 192 chars | 256 chars |
| batch | 32 | 64 |
| parameters | **1.79 M** | 10.65 M |
| iterations | 2,500 | 5,000 |

The nanoGPT default assumes a GPU. Measured on the two-core cloud CPU this was
built on:

| model | parameters | ms/iteration | 2,500 iterations |
|---|---|---|---|
| tiny (4×4×128, block 128) | 0.81 M | 323 | 13 min |
| **shipped (4×4×192, block 192)** | **1.79 M** | **~830** | **~35 min** |
| 6×6×240, block 256 | 4.23 M | 2,626 | 109 min |
| nanoGPT default | 10.65 M | did not finish a timing run | — |

A current Apple Silicon machine on `mps` should be several times faster than
that; treat 35 minutes as the pessimistic end. If you are short of time,
`--n_layer=4 --n_head=4 --n_embd=128 --block_size=128 --max_iters=1500` gives
recognisable output in well under ten minutes. nanoGPT's README has its own
smaller-still CPU recipe (`--block_size=64 --batch_size=12 --n_embd=128
--max_iters=2000 --dropout=0.0`) which also works on this corpus.

### What the run should look like

```
number of parameters: 1.79M
step 0: train loss 4.4236, val loss 4.4254
step 250: train loss 2.4693, val loss 2.4625
step 500: train loss 2.1513, val loss 2.1567
step 750: train loss 1.8740, val loss 1.8807
step 1000: train loss 1.6634, val loss 1.6793
...
```

**Check the first number before you do anything else.** The vocabulary is 81
characters, so an untrained model that knows nothing should assign every
character probability 1/81, giving a cross-entropy of ln(81) = **4.394**. It
prints 4.4236. That is the Project 3 initialisation check again: if it had
printed 0.4 or 12, something would be wrong with the data pipeline, and you
would want to know that now rather than after thirty-five minutes.

`always_save_checkpoint = False` is set, so the file on disk is the best
validation loss seen, not the last one. On a 1 MB corpus the training loss goes
on falling long after the model has stopped improving — the same thing you
measured in Project 3's capacity sweep and Project 4's augmentation run. Watch
for the step where `val loss` turns up while `train loss` keeps dropping; that
step is a result worth reporting.

---

## 6 · Sample, and prompt

### The gotcha, first

nanoGPT's `configurator.py` parses command-line overrides by splitting each
argument on `=` and expecting exactly two pieces. Our record delimiter is
`=== ABSTRACT ===`. So this:

```bash
python3 sample.py --start='=== ABSTRACT ===
'
```

fails with `ValueError: too many values to unpack (expected 2)`. It is not your
prompt that is wrong. Use the documented file route instead:

```bash
printf '=== ABSTRACT ===\n' > prompt.txt
python3 sample.py --out_dir=out-bme-abstracts --device=mps --dtype=float32 \
                  --start=FILE:prompt.txt --num_samples=3 \
                  --max_new_tokens=900 --temperature=0.8
```

`generate.py` does this for you.

### The standard battery

```bash
python3 generate.py --out_dir out-bme-abstracts --device mps --samples samples.txt
```

That writes `samples.txt` (plain, for the scorer) and `samples_labelled.txt`
(the same text with headers saying which prompt and temperature produced it).
It draws three kinds:

**Unconditional.** The prompt is the delimiter and nothing else, so the model
invents an abstract from a standing start. This is the headline demonstration.

**Conditioned.** A real opening clause from each of the five subject areas —
`BACKGROUND\nAtrial fibrillation is the most common sustained`,
`OBJECTIVE\nTo evaluate whether a convolutional neural network can`, and so on.
The model has to continue a sentence someone else began. Watch whether it stays
on the topic it was handed; at this size it often does for a sentence or two
and then drifts into a different disease.

**Temperature sweep.** The same unconditional prompt at 0.3, 0.8 and 1.2.

| temperature | what you get |
|---|---|
| 0.3 | repetitive and safe; whole phrases lifted from the corpus, loops on common clauses like "there was no significant difference between the two groups" |
| 0.8 | the useful setting; fluent, varied, confidently wrong |
| 1.2 | invented words, broken brackets, section headings in the wrong place |

`top_k` is the other knob: `--top_k=40` tightens the output, `--top_k=0`
disables the cutoff entirely and is worth trying once to see how much work it
was doing.

### Writing your own prompts

Prompts work best when they start a record the way the corpus does. The model
has only ever seen text in this shape, so give it that shape:

```
=== ABSTRACT ===
BACKGROUND
<your opening clause, mid-sentence>
```

Starting mid-sentence is deliberate — it gives the model something to finish
rather than something to begin. A prompt that does not look like the corpus
(`Write me an abstract about sepsis`) will be continued as if it were corpus
text, which is to say badly: this model has no instruction-following behaviour
at all and there is nothing in its training that associates a request with a
response. That is itself worth demonstrating once.

---

## 7 · Evaluate: form against fact

```bash
python3 evaluate_samples.py --corpus data/bme_abstracts/input.txt \
                            --samples samples.txt --self-test
```

`--self-test` scores the real corpus first, which gives you the ceiling, and
then scores your samples in the same table.

### What the reference run actually produced

Measured on the shipped configuration at 2,500 iterations (validation loss
1.3503), 17 samples, 15,876 characters:

| metric | real abstracts | generated |
|---|---|---|
| **FORM** | | |
| headings legal | 100.0% (2556/2556) | **100.0%** (33/33) |
| sections in order | 93.9% (573/610) | **41.2%** (7/17) |
| words in corpus | 100% by construction | **87.1%** (2047/2351) |
| brackets balanced | 97.0% (592/610) | **41.2%** (7/17) |
| **FACT** | | |
| p-values in [0,1] | 99.7% (1227/1231) | **100.0%** (29/29) |
| percentages ≤ 100 | 98.7% (2001/2028) | **92.3%** (24/26) |
| CI mentions parseable | 9.0% (26/289) | **0.0%** (0/6) |
| novel 12-grams | — | **66.5%** (1511/2271) |

**This is a more interesting result than the one I expected, and it is the
thing to teach from.** The naive version of the argument is "form good, fact
bad". What the numbers say is sharper than that:

- **Local form is free.** Every section heading it wrote was a real one, 33 out
  of 33. Every p-value it wrote was a legal probability, 29 out of 29 — the
  same rate real abstracts manage. These are decisions made within a few
  characters of context, and the model has them cold.
- **Long-range form is not free.** It closes its brackets in 7 abstracts out of
  17 against 97% for the real thing, and gets its section order right in 7 of
  17 against 93.9%. Both of those require holding something in mind across
  hundreds of characters, and a 192-character context window cannot.
- **Content is not learned at all.** 87.1% of its words are real words, which
  means roughly one word in eight is invented — `intraavenous`, `femality`,
  `disconducted`. And the statistics are impossible in ways a regex can see:
  `995% CI`, `(0.44 +/955)`, `95% C CI = 6.5-14.129.8`. Not one of its five
  confidence-interval mentions was even shaped like an interval.
- **It is composing, not reciting.** Two thirds of its 12-character windows do
  not appear anywhere in the training text. The nonsense is its own.

So the honest headline is not "it looks right". It is: **the model has learned
the genre's vocabulary of form perfectly, its long-range structure poorly, and
its content not at all** — and the first of those three is enough to fool
someone skimming, which is how most literature is read.

Two caveats on the table. `words in corpus` is 100% for the corpus by
construction, since the word list is built from it, so it is only meaningful
for generated text. And the CI metric is weak in both columns: the regex only
recognises 9% of the real corpus's own CI mentions. Quote it with its
denominators or leave it out.

### How much of this is fixed by training longer

`RESULTS.md` carries the same table measured at 5,000 iterations alongside this
one, so you can see which rows move with more training and which do not. That
comparison is also group 3's "more training" arm in the spec, run once so that
the group taking that project has something to check itself against.

---

## 8 · If something goes wrong

**`ValueError: too many values to unpack (expected 2)`** — a `=` in a
command-line argument. Use `--start=FILE:prompt.txt`. See §6.

**`ModuleNotFoundError: No module named 'tiktoken'`** — `sample.py` imports it
at the top even though a character model never uses it. `pip install tiktoken`.

**Loss stuck near 4.39** — that is ln(81), the model is predicting uniformly.
Check that `train.bin` is not empty and that the learning rate was not
overridden to something tiny.

**Loss is `nan`** — almost always dtype on MPS. Force `--dtype=float32`.

**`python: can't open file 'train.py'`** - wrong repository. See §3: you
probably have `nanochat` or `minGPT`. Only `karpathy/nanoGPT` has `train.py` at
the root.

**`FileNotFoundError: out-bme-abstracts/ckpt.pt`** — `always_save_checkpoint`
is `False`, so nothing is written until the first evaluation at step 250
improves on the initial loss. Let it reach step 250.

**It is unbearably slow** — check you are not running with the nanoGPT default
model size. `number of parameters: 1.79M` should be the second line of output.
If it says 10.65M you are using the wrong config file.
