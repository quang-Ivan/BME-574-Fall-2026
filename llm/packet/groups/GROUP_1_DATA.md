# Group 1 — The data
## Does it learn the writing, or does it learn the template?

Read `PRIMER.md` first, especially §2 (loss as a probability) and §8 (why it
has no facts).

---

## 1 · The question

Some biomedical text is almost entirely boilerplate. A radiology report, a
510(k) device summary, a patent claim — strip out the handful of details that
change and what remains is a form with blanks in it. Other biomedical text is
ordinary prose: a review article, a textbook chapter, a discussion section.

Train the same model on each. **Does a low loss on templated text mean the
model learned the language, or only that there was not much language there?**

---

## 2 · Why anyone should care

Someone, soon, will propose using a language model to draft structured clinical
documents — discharge summaries, radiology impressions, regulatory
submissions — and will show you an impressively low perplexity to prove it
works. Your job is to be able to say whether that number means anything.

If a model scores brilliantly on templated text simply because the text was
templated, then the benchmark is measuring the corpus, not the model. That is a
reviewing skill, and it is the one this project teaches.

---

## 3 · What you are looking for

Here is the phenomenon in miniature. Two made-up corpora of the same size:

**Corpus A, templated.** A thousand records like
`IMPRESSION: No acute cardiopulmonary process. No pleural effusion.`
with a few words varying. A model can get almost all of it right by learning
the skeleton and guessing in the gaps. Loss will be very low.

**Corpus B, prose.** A thousand paragraphs of a textbook. Every sentence is
differently shaped. Loss will be much higher.

Now: which model understands more English? Obviously B's. And which one has the
better number? A's. **That inversion is the result you are chasing**, and your
job is to demonstrate it on real text and quantify how big it is.

---

## 4 · Your corpora

You need **two corpora of 1,115,000 ± 2% characters**, from your area of
interest, as far apart on the templated-to-prose axis as you can find. Some
pairings that work:

| templated end | prose end |
|---|---|
| openFDA 510(k) `statement_or_summary` | review articles on the same device class (Europe PMC OA) |
| openFDA drug label sections (SPL) | pharmacology review articles |
| USPTO patent claims | the "Background of the Invention" sections of the same patents |
| ClinicalTrials.gov eligibility criteria | the discussion sections of the trials' publications |
| radiology report impressions | imaging methods papers |

The last column of each row is the harder one to collect, so start there.

A **third corpus in the middle** — structured abstracts, for instance, or the
shipped corpus itself — turns your two points into a trend. Strongly
encouraged, not required.

`A6_SPEC.md` §4 has the sources and the licensing rules. Both corpora need a
manifest.

---

## 5 · What to hold fixed

Everything except the text:

| hold fixed | value |
|---|---|
| corpus size | 1,115,000 ± 2% characters |
| config | `train_bme_abstracts.py`, unmodified |
| iterations | 2,500 |
| seed | the default |
| the evaluator | `evaluate_samples.py`, unmodified |

If your two corpora have different vocabulary sizes — and they will — report
both. That difference is part of the story and §7 tells you how not to let it
wreck the comparison.

---

## 6 · What to measure

Four things per corpus. The first is model-free and you can do it on day one,
before any training:

**(a) The gzip ratio.** `gzip -9` the corpus and convert to bits per character:
`bits_per_char = 8 × compressed_bytes / raw_bytes`. This is a measure of how
repetitive the text is with no model involved at all. For reference, the
shipped corpus gzips to **2.623 bits/char**.

**(b) Validation loss**, converted to bits per character (divide nats by ln 2).
Put it next to the gzip number. The gap between them is *how much the model
added over a general-purpose compressor*. The shipped corpus: gzip 2.623,
model 1.948 at 2,500 iterations — the model gained 0.675 bits/char.

**That gap, not the loss, is your main measurement.** A corpus where gzip and
the model land close together is one where there was little for the model to
add.

**(c) The FORM and FACT table** from `evaluate_samples.py`, both corpora.

**(d) Vocabulary growth.** Walk through the corpus and record the number of
distinct words seen after every 10,000 characters. Plot the two curves. A
templated corpus flattens early; prose keeps climbing. Roughly twenty lines of
Python.

---

## 7 · The trap

**You cannot compare cross-entropy between two different corpora and conclude
that one model is better.**

Different text has different intrinsic entropy. A model that has done nothing
but memorise a template will beat a model that has learned English, on loss,
every time — and the sentence "corpus A reached loss 1.1 and corpus B reached
1.6, so the model learned A better" is exactly wrong. It learned A *more
completely* because there was less of A to learn.

Three ways to stay honest, and you should use at least two:

1. **Quote the gzip floor alongside every loss.** A model at 1.1 bits/char on
   text that gzips to 1.3 has added almost nothing. A model at 1.6 on text that
   gzips to 2.8 has added a great deal. Same two models, opposite conclusion.
2. **Lean on the FORM and FACT metrics**, which are percentages of things that
   are either right or wrong and are therefore comparable across corpora in a
   way that loss is not.
3. **Report the vocabulary size of each corpus.** Loss is per-symbol, and a
   corpus with 95 symbols is being scored on a harder problem than one with 70.

If your report contains a direct loss-versus-loss comparison with no floor
beside it, you have fallen in — and this is the most natural mistake in the
whole assignment, because both numbers come out of the same script looking
identical.

---

## 8 · What I expect, and what a null looks like

**Expected.** The templated corpus reaches a much lower loss, much better FORM
scores, and samples a non-expert would struggle to tell from the real thing.
Its gzip ratio is also much lower, and once you divide through by that, most or
all of the apparent advantage disappears.

**A null result.** The gap between model and gzip is about the same for both
corpora. That would mean the model is adding a constant amount of
understanding regardless of genre, which is interesting and not what I expect.

**The result that would surprise me most** is the prose corpus scoring better
on FORM. If you see it, check your delimiter handling before you believe it.

---

## 9 · Where you have freedom

- **Which two genres**, entirely your call. Pick things you want to read.
- **A third or fourth corpus** to make it a trend instead of a contrast.
- **Your own templatedness measure.** gzip is crude. You could count repeated
  n-grams, measure type-token ratio, or compute the entropy of a simple bigram
  model over words. Inventing a better one and showing it ranks your corpora
  the same way gzip does is a genuine contribution.
- **An ablation**, if you have time: take your templated corpus, strip the
  boilerplate, and retrain on what is left. How much of the loss was the form?

---

## 10 · Budget and milestones

Two runs required (~70 min of compute), four if you do the trend version.
Nearly all your effort is corpus collection — budget accordingly.

| by | have |
|---|---|
| Tue 24 Nov | shared control run reproduced; both corpus sources identified; 100 KB of each pulled |
| Mon 30 Nov | both corpora at full size, manifests written, gzip ratios computed |
| Wed 2 Dec | both training runs done |
| Fri 4 Dec | vocabulary-growth plot and the bits-per-character comparison figure |

**Minimum viable result:** two corpora, one run each, the gzip-versus-model
table, and the honest statement that a loss comparison alone would have
misled you.
