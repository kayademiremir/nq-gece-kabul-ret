import os
import datetime as dt
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

# Load definitions
def load_definitions():
    dfs = []
    for fn in ["nq_tanim_2016_2019.definition.parquet", "nq_tanim_2020.definition.parquet"]:
        p = os.path.join(VERI_DIR, "orneklem_ici", fn)
        d = pd.read_parquet(p, columns=["raw_symbol", "expiration", "maturity_year", "maturity_month", "instrument_id"])
        d = d[~d["raw_symbol"].str.contains("-", na=True)]
        d = d[d["raw_symbol"].str.startswith("NQ", na=False)]
        dfs.append(d)
    all_def = pd.concat(dfs, ignore_index=True)
    # unique by (raw_symbol, maturity_year, maturity_month)
    exps = all_def.groupby(["raw_symbol", "maturity_year", "maturity_month"])["expiration"].agg(["min", "max", "nunique"]).reset_index()
    print("Definition expiration consistency (nunique > 1):", (exps["nunique"] > 1).sum())
    return all_def, exps

all_def, exps = load_definitions()

def third_friday_0930_ny(year, month):
    # Find 3rd Friday of (year, month)
    first = dt.date(year, month, 1)
    # weekday(): Monday=0 ... Friday=4
    offset = (4 - first.weekday()) % 7
    third_fri = first + dt.timedelta(days=offset + 14)
    ts = pd.Timestamp(dt.datetime(third_fri.year, third_fri.month, third_fri.day, 9, 30), tz="America/New_York")
    return ts.tz_convert("UTC")

MONTH_MAP = {"H": 3, "M": 6, "U": 9, "Z": 12}

# Build full contract expiration table: (maturity_year, maturity_month) -> expiration_utc
exp_map = {}
for _, r in exps.iterrows():
    exp_map[(int(r["maturity_year"]), int(r["maturity_month"]))] = pd.Timestamp(r["min"])

# Add 2010-2015 and NQU7 (2027, 9)
for y in range(2010, 2016):
    for m in [3, 6, 9, 12]:
        exp_map[(y, m)] = third_friday_0930_ny(y, m)
exp_map[(2027, 9)] = third_friday_0930_ny(2027, 9)

# Verify against actual last bar timestamp in 2010-2015 OHLCV
print("\n=== Verifying 2010-2015 contract last bars vs 3rd Friday 09:30 NY ===")
df10 = pd.read_parquet(os.path.join(VERI_DIR, "orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet"), columns=["symbol", "volume"])
df10 = df10[~df10["symbol"].str.contains("-", na=True)]
for sym, grp in df10.groupby("symbol"):
    m_code = sym[2]
    y_dig = int(sym[3])
    m = MONTH_MAP[m_code]
    y = 2010 + y_dig
    last_ts = grp.index.max().tz_convert("America/New_York")
    exp_ny = exp_map[(y, m)].tz_convert("America/New_York")
    if y <= 2015:
        print(f"  {sym} ({y}-{m:02d}): last_bar={last_ts}, exp={exp_ny}, diff_min={(last_ts - exp_ny).total_seconds()/60:.1f}")

# Check TBBO 10:01:00-10:01:10 and 15:30:00-15:30:10 for any negative/zero spreads or anomalies
print("\n=== Checking TBBO anomalies inside 10:01:00-10:01:10 and 15:30:00-15:30:10 ===")
for sub, fn in [
    ("orneklem_ici", "nq_tbbo_2016.tbbo.parquet"),
    ("orneklem_ici", "nq_tbbo_2017.tbbo.parquet"),
    ("orneklem_ici", "nq_tbbo_2018_2026.parquet"),
    ("acilmis_holdout", "nq_tbbo_2018_2026.parquet"),
]:
    p = os.path.join(VERI_DIR, sub, fn)
    cols = ["symbol", "bid_px_00", "ask_px_00", "instrument_id"]
    if "2016" in fn or "2017" in fn:
        cols.append("ts_event")
    df = pd.read_parquet(p, columns=cols)
    ts = df["ts_event"] if "ts_event" in df.columns else df.index
    ts_ny = pd.DatetimeIndex(ts).tz_convert("America/New_York")
    sec_of_day = ts_ny.hour * 3600 + ts_ny.minute * 60 + ts_ny.second + ts_ny.nanosecond / 1e9
    m_in = (sec_of_day >= 10*3600 + 60) & (sec_of_day < 10*3600 + 70)
    m_out = (sec_of_day >= 15*3600 + 30*60) & (sec_of_day < 15*3600 + 30*60 + 10)
    sub_df = df[m_in | m_out]
    spr = sub_df["ask_px_00"] - sub_df["bid_px_00"]
    print(f"  {sub}/{fn}: rows_in_windows={len(sub_df)}, spr<=0={(spr<=0).sum()}, spr_min={spr.min()}, spr_max={spr.max()}")
    # Check exact boundary t == 10:01:10.000000 or t == 15:30:10.000000
    m_eq = (sec_of_day == 10*3600 + 70) | (sec_of_day == 15*3600 + 30*60 + 10)
    print(f"    exact boundary 10s hits: {m_eq.sum()}")
    # Check non-multiple of 0.25
    rem = np.abs((spr / 0.25) - np.round(spr / 0.25))
    print(f"    non-tick-multiple spreads: {(rem > 1e-6).sum()}")
