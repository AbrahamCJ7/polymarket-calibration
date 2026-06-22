# Polymarket Probability Calibration Study

**Are prediction markets well-calibrated? An empirical analysis of Polymarket's implied probabilities vs. actual outcomes.**

## Motivation

Prediction markets price contracts between $0 and $1, where the price represents the market's implied probability of an event occurring. A *well-calibrated* market means that events priced at 70% should resolve "Yes" approximately 70% of the time. 

This project measures Polymarket's calibration empirically: we collect resolved markets, bin them by implied probability, and compare against actual resolution rates. Deviations from perfect calibration represent potential edges — systematic biases that a quantitative trader could exploit.

## Research Questions

1. **Overall calibration**: How close is Polymarket to perfect calibration across all resolved markets?
2. **Category effects**: Do some categories (politics, sports, crypto, macro) show stronger biases than others?
3. **Temporal dynamics**: Do prices become better calibrated as resolution dates approach? How fast does the market incorporate new information?
4. **Liquidity & calibration**: Are low-liquidity markets less calibrated (and therefore more exploitable)?
5. **Edge identification**: Can we systematically identify probability ranges where the market is consistently over- or under-confident?

## Methodology

- **Data source**: Polymarket Gamma API (public, no auth required) + CLOB API (public endpoints for price history)
- **Scope**: All resolved markets available via the API
- **Calibration metric**: Brier Score decomposition (reliability + resolution + uncertainty)
- **Visualization**: Calibration plots, reliability diagrams, category heatmaps

## Project Structure

```
polymarket-calibration/
├── README.md
├── requirements.txt
├── notebooks/
│   ├── 01_data_collection.ipynb      # Fetch & store resolved markets
│   ├── 02_exploratory_analysis.ipynb  # Market landscape: categories, volumes, durations
│   ├── 03_calibration_analysis.ipynb  # Core calibration study
│   └── 04_edge_identification.ipynb   # Where are the biases? Actionable signals
├── src/
│   ├── __init__.py
│   ├── api_client.py                  # Polymarket API wrapper (Gamma + CLOB)
│   ├── data_processing.py            # Cleaning, binning, feature engineering
│   ├── calibration.py                # Brier score, reliability diagrams, statistical tests
│   └── visualization.py              # Publication-quality charts
├── data/
│   └── .gitkeep                      # Raw & processed data (gitignored, reproducible via notebooks)
└── docs/
    └── methodology.md                # Detailed methodology notes
```

## Key Concepts

### Brier Score Decomposition

The Brier Score measures forecast accuracy:

$$BS = \frac{1}{N} \sum_{i=1}^{N} (f_i - o_i)^2$$

where $f_i$ is the forecast probability and $o_i$ is the outcome (0 or 1). We decompose it into:

- **Reliability**: How close forecasts are to observed frequencies (lower = better calibrated)
- **Resolution**: How much forecasts differ from the base rate (higher = more informative)
- **Uncertainty**: Inherent uncertainty of the outcomes (not controllable)

### Why This Matters for Trading

If markets priced at 0.30 actually resolve "Yes" 40% of the time, buying at 0.30 yields positive expected value:

$$EV = 0.40 \times (1 - 0.30) - 0.60 \times 0.30 = 0.28 - 0.18 = +\$0.10$$

That's a 33% return on a $0.30 contract. The goal is to find these systematic mispricings.

## Setup

```bash
pip install -r requirements.txt
```

Then run notebooks in order (01 → 04). Data collection takes ~10 minutes depending on API rate limits.

## Tools

- Python 3.10+
- pandas, numpy, scipy, matplotlib, seaborn
- httpx (async HTTP client for API calls)
- scikit-learn (calibration utilities)

## Status

🔬 Work in progress — data collection and exploratory analysis complete, calibration study underway.

## Author

**Abraham Carrillo Jimenez**  
Quantitative Analyst | Economist | [LinkedIn](https://linkedin.com/in/abraham-carrillo-jiménez-ab93b11b7)
