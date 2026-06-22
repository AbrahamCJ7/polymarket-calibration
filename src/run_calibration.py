import json
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import sys

# Add src to path for imports
sys.path.insert(0, os.path.dirname(__file__))
from calibration import brier_decomposition, find_edges
from visualization import calibration_plot, edge_heatmap

# ── 1. Load data ────────────────────────────────────────
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "resolved_markets_raw.json")
with open(DATA_PATH, "r") as f:
    raw = json.load(f)

markets = raw.get("markets", raw) if isinstance(raw, dict) else raw
print(f"Total raw markets: {len(markets)}")

# ── 2. Parse into DataFrame ─────────────────────────────
df = pd.DataFrame(markets)

# Parse outcome from settlement prices
# outcomePrices = '["1", "0"]' means Yes won; '["0", "1"]' means No won
def parse_settlement(prices_str):
    """Returns 1 if Yes won, 0 if No won, NaN otherwise."""
    try:
        if isinstance(prices_str, str):
            prices = json.loads(prices_str)
        else:
            prices = prices_str
        p_yes = float(prices[0])
        if p_yes >= 0.99:
            return 1
        elif p_yes <= 0.01:
            return 0
        else:
            return np.nan  # Not fully resolved
    except:
        return np.nan

df["resolved_yes"] = df["outcomePrices"].apply(parse_settlement)

# lastTradePrice = the market's implied probability (our forecast)
df["forecast"] = pd.to_numeric(df["lastTradePrice"], errors="coerce")

# Volume as numeric
df["volume"] = pd.to_numeric(df["volume"], errors="coerce")

# ── 3. Filter to usable markets ─────────────────────────
mask = (
    df["closed"] == True,
    df["resolved_yes"].notna(),
    df["forecast"].notna(),
    df["forecast"] > 0.01,    # Exclude trivially priced
    df["forecast"] < 0.99,    # Exclude trivially priced
)

df_clean = df[np.all(mask, axis=0)].copy()
print(f"Usable markets (resolved, non-trivial price): {len(df_clean)}")
print(f"  Resolved Yes: {df_clean['resolved_yes'].sum():.0f}")
print(f"  Resolved No:  {(1 - df_clean['resolved_yes']).sum():.0f}")
print(f"  Forecast range: [{df_clean['forecast'].min():.3f}, {df_clean['forecast'].max():.3f}]")
print(f"  Median volume: ${df_clean['volume'].median():,.0f}")

if len(df_clean) < 20:
    print("\nNot enough markets. Try fetching more (increase max_markets).")
    exit()

# ── 4. Brier Score Decomposition ────────────────────────
forecasts = df_clean["forecast"].values
outcomes = df_clean["resolved_yes"].values

decomp = brier_decomposition(forecasts, outcomes, n_bins=10)

print(f"\n{'='*50}")
print(f"  CALIBRATION RESULTS")
print(f"{'='*50}")
print(f"  Brier Score:  {decomp['brier_score']:.4f}")
print(f"  Reliability:  {decomp['reliability']:.4f}  (lower = better calibrated)")
print(f"  Resolution:   {decomp['resolution']:.4f}  (higher = more informative)")
print(f"  Uncertainty:  {decomp['uncertainty']:.4f}")
print(f"{'='*50}")
print(f"\n  Reference: random baseline (always 0.5) = 0.2500")
print(f"  Market beats random by: {0.25 - decomp['brier_score']:.4f}")

# ── 5. Calibration Plot ────────────────────────────────
FIGS_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
fig = calibration_plot(
    decomp,
    title=f"Polymarket Calibration (n={len(df_clean)} resolved markets)",
    save_path=os.path.join(FIGS_DIR, "calibration_plot.png"),
)
print(f"\nCalibration plot saved to data/calibration_plot.png")

# ── 6. Find Edges ──────────────────────────────────────
edges = find_edges(forecasts, outcomes, n_bins=10, min_samples=10)
print(f"\n{'='*50}")
print(f"  EDGE ANALYSIS")
print(f"{'='*50}")
print(edges.to_string(index=False))

# Save edge heatmap
fig2 = edge_heatmap(
    edges,
    title="Where is Polymarket Miscalibrated?",
    save_path=os.path.join(FIGS_DIR, "edge_heatmap.png"),
)
print(f"\nEdge heatmap saved to data/edge_heatmap.png")

# ── 7. Quick category breakdown ─────────────────────────
if "feeType" in df_clean.columns:
    print(f"\n{'='*50}")
    print(f"  MARKETS BY CATEGORY (feeType proxy)")
    print(f"{'='*50}")
    for cat, group in df_clean.groupby("feeType"):
        if len(group) >= 10:
            bs = np.mean((group["forecast"].values - group["resolved_yes"].values) ** 2)
            print(f"  {cat}: n={len(group)}, Brier={bs:.4f}")

plt.show()
print("\nDone! Check the plots.")