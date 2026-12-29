"""D032: "geçilen sınır, 10 dakika" çıkışı 10 dakika dolmadan ne sıklıkta vuruyor? (2019-2025)
Sınanan hâli: son 10 kapanışın en az 5'i içeride ve son kapanış içeride; girişten 5 dakika sonra da olabilir.
Karşılaştırma: aynı şart, ama ilk bakış 10 kapanış dolunca. 5/3 işlemlerinde yalnızca zamanlama sayılır, kazanç yazılmaz."""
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
y5, _ = V.pencere_tablosu(b, tam, 5)
gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
cog = pd.Series(np.select([d["ust_dk"] >= 15, d["alt_dk"] >= 15], [1, -1], 0), index=d.index)
ana = d["buyuk"] & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna()
bes = d["buyuk"] & (cog != 0) & ~ana & (y5["yon"] == cog) & (V.uzaklik(y5) >= 0.58) & f["sigma"].notna()


def cikislar(m, tam10: bool):
    fi, dk = [], []
    for g in d.index[m]:
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        _, _, _, c, son = S.izgara(gr[d.at[g, "kontrat"]], t0, t2)
        gi, y = f.at[g, "giris"], int(cog[g])
        sin = d.at[g, "tepe"] if y == 1 else d.at[g, "dip"]
        ic = np.nan_to_num(np.log(c / gi) * y) <= -np.log(gi / sin) * y
        k = np.cumsum(ic); q = k.copy(); q[10:] -= k[:-10]
        v = (q >= 5) & ic
        if tam10:
            v[:9] = False
        i = int(v.argmax()) if v.any() else -1
        fi.append(son[i] if i >= 0 else np.nan); dk.append(i)
    return pd.Series(fi, index=d.index[m]), pd.Series(dk, index=d.index[m])


yil = len(d) / A.GUN_YIL
for ad, t in (("sınanan (5 dakikada da olabilir)", False), ("tam 10 dakika bekleyen", True)):
    fi, dk = cikislar(ana, t)
    br, ma, _ = S.getiri(fi.to_frame("c"), d[ana], f[ana])
    x = (br - ma)["c"] / f["sigma"][ana]
    print(f"ana işlemler, {ad}: çıkan {int((dk >= 0).sum())}/{len(dk)}, ilk 10 dakika dolmadan {int(((dk >= 0) & (dk < 9)).sum())}, Sharpe {A.karar(x, yil)['sharpe_etkin']:.2f}")
    _, dk = cikislar(bes, t)
    ice = (d["yon"] == 0)[bes]
    for ne, m in (("10:00'da içeride", ice), ("10:00'da dışarıda", ~ice)):
        z = dk[m]
        print(f"   5/3, {ne}: {len(z)} işlem, 10:06'da çıkan {int((z == 4).sum())}, 10:11'e kadar çıkan {int(((z >= 0) & (z <= 9)).sum())}, sonra çıkan {int((z > 9).sum())}, 15:30'a kalan {int((z < 0).sum())}")
