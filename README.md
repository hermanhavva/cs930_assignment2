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
uv run toy-dsa --seed-count 100 --output results
uv run python scripts/validate_results.py results/experiment.json
uv run python scripts/build_report.py
```

The first command saves `results/experiment.json`, `results/recovery.png`, and `results/histograms.png`. Attack seeds are integers 0-99. Each seed generates one key and two nested sequences of 3,000 signatures on the same distinct messages: one without rejection and one with rejection, using separate mask streams. The graph compares both modes at the six required K values and includes the measured zero-guess baseline. The protected campaign counts all signing attempts needed for 300,000 accepted signatures. The separate histogram run uses seed 20261220 and 5,000 **accepted** signatures; mask reuse uses seed 20261221. The validator checks saved counts and estimates, then replays and verifies the mask-reuse signatures. The final command reads the saved results and writes `report/report.pdf` (four pages). No result in the report is hard-coded into the experiment.

Edit `report/report.md` to revise the report text. Its `{{...}}` fields and results table are filled from `results/experiment.json` when `scripts/build_report.py` creates the PDF. The Markdown also links the two plots in `results/`.

Use `--seed-count 30` for a quicker exploratory run. When reporting another seed count, regenerate both the JSON and the PDF so their figures and tables agree.

## Model conventions

- Hash challenge: SHA-256 of a domain tag, an 8-byte little-endian message length, the message, and the `m` commitment entries as unsigned 16-bit little-endian residues. The first hash byte's low bit maps to `+1` or `-1`.
- Random generator: NumPy `default_rng(seed)`; the seed and resolved package versions are needed for exact reproduction.
- The unsigned demonstration accepts responses of infinity norm at most `B + eta = 23`. Rejection signing and verification use `B - eta = 17`.
- Estimator ties use NumPy `rint` (ties to even). The attack plots the mean fraction of correct coordinates across keys; the report separately gives whole-key recovery counts. The dashed baseline is the score from always guessing zero, measured on the same keys.
- The 5,000-sample test confirms the specified fixed-seed output. It is an observation of this toy model, not proof that every seed produces exactly zero or that the model is secure.

The public key has no LWE error term (`t = A s mod q`), so linear algebra can recover the secret independently of signatures. The one-bit challenge also provides weak message binding. The experiment isolates the requested rejection-sampling effect, rather than claiming practical signature security.
