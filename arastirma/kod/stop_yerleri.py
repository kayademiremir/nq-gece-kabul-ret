"""D019: teoriye bağlı stop yerleri girişten ne kadar uzakta? İşlem sonucuna bakılmaz.

Uzaklıklar yalnızca giriş anına kadar bilinen fiyatlardan (sigma birimi). Vurulma payı ve Sharpe
bedeli uydurma yollardan: A) etki her işlemde aynı, B) işlemlerin bir kısmında teori geçersiz ve fiyat ters gidiyor.
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import versiyon2 as V

no = sys.argv[1]
d, f, _ = A.girdiler(no)
m = d["buyuk"] & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna()
d, f = d[m], f.loc[m, ["giris", "sigma"]]          # çıkış fiyatı bilerek alınmadı
b = V.barlar(no)
gr = {k: z.sort_index() for k, z in b[["high", "low"]].groupby(b["kontrat"])}
uc = []
for g, r in d.iterrows():
    t = [zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("09:30", "10:00")]
    z = gr[r["kontrat"]]
    z = z.iloc[slice(*z.index.searchsorted(t))]     # 09:30-09:59 barları
    uc.append(z["low"].min() if r["yon"] == 1 else z["high"].max())
y = d["yon"]
sinir = pd.Series(np.where(y == 1, d["tepe"], d["dip"]), index=d.index)
obur = pd.Series(np.where(y == 1, d["dip"], d["tepe"]), index=d.index)
yer = {"geçilen sınır": sinir, "09:30 fiyatı": d["p0930"], "ilk yarım saatin öbür ucu": pd.Series(uc, index=d.index),
       "gecenin ortası": np.sqrt(sinir * obur), "gecenin öbür ucu": obur}
u = pd.DataFrame({k: np.log(f["giris"] / v) * y / f["sigma"] for k, v in yer.items()})
u["1,5 sigma"] = 1.5
u["öbür uç, en çok 1,5 sigma"] = u["gecenin öbür ucu"].clip(upper=1.5)      # D020
for k in (2.0, 2.5, 3.0):
    u[f"{k} sigma"] = k
print("işlem", len(u)); print(u.describe(percentiles=[.1, .25, .5, .75, .9]).T.round(2).to_string())
print("girişte zaten aşılmış:", (u <= 0).sum().to_dict(), "| 1,5 sigmadan uzak pay:", (u > 1.5).mean().round(2).to_dict())

rng = np.random.default_rng(7)
GUR = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0   # gürültünün std'si; gerçek işlemlerde 1,17 (N001)
R, T = 200, 329                                      # işlem başına 200 yol
def yollar(mu):
    x = rng.standard_t(4, (len(u) * R, T)).astype("f4") / np.sqrt(2) / np.sqrt(T) * np.float32(GUR)
    return (x + (mu / T)[:, None].astype("f4")).cumsum(1)
def satir(ad, r, vur):
    return ad, vur.mean(), r.mean(), r.mean() / r.std() * np.sqrt(27), np.quantile(r, .01)
def cik(p, v):
    vur, ilk = v.any(1), v.argmax(1)
    return np.where(vur, p[np.arange(len(p)), ilk], p[:, -1]), vur
n = len(u) * R
for dunya, mu in (("A: etki her gün aynı", np.full(n, .25)),
                  ("B: günlerin %70'i +0,60, %30'u -0,57", np.where(rng.random(n) < .7, .60, -.567))):
    p = yollar(mu); sat = [satir("stop yok", p[:, -1], np.zeros(n, bool))]
    for k in u:
        s = np.repeat(u[k].to_numpy(), R).astype("f4")[:, None]
        sat.append(satir(k, *cik(p, p <= -s)))
    s = np.repeat(u["geçilen sınır"].to_numpy(), R).astype("f4")[:, None]
    ic = p <= -s
    c = np.cumsum(ic, 1); son30 = c.copy(); son30[:, 30:] -= c[:, :-30]
    v = (son30 >= 15) & ic; v[:, :29] = False
    sat.append(satir("30 dk çoğunluğu yine içeride", *cik(p, v)))
    print("\n" + dunya); print(pd.DataFrame(sat, columns=["çıkış", "vurulma", "ort", "Sharpe", "en kötü %1"]).round(2).to_string(index=False))
