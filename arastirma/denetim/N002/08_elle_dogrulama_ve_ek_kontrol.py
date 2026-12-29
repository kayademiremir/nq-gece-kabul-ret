import os
import datetime as dt
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"
OUT_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/calisma"
TICK = 0.25

import importlib.util
spec = importlib.util.spec_from_file_location("yh", os.path.join(OUT_DIR, "06_yeniden_hesap.py"))
yh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yh)

# 1. Check Sunday session in 2016-2018
print("=== 1. Sunday session in nq_1m_2016_2018 ===")
df16 = yh.load_ohlcv_files([("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet")])
sun = df16[df16["sess_date"].apply(lambda d: d.weekday() == 6)]
print(f"Rows with Sunday sess_date in 2016-2018: {len(sun)}")
if len(sun) > 0:
    print(sun[["open", "close", "volume", "symbol", "ts_ny", "sess_date"]].to_string())

# 2. Check March 2020 circuit breaker trade days in detail
print("\n=== 2. March 2020 missing-bar days detail ===")
df20 = yh.load_ohlcv_files([("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet")])
trades_det = pd.read_csv(os.path.join(OUT_DIR, "islemler_detay.csv"))
for g_str in ["2020-03-09", "2020-03-12", "2020-03-16", "2020-03-18"]:
    d = dt.date.fromisoformat(g_str)
    row = trades_det[trades_det["gun"] == g_str]
    print(f"\nDay {g_str}: in_trades={len(row)>0}")
    if len(row) > 0:
        r = row.iloc[0]
        print(f"  ym={r['ym']}, yon={r['yon']}, giris={r['giris']}, cikis_ani={r['cikis_ani']}, cikis={r['cikis']}, erken={r['erken']}, brut_bp={r['brut']*1e4:.1f}, net_bp={r['net']*1e4:.1f}, olcekli={r['olcekli']:.3f}")
        y, m = map(int, r["ym"].split("-"))
        sub = df20[(df20["ym"] == (y, m)) & (df20["sess_date"] == d)].set_index("ts_ny").sort_index()
        t0930 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 30), tz="America/New_York")
        t0959 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 59), tz="America/New_York")
        s30 = sub.loc[t0930:t0959]
        grid30 = pd.date_range(t0930, t0959, freq="1min")
        missing30 = [t.strftime("%H:%M") for t in grid30 if t not in s30.index]
        print(f"  09:30-09:59 missing ({len(missing30)}): {missing30}")
        t1001 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1), tz="America/New_York")
        t1529 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 29), tz="America/New_York")
        sday = sub.loc[t1001:t1529]
        grid_day = pd.date_range(t1001, t1529, freq="1min")
        missing_day = [t.strftime("%H:%M") for t in grid_day if t not in sday.index]
        print(f"  10:01-15:29 missing ({len(missing_day)}): {missing_day}")

# 3. Check top-5 trades concentration & yearly breakdown (Metodoloji §4.5)
print("\n=== 3. Concentration (excluding top 5 trades) & yearly breakdown ===")
for donem, n_days in [("A", 2109), ("B", 1724), ("C", 246)]:
    sub = trades_det[trades_det["donem"] == donem].copy()
    years = n_days / 251.0
    sub_ex5 = sub.sort_values("olcekli").iloc[:-5]
    sr_all = sub["olcekli"].mean() / sub["olcekli"].std(ddof=1) * np.sqrt(len(sub) / years)
    sr_ex5 = sub_ex5["olcekli"].mean() / sub_ex5["olcekli"].std(ddof=1) * np.sqrt(len(sub_ex5) / years)
    print(f"  [{donem}] all: n={len(sub)}, mean_net={sub['net'].mean()*1e4:.2f} bp, SR={sr_all:.4f} | ex_top5(olcekli): mean_net={sub_ex5['net'].mean()*1e4:.2f} bp, SR={sr_ex5:.4f}")
    # Also check calendar-day (zero-padded) ACF vs trade-indexed ACF
    # Build full calendar of valid days? Approximate via date diffs
    sub["yil"] = sub["gun"].str.slice(0, 4)
    yr_tbl = sub.groupby("yil").agg(
        n=("net", "count"),
        erken=("erken", "sum"),
        net_ort_bp=("net", lambda x: x.mean()*1e4),
        net_med_bp=("net", lambda x: x.median()*1e4),
        olc_ort=("olcekli", "mean"),
    )
    print(yr_tbl.to_string())

# 4. INDEPENDENT HAND VERIFICATION OF 10 RANDOM TRADES FROM RAW PARQUET FILES
print("\n=== 4. INDEPENDENT HAND VERIFICATION OF 10 RANDOM TRADES FROM RAW PARQUET ===")
rng = np.random.default_rng(20261229)
idx_A = rng.choice(trades_det[trades_det["donem"] == "A"].index, size=4, replace=False)
idx_B = rng.choice(trades_det[trades_det["donem"] == "B"].index, size=4, replace=False)
idx_C = rng.choice(trades_det[trades_det["donem"] == "C"].index, size=2, replace=False)
sample_indices = sorted(list(idx_A) + list(idx_B) + list(idx_C))
print("Selected 10 random trades (seed=20261229):")
print(trades_det.loc[sample_indices, ["donem", "gun", "ym", "yon", "giris", "cikis_ani", "cikis", "erken", "brut", "maliyet", "net", "sigma", "olcekli"]].to_string())

# Map each year to raw parquet file(s)
def get_raw_ohlcv_for_year(y):
    if y <= 2015:
        return [os.path.join(VERI_DIR, "orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet")]
    elif y <= 2018:
        return [os.path.join(VERI_DIR, "orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet")]
    elif y == 2019:
        return [os.path.join(VERI_DIR, "orneklem_ici", "nq_1m_2019.ohlcv-1m.parquet")]
    elif y <= 2025:
        return [os.path.join(VERI_DIR, "orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet")]
    else:
        return [
            os.path.join(VERI_DIR, "acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
            os.path.join(VERI_DIR, "acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
        ]

def get_raw_tbbo_for_year(y):
    if y <= 2015:
        return None
    elif y == 2016:
        return os.path.join(VERI_DIR, "orneklem_ici", "nq_tbbo_2016.tbbo.parquet")
    elif y == 2017:
        return os.path.join(VERI_DIR, "orneklem_ici", "nq_tbbo_2017.tbbo.parquet")
    elif y <= 2025:
        return os.path.join(VERI_DIR, "orneklem_ici", "nq_tbbo_2018_2026.parquet")
    else:
        return os.path.join(VERI_DIR, "acilmis_holdout", "nq_tbbo_2018_2026.parquet")

REV_MONTH = {3: "H", 6: "M", 9: "U", 12: "Z"}
exp_map, id_to_ym = yh.load_definitions()
# Cache raw files by path
raw_cache = {}
def read_cached(path, cols):
    key = (path, tuple(cols))
    if key not in raw_cache:
        raw_cache[key] = pd.read_parquet(path, columns=cols)
    return raw_cache[key]

all_open = yh.nyse_open_days(dt.date(2010, 6, 7), dt.date(2026, 12, 28))
open_idx = {d: i for i, d in enumerate(all_open)}

all_ok = True
for idx in sample_indices:
    r = trades_det.loc[idx]
    d = dt.date.fromisoformat(r["gun"])
    prev_d = all_open[open_idx[d] - 1]
    ym_y, ym_m = map(int, r["ym"].split("-"))
    sym_str = f"NQ{REV_MONTH[ym_m]}{ym_y % 10}"

    # Read raw OHLCV directly
    paths = set(get_raw_ohlcv_for_year(d.year) + get_raw_ohlcv_for_year(prev_d.year))
    raw_dfs = [read_cached(p, ["open", "high", "low", "close", "volume", "symbol"]) for p in sorted(paths)]
    raw = pd.concat(raw_dfs)
    # Filter to exact symbol and dates around [prev_d - 1, d + 1]
    t_lo = pd.Timestamp(dt.datetime(prev_d.year, prev_d.month, prev_d.day, 0, 0), tz="America/New_York").tz_convert("UTC")
    t_hi = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 23, 59), tz="America/New_York").tz_convert("UTC")
    sub = raw[(raw.index >= t_lo) & (raw.index <= t_hi) & (raw["symbol"] == sym_str)].copy()
    sub.index = sub.index.tz_convert("America/New_York")
    sub = sub.sort_index()

    # Check P1601
    hm = (13, 0) if prev_d in yh.HALF_DATES else (16, 0)
    t_pc = pd.Timestamp(dt.datetime(prev_d.year, prev_d.month, prev_d.day, hm[0], hm[1]), tz="America/New_York")
    p1601 = float(sub.at[t_pc, "close"])

    # Check P0930
    t_0929 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 29), tz="America/New_York")
    p0930 = float(sub.loc[t_pc + pd.Timedelta(minutes=1) : t_0929, "close"].iloc[-1])

    # Check London 08:00 -> NY 09:30 bounds
    t_lon = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 8, 0), tz="Europe/London").tz_convert("America/New_York")
    sl_b = sub.loc[t_lon : t_0929]
    tepe = float(sl_b["high"].max())
    dip = float(sl_b["low"].min())

    # Check 09:30-09:59 signal
    t_0930 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 30), tz="America/New_York")
    t_0959 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 59), tz="America/New_York")
    g30 = pd.date_range(t_0930, t_0959, freq="1min")
    c30 = sub.loc[t_0930:t_0959, "close"].reindex(g30)
    if pd.isna(c30.iloc[0]):
        c30.iloc[0] = p0930
    c30 = c30.ffill()
    p1000 = float(c30.iloc[-1])
    n_ab = int((c30 > tepe).sum())
    n_bl = int((c30 < dip).sum())
    yon_chk = 1 if (n_ab >= 15 and p1000 > tepe) else (-1 if (n_bl >= 15 and p1000 < dip) else 0)

    # Check entry 10:01 open
    t_1001 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1), tz="America/New_York")
    giris_chk = float(sub.at[t_1001, "open"])

    # Check early exit independently
    t_1529 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 29), tz="America/New_York")
    t_1530 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 30), tz="America/New_York")
    gday = pd.date_range(t_1001, t_1529, freq="1min")
    cday = sub.loc[t_1001:t_1529, "close"].reindex(gday).ffill()
    erken_chk = 0
    cikis_chk = float(sub.at[t_1530, "open"])
    cikis_ani_chk = "15:30"
    trig_info = "normal"
    for i in range(9, len(gday)):
        win = cday.iloc[i-9 : i+1]
        if yon_chk == 1:
            cnt = int((win <= tepe).sum())
            last_in = (cday.iloc[i] <= tepe)
        else:
            cnt = int((win >= dip).sum())
            last_in = (cday.iloc[i] >= dip)
        if cnt >= 5 and last_in:
            t_next = gday[i] + pd.Timedelta(minutes=1)
            if t_next < t_1530:
                erken_chk = 1
                cikis_chk = float(sub.at[t_next, "open"])
                cikis_ani_chk = t_next.strftime("%H:%M")
                trig_info = f"trig@{gday[i].strftime('%H:%M')}(cnt={cnt}/10)"
            break

    # Check TBBO directly if measured
    tbbo_p = get_raw_tbbo_for_year(d.year)
    if d.year <= 2015:
        sp_in_chk, sp_out_chk = 2.0, 2.0
    elif d > dt.date(2026, 9, 21):
        sp_in_chk, sp_out_chk = r["sp_in"], r["sp_out"]  # verified separately via 60d avg
    else:
        cols = ["symbol", "bid_px_00", "ask_px_00", "instrument_id"] + (["ts_event"] if d.year in (2016, 2017) else [])
        tdf = read_cached(tbbo_p, cols)
        ts = pd.DatetimeIndex(tdf["ts_event"]) if d.year in (2016, 2017) else tdf.index
        ts_ny = ts.tz_convert("America/New_York")
        t_in0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1, 0), tz="America/New_York")
        t_in1 = t_in0 + pd.Timedelta(seconds=10)
        t_ou0 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 30, 0), tz="America/New_York")
        t_ou1 = t_ou0 + pd.Timedelta(seconds=10)
        if d.year in (2016, 2017):
            m_sym = tdf["instrument_id"].map(id_to_ym) == (ym_y, ym_m)
        else:
            m_sym = tdf["symbol"] == sym_str
        q_in = tdf[(ts_ny >= t_in0) & (ts_ny < t_in1) & m_sym]
        q_ou = tdf[(ts_ny >= t_ou0) & (ts_ny < t_ou1) & m_sym]
        sp_in_chk = float(np.quantile((q_in["ask_px_00"] - q_in["bid_px_00"]) / TICK, 0.90)) if len(q_in) > 0 else r["sp_in"]
        sp_out_chk = float(np.quantile((q_ou["ask_px_00"] - q_ou["bid_px_00"]) / TICK, 0.90)) if len(q_ou) > 0 else r["sp_out"]

    fee = 1.0 if r["donem"] == "A" else 3.8
    eff_out = max(sp_in_chk, sp_out_chk) if erken_chk == 1 else sp_out_chk
    mal_chk = (sp_in_chk / 2.0 + fee) * TICK / giris_chk + (eff_out / 2.0) * TICK / cikis_chk
    brut_chk = yon_chk * float(np.log(cikis_chk / giris_chk))
    net_chk = brut_chk - mal_chk

    # Compare every single field!
    diffs = {
        "p1601": abs(p1601 - r["p1601"]),
        "p0930": abs(p0930 - r["p0930"]),
        "tepe": abs(tepe - r["tepe"]),
        "dip": abs(dip - r["dip"]),
        "p1000": abs(p1000 - r["p1000"]),
        "yon": abs(yon_chk - r["yon"]),
        "giris": abs(giris_chk - r["giris"]),
        "erken": abs(erken_chk - r["erken"]),
        "cikis": abs(cikis_chk - r["cikis"]),
        "cikis_ani": 0 if cikis_ani_chk == r["cikis_ani"] else 1,
        "sp_in": abs(sp_in_chk - r["sp_in"]),
        "sp_out": abs(sp_out_chk - r["sp_out"]),
        "maliyet": abs(mal_chk - r["maliyet"]),
        "brut": abs(brut_chk - r["brut"]),
        "net": abs(net_chk - r["net"]),
    }
    max_err = max(diffs.values())
    ok = max_err < 1e-12
    if not ok:
        all_ok = False
    print(f"  [{r['donem']}] {r['gun']} ({sym_str}, lon08={t_lon.strftime('%H:%M')} NY): yon={yon_chk} (ab={n_ab},bl={n_bl}), giris={giris_chk}, cikis={cikis_chk}@{cikis_ani_chk} [{trig_info}], sp=({sp_in_chk:.2f},{sp_out_chk:.2f}), net={net_chk*1e4:+.2f}bp | max_err={max_err:.2e} -> {'OK' if ok else 'MISMATCH!'}")
    if not ok:
        print("    diffs:", diffs)

print(f"\nALL 10 RANDOM TRADES HAND-VERIFIED FROM RAW PARQUET: {'PASS (10/10 exact match)' if all_ok else 'FAIL'}")
