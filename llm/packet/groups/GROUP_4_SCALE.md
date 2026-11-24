# Group 4 — The scale
## More parameters, or more text?

Read `PRIMER.md` first, especially §5 (parameters) and §6 (overfitting).

---

## 1 · The question

You have a laptop and an afternoon. Spend it on a bigger model or on more
training text?

For very large models there is a well-known answer — the two should grow
together in a fixed ratio, and most early large models were far too big for the
data they were trained on. **Does that hold three orders of magnitude down, on
a 1 MB corpus and a model you can train over lunch?**

---

## 2 · Why anyone should care

This is the question behind every "should we fine-tune a bigger model?"
conversation you will ever be in. The honest answer is usually "no, get more
data", and being able to show *where the crossover is* for a problem the size
of yours is worth more than citing a paper about models a hundred thousand
times larger.

It also connects directly back to Project 3's capacity sweep, where you found
that test accuracy kept improving even as the train/test gap widened — the
classical U-curve did not appear. Here you have a cleaner instrument and can
look again.

---

## 3 · What you are varying

A grid. Model size across roughly:

| name | layers | heads | embedding | block | parameters | ms/iter (2-core CPU) |
|---|---|---|---|---|---|---|
| XS | 3 | 3 | 96 | 128 | ~0.2 M | — |
| S | 4 | 4 | 128 | 128 | **0.81 M** | **323** |
| M | 4 | 4 | 192 | 192 | **1.79 M** | **830** |
| L | 6 | 6 | 240 | 256 | **4.23 M** | **2,626** |

(the three bold rows are measured; XS is yours to size)

crossed with corpus size at **25%, 50%, 100%** of your 1.1 MB.

You do **not** need all twelve cells. A sensible subset that lets you see both
margins is fine — for instance the full model-size sweep at 100%, the full
corpus sweep at S and M, and the corners. Say which cells you skipped and why.

**Use the S config (323 ms/iter, 13 min per 2,500-iteration run) as your
workhorse**, not M. Twelve cells at M is seven hours; at S it is under three.

---

## 4 · What to measure

**(a) Validation loss per cell**, in bits per character so the axis is
interpretable.

**(b) The best-validation step per cell.** Smaller corpora should hit their
turn earlier. Our full-corpus run turns at step 4,750; at 25% of the data it
should turn considerably sooner, and plotting *where the turn is* against
corpus size is a second, independent figure.

**(c) The FORM score per cell**, because loss and usefulness are not the same
thing and you have the instrument to show it.

**(d) Wall-clock time per cell.** This turns your figure from "loss versus
parameters" into "loss versus compute spent", which is the question anyone
actually has.

**(e) The crossover.** Where does adding parameters stop paying? Where does
adding data stop paying? Those two numbers are your result.

---

## 5 · The trap

**When you shrink the corpus, hold the validation set fixed.**

The obvious way to make a 25% corpus is to take the first quarter of the file
and run `prepare.py` on it. That script splits off the last 10% as validation —
so your 25% cell is being scored on a *different* validation set from your 100%
cell, and none of your losses are comparable. You will produce a smooth,
plausible, entirely meaningless curve.

Do it this way instead:

1. Split the records **once**, at full corpus size: 549 training records, 61
   validation records (or whatever your corpus gives).
2. Freeze the 61 validation records. Write them to `val.bin` once and never
   touch them again.
3. For each corpus-size cell, subsample **only the training records** — 25% of
   549, 50% of 549 — and build `train.bin` from that.

Now every cell is scored on identical held-out text and the losses mean
something.

**The second half of the trap**: smaller corpora reach more epochs per
iteration. At 2,500 iterations, a 25% corpus has been through its training
text four times as often as the full corpus has. Decide whether you are holding
**iterations** or **epochs** constant, say which, and know that they answer
different questions:

- fixed iterations = "same compute budget, which spend is better?"
- fixed epochs = "same number of passes over the data, does more data help?"

Both are legitimate. Doing one while describing the other is not.

---

## 6 · What I expect, and what a null looks like

**Expected.** At 1 MB the data is binding long before the parameters are.
Going from 0.8 M to 4 M parameters should buy little and overfit sooner;
going from 25% to 100% of the corpus should buy a lot at every model size.
The crossover — the largest model that is still worth its parameters on 1 MB —
is probably between 1 M and 3 M, but that is a guess and your job is to replace
it with a measurement.

**A null result.** Loss falls with parameters all the way to 4 M with no sign
of overfitting. That would mean 1 MB is enough data for a 4 M model, which
would surprise me, and you should check your validation set is really held out
before you believe it.

**The subtle result.** Loss and FORM may disagree: a bigger model might score
better on loss while writing worse-looking abstracts, because it is memorising.
Check the novel-12-gram number per cell — if it falls as parameters rise, that
is memorisation and it is the same phenomenon group 5 is studying from the
other side.

---

## 7 · Where you have freedom

- **Which cells**, and whether to extend the model axis further up or the data
  axis further down.
- **Depth versus width.** Instead of varying total parameters, hold them fixed
  and trade layers against embedding size. 8 layers × 96 wide versus 3 layers ×
  192 wide at the same parameter count. Which shape suits a 1 MB corpus?
- **Your own corpus**, which may behave differently from the shipped one —
  especially if it is more templated, in which case a small model may saturate
  it entirely. Compare notes with group 1.
- **Extending the data axis upward.** Nothing stops you building a 2 MB or 4 MB
  corpus and adding cells to the right. If the data really is binding, that is
  where the interesting part of the curve lives, and it is the single most
  valuable extension of this project.
- **A compute-optimal estimate.** If you have enough cells, fit the frontier
  and state the parameters-per-character ratio that was best. Then compare it
  with the published ratio for large models and say whether it holds.

---

## 8 · Budget and milestones

The heaviest of the six projects, which is why you get the fast config. Six to
nine cells at the S config is about two hours of compute; plan for runs to be
going in the background most of the week.

| by | have |
|---|---|
| Tue 24 Nov | shared control reproduced; the frozen validation split built and checked |
| Mon 30 Nov | the grid written down with iteration counts per cell; two cells run |
| Wed 2 Dec | most cells done; you know how long one takes |
| Fri 4 Dec | the loss-versus-parameters figure with one line per corpus size |

**Minimum viable result:** three model sizes at full corpus and one model size
at three corpus sizes — five cells, an L-shape rather than a grid — with the
frozen validation set and an explicit statement of whether you held iterations
or epochs constant.
