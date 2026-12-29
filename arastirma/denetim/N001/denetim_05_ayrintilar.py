"""Denetim Betiği 5:
1. Mart 2020 09:29 barı eksik 5 günün zaman damgası ve sinyal ayrıntıları.
2. Yarım gün geceleri eşiğe katılınca değişen 3 günün ayrıntıları.
3. p1000 == tepe / dip olan 3 günün ayrıntıları.
4. sentetik.py tek ısınma (268 işlem) ve gerçek aktif süre ile çalıştırılınca güç ve yanlış pozitif oranı.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

GIRDI = Path("/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N001/girdi")
VERI = GIRDI / "veri" / "orneklem_ici"
sys.path.insert(0, str(GIRDI))
sys.path.insert(0, str(GIRDI / "girisim" / "kod"))

from cekirdek import zaman
import gunler as G
import maliyet as M
import ana_test as A

s_cols = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
ham = pd.concat([
    pd.read_parquet(VERI / "nq_1m_2019.ohlcv-1m.parquet", columns=s_cols),
    pd.read_parquet(VERI / "nq_1m_2020_2025.ohlcv-1m.parquet", columns=s_cols),
])
c_cols = ["raw_symbol", "instrument_id", "expiration", "instrument_class"]
tan = pd.concat([
    pd.read_parquet(VERI / "nq_tanim_2016_2019.definition.parquet", columns=c_cols),
    pd.read_parquet(VERI / "nq_tanim_2020.definition.parquet", columns=c_cols),
])
b, vt = G.duz_barlar(ham, tan)
akt = G.aktif_kontrat(b, vt)
dur = G.gun_durumu("2019-01-02", "2025-12-31")
d_tam = G.tablo(b, akt, dur)
d_kod = d_tam[~d_tam["eksik"] & d_tam["esik"].notna()].copy()

f_tam = M.giris_cikis(b, d_tam)
r_tam = np.log(f_tam["cikis"] / f_tam["giris"])
f_tam["sigma"] = np.sqrt((r_tam ** 2).rolling(M.SIGMA_N).mean()).shift(1)

q = pd.read_parquet(VERI / "nq_tbbo_2018_2026.parquet", columns=["bid_px_00", "ask_px_00", "instrument_id"])
s_sp = M.gun_spread(q)
s_sp.index = [t.date() for t in pd.DatetimeIndex(s_sp.index)]
kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates("instrument_id")
ad = kim.set_index("instrument_id")["symbol"]
y_q = q.index.tz_convert(G.NY).tz_localize(None).normalize()
vd = ad.reindex(q["instrument_id"].groupby(y_q).agg("first")).values
vd_ser = pd.Series(vd, index=[t.date() for t in sorted(set(y_q))])

f_tam[["sp_gir", "sp_cik"]] = s_sp.reindex(f_tam.index)
ayni = vd_ser.reindex(f_tam.index).values == d_tam["kontrat"].str.split("_").str[0].values
f_tam.loc[~ayni, ["sp_gir", "sp_cik"]] = np.nan
yil_ix = pd.Index([g.year for g in f_tam.index])
f_tam["sp_gir"] = f_tam["sp_gir"].fillna(f_tam.groupby(yil_ix)["sp_gir"].transform("mean"))
f_tam["sp_cik"] = f_tam["sp_cik"].fillna(f_tam.groupby(yil_ix)["sp_cik"].transform("mean"))

gr = {k: v.sort_index() for k, v in b[["open", "high", "low", "close", "volume", "kontrat"]].groupby("kontrat")}

print("=== 1. Mart 2020 09:29 barı eksik 5 gün ===")
for ds in ("2020-03-09", "2020-03-12", "2020-03-13", "2020-03-16", "2020-03-18"):
    g = pd.Timestamp(ds).date()
    r = d_tam.loc[g]
    k = gr[r["kontrat"]]
    t930 = zaman.yerel_ani_utc([g], "09:30", G.NY)[0]
    i930 = k.index.searchsorted(t930)
    son_bar_ny = k.index[i930 - 1].tz_convert(G.NY).strftime("%Y-%m-%d %H:%M")
    ilk_bar_ny = k.index[i930].tz_convert(G.NY).strftime("%Y-%m-%d %H:%M")
    print(f"  {g}: son_bar(<09:30)={son_bar_ny}, ilk_bar(>=09:30)={ilk_bar_ny}, "
          f"bar_gece={r['bar_gece']}, bar_pencere={r['bar_pencere']}, ust_dk={r['ust_dk']}, alt_dk={r['alt_dk']}, "
          f"buyuk={r['buyuk']}, yon={r['yon']}, tip={r['tip']}")

print("\n=== 2. Yarım gün geceleri eşiğe katılınca değişen 3 işlem günü ===")
for ds in ("2021-01-04", "2023-07-05", "2024-12-02"):
    g = pd.Timestamp(ds).date()
    r = d_tam.loc[g]
    ft = f_tam.loc[g]
    brut = r["yon"] * np.log(ft["cikis"] / ft["giris"])
    mal = ((ft["sp_gir"] + ft["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / ft["giris"]
    net = brut - mal
    olc = net / ft["sigma"]
    print(f"  {g}: onceki={r['onceki']}, gece_bp={r['gece']*1e4:+.2f}, esik_bp={r['esik']*1e4:.2f}, oran={r['oran']:.4f}, "
          f"buyuk_kod={r['buyuk']}, yon={r['yon']}, tip={r['tip']}, net_bp={net*1e4:+.2f}, olc={olc:+.4f}")

print("\n=== 3. p1000 == tepe veya p1000 == dip olan günler ===")
eq = d_kod[(d_kod["p1000"] == d_kod["tepe"]) | (d_kod["p1000"] == d_kod["dip"])]
for g, r in eq.iterrows():
    print(f"  {g}: buyuk={r['buyuk']}, ust_dk={r['ust_dk']}, alt_dk={r['alt_dk']}, p1000={r['p1000']}, tepe={r['tepe']}, dip={r['dip']}, yon={r['yon']}")

print("\n=== 4. sentetik.py tek ısınma (268 işlem, d_tam üzerinde) ===")
yil = len(d_kod) / A.GUN_YIL
f_sim_base = f_tam.copy()
gercek_sigma = f_sim_base["sigma"].bfill().to_numpy()
yon_tam = d_tam["yon"].where(d_tam["buyuk"], 0)
# İlk 20 gün (esik NaN) işlemsiz (ön kayıt §4: ilk 20 gün işlemsiz)
yon_tam = yon_tam.where(d_tam["esik"].notna(), 0)
is_gunu = (yon_tam != 0).to_numpy()
mal_arr = (((f_sim_base["sp_gir"] + f_sim_base["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / f_sim_base["giris"]).to_numpy()
rng = np.random.default_rng(11)
R = 1500
for sr in (0.0, 0.5, 1.0):
    gec, sh = 0, []
    for _ in range(R):
        g = f_sim_base.copy()
        gur = rng.standard_t(4, len(g)) / np.sqrt(2)
        r = gercek_sigma * gur
        if sr:
            r = r + np.where(is_gunu, yon_tam.to_numpy() * (sr / np.sqrt(is_gunu.sum() / yil) * gercek_sigma + mal_arr), 0)
        else:
            r = r + np.where(is_gunu, yon_tam.to_numpy() * mal_arr, 0)
        g["cikis"] = g["giris"] * np.exp(r)
        g["sigma"] = np.sqrt((pd.Series(r, index=g.index) ** 2).rolling(20).mean()).shift(1)
        k = A.karar(A.getiriler(d_tam, g, yon_tam)["olcekli"], yil)
        gec += k["gecti"]; sh.append(k["sharpe_yil"])
    print(f"  Tek ısınma SR={sr}: gecme={gec/R:.4f}, gerceklesen_SR={np.mean(sh):.4f}, n={k['n']}")
