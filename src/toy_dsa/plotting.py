"""Plots from saved experiment data."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_recovery(attack: dict, protected: dict, output: Path, n: int) -> None:
    counts = attack["sample_counts"]
    if counts != protected["sample_counts"] or attack["seed_count"] != protected["seed_count"]:
        raise ValueError("recovery campaigns must have matching keys and sample counts")
    zero_baseline = np.mean(
        [
            sum(value == 0 for value in row["secret"]) / n
            for row in attack["records"]
            if row["samples"] == counts[-1]
        ]
    )
    fig, axes = plt.subplots(2, 1, figsize=(7.4, 6.1), sharex=True, sharey=True)
    for ax, campaign, title in (
        (axes[0], attack, "Without rejection"),
        (axes[1], protected, "With rejection"),
    ):
        for field, label, color in (
            ("mean_correct", "Sample mean", "#2962a3"),
            ("midpoint_correct", "Midpoint of extremes", "#b05222"),
        ):
            fractions = [
                np.mean([r[field] / n for r in campaign["records"] if r["samples"] == count])
                for count in counts
            ]
            ax.plot(counts, fractions, marker="o", linewidth=2, label=label, color=color)
        ax.axhline(zero_baseline, color="#6f7780", linestyle="--", label="Always guess zero")
        ax.set(title=title, ylabel="Correct coordinate fraction")
        ax.set_xscale("log")
        ax.set_xticks(counts, labels=[str(k) for k in counts])
        ax.set_ylim(0, 1.05)
        ax.grid(alpha=0.25)
        ax.legend(loc="center right", fontsize=10)
    axes[1].set_xlabel("Signatures per key (K)")
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)


def plot_histograms(rejection: dict, output: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, field, title, color in (
        (axes[0], "histogram_before", "Without rejection", "#b05222"),
        (axes[1], "histogram_after", "Accepted signatures", "#2962a3"),
    ):
        counts = {int(k): v for k, v in rejection[field].items()}
        ax.bar(list(counts), list(counts.values()), color=color, width=0.9)
        ax.set_title(title)
        ax.set_xlabel("Signed response c z[j]")
        ax.grid(axis="y", alpha=0.2)
    axes[0].set_ylabel("Count")
    fig.suptitle(f"Coordinate j={rejection['histogram_coordinate']}; 5,000 samples in each panel")
    fig.tight_layout()
    fig.savefig(output, dpi=180)
    plt.close(fig)
