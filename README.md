# CS930 Task 2 - Profile A, Scenario 2.1

This repository implements the assignment's **educational** Fiat-Shamir signature model, its two statistical estimators, rejection sampling, and both optional experiments. It is not ML-DSA and is not suitable for real signatures. The source assignment is `../CS930 APQC Task 2.pdf`.

## Setup and checks

From this repository directory, use Python 3.11 or newer and [uv](https://docs.astral.sh/uv/):

```sh
uv sync --locked --extra dev
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

`numpy` performs vector arithmetic, `matplotlib` draws the figures, and `reportlab` builds the PDF. `pytest` and `ruff` are development dependencies. The lockfile fixes the resolved versions.

## Reproduce the experiment

```sh
run_dir="results/runs/$(date -u +%Y%m%dT%H%M%S)-$$"
uv run toy-dsa --seed-count 100 --output "$run_dir"
uv run python scripts/validate_results.py "$run_dir/experiment.json"
```

The `toy-dsa` command saves `experiment.json`, `recovery.png`, and `histograms.png` in a new timestamped directory. It refuses an existing output directory before starting; with no `--output`, it creates a timestamped directory under `results/runs/`. Attack seeds are integers 0-99. Each seed generates one key and two nested sequences of 3,000 signatures on the same distinct messages: one without rejection and one with rejection, using separate mask streams. The command prints whole-vector recovery counts and percentages for both estimators and both modes at 3,000 signatures per key. The graph compares both modes at the six required K values and includes the measured zero-guess baseline. The protected campaign counts all signing attempts needed for 300,000 accepted signatures. The separate histogram run uses seed 20261220 and 5,000 **accepted** signatures; mask reuse uses seed 20261221. The validator checks saved counts and estimates, then replays and verifies the mask-reuse signatures.

The report remains pinned to the archived files directly under `results/`; new runs in `results/runs/` do not change its graphs. Edit `report/report.md` to revise its text. To rebuild the PDF deliberately, run `uv run python scripts/build_report.py`; it reads `results/experiment.json` and the two archived plots.

The detailed AI assistance and verification record is in `docs/ai-log.md`.

Use `--seed-count 30` for a quicker exploratory run in another new directory. A report about a different seed count needs a separate, explicitly chosen set of source files.

## Model conventions

- Hash challenge: SHA-256 of a domain tag, an 8-byte little-endian message length, the message, and the `m` commitment entries as unsigned 16-bit little-endian residues. The first hash byte's low bit maps to `+1` or `-1`.
- Random generator: NumPy `default_rng(seed)`; the seed and resolved package versions are needed for exact reproduction.
- The unsigned demonstration accepts responses of infinity norm at most `B + eta = 23`. Rejection signing and verification use `B - eta = 17`.
- Estimator ties use NumPy `rint` (ties to even). The attack plots the mean fraction of correct coordinates across keys; the report separately gives whole-key recovery counts. The dashed baseline is the score from always guessing zero, measured on the same keys.
- The 5,000-sample test confirms the specified fixed-seed output. It is an observation of this toy model, not proof that every seed produces exactly zero or that the model is secure.

The public key has no LWE error term (`t = A s mod q`), so linear algebra can recover the secret independently of signatures. The one-bit challenge also provides weak message binding. The experiment isolates the requested rejection-sampling effect, rather than claiming practical signature security.
