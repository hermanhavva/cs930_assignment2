"""Command-line entry point for the experiment."""

import argparse
import json
from pathlib import Path

from toy_dsa.experiment import run_attack, run_mask_reuse, run_rejection
from toy_dsa.model import Parameters
from toy_dsa.plotting import plot_histograms, plot_recovery


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the CS930 toy signature experiment")
    parser.add_argument("--seed-count", type=int, default=100)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    params = Parameters()
    args.output.mkdir(parents=True, exist_ok=True)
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
    (args.output / "experiment.json").write_text(json.dumps(result, indent=2) + "\n")
    plot_recovery(attack, protected_attack, args.output / "recovery.png", params.n)
    plot_histograms(rejection, args.output / "histograms.png")
    print(f"Saved experiment data and plots to {args.output}")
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
