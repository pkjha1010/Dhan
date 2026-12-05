"""Offline test (no login):  python test_live_gap_accum.py"""
import tempfile
from datetime import date
import numpy as np, pandas as pd
import live_gap_accum_backtest as A

# a rally, a 12-day base at 480..500, then a rally away
c = np.r_[np.linspace(300, 460, 20), np.tile([485, 495], 6), np.linspace(530, 800, 12)]
h, l = c + 5, c - 5
h[20:32] = np.minimum(h[20:32], 500); l[20:32] = np.maximum(l[20:32], 480)
lo, hi, s, e = A.last_zone(h, l, c)
assert lo <= 480 and hi >= 500 and hi < 530, (lo, hi, s, e)
assert A.last_zone(np.linspace(100, 900, 60) + 2, np.linspace(100, 900, 60) - 2, np.linspace(100, 900, 60)) is None

d = pd.DataFrame(dict(Open=c, High=h, Low=l, Close=c), index=pd.bdate_range("2026-08-03", periods=len(c)))
day = (d.index[-1] + pd.offsets.BDay(1)).date()
assert A.zone_info(d, day, 490)["in_zone"] and not A.zone_info(d, day, 700)["in_zone"]
# no look-ahead: candles from the entry day on must not change the answer
extra = pd.DataFrame(dict(Open=1.0, High=9999.0, Low=1.0, Close=1.0), index=[pd.Timestamp(day)])
assert A.zone_info(pd.concat([d, extra]), day, 490) == A.zone_info(d, day, 490)


def event(stock, level):
    con = dict(otm_step=0, strike=level, expiry_code=1, expiry_fallback=0, plan_price=20.0, plan_oi=1e7, entry_min=556, entry_price=20.0, exit_min=600, exit_price=28.0,
               reason="TARGET", coverage=1.0, marks={556: 20.0})
    return dict(stock=stock, strategy="GAPL", date=day, level=level, level_yahoo=level, signal_date=day, entry_day=2, lot=100, touch_min=556, contracts=[con])


# 5 setups in the same minute, max 4 open: filtering the in-zone one lets the 5th trade in
names = ["AAA", "BBB", "CCC", "DDD", "EEE"]
A.OUT = tempfile.mkdtemp()
TA, TB, _ = A.compare([event(n, 490 if n == "AAA" else 700) for n in names], {n: d for n in names}, [day])
assert list(TA.stock) == names[:4] and list(TB.stock) == names[1:], (list(TA.stock), list(TB.stock))
print("ALL TESTS PASSED")
