# BME 574 Assignment 6 - character-level GPT on the biomedical abstract corpus.
#
# Sized to finish on a laptop. The nanoGPT default (6 layers, 384 embedding,
# 10.65M parameters) is roughly 8x slower per step than this and is not usable
# without a GPU. See INSTRUCTIONS.md for measured timings.

out_dir = 'out-bme-abstracts'
eval_interval = 250          # the corpus is small, so check for overfitting often
eval_iters = 100
log_interval = 10

# Keep only the checkpoint with the best validation loss. On a 1 MB corpus the
# training loss keeps falling long after the model has stopped getting better,
# exactly as it did in Project 3 - so the last checkpoint is not the one to keep.
always_save_checkpoint = False

wandb_log = False
wandb_project = 'bme574-abstracts'
wandb_run_name = 'char-gpt'

dataset = 'bme_abstracts'
gradient_accumulation_steps = 1
batch_size = 32
block_size = 192             # 192 characters of context, about one long sentence

# ~1.8M parameters
n_layer = 4
n_head = 4
n_embd = 192
dropout = 0.2

learning_rate = 1e-3
max_iters = 2500
lr_decay_iters = 2500
min_lr = 1e-4
beta2 = 0.99
warmup_iters = 100

# A laptop has no CUDA and cannot compile the model usefully. Override these on
# the command line if you do have a GPU.
device = 'cpu'               # use 'mps' on Apple Silicon, 'cuda' on an NVIDIA GPU
compile = False
dtype = 'float32'
