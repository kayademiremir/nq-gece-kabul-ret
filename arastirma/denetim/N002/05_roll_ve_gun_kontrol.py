import os
import datetime as dt
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"

CLOSED_DATES = set(dt.date.fromisoformat(s) for s in """
2010-07-05, 2010-09-06, 2010-11-25, 2010-12-24, 2011-01-17, 2011-02-21, 2011-04-22, 2011-05-30, 2011-07-04, 2011-09-05, 2011-11-24, 2011-12-26, 2012-01-02, 2012-01-16, 2012-02-20, 2012-04-06, 2012-05-28, 2012-07-04, 2012-09-03, 2012-10-29, 2012-10-30, 2012-11-22, 2012-12-25, 2013-01-01, 2013-01-21, 2013-02-18, 2013-03-29, 2013-05-27, 2013-07-04, 2013-09-02, 2013-11-28, 2013-12-25, 2014-01-01, 2014-01-20, 2014-02-17, 2014-04-18, 2014-05-26, 2014-07-04, 2014-09-01, 2014-11-27, 2014-12-25, 2015-01-01, 2015-01-19, 2015-02-16, 2015-04-03, 2015-05-25, 2015-07-03, 2015-09-07, 2015-11-26, 2015-12-25, 2016-01-01, 2016-01-18, 2016-02-15, 2016-03-25, 2016-05-30, 2016-07-04, 2016-09-05, 2016-11-24, 2016-12-26, 2017-01-02, 2017-01-16, 2017-02-20, 2017-04-14, 2017-05-29, 2017-07-04, 2017-09-04, 2017-11-23, 2017-12-25, 2018-01-01, 2018-01-15, 2018-02-19, 2018-03-30, 2018-05-28, 2018-07-04, 2018-09-03, 2018-11-22, 2018-12-05, 2018-12-25, 2019-01-01, 2019-01-21, 2019-02-18, 2019-04-19, 2019-05-27, 2019-07-04, 2019-09-02, 2019-11-28, 2019-12-25, 2020-01-01, 2020-01-20, 2020-02-17, 2020-04-10, 2020-05-25, 2020-07-03, 2020-09-07, 2020-11-26, 2020-12-25, 2021-01-01, 2021-01-18, 2021-02-15, 2021-04-02, 2021-05-31, 2021-07-05, 2021-09-06, 2021-11-25, 2021-12-24, 2022-01-17, 2022-02-21, 2022-04-15, 2022-05-30, 2022-06-20, 2022-07-04, 2022-09-05, 2022-11-24, 2022-12-26, 2023-01-02, 2023-01-16, 2023-02-20, 2023-04-07, 2023-05-29, 2023-06-19, 2023-07-04, 2023-09-04, 2023-11-23, 2023-12-25, 2024-01-01, 2024-01-15, 2024-02-19, 2024-03-29, 2024-05-27, 2024-06-19, 2024-07-04, 2024-09-02, 2024-11-28, 2024-12-25, 2025-01-01, 2025-01-09, 2025-01-20, 2025-02-17, 2025-04-18, 2025-05-26, 2025-06-19, 2025-07-04, 2025-09-01, 2025-11-27, 2025-12-25, 2026-01-01, 2026-01-19, 2026-02-16, 2026-04-03, 2026-05-25, 2026-06-19, 2026-07-03, 2026-09-07, 2026-11-26, 2026-12-25
""".replace("\n", "").split(", "))

HALF_DATES = set(dt.date.fromisoformat(s) for s in """
2010-11-26, 2011-11-25, 2012-07-03, 2012-11-23, 2012-12-24, 2013-07-03, 2013-11-29, 2013-12-24, 2014-07-03, 2014-11-28, 2014-12-24, 2015-11-27, 2015-12-24, 2016-11-25, 2017-07-03, 2017-11-24, 2018-07-03, 2018-11-23, 2018-12-24, 2019-07-03, 2019-11-29, 2019-12-24, 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25, 2023-07-03, 2023-11-24, 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27, 2026-12-24
""".replace("\n", "").split(", "))

MONTH_MAP = {"H": 3, "M": 6, "U": 9, "Z": 12}

def third_friday_0930_ny(year, month):
    first = dt.date(year, month, 1)
    offset = (4 - first.weekday()) % 7
    third_fri = first + dt.timedelta(days=offset + 14)
    return pd.Timestamp(dt.datetime(third_fri.year, third_fri.month, third_fri.day, 9, 30), tz="America/New_York").tz_convert("UTC")

def load_exp_map():
    dfs = []
    for fn in ["nq_tanim_2016_2019.definition.parquet", "nq_tanim_2020.definition.parquet"]:
        d = pd.read_parquet(os.path.join(VERI_DIR, "orneklem_ici", fn), columns=["raw_symbol", "expiration", "maturity_year", "maturity_month"])
        d = d[~d["raw_symbol"].str.contains("-", na=True)]
        d = d[d["raw_symbol"].str.startswith("NQ", na=False)]
        dfs.append(d)
    all_def = pd.concat(dfs, ignore_index=True)
    exps = all_def.groupby(["maturity_year", "maturity_month"])["expiration"].min()
    exp_map = {(int(y), int(m)): pd.Timestamp(v) for (y, m), v in exps.items()}
    for y in range(2010, 2016):
        for m in [3, 6, 9, 12]:
            exp_map[(y, m)] = third_friday_0930_ny(y, m)
    exp_map[(2027, 9)] = third_friday_0930_ny(2027, 9)
    return exp_map

exp_map = load_exp_map()

def resolve_contract_key(sym, ts_year, ts_month):
    # sym like NQH6 -> month=3, digit=6
    m = MONTH_MAP[sym[2]]
    d = int(sym[3])
    # Candidates in [ts_year - 1, ts_year + 9] matching last digit d
    cands = [y for y in range(ts_year - 1, ts_year + 10) if y % 10 == d]
    # Pick earliest year where (y, m) >= (ts_year, ts_month)
    for y in sorted(cands):
        if (y, m) >= (ts_year, ts_month):
            return (y, m)
    raise ValueError(f"Cannot resolve {sym} at {ts_year}-{ts_month}")

def load_ohlcv_group(files):
    dfs = []
    for sub, fn in files:
        df = pd.read_parquet(os.path.join(VERI_DIR, sub, fn), columns=["open", "high", "low", "close", "volume", "symbol"])
        df = df[~df["symbol"].str.contains("-", na=True)].copy()
        # Resolve (year, month) contract key vectorized
        ts_ny = df.index.tz_convert("America/New_York")
        df["ts_ny"] = ts_ny
        # Session date: if hour >= 18 -> next calendar day, else same day
        sess_date = (ts_ny + pd.Timedelta(hours=6)).date
        df["sess_date"] = sess_date
        # Resolve contract_ym
        years = ts_ny.year.values
        months = ts_ny.month.values
        syms = df["symbol"].values
        # Fast unique resolution per (sym, year, month)
        pairs = pd.DataFrame({"sym": syms, "y": years, "m": months}).drop_duplicates()
        key_map = {}
        for r in pairs.itertuples(index=False):
            key_map[(r.sym, r.y, r.m)] = resolve_contract_key(r.sym, r.y, r.m)
        df["ym"] = [key_map[(s, y, m)] for s, y, m in zip(syms, years, months)]
        dfs.append(df)
    res = pd.concat(dfs).sort_index()
    # Check duplicate (ts_event, ym) across file boundaries
    dups = res.reset_index().duplicated(subset=["ts_event", "ym"]).sum()
    print(f"Loaded {len(res)} rows, boundary dups={dups}")
    return res

# Load all OHLCV
print("=== Loading A (2010-2018) ===")
df_A = load_ohlcv_group([
    ("orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet"),
])
print("=== Loading B+C (2019-2026) ===")
df_BC = load_ohlcv_group([
    ("orneklem_ici", "nq_1m_2019.ohlcv-1m.parquet"),
    ("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
    ("acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
])

def check_rolls(df, label):
    # Check weekdays of sess_date
    sess_wd = pd.Series(df["sess_date"].unique()).apply(lambda d: d.weekday()).value_counts().sort_index()
    print(f"\n[{label}] sess_date weekdays (0=Mon..6=Sun): {sess_wd.to_dict()}")
    # Compute volume per (sess_date, ym)
    vol = df.groupby(["sess_date", "ym"])["volume"].sum().unstack(fill_value=0).sort_index()
    sessions = list(vol.index)
    # Expiration date (NY) for each ym
    exp_date_map = {ym: exp_map[ym].tz_convert("America/New_York").date() for ym in vol.columns}
    
    # Run roll rule:
    # For each session s:
    # If first session (no prev session): active = argmax volume of first session (or first non-expiring)
    # Else:
    #   prev_vols = vol.loc[prev_s]
    #   If s >= exp_date_map[active]: (vade seansı -> daha geç vadelerin en hacimlisine geçilir)
    #   Else: if any later ym has prev_vols[ym] > prev_vols[active]: move to highest-volume later ym
    active = None
    rolls = []
    forced_exp_rolls = []
    holiday_rolls = []
    active_by_sess = {}
    for i, s in enumerate(sessions):
        if i == 0:
            # First session: no previous session; choose highest volume contract not expiring on s
            v0 = vol.loc[s]
            cands = [ym for ym in v0.index if exp_date_map[ym] > s]
            active = max(cands, key=lambda ym: v0[ym])
            active_by_sess[s] = active
            continue
        prev_s = sessions[i - 1]
        pv = vol.loc[prev_s]
        if s >= exp_date_map[active]:
            later = [ym for ym in pv.index if ym > active and exp_date_map[ym] > s]
            new_active = max(later, key=lambda ym: pv[ym])
            forced_exp_rolls.append((s, active, new_active, pv[active], pv[new_active]))
            active = new_active
        else:
            later = [ym for ym in pv.index if ym > active]
            if later:
                best_later = max(later, key=lambda ym: pv[ym])
                if pv[best_later] > pv[active]:
                    rolls.append((s, active, best_later, int(pv[active]), int(pv[best_later]), (exp_date_map[active] - s).days))
                    if prev_s in CLOSED_DATES or s in CLOSED_DATES:
                        holiday_rolls.append((s, prev_s, active, best_later))
                    active = best_later
        active_by_sess[s] = active
    print(f"[{label}] Total rolls={len(rolls)}, forced_on_exp={len(forced_exp_rolls)}, holiday_adjacent_rolls={len(holiday_rolls)}")
    if forced_exp_rolls:
        print("  Forced on expiration:", forced_exp_rolls)
    if holiday_rolls:
        print("  Holiday adjacent rolls:", holiday_rolls)
    # Show first 5 and last 5 rolls
    print("  First 5 rolls:", rolls[:5])
    print("  Last 5 rolls:", rolls[-5:])
    # Check if skipping CLOSED_DATES sessions changes ANY roll date!
    nyse_sessions = [s for s in sessions if s.weekday() < 5 and s not in CLOSED_DATES]
    active2 = None
    active_by_nyse = {}
    for i, s in enumerate(nyse_sessions):
        if i == 0:
            v0 = vol.loc[s]
            cands = [ym for ym in v0.index if exp_date_map[ym] > s]
            active2 = max(cands, key=lambda ym: v0[ym])
            active_by_nyse[s] = active2
            continue
        prev_s = nyse_sessions[i - 1]
        pv = vol.loc[prev_s]
        if s >= exp_date_map[active2]:
            later = [ym for ym in pv.index if ym > active2 and exp_date_map[ym] > s]
            active2 = max(later, key=lambda ym: pv[ym])
        else:
            later = [ym for ym in pv.index if ym > active2]
            if later:
                best_later = max(later, key=lambda ym: pv[ym])
                if pv[best_later] > pv[active2]:
                    active2 = best_later
        active_by_nyse[s] = active2
    diffs = [(s, active_by_sess[s], active_by_nyse[s]) for s in nyse_sessions if active_by_sess[s] != active_by_nyse[s]]
    print(f"[{label}] Diff between all-CME-sessions roll vs NYSE-only-sessions roll: {len(diffs)} days", diffs[:10])
    return active_by_sess

check_rolls(df_A, "A")
check_rolls(df_BC, "B+C")
