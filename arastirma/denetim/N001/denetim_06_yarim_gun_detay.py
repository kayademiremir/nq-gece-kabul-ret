"""Denetim Betiği 6:
1. Yarım gün geceleri dahil edilince değişen 3 günün (2021-01-04, 2023-07-05, 2024-12-02)
   20 gecelik pencere ayrıntıları.
2. Yalnızca tür (a) kod hataları düzeltilince (tek ısınma + spread'de ileriye bakmasız
   geçmiş genişleyen ortalama) D007 sonucu (n, etkin_n, z, sharpe_yil, net_bp, medyan_bp,
   en iyi 5 çıkınca, ham_z).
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
gr = {k: v.sort_index() for k, v in b[["open", "high", "low", "close", "volume", "kontrat"]].groupby("kontrat")}

# 1. Yarım gün geceleri ayrıntı
gunler_ay = [g for g in dur.index if dur[g] in ("acik", "yarim")]
gece_tum = {}
for onceki, g in zip(gunler_ay[:-1], gunler_ay[1:]):
    k = gr[akt[g]]
    ix = k.index
    t_kap = zaman.yerel_ani_utc([onceki], "16:00" if dur[onceki] == "acik" else "13:00", G.NY)[0]
    t930 = zaman.yerel_ani_utc([g], "09:30", G.NY)[0]
    i_kap, i930 = ix.searchsorted([t_kap, t930])
    j = i_kap if i_kap < len(ix) and ix[i_kap] == t_kap else i_kap - 1
    gece_tum[g] = float(np.log(k["close"].iat[i930 - 1] / k["close"].iat[j]))
gece_tum_s = pd.Series(gece_tum)
esik_yarimli = gece_tum_s.abs().rolling(G.GECE_N).median().shift(1)

print("=== 1. Yarım gün geceleri dahil vs hariç eşik kıyaslaması ===")
for ds in ("2021-01-04", "2023-07-05", "2024-12-02"):
    g = pd.Timestamp(ds).date()
    pos_tum = list(gece_tum_s.index).index(g)
    win_tum = gece_tum_s.iloc[pos_tum - 20:pos_tum]
    yarimlar = [(str(x), round(abs(win_tum[x]) * 1e4, 2)) for x in win_tum.index if dur[x] == "yarim"]
    print(f"  {g}: |gece|={abs(d_tam.loc[g,'gece'])*1e4:.2f} bp | esik(kod/tam gun)={d_tam.loc[g,'esik']*1e4:.2f} bp | "
          f"esik(yarim dahil)={esik_yarimli.loc[g]*1e4:.2f} bp | penceredeki yarim gunler={yarimlar}")

# 2. Yalnızca tür (a) hataları düzeltilince: tek ısınma + ileriye bakmasız spread doldurma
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
f_tam["sp_gir"] = f_tam["sp_gir"].fillna(f_tam["sp_gir"].expanding().mean().shift(1))
f_tam["sp_cik"] = f_tam["sp_cik"].fillna(f_tam["sp_cik"].expanding().mean().shift(1))

f_temiz = f_tam.reindex(d_kod.index)
yil_val = len(d_kod) / A.GUN_YIL
ana_temiz = A.getiriler(d_kod, f_temiz, d_kod["yon"].where(d_kod["buyuk"], 0))
k_temiz = A.karar(ana_temiz["olcekli"], yil_val)
ham_temiz = A.karar(ana_temiz["net"], yil_val)
print("\n=== 2. Tür (a) kod hataları düzeltilince D007 özeti ===")
print("  karar (ölçekli):", k_temiz)
print("  ham yüzde:", ham_temiz)
print(f"  net ort={ana_temiz['net'].mean()*1e4:.2f} bp, medyan={ana_temiz['net'].median()*1e4:.2f} bp, "
      f"en iyi 5 çıkınca={ana_temiz['net'].sort_values().iloc[:-5].mean()*1e4:.2f} bp")
print(f"  başabaş kayma={A.ek_kayma(ana_temiz, yil_val, 0.0):.2f} bp, 0,5 kayması={A.ek_kayma(ana_temiz, yil_val, 0.5):.2f} bp")
