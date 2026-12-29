"""D033: gece büyüklüğü platosu, versiyon 2 ile (2019-2025; rapor, kural değişmez).

Ölçü: |gece| / önceki 20 gecenin ortancası. Kesim, bütün gecelerin bu orandaki dağılımından (kazanca bakılmaz),
uzaklık şartındaki 0,70 gibi. Kural bugün oran > 1 (ortanca). Çıkışlı: geçilen sınır, tam 10 dakika.
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import stop_platosu as S
import versiyon2 as V

no = sys.argv[1]
d, f, tam = A.girdiler(no)
b = V.barlar(no)
gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
yil = len(d) / A.GUN_YIL
m = (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna()
e, h = d[m], f[m]
fi = []
for g, r in e.iterrows():
    t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
    _, _, _, c, son = S.izgara(gr[r["kontrat"]], t0, t2)
    sin = r["tepe"] if r["yon"] == 1 else r["dip"]
    fi.append(S.cikis_tutunma(c, son, h.at[g, "giris"], int(r["yon"]), np.log(h.at[g, "giris"] / sin) * r["yon"], 10, tam=True)[0])
br, ma, _ = S.getiri(pd.DataFrame({"çıkışlı": fi}, index=e.index), e, h)
net = br - ma; x = net.div(h["sigma"], axis=0)
o = d["oran"]
print("bütün gecelerde oranın dilimleri:", {q: round(o.quantile(q), 2) for q in (.17, .25, .33, .42, .5, .67, .75)})
kes = {"0": 0.0, **{a: o.quantile(q) for a, q in (("1/6", 1 / 6), ("1/4", .25), ("1/3", 1 / 3), ("5/12", 5 / 12))}, "ortanca (kural)": 1.0, "7/12": o.quantile(7 / 12), "2/3": o.quantile(2 / 3), "3/4": o.quantile(.75)}
sat = []
for a, c in kes.items():
    k = e["oran"] > c
    s1, s2 = (A.karar(x[q][k], yil) for q in (S.YOK, "çıkışlı"))
    sat.append((a, c, int(k.sum()), k.sum() / yil, net[S.YOK][k].mean() * 1e4, s1["sharpe_etkin"], net["çıkışlı"][k].mean() * 1e4, s2["sharpe_etkin"]))
print("\nATILAN KÜÇÜK GECE PAYI (hepsinde uzaklık şartı var)")
print(pd.DataFrame(sat, columns=["atılan", "oran sınırı", "işlem", "yılda", "stopsuz bp", "stopsuz Sharpe", "çıkışlı bp", "çıkışlı Sharpe"]).round(2).to_string(index=False))
al = o.quantile(1 / 3)
gp = pd.cut(e["oran"], [0, al, 1.0, o.quantile(2 / 3), np.inf], labels=["en küçük 1/3", "1/3 - ortanca (attığımız)", "ortanca - 2/3", "en büyük 1/3"])
print("\nDİLİMLER (ölçekli net ortalama ± hata)")
for a in gp.cat.categories:
    k = gp == a
    print(f"{a}: {int(k.sum())} işlem | " + " | ".join(f"{q}: {x[q][k].mean():+.3f} ± {x[q][k].std(ddof=1) / np.sqrt(k.sum()):.3f}, {net[q][k].mean() * 1e4:.1f} bp" for q in (S.YOK, "çıkışlı")))
k = gp == "1/3 - ortanca (attığımız)"
print("attığımız dilim, yıllar (stopsuz bp, işlem):", {y: (round(net[S.YOK][k][[g.year == y for g in e.index[k]]].mean() * 1e4), int(sum(g.year == y for g in e.index[k]))) for y in range(2019, 2026)})
