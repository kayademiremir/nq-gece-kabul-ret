import os
import pyarrow.parquet as pq
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

for sub in ["orneklem_ici", "acilmis_holdout"]:
    d = os.path.join(VERI_DIR, sub)
    print(f"=== {sub} ===")
    for fn in sorted(os.listdir(d)):
        p = os.path.join(d, fn)
        pf = pq.ParquetFile(p)
        print(f"  {fn}: rows={pf.metadata.num_rows}, row_groups={pf.metadata.num_row_groups}, size={os.path.getsize(p)/1e6:.1f} MB")
        print(f"    schema: {pf.schema_arrow.names}")

print("\n--- Definition files inspection ---")
for fn in ["nq_tanim_2016_2019.definition.parquet", "nq_tanim_2020.definition.parquet"]:
    p = os.path.join(VERI_DIR, "orneklem_ici", fn)
    df = pd.read_parquet(p, columns=["raw_symbol", "expiration", "activation", "maturity_year", "maturity_month", "maturity_day", "instrument_class", "security_type"])
    df = df[~df["raw_symbol"].str.contains("-", na=True)]
    df = df[df["raw_symbol"].str.startswith("NQ", na=False)]
    # Check unique (raw_symbol, maturity_year, maturity_month, expiration)
    uniq = df.groupby(["raw_symbol", "maturity_year", "maturity_month", "expiration"]).size().reset_index(name="n")
    uniq = uniq.sort_values(["expiration", "raw_symbol"])
    print(f"\n{fn} (outright NQ, unique={len(uniq)}):")
    print(uniq.to_string(index=False))

print("\n--- OHLCV symbol inspection ---")
ohlcv_files = [
    ("orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2019.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
]
for sub, fn in ohlcv_files:
    p = os.path.join(VERI_DIR, sub, fn)
    df = pd.read_parquet(p, columns=["symbol", "open", "close", "volume"])
    outright = df[~df["symbol"].str.contains("-", na=True)]
    syms = outright["symbol"].unique()
    print(f"\n{sub}/{fn}: total={len(df)}, outright={len(outright)}, idx_min={df.index.min()}, idx_max={df.index.max()}, idx_tz={df.index.tz}, idx_name={df.index.name}")
    print(f"  unique outright symbols ({len(syms)}): {sorted(syms)}")
    # Check for duplicate (index, symbol)
    dups = outright.reset_index().duplicated(subset=[df.index.name or "index", "symbol"]).sum()
    nans = outright[["open", "close", "volume"]].isna().sum().to_dict()
    nonpos = (outright["open"] <= 0).sum()
    print(f"  dups(ts,symbol)={dups}, nans={nans}, open<=0={nonpos}")

print("\n--- TBBO inspection ---")
tbbo_files = [
    ("orneklem_ici", "nq_tbbo_2016.tbbo.parquet"),
    ("orneklem_ici", "nq_tbbo_2017.tbbo.parquet"),
    ("orneklem_ici", "nq_tbbo_2018_2026.parquet"),
    ("acilmis_holdout", "nq_tbbo_2018_2026.parquet"),
]
for sub, fn in tbbo_files:
    p = os.path.join(VERI_DIR, sub, fn)
    pf = pq.ParquetFile(p)
    cols = [c for c in ["symbol", "bid_px_00", "ask_px_00", "ts_event"] if c in pf.schema_arrow.names]
    df = pd.read_parquet(p, columns=cols)
    print(f"\n{sub}/{fn}: rows={len(df)}, idx_min={df.index.min()}, idx_max={df.index.max()}, idx_tz={df.index.tz}, idx_name={df.index.name}")
    if "ts_event" in df.columns:
        diff = (df.index - df["ts_event"]).abs().max()
        print(f"  max |idx - ts_event| = {diff}")
    syms = sorted(df["symbol"].dropna().unique())
    print(f"  symbols ({len(syms)}): {syms[:15]}{'...' if len(syms)>15 else ''}")
    spr = df["ask_px_00"] - df["bid_px_00"]
    print(f"  bid/ask nan: bid={df['bid_px_00'].isna().sum()}, ask={df['ask_px_00'].isna().sum()}; spr<=0: {(spr<=0).sum()}, spr<0: {(spr<0).sum()}, spr>100: {(spr>100).sum()}")
    print(f"  spr quantiles: {spr.quantile([0, 0.01, 0.5, 0.9, 0.99, 1.0]).to_dict()}")
