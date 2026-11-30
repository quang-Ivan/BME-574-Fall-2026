# BME 574 · Assignment 6 — LLM capstone packet

A character-level GPT trained on 1.1 MB of biomedical abstracts, built so the
class can measure the difference between how right its output looks and how
right it is.

**Read `RESULTS.md` first** — it is the measured reference run and it tells you
what the thing actually does before you commit a lecture to it.

| file | what it is | who it is for |
|---|---|---|
| `PRIMER.md` | what a language model is, for students who have not seen one; every example measured on this corpus | students, first |
| `A6_SPEC.md` | the assignment frame: common core, corpus policy, calendar, grading | students |
| `groups/GROUP_1..6_*.md` | the six detailed briefs — one per group | students |
| `INSTRUCTIONS.md` | setup, training, prompting, troubleshooting | students |
| `UV_SETUP.md` | environment setup with uv, and what not to install | students |
| `pyproject.toml` | the four dependencies, for `uv sync` | students |
| `RESULTS.md` | the reference run, every number measured | you |
| `loss_curve.png` | both training runs, with the overfitting turn marked | both |
| `bme_abstracts/input.txt` | the corpus, 1,115,181 characters, 610 abstracts | students |
| `bme_abstracts/corpus_manifest.csv` | one row per source abstract | both |
| `bme_abstracts/prepare.py` | the nanoGPT data module, record-boundary split | students |
| `train_bme_abstracts.py` | the training config, sized for a laptop | students |
| `generate.py` | draws the standard sample battery | students |
| `evaluate_samples.py` | scores samples on form and on fact | students |
| `make_bme_corpus.py` | rebuilds the corpus from Europe PMC, CC-licensed only | you |
| `build_corpus_from_pubmedrct.py` | how the shipped corpus was built | you |
| `reference_run/` | the two training logs and the labelled samples | you |
| `pdf/` | all of the above rendered as PDF handouts, plus `A6_ALL_handouts.pdf` (everything, 53 pages) | hand out |

The markdown is the source of truth and is still there; the PDFs are built from
it with `make_pdfs.py` (markdown &rarr; styled HTML &rarr; headless Chromium).
Re-run that after editing any `.md`.

## The 60-second version

```bash
git clone https://github.com/karpathy/nanoGPT.git && cd nanoGPT
mkdir -p data/bme_abstracts
cp ../packet/bme_abstracts/{input.txt,prepare.py} data/bme_abstracts/
cp ../packet/train_bme_abstracts.py config/
cp ../packet/{generate.py,evaluate_samples.py,pyproject.toml} .

uv venv --python 3.12 && uv sync                 # see UV_SETUP.md

uv run python data/bme_abstracts/prepare.py
uv run python train.py config/train_bme_abstracts.py --device=mps  # ~35 min worst case
uv run python generate.py --device mps --samples samples.txt
uv run python evaluate_samples.py --corpus data/bme_abstracts/input.txt \
                                  --samples samples.txt --self-test
```

## What it found

At 2,500 iterations (1.79 M parameters, validation loss 1.3503) the model
writes section headings that are real section names 33 times out of 33, and
p-values that are legal probabilities 29 times out of 29 — both at the rate the
real abstracts manage. It closes its brackets in 7 abstracts out of 17 against
a ceiling of 97%, puts its sections in order in 7 out of 17 against 93.9%, and
invents about one word in eight.

Training it twice as long fixes the vocabulary (87.1% → 93.5% real words) and
barely touches the section ordering (41.2% → 45.8%), while verbatim copying
from the training text rises sharply (novel 12-grams 66.5% → 55.5%).

So: local form is free, long-range form is bounded by the 192-character context
window rather than by training, content is never learned, and more training
buys fluency and memorisation rather than structure. That three-way split is
the lecture.

## The six group projects

`A6_SPEC.md` gives each group a different axis, so the six talks on 7 December
build one argument instead of repeating each other:

| group | axis | question |
|---|---|---|
| 1 | the data | does it learn the writing, or just the template? |
| 2 | the representation | what does a tokeniser do to a technical vocabulary? |
| 3 | the architecture | can you train your way out of a context limit? |
| 4 | the scale | more parameters or more text? |
| 5 | the risk | can you release a model trained on sensitive text? |
| 6 | the measurement | do our metrics measure what we think they do? |

Every group runs the shipped corpus once as the shared control. Most then
build their own 1.1 MB corpus in an area they care about — `A6_SPEC.md` §2.2
says how much each project depends on that and guarantees the shipped corpus as
a fallback, so no group can be sunk by a data source that does not come
together.

Each brief is a full set of instructions: what they are investigating, worked
examples, step-by-step commands, what to measure, what I expect, a week-by-week
plan, and two sections that carry most of the pedagogy —

- **the trap**, the methodological error that would quietly produce a
  confident wrong answer in that specific experiment, worth 20 of 100 points;
- **where you have freedom**, the directions to push if the brief is not
  enough, which is where the capstone part lives.

## Two things to do before handing this out

1. **Run `make_bme_corpus.py` once.** It could not be tested against the live
   Europe PMC API from the machine this was built on. It is the route to a
   corpus whose licensing you can state in public; the shipped corpus is
   derived from PubMed 200k RCT, whose licence position is unresolved.
   `INSTRUCTIONS.md` §2 has the detail.
2. **Decide whether to run the 5,000-iteration configuration in class.** It is
   the one that shows validation loss turning upward, at step 4,750.
