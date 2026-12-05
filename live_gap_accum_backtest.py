"""live_gap_accum_backtest.py - LIVE zeko GAP strategy, two runs on the same data:
  A  LIVE       : the strategy as active now (all its filters, exits and limits; replayed by live_gap_backtest.py)
  B  NO_ACCUM   : the same, but a trade is skipped when its entry level is inside the LAST daily accumulation zone

ACCUMULATION ZONE (daily candles completed BEFORE the entry day, so no look-ahead)
  The most recent block of at least AZ_DAYS (8) days, ending within the last AZ_LOOKBACK (120) days, whose
  highest high - lowest low <= AZ_ATR (2.5) x ATR(14) of the block's last day.  It is extended backwards while that stays true.
  Zone = block low .. block high.  Skip when  low - buf <= entry level <= high + buf,  buf = AZ_BUFFER_ATR (0) x latest ATR(14).
  Applies to GAPL and GAPS.  Skipped trades free their slot / funds for later trades in run B, as they would live.

Put next to live_gap_backtest.py in the Dhan repo.   python live_gap_accum_backtest.py
"""
import os
os.environ["LB_COMPOUND"] = os.environ.get("LB_COMPOUND") or "0"       # same funds every day = fair A / B comparison
os.environ["LB_FUNDS"] = os.environ.get("LB_FUNDS") or "172000"
import numpy as np, pandas as pd
import live_gap_backtest as L

B = L.B
AZ_DAYS = L.env("AZ_DAYS", 8)
AZ_ATR = L.env("AZ_ATR", 2.5)
AZ_LOOKBACK = L.env("AZ_LOOKBACK", 120)
AZ_BUFFER = L.env("AZ_BUFFER_ATR", 0.0)
OUT = L.env("AZ_OUT", "live_accum_results")


def atr14(H, Lo, C):
    prev = np.r_[C[0], C[:-1]]
    tr = np.maximum(H - Lo, np.maximum(np.abs(H - prev), np.abs(Lo - prev)))
    return pd.Series(tr).rolling(14).mean().values


def last_zone(H, Lo, C):
    """Arrays of COMPLETED days only.  -> (low, high, first index, last index) of the most recent accumulation block, or None."""
    H, Lo, C = (np.asarray(x, float) for x in (H, Lo, C))
    n = len(C)
    if n < max(14, AZ_DAYS): return None
    a = atr14(H, Lo, C)
    for e in range(n - 1, max(n - 1 - AZ_LOOKBACK, AZ_DAYS - 2), -1):
        if not a[e] > 0: continue
        s = e - AZ_DAYS + 1
        lo, hi, width = Lo[s:e + 1].min(), H[s:e + 1].max(), AZ_ATR * a[e]
        if hi - lo > width: continue
        while s > 0 and max(hi, H[s - 1]) - min(lo, Lo[s - 1]) <= width:
            s -= 1; lo, hi = min(lo, Lo[s]), max(hi, H[s])
        return float(lo), float(hi), s, e
    return None


def zone_info(d, day, level):
    """d = Yahoo daily frame of the stock, day = entry day."""
    p = d[d.index < pd.Timestamp(day)]
    H, Lo, C = p.High.values.astype(float), p.Low.values.astype(float), p.Close.values.astype(float)
    z = last_zone(H, Lo, C)
    if z is None: return dict(in_zone=False, zone_low=np.nan, zone_high=np.nan, zone_from="", zone_to="")
    lo, hi, s, e = z
    buf = AZ_BUFFER * atr14(H, Lo, C)[-1]
    return dict(in_zone=bool(lo - buf <= level <= hi + buf), zone_low=round(lo, 2), zone_high=round(hi, 2), zone_from=str(p.index[s].date()), zone_to=str(p.index[e].date()))


def daily_history():
    """Longer history than the live backtest needs, for the 120-day zone search."""
    import yfinance as yf
    raw = yf.download([s + ".NS" for s in L.SYMBOLS], start=str((pd.Timestamp(L.START) - pd.Timedelta(days=300)).date()),
                      end=str((pd.Timestamp(L.END) + pd.Timedelta(days=1)).date()), group_by="ticker", auto_adjust=False, progress=False, threads=True)
    out = {}
    for s in L.SYMBOLS:
        try: d = raw[s + ".NS"][["Open", "High", "Low", "Close"]].dropna()
        except KeyError: print(f"{s}: no Yahoo data", flush=True); continue
        if len(d) < 15: continue
        d.index = pd.DatetimeIndex(d.index).tz_localize(None).normalize()
        out[s] = d
    if not out: raise B.Fatal("Yahoo gave no data - run again later")
    return out


def summary(name, T, D):
    row = dict(run=name)
    if T.empty: return dict(row, trades=0, win_pct=0, gross_pnl=0, costs=0, net_pnl=0, avg_ret_pct=0, profit_factor=0, max_drawdown=0)
    eq = np.r_[0.0, D.net_pnl.cumsum().values] + L.FUNDS
    return dict(row, **L.stats(T), max_drawdown=round(float((eq - np.maximum.accumulate(eq)).min())))


def save(T, path):
    if T.empty: pd.DataFrame().to_csv(path, index=False); return
    o = T.drop(columns=["marks"]).copy()
    for c in ("touch_min", "entry_min", "exit_min"): o[c.replace("_min", "_time")] = o.pop(c).map(L.hhmm)
    o.round(2).to_csv(path, index=False)


def compare(events, daily, days):
    for e in events: e.update(zone_info(daily[e["stock"]], e["date"], e["level_yahoo"]))
    TA, SA, DA = L.replay(events, days)
    TB, SB, DB = L.replay([e for e in events if not e["in_zone"]], days)
    SB += [dict(stock=e["stock"], strategy=e["strategy"], date=e["date"], level=e["level"], reason="in accumulation zone") for e in events if e["in_zone"]]
    text = [f"# Live GAP strategy vs accumulation-zone filter: {L.START} to {L.END}", "",
            f"Funds Rs {L.FUNDS:,.0f} ({'compounding' if L.COMPOUND else 'fixed'}), {L.CAP_PCT:g}% per trade, costs {L.COST_PCT:g}% + Rs {L.BROKERAGE:g} per trade (estimate)",
            f"Zone: >= {AZ_DAYS} days, range <= {AZ_ATR:g} x ATR14, last {AZ_LOOKBACK} days, buffer {AZ_BUFFER:g} x ATR", "",
            "## A vs B", "", L.table([summary("A LIVE", TA, DA), summary("B NO_ACCUM", TB, DB)]), ""]
    for code in L.STRATS:
        rows = [dict(run=n, **L.stats(T[T.strategy == code])) for n, T in (("A LIVE", TA), ("B NO_ACCUM", TB)) if len(T) and (T.strategy == code).any()]
        text += [f"## {code}", "", L.table(rows), ""]
    if len(TA):
        rows = [dict(group="inside zone (B skips)" if z else "outside zone", **L.stats(g)) for z, g in TA.groupby("in_zone")]
        text += ["## Run A trades split by zone (the main test of the filter)", "", L.table(rows), ""]
        m = lambda T: T.groupby(T.date.astype(str).str[:7]).net_pnl.sum() if len(T) else pd.Series(dtype=float)
        mon = pd.concat([m(TA).rename("A"), m(TB).rename("B")], axis=1).fillna(0)
        text += ["## Net PnL by month", "", L.table([dict(month=i, A_LIVE=round(r.A), B_NO_ACCUM=round(r.B), difference=round(r.B - r.A)) for i, r in mon.iterrows()]), ""]
        n = int(TA.in_zone.sum())
        if n < 50: text += [f"Only {n} trades fell inside a zone: too few to judge. Run a longer period.", ""]
    save(TA, f"{OUT}/trades_A_live.csv"); save(TB, f"{OUT}/trades_B_no_accum.csv")
    pd.DataFrame(SA).to_csv(f"{OUT}/skipped_A.csv", index=False); pd.DataFrame(SB).to_csv(f"{OUT}/skipped_B.csv", index=False)
    text = "\n".join(text)
    open(f"{OUT}/REPORT.md", "w").write(text)
    print(text, flush=True)
    return TA, TB, SA


def main():
    os.makedirs(OUT, exist_ok=True); os.makedirs(L.CACHE, exist_ok=True)
    print(f"Backtest {L.START} .. {L.END}, {len(L.SYMBOLS)} stocks", flush=True)
    daily = daily_history()
    cand = L.candidates(daily, pd.Timestamp(L.START), pd.Timestamp(L.END))
    if cand.empty: raise SystemExit("No setups in this period")
    print(f"{len(cand)} candidate stock-days", flush=True)
    dh = B.Dhan(); mst = B.load_master()
    events, skips = L.build_events(dh, cand, mst)
    # zone test uses the level on the Yahoo price scale (build_events rescales it to Dhan after a split / bonus)
    ylevel = {(r.stock, r.strategy, r.date): r.level for r in cand.itertuples()}
    for e in events: e["level_yahoo"] = ylevel[(e["stock"], e["strategy"], e["date"])]
    days = sorted({x.date() for d in daily.values() for x in d.index if pd.Timestamp(L.START) <= x <= pd.Timestamp(L.END)})
    _, SA, _ = compare(events, daily, days)
    pd.DataFrame(skips).to_csv(f"{OUT}/skipped_no_data_or_entry.csv", index=False)
    failed = sum(1 for s in skips if s["reason"] == "Dhan request failed")
    if failed: print(f"WARNING: {failed} setups skipped because a Dhan request failed - run again to retry them", flush=True)


if __name__ == "__main__":
    try: main()
    except (B.Fatal, B.Stop) as e: raise SystemExit(f"STOP: {e}")
