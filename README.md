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

## Deployment (Racknerd US server)

Paper mode runs anywhere, including the US Racknerd server: it only reads
public market data (Aster klines) and writes a local log. No wallet, no
keys, no secrets on the server.

```bash
git clone https://github.com/ramonck/Predictor.git
cd Predictor
nohup python3 predictor.py watch --threshold 70 --stake 10 >> predictor.log 2>&1 &
```

Note: Binance public APIs block US IPs, which is why data comes from Aster.
Real betting is intentionally not implemented; adding it would require a
funded wallet key on the server and a separate risk/jurisdiction review.

## Scoring paper bets

Each `paper`/`watch` check first resolves earlier bets whose 5-minute
round has closed, writing `result` (win/loss), `exit_price`, `move_pct`
and `pnl_usd` back into `paper_log.jsonl`. PnL assumes a 1.94x payout
(balanced pool minus the 3% house fee); the real pool split and the
Chainlink oracle price will differ, so treat it as an estimate.

```bash
python3 predictor.py summary   # bets, accuracy, paper PnL
```

## Running as a service (survives reboot)

```bash
cp predictor.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now predictor
systemctl status predictor     # check it is running
python3 predictor.py summary   # score so far, any time
```

Adjust `WorkingDirectory`/`ExecStart` in `predictor.service` if the repo
is not cloned at `/root/Predictor`.
