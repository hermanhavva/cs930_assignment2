import numpy as np
import pytest

from toy_dsa.attack import estimate_mean, estimate_midpoint, recover_reused_mask, signed_responses
from toy_dsa.experiment import run_attack, run_mask_reuse, run_rejection
from toy_dsa.model import Parameters, Signature


def test_estimators_and_mask_reuse_formula() -> None:
    samples = np.array([[3, -4], [5, 0], [4, -2]])
    assert estimate_mean(samples).tolist() == [4, -2]
    assert estimate_midpoint(samples).tolist() == [4, -2]
    first = Signature(1, np.array([6, -1]))
    second = Signature(-1, np.array([2, 5]))
    assert recover_reused_mask(first, second).tolist() == [2, -3]
    assert signed_responses([first, second]).tolist() == [[6, -1], [-2, -5]]
    with pytest.raises(ValueError):
        recover_reused_mask(first, Signature(1, np.array([2, 5])))
    with pytest.raises(ValueError):
        estimate_mean(np.empty((0, 2)))


def test_attack_is_reproducible_and_uses_nested_samples() -> None:
    params = Parameters()
    first = run_attack(params, seed_count=2)
    assert first == run_attack(params, seed_count=2)
    assert len(first["records"]) == 12
    assert [r["samples"] for r in first["records"][:6]] == first["sample_counts"]
    assert all(0 <= r["mean_correct"] <= params.n for r in first["records"])


def test_protected_attack_uses_the_same_keys_and_counts_accepted_signatures() -> None:
    params = Parameters()
    unprotected = run_attack(params, seed_count=2)
    protected = run_attack(params, seed_count=2, rejection=True)
    assert protected == run_attack(params, seed_count=2, rejection=True)
    assert [r["secret"] for r in protected["records"]] == [
        r["secret"] for r in unprotected["records"]
    ]
    assert all(r["attempts"] >= r["samples"] for r in protected["records"])
    assert protected["total_attempts"] > 2 * protected["sample_counts"][-1]
    assert protected["total_attempts"] == sum(
        r["attempts"] for r in protected["records"] if r["samples"] == 3000
    )


def test_rejection_and_reuse_with_fixed_seeds() -> None:
    params = Parameters()
    result = run_rejection(params)
    assert result == run_rejection(params)
    assert result["accepted_count"] == 5000
    assert result["attempts"] > 5000
    assert abs(result["empirical_acceptance"] - params.theoretical_acceptance) < 0.03
    assert result["mean_estimate"] == [0] * params.n
    assert result["midpoint_estimate"] == [0] * params.n
    assert sum(result["histogram_before"].values()) == 5000
    assert sum(result["histogram_after"].values()) == 5000
    reuse = run_mask_reuse(params)
    assert reuse["success"]
    assert reuse["first_challenge"] != reuse["second_challenge"]
    assert reuse["recovered_secret"] == reuse["secret"]
