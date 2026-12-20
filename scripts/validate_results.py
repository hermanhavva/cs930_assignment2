"""Validate the saved campaign summaries and replay the mask-reuse example."""

import argparse
import json
from pathlib import Path

import numpy as np

from toy_dsa.attack import recover_reused_mask
from toy_dsa.experiment import SAMPLE_COUNTS, run_mask_reuse
from toy_dsa.model import Parameters, Signature, generate_key, verify


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate(path: Path) -> tuple[int, int, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    params = Parameters(**data["parameters"])
    attack = data["attack"]
    protected = data["protected_attack"]
    seed_count = attack["seed_count"]
    require(seed_count > 0 and seed_count == protected["seed_count"], "seed counts differ")
    require(
        attack["sample_counts"] == protected["sample_counts"] == list(SAMPLE_COUNTS),
        "sample counts differ",
    )
    expected_records = seed_count * len(SAMPLE_COUNTS)
    require(
        len(attack["records"]) == len(protected["records"]) == expected_records,
        "incorrect record count",
    )

    for unprotected_row, protected_row in zip(
        attack["records"], protected["records"], strict=True
    ):
        seed, count = unprotected_row["seed"], unprotected_row["samples"]
        require(
            (seed, count, unprotected_row["secret"])
            == (protected_row["seed"], protected_row["samples"], protected_row["secret"]),
            "paired campaigns use different keys or sample counts",
        )
        require(0 <= seed < seed_count and count in SAMPLE_COUNTS, "invalid seed or K")
        secret = np.asarray(unprotected_row["secret"])
        require(secret.shape == (params.n,), "invalid secret dimension")
        for row in (unprotected_row, protected_row):
            for estimator in ("mean", "midpoint"):
                estimate = np.asarray(row[f"{estimator}_estimate"])
                require(estimate.shape == secret.shape, "invalid estimate dimension")
                require(
                    row[f"{estimator}_correct"] == int(np.count_nonzero(estimate == secret)),
                    "incorrect recovery count",
                )
        require(protected_row["attempts"] >= count, "too few protected attempts")

    accepted = seed_count * SAMPLE_COUNTS[-1]
    require(attack["total_attempts"] == accepted, "unprotected attempt total differs")
    attempts = sum(
        row["attempts"] for row in protected["records"] if row["samples"] == SAMPLE_COUNTS[-1]
    )
    require(attempts == protected["total_attempts"], "protected attempt total differs")
    for seed in range(seed_count):
        rows = [row for row in protected["records"] if row["seed"] == seed]
        require([row["samples"] for row in rows] == list(SAMPLE_COUNTS), "K order differs")
        require(
            [row["attempts"] for row in rows] == sorted(row["attempts"] for row in rows),
            "attempt counts decrease",
        )

    rejection = data["rejection"]
    require(
        sum(rejection["histogram_before"].values())
        == sum(rejection["histogram_after"].values())
        == rejection["accepted_count"],
        "histogram counts differ",
    )
    require(
        abs(
            rejection["empirical_acceptance"] - rejection["accepted_count"] / rejection["attempts"]
        )
        < 1e-12,
        "acceptance rate differs",
    )
    require(
        abs(rejection["theoretical_acceptance"] - params.theoretical_acceptance) < 1e-12,
        "theoretical rate differs",
    )

    reuse = data["mask_reuse"]
    require(reuse == run_mask_reuse(params, seed=reuse["seed"]), "mask-reuse replay differs")
    key = generate_key(params, np.random.default_rng(reuse["seed"]))
    require(key.secret.tolist() == reuse["secret"], "replayed secret differs")
    first = Signature(reuse["first_challenge"], np.asarray(reuse["first_response"]))
    second = Signature(reuse["second_challenge"], np.asarray(reuse["second_response"]))
    require(first.challenge != second.challenge, "mask-reuse challenges do not differ")
    require(
        verify(key.matrix, key.public, b"reuse-first", first, params, rejection=True)
        and verify(key.matrix, key.public, b"reuse-second", second, params, rejection=True),
        "mask-reuse signatures do not verify",
    )
    require(
        recover_reused_mask(first, second).tolist() == reuse["secret"],
        "mask-reuse recovery differs",
    )
    return seed_count, accepted, attempts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=Path("results/experiment.json"))
    args = parser.parse_args()
    seed_count, accepted, attempts = validate(args.path)
    print(
        f"Validated {seed_count} paired keys, {len(SAMPLE_COUNTS)} K values, "
        f"{accepted:,} protected signatures in {attempts:,} attempts, and mask-reuse replay."
    )


if __name__ == "__main__":
    main()
