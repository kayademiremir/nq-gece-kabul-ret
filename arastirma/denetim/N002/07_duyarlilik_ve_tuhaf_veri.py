import os
import datetime as dt
import pandas as pd
import numpy as np

# Import functions from 06_yeniden_hesap
import importlib.util
spec = importlib.util.spec_from_file_location("yh", "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/calisma/06_yeniden_hesap.py")
yh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yh)

VERI_DIR = yh.VERI_DIR
OUT_DIR = yh.OUT_DIR

# 1. Inspect Sunday session and 2014 missing days in A
print("=== 1. Inspecting Sunday session & 2014 missing dates in nq_1m_2010_2015 ===")
df10 = yh.load_ohlcv_files([("orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet")])
sun_rows = df10[df10["sess_date"].apply(lambda d: d.weekday() == 6)]
print(f"Sunday sess_date rows: {len(sun_rows)}")
if len(sun_rows) > 0:
    print(sun_rows[["open", "close", "volume", "symbol", "ts_ny", "sess_date"]].head(10).to_string())
    print(sun_rows[["open", "close", "volume", "symbol", "ts_ny", "sess_date"]].tail(10).to_string())

# Check all NYSE open days in 2010-06-07..2015-12-31 with zero bars or few bars
sess_counts = df10.groupby("sess_date").size()
for d in yh.nyse_open_days(dt.date(2010, 6, 7), dt.date(2015, 12, 31)):
    cnt = int(sess_counts.get(d, 0))
    if cnt < 500:
        print(f"  Low/zero bar NYSE day in 2010-2015: {d} (half={d in yh.HALF_DATES}), total_bars={cnt}")

# Check 2014-06-10..2014-06-20 volumes and roll
print("\n=== 2014-06-09..2014-06-20 session volumes ===")
vol10 = df10.groupby(["sess_date", "ym"])["volume"].sum().unstack(fill_value=0)
print(vol10.loc[dt.date(2014,6,9):dt.date(2014,6,20), [(2014,6), (2014,9)]].to_string())

# Check low-bar days in 2016-2026
print("\n=== 2. Low/zero bar NYSE days in 2016-2026 ===")
df16_26 = yh.load_ohlcv_files([
    ("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2019.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
])
sc2 = df16_26.groupby("sess_date").size()
for d in yh.nyse_open_days(dt.date(2016, 1, 4), dt.date(2026, 12, 28)):
    cnt = int(sc2.get(d, 0))
    if cnt < 500:
        print(f"  Low/zero bar NYSE day in 2016-2026: {d} (half={d in yh.HALF_DATES}), total_bars={cnt}")

# 3. Check 09:30-09:59 missing bars and 10:01-15:29 missing bars on trade days
print("\n=== 3. Checking missing intraday bars on trade days & March 2020 ===")
trades = pd.read_csv(os.path.join(OUT_DIR, "islemler_detay.csv"))
all_df = pd.concat([df10, df16_26]).sort_index()
by_ym = {ym: grp.set_index("ts_ny")[["open", "high", "low", "close", "volume"]].sort_index() for ym, grp in all_df.groupby("ym", sort=False)}

# Check all 3 days with missing 30m bars in B+C
exp_map, id_to_ym = yh.load_definitions()
df_BC = df16_26[df16_26["sess_date"] >= dt.date(2019, 1, 2)]
active_BC = yh.compute_active_contracts(df_BC, exp_map)
for d in yh.nyse_open_days(dt.date(2019, 1, 2), dt.date(2026, 12, 28)):
    if d in yh.HALF_DATES:
        continue
    ym = active_BC.get(d)
    g = by_ym[ym]
    t0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 30), tz="America/New_York")
    t1 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 59), tz="America/New_York")
    n30 = len(g.loc[t0:t1])
    if n30 < 30:
        in_tr = d.isoformat() in set(trades["gun"])
        print(f"  Missing 30m bars on {d} (ym={ym}): count={n30}/30, trade_taken={in_tr}")

# Check missing 10:01-15:29 bars on trade days
miss_trade_days = []
for r in trades.itertuples(index=False):
    d = dt.date.fromisoformat(r.gun)
    y, m = map(int, r.ym.split("-"))
    g = by_ym[(y, m)]
    t0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1), tz="America/New_York")
    t1 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 29), tz="America/New_York")
    n_day = len(g.loc[t0:t1])
    if n_day < 329:
        miss_trade_days.append((r.donem, r.gun, r.erken, r.cikis_ani, n_day))
print(f"Trade days with < 329 bars in 10:01-15:29: {len(miss_trade_days)}")
for x in miss_trade_days[:15]:
    print(" ", x)

# 4. Check sensitivity to:
#   (a) early exit spread interpretation (max on exit leg only vs max on BOTH legs)
#   (b) half-days included vs excluded in 60-day TBBO spread average
#   (c) "last 60 calendar/trading days' measured" vs "last 60 measured days"
print("\n=== 4. Sensitivity Checks ===")
# (a) Early exit spread: max on both legs vs exit leg only
for donem, grp in trades.groupby("donem"):
    fee = 1.0 if donem == "A" else 3.8
    # Current: (sp_in/2 + fee)*0.25/giris + (eff_sp_out/2)*0.25/cikis
    # Alt: if erken==1, use max(sp_in, sp_out) on BOTH legs?
    alt_in = np.where(grp["erken"] == 1, np.maximum(grp["sp_in"], grp["sp_out"]), grp["sp_in"])
    alt_out = np.where(grp["erken"] == 1, np.maximum(grp["sp_in"], grp["sp_out"]), grp["sp_out"])
    alt_mal = (alt_in / 2.0 + fee) * 0.25 / grp["giris"] + (alt_out / 2.0) * 0.25 / grp["cikis"]
    alt_net = grp["brut"] - alt_mal
    alt_olc = alt_net / grp["sigma"]
    diff_bp = (alt_net - grp["net"]) * 1e4
    # Sharpe diff
    n = len(grp)
    years = {"A": 2109/251.0, "B": 1724/251.0, "C": 246/251.0}[donem]
    sr0 = grp["olcekli"].mean() / grp["olcekli"].std(ddof=1) * np.sqrt(n / years)
    sr1 = alt_olc.mean() / alt_olc.std(ddof=1) * np.sqrt(n / years)
    print(f"  [{donem}] Early-exit max on exit-only vs both-legs: SR {sr0:.4f} -> {sr1:.4f} (diff={sr1-sr0:+.4f}), mean net diff={diff_bp.mean():+.4f} bp")

# (b) Check trades where sp_in_src != 'meas' or sp_out_src != 'meas' (for year >= 2016)
non_meas = trades[(trades["sp_in_src"] != "meas") & (trades["sp_in_src"] != "fixed_2") | ((trades["sp_out_src"] != "meas") & (trades["sp_out_src"] != "fixed_2"))]
print(f"\nTrades using fallback/post-Sep21 TBBO spread: {len(non_meas)}")
print(non_meas[["donem", "gun", "ym", "erken", "sp_in", "sp_out", "sp_in_src", "sp_out_src", "maliyet"]].to_string(index=False))

# Check 2026-09-21 last 60 measured days: full-only vs full+half
spread_map, _ = yh.build_tbbo_spreads(id_to_ym)
full_in, all_in = [], []
full_out, all_out = [], []
for d in yh.nyse_open_days(dt.date(2019, 1, 2), dt.date(2026, 9, 21)):
    ym = active_BC.get(d)
    if ym is None:
        continue
    v_in = spread_map.get((d, ym, "in"))
    v_out = spread_map.get((d, ym, "out"))
    if v_in is not None:
        all_in.append((d, v_in))
        if d not in yh.HALF_DATES:
            full_in.append((d, v_in))
    if v_out is not None:
        all_out.append((d, v_out))
        if d not in yh.HALF_DATES:
            full_out.append((d, v_out))

print(f"\nPost 2026-09-21 60-day avg (last 60 measured days):")
print(f"  full+half: in={np.mean([v for _,v in all_in[-60:]]):.4f}, out={np.mean([v for _,v in all_out[-60:]]):.4f}")
print(f"  full-only: in={np.mean([v for _,v in full_in[-60:]]):.4f}, out={np.mean([v for _,v in full_out[-60:]]):.4f}")
# Also last 60 NYSE full days up to 2026-09-21 (some may be missing due to roll)
last60_full_dates = [d for d in yh.nyse_open_days(dt.date(2026, 1, 2), dt.date(2026, 9, 21)) if d not in yh.HALF_DATES][-60:]
win60_in = [spread_map[(d, active_BC[d], "in")] for d in last60_full_dates if (d, active_BC[d], "in") in spread_map]
win60_out = [spread_map[(d, active_BC[d], "out")] for d in last60_full_dates if (d, active_BC[d], "out") in spread_map]
print(f"  within last 60 full days ({len(win60_in)} meas): in={np.mean(win60_in):.4f}, out={np.mean(win60_out):.4f}")

# Check 2016-2017 TBBO: does instrument_id mapping match active contract on all days except 2016-12-12?
print("\n=== 5. Check 2016-2018 TBBO vs active contract ===")
df_A_1618 = yh.load_ohlcv_files([("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet")])
# Use active from full A
df_A_full = pd.concat([df10, df_A_1618]).sort_index()
active_A = yh.compute_active_contracts(df_A_full, exp_map)
mismatches_A = []
for d in yh.nyse_open_days(dt.date(2016, 1, 4), dt.date(2018, 12, 31)):
    if d in yh.HALF_DATES:
        continue
    ym = active_A.get(d)
    if (d, ym, "in") not in spread_map or (d, ym, "out") not in spread_map:
        mismatches_A.append((d, ym, (d, ym, "in") in spread_map, (d, ym, "out") in spread_map))
print(f"2016-2018 full days missing active TBBO: {len(mismatches_A)}", mismatches_A)
