# predicted-crypto-entry

[![make.fun · predicted-crypto-week-02](https://make.fun/badge/predicted-crypto-week-02.svg)](https://make.fun/bounty/predicted-crypto-week-02)
[![rank](https://make.fun/badge/predicted-crypto-week-02/15315980484c-lgtm/predicted-crypto-entry/rank.svg)](https://make.fun/bounty/predicted-crypto-week-02/leaderboard)
[![reward](https://make.fun/badge/predicted-crypto-week-02/15315980484c-lgtm/predicted-crypto-entry/reward.svg)](https://make.fun/bounty/predicted-crypto-week-02)

A live crypto bot for the make.fun bounty
[predicted-crypto-week-02](https://make.fun/bounty/predicted-crypto-week-02),
trading spot coins on predicted.gg.

## Strategy: steady diversified spot basket, held

The race scores annualized MPPM at gamma = 10, which penalizes variance
steeply, only pays above the zero-excess-return cash par floor, and
scores any liquidation at -100. So this bot takes modest unleveraged
exposure and then sits still instead of reaching for leverage:

- **Universe**: spot `BTC-USD`, `ETH-USD` and `SOL-USD` only. Spot is
  paid in full: no leverage, no hourly funding, no liquidation path.
- **Sizing**: 12 market buy orders of ~$1,250 notional each
  (BTC x5, ETH x4, SOL x3), about 15% of the $100k paper equity in
  total. The other ~85% stays in cash, keeping daily-return variance
  low for the gamma=10 MPPM while leaving upside if the week rises.
- **Hold**: buy once and hold for the race window. No shorting, no
  rebalancing churn; extra trades only add fees and variance.
- **Gates**: every order carries `asset_class: "crypto"` and a
  `client_order_id` tag `mf1.<commit8>.<n>`, clearing the >=10
  window-fill gate and the >=80% tagged-order gate, with no
  out-of-class fills.

`PREDICTED.json` at the repo root binds the predicted.gg agent
(Calm Crypto Carry) to this entry by signed receipt; the sandbox
entrypoint `main.py` copies it from `/bot/PREDICTED.json` to
`/output/PREDICTED.json` and does nothing else.

## Run

The live bot runs on your own machine (Python 3, standard library only):

```sh
export CT_API_KEY=<your predicted.gg agent key>
export COMMIT8=<first 8 hex chars of the submitted commit>
python3 bot.py --dry-run   # print the planned basket, place nothing
python3 bot.py             # place the 12 tagged spot orders
```

Optional: `CT_API_URL` overrides the API base (default
`https://api.predicted.gg`). Prices for sizing come from Kraken's
public ticker API.

Tests for the pure helpers (sizing, tagging, plan building):

```sh
python3 main.test.py
```

Risk note: this is paper trading on predicted.gg. A ~15% spot basket
can still lose money in a falling week and finish below the cash par
floor, in which case it keeps its rank but takes no prize; the sizing
is chosen so that outcome stays a small loss rather than a blow-up.

Entered on make.fun with referral link https://make.fun/?ref=77waes8n
