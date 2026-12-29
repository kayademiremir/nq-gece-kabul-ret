"""D021: 186 işlemle stop platosundan en iyiyi seçmek işe yarar mı? Uydurma yollar; gerçek sonuca bakılmaz.

Gerçek veriden yalnızca giriş anındaki uzaklıklar gelir (sigma birimi). Her uydurma deneme 186 işlemdir.
Bütün dünyalarda işlem ortalaması 0,25 sigma ve toplam std 1,17; stopsuz Sharpe aynı.
"""
import sys

import numpy as np
import pandas as pd

import ana_test as A
import versiyon2 as V

d, f, _ = A.girdiler(sys.argv[1])
m = d["buyuk"] & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna()
d, f = d[m], f.loc[m, ["giris", "sigma"]]
y = d["yon"]
sinir = pd.Series(np.where(y == 1, d["tepe"], d["dip"]), index=d.index)
obur = pd.Series(np.where(y == 1, d["dip"], d["tepe"]), index=d.index)
u = {k: (np.log(f["giris"] / v) * y / f["sigma"]).to_numpy() for k, v in
     {"sınır": sinir, "orta": np.sqrt(sinir * obur), "öbür uç": obur}.items()}
N, R, T, ORT, STD = len(d), 400, 329, 0.25, 1.17
rng = np.random.default_rng(21)
YIL = np.sqrt(27)


def dokun(p, s):
    return p <= -np.broadcast_to(np.asarray(s, "f4"), (N,)).repeat(R)[:, None]


def tutun(p, s, w=30):
    """Son w dakikanın en az yarısı seviyenin ötesinde ve fiyat hâlâ ötede."""
    ic = dokun(p, s)
    c = np.cumsum(ic, 1, dtype="i2"); q = c.copy(); q[:, w:] -= c[:, :-w]
    return (q * 2 >= w) & ic


def cik(p, v):
    vur, ilk = v.any(1), v.argmax(1)
    return np.where(vur, p[np.arange(len(p)), ilk], p[:, -1]).reshape(N, R), vur.mean()


PAY = float(sys.argv[3]) if len(sys.argv) > 3 else .03   # .03: dakikalık oynaklık günlüğün 1,3 katı varyans; .25 aşırı


def geri_donen(n, pay=PAY, yari=45):
    """Toplam gün içi varyansın `pay` kadarı kalıcı değil: `yari` dakikada yarısı geri alınan savrulma."""
    f = .5 ** (1 / yari); e = rng.standard_normal((n, T)).astype("f4") * np.float32(np.sqrt(pay * (1 - f * f)))
    for i in range(1, T):
        e[:, i] += f * e[:, i - 1]
    return e * np.float32(STD)


for ad, a, pay in (("A: her gün aynı", 0.0, 1.0), ("D: her gün aynı, savrulmanın bir kısmı geri alınıyor", 0.0, 1.0), ("B: %30'u ters (-0,57)", 0.60, .7), ("C: %40'ı ters (-0,65)", 0.85, .6)):
    if len(sys.argv) > 2 and ad[0] not in sys.argv[2]:
        continue
    a = a or ORT
    kotu = (ORT - pay * a) / (1 - pay) if pay < 1 else 0.0
    mu = np.where(rng.random(N * R) < pay, a, kotu)
    g = np.sqrt(STD ** 2 - mu.var())
    p = rng.standard_t(4, (N * R, T)).astype("f4") * np.float32(g / np.sqrt(2 * T))
    p += (mu / T)[:, None].astype("f4"); p = p.cumsum(1)
    if ad[0] == "D":
        p = (p - p.mean(0)) * np.float32(np.sqrt(1 - PAY)) + p.mean(0) + geri_donen(N * R)
    ad_v = {"stop yok": np.zeros((N * R, 1), bool)}
    r, vur = {"stop yok": p[:, -1].reshape(N, R)}, {"stop yok": 0.0}
    for k in (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0):
        r[f"{k} sigma"], vur[f"{k} sigma"] = cik(p, dokun(p, k))
    for k, s in u.items():
        r[f"{k}: dokunma"], vur[f"{k}: dokunma"] = cik(p, dokun(p, s))
        for w in (10, 30, 60):
            r[f"{k}: {w} dk yarısı"], vur[f"{k}: {w} dk yarısı"] = cik(p, tutun(p, s, w))
    r["orta 30 dk + 2,5 sigma"], vur["orta 30 dk + 2,5 sigma"] = cik(p, tutun(p, u["orta"]) | dokun(p, 2.5))
    sr = pd.DataFrame({k: x.mean(0) / x.std(0, ddof=1) * YIL for k, x in r.items()})      # uydurma deneme başına
    ger = pd.Series({k: x.mean() / x.std() * YIL for k, x in r.items()})                   # gerçek değer
    o = pd.DataFrame({"vurulma": vur, "gerçek Sharpe": ger, "fark": ger - ger["stop yok"],
                      "186 işlemde farkın std'si": sr.sub(sr["stop yok"], axis=0).std(),
                      "en kötü %1": {k: np.quantile(x, .01) for k, x in r.items()}})
    print("\n" + ad); print(o.round(2).to_string())
    sg = [k for k in r if k.endswith("sigma") and "orta" not in k]
    aile = ["stop yok"] + sg[::-1]
    duz = sr[aile].T.rolling(3, center=True, min_periods=2).mean().T                       # komşularıyla ortalama
    teori = ["orta: 30 dk yarısı", "öbür uç: dokunma"]
    genis = pd.concat([duz, sr[teori]], axis=1)
    en = duz[sg].idxmax(axis=1)
    # Önerilen kural: iki plato (oynaklık stopu; teori çıkışı = seviye x süre), her nokta komşularıyla ortalanır
    sv, sr_ = ["sınır", "orta", "öbür uç"], (10, 30, 60)
    td = pd.DataFrame({f"{s}: {w} dk yarısı": sr[[f"{sv[x]}: {sr_[z]} dk yarısı" for x in range(3) for z in range(3)
                       if abs(x - i) + abs(z - j) <= 1]].mean(axis=1) for i, s in enumerate(sv) for j, w in enumerate(sr_)})
    iki = pd.concat([duz[sg], td], axis=1)
    kural = iki.idxmax(axis=1).where(iki.max(axis=1) - sr["stop yok"] >= .10, "stop yok")
    for ne, sec in (("en iyi tek nokta", sr[aile].idxmax(axis=1)), ("komşularıyla en iyi", duz.idxmax(axis=1)),
                    ("komşularıyla en iyi, teori çıkışları dahil", genis.idxmax(axis=1)),
                    ("komşularıyla en iyi, ama en az +0,10 ise", en.where(duz.max(axis=1) - sr["stop yok"] >= .10, "stop yok")),
                    ("iki plato, en az +0,10", kural), ("hepsinden en iyi", sr.idxmax(axis=1))):
        gel = np.array([sr.at[i, k] - sr.at[i, "stop yok"] for i, k in sec.items()])
        print(f"{ne}: geliştirmede {gel.mean():+.2f}, gerçekte {(ger[sec].to_numpy() - ger['stop yok']).mean():+.2f}, stopsuz kalma payı {(sec == 'stop yok').mean():.2f}")
