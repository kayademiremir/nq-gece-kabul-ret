"""D025: risk çıkışının 2010-2018 şartı (tipik düşüş en az %10 küçülür, Sharpe en çok 0,10 düşer) ne kadar ayırt edici?
Uydurma yollar, 230'ar işlem; gerçek veriden yalnızca giriş anındaki uzaklıklar. İşlem sonucuna bakılmaz."""
import sys
from multiprocessing import Pool

import numpy as np

N, R, T, ORT, STD = 230, 240, 329, 0.25, 1.17
DUNYA = {"A: her gün aynı": (ORT, 1.0, 0.0), "B: %30'u ters": (.60, .7, 0.0), "C: %40'ı ters": (.85, .6, 0.0),
         "D: her gün aynı, geri çekilme sık": (ORT, 1.0, .03)}


def dunya(z):
    ad, u, tohum = z
    import stop_dusus as D
    a, pay, oy = DUNYA[ad]
    rng = np.random.default_rng(tohum); s = rng.choice(u, N * R).astype("f4")
    kotu = (ORT - pay * a) / (1 - pay) if pay < 1 else 0.0
    mu = np.where(rng.random(N * R) < pay, a, kotu)
    g = np.sqrt((STD ** 2 - mu.var()) * (1 - oy) / (2 * T))
    p = (rng.standard_t(4, (N * R, T)).astype("f4") * np.float32(g) + (mu / T)[:, None].astype("f4")).cumsum(1)
    if oy:
        f = .5 ** (1 / 45); e = rng.standard_normal((N * R, T)).astype("f4") * np.float32(STD * np.sqrt(oy * (1 - f * f)))
        for i in range(1, T):
            e[:, i] += f * e[:, i - 1]
        p += e
    ic = p <= -s[:, None]; c = np.cumsum(ic, 1, dtype="i2"); q = c.copy(); q[:, 10:] -= c[:, :-10]
    v = (q >= 5) & ic; vur, ilk = v.any(1), v.argmax(1); j = np.arange(N * R)
    dip = np.minimum.accumulate(p, 1)
    n = np.stack([p[:, -1], np.where(vur, p[j, ilk], p[:, -1])], 1).reshape(R, N, 2)
    m = np.minimum(np.stack([dip[:, -1], np.where(vur, dip[j, ilk], dip[:, -1])], 1).reshape(R, N, 2), n)
    sr = n.mean(1) / n.std(1, ddof=1) * np.sqrt(27)
    dd = np.empty((R, 2))
    for r in range(R):
        ix = rng.integers(0, N, (400, N)); dd[r] = np.median(D.dusus(n[r][ix], m[r][ix])[0], 0)
    k = 1 - dd[:, 1] / dd[:, 0]; kay = sr[:, 0] - sr[:, 1]
    return (f"{ad}: vurulma {vur.mean():.2f}, Sharpe farkı {-kay.mean():+.2f}, düşüş küçülmesi {k.mean():+.2f} | "
            f"şartı geçme {((k >= .10) & (kay <= .10)).mean():.2f} (yalnız düşüş {(k >= .10).mean():.2f}, yalnız Sharpe {(kay <= .10).mean():.2f}) | "
            f"stopsuz taban 0,50'yi geçme {(sr[:, 0] >= .5).mean():.2f}")


if __name__ == "__main__":
    import pandas as pd
    import ana_test as A
    import versiyon2 as V
    d, f, _ = A.girdiler(sys.argv[1])
    m = d["buyuk"] & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna()
    d, f = d[m], f.loc[m, ["giris", "sigma"]]
    sin = d["tepe"].where(d["yon"] == 1, d["dip"])
    u = (np.log(f["giris"] / sin) * d["yon"] / f["sigma"]).to_numpy()
    with Pool(4) as h:
        print("\n".join(h.map(dunya, [(k, u, 31 + i) for i, k in enumerate(DUNYA)])))
