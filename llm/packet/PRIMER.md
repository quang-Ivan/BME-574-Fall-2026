# BME 574 · Assignment 6 — what this thing actually is

Read this once before your group brief. It is the vocabulary you need, and
every number in it was measured on the corpus you are about to train on.

Nothing here requires you to have seen a transformer before.

---

## 1 · The entire model is one function

Give it the last 192 characters of some text. It gives you back **81 numbers
that add up to 1** — one for each character that could possibly come next.

```
    input:   "...no significant difference between the two grou"
    output:  p("p") = 0.94   p("n") = 0.01   p(" ") = 0.01   p("q") = 0.0001  ...
```

That is all. There is no database, no lookup, no reasoning step. The model has
one job — guess the next character — and everything it appears to know is a
side effect of getting good at that job.

Why 81? Because our corpus contains exactly 81 distinct characters (26 lower
case, 26 upper case, 10 digits, newline, space, and a handful of punctuation).
That set is the **vocabulary**.

**Generating text** means doing this in a loop: predict, pick a character from
the distribution, stick it on the end, predict again. A 900-character sample is
900 of these guesses in a row, each one conditioned on the ones before it.

---

## 2 · Loss, and how to read it as a probability

Training nudges the model's parameters so that the probability it assigned to
the character that *actually* came next goes up. The thing being minimised is

> **loss = the average of −log(probability assigned to the correct character)**

Measured in **nats** (because it is a natural log). Low is good. The number is
abstract until you undo the logarithm, and then it is very concrete:

| | loss (nats) | probability it gave the right character |
|---|---|---|
| before training | 4.4236 | 0.012 — about **1 in 83** |
| a model guessing blindly | ln(81) = 4.3944 | 0.0123 — exactly 1 in 81 |
| our model, 2,500 iterations | 1.3503 | 0.259 — about **1 in 4** |
| our model, 5,000 iterations | 1.2097 | 0.298 — about **1 in 3** |

So "loss 1.35" means: *on average, the model's single best guess at the next
character is right about a quarter of the time* — across a million characters
of medical prose it has never seen. That is a lot of structure to have absorbed
from a megabyte of text.

**The first number is a free correctness check.** Before training, the model
knows nothing, so it should spread its probability evenly: 1/81 each, loss
ln(81) = 4.3944. Ours printed 4.4236. If yours prints 0.4 or 12, something is
wrong with your data pipeline and you want to know in ten seconds rather than
after thirty-five minutes.

### Nats, bits, and why your model is a compression algorithm

Divide nats by ln 2 and you get **bits per character**, which is exactly the
number of bits you would need to store the text if you encoded it using the
model's predictions. That puts it on the same axis as `gzip`:

| | bits per character | the 1.1 MB corpus would be |
|---|---|---|
| raw text | 8 | 1,115,181 bytes |
| `gzip -9` | 2.623 | 365,671 bytes |
| our model, 2,500 it | 1.948 | 271,556 bytes |
| our model, 5,000 it | **1.745** | **243,280 bytes** |

A 1.8-million-parameter model trained for an hour on a laptop compresses
biomedical abstracts **a third better than gzip**. Understanding text and
compressing text turn out to be close to the same problem. Keep this in mind
when you are tempted to say the model "doesn't really learn anything" — it
does. What it learns is not facts.

---

## 3 · Characters, tokens, and what a tokeniser costs you

Our model reads one character at a time. Most real language models read
**tokens** — chunks of a few characters, chosen by an algorithm called BPE
(byte-pair encoding) that merges frequently co-occurring pieces.

BPE is trained on ordinary English text, so it has a single token for common
words and has to spell out anything it has not seen. Here is GPT-2's tokeniser
on our corpus, measured:

| word | tokens | how it is split |
|---|---|---|
| patients | **1** | `patients` |
| randomized | **1** | `randomized` |
| treatment | **1** | `treatment` |
| neutrophil | 3 | `neut · roph · il` |
| dermatofibroma | 4 | `dermat · of · ib · roma` |
| erythroblast | 4 | `ery · thro · blast` |
| echocardiography | 5 | `e · ch · oc · ardi · ography` |
| electroencephalogram | 5 | `electro · ence · ph · alog · ram` |
| hydroxychloroquine | 5 | `hydro · xy · chlor · oqu · ine` |
| **thrombocytopenia** | **7** | `th · rom · b · ocy · top · en · ia` |

The everyday words of a clinical trial cost one token. The actual medical
vocabulary costs four to seven, and the pieces are meaningless — `top · en · ia`
is not a morpheme of anything. The model has to learn that this particular
sequence of seven arbitrary fragments means a low platelet count.

Over the whole corpus: 1,115,181 characters become **229,269 BPE tokens**,
4.86 characters per token.

That ratio matters for more than group 2: it means a window of 192 *tokens*
covers about **934 characters**, nearly five times what a 192-*character*
window covers. Tokenisation and context length are not independent knobs.

---

## 4 · The context window: the model's entire memory

`block_size` is how far back the model can see. Ours is **192 characters**. Not
192 sentences, not 192 words — characters. In our corpus:

- the mean sentence is **149 characters**, so 192 characters is **1.3
  sentences**
- the mean abstract is **1,809 characters**, so 192 characters is **10.6%** of
  one abstract

Everything older than that is gone. Not "weighted less" — gone, the way the
beginning of this sentence would be gone if you could only ever see the last
dozen words.

**This single fact explains the strangest result in `RESULTS.md`.** The model
gets section ordering right only 41% of the time, against 94% for real
abstracts, and training it twice as long barely helps. Why? Because to write
`RESULTS` in the right place you have to remember that you already wrote
`METHODS`. In our corpus the mean distance from one section heading to the next
is **436 characters**. So:

| context window | share of heading-to-heading gaps that fit inside it |
|---|---|
| 64 | 0.3% |
| 128 | 3.2% |
| **192 (ours)** | **12.0%** |
| 256 | 25.5% |
| 384 | 49.6% |
| 512 | 67.6% |
| 768 | 90.3% |

**88% of the time, when our model decides which heading to write next, the
previous heading is outside its memory.** It is not being careless. It
genuinely cannot see.

This is group 3's whole project, and the table above is a prediction made from
the corpus alone, with no model involved — which is the best kind, because it
can be wrong.

---

## 5 · Parameters, and what "1.79M" buys

The parameters are the numbers that get adjusted during training. Ours has
1,791,000-odd of them, arranged as 4 stacked layers, each with 4 attention
heads, carrying a 192-number summary of each character position.

Rules of thumb that are good enough for this assignment:

- **more parameters** = more capacity to memorise and to represent fine
  distinctions, and more time per training step
- **more data** = more to learn from before you start memorising
- at some point one of the two stops being the limiting factor, and which one
  it is at 1 MB is group 4's project

For scale: GPT-2 small is 124M parameters, roughly 70× ours, trained on about
40,000× more text.

---

## 6 · Training, validation, and overfitting

The corpus is split: 90% to train on, 10% held back. The model never sees the
held-back part during training, so its loss there — the **validation loss** —
is an estimate of how well it handles text it has not memorised.

**Overfitting** is when training loss keeps falling while validation loss
starts to rise: the model is memorising its training text rather than learning
the language. In our longer run that happens at **step 4,750** — validation
bottoms out at 1.2097 and is back up to 1.2158 by step 5,000, while training
loss is still dropping.

The config sets `always_save_checkpoint = False`, so the file on disk is the
*best-validation* model, not the last one.

One wrinkle specific to text: our `prepare.py` splits at a **record boundary**,
not at an arbitrary character. If you cut in the middle of an abstract, the
first half goes to training and the second half to validation — and the
validation loss flatters you, because the model has already read the opening of
the passage it is being scored on. That is the Project 1 leakage rule in a new
costume.

---

## 7 · Sampling: temperature and top-k

The model gives you a probability for all 81 characters. You still have to pick
one.

**Temperature** divides the model's scores before they become probabilities.
Below 1 it sharpens the distribution toward the most likely characters; above 1
it flattens it toward the unlikely ones.

| temperature | what you get |
|---|---|
| 0.3 | repetitive and safe; loops on stock phrases like "there was no significant difference between the two groups" |
| 0.8 | the useful setting: fluent, varied, confidently wrong |
| 1.2 | invented words, broken brackets, headings in the wrong place |

**top-k** throws away everything outside the k most likely characters before
sampling. `--top_k=200` with an 81-character vocabulary does nothing at all;
`--top_k=5` is a hard constraint. Worth trying once to see how much work it was
or was not doing.

Neither of these changes what the model knows. They change how much risk you
take when you sample from it, which is why group 6's human study has to control
for temperature.

---

## 8 · Why it has no facts, and never will

Nothing in the training procedure ever told the model whether a sentence was
true. It was shown a megabyte of text and rewarded for predicting the next
character. So it learned:

- which characters follow which — spelling, in effect
- which words cluster — medical register
- the shapes documents come in — `METHODS` after `BACKGROUND`, when it can see
  that far
- the *format* of evidence — `p < 0.001`, `(n = 42)`, `95% CI`

and it learned all of that from form alone. It has no mechanism for checking a
claim, because it was never given one. When it writes

> `(24.68% vs 3.7%, P = 0.030)`

every part of that is formatted correctly and none of it refers to anything.
The model is not lying, and it is not confused. It is doing exactly the job it
was trained for, and that job never included being right.

This is the thing the whole assignment is circling. Modern systems bolt
retrieval, instruction tuning and human feedback on top of this base to make
the output more often true — but the base is still a next-token predictor, and
the failure mode you are about to measure on a 1.8M model is the same failure
mode that makes a 500-billion-parameter model cite a paper that does not exist.

---

## 9 · The ten-word glossary

| | |
|---|---|
| **vocabulary** | the set of distinct symbols the model can read and write (ours: 81 characters) |
| **token** | one symbol from the vocabulary; for us, one character |
| **block_size / context** | how many previous tokens the model can see (ours: 192) |
| **parameter** | one adjustable number inside the model (ours: 1.79 million) |
| **iteration / step** | one batch of examples, one adjustment of the parameters |
| **batch_size** | how many chunks of text are processed per step (ours: 32) |
| **epoch** | one pass over the whole training set |
| **loss** | −log probability of the right answer, averaged; lower is better |
| **validation loss** | the same, on text held out of training |
| **temperature** | how adventurously you sample when generating |

---

## 10 · The three commands you will run most

```bash
uv run python data/<yourdata>/prepare.py                       # text -> train.bin, val.bin
uv run python train.py config/train_bme_abstracts.py --device=mps
uv run python generate.py --device mps --samples samples.txt
```

and the one that tells you whether any of it worked:

```bash
uv run python evaluate_samples.py --corpus data/<yourdata>/input.txt \
                                  --samples samples.txt --self-test
```

`INSTRUCTIONS.md` has the detail, including the two traps that will waste your
first afternoon if nobody warns you: `--start='=== ABSTRACT ==='` crashes
nanoGPT's argument parser (use `--start=FILE:prompt.txt`), and `sample.py`
imports `tiktoken` even though a character model never uses it.
