"""
Visualization
=============
Publication-quality charts for the calibration study.
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
from typing import Optional


# Style defaults
STYLE = {
    "figure.facecolor": "#fafafa",
    "axes.facecolor": "#fafafa",
    "axes.edgecolor": "#333333",
    "axes.labelcolor": "#333333",
    "text.color": "#333333",
    "xtick.color": "#555555",
    "ytick.color": "#555555",
    "grid.color": "#dddddd",
    "grid.linestyle": "--",
    "grid.alpha": 0.7,
    "font.family": "sans-serif",
    "font.size": 11,
}


def apply_style():
    plt.rcParams.update(STYLE)
    sns.set_palette("muted")


def calibration_plot(
    decomposition: dict,
    title: str = "Polymarket Calibration Diagram",
    figsize: tuple = (8, 8),
    save_path: Optional[str] = None,
) -> plt.Figure:
    """
    Reliability diagram: the core visualization of the study.
    
    X-axis: Mean forecast probability (what the market says)
    Y-axis: Observed frequency (what actually happened)
    
    Perfect calibration = diagonal line.
    Points above the diagonal = market underestimates probability (buy opportunity).
    Points below = market overestimates (sell/short opportunity).
    """
    apply_style()
    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=figsize, height_ratios=[3, 1], sharex=True
    )
    
    centers = decomposition["bin_mean_forecast"]
    observed = decomposition["bin_observed_freq"]
    counts = decomposition["bin_counts"]
    valid = ~np.isnan(observed) & (counts > 0)
    
    # ── Main calibration plot ──
    # Perfect calibration line
    ax1.plot([0, 1], [0, 1], "k--", alpha=0.5, linewidth=1, label="Perfect calibration")
    
    # Data points (size proportional to sample count)
    sizes = np.clip(counts[valid] / counts[valid].max() * 300, 30, 300)
    scatter = ax1.scatter(
        centers[valid], observed[valid],
        s=sizes, c="#2563eb", alpha=0.8, edgecolors="white", linewidth=1.5,
        zorder=5, label="Observed frequency"
    )
    
    # Shade regions: above diagonal = underpriced, below = overpriced
    ax1.fill_between([0, 1], [0, 1], [1, 1], alpha=0.04, color="green", label="Underpriced (buy)")
    ax1.fill_between([0, 1], [0, 0], [0, 1], alpha=0.04, color="red", label="Overpriced (sell)")
    
    # Annotations
    bs = decomposition["brier_score"]
    rel = decomposition["reliability"]
    res = decomposition["resolution"]
    
    textbox = f"Brier Score: {bs:.4f}\nReliability: {rel:.4f}\nResolution: {res:.4f}"
    ax1.text(
        0.03, 0.97, textbox, transform=ax1.transAxes, fontsize=10,
        verticalalignment="top", fontfamily="monospace",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="white", alpha=0.8, edgecolor="#cccccc"),
    )
    
    ax1.set_ylabel("Observed Frequency (actual outcome rate)")
    ax1.set_title(title, fontsize=14, fontweight="bold", pad=15)
    ax1.legend(loc="lower right", fontsize=9)
    ax1.set_xlim(-0.02, 1.02)
    ax1.set_ylim(-0.02, 1.02)
    ax1.grid(True)
    
    # ── Histogram: sample distribution ──
    bin_edges = np.linspace(0, 1, len(counts) + 1)
    ax2.bar(
        decomposition["bin_centers"], counts,
        width=0.8 / len(counts), color="#94a3b8", edgecolor="white",
    )
    ax2.set_xlabel("Market Implied Probability")
    ax2.set_ylabel("# Markets")
    ax2.set_xlim(-0.02, 1.02)
    ax2.grid(True, axis="y")
    
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    
    return fig


def edge_heatmap(
    edges_df,
    title: str = "Calibration Bias by Probability Bin",
    figsize: tuple = (10, 2),
    save_path: Optional[str] = None,
) -> plt.Figure:
    """
    Heatmap showing where the market over/under-estimates.
    Green = underpriced (buy edge), Red = overpriced (sell edge).
    """
    apply_style()
    fig, ax = plt.subplots(figsize=figsize)
    
    biases = edges_df["bias"].values.reshape(1, -1)
    labels = edges_df["bin_range"].values
    
    # Diverging colormap: red (overpriced) to green (underpriced)
    im = ax.imshow(
        biases, cmap="RdYlGn", aspect="auto",
        vmin=-0.15, vmax=0.15
    )
    
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right", fontsize=8)
    ax.set_yticks([])
    ax.set_title(title, fontsize=12, fontweight="bold")
    
    # Add text annotations
    for i, (bias, sig) in enumerate(zip(edges_df["bias"], edges_df["significant"])):
        color = "white" if abs(bias) > 0.08 else "black"
        weight = "bold" if sig else "normal"
        ax.text(i, 0, f"{bias:+.1%}", ha="center", va="center",
                color=color, fontweight=weight, fontsize=9)
    
    plt.colorbar(im, ax=ax, label="Bias (Observed - Forecast)", shrink=0.8)
    plt.tight_layout()
    
    if save_path:
        fig.savefig(save_path, dpi=150, bbox_inches="tight")
    
    return fig
