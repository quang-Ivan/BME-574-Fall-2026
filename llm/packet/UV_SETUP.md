# BME 574 · Assignment 6 — environment setup with uv

`uv` replaces `python -m venv`, `pip` and `pip-tools` with one tool, resolves
far faster than pip, and writes a `uv.lock` that pins every transitive
dependency. Hand in the lock file with your project and anyone can rebuild your
environment exactly.

Everything below was run end to end. Where a number differs between macOS and
Linux it says so.

---

## 1 · Install uv

If `uv --version` already prints something, skip this.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

or, if you keep your tools in Homebrew:

```bash
brew install uv
```

Restart the shell afterwards so `~/.local/bin` is on your `PATH`.

---

## 2 · Set up the project

From inside the `nanoGPT` directory:

```bash
cd ~/Documents/programming/nanoGPT
cp /path/to/packet/pyproject.toml .
uv venv --python 3.12
uv sync
```

That is the whole setup. `uv venv` creates `.venv/` with a Python 3.12 it will
download if you do not have one, and `uv sync` reads `pyproject.toml`, resolves
the dependency graph, installs it into `.venv/`, and writes `uv.lock`.

Expected output from `uv sync`, trimmed:

```
Resolved 78 packages
Installed 47 packages
 + matplotlib==3.11.2
 + numpy==2.5.5
 + tiktoken==0.14.0
 + torch==2.15.0
```

Check it:

```bash
uv run python -c "import torch; print(torch.__version__, torch.backends.mps.is_available())"
```

On an M-series Mac that should print a version and `True`.

### What is in the dependency list, and what is deliberately not

nanoGPT's README asks for `torch numpy transformers datasets tiktoken wandb
tqdm`. You need four things, and three of those seven are dead weight for this
assignment:

| package | why |
|---|---|
| `torch` | the model and the training loop |
| `numpy` | `prepare.py` writes `train.bin` / `val.bin` |
| `tiktoken` | `sample.py` imports it at the top of the file even though a character-level model never uses it |
| `matplotlib` | only for `plot_loss.py`; drop it if you are not plotting |

| left out | why it is safe to leave out |
|---|---|
| `transformers` | imported *inside* `GPT.from_pretrained()`, reached only with `init_from='gpt2'`. We train from scratch. |
| `datasets` | only for downloading OpenWebText. |
| `wandb` | imported inside `if wandb_log and master_process:`; our config sets `wandb_log = False`. |
| `tqdm` | used by the OpenWebText preparation script only. |

If you are group 2 (BPE instead of characters), or you want to load a GPT-2
checkpoint, add them then:

```bash
uv add transformers datasets
```

---

## 3 · Running things

Two equivalent styles. Pick one and stay with it.

**`uv run` — no activation needed, and it is the one to prefer:**

```bash
uv run python data/bme_abstracts/prepare.py
uv run python train.py config/train_bme_abstracts.py --device=mps
uv run python generate.py --device mps --samples samples.txt
uv run python evaluate_samples.py --corpus data/bme_abstracts/input.txt \
                                  --samples samples.txt --self-test
```

`uv run` re-syncs the environment first if `pyproject.toml` changed, so it is
hard to get a stale environment this way.

**Activating, if you prefer a shell session:**

```bash
source .venv/bin/activate
python train.py config/train_bme_abstracts.py --device=mps
deactivate
```

---

## 4 · Download sizes, and a trap for anyone not on a Mac

The default PyPI `torch` wheel is built differently per platform, and the
difference is large:

| platform | wheel | installed `.venv` |
|---|---|---|
| **macOS arm64** (what you want) | **139 MB**, MPS included, no CUDA | a few hundred MB |
| Linux x86_64 | 539 MB, CUDA bundled | **5.3 GB** |

So on a Mac this is a quick download and you need no special flags. On Linux
without an NVIDIA GPU you will pull five gigabytes of CUDA you cannot use. The
fix is uv's PyTorch backend selector:

```bash
uv pip install --torch-backend=cpu torch numpy tiktoken matplotlib
```

`--torch-backend` takes `auto`, `cpu`, or a CUDA version such as `cu129`. I was
not able to test the `cpu` path from the machine this was written on —
`download.pytorch.org` is blocked there — so treat that one command as
documented rather than verified. Everything else on this page was run.

**macOS version floor:** the arm64 wheels are tagged `macosx_14_0_arm64`, so
they need macOS 14 (Sonoma) or newer. On macOS 13 or earlier, pin an older
torch (`"torch>=2.2,<2.6"`) and expect MPS to be slower.

---

## 5 · What to hand in

Commit `pyproject.toml` and `uv.lock`. Do **not** commit `.venv/`, the data, or
the checkpoints. A `.gitignore` that covers it:

```gitignore
.venv/
__pycache__/
*.bin
*.pkl
*.pt
out-*/
samples*.txt
.DS_Store
```

`ckpt.pt` is about 21 MB and `input.txt` is 1.1 MB; neither belongs in a
submission. The lock file is what makes your run reproducible, and it is 50 KB.

---

## 6 · If something goes wrong

**`uv: command not found` after installing** — the installer puts uv in
`~/.local/bin`. Restart the shell, or `export PATH="$HOME/.local/bin:$PATH"`.

**`uv venv --python 3.12` says no such interpreter** — let uv fetch one:
`uv python install 3.12`, then re-run.

**`ModuleNotFoundError: No module named 'torch'` when you run `python`
directly** — you are using the system Python, not the project's. Use `uv run
python ...`, or activate the environment first.

**`torch.backends.mps.is_available()` is `False` on an Apple Silicon Mac** —
usually an x86 Python running under Rosetta. Check with
`uv run python -c "import platform; print(platform.machine())"`; it should say
`arm64`, not `x86_64`.

**Resolution fails on Python 3.13 or newer** — `requires-python` is capped at
`<3.14` because torch wheels lag new Python releases. If you have only a newer
Python, `uv python install 3.12` and uv will use that for this project.
