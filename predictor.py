#!/usr/bin/env python3
"""Predictor — PancakeSwap Prediction (BNB) paper-trading signal, headless.

Strategy (backtested 2026-12-17): on BNB 1m candles, when WaveTrend
(LazyBear 10/21) reaches an extreme (|WT1| > threshold, default 70),
bet AGAINST the Papamallis band color for the next 5-minute round
(mean reversion). Paper mode only: no wallet, no keys, no real bets.

Usage:
  python3 predictor.py backtest [--days 15] [--threshold 70]
  python3 predictor.py paper [--threshold 70] [--stake 10]   # one round check
  python3 predictor.py watch [--threshold 70] [--stake 10]   # loop, headless

Paper bets are appended to paper_log.jsonl next to this script.
No secrets are read or needed. Market data: Aster public klines.
"""
import argparse, json, os, sys, time, urllib.request, datetime

API = "https://fapi.asterdex.com/fapi/v3/klines"
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "paper_log.jsonl")
TZ = datetime.timezone(datetime.timedelta(hours=-3))


def fetch_1m(symbol="BNB", limit=1500, end=None):
    rows = {}
    for _ in range(max(1, limit // 1500 + 1)):
        url = f"{API}?symbol={symbol}USDT&interval=1m&limit=1500"
        if end:
            url += f"&endTime={end}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.load(urllib.request.urlopen(req, timeout=20))
        if not data:
            break
        for r in data:
            rows[r[6] + 1] = r
        end = data[0][0] - 1
        if len(rows) >= limit:
            break
    cut = (int(time.time() * 1000) // 60000) * 60000
    candles = []
    for t in sorted(rows):
        if t <= cut:
            r = rows[t]
            candles.append({"time": t, "open": float(r[1]), "high": float(r[2]),
                            "low": float(r[3]), "close": float(r[4]),
                            "volume": float(r[5])})
    return candles[-limit:]


def ema(vals, n):
    k = 2 / (n + 1)
    out, e = [], None
    for v in vals:
        e = v if e is None else e + (v - e) * k
        out.append(e)
    return out


def compute(candles):
    """Papamallis band color side + WaveTrend WT1/WT2 per candle."""
    eh = el = None
    bands, side, papa = [], 0, []
    for c in candles:
        eh = c["high"] if eh is None else eh + (c["high"] - eh) / 11
        el = c["low"] if el is None else el + (c["low"] - el) / 11
        bands.append((eh, el))
        col = 0
        if len(bands) > 22:
            up, dn = eh - bands[-23][0], el - bands[-23][1]
            if c["close"] > eh and up > 0 and dn > 0:
                col = 1
            elif c["close"] < el and up < 0 and dn < 0:
                col = -1
        if col:
            side = col
        papa.append(side)
    ap = [(c["high"] + c["low"] + c["close"]) / 3 for c in candles]
    esa = ema(ap, 10)
    d = ema([abs(a - e) for a, e in zip(ap, esa)], 10)
    ci = [(a - e) / (0.015 * dd) if dd else 0 for a, e, dd in zip(ap, esa, d)]
    wt1 = ema(ci, 21)
    wt2 = [sum(wt1[max(0, i - 3):i + 1]) / len(wt1[max(0, i - 3):i + 1])
           for i in range(len(wt1))]
    return papa, wt1, wt2


def signal(candles, threshold=70):
    papa, wt1, wt2 = compute(candles)
    i = len(candles) - 1
    bet = None
    if abs(wt1[i]) > threshold and papa[i]:
        bet = "DOWN" if papa[i] > 0 else "UP"  # reversal: against the color
    return {"time": datetime.datetime.fromtimestamp(candles[i]["time"] / 1000, TZ).isoformat(),
            "price": candles[i]["close"], "wt1": round(wt1[i], 1),
            "wt2": round(wt2[i], 1), "band_side": "long" if papa[i] > 0 else "short",
            "bet": bet, "threshold": threshold}


def backtest(days=15, threshold=70, payout=1.94):
    candles = fetch_1m(limit=days * 1440 + 500)
    papa, wt1, _ = compute(candles)
    n = w = 0
    for i in range(200, len(candles) - 5):
        if abs(wt1[i]) <= threshold or not papa[i]:
            continue
        # only aligned 5-minute rounds, like PancakeSwap Prediction
        if datetime.datetime.fromtimestamp(candles[i]["time"] / 1000, TZ).minute % 5:
            continue
        bet = -papa[i]
        fut = candles[i + 5]["close"] / candles[i]["close"] - 1
        if fut == 0:
            continue
        n += 1
        w += (fut > 0) == (bet > 0)
    acc = w / n if n else 0
    ev = acc * (payout - 1) - (1 - acc)
    print(f"Backtest {days}d threshold>{threshold}: {n} bets "
          f"({n/days:.1f}/day) accuracy {acc*100:.1f}% EV/bet {ev*100:+.1f}% "
          f"(payout {payout}x assumed)")
    return n, acc, ev


def paper_once(threshold=70, stake=10):
    candles = fetch_1m(limit=600)
    s = signal(candles, threshold)
    s["stake_usd"] = stake if s["bet"] else 0
    s["mode"] = "paper"
    with open(LOG, "a") as f:
        f.write(json.dumps(s) + "\n")
    print(json.dumps(s))
    return s


def watch(threshold=70, stake=10):
    print("Watching BNB 1m, paper mode. Ctrl+C to stop.", flush=True)
    last_round = None
    while True:
        now = datetime.datetime.now(TZ)
        round_key = now.strftime("%Y-%m-%d %H:") + str(now.minute // 5)
        if now.minute % 5 == 0 and round_key != last_round:
            last_round = round_key
            try:
                paper_once(threshold, stake)
            except Exception as e:
                print(f"error: {e}", flush=True)
        time.sleep(10)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["backtest", "paper", "watch"])
    p.add_argument("--days", type=int, default=15)
    p.add_argument("--threshold", type=float, default=70)
    p.add_argument("--stake", type=float, default=10)
    a = p.parse_args()
    if a.mode == "backtest":
        backtest(a.days, a.threshold)
    elif a.mode == "paper":
        paper_once(a.threshold, a.stake)
    else:
        watch(a.threshold, a.stake)
