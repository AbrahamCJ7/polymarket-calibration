"""
Calibration Analysis
====================
Tools for measuring how well Polymarket's implied probabilities
match actual outcome frequencies.

Core concept: If the market says 70%, events should resolve "Yes" ~70% of the time.
Deviations = potential trading edges.
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Tuple, Optional


def brier_score(forecasts: np.ndarray, outcomes: np.ndarray) -> float:
    """
    Brier Score: mean squared error between forecasts and outcomes.
    
    BS = (1/N) * Σ(f_i - o_i)²
    
    Range: [0, 1]. Lower is better.
    - 0.0 = perfect forecasts
    - 0.25 = random coin flip baseline (always predict 0.5)
    
    Parameters
    ----------
    forecasts : array of floats in [0, 1]
        Implied probabilities from market prices.
    outcomes : array of ints in {0, 1}
        Actual resolutions (1 = Yes, 0 = No).
    """
    return np.mean((forecasts - outcomes) ** 2)


def brier_decomposition(
    forecasts: np.ndarray,
    outcomes: np.ndarray,
    n_bins: int = 10,
) -> dict:
    """
    Murphy decomposition of the Brier Score into three components:
    
    BS = Reliability - Resolution + Uncertainty
    
    - Reliability (REL): How close grouped forecasts are to observed frequencies.
      Lower = better calibrated. This is what we're primarily studying.
    
    - Resolution (RES): How much the forecasts differ from the base rate.
      Higher = more informative forecasts (the market is actually discriminating).
    
    - Uncertainty (UNC): Inherent outcome uncertainty = p̄(1 - p̄).
      Not controllable — just reflects how balanced the outcomes are.
    
    Parameters
    ----------
    forecasts : array of floats in [0, 1]
    outcomes : array of {0, 1}
    n_bins : int
        Number of probability bins for grouping.
    
    Returns
    -------
    dict with keys: brier_score, reliability, resolution, uncertainty,
                    bin_centers, bin_counts, bin_observed_freq, bin_mean_forecast
    """
    forecasts = np.asarray(forecasts, dtype=float)
    outcomes = np.asarray(outcomes, dtype=float)
    N = len(forecasts)
    
    # Base rate
    p_bar = outcomes.mean()
    uncertainty = p_bar * (1 - p_bar)
    
    # Bin forecasts
    bin_edges = np.linspace(0, 1, n_bins + 1)
    bin_indices = np.digitize(forecasts, bin_edges) - 1
    bin_indices = np.clip(bin_indices, 0, n_bins - 1)
    
    reliability = 0.0
    resolution = 0.0
    bin_centers = []
    bin_counts = []
    bin_observed_freq = []
    bin_mean_forecast = []
    
    for k in range(n_bins):
        mask = bin_indices == k
        n_k = mask.sum()
        
        if n_k == 0:
            bin_centers.append((bin_edges[k] + bin_edges[k + 1]) / 2)
            bin_counts.append(0)
            bin_observed_freq.append(np.nan)
            bin_mean_forecast.append(np.nan)
            continue
        
        f_k = forecasts[mask].mean()   # mean forecast in this bin
        o_k = outcomes[mask].mean()    # observed frequency in this bin
        
        reliability += n_k * (f_k - o_k) ** 2
        resolution += n_k * (o_k - p_bar) ** 2
        
        bin_centers.append((bin_edges[k] + bin_edges[k + 1]) / 2)
        bin_counts.append(n_k)
        bin_observed_freq.append(o_k)
        bin_mean_forecast.append(f_k)
    
    reliability /= N
    resolution /= N
    
    return {
        "brier_score": brier_score(forecasts, outcomes),
        "reliability": reliability,
        "resolution": resolution,
        "uncertainty": uncertainty,
        # Per-bin data for plotting
        "bin_centers": np.array(bin_centers),
        "bin_counts": np.array(bin_counts),
        "bin_observed_freq": np.array(bin_observed_freq),
        "bin_mean_forecast": np.array(bin_mean_forecast),
    }


def calibration_error(
    forecasts: np.ndarray,
    outcomes: np.ndarray,
    n_bins: int = 10,
    metric: str = "ECE",
) -> float:
    """
    Expected Calibration Error (ECE) or Maximum Calibration Error (MCE).
    
    ECE = Σ (n_k / N) * |o_k - f_k|
    MCE = max_k |o_k - f_k|
    
    These are common in the ML calibration literature and provide 
    a single-number summary of miscalibration.
    """
    decomp = brier_decomposition(forecasts, outcomes, n_bins)
    
    valid = ~np.isnan(decomp["bin_observed_freq"])
    diffs = np.abs(
        decomp["bin_observed_freq"][valid] - decomp["bin_mean_forecast"][valid]
    )
    counts = decomp["bin_counts"][valid]
    
    if metric.upper() == "ECE":
        return np.average(diffs, weights=counts)
    elif metric.upper() == "MCE":
        return diffs.max() if len(diffs) > 0 else 0.0
    else:
        raise ValueError(f"Unknown metric: {metric}. Use 'ECE' or 'MCE'.")


def find_edges(
    forecasts: np.ndarray,
    outcomes: np.ndarray,
    n_bins: int = 20,
    min_samples: int = 30,
    significance: float = 0.05,
) -> pd.DataFrame:
    """
    Identify probability bins where market prices systematically 
    deviate from actual outcomes — i.e., potential trading edges.
    
    For each bin with enough samples, we test:
    H0: observed_freq = mean_forecast (market is calibrated here)
    H1: observed_freq ≠ mean_forecast (systematic bias)
    
    Uses a binomial test: if 40 out of 100 markets priced at ~30% resolve Yes,
    is 40% significantly different from 30%?
    
    Parameters
    ----------
    min_samples : int
        Minimum markets per bin to consider (avoids noise).
    significance : float
        p-value threshold for flagging a bin as miscalibrated.
    
    Returns
    -------
    DataFrame with columns:
        bin_range, n_markets, mean_forecast, observed_freq, 
        bias (obs - forecast), expected_value_long, p_value, significant
    """
    decomp = brier_decomposition(forecasts, outcomes, n_bins)
    
    results = []
    bin_edges = np.linspace(0, 1, n_bins + 1)
    bin_indices = np.digitize(forecasts, bin_edges) - 1
    bin_indices = np.clip(bin_indices, 0, n_bins - 1)
    
    for k in range(n_bins):
        mask = bin_indices == k
        n_k = mask.sum()
        
        if n_k < min_samples:
            continue
        
        f_k = forecasts[mask].mean()
        o_k = outcomes[mask].mean()
        n_yes = outcomes[mask].sum()
        
        # Binomial test: is the observed "Yes" rate significantly 
        # different from what the market price implies?
        p_value = stats.binomtest(
            int(n_yes), n_k, f_k, alternative="two-sided"
        ).pvalue
        
        # Expected value of buying "Yes" at price f_k 
        # when true probability is o_k:
        # EV = o_k * (1 - f_k) - (1 - o_k) * f_k = o_k - f_k
        ev_long = o_k - f_k
        
        results.append({
            "bin_range": f"[{bin_edges[k]:.2f}, {bin_edges[k+1]:.2f})",
            "n_markets": n_k,
            "mean_forecast": round(f_k, 4),
            "observed_freq": round(o_k, 4),
            "bias": round(o_k - f_k, 4),
            "ev_per_dollar_long": round(ev_long, 4),
            "p_value": round(p_value, 4),
            "significant": p_value < significance,
        })
    
    return pd.DataFrame(results)
