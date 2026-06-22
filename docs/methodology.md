# Methodology

## What is probability calibration?

A forecaster (or market) is **calibrated** if events it assigns probability *p* to actually occur with frequency *p*. For example, if Polymarket prices 100 different events at $0.70, we'd expect roughly 70 of them to resolve "Yes."

This is distinct from **accuracy** (did you get it right?) and **discrimination** (can you tell apart likely vs. unlikely events?). A forecaster can be well-calibrated but uninformative (always predicting the base rate), or accurate on average but poorly calibrated in specific ranges.

## Why prediction markets?

Prediction markets aggregate the beliefs of many participants, weighted by their willingness to risk capital. The Efficient Market Hypothesis suggests prices should reflect all available information — including calibrated probabilities. Testing this empirically tells us:

1. **Do markets process information efficiently?** If calibration is poor, the wisdom of crowds has limits.
2. **Are there exploitable biases?** Systematic deviations from calibration represent trading opportunities with positive expected value.
3. **How does liquidity affect information quality?** Thin markets may be less efficient, creating edges for informed participants.

## Data collection strategy

We use **closing prices** (the last available price before resolution) as our forecast probability. This is the most generous test of calibration — earlier prices would naturally be less calibrated due to unresolved uncertainty.

For temporal analysis, we also collect price snapshots at various points before resolution to study how calibration improves as events approach.

## Statistical testing

For each probability bin, we use a **binomial test** to determine whether the observed resolution rate is significantly different from the mean forecast probability:

- **H₀**: The observed frequency equals the mean market price (market is calibrated in this bin)
- **H₁**: They differ (systematic bias exists)

We apply Bonferroni correction for multiple testing when comparing across many bins.

## Limitations

- **Survivorship bias**: We only see markets that resolved. Cancelled or voided markets are excluded.
- **Closing price bias**: Using final prices is generous to the market. A trader must trade *before* resolution.
- **Category coverage**: Polymarket's market mix is not representative of all possible events.
- **Vig and fees**: Trading costs mean an edge must exceed the bid-ask spread to be profitable.
