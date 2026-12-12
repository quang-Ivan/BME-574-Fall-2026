1\. Your corpus. Source, licence, how you built it, what you cleaned, what you had to throw away. The manifest summary.

To build our corpus, we drew from the PubMed database, filtering for a creative commons license and searching for either "neuroscience" or "imaging." We only took abstracts between 2015 and 2025.

Our builder script is corpus/build_own_corpus.py. It uses the Europe PMC search API (which includes the PubMed database) to download only open-access abstracts. We searched only titles and abstracts with two sets of terms (medical imaging: MRI, CT, PET, ultrasound; and neuroscience: EEG, MEG, fMRI, neurons). We requested the first 1,000 results (most recent first) for each topic for each year of first publication from 2015 to 2025, resulting in 22,000 records.

We filtered for specific open licenses (CC0, CC BY, CC BY-SA, CC BY-NC or CC BY-NC-SA). We did not use the "no derivatives" licenses (3,480 records) because our cleaning process modifies the original text, nor records with no or unclear license (351), leaving 18,169. Since the course corpus format has section headings, we discarded abstracts with no section headings (13,071) or a section heading not recognized by the course evaluation script (1,880), text before the first section heading, or fewer than 3 sections (58), leaving 3,160. We did not filter by section order. We also filtered for a length between 900 and 2,700 characters per record and discarded duplicates (found by both searches), which left 3,080 (67 and 13 fewer). To clean the text, we converted Europe PMC's section tags to heading lines, removed other in-line tags (e.g. for italics or superscripts) and converted the remaining text to ASCII using the same table as the course's builder script.

We selected 2,295 of the 3,080 remaining records. The 1x version of the corpus contains the first 626 records and has a size of 1,115,581 characters (the course corpus has 1,115,181 characters). The course script prepare.py splits it into 563 training records and 63 validation records. The 2x and 4x versions of the training corpus are longer prefixes of the same shuffled list of records (up to 2,232 training records) and use the same 63 validation records. The manifest file contains one line per record, 2,295 in total, all with a PMID and 13 without a DOI. The license is CC BY in 1,647 records, CC BY-NC in 481, CC BY-NC-SA in 165 and CC0 in 2.

We did not use the script provided by the course (make_bme_corpus.py) because it does not work with the current Europe PMC API. It does not handle unescaped "<" signs (e.g. P<0.05) correctly and removes real text from 718 of the 22,000 abstracts we downloaded. It expects a colon after each section heading (which is not present in the Europe PMC data), so that it only finds a heading in 51 of the 6,336 structured abstracts. It also accepts CC BY-NC-ND and does not accept CC BY-NC-SA.

2\. The shared control. Did you reproduce the reference numbers? The step-0 loss against ln(81)?

**Table1** Our control vs the reference run in several categories

|                           | Our Control | Reference |
| ------------------------- | ----------- | --------- |
| Step-0 train loss         | 4.4236      | 4.4236    |
| Step-0 validation loss    | 4.4254      | 4.4254    |
| Step-2500 train loss      | 1.3068      | 1.3064    |
| Step-2500 validation loss | 1.3659      | 1.3503    |
| Bits per Character        | 1.968       | 1.948     |
| Headings-Legal            | 96.8%       | 100%      |
| p-values in 0,1           | 100%        | 100%      |
| sections in order         | 26.3%       | 41.2%     |
| brackets balanced         | 36.8%       | 41.2%     |
| words in corpus           | 86.0%       | 87.1%     |
| Percentages <= 100        | 90%         | 92.3%     |
| CI-mentions parseable     | 0%          | 0.0%      |
| Novel 12-grams            | 69.1%       | 66.5%     |

While our control performed the same as the reference run at step 0, with all losses being close but a little bit higher than the natural log of 81, which is slightly worse than random: ln(81) being the loss associated with randomly assigning the 81 tokens associated with per-letter tokenization.

Outside of that, our control performed slightly worse than the reference run in all other categories, with the exception of p-values being within the range of 0 to 1 and novel 12 grams. However, the improved percent of novel 12-grams does not necessarily indicate an increase in quality as not all novel 12-grams indicate real words. Still, because our numbers are still very close to the reference we decided to continue on with our trials using our copy of the nano-GPT.

3\. The common table, your corpus against the shared control.

|                       | Control           | Our Corpus        |
| --------------------- | ----------------- | ----------------- |
| **Local Form**        |                   |                   |
| Headings-Legal        | 96.8% (30/31)     | 100% (31/31)      |
| p-values in 0,1       | 100% (17/17)      | 100% (5/5)        |
| **Long Range Form**   |                   |                   |
| sections in order     | 26.3% (5/19)      | 29.4% (5/17)      |
| brackets balanced     | 36.8% (7/19)      | 58.8% (10/17)     |
| **Content**           |                   |                   |
| words in corpus       | 86.0% (2091/2432) | 87.4% (2114/2419) |
| Percentages <= 100    | 90% (9/10)        | 100% (4/4)%       |
| CI-mentions parseable | 0% (0/3)          | – (0/0)           |
| Novel 12-grams        | 69.1% (1569/2271) | 63.4% (1439/2271) |

Compared to our control, running the model on our corpus produced similar results, though our results were better on average. The only thing that stands out is the ordering of brackets, possibly because the parenthetical of the abstracts in our corpus appear to be shorter on average when compared the shipped corpus.

## **4\. Our experiment: more parameters or more text?**

### **4.1 Question and design**

The question posed to us in the brief was: suppose you have a laptop and a fixed computing budget for training. Is it better to train a bigger model on less data, or a smaller model on more data? At what point do the returns start diminishing?

We ran two grids of experiments, all using the same recipe (Table 1, slide 2). The first varied the size of the model (XS, S, M or L) and the percentage of the training data (25%, 50% or 100% of the 549 training abstracts) used to train it, for the course corpus. The second varied the model size (XS to XL) and the amount of training text (0.25x to 4x of the 1x training text; see §1) for our own corpus. We ran 18 of the 25 experiments in the second grid, and additionally trained L on 4x data for 10,000 steps. We only trained S and M models on 0.25x and 0.5x data, because the first grid already showed what happens when large models are trained on a small amount of training data (61-123 passes over it), and we used the compute savings to train on 2x and 4x data. We added the XL model size when the validation loss of the L model on 4x data was still decreasing over the last 1,000 training steps.

All other aspects of the training were held constant: 5,000 training steps (with the learning rate decayed over those steps from 1e-3 to 1e-4, using a cosine schedule), a batch size of 32 training sequences of 192 characters, a dropout rate of 0.2, a random seed of 1337, a frozen validation set, and scoring of the checkpoint with the lowest validation loss. The context length of all models was 192 characters (rather than 128 for XS and S and 256 for L, as in the table in the brief), to ensure that context length (the variable for Group 3) did not vary in conjunction with model size. The score for each model was the validation loss (in bits per character) calculated over the entire frozen validation set.

**Table 1.** Validation bits per character (on the corpus-specific validation set) for the best (lowest validation loss) checkpoint. Lower is better. "–" indicates an experiment that was not run. All experiments were 5,000 steps (except where noted). Numbers should only be compared within a corpus, not between corpora (the two validation sets are different).

|                         | **Course 25%** | **Course 50%** | **Course 100%** | **Own 0.25x** | **Own 0.5x** | **Own 1x** | **Own 2x** | **Own 4x** |
| ----------------------- | -------------- | -------------- | --------------- | ------------- | ------------ | ---------- | ---------- | ---------- |
| training characters     | 0.25M          | 0.50M          | 1.00M           | 0.25M         | 0.50M        | 1.01M      | 2.02M      | 4.03M      |
| passes in 5,000 steps   | 123            | 61             | 31              | 122           | 61           | 31         | 15         | 7.6        |
| **XS** (3×3×96, 0.34M)  | 2.337          | 2.307          | 2.282           | –             | –            | 2.111      | –          | 2.100      |
| **S** (4×4×128, 0.80M)  | 2.111          | 1.995          | 1.964           | 1.930         | 1.831        | 1.819      | 1.802      | 1.784      |
| **M** (4×4×192, 1.79M)  | 2.066          | 1.838          | 1.767           | 1.891         | 1.705        | 1.659      | 1.621      | 1.615      |
| **L** (6×6×240, 4.17M)  | 2.103          | 1.844          | 1.674           | –             | –            | 1.542      | 1.486      | 1.447      |
| **XL** (8×8×320, 9.86M) | –              | –              | –               | –             | –            | 1.532      | 1.384      | 1.323      |

Controls (M, full 1x data, 2,500 training steps; see §2): 1.968 for course corpus, 1.839 for own corpus. L, own corpus, 4x data, 10,000 training steps: 1.336.

### **4.2 The trap, and how we checked we didn't fall into it**

The brief specifies a "trap" for this experiment with two parts. The first part is that the validation set must not change when the size of the corpus is reduced. (If you cut the text file down to 25% of its size and then run prepare.py, the validation set will be different.) We therefore split the records into training and validation sets once, for the full size of the corpus: 549 training and 61 validation abstracts for the course corpus (the same split as made by prepare.py in the course packet), and 563 training and 63 validation at 1x for our corpus. We wrote the val.bin file once and then did not change it. The training sets were built from the training records only, by applying a single fixed shuffle to the records (using a NumPy random seed of 574), and then using the first 25/50/100% of the records for each training set size (so that, e.g., the 25% training set is a subset of the 50% training set). No validation abstract appears in any training set.

This check is reproducible by anyone: the val.bin file in the course corpus folder is byte-for-byte identical to the one generated by the unmodified prepare.py in the course packet (sha256 hash starts "4aaa7ef3"), and all of the training size folders for the course corpus have that same file. All five of the training-size folders for our corpus contain one identical val.bin file (sha256 starts "1382202f"). Our script run_cell.py re-checks these hashes prior to every training run and will not train a model if it finds a different hash. Also, a direct search of the text (which we reran for the purposes of this report) indicates that none of the 61 (course) or 63 (our own) validation abstracts, or a 200-character piece of text from the middle of those abstracts, appear in any of the training sets.

The second part is the training time for each model. We elected to train for a fixed number of training steps (5,000) rather than a fixed number of passes over the training corpus. Thus each model in our grid is trained on 5,000 × 32 × 192 = 30.72M characters of training text, and the number of passes over the training data ranges from 123 (for the 25% course corpus) down to just 7.6 (for the "4x" corpus we built, see Table 1). Thus our grid answers the question "Given a fixed amount of training time, what is the best way to spend it?", rather than the question "Given a fixed number of passes over the training data, does training on more data help?". Note that moving along the "data" axis in Table 1 and Figure 1 is not just adding new data, it is also removing repeated data.

### **4.3 Main result**

![](https://i.imgur.com/C0m8JRt.png)

**Figure 1:** Validation set performance (bits per character, lower is better) by model size (x-axis) and training text size (one line per size). a) Results for the course corpus. b) Results for our corpus. The star is the control result (§2). The cross is our L model trained for 10,000 steps on the "4x" corpus.

When there is enough training text, making the model larger always helps: performance improves from 2.28 (XS model) to 1.67 bits per character (L model) on the full-size course corpus, and from 2.10 (XS) to 1.32 bits per character (XL model) on our corpus (4x).

When there is not enough training text, making the model larger can hurt: on the 25% course corpus the L model (2.10 bits per character) performs worse than the M model (2.07); on the 50% corpus the L model is 1.844 and the M model 1.838; on the 1x size of our corpus the XL model is 1.532 and the L model 1.542 (i.e. we pay a factor 2.4 in model size for a tiny 0.010 bits per character improvement).

These three comparisons are all cases where the model has 8 or more parameters per character of training data (16.7, 8.3 and 9.8 in the three cases above). In cases where we have 4 to 5 parameters per character the next larger model improves performance by 0.09 to 0.12 bits per character (see Figure 1). So this is the point where the returns start to flatten out in slide 4: when the model is 8 to 10 times larger than the training data. (This result is only true for our fixed training schedule of 5,000 steps for all models.)

Training on more text helps all models, and the larger the model the more helpful it is: going from 25% to 100% of the course corpus improves the XS model by 0.06 and the L model by 0.43 bits per character; going from 1x to 4x of our corpus improves the XS model by 0.01 and the XL model by 0.21.

To summarise: increasing model size stops paying off when you have about 8 model parameters per character of training text; increasing training text stops paying off when your model is too small to utilise the extra data. So if you have 1MB of training text (like our 1x corpus) a larger model will help you up to the L model (4.17M parameters), but not up to the XL model (9.86M parameters); if you have 2 to 4 times as much training text the XL model will give you the best performance (of any model in our 5,000-step grid). You need to scale up model size and training text together.

Limitations of this experiment: We only have one result (one random seed) per cell in the grid. We chose the "best performing checkpoint" based on performance on the validation set; this is the same validation set we are evaluating on. Thus any of the results which differ by only 0.01 bits per character are beyond our ability to tell whether they are good or bad (e.g. XL is 0.010 better than L on the "1x" corpus; M is 0.006 better than L on the 50% corpus). All the "rules of thumb" we stated above are based on differences of 0.04 bits per character or more.

5\. The null you were prepared to accept, and whether you got it.

Our null hypothesis was that bigger models would always perform better, regardless of the data size. We ended up rejecting this hypothesis. We tested it with a constant number of iterations, and found that for the size of data and models we were working with, the models stopped improving and began seeing actively worse performance when the models reached around eight to ten times larger than than the whole dataset. We only saw this in the class corpus, because we did not run our larger models on the smallest datasets in our own corpus, because we knew that they would not perform well. Our analysis is that the significantly larger models begin overfitting the training data at that point, causing worse performance on held-out validation data.

6\. One paragraph for the other five groups: what does your result imply for theirs? The person reading your section on 7 December is the group whose axis you just constrained.

For the other five groups, because of our result that larger data and larger models both improve performance when the model and data are approximately similarly sized, all results can likely improve from more data and more training. For Group 1, this may manifest as a more significant difference between stripped and unstripped models by using a larger model, though this could also come from overfitting the data. Group 2 found that the validation loss minimum is reached relatively early the larger the vocabulary size; perhaps by using smaller models, the benefits of these large vocabularies can be maximized while still avoiding overfitting. For Group 3, there is an inherent connection between a larger context window and a larger number of parameters due to a larger model size, as context window size is one of the dimensions of the model; while they did not see significant improvements with an increased context window, perhaps they might if they simultaneously increase the quantity of training data to avoid overfitting. Group 5 worked on data leakage, and were investigating the probabilities of an exact replica of sensitive data being extracted after training; our finding that larger models tend to overfit quickly (and thus exactly reproduce training data) would be relevant in that a smaller model may be less likely to leak sensitive information, while a larger model would be potentially more dangerous in this regard. The other alternative would be to further dilute the sensitive concentration of training data by increasing the total data size. Lastly, for Group 6, our finding that larger models matched with larger data do tend to produce more and more realistic output is quite relevant, because those would be even more likely to be able to fool real people. As can be observed right now, modern LLMs that are immense in parameter count and trained on huge quantities of data can generate highly realistic abstracts, much more so than those generated by our NanoGPT models with only a little data and a little training. However, given their result of most people being unable to reliably distinguish between human-generated abstracts and those generated by their NanoGPT model, such higher levels of realism may not even be necessary.
