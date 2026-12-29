import os
import datetime as dt
import pandas as pd
import numpy as np

VERI_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/girdi/veri"
OUT_DIR = "/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N002/calisma"
TICK = 0.25

CLOSED_DATES = set(dt.date.fromisoformat(s) for s in """
2010-07-05, 2010-09-06, 2010-11-25, 2010-12-24, 2011-01-17, 2011-02-21, 2011-04-22, 2011-05-30, 2011-07-04, 2011-09-05, 2011-11-24, 2011-12-26, 2012-01-02, 2012-01-16, 2012-02-20, 2012-04-06, 2012-05-28, 2012-07-04, 2012-09-03, 2012-10-29, 2012-10-30, 2012-11-22, 2012-12-25, 2013-01-01, 2013-01-21, 2013-02-18, 2013-03-29, 2013-05-27, 2013-07-04, 2013-09-02, 2013-11-28, 2013-12-25, 2014-01-01, 2014-01-20, 2014-02-17, 2014-04-18, 2014-05-26, 2014-07-04, 2014-09-01, 2014-11-27, 2014-12-25, 2015-01-01, 2015-01-19, 2015-02-16, 2015-04-03, 2015-05-25, 2015-07-03, 2015-09-07, 2015-11-26, 2015-12-25, 2016-01-01, 2016-01-18, 2016-02-15, 2016-03-25, 2016-05-30, 2016-07-04, 2016-09-05, 2016-11-24, 2016-12-26, 2017-01-02, 2017-01-16, 2017-02-20, 2017-04-14, 2017-05-29, 2017-07-04, 2017-09-04, 2017-11-23, 2017-12-25, 2018-01-01, 2018-01-15, 2018-02-19, 2018-03-30, 2018-05-28, 2018-07-04, 2018-09-03, 2018-11-22, 2018-12-05, 2018-12-25, 2019-01-01, 2019-01-21, 2019-02-18, 2019-04-19, 2019-05-27, 2019-07-04, 2019-09-02, 2019-11-28, 2019-12-25, 2020-01-01, 2020-01-20, 2020-02-17, 2020-04-10, 2020-05-25, 2020-07-03, 2020-09-07, 2020-11-26, 2020-12-25, 2021-01-01, 2021-01-18, 2021-02-15, 2021-04-02, 2021-05-31, 2021-07-05, 2021-09-06, 2021-11-25, 2021-12-24, 2022-01-17, 2022-02-21, 2022-04-15, 2022-05-30, 2022-06-20, 2022-07-04, 2022-09-05, 2022-11-24, 2022-12-26, 2023-01-02, 2023-01-16, 2023-02-20, 2023-04-07, 2023-05-29, 2023-06-19, 2023-07-04, 2023-09-04, 2023-11-23, 2023-12-25, 2024-01-01, 2024-01-15, 2024-02-19, 2024-03-29, 2024-05-27, 2024-06-19, 2024-07-04, 2024-09-02, 2024-11-28, 2024-12-25, 2025-01-01, 2025-01-09, 2025-01-20, 2025-02-17, 2025-04-18, 2025-05-26, 2025-06-19, 2025-07-04, 2025-09-01, 2025-11-27, 2025-12-25, 2026-01-01, 2026-01-19, 2026-02-16, 2026-04-03, 2026-05-25, 2026-06-19, 2026-07-03, 2026-09-07, 2026-11-26, 2026-12-25
""".replace("\n", "").split(", "))

HALF_DATES = set(dt.date.fromisoformat(s) for s in """
2010-11-26, 2011-11-25, 2012-07-03, 2012-11-23, 2012-12-24, 2013-07-03, 2013-11-29, 2013-12-24, 2014-07-03, 2014-11-28, 2014-12-24, 2015-11-27, 2015-12-24, 2016-11-25, 2017-07-03, 2017-11-24, 2018-07-03, 2018-11-23, 2018-12-24, 2019-07-03, 2019-11-29, 2019-12-24, 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25, 2023-07-03, 2023-11-24, 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27, 2026-12-24
""".replace("\n", "").split(", "))

MONTH_MAP = {"H": 3, "M": 6, "U": 9, "Z": 12}

def nyse_open_days(start_date, end_date):
    days = []
    cur = start_date
    while cur <= end_date:
        if cur.weekday() < 5 and cur not in CLOSED_DATES:
            days.append(cur)
        cur += dt.timedelta(days=1)
    return days

def third_friday_0930_ny(year, month):
    first = dt.date(year, month, 1)
    offset = (4 - first.weekday()) % 7
    third_fri = first + dt.timedelta(days=offset + 14)
    return pd.Timestamp(dt.datetime(third_fri.year, third_fri.month, third_fri.day, 9, 30), tz="America/New_York").tz_convert("UTC")

def load_definitions():
    dfs = []
    for fn in ["nq_tanim_2016_2019.definition.parquet", "nq_tanim_2020.definition.parquet"]:
        d = pd.read_parquet(os.path.join(VERI_DIR, "orneklem_ici", fn),
                            columns=["raw_symbol", "expiration", "maturity_year", "maturity_month", "instrument_id"])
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

    # Also build instrument_id -> (maturity_year, maturity_month) for 2016-2017 TBBO
    t16 = pd.read_parquet(os.path.join(VERI_DIR, "orneklem_ici", "nq_tanim_2016_2019.definition.parquet"),
                          columns=["instrument_id", "raw_symbol", "maturity_year", "maturity_month"])
    t16 = t16[~t16["raw_symbol"].str.contains("-", na=True)]
    t16 = t16[t16["raw_symbol"].str.startswith("NQ", na=False)]
    t16_u = t16.drop_duplicates(subset=["instrument_id"])
    id_to_ym_1617 = {int(r.instrument_id): (int(r.maturity_year), int(r.maturity_month)) for r in t16_u.itertuples(index=False)}
    return exp_map, id_to_ym_1617

def resolve_contract_key(sym, ts_year, ts_month):
    m = MONTH_MAP[sym[2]]
    d = int(sym[3])
    cands = [y for y in range(ts_year - 1, ts_year + 10) if y % 10 == d]
    for y in sorted(cands):
        if (y, m) >= (ts_year, ts_month):
            return (y, m)
    raise ValueError(f"Cannot resolve {sym} at {ts_year}-{ts_month}")

def load_ohlcv_files(files):
    dfs = []
    for sub, fn in files:
        df = pd.read_parquet(os.path.join(VERI_DIR, sub, fn),
                             columns=["open", "high", "low", "close", "volume", "symbol"])
        df = df[~df["symbol"].str.contains("-", na=True)].copy()
        ts_ny = df.index.tz_convert("America/New_York")
        df["ts_ny"] = ts_ny
        df["sess_date"] = (ts_ny + pd.Timedelta(hours=6)).date
        years = ts_ny.year.values
        months = ts_ny.month.values
        syms = df["symbol"].values
        pairs = pd.DataFrame({"sym": syms, "y": years, "m": months}).drop_duplicates()
        key_map = {(r.sym, r.y, r.m): resolve_contract_key(r.sym, r.y, r.m) for r in pairs.itertuples(index=False)}
        df["ym"] = [key_map[(s, y, m)] for s, y, m in zip(syms, years, months)]
        dfs.append(df)
    res = pd.concat(dfs).sort_index()
    return res

def build_tbbo_spreads(id_to_ym_1617):
    """
    Returns dict: (date, ym, window) -> p90_spread_ticks
    where window in {'in', 'out'} for [10:01:00, 10:01:10) and [15:30:00, 15:30:10) NY.
    Also tracks any day/window with quotes of another contract.
    """
    spread_map = {}
    day_syms_seen = {}  # (date, window) -> set of yms

    tbbo_specs = [
        ("orneklem_ici", "nq_tbbo_2016.tbbo.parquet", True),
        ("orneklem_ici", "nq_tbbo_2017.tbbo.parquet", True),
        ("orneklem_ici", "nq_tbbo_2018_2026.parquet", False),
        ("acilmis_holdout", "nq_tbbo_2018_2026.parquet", False),
    ]
    for sub, fn, use_inst_id in tbbo_specs:
        p = os.path.join(VERI_DIR, sub, fn)
        cols = ["symbol", "bid_px_00", "ask_px_00", "instrument_id"]
        if use_inst_id:
            cols.append("ts_event")
        df = pd.read_parquet(p, columns=cols)
        ts = pd.DatetimeIndex(df["ts_event"]) if use_inst_id else df.index
        ts_ny = ts.tz_convert("America/New_York")
        sec = ts_ny.hour * 3600 + ts_ny.minute * 60 + ts_ny.second + ts_ny.microsecond / 1e6 + ts_ny.nanosecond / 1e9
        m_in = (sec >= 10*3600 + 60) & (sec < 10*3600 + 70)
        m_out = (sec >= 15*3600 + 30*60) & (sec < 15*3600 + 30*60 + 10)
        for win_name, mask in [("in", m_in), ("out", m_out)]:
            sub_df = df[mask].copy()
            if len(sub_df) == 0:
                continue
            sub_ts = ts_ny[mask]
            sub_df["date"] = sub_ts.date
            if use_inst_id:
                sub_df["ym"] = sub_df["instrument_id"].map(id_to_ym_1617)
            else:
                years = sub_ts.year.values
                months = sub_ts.month.values
                syms = sub_df["symbol"].values
                pairs = pd.DataFrame({"sym": syms, "y": years, "m": months}).drop_duplicates()
                km = {(r.sym, r.y, r.m): resolve_contract_key(r.sym, r.y, r.m) for r in pairs.itertuples(index=False)}
                sub_df["ym"] = [km[(s, y, m)] for s, y, m in zip(syms, years, months)]
            sub_df["spr_ticks"] = (sub_df["ask_px_00"] - sub_df["bid_px_00"]) / TICK
            for (d, ym), grp in sub_df.groupby(["date", "ym"]):
                day_syms_seen.setdefault((d, win_name), set()).add(ym)
                # Use standard linear quantile (default in numpy/pandas)
                spread_map[(d, ym, win_name)] = float(np.quantile(grp["spr_ticks"].values, 0.90))
    return spread_map, day_syms_seen

def compute_active_contracts(df, exp_map):
    vol = df.groupby(["sess_date", "ym"])["volume"].sum().unstack(fill_value=0).sort_index()
    sessions = list(vol.index)
    exp_date_map = {ym: exp_map[ym].tz_convert("America/New_York").date() for ym in vol.columns}
    active = None
    active_by_sess = {}
    for i, s in enumerate(sessions):
        if i == 0:
            v0 = vol.loc[s]
            cands = [ym for ym in v0.index if exp_date_map[ym] > s]
            active = max(cands, key=lambda ym: v0[ym])
            active_by_sess[s] = active
            continue
        prev_s = sessions[i - 1]
        pv = vol.loc[prev_s]
        if s >= exp_date_map[active]:
            later = [ym for ym in pv.index if ym > active and exp_date_map[ym] > s]
            active = max(later, key=lambda ym: pv[ym])
        else:
            later = [ym for ym in pv.index if ym > active]
            if later:
                best_later = max(later, key=lambda ym: pv[ym])
                if pv[best_later] > pv[active]:
                    active = best_later
        active_by_sess[s] = active
    return active_by_sess

def run_block(df_ohlcv, exp_map, spread_map, day_syms_seen, start_date, end_date, block_name, fee_fn):
    """
    Runs full sequential logic on a contiguous block (e.g. A alone, or B+C together).
    Returns (daily_df, trades_df, diagnostics).
    """
    active_by_sess = compute_active_contracts(df_ohlcv, exp_map)

    # Pre-index OHLCV by ym for fast slicing
    by_ym = {}
    for ym, grp in df_ohlcv.groupby("ym", sort=False):
        g = grp.set_index("ts_ny")[["open", "high", "low", "close", "volume", "sess_date"]].sort_index()
        by_ym[ym] = g

    all_open_days = nyse_open_days(start_date, end_date)
    # Track rolling histories (only valid full days)
    hist_abs_gece = []
    hist_abs_r30 = []
    hist_r_day_sq = []

    # Spread measurement histories (measured days)
    hist_sp_in = []   # list of (date, value)
    hist_sp_out = []  # list of (date, value)

    daily_records = []
    trade_records = []
    diag = {
        "skipped_no_prev": [],
        "skipped_no_active": [],
        "skipped_missing_price": [],
        "fallback_p1601": [],
        "fallback_p0930": [],
        "fallback_entry": [],
        "fallback_exit": [],
        "missing_30m_bars_days": 0,
        "early_exit_1529_trigger": [],
        "early_exit_missing_next_bar": [],
        "tbbo_missing_or_wrong_sym_in": [],
        "tbbo_missing_or_wrong_sym_out": [],
        "tbbo_post_sep21_used": [],
        "borderline_gece_ratio": [],
        "borderline_uzaklik": [],
        "borderline_early_cnt": [],
    }

    for idx_d, d in enumerate(all_open_days):
        is_half = d in HALF_DATES
        # Always check TBBO measurement for spread history on open days (2016+)?
        # Wait: let's track whether half-days should be included in spread history too.
        # On half-days there is 10:01 quote, no 15:30 quote (NYSE closes 13:00, CME might still trade at 15:30!).
        # Let's check active contract for day d
        ym = active_by_sess.get(d, None)

        # Measure spreads for day d if year >= 2016 and d <= 2026-09-21 and ym is known
        # Note: record ONLY on full days or all NYSE days? Let's inspect both!
        # First let's record spread availability on full days vs half days.
        sp_in_meas = None
        sp_out_meas = None
        if ym is not None and d.year >= 2016 and d <= dt.date(2026, 9, 21):
            sp_in_meas = spread_map.get((d, ym, "in"), None)
            sp_out_meas = spread_map.get((d, ym, "out"), None)

        if is_half:
            # No trading on half day; still counts as prev_nyse.
            # Does a half day contribute to 60-day measured spread? Usually half day is skipped from trading/full days,
            # let's track if half-days have 10:01/15:30 quotes separately in diagnostics, and check sensitivity!
            if sp_in_meas is not None:
                hist_sp_in.append((d, sp_in_meas, True))
            if sp_out_meas is not None:
                hist_sp_out.append((d, sp_out_meas, True))
            continue

        # Full day
        if idx_d == 0:
            diag["skipped_no_prev"].append(d)
            if sp_in_meas is not None:
                hist_sp_in.append((d, sp_in_meas, False))
            if sp_out_meas is not None:
                hist_sp_out.append((d, sp_out_meas, False))
            continue

        prev_d = all_open_days[idx_d - 1]
        prev_is_half = prev_d in HALF_DATES

        if ym is None or ym not in by_ym:
            diag["skipped_no_active"].append(d)
            continue

        g = by_ym[ym]

        # 1) P1601: prev_d 16:00 bar close (13:00 if prev_is_half); if missing, last bar in previous 5 min [15:55, 16:00)
        target_hm = (13, 0) if prev_is_half else (16, 0)
        t_prev_close = pd.Timestamp(dt.datetime(prev_d.year, prev_d.month, prev_d.day, target_hm[0], target_hm[1]), tz="America/New_York")
        t_prev_fb_start = t_prev_close - pd.Timedelta(minutes=5)
        if t_prev_close in g.index:
            p1601 = float(g.at[t_prev_close, "close"])
        else:
            sl = g.loc[t_prev_fb_start : t_prev_close - pd.Timedelta(minutes=1)]
            if len(sl) > 0:
                p1601 = float(sl["close"].iloc[-1])
                diag["fallback_p1601"].append((d, prev_d, str(sl.index[-1])))
            else:
                p1601 = None

        # 2) P0930: last bar before 09:30 NY on day d's session (after prev_d close / start of d's session)
        t_0930 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 30), tz="America/New_York")
        t_0929 = t_0930 - pd.Timedelta(minutes=1)
        # Session start for day d: previous calendar day 18:00 NY (or Friday/weekend: after t_prev_close)
        # Actually take all bars of ym with ts > t_prev_close and ts < t_0930
        if t_0929 in g.index:
            p0930 = float(g.at[t_0929, "close"])
        else:
            sl = g.loc[t_prev_close + pd.Timedelta(minutes=1) : t_0929]
            if len(sl) > 0:
                p0930 = float(sl["close"].iloc[-1])
                diag["fallback_p0930"].append((d, str(sl.index[-1])))
            else:
                p0930 = None

        # 3) Sınırlar: London 08:00 on day d to NY 09:30 (bars with ts >= lon_0800 and ts < ny_0930)
        t_lon08 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 8, 0), tz="Europe/London").tz_convert("America/New_York")
        sl_bound = g.loc[t_lon08 : t_0929]
        if len(sl_bound) > 0:
            tepe = float(sl_bound["high"].max())
            dip = float(sl_bound["low"].min())
        else:
            tepe = None
            dip = None

        # 4) 09:30-09:59 30-min closes (carry forward missing minutes; if 09:30 missing carry P0930)
        t_0959 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 9, 59), tz="America/New_York")
        sl_30 = g.loc[t_0930 : t_0959]
        if len(sl_30) < 30:
            diag["missing_30m_bars_days"] += 1
        # Reindex to exact 30 minutes
        grid_30 = pd.date_range(t_0930, t_0959, freq="1min")
        if p0930 is not None and (len(sl_30) > 0 or True):
            c30 = sl_30["close"].reindex(grid_30)
            if pd.isna(c30.iloc[0]):
                c30.iloc[0] = p0930
            c30 = c30.ffill()
            p1000 = float(c30.iloc[-1]) if not pd.isna(c30.iloc[-1]) else None
        else:
            c30 = None
            p1000 = None

        # 5) Entry: 10:01 open; else first subsequent bar < 15:30
        t_1001 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 1), tz="America/New_York")
        t_1530 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 30), tz="America/New_York")
        t_1700 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 17, 0), tz="America/New_York")

        if t_1001 in g.index:
            p_entry = float(g.at[t_1001, "open"])
            t_entry_actual = t_1001
        else:
            sl = g.loc[t_1001 : t_1530 - pd.Timedelta(minutes=1)]
            if len(sl) > 0:
                p_entry = float(sl["open"].iloc[0])
                t_entry_actual = sl.index[0]
                diag["fallback_entry"].append((d, str(t_entry_actual)))
            else:
                p_entry = None
                t_entry_actual = None

        # 6) Normal exit: 15:30 open; else first subsequent bar < 17:00
        if t_1530 in g.index:
            p_exit_norm = float(g.at[t_1530, "open"])
            t_exit_norm = t_1530
        else:
            sl = g.loc[t_1530 : t_1700 - pd.Timedelta(minutes=1)]
            if len(sl) > 0:
                p_exit_norm = float(sl["open"].iloc[0])
                t_exit_norm = sl.index[0]
                diag["fallback_exit"].append((d, str(t_exit_norm)))
            else:
                p_exit_norm = None
                t_exit_norm = None

        # Check validity of day d (all required prices must exist)
        missing_fields = [name for name, val in [
            ("p1601", p1601), ("p0930", p0930), ("tepe", tepe), ("dip", dip),
            ("p1000", p1000), ("p_entry", p_entry), ("p_exit_norm", p_exit_norm)
        ] if val is None]

        # Also check if 09:30-09:59 had zero bars at all
        if len(sl_30) == 0:
            missing_fields.append("no_30m_bars")

        if missing_fields:
            diag["skipped_missing_price"].append((d, ym, missing_fields))
            # Still update spread history if measured? Let's keep track
            if sp_in_meas is not None:
                hist_sp_in.append((d, sp_in_meas, False))
            if sp_out_meas is not None:
                hist_sp_out.append((d, sp_out_meas, False))
            continue

        # Compute today's quantities
        gece = float(np.log(p0930 / p1601))
        r30 = float(np.log(p1000 / p0930))
        r_day = float(np.log(p_exit_norm / p_entry))

        has_20 = (len(hist_abs_gece) >= 20)
        gece_med20 = float(np.median(hist_abs_gece[-20:])) if has_20 else np.nan
        r30_med20 = float(np.median(hist_abs_r30[-20:])) if has_20 else np.nan
        sigma = float(np.sqrt(np.mean(hist_r_day_sq[-20:]))) if has_20 else np.nan

        gece_orani = abs(gece) / gece_med20 if has_20 and gece_med20 > 0 else np.nan

        # Signal
        c30_vals = c30.values
        n_above = int((c30_vals > tepe).sum())
        n_below = int((c30_vals < dip).sum())
        yon = 0
        if n_above >= 15 and p1000 > tepe:
            yon = 1
        elif n_below >= 15 and p1000 < dip:
            yon = -1

        if yon == 1:
            gecilen_sinir = tepe
        elif yon == -1:
            gecilen_sinir = dip
        else:
            gecilen_sinir = np.nan

        uzaklik = (float(np.log(p1000 / gecilen_sinir)) * yon / r30_med20) if (yon != 0 and has_20 and r30_med20 > 0) else np.nan

        # Check borderline cases
        if has_20 and abs(gece_orani - 0.60) < 0.005:
            diag["borderline_gece_ratio"].append((d, gece_orani))
        if has_20 and yon != 0 and abs(uzaklik - 0.70) < 0.005:
            diag["borderline_uzaklik"].append((d, uzaklik))

        # Determine spreads for day d (using ONLY measurements strictly prior to d if missing!)
        if d.year <= 2015:
            sp_in = 2.0
            sp_out = 2.0
            sp_in_src = "fixed_2"
            sp_out_src = "fixed_2"
        else:
            if d > dt.date(2026, 9, 21):
                # Last 60 measured days (full+half vs full-only will be compared too)
                sp_in = float(np.mean([v for (_, v, _) in hist_sp_in[-60:]]))
                sp_out = float(np.mean([v for (_, v, _) in hist_sp_out[-60:]]))
                sp_in_src = "post_sep21_60"
                sp_out_src = "post_sep21_60"
            else:
                if sp_in_meas is not None:
                    sp_in = sp_in_meas
                    sp_in_src = "meas"
                else:
                    vals = [v for (_, v, _) in hist_sp_in[-60:]]
                    sp_in = float(np.mean(vals)) if vals else 2.0
                    sp_in_src = f"fallback_{len(vals)}"
                    diag["tbbo_missing_or_wrong_sym_in"].append((d, ym, day_syms_seen.get((d, "in"), set()), len(vals)))
                if sp_out_meas is not None:
                    sp_out = sp_out_meas
                    sp_out_src = "meas"
                else:
                    vals = [v for (_, v, _) in hist_sp_out[-60:]]
                    sp_out = float(np.mean(vals)) if vals else 2.0
                    sp_out_src = f"fallback_{len(vals)}"
                    diag["tbbo_missing_or_wrong_sym_out"].append((d, ym, day_syms_seen.get((d, "out"), set()), len(vals)))

        # Trading decision
        trade_taken = bool(has_20 and (gece_orani > 0.60) and (yon != 0) and (uzaklik >= 0.70))

        if trade_taken:
            # Check early exit:
            # 10:01..15:29 minute closes; carry forward missing minutes.
            # If 10:01 is missing, carry forward last known close (10:00 or P1000).
            t_1000 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 10, 0), tz="America/New_York")
            t_1529 = pd.Timestamp(dt.datetime(d.year, d.month, d.day, 15, 29), tz="America/New_York")
            grid_day = pd.date_range(t_1001, t_1529, freq="1min")
            sl_day = g.loc[t_1001 : t_1529]
            c_day = sl_day["close"].reindex(grid_day)
            if pd.isna(c_day.iloc[0]):
                if t_1000 in g.index:
                    c_day.iloc[0] = float(g.at[t_1000, "close"])
                else:
                    c_day.iloc[0] = p1000
            c_day = c_day.ffill()
            c_arr = c_day.values

            if yon == 1:
                inside = (c_arr <= tepe).astype(np.int32)
            else:
                inside = (c_arr >= dip).astype(np.int32)

            # Rolling sum of 10 closes starting at index 9 (10:10)
            csum = np.cumsum(inside)
            # win_sum[i] = sum(inside[i-9 : i+1]) for i >= 9
            erken = 0
            cikis_px = p_exit_norm
            cikis_ts = t_exit_norm
            trigger_ts = None

            for i in range(9, len(c_arr)):
                win_cnt = int(csum[i] - (csum[i - 10] if i >= 10 else 0))
                if win_cnt >= 5 and inside[i] == 1:
                    t_trig = grid_day[i]
                    if t_trig == t_1529:
                        diag["early_exit_1529_trigger"].append((d, yon, win_cnt))
                    # Next bar after t_trig
                    sl_after = g.loc[t_trig + pd.Timedelta(minutes=1) : t_1700 - pd.Timedelta(minutes=1)]
                    if len(sl_after) > 0:
                        t_next = sl_after.index[0]
                        if t_next < t_exit_norm:
                            erken = 1
                            cikis_px = float(sl_after["open"].iloc[0])
                            cikis_ts = t_next
                            trigger_ts = t_trig
                            if t_next != t_trig + pd.Timedelta(minutes=1):
                                diag["early_exit_missing_next_bar"].append((d, str(t_trig), str(t_next)))
                        else:
                            # Next bar IS normal exit (e.g. triggered at 15:29 -> next bar is 15:30)
                            # Keep track!
                            diag["early_exit_1529_trigger"].append((d, "next_is_norm", str(t_trig), str(t_next)))
                    break

            fee = fee_fn(d)
            eff_sp_out = max(sp_in, sp_out) if erken == 1 else sp_out
            maliyet = (sp_in / 2.0 + fee) * TICK / p_entry + (eff_sp_out / 2.0) * TICK / cikis_px
            brut = yon * float(np.log(cikis_px / p_entry))
            net = brut - maliyet
            olcekli = net / sigma

            if d > dt.date(2026, 9, 21):
                diag["tbbo_post_sep21_used"].append((d, sp_in, sp_out))

            trade_records.append({
                "gun": d,
                "ym": f"{ym[0]}-{ym[1]:02d}",
                "yon": yon,
                "giris": p_entry,
                "giris_ani": t_entry_actual.strftime("%H:%M"),
                "cikis_ani": cikis_ts.strftime("%H:%M"),
                "cikis": cikis_px,
                "erken": erken,
                "brut": brut,
                "maliyet": maliyet,
                "net": net,
                "sigma": sigma,
                "olcekli": olcekli,
                "sp_in": sp_in,
                "sp_out": sp_out,
                "eff_sp_out": eff_sp_out,
                "sp_in_src": sp_in_src,
                "sp_out_src": sp_out_src,
                "gece": gece,
                "gece_orani": gece_orani,
                "uzaklik": uzaklik,
                "tepe": tepe,
                "dip": dip,
                "p1601": p1601,
                "p0930": p0930,
                "p1000": p1000,
                "trigger_ani": trigger_ts.strftime("%H:%M") if trigger_ts is not None else "",
            })

        daily_records.append({
            "gun": d,
            "ym": ym,
            "has_20": has_20,
            "gece": gece,
            "gece_med20": gece_med20,
            "gece_orani": gece_orani,
            "r30": r30,
            "r30_med20": r30_med20,
            "sigma": sigma,
            "yon": yon,
            "uzaklik": uzaklik,
            "trade_taken": trade_taken,
        })

        # Append today to histories AFTER using previous 20/60
        hist_abs_gece.append(abs(gece))
        hist_abs_r30.append(abs(r30))
        hist_r_day_sq.append(r_day ** 2)
        if sp_in_meas is not None:
            hist_sp_in.append((d, sp_in_meas, False))
        if sp_out_meas is not None:
            hist_sp_out.append((d, sp_out_meas, False))

    return pd.DataFrame(daily_records), pd.DataFrame(trade_records), diag

def sharpe_stats(trades_df, n_days_with_med20, label):
    y = trades_df["olcekli"].values
    n = len(y)
    years = n_days_with_med20 / 251.0
    mean_y = float(np.mean(y))
    std_y = float(np.std(y, ddof=1))
    sr_raw = (mean_y / std_y) * np.sqrt(n / years)

    # Autocorrelation adjustments
    # 1) Newey-West / Bartlett kernel with automatic lag L = floor(4*(n/100)^(2/9)) (Andrews/Newey-West rule)
    L_nw = max(1, int(np.floor(4.0 * (n / 100.0) ** (2.0 / 9.0))))
    y_c = y - mean_y
    denom = float(np.sum(y_c ** 2))
    acfs = {}
    for k in range(1, min(11, n - 1)):
        acfs[k] = float(np.sum(y_c[k:] * y_c[:-k]) / denom)

    # Bartlett NW VIF (uncapped and capped >= 1)
    vif_nw = 1.0 + 2.0 * sum((1.0 - k / (L_nw + 1.0)) * acfs[k] for k in range(1, L_nw + 1))
    n_eff_nw = n / vif_nw
    n_eff_nw_cap = min(n, n_eff_nw)
    sr_nw = sr_raw * np.sqrt(n_eff_nw / n)
    sr_nw_cap = sr_raw * np.sqrt(n_eff_nw_cap / n)

    # 2) AR(1) / lag-1 effective sample size: n_eff = n * (1 - r1) / (1 + r1)
    r1 = acfs[1]
    n_eff_ar1 = n * (1.0 - r1) / (1.0 + r1)
    n_eff_ar1_cap = min(n, n_eff_ar1)
    sr_ar1 = sr_raw * np.sqrt(n_eff_ar1 / n)
    sr_ar1_cap = sr_raw * np.sqrt(n_eff_ar1_cap / n)

    # 3) Truncated initial positive sequence / Geyer or max lag=5 Bartlett
    L5 = min(5, n - 2)
    vif_l5 = 1.0 + 2.0 * sum((1.0 - k / (L5 + 1.0)) * acfs[k] for k in range(1, L5 + 1))
    sr_l5 = sr_raw / np.sqrt(vif_l5)

    net_bp = trades_df["net"].values * 1e4
    brut_bp = trades_df["brut"].values * 1e4
    mal_bp = trades_df["maliyet"].values * 1e4

    print(f"\n==================== DÖNEM {label} ====================")
    print(f"  Tam gün (20g medyan kurulan): {n_days_with_med20} (yil = {years:.6f})")
    print(f"  Islem sayisi: {n} | Erken cikan: {int(trades_df['erken'].sum())} ({trades_df['erken'].mean()*100:.1f}%)")
    print(f"  Alis (+1): {int((trades_df['yon']==1).sum())} | Satis (-1): {int((trades_df['yon']==-1).sum())}")
    print(f"  Brut ort/med (bp): {np.mean(brut_bp):.2f} / {np.median(brut_bp):.2f}")
    print(f"  Maliyet ort/med (bp): {np.mean(mal_bp):.2f} / {np.median(mal_bp):.2f}")
    print(f"  Net ort/med (bp): {np.mean(net_bp):.2f} / {np.median(net_bp):.2f}")
    print(f"  Olcekli ort={mean_y:.6f}, std(n-1)={std_y:.6f}")
    print(f"  Yillik Net Sharpe (ham): {sr_raw:.4f}")
    print(f"  ACF lag 1..5: " + ", ".join(f"r{k}={acfs[k]:+.4f}" for k in range(1, min(6, n-1))))
    print(f"  NW Bartlett (L={L_nw}): VIF={vif_nw:.4f}, n_eff={n_eff_nw:.2f} (capped={n_eff_nw_cap:.2f}) -> SR_adj={sr_nw:.4f} (capped={sr_nw_cap:.4f})")
    print(f"  AR(1) lag-1: r1={r1:+.4f}, n_eff={n_eff_ar1:.2f} (capped={n_eff_ar1_cap:.2f}) -> SR_adj={sr_ar1:.4f} (capped={sr_ar1_cap:.4f})")
    print(f"  Bartlett (L=5): VIF={vif_l5:.4f} -> SR_adj={sr_l5:.4f}")

def main():
    exp_map, id_to_ym_1617 = load_definitions()
    print("Building TBBO spread table...")
    spread_map, day_syms_seen = build_tbbo_spreads(id_to_ym_1617)
    print(f"TBBO spread entries: {len(spread_map)}")

    # Block A: 2010-06-07 -> 2018-12-31 (cold start)
    print("\nLoading OHLCV for A (2010-2018)...")
    df_A = load_ohlcv_files([
        ("orneklem_ici", "nq_1m_2010_2015.ohlcv-1m.parquet"),
        ("orneklem_ici", "nq_1m_2016_2018.ohlcv-1m.parquet"),
    ])
    daily_A, trades_A, diag_A = run_block(
        df_A, exp_map, spread_map, day_syms_seen,
        dt.date(2010, 6, 7), dt.date(2018, 12, 31), "A",
        fee_fn=lambda d: 1.0
    )
    trades_A["donem"] = "A"

    # Block B+C: 2019-01-02 -> 2026-12-28 (B cold start, C warms up with late 2025)
    print("\nLoading OHLCV for B+C (2019-2026)...")
    df_BC = load_ohlcv_files([
        ("orneklem_ici", "nq_1m_2019.ohlcv-1m.parquet"),
        ("orneklem_ici", "nq_1m_2020_2025.ohlcv-1m.parquet"),
        ("acilmis_holdout", "nq_1m_2026.ohlcv-1m.parquet"),
        ("acilmis_holdout", "nq_1m_2026_ekim_aralik.ohlcv-1m.parquet"),
    ])
    daily_BC, trades_BC, diag_BC = run_block(
        df_BC, exp_map, spread_map, day_syms_seen,
        dt.date(2019, 1, 2), dt.date(2026, 12, 28), "BC",
        fee_fn=lambda d: 3.8
    )

    daily_B = daily_BC[daily_BC["gun"] <= dt.date(2025, 12, 31)].copy()
    daily_C = daily_BC[daily_BC["gun"] >= dt.date(2026, 1, 2)].copy()
    trades_B = trades_BC[trades_BC["gun"] <= dt.date(2025, 12, 31)].copy()
    trades_B["donem"] = "B"
    trades_C = trades_BC[trades_BC["gun"] >= dt.date(2026, 1, 2)].copy()
    trades_C["donem"] = "C"

    # Print diagnostics
    for name, dg in [("A", diag_A), ("B+C", diag_BC)]:
        print(f"\n--- Diagnostics [{name}] ---")
        for k, v in dg.items():
            if isinstance(v, list):
                print(f"  {k}: count={len(v)} | sample={v[:8]}")
            else:
                print(f"  {k}: {v}")

    # Compute Sharpe stats
    sharpe_stats(trades_A, int(daily_A["has_20"].sum()), "A (2010-06-07 -> 2018-12-31)")
    sharpe_stats(trades_B, int(daily_B["has_20"].sum()), "B (2019-01-02 -> 2025-12-31)")
    sharpe_stats(trades_C, int(daily_C["has_20"].sum()), "C (2026-01-02 -> 2026-12-28)")

    # Save full diagnostic trades and required islemler.csv
    all_trades = pd.concat([trades_A, trades_B, trades_C], ignore_index=True)
    all_trades["gun"] = all_trades["gun"].apply(lambda d: d.isoformat())
    all_trades.to_csv(os.path.join(OUT_DIR, "islemler_detay.csv"), index=False)

    req_cols = ["donem", "gun", "yon", "giris", "cikis_ani", "cikis", "erken", "brut", "maliyet", "net", "sigma", "olcekli"]
    all_trades[req_cols].to_csv(os.path.join(OUT_DIR, "islemler.csv"), index=False)
    print(f"\nSaved islemler.csv ({len(all_trades)} rows) and islemler_detay.csv.")

if __name__ == "__main__":
    main()
