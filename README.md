# Predictor

Paper-trading signal for PancakeSwap Prediction (BNB, 5-minute rounds).
**Paper mode only — no wallet, no keys, no real bets.**

## Strategy

On BNB 1-minute candles:

- **Papamallis bands** (EMA21 of highs/lows, slope vs 22 candles) give the
  band color: green = long bias, red = short bias, gray = keep last side.
- **WaveTrend** (LazyBear 10/21) measures momentum stretch.
- When WaveTrend hits an extreme (`|WT1| > 70` by default), bet **against**
  the band color for the next 5-minute round (mean reversion).

Backtest (15 days, aligned 5-minute rounds, 1.94x payout assumed after the
3% house fee): threshold 60 → ~54.6% accuracy; threshold 70 → ~57.2%.
Past performance does not guarantee future results; real payouts depend on
the pool split and the Chainlink oracle price, not exchange candles.

## Usage

```bash
python3 predictor.py backtest --days 15 --threshold 70
python3 predictor.py paper    --threshold 70 --stake 10   # one check, logs to paper_log.jsonl
python3 predictor.py watch    --threshold 70 --stake 10   # headless loop, checks each round
```

No dependencies beyond Python 3 standard library. Market data comes from
Aster public klines. No secrets are read, stored, or needed.
