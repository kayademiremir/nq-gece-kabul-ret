"""D023: aynı 16 çıkış düşüş gözüyle (kullanıcının isteği, D022 sonucundan sonra; rapor).

Tutarlar bugünkü 1 MNQ ile: her günün net yüzdesi x 45.600 $. Gün içi düşüş, işlem açıkken görülen en kötü fiyatı da sayar.
Karıştırma: 186 işlemden yerine koyarak çekiliş; bütün çıkışlar aynı çekilişle, fark eşlenik.
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import stop_platosu as S
import versiyon2 as V

DOLAR, R = 45600.0, 4000


def dusus(n, m):
    """n: işlem sonu, m: işlem içi en kötü (ikisi de girişe göre). Son eksen aday, sondan ikinci sıra."""
    e = n.cumsum(-2); once = e - n
    tepe = np.maximum(np.maximum.accumulate(once, -2), 0)
    return (tepe - np.minimum(once + m, e)).max(-2), (tepe - e).max(-2)


if __name__ == "__main__":
    # el hesabı: tepe 10; ikinci işlemden sonra 5, üçüncüde içeride 5-6=-1 (düşüş 11), kapanışta 1 (düşüş 9)
    q = dusus(np.array([[10.], [-5.], [-4.], [20.]]), np.array([[-1.], [-8.], [-6.], [-3.]]))
    assert q[0][0] == 11 and q[1][0] == 9, q
    no = sys.argv[1]
    d, f, _ = A.girdiler(no)
    b = V.barlar(no)
    gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
    m = d["buyuk"] & (d["yon"] != 0) & f["sigma"].notna() & (V.uzaklik(d) >= V.SINIR)
    d, f = d[m], f[m]
    sin, ob = ((d["tepe"].where(d["yon"] == s, d["dip"])) for s in (1, -1))
    u = pd.DataFrame({k: np.log(f["giris"] / v) * d["yon"] for k, v in (("sınır", sin), ("orta", np.sqrt(sin * ob)), ("öbür uç", ob))})
    fi, dk = S.hepsi(gr, d, f, u)
    br, ma, _ = S.getiri(fi, d, f)
    ad = [S.YOK] + S.adaylar()
    net = (br - ma)[ad] * DOLAR
    dk[S.YOK] = -1
    ic = {}                                              # işlem açıkken en kötü fiyat (net, maliyet dahil)
    for g, r in d.iterrows():
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        o, h, l, c, _s = S.izgara(gr[r["kontrat"]], t0, t2)
        kt = np.minimum.accumulate(np.log((l if r["yon"] == 1 else h) / f.at[g, "giris"]) * r["yon"])
        # oynaklık stopunda vurduğu dakika seviyeden çıkılır: önceki dakikaların en kötüsü ile çıkışın kendisi
        ic[g] = [kt[-1] if i < 0 else (kt[i - 1] if i else 0.0) if "sigma" in a else kt[i] for a, i in dk.loc[g, ad].items()]
    ic = np.minimum((pd.DataFrame(ic, index=ad).T - ma[ad]).to_numpy() * DOLAR, net.to_numpy())
    n = net.to_numpy()
    gi, ka = dusus(n, ic)
    rng = np.random.default_rng(5)
    def cek(k):
        ix = rng.integers(0, len(n), (R, k)); return dusus(n[ix], ic[ix])[0]
    y1, y7 = cek(27), cek(len(n))
    t = pd.DataFrame({"yıllık net $": n.sum(0) / (len(n) / 27.1), "en kötü gün (içi) $": ic.min(0), "gerçekleşen düşüş, kapanış": ka, "gerçekleşen, gün içi": gi,
                      "7 yıl tipik": np.median(y7, 0), "7 yıl kötü %5": np.quantile(y7, .95, axis=0), "1 yıl tipik": np.median(y1, 0),
                      "1 yıl kötü %5": np.quantile(y1, .95, axis=0), "1 yılda >2.500$": (y1 > 2500).mean(0),
                      "stopsuzdan küçük olma (7y)": (y7 < y7[:, :1]).mean(0)}, index=ad)
    t["yıllık net / 7y tipik düşüş"] = t["yıllık net $"] / t["7 yıl tipik"]
    pd.set_option("display.width", 250); print(t.round(2).to_string())
    fark = y7 - y7[:, :1]
    print("\n7 yıllık düşüş farkı $ (stoplu - stopsuz): medyan, %5, %95")
    print(pd.DataFrame(np.quantile(fark, [.5, .05, .95], axis=0).T, index=ad, columns=["medyan", "%5", "%95"]).round(0).to_string())
    z = n[rng.integers(0, len(n), (R, len(n)))].sum(1) / (len(n) / 27.1)
    print("\nyıllık net $ farkı: medyan, %5, %95")
    print(pd.DataFrame(np.quantile(z - z[:, :1], [.5, .05, .95], axis=0).T, index=ad, columns=["medyan", "%5", "%95"]).round(0).to_string())
    e = net[S.YOK].cumsum(); k = (e.cummax() - e).idxmax(); print("\nstopsuz en derin düşüşün dibi:", k, "tepesi:", e[:k].idxmax())
