"""Ana test ve önceden yazılmış karşılaştırmalar (ön kayıt §6-7).

Karar: oynaklığa bölünmüş net getiri, tek yönlü %5. Geri kalan her şey rapordur.
Kullanım: ana_test.py <test denemesi> <mekanizma denemesi>
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from cekirdek import istatistik, veri

GIR = "ABD_Endeks/01_GeceKabulRet"
TICK, UCRET_TICK, GUN_YIL, Z = 0.25, 3.8, 251.0, 1.645


def getiriler(d: pd.DataFrame, f: pd.DataFrame, yon: pd.Series, ucret: float = UCRET_TICK) -> pd.DataFrame:
    """yon != 0 olan günlerin brüt ve net getirisi: log, ve giriş anındaki sigma'ya bölünmüş."""
    m = (yon != 0) & f["sigma"].notna() & f["giris"].notna()
    f, y = f[m], yon[m]
    ucret = f["ucret"] if "ucret" in f else ucret
    brut = y * np.log(f["cikis"] / f["giris"])
    mal = (f["sp_gir"] / 2 + ucret) * TICK / f["giris"] + f["sp_cik"] / 2 * TICK / f["cikis"]
    return pd.DataFrame({"yon": y, "brut": brut, "maliyet": mal, "net": brut - mal,
                         "sigma": f["sigma"], "olcekli": (brut - mal) / f["sigma"], "olcekli_brut": brut / f["sigma"]})


def karar(x, yil: float) -> dict:
    """Tek yönlü z ve yıllık Sharpe. Gözlem sayısı etkin n (satır sayısını aşamaz)."""
    x = np.asarray(x, float)
    n = min(len(x), istatistik.etkin_n(x))
    s = istatistik.sharpe(x)
    return {"n": len(x), "etkin_n": round(n, 1), "z": s * np.sqrt(n), "sharpe_yil": s * np.sqrt(len(x) / yil),
            "sharpe_etkin": s * np.sqrt(n / yil),   # etkin gözlemle (Metodoloji §4.3); OOS kararı bununla
            "gecti": bool(s * np.sqrt(n) >= Z)}


def ek_kayma(t: pd.DataFrame, yil: float, hedef: float) -> float:
    """Net yıllık Sharpe'ı (ölçekli) hedefe düşüren işlem başına ek kayma, baz puan."""
    a, b = 0.0, 0.05
    s = lambda k: istatistik.sharpe((t["net"] - k) / t["sigma"]) * np.sqrt(len(t) / yil) - hedef
    if s(0.0) <= 0:
        return 0.0
    for _ in range(60):
        o = (a + b) / 2
        a, b = (o, b) if s(o) > 0 else (a, o)
    return a * 1e4


def ozet(ad: str, t: pd.DataFrame) -> dict:
    o = t["olcekli"]
    return {"grup": ad, "n": len(t), "net_bp": t["net"].mean() * 1e4, "medyan_bp": t["net"].median() * 1e4,
            "brut_bp": t["brut"].mean() * 1e4, "olcekli_ort": o.mean(), "std_hata": o.std(ddof=1) / np.sqrt(max(len(o), 1)),
            "isabet": (t["net"] > 0).mean()}


def girdiler(kim) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Eşiği oluşmuş günler, onların fiyatları ve ısınma dahil tam tablo."""
    tam = veri.turet_oku(GIR, kim, "gunler_tam_2019_2025")
    f = veri.turet_oku(GIR, kim, "islem_girdisi_tam_2019_2025")
    m = tam["esik"].notna()
    return tam[m], f[m], tam


def main(test: str, mek: str) -> None:
    d, f, tam = girdiler([test, mek])
    yil = len(d) / GUN_YIL
    y0 = pd.Series(0, index=d.index)
    ana = getiriler(d, f, d["yon"].where(d["buyuk"], 0))
    k = karar(ana["olcekli"], yil)
    print("=== ANA TEST", json.dumps({a: (round(b, 3) if isinstance(b, float) else b) for a, b in k.items()}, ensure_ascii=False))
    ham = karar(ana["net"], yil)
    print("ham yüzde ile (rapor):", round(ham["z"], 2), "Sharpe", round(ham["sharpe_yil"], 2))
    print("başabaş kayma bp:", round(ek_kayma(ana, yil, 0.0), 1), "| 0,5 kayması bp (yalnız bu dönem):", round(ek_kayma(ana, yil, 0.5), 1))
    kirp = ana["net"].sort_values().iloc[:-5]
    print("en iyi 5 işlem çıkarılmış net bp:", round(kirp.mean() * 1e4, 1), "| ortalama", round(ana["net"].mean() * 1e4, 1), "| medyan", round(ana["net"].median() * 1e4, 1))
    m = d["buyuk"] & f["sigma"].notna()
    p = istatistik.permutasyon_testi((np.log(f["cikis"] / f["giris"]) / f["sigma"])[m], d["yon"][m], n_perm=5000, seed=1)
    print("dairesel permütasyon (brüt, ölçekli) p:", round(p["p"], 3))

    sat = [ozet("büyük gece (ana)", ana)]
    sakin = getiriler(d, f, d["yon"].where(~d["buyuk"], 0)); sat.append(ozet("sakin gece, aynı kural", sakin))
    ilk = np.sign(d["p1000"] - d["p0930"]).astype(int)
    gecmeyen = d["buyuk"] & (d["ust_dk"] == 0) & (d["alt_dk"] == 0)
    mom = getiriler(d, f, ilk.where(gecmeyen, 0)); sat.append(ozet("büyük gece, sınır hiç geçilmedi, ilk yarım saat yönü", mom))
    tip = d["tip"].reindex(ana.index)
    for a in ("kabul", "ret"):
        sat.append(ozet(a, ana[tip == a])); sat.append(ozet(f"sakin {a}", sakin[d["tip"].reindex(sakin.index) == a]))
    sat += [ozet("alış", ana[ana["yon"] == 1]), ozet("satış", ana[ana["yon"] == -1])]
    don = pd.Series(np.where(d["ust_dk"] >= 15, 1, -1), index=d.index)
    sat.append(ozet("10:00'da içeri dönen, dışarı yönünde", getiriler(d, f, don.where(d["buyuk"] & d["geri_donen"], 0))))
    print("\n=== KARŞILAŞTIRMALAR"); print(pd.DataFrame(sat).round(3).to_string(index=False))

    print("\n=== YILLAR"); print(pd.DataFrame([ozet(str(a), z) for a, z in ana.groupby([g.year for g in ana.index])]).round(3).to_string(index=False))

    tum = getiriler(d, f, d["yon"])
    oran = d["oran"].reindex(tum.index)
    print("\n=== DOZ 1: gece büyüklüğü (bütün kırılımlar)")
    g = pd.qcut(oran, 3, labels=["küçük", "orta", "büyük"])
    print(pd.DataFrame([ozet(str(a), tum[g == a]) for a in g.cat.categories]).round(3).to_string(index=False))
    # Uzaklık, son 20 günün tipik ilk yarım saat hareketine oranla
    tipik = d["tipik"]
    sinir = pd.Series(np.where(d["yon"] == 1, d["tepe"], d["dip"]), index=d.index)
    print("\n=== DOZ 2: uzaklık (ana işlemler; ret ve kabul ayrı)")
    for ad, fy in (("10:00 fiyatı", d["p1000"]), ("30 dk ortalaması", d["p_ort"])):
        u = (np.log(fy / sinir) * d["yon"] / tipik).reindex(ana.index)
        for a in ("kabul", "ret"):
            z = ana[tip == a]; w = pd.qcut(u[tip == a].dropna(), 3, labels=["yakın", "orta", "uzak"])
            print(ad, a); print(pd.DataFrame([ozet(str(c), z.loc[w.index[w == c]]) for c in w.cat.categories]).round(3).to_string(index=False))

    print("\n=== PLATO (rapor; kural 20 gece ve %50 olarak kalır): yıllık net ölçekli Sharpe")
    pl = {}
    for n in (10, 20, 40, 60):
        for q in (0.4, 0.5, 0.6, 0.7):
            e = tam["gece"].abs().rolling(n).quantile(q).shift(1).reindex(d.index)
            t = getiriler(d, f, d["yon"].where(d["gece"].abs() > e, 0))
            pl[(n, q)] = karar(t["olcekli"], yil)["sharpe_yil"]
    print(pd.Series(pl).unstack().round(2).to_string())
    ana.assign(gun=[str(g) for g in ana.index])[["gun", "net", "olcekli", "yon"]].to_csv(sys.argv[3], index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
