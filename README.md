# Polymarket Probability Calibration Study

**Are prediction markets well-calibrated? An empirical analysis of 5,000 resolved Polymarket markets.**

## Key Findings

**1. Polymarket beats random chance but shows systematic overconfidence.**
The market's Brier Score of 0.128 significantly outperforms a naive 0.50 baseline (0.250), confirming that prices contain real information. However, the market systematically overestimates the probability of "Yes" outcomes across every probability bin — events priced at 50% resolve "Yes" only ~23% of the time.

**2. The overconfidence bias is statistically significant across all price ranges.**
Every probability bin shows negative bias (observed frequency < market price), with the largest miscalibration in the [0.60, 0.70) range at -44.3%. All bins pass a two-sided binomial test at p < 0.05, indicating this is not random noise.

**3. Calibration does not improve closer to resolution.**
Counterintuitively, the Brier Score *worsens* from 0.105 (1 week before) to 0.185 (1 hour before). This appears driven by short-duration crypto markets (e.g., "Will BTC go up in 5 minutes?") where prices hover near 0.50 but outcomes are heavily skewed toward "No."

**4. Market category matters.** Crypto markets (Brier 0.096) are better calibrated than sports markets (0.140), suggesting more sophisticated participants in crypto-adjacent prediction markets.

## Calibration Diagram

The reliability diagram below shows the core finding. Each point represents a probability bin; perfect calibration would place all points on the diagonal. Points below the diagonal indicate the market overestimates probability.

![Calibration Plot](docs/img/calibration_plot.png)

## Edge Heatmap

Systematic biases by probability bin. Red = market overprices "Yes" (sell opportunity). All bins are statistically significant.

![Edge Heatmap](docs/img/edge_heatmap.png)

## Temporal Calibration

How calibration changes as markets approach resolution. The Brier Score worsens closer to resolution in this sample, driven by short-duration crypto markets with skewed outcomes.

![Calibration by Horizon](docs/img/calibration_by_horizon.png)

## Methodology

### Data Collection
- **Source**: Polymarket Gamma API (public, no authentication) + CLOB API (price history)
- **Scope**: 5,000 resolved markets fetched via paginated `/markets/keyset` endpoint
- **Usable sample**: 554 markets with non-trivial last trade prices (excluding prices > 0.99 or < 0.01)
- **Price history**: 116 markets with temporal price data from `/prices-history` endpoint

### Calibration Framework

We use the **Brier Score** as our primary metric, decomposed into three components (Murphy, 1973):

```
BS = Reliability - Resolution + Uncertainty
```

- **Reliability** (0.043): How close grouped forecasts are to observed frequencies. Lower = better calibrated.
- **Resolution** (0.052): How much forecasts differ from the base rate. Higher = more informative.
- **Uncertainty** (0.137): Inherent outcome uncertainty. Not controllable.

For edge identification, we apply a **binomial test** per probability bin: given *n* markets priced at ~*p*, is the observed "Yes" rate significantly different from *p*?

### Key Methodological Decisions

1. **Last trade price as forecast**: We use `lastTradePrice` as the market's implied probability. This is the most generous test — earlier prices would be less calibrated by construction.

2. **Binary markets only**: We filter to Yes/No markets where `outcomePrices` settles to [1, 0] or [0, 1].

3. **Exclusion of trivial prices**: Markets where `lastTradePrice` > 0.99 or < 0.01 are excluded (already resolved in all but name).

### Limitations

- **Sample composition**: The usable sample skews toward short-duration crypto and sports markets. Political and macro markets — often considered Polymarket's strongest category — are underrepresented because they tend to have `lastTradePrice` near 0 or 1 by the time they close.

- **Outcome imbalance**: 463 "No" vs 91 "Yes" (5:1 ratio). Many markets are structured as "Will unlikely thing X happen?" where the base rate is low. This means the observed overconfidence bias may partially reflect a **longshot bias** — a well-documented phenomenon in betting markets where low-probability events are systematically overpriced.

- **Price history coverage**: The CLOB API returns empty history for most resolved markets (especially older or short-lived ones), limiting the temporal analysis to 116 markets. A production-quality study would collect price snapshots in real-time before resolution.

- **No transaction cost modeling**: The edge analysis shows gross expected value without accounting for bid-ask spreads, fees (3-7% taker fee on Polymarket), or slippage. Net profitability would require orderbook-level analysis.

## Project Structure

```
polymarket-calibration/
├── README.md
├── requirements.txt
├── .gitignore
├── src/
│   ├── api_client.py              # Polymarket API wrapper (Gamma + CLOB)
│   ├── calibration.py             # Brier score decomposition, edge detection
│   ├── data_processing.py         # Raw API → clean DataFrame
│   ├── visualization.py           # Calibration plots, heatmaps
│   ├── fetch_data.py              # Paginated fetch of 5K resolved markets
│   ├── fetch_price_history.py     # CLOB price history for temporal analysis
│   ├── run_calibration.py         # Main analysis: Brier score + edge identification
│   └── calibration_with_history.py # Temporal calibration by forecast horizon
├── data/
│   └── (generated locally via fetch_data.py — not tracked in git)
└── docs/
    └── methodology.md             # Extended methodology notes
```

## Reproducing Results

```bash
git clone https://github.com/AbrahamCJ7/polymarket-calibration.git
cd polymarket-calibration
pip install -r requirements.txt

# Step 1: Fetch resolved markets (~2 min)
python src/fetch_data.py

# Step 2: Run calibration analysis
python src/run_calibration.py

# Step 3: Fetch price history (~3 min)
python src/fetch_price_history.py

# Step 4: Temporal calibration analysis
python src/calibration_with_history.py
```

## Future Work

- **Real-time price collection**: Capture price snapshots at fixed intervals before resolution using WebSocket feeds, enabling a cleaner temporal analysis.
- **Category-specific calibration**: Stratify by market type (politics, sports, crypto, macro) with larger samples per category.
- **Bayesian calibration model**: Replace binning with a Bayesian logistic regression to estimate calibration as a continuous function of price — this would be **Project 2** in the roadmap.
- **Cross-platform comparison**: Compare calibration against Kalshi and Manifold Markets using their APIs.
- **Net edge after costs**: Model bid-ask spreads and fees to determine which biases survive transaction costs.

## Tools

Python 3.10+ · pandas · numpy · scipy · matplotlib · seaborn · scikit-learn · httpx

## References

- Murphy, A. H. (1973). A new vector partition of the probability score. *Journal of Applied Meteorology*, 12(4), 595–600.
- Bickel, J. E. (2007). Some comparisons among quadratic, spherical, and logarithmic scoring rules. *Decision Analysis*, 4(2), 49–65.
- Polymarket API Documentation: [docs.polymarket.com](https://docs.polymarket.com)

## Author

**Abraham Carrillo Jimenez**
Economist · Quantitative Analyst · [LinkedIn](https://linkedin.com/in/abraham-carrillo-jiménez-ab93b11b7)
