"""
Prepare the BME 574 abstract corpus for character-level language modelling.

Same job as nanoGPT's shakespeare_char/prepare.py: map every character to an
integer, write train.bin / val.bin, and pickle the encoder in meta.pkl.

Two differences that matter for this corpus:

1. The split is made at a record boundary, not at an arbitrary character.
   Abstracts are separated by '=== ABSTRACT ==='. Cutting mid-abstract would
   put the first half of a record in train and the second half in val, which
   makes the validation loss look better than it is - the model has already
   seen the beginning of the passage it is being tested on. This is the same
   leakage rule you applied to the scaler in Project 1 and the split in
   Projects 3 and 4, in its language-model form.

2. It prints the record count and the characters-per-record distribution, so
   you can tell at a glance whether the corpus built correctly.
"""
import os
import pickle

import numpy as np

HERE = os.path.dirname(__file__)
SEP = '=== ABSTRACT ==='
VAL_FRACTION = 0.1

with open(os.path.join(HERE, 'input.txt'), 'r', encoding='utf-8') as f:
    data = f.read()

print(f"length of dataset in characters: {len(data):,}")

# ---- split on a record boundary -----------------------------------------
records = [SEP + r for r in data.split(SEP) if r.strip()]
print(f"records (abstracts): {len(records):,}")
lengths = [len(r) for r in records]
print(f"characters per record: min {min(lengths)}  median "
      f"{int(np.median(lengths))}  max {max(lengths)}")

n_val = max(1, int(round(len(records) * VAL_FRACTION)))
train_records = records[:-n_val]
val_records = records[-n_val:]
train_data = ''.join(train_records)
val_data = ''.join(val_records)
print(f"train: {len(train_records):,} records, {len(train_data):,} characters")
print(f"val  : {len(val_records):,} records, {len(val_data):,} characters")

# ---- character vocabulary ------------------------------------------------
chars = sorted(list(set(data)))
vocab_size = len(chars)
print("all the unique characters:", repr(''.join(chars)))
print(f"vocab size: {vocab_size:,}")

stoi = {ch: i for i, ch in enumerate(chars)}
itos = {i: ch for i, ch in enumerate(chars)}


def encode(s):
    return [stoi[c] for c in s]


def decode(ids):
    return ''.join([itos[i] for i in ids])


# A character that appears only in the validation half would be an index the
# model never trains. Say so rather than letting it pass silently.
unseen = set(val_data) - set(train_data)
if unseen:
    print(f"WARNING: characters only in val, never trained: {sorted(unseen)!r}")

train_ids = encode(train_data)
val_ids = encode(val_data)
print(f"train has {len(train_ids):,} tokens")
print(f"val has {len(val_ids):,} tokens")

np.array(train_ids, dtype=np.uint16).tofile(os.path.join(HERE, 'train.bin'))
np.array(val_ids, dtype=np.uint16).tofile(os.path.join(HERE, 'val.bin'))

meta = {'vocab_size': vocab_size, 'itos': itos, 'stoi': stoi}
with open(os.path.join(HERE, 'meta.pkl'), 'wb') as f:
    pickle.dump(meta, f)

print("wrote train.bin, val.bin, meta.pkl")
