# Live GAP strategy vs accumulation-zone filter: 2026-01-01 to 2026-08-30

Funds Rs 600,000 (fixed), 7% per trade, costs 0.5% + Rs 47 per trade (estimate)
Zone: >= 8 days, range <= 2.5 x ATR14, last 120 days, buffer 0 x ATR

## A vs B

| run | trades | win_pct | gross_pnl | costs | net_pnl | avg_ret_pct | profit_factor | max_drawdown |
|---|---|---|---|---|---|---|---|---|
| A LIVE | 256 | 55.1 | 588953 | 61733 | 527220 | 5.75 | 1.68 | -96428 |
| B NO_ACCUM | 147 | 55.8 | 270814 | 35301 | 235512 | 5.05 | 1.55 | -78163 |

## GAPL

| run | trades | win_pct | gross_pnl | costs | net_pnl | avg_ret_pct | profit_factor |
|---|---|---|---|---|---|---|---|
| A LIVE | 158 | 53.2 | 345710 | 36816 | 308894 | 6.22 | 1.58 |
| B NO_ACCUM | 86 | 50.0 | 78503 | 19145 | 59359 | 3.61 | 1.2 |

## GAPS

| run | trades | win_pct | gross_pnl | costs | net_pnl | avg_ret_pct | profit_factor |
|---|---|---|---|---|---|---|---|
| A LIVE | 98 | 58.2 | 243243 | 24917 | 218326 | 5.0 | 1.9 |
| B NO_ACCUM | 61 | 63.9 | 192310 | 16157 | 176154 | 7.08 | 2.32 |

## Run A trades split by zone (the main test of the filter)

| group | trades | win_pct | gross_pnl | costs | net_pnl | avg_ret_pct | profit_factor |
|---|---|---|---|---|---|---|---|
| outside zone | 126 | 54.8 | 239223 | 29922 | 209301 | 4.9 | 1.57 |
| inside zone (B skips) | 130 | 55.4 | 349730 | 31811 | 317919 | 6.58 | 1.79 |

## Net PnL by month

| month | A_LIVE | B_NO_ACCUM | difference |
|---|---|---|---|
| 2026-01 | 129516 | 63187 | -66328 |
| 2026-02 | -402 | -14724 | -14322 |
| 2026-03 | 209401 | 198173 | -11229 |
| 2026-04 | 40063 | 199 | -39864 |
| 2026-05 | 6641 | -11594 | -18235 |
| 2026-06 | 235365 | 61600 | -173764 |
| 2026-07 | -35499 | -33165 | 2335 |
| 2026-08 | -57866 | -28165 | 29701 |
