# Group 2 — The representation
## What a tokeniser does to a technical vocabulary

Read `PRIMER.md` first, especially §3 (characters, tokens, and what a tokeniser
costs you).

---

## 1 · The question

Before a model sees text, the text is chopped into pieces. Our model uses the
simplest possible choice — one character per piece. Every real language model
uses **BPE**, which merges frequent character pairs into bigger chunks so that
common words become single units.

BPE vocabularies are learned from ordinary English. Biomedical language is not
ordinary English. **What does a general-purpose tokeniser cost you on technical
vocabulary, and is it worth training your own at 1 MB?**

---

## 2 · Why anyone should care

Here is GPT-2's tokeniser on words from our corpus. These are measured, not
illustrative:

| word | tokens | the pieces |
|---|---|---|
| patients | **1** | `patients` |
| randomized | **1** | `randomized` |
| treatment | **1** | `treatment` |
| neutrophil | 3 | `neut · roph · il` |
| erythroblast | 4 | `ery · thro · blast` |
| dermatofibroma | 4 | `dermat · of · ib · roma` |
| echocardiography | 5 | `e · ch · oc · ardi · ography` |
| electroencephalogram | 5 | `electro · ence · ph · alog · ram` |
| **thrombocytopenia** | **7** | `th · rom · b · ocy · top · en · ia` |

The connective tissue of a clinical trial — *patients*, *randomized*,
*treatment* — costs one token each. The actual medicine costs four to seven,
and the pieces are linguistic nonsense. `top · en · ia` is not a morpheme.
A model reading BPE has to learn that this particular run of seven arbitrary
fragments denotes a low platelet count, and it has to learn that from however
many times the word happens to appear.

Meanwhile, a human reading `thrombocytopenia` decomposes it correctly on sight:
*thrombo-* (platelet) *-cyto-* (cell) *-penia* (deficiency). The morphology is
right there, and the tokeniser threw it away.

This is a live problem. It is why domain-specific models get domain-specific
tokenisers, and it is why a general model's performance on rare conditions is
worse than its performance on common ones in ways that have nothing to do with
medicine.

---

## 3 · What you are varying

Three encodings of **the same corpus**:

| | what it is | where it comes from |
|---|---|---|
| **characters** | one token per character, 81 of them | the shipped `data/bme_abstracts/prepare.py` |
| **GPT-2 BPE** | 50,257 general-English tokens | nanoGPT ships this: `data/shakespeare/prepare.py` shows the pattern |
| **your own BPE** | a vocabulary learned from your corpus | `sentencepiece` or HuggingFace `tokenizers`, a few minutes to train |

For your own BPE, try a couple of vocabulary sizes — 1,000 and 8,000 is a
sensible pair. With only 1 MB of text, a large learned vocabulary will have a
badly-covered tail, and showing where that starts to bite is part of the
finding.

### Matching the models

The three encodings have wildly different vocabulary sizes (81 vs 50,257 vs
yours), and the embedding table scales with vocabulary. A BPE model therefore
has far more parameters than a character model at the same width. Decide what
you are holding constant — total parameters, or non-embedding parameters — and
**say which**. Either is defensible; silently doing neither is not.

---

## 4 · What to measure

**(a) Tokens per record.** Measured on the shipped corpus: 1,115,181 characters
become **229,269 GPT-2 BPE tokens**, 4.86 characters per token, about 376
tokens per abstract against 1,828 characters.

**(b) The domain-term table.** Pick twenty terms from your area and tabulate
how many tokens each costs under each of your three encodings. This will be the
most memorable slide in your talk, so choose terms your audience recognises.

**(c) Validation loss, converted to bits per character.** See §5 — this is the
trap.

**(d) FORM and FACT** on samples from all three. Unit-free, so directly
comparable.

**(e) Context reach.** A 192-token window covers 192 characters under a
character model and about **934 characters** under GPT-2 BPE. That is nearly
five times the memory for the same `block_size`. Measure it on your corpus and
report it — it means your experiment and group 3's are not independent, and
your talk should say so.

---

## 5 · The trap

**Loss per BPE token and loss per character are different units. Comparing them
directly is meaningless.**

A BPE model predicting one token out of 50,257 has a much harder per-prediction
job than a character model picking one of 81 — but it makes about a fifth as
many predictions to produce the same text. The two effects do not cancel, and
nothing in the training output warns you.

The conversion:

```
bits_per_char = (loss_in_nats_per_token × n_tokens) / (n_chars × ln 2)
```

where `n_tokens` and `n_chars` are counted on **the same validation text**.

A worked example with our character model: loss 1.3503 nats/char over
111,948 validation characters.

```
bits_per_char = (1.3503 × 111,948) / (111,948 × 0.6931) = 1.948
```

Now suppose a BPE model on the same text reaches 4.2 nats/token over 23,000
tokens:

```
bits_per_char = (4.2 × 23,000) / (111,948 × 0.6931) = 1.245
```

The BPE model's raw loss is **three times larger** and it is the **better**
model. Report only the raw losses and you will conclude the exact opposite of
the truth.

Write the conversion as a function, use it everywhere, and show the raw numbers
and the converted numbers side by side in your report.

---

## 6 · What I expect, and what a null looks like

**Expected.** GPT-2 BPE wins on bits per character despite its ugly splits,
because five times fewer predictions is a large advantage. Your own BPE at
~1,000 merges does better still on the terms it covers and worse on the tail.
Characters are the most robust to words that never appeared.

**A null result.** No difference in bits per character once converted. That
would say tokenisation is a speed-and-memory question rather than a
quality one at this scale, which is a perfectly good finding.

**The one I would most like to see.** Hold out a set of domain terms that
appear only in your validation set, and measure which tokeniser handles them
best. Characters should win on genuinely unseen words, because they can always
spell. If they do, you have shown precisely what BPE trades away.

---

## 7 · Where you have freedom

- **Which twenty terms.** Choose from whatever corner of biomedicine you like.
- **Vocabulary sizes** for your own BPE, and whether to try a word-level
  tokeniser as a fourth point.
- **A morphology angle.** Does BPE ever recover real morphemes? Take fifty
  terms with known prefixes and suffixes (*-itis*, *-ectomy*, *-emia*,
  *cardio-*, *hepato-*) and measure how often the token boundaries land on a
  real morpheme boundary. My guess is almost never, and that is worth showing.
- **Cross-domain transfer.** Tokenise cardiology text with a BPE trained on
  neurology text. How much worse?
- **A bigger idea, if you want it**: train a BPE on a 10 MB biomedical corpus
  (easy to collect — you only need it for the tokeniser, not for training) and
  use it on your 1 MB. Does a well-trained vocabulary on a small corpus beat a
  poorly-trained one?

---

## 8 · Budget and milestones

Three runs required (~105 min), four or five if you add vocabulary sizes.
Tokeniser training takes minutes. The analysis is where your time goes.

| by | have |
|---|---|
| Tue 24 Nov | shared control reproduced; corpus source chosen |
| Mon 30 Nov | corpus built; all three encodings producing `train.bin`; the domain-term table done (no training needed for this) |
| Wed 2 Dec | all three runs done |
| Fri 4 Dec | bits-per-character comparison and the figure |

**Minimum viable result:** the domain-term table, characters versus GPT-2 BPE,
both converted to bits per character correctly, and the context-reach
observation. The domain-term table alone is worth presenting and costs no
compute at all — do it first.
