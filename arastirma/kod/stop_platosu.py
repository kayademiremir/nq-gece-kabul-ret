"""Stop platosu ve seçim (ön kayıt eki 3).

stop_platosu.py sina                 kodu uydurma barlarda, ayrı yazılmış bir döngüyle karşılaştırır
stop_platosu.py calistir <deneme>    2019-2025, versiyon 2 işlemleri; seçim ve ortak eşik
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import versiyon2 as V

KATLAR = (1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0)
SEVIYE, SURE = ("sınır", "orta", "öbür uç"), (10, 30, 60)
T, FARK, YOK = 329, 0.10, "stop yok"                    # 10:01 ... 15:29


def izgara(z: pd.DataFrame, t0, t2):
    """10:01-15:29 dakika ızgarası. Boş dakikada fiyat son kapanışta kalır; `sonraki` her dakika
    için ondan sonraki ilk gerçek barın açılışıdır (15:30 barı dahil)."""
    ix = pd.date_range(t0, t2, freq="1min")
    w = z.reindex(ix)
    c = w["close"].ffill()
    o, h, l = (w[k].fillna(c.shift(1)).to_numpy(float) for k in ("open", "high", "low"))
    return o[:T], h[:T], l[:T], c.to_numpy(float)[:T], w["open"].bfill().to_numpy(float)[1:T + 1]


def cikis_oynaklik(o, h, l, giris, yon, s, tick=A.TICK):
    """Bekleyen stop emri: girişten s (log) uzakta, tick'e uzak yöne yuvarlanır. Açılış seviyeyi
    geçmişse açılıştan dolar. Dönüş: çıkış fiyatı ya da nan, dakika."""
    sev = giris * np.exp(-yon * s)
    sev = np.floor(sev / tick) * tick if yon == 1 else np.ceil(sev / tick) * tick
    v = (l <= sev) if yon == 1 else (h >= sev)
    if not v.any():
        return np.nan, -1
    i = int(v.argmax())
    return (min(sev, o[i]) if yon == 1 else max(sev, o[i])), i


def cikis_tutunma(c, sonraki, giris, yon, s, w, tam=False):
    """Girişten sonraki son w dakikanın en az yarısı seviyenin ötesinde ve son kapanış ötede:
    sonraki barın açılışında çık. s: seviyenin girişten log uzaklığı. tam: ilk bakış w kapanış dolunca (D032)."""
    # 1e-12: kapanış tam seviyedeyse yuvarlama yüzünden bazen içeride, bazen dışarıda sayılıyordu (denetim N002)
    ic = np.nan_to_num(np.log(c / giris) * yon, nan=0.0) <= -s + 1e-12
    k = np.cumsum(ic); q = k.copy(); q[w:] -= k[:-w]
    v = (q * 2 >= w) & ic
    if tam:
        v[:w - 1] = False
    if not v.any():
        return np.nan, -1
    i = int(v.argmax())
    return sonraki[i], i


def adaylar():
    return [f"{k} sigma" for k in KATLAR] + [f"{s}: {w} dk" for s in SEVIYE for w in SURE]


def sec(sr: pd.Series) -> tuple[str, pd.Series]:
    """Her nokta plato komşularıyla ortalanır; en iyisi stopsuzdan en az FARK iyiyse seçilir."""
    aile = [YOK] + [f"{k} sigma" for k in KATLAR[::-1]]
    d = sr[aile].rolling(3, center=True, min_periods=2).mean().drop(YOK)
    t = {f"{s}: {w} dk": np.mean([sr[f"{SEVIYE[x]}: {SURE[z]} dk"] for x in range(3) for z in range(3)
                                  if abs(x - i) + abs(z - j) <= 1]) for i, s in enumerate(SEVIYE) for j, w in enumerate(SURE)}
    d = pd.concat([d, pd.Series(t)])
    return (d.idxmax() if d.max() - sr[YOK] >= FARK else YOK), d


def hepsi(gr, d, f, u, ters=False):
    """Bütün adayların çıkış fiyatı ve dakikası. ters=True: aynı uzaklıklarla karşı yön (boş dağılım)."""
    fi = {k: [] for k in adaylar()}; dk = {k: [] for k in fi}
    for g, r in d.iterrows():
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        o, h, l, c, son = izgara(gr[r["kontrat"]], t0, t2)
        y, gi, sg = int(-r["yon"] if ters else r["yon"]), f.at[g, "giris"], f.at[g, "sigma"]
        for k in KATLAR:
            a, i = cikis_oynaklik(o, h, l, gi, y, k * sg); fi[f"{k} sigma"].append(a); dk[f"{k} sigma"].append(i)
        for s in SEVIYE:
            for w in SURE:
                a, i = cikis_tutunma(c, son, gi, y, u.at[g, s], w); fi[f"{s}: {w} dk"].append(a); dk[f"{s}: {w} dk"].append(i)
    return pd.DataFrame(fi, index=d.index), pd.DataFrame(dk, index=d.index)


def getiri(fi, d, f, ters=False):
    """Brüt log getiri ve maliyet. Erken çıkışta spread, giriş ve çıkış ölçümünün büyüğü."""
    y = -d["yon"] if ters else d["yon"]
    fi = fi.assign(**{YOK: np.nan})
    er = fi.notna()
    p = fi.apply(lambda k: k.fillna(f["cikis"]))
    b = np.log(p.div(f["giris"], axis=0)).mul(y, axis=0)
    gen = f[["sp_gir", "sp_cik"]].max(axis=1)
    sp = er.apply(lambda k: pd.Series(np.where(k, gen, f["sp_cik"]), index=k.index))
    m = (sp / 2 * A.TICK / p).add((f["sp_gir"] / 2 + (f["ucret"] if "ucret" in f else A.UCRET_TICK)) * A.TICK / f["giris"], axis=0)
    return b, m, er


def main(no: str) -> None:
    d, f, _ = A.girdiler(no)
    yil = len(d) / A.GUN_YIL
    b = V.barlar(no)
    gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
    ana = d["buyuk"] & (d["yon"] != 0) & f["sigma"].notna()
    bir = A.getiriler(d, f, d["yon"].where(d["buyuk"], 0))
    m = ana & (V.uzaklik(d) >= V.SINIR)
    d, f = d[m], f[m]
    sin, ob = ((d["tepe"].where(d["yon"] == s, d["dip"])) for s in (1, -1))
    u = pd.DataFrame({k: np.log(f["giris"] / v) * d["yon"] for k, v in (("sınır", sin), ("orta", np.sqrt(sin * ob)), ("öbür uç", ob))})
    fi, dk = hepsi(gr, d, f, u)
    br, ma, er = getiri(fi, d, f)
    net = br - ma
    x = net.div(f["sigma"], axis=0)
    eski = pd.read_parquet(f"{sys.path[0]}/../seriler/D014.parquet")
    print("işlem", len(d), "| stopsuz sütun D014 ile en büyük fark:", float(np.abs(eski["net"].to_numpy() - net[YOK].to_numpy()).max()))
    k = {a: A.karar(x[a], yil) for a in x}
    sr = pd.Series({a: k[a]["sharpe_yil"] for a in x})
    secilen, duz = sec(sr)

    # Ortak eşik: ana kural, versiyon 2 ve 16 çıkış. İşlem yönü rastgele; karşı yön aynı uzaklıklarla yeniden hesaplanır.
    ft, _ = hepsi(gr, d, f, u, ters=True)
    bt = getiri(ft, d, f, ters=True)[0].div(f["sigma"], axis=0)[x.columns].to_numpy()
    bd = br.div(f["sigma"], axis=0).to_numpy()
    v1 = bir["olcekli_brut"].to_numpy(); ic = bir.index.isin(d.index)
    rng = np.random.default_rng(1); enb = np.empty(10000)
    z = lambda q: q.mean(0) / q.std(0, ddof=1) * np.sqrt(len(q))
    for i in range(len(enb)):
        s = rng.random(len(v1)) < .5
        enb[i] = max(z(np.where(s, v1, -v1)), z(np.where(s[ic][:, None], bd, bt)).max())
    esik = float(np.quantile(enb, .95))

    fark = x.sub(x[YOK], axis=0)
    t = pd.DataFrame({"erken çıkış": er.mean(), "net bp": net.mean() * 1e4, "Sharpe": sr, "komşularla": duz.reindex(sr.index),
                      "fark (sigma)": fark.mean(), "hata": fark.std(ddof=1) / np.sqrt(len(x)), "z": pd.Series({a: k[a]["z"] for a in x}),
                      "en kötü gün %": net.min() * 100, "en kötü sigma": x.min(),
                      "en derin düşüş %": (net.cumsum() - net.cumsum().cummax()).min() * 100})
    print(t.loc[[YOK] + adaylar()].round(3).to_string())
    print(f"\nSEÇİLEN: {secilen} | komşularla {duz.max():.2f} ({duz.idxmax()}), stopsuz {sr[YOK]:.2f}, gereken fark {FARK}")
    print(f"ortak eşik (18 aday) {esik:.3f} | seçilenin z'si {k[secilen]['z']:.3f}, geçti {k[secilen]['z'] >= esik}")
    a = duz.idxmax()                                    # seçilse de seçilmese de platonun en iyisi
    e = er[a]
    print(f"\n{a}: erken çıkan {int(e.sum())} işlem; çıkmasaydı ortalama {net[YOK][e].mean() * 1e4:.0f} bp, çıkınca {net[a][e].mean() * 1e4:.0f} bp;"
          f" sonunda kazanacak olan {int((net[YOK][e] > 0).sum())}; çıkış dakikası medyan {dk[a][e].median():.0f}")
    print(pd.DataFrame({"stopsuz bp": net[YOK], "stoplu bp": net[a], "erken": e * 1e-4}).groupby([g.year for g in d.index]).agg(
        {"stopsuz bp": "mean", "stoplu bp": "mean", "erken": "sum"}).mul(1e4).round(1).to_string())
    print("en iyi 5 çıkınca net bp:", {q: round(net[q].sort_values().iloc[:-5].mean() * 1e4, 1) for q in (YOK, a)})
    ek = net[a] - e * 2 * A.TICK / f["giris"]
    print("erken çıkışta 2 tick ek kayma ile Sharpe:", round(A.karar(ek / f["sigma"], yil)["sharpe_yil"], 2))
    if len(sys.argv) > 3:
        pd.DataFrame({"net": net[secilen], "olcekli": x[secilen], "yon": d["yon"]}).set_index(
            pd.to_datetime([str(g) for g in d.index]).rename("gun")).to_parquet(sys.argv[3])


def sina() -> None:
    """Aynı tanımı düz Python döngüsüyle yeniden yazar ve 4000 uydurma günde karşılaştırır."""
    rng = np.random.default_rng(3); hata = 0; vur = 0
    for n in range(4000):
        t0 = pd.Timestamp("2024-01-02 15:01", tz="UTC"); ix = pd.date_range(t0, periods=T + 1, freq="1min")
        ad = np.round(rng.standard_t(4, (T + 1, 4)).cumsum(0) * 0 + rng.standard_t(4, (T + 1, 4)) * 4) * .25
        c = 20000 + ad[:, 0].cumsum() * 4; o = np.r_[20000, c[:-1]] + ad[:, 1]; o[0] = 20000
        z = pd.DataFrame({"open": o, "high": np.maximum(o, c) + abs(ad[:, 2]), "low": np.minimum(o, c) - abs(ad[:, 3]), "close": c}, index=ix)
        if n % 4 == 0:                                  # boş dakikalar
            z = z.drop(z.index[1 + rng.choice(T - 2, 40, replace=False)])
        yon, s, w = (1 if n % 2 else -1), rng.uniform(.0005, .01), SURE[n % 3]
        g = izgara(z, ix[0], ix[-1])
        a = (cikis_oynaklik(g[0], g[1], g[2], 20000.0, yon, s)[0], cikis_tutunma(g[3], g[4], 20000.0, yon, s, w)[0])
        sev, r1, r2, ks, son = 20000 * np.exp(-yon * s), None, None, [], 20000.0
        sev1 = (np.floor(sev * 4) if yon == 1 else np.ceil(sev * 4)) / 4
        for i in range(T):
            var = ix[i] in z.index
            if var:
                q = z.loc[ix[i]]; son = q["close"]
                if r1 is None and ((yon == 1 and q["low"] <= sev1) or (yon == -1 and q["high"] >= sev1)):
                    r1 = min(sev1, q["open"]) if yon == 1 else max(sev1, q["open"])
            ks.append(son <= sev if yon == 1 else son >= sev)
            if r2 is None and ks[-1] and 2 * sum(ks[-w:]) >= w:
                r2 = z.loc[z.index > ix[i], "open"].iloc[0]
        b = tuple(np.nan if r is None else r for r in (r1, r2))
        hata += not np.allclose(a, b, equal_nan=True); vur += np.isfinite(b).sum()
    print("uydurma gün 4000, çıkış", vur, ", uyuşmayan", hata)
    s = pd.Series(1.0, index=[YOK] + adaylar()); s["1.5 sigma"] = 1.5
    print("tek sivri nokta:", sec(s)[0], end=" | "); s[["1.25 sigma", "1.75 sigma"]] = 1.3; print("geniş tepe:", sec(s)[0], end=" | ")
    print("düz:", sec(pd.Series(1.0, index=s.index))[0])


if __name__ == "__main__":
    sina() if sys.argv[1] == "sina" else main(sys.argv[2])
