"""Scientific figures for the three study result groups."""

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


BLUE = "#2864a5"
ORANGE = "#c66820"


def save_figures(root, public, reproduction, additional, costs):
    folder = Path(root) / "results" / "analysis" / "figures"
    folder.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.8), constrained_layout=True)
    y = np.arange(len(public))
    labels = [f"{r['task']} {r['condition']} (n={r['n']})" for r in public]
    axes[0].barh(y, [r["repairs"] for r in public], color=BLUE, label="Wrong to right")
    axes[0].barh(y, [-r["regressions"] for r in public], color=ORANGE, label="Right to wrong")
    axes[0].axvline(0, color="black", linewidth=0.7)
    axes[0].set_yticks(y, labels)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Answer changes (losses negative)")
    axes[0].legend(loc="upper left", fontsize=8)
    for i, row in enumerate(public):
        axes[1].plot(row["ci95_pp"], [i, i], color=BLUE)
        axes[1].plot(row["delta_pp"], i, "o", color=BLUE)
    axes[1].axvline(0, color="black", linestyle="--", linewidth=0.7)
    axes[1].set_yticks(y, labels)
    axes[1].invert_yaxis()
    axes[1].set_xlabel("Net change (pp), paired 95% interval")
    fig.suptitle("Study 1: Small net gains can conceal repairs and regressions")
    fig.savefig(folder / "study1_paired_effects.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), constrained_layout=True)
    groups = reproduction["agreement"]
    x = np.arange(3)
    axes[0].bar(x-0.18, [r["author_correct"] for r in groups], width=0.36, color=BLUE, label="Authors")
    axes[0].bar(x+0.18, [r["local_correct"] for r in groups], width=0.36, color=ORANGE, label="Replication")
    axes[0].set_xticks(x, [r["condition"] for r in groups])
    axes[0].set_ylim(0, 30)
    axes[0].set_ylabel("Correct answers out of 30")
    axes[0].legend()
    for i, row in enumerate(groups):
        axes[0].text(i, row["local_correct"]+0.6, str(row["local_correct"]), ha="center")
    for study, label, color in [(1, "Authors", BLUE), (2, "Replication", ORANGE)]:
        table = {r["condition"]: r for r in costs if r["study"] == study and r["task"] == "aime24"}
        axes[1].plot(x, [table[c]["mean_thinking_tokens"] for c in ["B0", "W2", "W4"]], "o-", label=label, color=color)
    axes[1].set_xticks(x, ["B0", "W2", "W4"])
    axes[1].set_ylabel("Mean serialized thinking tokens")
    axes[1].legend()
    fig.suptitle("Study 2: AIME24 scores and all 90 extracted answers reproduce")
    fig.savefig(folder / "study2_reproduction.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 4.1), constrained_layout=True)
    axes[0].bar(["B0", "W4"], [additional["baseline_correct"], additional["treatment_correct"]], color=[BLUE, ORANGE])
    axes[0].set_ylim(0, 500)
    axes[0].set_ylabel("Correct answers out of 500")
    for i, value in enumerate([additional["baseline_correct"], additional["treatment_correct"]]):
        axes[0].text(i, value+7, str(value), ha="center")
    axes[1].bar(["Wrong to right", "Right to wrong"], [additional["repairs"], additional["regressions"]], color=[BLUE, ORANGE])
    axes[1].set_ylabel("Changed answers")
    axes[1].set_ylim(0, max(additional["repairs"], additional["regressions"])+2)
    for i, value in enumerate([additional["repairs"], additional["regressions"]]):
        axes[1].text(i, value+0.2, str(value), ha="center")
    table = {r["condition"]: r for r in costs if r["study"] == 3}
    values = [table[c]["mean_thinking_tokens"] for c in ["B0", "W4"]]
    axes[2].bar(["B0", "W4"], values, color=[BLUE, ORANGE])
    axes[2].set_ylabel("Mean serialized thinking tokens")
    for i, value in enumerate(values):
        axes[2].text(i, value+60, f"{value:,.0f}", ha="center")
    axes[2].set_ylim(0, max(values)*1.18)
    fig.suptitle(f"Study 3: Additional MATH, net change {additional['delta_pp']:+.1f} percentage points")
    fig.savefig(folder / "study3_additional_math.png", dpi=180)
    plt.close(fig)


def save_sensitivity_figure(root):
    root = Path(root)
    source = root / "results" / "public_audit" / "sample_size_sensitivity.json"
    rows = json.loads(source.read_text())
    fig, ax = plt.subplots(figsize=(7.5, 4.2), constrained_layout=True)
    summaries = []
    for condition, color in [("W2", BLUE), ("W4", ORANGE)]:
        groups = sorted([r for r in rows if r["condition"] == condition], key=lambda r: r["n"])
        low, median, high = [], [], []
        for row in groups:
            values = np.asarray(row["delta_pp_samples"])
            q = np.quantile(values, [0.025, 0.5, 0.975])
            low.append(q[0]); median.append(q[1]); high.append(q[2])
            summaries.append({"condition": condition, "n": row["n"], "median_pp": float(q[1]),
                              "subset_95_range_pp": [float(q[0]), float(q[2])],
                              "positive_fraction": float((values > 1e-12).mean()),
                              "zero_fraction": float((abs(values) < 1e-12).mean()),
                              "negative_fraction": float((values < -1e-12).mean())})
        x = np.arange(len(groups))
        ax.plot(x, median, "o-", color=color, label=condition)
        ax.fill_between(x, low, high, color=color, alpha=0.13)
    ax.axhline(0, color="black", linewidth=0.7, linestyle="--")
    ax.set_xticks(np.arange(5), [30, 60, 100, 200, 500])
    ax.set_xlabel("Subset size sampled without replacement from MATH500")
    ax.set_ylabel("Net accuracy change (percentage points)")
    ax.set_title("Study 1: Sensitivity to which benchmark questions are included")
    ax.legend(title="Median and central 95% of 2,000 subsets")
    folder = root / "results" / "analysis"
    fig.savefig(folder / "figures" / "study1_subset_sensitivity.png", dpi=180)
    plt.close(fig)
    (folder / "study1" / "subset_sensitivity_summary.json").write_text(json.dumps(summaries, indent=2) + "\n")
