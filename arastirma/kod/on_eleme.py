"""D002: ön eleme, 2019-2025. Sinyalden sonraki getirinin ortalaması ya da işareti HİÇ
hesaplanmaz. Hesaplananlar: gün sayıları, gece hacmi, koşulsuz oynaklık, pencere hacmi."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import istatistik, veri, zaman
import gunler as G
from veri_kalitesi import GIR, yukle


def main(deneme: str) -> None:
    ham, tan = yukle(deneme)
    b, vt = G.duz_barlar(ham, tan)
    akt = G.aktif_kontrat(b, vt)
    dur = G.gun_durumu(b, akt)
    dur = dur[[pd.Timestamp(g).weekday() < 5 for g in dur.index]]
    d = G.tablo(b, akt, dur)
    print("açık gün", len(d), "| eksik", int(d["eksik"].sum()), [str(x) for x in d.index[d["eksik"]]][:5],
          "| eşik öncesi (ilk 20)", int(d["esik"].isna().sum()))
    d = d[~d["eksik"] & d["esik"].notna()]
    yil = pd.Index([g.year for g in d.index])
    n_yil = len(d) / 251.0

    print("\n== Gün sayıları")
    d["sinif"] = np.where(d["buyuk"], "büyük", "sakin")
    print(pd.crosstab(d["sinif"], d["tip"], margins=True).to_string())
    bk = d[d["buyuk"]]
    print("\nBüyük geceler, yıl yıl:")
    t = pd.crosstab(pd.Index([g.year for g in bk.index], name="yıl"), bk["tip"])
    print(t.to_string())
    print("\nBüyük, tip x yön:"); print(pd.crosstab(bk["tip"], bk["yon"]).to_string())
    for ad, z in (("büyük", bk), ("sakin", d[~d["buyuk"]])):
        n = int((z["yon"] != 0).sum())
        print(f"{ad}: işlem {n} ({n / n_yil:.0f}/yıl), 15 dk dışarıda ama 10:00'da içeride {int(z['geri_donen'].sum())}")
    r = bk[bk["tip"] == "ret"]
    geri = 1 - np.log(r["p1000"] / r["p1601"]) / r["gece"]
    print(f"Ret günlerinde 10:00'a kadar gece hareketinin geri verilen payı: medyan {geri.median():.0%}; "
          f"tamamı geri verilmiş {(geri >= 1).mean():.0%}")

    print("\n== Gece hacmi (aktif kontrat, ABD seansı 09:30-16:00'a oran, gün medyanı)")
    x = b[b["kontrat"].values == akt.reindex(b["seans"]).values]
    x = x[np.isin(x["seans"].values, d.index)]
    p = zaman.pencereler(d.index, "09:30", "16:00", "NEW_YORK")
    lon = pd.Series(zaman.yerel_ani_utc(d.index, "08:00", "Europe/London"), index=d.index)
    a0 = pd.Series(pd.DatetimeIndex(p["bas_utc"]), index=d.index)
    ts, se = x.index, x["seans"]
    L = pd.DatetimeIndex(lon.reindex(se)); O = pd.DatetimeIndex(a0.reindex(se)); K = O + pd.Timedelta(minutes=390)
    v = x["volume"].to_numpy(); s = se.to_numpy()
    top = lambda m: pd.Series(v[m]).groupby(s[m]).sum().reindex(d.index).fillna(0)
    asya, avr, abd = top(ts < L), top((ts >= L) & (ts < O)), top((ts >= O) & (ts < K))
    print(f"Asya 18:00-03:00: {(asya / abd).median():.1%} | Avrupa 03:00-09:30: {(avr / abd).median():.1%}")
    print(f"Saat başına ABD/Asya {((abd / 6.5) / (asya / 9)).median():.0f} kat, ABD/Avrupa {((abd / 6.5) / (avr / 6.5)).median():.0f} kat")

    print("\n== 10:01-15:30 oynaklığı (işaretsiz; ortalama yazılmaz)")
    hepsi = {k: z.sort_index() for k, z in b[["open", "volume"]].groupby(b["kontrat"])}
    ri, vol5, fiy = [], [], []
    for g, k in d["kontrat"].items():
        z = hepsi[k]
        t1, t2 = zaman.yerel_ani_utc([g], "10:01", G.NY)[0], zaman.yerel_ani_utc([g], "15:30", G.NY)[0]
        i, j = z.index.searchsorted([t1, t2])
        o = z["open"].to_numpy()
        ri.append(np.log(o[j] / o[i])); fiy.append(o[i]); vol5.append(int(z["volume"].to_numpy()[i:i + 5].sum()))
    ri, fiy, vol5 = (pd.Series(q, index=d.index) for q in (ri, fiy, vol5))
    og = pd.DataFrame({"yıl": yil, "bp": ri * 1e4, "fiyat": fiy, "hacim5": vol5, "buyuk": d["buyuk"].values})
    o = og.groupby("yıl").agg(sigma_bp=("bp", "std"), fiyat=("fiyat", "median"), hacim_10_01_05=("hacim5", "median"))
    o["sigma_buyuk_bp"] = og[og["buyuk"]].groupby("yıl")["bp"].std()
    o["1_tick_bp"] = 0.25 / o["fiyat"] * 1e4
    print(o.round(2).to_string())
    sg = og.loc[og["buyuk"], "bp"].std()

    print("\n== Gereken hareket ve güç (geliştirme dönemi, büyük gece işlemleri)")
    n = int((bk["yon"] != 0).sum()) / n_yil
    print(f"işlem/yıl {n:.0f}, büyük gece σ {sg:.0f} bp, net Sharpe 1,0 için işlem başına net {sg / np.sqrt(n):.1f} bp; 0,5 için {0.5 * sg / np.sqrt(n):.1f} bp")
    for nd in (1, 2, 4):
        print(f"aday {nd}: P(gerçek 1,0 görülür) {istatistik.gorme_olasiligi(1.0, n_yil, nd, False):.2f}, "
              f"%80 güçle en küçük net Sharpe {istatistik.mde_sr(n_yil, n_deneme=nd):.2f}")
    print(f"süre {n_yil:.2f} yıl")
    h, f = og.iloc[-251:]["hacim5"].median(), og.iloc[-251:]["fiyat"].median()
    print(f"\n== Kapasite: 2025'te 10:01-10:05 medyan hacim {h:.0f} kontrat ≈ {h * f * 20 / 1e9:.1f} milyar $; %1'i {h * f * 20 / 1e8:.0f} milyon $")
    veri.turet_yaz(GIR, deneme, "gunler_2019_2025", d.assign(onceki=d["onceki"].astype(str)))


if __name__ == "__main__":
    main(sys.argv[1])
