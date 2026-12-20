"""Reproducible experiments for Scenario 2.1 and both bonus tasks."""

from collections import Counter

import numpy as np

from toy_dsa.attack import (
    estimate_mean,
    estimate_midpoint,
    recover_reused_mask,
    signed_responses,
)
from toy_dsa.model import Parameters, generate_key, sign, sign_with_mask

SAMPLE_COUNTS = (50, 100, 250, 500, 1500, 3000)


def run_attack(params: Parameters, *, seed_count: int = 100, rejection: bool = False) -> dict:
    if seed_count <= 0:
        raise ValueError("seed_count must be positive")
    records = []
    total_attempts = 0
    for seed in range(seed_count):
        rng = np.random.default_rng(seed)
        key = generate_key(params, rng)
        mask_rng = np.random.default_rng(np.random.SeedSequence([seed, 1])) if rejection else rng
        signatures = []
        attempts = 0
        attempts_at_count = {}
        for i in range(SAMPLE_COUNTS[-1]):
            signature, used = sign(
                key, f"attack-{seed}-{i}".encode(), mask_rng, params, rejection=rejection
            )
            signatures.append(signature)
            attempts += used
            if i + 1 in SAMPLE_COUNTS:
                attempts_at_count[i + 1] = attempts
        total_attempts += attempts
        samples = signed_responses(signatures)
        for count in SAMPLE_COUNTS:
            subset = samples[:count]
            mean = estimate_mean(subset)
            midpoint = estimate_midpoint(subset)
            record = {
                "seed": seed,
                "samples": count,
                "secret": key.secret.tolist(),
                "mean_estimate": mean.tolist(),
                "midpoint_estimate": midpoint.tolist(),
                "mean_correct": int(np.count_nonzero(mean == key.secret)),
                "midpoint_correct": int(np.count_nonzero(midpoint == key.secret)),
            }
            if rejection:
                record["attempts"] = attempts_at_count[count]
            records.append(record)
    return {
        "seed_count": seed_count,
        "sample_counts": list(SAMPLE_COUNTS),
        "records": records,
        "rejection": rejection,
        "total_attempts": total_attempts,
    }


def run_rejection(params: Parameters, *, seed: int = 20261220, accepted_count: int = 5000) -> dict:
    if accepted_count <= 0:
        raise ValueError("accepted_count must be positive")
    rng = np.random.default_rng(seed)
    key = generate_key(params, rng)
    coordinate = next((i for i, value in enumerate(key.secret) if value != 0), 0)
    before = [
        sign(key, f"before-{i}".encode(), rng, params, rejection=False)[0]
        for i in range(accepted_count)
    ]
    after = []
    attempts = 0
    for i in range(accepted_count):
        signature, used = sign(key, f"after-{i}".encode(), rng, params, rejection=True)
        after.append(signature)
        attempts += used
    before_samples = signed_responses(before)
    after_samples = signed_responses(after)
    return {
        "seed": seed,
        "accepted_count": accepted_count,
        "attempts": attempts,
        "empirical_acceptance": accepted_count / attempts,
        "theoretical_acceptance": params.theoretical_acceptance,
        "secret": key.secret.tolist(),
        "mean_estimate": estimate_mean(after_samples).tolist(),
        "midpoint_estimate": estimate_midpoint(after_samples).tolist(),
        "histogram_coordinate": coordinate,
        "histogram_before": dict(sorted(Counter(before_samples[:, coordinate].tolist()).items())),
        "histogram_after": dict(sorted(Counter(after_samples[:, coordinate].tolist()).items())),
    }


def run_mask_reuse(params: Parameters, *, seed: int = 20261221) -> dict:
    rng = np.random.default_rng(seed)
    key = generate_key(params, rng)
    trials = 0
    while True:
        trials += 1
        mask = rng.integers(
            -params.mask_bound, params.mask_bound + 1, size=params.n, dtype=np.int64
        )
        first = sign_with_mask(key, b"reuse-first", mask, params)
        second = sign_with_mask(key, b"reuse-second", mask, params)
        if first.challenge == second.challenge:
            continue
        if max(np.max(abs(first.response)), np.max(abs(second.response))) > params.accepted_bound:
            continue
        recovered = recover_reused_mask(first, second)
        return {
            "seed": seed,
            "mask_trials": trials,
            "mask": mask.tolist(),
            "secret": key.secret.tolist(),
            "first_challenge": first.challenge,
            "second_challenge": second.challenge,
            "first_response": first.response.tolist(),
            "second_response": second.response.tolist(),
            "recovered_secret": recovered.tolist(),
            "success": bool(np.array_equal(recovered, key.secret)),
        }
