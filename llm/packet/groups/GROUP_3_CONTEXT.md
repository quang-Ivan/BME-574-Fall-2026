# Group 3 — The architecture
## Can you train your way out of a context limit?

Read `PRIMER.md` first, especially §4 (the context window). Your project is
built on the table in that section.

---

## 1 · The question

Our model gets section ordering right 41% of the time, against 94% for real
abstracts. Training it twice as long moved that to 45.8% — almost nothing —
while every *local* thing it does improved.

The hypothesis is that this is not a training problem at all. It is that the
model cannot see far enough back to know what it already wrote.

**Is the binding constraint the context window, and if so, does widening it fix
what more training could not?**

---

## 2 · Why anyone should care

Every complaint anyone makes about a language model losing the thread — a
summary that contradicts itself three paragraphs in, a discharge note that
lists a medication it already said was discontinued — is this phenomenon,
scaled up. Knowing whether the fix is *more training* or *more context* is
worth knowing, because one of them is cheap and the other is not.

You are also going to produce the cleanest causal story of the six projects,
because you have a prediction derived from the data before any model is
involved.

---

## 3 · The prediction you are testing

To write `RESULTS` in the correct place, the model has to remember that it
already wrote `METHODS`. In the shipped corpus the mean distance from one
section heading to the next is **436 characters** (median 387). So for any
context window, you can compute in advance what fraction of the time the
previous heading is still visible:

| context window | share of heading-to-heading gaps that fit inside it |
|---|---|
| 64 | 0.3% |
| 128 | 3.2% |
| **192 (ours)** | **12.0%** |
| 256 | 25.5% |
| 384 | 49.6% |
| 512 | 67.6% |
| 768 | 90.3% |

**If the hypothesis is right, your measured section-ordering score should
track that curve.** If section ordering stays flat at 41% while visibility goes
from 0.3% to 68%, the hypothesis is wrong and something else is the limit.

Compute this table for **your own corpus** before you train anything. It takes
twenty lines of Python, costs no compute, and it is your pre-registered
prediction. Put it on a slide next to your result.

---

## 4 · What you are varying

`block_size` across **64, 128, 192, 384**, and 512 if you have the patience.
Everything else held constant — which is harder than it sounds, and is §6.

You can use the shipped corpus for this; your variable is the architecture, not
the data. But a corpus of your own, with a different section structure and
therefore a different gap distribution, gives you a second curve and makes the
result much stronger. If your corpus has sections every 200 characters and the
shipped one has them every 436, the two curves should be offset in a
predictable way. That is a real replication.

---

## 5 · What to measure

The **long-range** metrics specifically. The local ones are already at ceiling
and will not move:

**(a) Section ordering** — `evaluate_samples.py` reports it.

**(b) Bracket balance** — also reported. An open parenthesis has to be
remembered until it is closed; measure the distribution of bracket-span lengths
in your corpus too, the same way you did heading gaps.

**(c) Record-boundary emission.** The cleanest single measure of "does it know
an abstract ends". Count how many record delimiters appear in a fixed number of
generated characters, and compare with the rate in the real corpus. At 2,500
iterations our model produced 17 records from 17 prompts — it essentially never
started a second one. At 5,000 it produced 24. Measure this properly across
your context sweep.

**(d) Your own long-range metric.** Invent one. Some candidates: does a number
introduced in METHODS reappear in RESULTS? Is the same disease named twice? Does
the abstract end with a conclusion-shaped sentence? You know your corpus; find
something that requires memory and count it.

**(e) The overlay.** Put the 2,500- and 5,000-iteration points from
`RESULTS.md` on the same axes as your context sweep, so the figure shows *more
training* and *more context* competing directly. That one figure is your talk.

---

## 6 · The trap

**Three things change when you change `block_size`, and only one of them is
what you are testing.**

**(a) Parameter count moves.** The model has a learned position embedding for
each position in the window, so the parameter count scales with `block_size`.
Going 192 → 384 adds parameters, and a bigger model might do better for reasons
that have nothing to do with memory. Compensate — trim the embedding width or a
layer — and **report the parameter count for every cell**. If your 384 run has
40% more parameters than your 192 run, you have measured capacity, not context.

**(b) Tokens per iteration moves.** Each step processes
`batch_size × block_size` characters. At a fixed 2,500 iterations, a 384-char
context sees twice the text that a 192-char context does. So hold **total
tokens seen** constant, not iterations:

```
iterations = total_tokens_target / (batch_size × block_size)
```

Pick a target — say 48 million characters, which is 2,500 iterations at our
32 × 192 — and compute the iteration count per cell. Put that column in your
results table.

**(c) Wall-clock moves.** Attention cost grows faster than linearly in context,
so a 384 run is more than twice as slow as a 192 run. An equal-wall-clock
comparison is a *different and also valid* experiment — "given one hour, spend
it on context or on steps?" — but it is not the same one. Say which you did. If
you have time, doing both is an excellent talk.

Most groups who get this wrong get it wrong at (b), because holding iterations
constant is the default and looks like holding something constant.

---

## 7 · What I expect, and what a null looks like

**Expected.** Section ordering climbs with context roughly in step with the
visibility table, and the two training points from `RESULTS.md` sit far below
the curve — i.e. context buys what training could not.

**A null result.** Section ordering stays flat as context grows. That would be
genuinely surprising and would mean the limit is something else: model
capacity, or the possibility that section order simply is not predictable from
preceding text at this scale. Either way, report it — and then check the one
thing that could produce a false null, which is that your model never had
enough capacity to use the extra context in the first place. A capacity control
(one run at 192 with the parameter count of your 384 run) settles it.

**A partial result is likely and is fine.** Context probably explains some of
the gap and not all of it. Quantifying "some" is the finding.

---

## 8 · Where you have freedom

- **Which long-range structures to define and measure.** This is the most open
  of the six projects on the measurement side — section order and brackets are
  my suggestions, not a limit.
- **Your own corpus as a replication**, with a different gap distribution.
- **The reverse experiment**: shorten the gaps instead of lengthening the
  window. Re-render your corpus with shorter sections, train at 192, and see if
  ordering improves. Same prediction, opposite intervention — and a much
  cheaper one.
- **Equal-tokens versus equal-wall-clock** as a second axis.
- **The BPE connection.** Group 2 will find that a 192-*token* window reaches
  about 934 characters. Switching tokeniser is another way to buy context.
  Compare notes with them before 7 December; if your numbers agree, that is a
  genuinely strong joint result.

---

## 9 · Budget and milestones

Four runs, five with 512. The 384 and 512 runs are slow — **start the longest
one first**, and use a smaller model if you need to keep each cell under an
hour.

| by | have |
|---|---|
| Tue 24 Nov | shared control reproduced; the visibility table computed for your corpus (no training needed) |
| Mon 30 Nov | the matched-parameter plan written down, with the parameter count and iteration count for each cell |
| Wed 2 Dec | the 384 run started and the 64/128/192 runs done |
| Fri 4 Dec | the overlay figure |

**Minimum viable result:** the visibility table for your corpus, plus three
context points at matched tokens, plus the honest statement of how you handled
the parameter-count problem. The visibility table costs nothing and is already
a finding — compute it on day one.
