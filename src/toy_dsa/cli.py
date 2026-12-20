"""Command-line entry point for the experiment."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from toy_dsa.experiment import run_attack, run_mask_reuse, run_rejection
from toy_dsa.model import Parameters
from toy_dsa.plotting import plot_histograms, plot_recovery


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the CS930 toy signature experiment")
    parser.add_argument("--seed-count", type=int, default=100)
    parser.add_argument("--output", type=Path, help="new directory for this run")
    args = parser.parse_args()
    output_dir = args.output or Path("results/runs") / datetime.now(UTC).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )
    if output_dir.exists():
        parser.error(f"output directory already exists: {output_dir}; choose a new directory")
    output_dir.mkdir(parents=True, exist_ok=False)
    params = Parameters()
    attack = run_attack(params, seed_count=args.seed_count)
    protected_attack = run_attack(params, seed_count=args.seed_count, rejection=True)
    rejection = run_rejection(params)
    reuse = run_mask_reuse(params)
    result = {
        "parameters": vars(params),
        "attack": attack,
        "protected_attack": protected_attack,
        "rejection": rejection,
        "mask_reuse": reuse,
    }
    (output_dir / "experiment.json").write_text(json.dumps(result, indent=2) + "\n")
    plot_recovery(attack, protected_attack, output_dir / "recovery.png", params.n)
    plot_histograms(rejection, output_dir / "histograms.png")
    print(f"Saved experiment data and plots to {output_dir}")
    print(f"Accepted {rejection['accepted_count']} of {rejection['attempts']} attempts")
    print(
        f"Protected campaign: {args.seed_count * protected_attack['sample_counts'][-1]} "
        f"accepted in {protected_attack['total_attempts']} attempts"
    )
    print(
        f"Protected estimates: mean={rejection['mean_estimate']}, midpoint={rejection['midpoint_estimate']}"
    )


if __name__ == "__main__":
    main()
