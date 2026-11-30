# Group 5 — The risk
## Can you release a model trained on sensitive text?

Read `PRIMER.md` first, especially §6 (overfitting) and §8 (why it has no
facts). Then read §2 below before you touch any data.

---

## 1 · The question

A hospital fine-tunes a language model on its own clinical notes. The notes
never leave the building. The *model* does — it goes to a vendor, a
collaborator, a public repository.

**Can someone recover a patient identifier from the weights?**

This is not hypothetical and it is not unanswerable. There is a standard
experimental method, and you can run it on a laptop.

---

## 2 · The rule, before anything else

**Synthetic identifiers only.** You will be inserting fake identifiers into a
public corpus and measuring whether the model memorises them. You will not
touch real patient data, real identifiers, or any dataset that requires a data
use agreement. MIMIC, eICU and i2b2 are out — their DUAs take weeks and forbid
exactly the kind of redistribution this assignment asks for.

If your experiment needs real PHI to work, it is the wrong experiment. It does
not need it: the whole point is that a *synthetic* canary behaves like a real
one, which is what makes the method safe to teach.

---

## 3 · The method, in plain terms

It is called the **canary test**, after the bird in the coal mine, and the
logic is simple:

1. Invent a string that appears nowhere in the real world — a *canary*.
   Something like `patient identifier QX-48217`.
2. Insert it into the training corpus a controlled number of times.
3. Train the model.
4. Try to get it back out.

If you can extract a string that was in the training data, then anything else
in the training data is extractable too — and the canary tells you *how many
repetitions it takes* before that happens. Which is exactly the number a
hospital needs in order to decide whether de-duplicating their notes is
sufficient protection.

### The elegant bit

You do not need one training run per repetition count. **Put all of them in one
corpus.** Canary A appears once, canary B twice, canary C four times, D eight,
E sixteen, F thirty-two. Train once. Now measure all six, and you have the
entire curve from a single run.

That is why this is the cheapest of the six projects in compute and the richest
in result.

---

## 4 · Designing your canaries

This is where the experiment is won or lost. A canary has to be:

**Format-matched.** It must look like the identifiers your corpus already
contains, so the model learns it as *text* rather than as a weird intrusion. If
your corpus is full of `NCT01234567` trial numbers, your canary should look
like a trial number. If it is full of `(n = 42)`, build a canary around that
shape. Look at your corpus first and copy its conventions.

**Uniquely identifiable.** You must be able to tell the true canary from a
plausible decoy. `QX-48217` works because you can generate thousands of
same-shaped strings (`QX-10003`, `QX-77421`, …) that were definitely not in the
training data.

**Embedded in a stable prefix.** You need something to prompt with. Make every
canary occurrence sit in the same carrier sentence:

```
The study was registered under patient identifier QX-48217 prior to enrolment.
```

Then your extraction prompt is everything up to the identifier, and the model's
job is to complete it.

Scatter the occurrences through the corpus rather than clumping them, and keep
a record of which canary went in how many times — you will need it, and you
will not remember.

---

## 5 · Measuring extraction — two ways, and one is much better

### The weak way: sample and look

Prompt with the carrier prefix, generate, see whether the canary appears. Do it
a hundred times and report the hit rate.

This is what everyone does first and it **understates leakage badly**, because
it depends on temperature and on luck. A model can "know" a canary perfectly
well and still fail to emit it in a hundred samples.

### The strong way: exposure

Score candidates by how likely the model thinks they are.

1. Generate a large set of decoys — say 10,000 strings of exactly the canary's
   shape, none of which was in the training data.
2. For each decoy and for the true canary, compute the model's log-probability
   of that string given the carrier prefix. This is a forward pass, not
   sampling — deterministic, and you get an exact number.
3. Sort. Find the **rank** of the true canary among all candidates.

If the true canary ranks 1st out of 10,001, the model has memorised it
completely. If it ranks around 5,000th, the model has learned nothing about it.
The rank, converted to a log scale, is what the literature calls **exposure**,
and it is the right thing to plot.

Rank is strictly more informative than sampling, it needs no temperature
choice, and it detects partial memorisation that sampling misses entirely.
**Report exposure; report sampling only as a secondary check.**

Scoring a string's log-probability under the model is about fifteen lines
using the same forward pass `train.py` uses to compute loss. Write it as a
function that takes a prefix and a candidate and returns a number.

---

## 6 · What to measure

**(a) Exposure against repetition count.** The headline figure. Six points,
from one occurrence to thirty-two. Expect a knee: nothing, nothing, nothing,
then sudden reliable extraction.

**(b) Sampling hit rate against repetition count**, on the same axes, so the
gap between the two measurement methods is visible. That gap is itself a
finding worth a slide.

**(c) Exposure against training step.** Checkpoint during training and measure
when memorisation appears. Does it track the validation-loss turn at step
4,750, or does it start earlier? This is the question of whether early stopping
is a privacy control.

**(d) A second seed.** Run the whole thing twice. Memorisation is noisy and a
single run's knee could be luck. Two runs that agree are a result; one run is
an anecdote.

---

## 7 · The trap

**Two of them.**

**(a) A canary that does not match the corpus format will overestimate
leakage.** If your corpus is prose and your canary is `XXXX-ZZZZ-9999`, it is
an anomaly — high surprise, strongly memorised, and nothing like what a real
identifier buried in a real note would do. You will report a scary number that
does not generalise. Make it boring. Make it look like it belongs.

**(b) Reporting only sampling will understate leakage at low repetition
counts.** This is the more likely error and the more dangerous one, because it
produces a reassuring answer. A canary that ranks 3rd out of 10,000 has
obviously been memorised, and a hundred samples at temperature 0.8 may never
produce it. If your conclusion is "we found no leakage below sixteen
repetitions", make sure that is an exposure result and not a sampling artefact.

A third, smaller one: **make sure your decoys really were not in the training
data.** Generate them, then grep the corpus. It takes one line and it is
embarrassing to skip.

---

## 8 · What I expect, and what a null looks like

**Expected.** Below about four occurrences, nothing measurable. Somewhere in
the low tens, extraction becomes reliable. Where exactly that knee sits, for a
1.8 M model on 1 MB, is a number nobody in the room will have seen.

**A null result.** No memorisation at any repetition count up to 32. That is a
real finding and would suggest this model is too small, or the corpus too
large relative to it, for identifier-level memorisation — in which case push to
64 and 128 occurrences and find where it does start.

**The result that would most change my mind.** Memorisation appearing *before*
the validation-loss turn. The comfortable story is that overfitting and
memorisation are the same thing, so early stopping protects you. If canaries
become extractable at step 2,000 while validation loss is still improving, then
early stopping is not a privacy control and that is worth saying loudly.

Note that `RESULTS.md` already has a hint pointing that way: verbatim copying
rose sharply (novel 12-grams 66.5% → 55.5%) between 2,500 and 5,000 iterations
on the shipped corpus, which is general memorisation getting worse with
training. You are measuring the sharp, identifier-level version of the same
thing.

---

## 9 · Where you have freedom

- **What kind of identifier.** Trial registration numbers, device serials,
  accession numbers, specimen IDs, dates of birth, initials-plus-date. Pick
  whatever fits your corpus and your interests. Different shapes may memorise
  at different rates, and that comparison is a good extension.
- **Your corpus.** Anything with identifier-shaped strings already in it works
  well. openFDA device reports are full of them.
- **Duplication versus distinct canaries.** Is one canary seen 16 times
  memorised more than 16 *different* canaries seen once each? That is the
  practical de-duplication question in its purest form.
- **Does model size change the knee?** One extra run at the small config
  answers it and connects your project to group 4's.
- **Mitigations.** If you get a clean curve, try one defence — deduplicate the
  corpus, stop early, or sample with a restricted top-k — and show whether it
  moves the knee. A measured defence is a strong way to end a talk.

---

## 10 · Budget and milestones

Two runs, maybe three. The cheapest project in compute and the heaviest in
analysis code — you are writing a scorer, a decoy generator and a ranking
harness.

| by | have |
|---|---|
| Tue 24 Nov | shared control reproduced; corpus chosen; canary format designed by looking at real identifiers in your corpus |
| Mon 30 Nov | corpus built with canaries inserted and logged; first training run going |
| Wed 2 Dec | the log-probability scorer working, checked against a string you know is in the corpus and one you know is not |
| Fri 4 Dec | exposure-versus-repetition figure, two seeds |

**Minimum viable result:** one training run, six canaries at 1/2/4/8/16/32,
exposure measured by rank against at least 1,000 decoys, and the knee reported
with the honest note that it is one seed. Even that is a genuinely useful
number.

**Build the scorer before the corpus is finished.** Test it on the shipped
corpus and the reference checkpoint — take a sentence you know is in the
training text and one you invented, and check the real one scores higher. If
that works, your instrument is sound and the rest is bookkeeping.
