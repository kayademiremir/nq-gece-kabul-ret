import os
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

# 1. Check 2016 and 2017 TBBO instrument_id vs definition
tanim16 = pd.read_parquet(
    os.path.join(VERI_DIR, "orneklem_ici", "nq_tanim_2016_2019.definition.parquet"),
    columns=["instrument_id", "raw_symbol", "expiration", "maturity_year", "maturity_month"]
)
tanim16 = tanim16[~tanim16["raw_symbol"].str.contains("-", na=True)].drop_duplicates(subset=["instrument_id", "raw_symbol"])
id_to_sym16 = dict(zip(tanim16["instrument_id"], tanim16["raw_symbol"]))

for yr in [2016, 2017]:
    p = os.path.join(VERI_DIR, "orneklem_ici", f"nq_tbbo_{yr}.tbbo.parquet")
    df = pd.read_parquet(p, columns=["instrument_id", "symbol", "bid_px_00", "ask_px_00", "ts_event"])
    df["mapped_sym"] = df["instrument_id"].map(id_to_sym16)
    print(f"=== TBBO {yr} ===")
    print("  unique (symbol, instrument_id, mapped_sym):")
    print(df.groupby(["symbol", "instrument_id", "mapped_sym"], dropna=False).size())
    # Check time of day in NY
    ts_ny = df["ts_event"].dt.tz_convert("America/New_York")
    print("  NY hour:min value counts top 15:")
    print(ts_ny.dt.strftime("%H:%M").value_counts().head(15))

# 2. Check negative spreads in 2018_2026 TBBO
p18 = os.path.join(VERI_DIR, "orneklem_ici", "nq_tbbo_2018_2026.parquet")
df18 = pd.read_parquet(p18, columns=["symbol", "bid_px_00", "ask_px_00", "instrument_id"])
spr18 = df18["ask_px_00"] - df18["bid_px_00"]
bad = df18[spr18 <= 0].copy()
bad["spr"] = spr18[spr18 <= 0]
bad["ts_ny"] = bad.index.tz_convert("America/New_York")
print("\n=== Negative/zero spreads in 2018_2025 TBBO ===")
print(bad.to_string())

# Check NY time windows in 2018_2025 and 2026 TBBO
ts_ny18 = df18.index.tz_convert("America/New_York")
print("\n=== 2018_2025 TBBO NY HH:MM distribution ===")
print(ts_ny18.dt.strftime("%H:%M").value_counts().sort_index())

p26 = os.path.join(VERI_DIR, "acilmis_holdout", "nq_tbbo_2018_2026.parquet")
df26 = pd.read_parquet(p26, columns=["symbol", "bid_px_00", "ask_px_00", "instrument_id"])
ts_ny26 = df26.index.tz_convert("America/New_York")
print("\n=== 2026 TBBO NY HH:MM distribution ===")
print(ts_ny26.dt.strftime("%H:%M").value_counts().sort_index())
