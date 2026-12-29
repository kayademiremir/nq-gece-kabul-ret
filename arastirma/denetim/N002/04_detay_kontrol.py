import os
import datetime as dt
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

# Check timestamps around 10:01:00-10:01:15 in 2018_2026 TBBO
p18 = os.path.join(VERI_DIR, "orneklem_ici", "nq_tbbo_2018_2026.parquet")
df18 = pd.read_parquet(p18, columns=["symbol", "bid_px_00", "ask_px_00"])
ts_ny = df18.index.tz_convert("America/New_York")
mask_sample = (ts_ny.date == dt.date(2024, 5, 1)) & (ts_ny.hour == 10) & (ts_ny.minute == 1) & (ts_ny.second <= 12)
s = df18[mask_sample].copy()
s["ts_ny"] = ts_ny[mask_sample]
print("=== Sample 2024-05-01 10:01:00-10:01:12 TBBO (first 40 rows) ===")
print(s.head(40).to_string())

# Check millisecond distribution across entire 2018_2025 TBBO
ms = ts_ny.microsecond
print("\n=== Microsecond == 0 fraction in 2018_2025 TBBO ===", (ms == 0).mean())
# Check per year
for yr in range(2018, 2026):
    m = ts_ny.year == yr
    print(f"  {yr}: n={m.sum()}, us==0 frac={(ms[m]==0).mean():.3f}")

# Check how often p90 differs between [0, 10) and [0, 10]
sec_exact = ts_ny.hour * 3600 + ts_ny.minute * 60 + ts_ny.second + ts_ny.microsecond / 1e6 + ts_ny.nanosecond / 1e9
for label, start_s in [("10:01", 10*3600 + 60), ("15:30", 15*3600 + 30*60)]:
    m_open = (sec_exact >= start_s) & (sec_exact < start_s + 10)
    m_closed = (sec_exact >= start_s) & (sec_exact <= start_s + 10)
    d_open = pd.DataFrame({"date": ts_ny[m_open].date, "sym": df18["symbol"].values[m_open], "spr": (df18["ask_px_00"].values[m_open] - df18["bid_px_00"].values[m_open]) / 0.25})
    d_closed = pd.DataFrame({"date": ts_ny[m_closed].date, "sym": df18["symbol"].values[m_closed], "spr": (df18["ask_px_00"].values[m_closed] - df18["bid_px_00"].values[m_closed]) / 0.25})
    q_open = d_open.groupby(["date", "sym"])["spr"].quantile(0.9)
    q_closed = d_closed.groupby(["date", "sym"])["spr"].quantile(0.9)
    both = pd.concat([q_open.rename("open"), q_closed.rename("closed")], axis=1).dropna()
    diff = (both["open"] - both["closed"]).abs()
    print(f"\nWindow {label}: days_syms={len(both)}, diff>1e-9: {(diff>1e-9).sum()}, max_diff={diff.max():.4f}, mean_abs_diff={diff.mean():.6f}")
