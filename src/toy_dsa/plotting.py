"""Plots from saved experiment data."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot_recovery(attack: dict, output: Path, n: int) -> None:
    counts = attack["sample_counts"]
    fig, ax = plt.subplots(figsize=(7, 4))
    for field, label, color in (
        ("mean_correct", "Sample mean", "#2962a3"),
        ("midpoint_correct", "Midpoint of extremes", "#b05222"),
    ):
        means = [
            np.mean([r[field] / n for r in attack["records"] if r["samples"] == count])
            for count in counts
        ]
        ax.plot(counts, means, marker="o", linewidth=2, label=label, color=color)
    ax.set(xlabel="Signatures per key (K)", ylabel="Mean fraction of secret coordinates recovered")
    ax.set_xscale("log")
    ax.set_xticks(counts, labels=[str(k) for k in counts])
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.25)
    ax.legend()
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
