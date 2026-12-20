import json
import sys

import numpy as np
import pytest

from toy_dsa.attack import estimate_mean, estimate_midpoint, recover_reused_mask, signed_responses
from toy_dsa.cli import main as cli_main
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


def test_cli_refuses_an_existing_output_directory(tmp_path, monkeypatch) -> None:
    output = tmp_path / "previous-run"
    output.mkdir()
    previous_chart = output / "recovery.png"
    previous_chart.write_bytes(b"original chart")
    monkeypatch.setattr(sys, "argv", ["toy-dsa", "--seed-count", "1", "--output", str(output)])
    with pytest.raises(SystemExit) as error:
        cli_main()
    assert error.value.code == 2
    assert previous_chart.read_bytes() == b"original chart"
    assert sorted(path.name for path in output.iterdir()) == ["recovery.png"]


def test_cli_default_run_keeps_archived_charts(tmp_path, monkeypatch, capsys) -> None:
    results = tmp_path / "results"
    results.mkdir()
    archive = results / "recovery.png"
    archive.write_bytes(b"archived chart")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["toy-dsa", "--seed-count", "1"])
    cli_main()
    runs = list((results / "runs").iterdir())
    assert len(runs) == 1
    assert sorted(path.name for path in runs[0].iterdir()) == [
        "experiment.json",
        "histograms.png",
        "recovery.png",
    ]
    assert archive.read_bytes() == b"archived chart"
    output = capsys.readouterr().out
    saved = json.loads((runs[0] / "experiment.json").read_text())
    for label, campaign in (
        ("Unprotected", saved["attack"]),
        ("Protected", saved["protected_attack"]),
    ):
        rows = [row for row in campaign["records"] if row["samples"] == 3000]
        for estimator in ("mean", "midpoint"):
            recovered = sum(row[f"{estimator}_correct"] == 8 for row in rows)
            assert (
                f"{label} whole-vector recovery at K=3,000 ({estimator}): "
                f"{recovered}/1 ({recovered:.1%})"
            ) in output
