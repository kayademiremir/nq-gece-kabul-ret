import os
import datetime as dt
import pandas as pd
import numpy as np

OUT_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/calisma"
VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

import importlib.util
spec = importlib.util.spec_from_file_location("yh", os.path.join(OUT_DIR, "06_yeniden_hesap.py"))
yh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yh)

trades_det = pd.read_csv(os.path.join(OUT_DIR, "islemler_detay.csv"))

# 1. Verify C warmed up only from 2025-09-01 matches C from B+C identically
exp_map, id_to_ym = yh.load_definitions()
spread_map, day_syms_seen = yh.build_tbbo_spreads(id_to_ym)

df_25_26 = yh.load_ohlcv_files([
    ("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
])
df_25_26 = df_25_26[df_25_26["sess_date"] >= dt.date(2025, 9, 1)]
daily_C_ind, trades_C_ind, _ = yh.run_block(
    df_25_26, exp_map, spread_map, day_syms_seen,
    dt.date(2025, 9, 2), dt.date(2026, 12, 28), "C_ind",
    fee_fn=lambda d: 3.8
)
trades_C_ind = trades_C_ind[trades_C_ind["gun"] >= dt.date(2026, 1, 2)].reset_index(drop=True)
trades_C_main = trades_det[trades_det["donem"] == "C"].reset_index(drop=True)
print(f"=== 1. C independent warmup check: main={len(trades_C_main)}, ind={len(trades_C_ind)} ===")
max_diff_C = max(
    (trades_C_ind["net"].values - trades_C_main["net"].values).__abs__().max(),
    (trades_C_ind["sigma"].values - trades_C_main["sigma"].values).__abs__().max(),
    (trades_C_ind["olcekli"].values - trades_C_main["olcekli"].values).__abs__().max(),
)
print(f"  Max diff in net/sigma/olcekli: {max_diff_C:.2e}")

# 2. Check DST mismatch weeks (where London 08:00 != 03:00 NY, i.e., == 04:00 NY) in trades
dst_trades = []
for r in trades_det.itertuples(index=False):
    d = dt.date.fromisoformat(r.gun)
    t_lon = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 8, 0), tz="Europe/London").tz_convert("America/New_York")
    if t_lon.hour != 3:
        dst_trades.append((r.donem, r.gun, t_lon.strftime("%H:%M %Z"), r.yon, r.net * 1e4))
print(f"\n=== 2. Trades on US/UK DST mismatch weeks (London 08:00 != 03:00 NY): {len(dst_trades)} ===")
for x in dst_trades[:12]:
    print(" ", x)

# 3. Hand-verify 20-day rolling windows (gece_med20, r30_med20, sigma) on 2 trades:
#    one in 2016 (with 2016 TBBO instrument_id + DST check if available) and one in 2026 (post Sep 21)
print("\n=== 3. Checking 20-day rolling windows & 2016-2017 TBBO + DST trade ===")
# Pick a 2016 or 2017 trade on DST mismatch week if exists, else first 2017 trade
t_2016_dst = [x for x in dst_trades if x[1].startswith("2016") or x[1].startswith("2017")]
print("  2016/2017 DST mismatch trades:", t_2016_dst)

# Independently verify 2026-11-09's 20-day rolling windows from daily_C_ind
d_target = dt.date(2026, 11, 9)
prev20 = daily_C_ind[daily_C_ind["gun"] < d_target].tail(20)
assert len(prev20) == 20
r_main = trades_det[trades_det["gun"] == "2026-11-09"].iloc[0]
# Recompute sigma directly from raw OHLCV for those 20 days!
raw26 = pd.concat([
    pd.read_parquet(os.path.join(VERI_DIR, "acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"), columns=["open", "high", "low", "close", "symbol"]),
    pd.read_parquet(os.path.join(VERI_DIR, "acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"), columns=["open", "high", "low", "close", "symbol"]),
])
raw26 = raw26[~raw26["symbol"].str.contains("-", na=True)].copy()
raw26.index = raw26.index.tz_convert("America/New_York")
REV_M = {3: "H", 6: "M", 9: "U", 12: "Z"}

r_day_sq_list = []
abs_gece_list = []
abs_r30_list = []
all_open = yh.nyse_open_days(dt.date(2026, 1, 2), dt.date(2026, 12, 28))
open_i = {d: i for i, d in enumerate(all_open)}
for row20 in prev20.itertuples(index=False):
    dd = row20.gun
    ym = row20.ym
    sym = f"NQ{REV_M[ym[1]]}{ym[0]%10}"
    pd_prev = all_open[open_i[dd] - 1]
    hm = (13, 0) if pd_prev in yh.HALF_DATES else (16, 0)
    t_pc = pd.Timestamp(dt.datetime(pd_prev.year, pd_prev.month, pd_prev.day, hm[0], hm[1]), tz="America/New_York")
    t_0929 = pd.Timestamp(dt.datetime(dd.year, dd.month, dd.day, 9, 29), tz="America/New_York")
    t_0959 = pd.Timestamp(dt.datetime(dd.year, dd.month, dd.day, 9, 59), tz="America/New_York")
    t_1001 = pd.Timestamp(dt.datetime(dd.year, dd.month, dd.day, 10, 1), tz="America/New_York")
    t_1530 = pd.Timestamp(dt.datetime(dd.year, dd.month, dd.day, 15, 30), tz="America/New_York")
    s_sym = raw26[raw26["symbol"] == sym]
    p1601 = float(s_sym.at[t_pc, "close"])
    p0930 = float(s_sym.at[t_0929, "close"])
    p1000 = float(s_sym.at[t_0959, "close"])
    p1001 = float(s_sym.at[t_1001, "open"])
    p1530 = float(s_sym.at[t_1530, "open"])
    abs_gece_list.append(abs(np.log(p0930 / p1601)))
    abs_r30_list.append(abs(np.log(p1000 / p0930)))
    r_day_sq_list.append(np.log(p1530 / p1001) ** 2)

sig_chk = float(np.sqrt(np.mean(r_day_sq_list)))
gmed_chk = float(np.median(abs_gece_list))
rmed_chk = float(np.median(abs_r30_list))
gece_orani_chk = abs(r_main["gece"]) / gmed_chk
uzaklik_chk = (np.log(r_main["p1000"] / r_main["tepe"]) * r_main["yon"]) / rmed_chk
print(f"  2026-11-09 20-day rolling hand-check:")
print(f"    sigma:      main={r_main['sigma']:.12f}, chk={sig_chk:.12f}, diff={abs(r_main['sigma']-sig_chk):.2e}")
print(f"    gece_orani: main={r_main['gece_orani']:.12f}, chk={gece_orani_chk:.12f}, diff={abs(r_main['gece_orani']-gece_orani_chk):.2e}")
print(f"    uzaklik:    main={r_main['uzaklik']:.12f}, chk={uzaklik_chk:.12f}, diff={abs(r_main['uzaklik']-uzaklik_chk):.2e}")

# 4. Also check 2016/2017 TBBO on a trade day (e.g., 2016-10-31 DST mismatch if present)
if t_2016_dst:
    d_str = t_2016_dst[0][1]
    r16 = trades_det[trades_det["gun"] == d_str].iloc[0]
    d = dt.date.fromisoformat(d_str)
    ym_y, ym_m = map(int, r16["ym"].split("-"))
    tbbo_fn = f"nq_tbbo_{d.year}.tbbo.parquet"
    tdf = pd.read_parquet(os.path.join(VERI_DIR, "orneklem_ici", tbbo_fn), columns=["ts_event", "instrument_id", "bid_px_00", "ask_px_00"])
    ts_ny = pd.DatetimeIndex(tdf["ts_event"]).tz_convert("America/New_York")
    m_sym = tdf["instrument_id"].map(id_to_ym) == (ym_y, ym_m)
    t_in0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1, 0), tz="America/New_York")
    t_ou0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 30, 0), tz="America/New_York")
    q_in = tdf[(ts_ny >= t_in0) & (ts_ny < t_in0 + pd.Timedelta(seconds=10)) & m_sym]
    q_ou = tdf[(ts_ny >= t_ou0) & (ts_ny < t_ou0 + pd.Timedelta(seconds=10)) & m_sym]
    sp_in_c = float(np.quantile((q_in["ask_px_00"] - q_in["bid_px_00"]) / 0.25, 0.90))
    sp_ou_c = float(np.quantile((q_ou["ask_px_00"] - q_ou["bid_px_00"]) / 0.25, 0.90))
    print(f"  {d_str} (DST mismatch + 2016/17 TBBO): n_q_in={len(q_in)}, n_q_out={len(q_ou)}, sp_in main={r16['sp_in']} chk={sp_in_c}, sp_out main={r16['sp_out']} chk={sp_ou_c}")

# 5. Check zero-padded daily calendar series ACF vs trade-indexed ACF
print("\n=== 5. Daily calendar-series (zero-padded) ACF vs Trade-series ACF ===")
# Reconstruct valid full days for A, B, C from 06_yeniden_hesap
# Actually compute directly for C from daily_C_ind (2026) and check quick stats
dC = daily_C_ind[daily_C_ind["gun"] >= dt.date(2026, 1, 2)].copy()
tr_map = dict(zip(trades_det["gun"], trades_det["olcekli"]))
for donem, start_d, end_d in [
    ("A", dt.date(2010, 6, 7), dt.date(2018, 12, 31)),
    ("B", dt.date(2019, 1, 2), dt.date(2025, 12, 31)),
    ("C", dt.date(2026, 1, 2), dt.date(2026, 12, 28)),
]:
    full_days = [d for d in yh.nyse_open_days(start_d, end_d) if d not in yh.HALF_DATES]
    # Remove first 21 days for A and B (cold start: 1 skipped + 20 warmup)
    if donem in ("A", "B"):
        full_days = full_days[21:]
    s_day = np.array([tr_map.get(d.isoformat(), 0.0) for d in full_days])
    sc = s_day - s_day.mean()
    denom = float(np.sum(sc ** 2))
    r1_day = float(np.sum(sc[1:] * sc[:-1]) / denom)
    r2_day = float(np.sum(sc[2:] * sc[:-2]) / denom)
    L = max(1, int(np.floor(4.0 * (len(s_day) / 100.0) ** (2.0 / 9.0))))
    acfs_d = {k: float(np.sum(sc[k:] * sc[:-k]) / denom) for k in range(1, L + 1)}
    vif_d = 1.0 + 2.0 * sum((1.0 - k / (L + 1.0)) * acfs_d[k] for k in range(1, L + 1))
    print(f"  [{donem}] Daily zero-padded (N={len(s_day)}, L={L}): r1={r1_day:+.4f}, r2={r2_day:+.4f}, NW_VIF={vif_d:.4f}")
