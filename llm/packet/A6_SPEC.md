# BME 574 · Assignment 6 (capstone)
## Six groups, six questions about what a language model actually learns

**Assigned** Monday 23 November 2026 · **Presentations** Monday 7 December, in
class · **Report due** Friday 11 December · **Worth 30% of the course grade**

---

### Read these, in this order

1. **`PRIMER.md`** — what a language model is and what every number means.
   Written for someone who has never seen one. Start here even if you think
   you know; every example in it was measured on your corpus.
2. **`INSTRUCTIONS.md`** and **`UV_SETUP.md`** — getting it running.
3. **This document** — the frame: what everyone does, how corpora work, the
   calendar, the grading.
4. **`groups/GROUP_n_*.md`** — your group's actual brief. This is the detailed
   one.

### The shape of it

Everybody runs the same pipeline and the same shared control. Most groups
build their own corpus in a subject they care about — §2.2 says exactly how
much your project depends on that, and what the fallback is if it does not come
together. **Each group then owns a different question**, and on 7 December the
six talks go in a fixed order, because together they are one argument about
what determines what a language model learns:

| | group | the axis | the question |
|---|---|---|---|
| 1 | | **the data** | does it learn the writing, or just the template? |
| 2 | | **the representation** | what does a tokeniser do to a technical vocabulary? |
| 3 | | **the architecture** | can you train your way out of a context limit? |
| 4 | | **the scale** | more parameters or more text? |
| 5 | | **the risk** | can you release a model trained on sensitive text? |
| 6 | | **the measurement** | do our metrics measure what we think they do? |

Nobody is repeating the demo. The demo is the control condition that all six of
you share.

---

## 1 · Why these six and not an open choice

The reference run in `RESULTS.md` found something more interesting than the
"fluent but wrong" result I expected. A 1.8M-parameter model trained for half
an hour on 1.1 MB of abstracts writes a real section heading 33 times out of
33, and a legal p-value 29 times out of 29 — both at the rate real abstracts
manage. Then it closes its brackets in 7 abstracts out of 17 against a ceiling
of 97%, and gets its section order right in 7 of 17 against 93.9%. Training it
twice as long moves the vocabulary from 87.1% to 93.5% real words and moves the
section ordering from 41.2% to 45.8% — almost nothing — while verbatim copying
from the training text rises sharply.

So there are at least three different things going on, and the single reference
run cannot tell them apart:

- things the model gets right immediately and for free,
- things more training will never fix,
- things that get *worse* as you train.

Each of the six projects takes one knob that might explain part of that, turns
it, and measures. That is why no two of you should be doing the same thing: the
interesting result is the six of them next to each other.

---

## 2 · The common core (every group, identically)

### 2.1 The shared control run

Run the shipped corpus exactly as `INSTRUCTIONS.md` describes, once, at the
2,500-iteration reference config. Confirm you reproduce the reference numbers
to within a few percent.

This is **not** busywork. It is the control every one of your six experiments
is measured against, it proves your environment works before you have anything
at stake, and it is the one condition all six talks have in common. **Do it in
the first two days**, before the Thanksgiving break, so that if something is
broken you find out while there is time.

Report the step-0 loss against ln(81) = 4.3944 and say whether your run matched
the reference within noise.

### 2.2 Your corpus — and how much freedom you have here

**Yes: the default is that each group builds its own corpus.** That is where
most of the freedom in this capstone lives, and it is the part that lets you
work on something you actually care about. But read the whole of this section
before you panic about the calendar, because the requirement is softer than it
first looks.

**The contract.** If you build your own, it must be **1,115,000 characters
± 2%**, in the same record format as the shipped one:

```
=== ABSTRACT ===
SECTION NAME
prose...

SECTION NAME
prose...

```

Rename the delimiter if your text is not abstracts — `=== REPORT ===`,
`=== CLAIM ===`, `=== LABEL ===` — but keep exactly one delimiter, keep it
rare, and keep it on its own line. If your text has no natural sections, drop
the headings and say so; that is itself a finding, and group 1 and group 3 both
want to hear about it.

**The size is fixed on purpose.** 1,115,394 characters is tiny-shakespeare, the
corpus every published nanoGPT number refers to. Holding it constant is what
makes your result comparable to the reference run, to the other five groups,
and to Karpathy's. Changing corpus size is group 4's variable and nobody
else's.

**How much your project actually needs it:**

| group | own corpus | why |
|---|---|---|
| 1 — data | **required, and you need two** | the corpora *are* the experiment |
| 2 — representation | **strongly wanted** | the tokenisation result depends on your domain's vocabulary |
| 5 — risk | **strongly wanted** | you need a corpus with identifier-shaped strings in it |
| 3 — architecture | optional | your variable is `block_size`; a second corpus is a replication, not the experiment |
| 4 — scale | optional | your variables are model and data size |
| 6 — measurement | optional | you can rate other groups' samples, and probably should |

**The guarantee.** The shipped 1.1 MB corpus is always an acceptable fallback.
If your source rate-limits you, or the licence turns out to be unusable, or you
simply run out of November, fall back to it, say so in one sentence, and lose
nothing on the experiment itself. You will lose some of the 15 corpus points
and keep all 25 experiment points. **Nobody should arrive on 7 December with no
result because a corpus did not come together.**

**What a corpus must ship with:** a **manifest** — one row per source document
with whatever identifiers the source provides and its licence — and a paragraph
on what you cleaned and why. `make_bme_corpus.py` shows the pattern and
`build_corpus_from_pubmedrct.py` shows the cleaning. §4 has the sources.

### 2.3 The common table

Run `evaluate_samples.py --self-test` on your corpus and your samples, and put
the resulting table in your report. Every group reports it, for the shared
control and for their own corpus, so the six sets of numbers can be laid side
by side on 7 December.

Budget: the control run plus your corpus run is about 70 minutes of compute and
perhaps four hours of work. Everything after this is your project.

---

## 3 · The six projects

**Each group has a brief of its own in `groups/`.** Those are the real
instructions — what you are investigating, worked examples, step-by-step
commands, what to measure and how to read it, what I expect, the
methodological trap, where you have freedom, and a week-by-week plan. Read
`PRIMER.md` first; it teaches the vocabulary and nothing in it assumes you have
seen a language model before.

The briefs live in `groups/`, one file per group.

| | brief | the one-line version | runs |
|---|---|---|---|
| 1 | `GROUP_1_DATA` | Train on templated text and on prose. Does a low loss mean it learned the language, or that there was no language there? | 2–4 |
| 2 | `GROUP_2_TOKENISATION` | GPT-2's tokeniser spends 7 tokens on *thrombocytopenia* and 1 on *patients*. What does that cost, and is your own tokeniser worth it at 1 MB? | 3 |
| 3 | `GROUP_3_CONTEXT` | 88% of the time the model cannot see the previous section heading. Is that why it gets section order wrong — and does more context fix what more training could not? | 4–5 |
| 4 | `GROUP_4_SCALE` | Model size against corpus size. Where does adding parameters stop paying, and where does adding text stop paying? | 6–9 |
| 5 | `GROUP_5_PRIVACY` | Plant synthetic identifiers at 1, 2, 4, 8, 16, 32 repetitions in one corpus. How many times must something appear before the weights give it up? | 2 |
| 6 | `GROUP_6_MEASUREMENT` | Run a blind human study. Does any automatic metric predict whether a person is fooled — and is the instrument the other five groups used sound? | 0–2 |

### What every brief has in common

Each one names **the trap**: the specific methodological mistake that would
quietly produce a confident wrong answer. These are not decoration. In five of
the six, the trap is the most likely route to a result that looks clean and is
not, and addressing it is worth 20 of the 100 points. Addressing it means
naming it, saying how you checked, and showing the check.

Each one also has a **"where you have freedom"** section. The briefs are a
floor, not a ceiling — they tell you enough to produce a solid result, and then
list the directions I would push if the project were mine. A group that takes
one of those and runs with it will score better than a group that follows the
brief exactly. If you want to go somewhere not on the list, send me two
sentences.

Each one ends with a **minimum viable result** — the thinnest version that
still counts as having done the assignment. Know what yours is before the
break.

## 4 · Where to get a corpus

Your corpus has to be something you may lawfully redistribute to me and discuss
in public. That rules out the big clinical datasets — MIMIC, eICU, i2b2 — whose
data use agreements take weeks and forbid redistribution. It is a real
constraint and working within it is part of the assignment.

| area of interest | source | what the text is | licence |
|---|---|---|---|
| anything in the literature | **Europe PMC** open-access subset | abstracts and full texts; change the query in `make_bme_corpus.py` | per-article; filter to CC-BY / CC0 |
| medical devices | **openFDA 510(k)** | `statement_or_summary`, `decision_description` | CC0 1.0 (see caveat) |
| device safety | **openFDA device adverse events (MAUDE)** | narrative at `mdr_text.text`, typed by `text_type_code` | CC0 1.0 (see caveat) |
| drugs, pharmacology | **openFDA drug labels** | structured product labelling sections — extremely templated, good for group 1 | CC0 1.0 (see caveat) |
| clinical research | **ClinicalTrials.gov API v2** | brief summaries, detailed descriptions, eligibility criteria | US government work; confirm terms |
| imaging, radiology | **Open-i / Indiana chest X-ray reports** (NLM) | findings and impression sections — highly templated | check the collection's terms |
| molecular, genomics | **UniProt** entry comments; **Gene Ontology** term definitions | functional descriptions | CC BY 4.0 |
| devices, instrumentation | **USPTO** full-text patents | claims and descriptions — the most templated English in existence | US government work, public domain |
| signals | PMC OA articles on ECG / EEG / biosignal processing | abstracts and methods sections | per-article; filter to CC |

**What I verified and what I did not.** I confirmed from openFDA's own terms
page that its content is public domain under **CC0 1.0** unless marked
otherwise, and from its field reference that device adverse-event narrative
prose sits at `mdr_text.text` alongside `text_type_code`, whose values include
"Description of Event or Problem" and "Manufacturer Evaluation Summary". I
confirmed 510(k) exposes `statement_or_summary` and `decision_description`.

I could **not** reach the pages documenting openFDA's endpoint URLs, `limit`
maximum, paging or rate limits, nor ClinicalTrials.gov's v2 base URL and field
names — those hosts are blocked from where I work. Read the current docs before
you build against them, and put what you find in your report.

**One caveat with teeth:** openFDA's terms say that some of its content is not
public domain, and GMDN device terminology in particular is licensed — its
terms state that using GMDN content *for AI training purposes* requires a
licence from the GMDN Agency. If you use openFDA device data, strip the GMDN
term fields and say in your manifest that you did. That is exactly the kind of
clause that gets missed, and noticing it is worth points.

**Your corpus must come with a manifest** listing every source document and its
licence, and a paragraph on what you cleaned. `make_bme_corpus.py` shows the
pattern; `build_corpus_from_pubmedrct.py` shows the cleaning. Note that
`make_bme_corpus.py` has never been run against the live API — if you use it,
you are also debugging it, and I will count that as work.

---

## 5 · Who does what

Rank the six projects 1–6 by preference and send me the list by **Tuesday 24
November**. I will allocate so that every project is taken exactly once,
honouring first choices where I can. If two groups want the same one, the
tie-break is whose corpus plan fits the project better — group 1 needs someone
with access to two genuinely different genres, group 5 needs a corpus with
identifier-shaped strings already in it.

You may propose a seventh question instead. Send me two sentences and I will
answer within a day. The bar is that it has to be a question the other five
cannot answer, and it has to have a possible null result.

---

## 6 · The calendar, which is tighter than it looks

Thanksgiving recess runs 25–29 November, so between assignment and
presentation there are about **eight working days**.

| by | have done |
|---|---|
| **Tue 24 Nov** | environment working, shared control run reproduced, preference list sent |
| **Tue 24 Nov** | corpus source chosen and a first 100 KB pulled — enough to know it is obtainable |
| **Mon 30 Nov** | full corpus built, manifest written, your own-corpus run done |
| **Wed 2 Dec** | first experimental condition run; you know how long a cell takes |
| **Fri 4 Dec** | all runs done, the main figure drawn |
| **Sun 6 Dec** | slides |
| **Mon 7 Dec** | present |
| **Fri 11 Dec** | report |

**Get the control run and the corpus done before the break.** Every failure
mode in this assignment is a slow one: an API that rate-limits you, a corpus
that turns out to be 300 KB, a training run that takes three hours because the
config was wrong. None of those is fixable on 5 December.

**The minimum viable result**, if everything goes wrong: your own corpus,
trained once, with the common table against the shared control, plus two
conditions of your variable rather than five. That is a real, if thin, answer,
and it is worth far more than an ambitious plan with no numbers. Aim high and
protect the floor.

---

## 7 · Deliverables

| | |
|---|---|
| **Code** | scripts or notebook, running top to bottom, with all training logs |
| **Corpus** | `input.txt` is 1.1 MB — ship the **manifest and the builder**, not the corpus or the checkpoints |
| **`REPORT.md`** | four to six pages, structure below |
| **`AI_USE.md`** | which tools, for which cells or which questions |
| **Presentation** | 10 minutes plus 3 for questions, Monday 7 December |

### The report

1. **Your corpus.** Source, licence, how you built it, what you cleaned, what
   you had to throw away. The manifest summary.
2. **The shared control.** Did you reproduce the reference numbers? The step-0
   loss against ln(81)?
3. **The common table**, your corpus against the shared control.
4. **Your experiment.** The question, what you varied, what you held fixed,
   **how you avoided your project's trap**, the figure, the answer.
5. **The null you were prepared to accept**, and whether you got it.
6. **One paragraph for the other five groups**: what does your result imply for
   theirs? The person reading your section on 7 December is the group whose
   axis you just constrained.

### The presentation

Ten minutes, in the order in §1 of the table at the top — data, representation, architecture, scale,
risk, measurement. Each talk should open by stating what the previous one
established, so the hour builds instead of resetting six times.

One figure explained properly beats six flashed past. Show one generated sample
and walk the room through what is wrong with it.

---

## 8 · How it is graded

| component | points |
|---|---|
| Corpus: built to spec, manifest, licence stated, cleaning documented | 15 |
| Shared control reproduced, and the common table reported | 15 |
| Method kept honest — **the trap addressed explicitly**, fixed seeds, held-constant variables named, numbers matching your own logs | 20 |
| The experiment: a real question, a real measurement, a figure that answers it | 25 |
| Report | 15 |
| Presentation | 10 |

**A null result is a full-credit result.** If context length turns out not to
drive long-range structure, or the automatic metrics turn out not to predict
human judgment, report it cleanly and you have done the assignment. This has
been the rule since Project 1.

**The trap line is worth 20 points on its own.** I would rather read "we
realised our cross-corpus loss comparison was meaningless and here is what we
did instead" than a clean-looking result that quietly contains the error.
Addressing the trap means naming it, saying how you checked, and showing the
check — not asserting that you avoided it.

Accuracy is not graded. Neither is how impressive the samples look.

---

## 9 · Two things that will cost you points

**Numbers in the report that are not the numbers in your logs.** The most
common deduction all term, and entirely avoidable: if you re-run anything,
re-read the report against the new output before submitting.

**Submissions carrying the corpus, the environment or the checkpoints.**
`ckpt.pt` is about 21 MB, `input.txt` is 1.1 MB, `.venv/` is hundreds. Ship the
code, the manifest, the logs, the report and the figures. The `.gitignore` in
`UV_SETUP.md` §5 covers it.
