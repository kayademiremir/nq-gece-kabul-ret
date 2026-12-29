"""D017: pencere platosu doğru mu? (1) bağımsız yeniden hesap, (2) her pencerede uzaklık
grupları: son fiyat ve pencere ortalaması; ayrıca bütün pencerelerde aynı cetvel
(30 dakikalık tipik hareket) ve 0,70 sınırı. Rapor; kural değişmez."""
import sys

import numpy as np
import pandas as pd

import ana_test as A
import versiyon2 as V
from cekirdek import veri

no = sys.argv[1]
W = (5, 10, 15, 20, 30, 45, 60)
d, f, tam = A.girdiler(no)
b, yil = V.barlar(no), len(d) / A.GUN_YIL
T = {w: V.pencere_tablosu(b, tam, w) for w in W}

# (1) Bağımsız hesap: NY saatine çevrilmiş ham barlar, tarih metniyle dilimleme
ham = pd.concat([veri.yukle(A.GIR, no, x, columns=["open", "high", "low", "close", "symbol"])
                 for x in ("nq_1m_2019.ohlcv-1m", "nq_1m_2020_2025.ohlcv-1m")])
ham.index = ham.index.tz_convert("America/New_York")
gun = {s: z for s, z in ham.groupby("symbol") if "-" not in s}
rng = np.random.default_rng(21)
isl = [(w, g) for w in W for g in rng.choice(T[w][0].index[T[w][0]["yon"] != 0], 25, replace=False)]
fark = 0
for w, g in isl:
    z = gun[d.loc[g, "kontrat"].split("_")[0]].loc[str(g)]
    if len(z) == 0:
        fark += 1; continue
    lon = pd.Timestamp(f"{g} 08:00", tz="Europe/London").tz_convert("America/New_York")
    s0 = pd.Timestamp(f"{g} 09:30", tz="America/New_York")
    gece, pen = z[(z.index >= lon) & (z.index < s0)], z[(z.index >= s0) & (z.index < s0 + pd.Timedelta(minutes=w))]["close"]
    t, a, son = gece["high"].max(), gece["low"].min(), pen.iloc[-1]
    yon = 1 if (pen > t).sum() * 2 >= w and son > t else -1 if (pen < a).sum() * 2 >= w and son < a else 0
    gir = z.loc[s0 + pd.Timedelta(minutes=w + 1), "open"]; cik = z.loc[pd.Timestamp(f"{g} 15:30", tz="America/New_York"), "open"]
    # tipik hareket: önceki 20 açık gün
    i = tam.index.get_loc(g); onc = tam.index[i - 20:i]
    h = []
    for o in onc:
        q = gun[tam.loc[o, "kontrat"].split("_")[0]].loc[str(o)]
        e0 = pd.Timestamp(f"{o} 09:30", tz="America/New_York")
        h.append(abs(np.log(q[(q.index < e0 + pd.Timedelta(minutes=w))]["close"].iloc[-1] / q[q.index < e0]["close"].iloc[-1])))
    u = abs(np.log(son / (t if yon == 1 else a))) / np.median(h)
    y, k = T[w]
    if yon != y.loc[g, "yon"] or gir != k.loc[g, "giris"] or cik != k.loc[g, "cikis"] or abs(u - V.uzaklik(y).loc[g]) > 1e-9:
        fark += 1; print("fark", w, g, yon, y.loc[g, "yon"], gir, k.loc[g, "giris"], round(u, 3), round(V.uzaklik(y).loc[g], 3))
print("bağımsız hesap:", len(isl), "gün-pencere, fark", fark)

# (2) Üç grup
gr = {k: z.sort_index()["close"] for k, z in b.groupby("kontrat")}
def ort_fiyat(g, w):
    from cekirdek import zaman
    s = gr[d.loc[g, "kontrat"]]; t0 = zaman.yerel_ani_utc([g], "09:30", "NEW_YORK")[0]
    i, j = s.index.searchsorted([t0, t0 + pd.Timedelta(minutes=w)])
    return s.iloc[i:j].mean()
for ad in ("son fiyat", "pencere ortalaması"):
    sat = []
    for w in W:
        y, h = T[w]
        h = h.join(f[["sp_gir", "sp_cik"]])
        t = A.getiriler(y, h, y["yon"].where(y["buyuk"], 0))
        if ad == "son fiyat":
            u = V.uzaklik(y).reindex(t.index)
        else:
            m = pd.Series([ort_fiyat(g, w) for g in t.index], index=t.index)
            s = pd.Series(np.where(t["yon"] == 1, y["tepe"].reindex(t.index), y["dip"].reindex(t.index)), index=t.index)
            u = np.log(m / s) * t["yon"] / y["tipik"].reindex(t.index)
        q = pd.qcut(u, 3, labels=["yakın", "orta", "uzak"])
        r = {"dakika": w, "n": len(t)}
        for c in q.cat.categories:
            x = t["olcekli"][q == c]; r[c] = x.mean(); r[c + " bp"] = t["net"][q == c].mean() * 1e4
        r["sh"] = t["olcekli"].std() / np.sqrt(len(t) / 3)
        sat.append(r)
    print(f"\n{ad}: ölçekli ortalama ve net bp, üç eşit grup"); print(pd.DataFrame(sat).round(2).to_string(index=False))

print("\naynı cetvel (30 dk tipik hareket), sınır 0,70")
sat = []
for w in W:
    y, h = T[w]
    h = h.join(f[["sp_gir", "sp_cik"]])
    t = A.getiriler(y, h, y["yon"].where(y["buyuk"], 0))
    s = pd.Series(np.where(y["yon"] == 1, y["tepe"], y["dip"]), index=y.index)
    u = (np.log(y["p1000"] / s) * y["yon"] / d["tipik"]).reindex(t.index)
    k = A.karar(t["olcekli"][u >= 0.70], yil)
    sat.append({"dakika": w, "kalan": k["n"], "kalan %": 100 * (u >= .7).mean(), "Sharpe": k["sharpe_yil"], "kalan bp": t["net"][u >= .7].mean() * 1e4, "atılan bp": t["net"][u < .7].mean() * 1e4})
print(pd.DataFrame(sat).round(2).to_string(index=False))
