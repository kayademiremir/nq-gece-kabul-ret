"""D004: konsey K001 iddialarının kontrolü (getiri hesaplanmaz)."""
import sys

import numpy as np
import pandas as pd

from cekirdek import takvim, veri, zaman
import gunler as G
from veri_kalitesi import GIR, yukle

no = sys.argv[1]
d = veri.turet_oku(GIR, no, "gunler_2019_2025")
ham, tan = yukle(no)
b, vt = G.duz_barlar(ham, tan)
gr = {k: z.sort_index() for k, z in b[["open", "close"]].groupby(b["kontrat"])}

print("pencerede 30'dan az bar olan günler:")
e = d[d["bar_pencere"] < 30]
print(e[["bar_pencere", "ust_dk", "alt_dk", "yon", "buyuk", "tip"]].to_string())
for g in e.index:
    t0 = zaman.yerel_ani_utc([g], "09:30", G.NY)[0]
    ix = gr[d.loc[g, "kontrat"]].index
    tam = pd.date_range(t0, periods=30, freq="1min")
    print(g, "eksik dakikalar", [t.tz_convert(G.NY).strftime("%H:%M") for t in tam if t not in ix][:3], "...")

ek = []
for g, k in d["kontrat"].items():
    ix = gr[k].index
    t1, t2 = zaman.yerel_ani_utc([g], "10:01", G.NY)[0], zaman.yerel_ani_utc([g], "15:30", G.NY)[0]
    if t1 not in ix or t2 not in ix:
        ek.append(str(g))
print("10:01 ya da 15:30 barı eksik gün:", ek)

res = takvim.resmi_takvim_oku("NYSE").set_index("tarih")["durum"]
isg = pd.bdate_range("2019-01-02", "2025-12-31").date
acik = [g for g in isg if g not in res.index]
print("resmî takvimle açık gün", len(acik), "| tablodan farkı", sorted(set(map(str, acik)) ^ set(map(str, d.index)))[:25])

t = d[d["buyuk"] & (d["yon"] != 0)]
print("alış / satış:", int((t["yon"] == 1).sum()), int((t["yon"] == -1).sum()))
print("ilk yarım saatin yönü bizim yönümüzle aynı:", f"{(np.sign(t['p1000'] - t['p0930']) == t['yon']).mean():.1%}")
print("gece hareketi tam sıfır:", int((d["gece"] == 0).sum()))

# Avrupa yönü: 03:00 (Londra 08:00) fiyatı -> 09:30
av = []
for g, r in t.iterrows():
    z = gr[r["kontrat"]]
    i = z.index.searchsorted(zaman.yerel_ani_utc([g], "08:00", "Europe/London")[0])
    av.append(np.sign(r["p0930"] - z["open"].iloc[i]))
t = t.assign(avrupa=av)
z = t.assign(ters=t["avrupa"] * np.sign(t["gece"]) < 0)
print("Avrupa yönü gece yönüne ters olan işlem günleri:"); print(z.groupby("tip")["ters"].agg(["sum", "size"]).to_string())
# 09:30 fiyatının Avrupa aralığındaki yeri, gece yönünde (1 = gece yönündeki sınır)
q = d.assign(yer=(d["p0930"] - d["dip"]) / (d["tepe"] - d["dip"]))
q["yer"] = np.where(q["gece"] > 0, q["yer"], 1 - q["yer"])
print("09:30'un aralıktaki yeri (medyan): büyük", round(q[q["buyuk"]]["yer"].median(), 2), "sakin", round(q[~q["buyuk"]]["yer"].median(), 2))

# Neon'un ek barajlarının güce etkisi (sentetik; ağır kuyruklu)
rng = np.random.default_rng(5); R = 4000; n = 268
for sr in (0.0, 1.0):
    x = rng.standard_t(4, (R, n)) / np.sqrt(2) + sr / np.sqrt(39)
    tt = x.mean(1) / x.std(1, ddof=1) * np.sqrt(n)
    kirp = np.sort(x, axis=1)[:, :-5].mean(1) > 0
    print(f"SR {sr}: yalnız eşik {np.mean(tt > 1.645):.3f}, eşik + en iyi 5 çıkarılınca pozitif {np.mean((tt > 1.645) & kirp):.3f}")

# Düzeltme: gün durumu resmî takvimden; tablo D002 ile aynı mı?
akt = G.aktif_kontrat(b, vt)
y = G.tablo(b, akt, G.gun_durumu("2019-01-02", "2025-12-31"))
y = y[~y["eksik"].astype(bool) & y["esik"].notna()]
s = ["yon", "buyuk", "tip", "p1601", "p0930", "p1000", "tepe", "dip"]
print("takvimle yeniden: gün", len(y), "eski", len(d), "| farklı satır", int((y[s].reindex(d.index) != d[s]).any(axis=1).sum()))
