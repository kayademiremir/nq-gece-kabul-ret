"""İkinci versiyon: en az uzaklık şartı, ve pencere platosu (ön kayıt eki 1).

versiyon2.py sinir <deneme>              uzaklık sınırı (kazanca bakmaz)
versiyon2.py calistir <test> <mek> <csv>  karar ve raporlar
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import istatistik, veri, zaman
import ana_test as A
import gunler as G
import maliyet as M

SINIR = 0.70           # bütün 2019-2025 kırılımlarının uzaklık dağılımında alt üçte bir (0,694), D010
PENCERELER = (10, 15, 20, 30, 45, 60)


def uzaklik(d: pd.DataFrame, son: str = "p1000") -> pd.Series:
    """Karar anındaki fiyatın geçilen sınıra uzaklığı / son 20 günün ortanca pencere hareketi."""
    tipik = d["tipik"]
    sinir = pd.Series(np.where(d["yon"] == 1, d["tepe"], d["dip"]), index=d.index)
    return (np.log(d[son] / sinir) * d["yon"] / tipik).where(d["yon"] != 0)


def ortak_esik(x: pd.Series, icinde: np.ndarray, n: int = 10000, seed: int = 1) -> float:
    """İki versiyonun en iyi z'sinin boş dağılımındaki %95'lik değer. İşlem getirilerinin
    işareti rastgele çevrilir; ikinci versiyonun işlemleri birincinin alt kümesidir."""
    rng = np.random.default_rng(seed)
    v = x.to_numpy()
    enb = np.empty(n)
    for i in range(n):
        y = v * rng.choice((-1.0, 1.0), len(v))
        z = [q.mean() / q.std(ddof=1) * np.sqrt(len(q)) for q in (y, y[icinde])]
        enb[i] = max(z)
    return float(np.quantile(enb, 0.95))


def pencere_tablosu(b, d, w: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    # d: ısınma günleri dahil tam tablo; dönüşte eşiği oluşmuş günler
    """09:30 + w dakikalık pencere: en az w/2 dakika dışarıda ve sonunda dışarıda.
    Giriş pencere sonundan bir dakika sonra, çıkış 15:30. Oynaklık aynı giriş ve çıkışla."""
    gr = {k: z.sort_index() for k, z in b[["open", "close"]].groupby(b["kontrat"])}
    sat, fi = [], []
    for g, r in d.iterrows():
        if r["eksik"]:
            sat.append((np.nan, 0)); fi.append((np.nan, np.nan))
            continue
        z = gr[r["kontrat"]]
        t0 = zaman.yerel_ani_utc([g], "09:30", G.NY)[0]
        i0, i1 = z.index.searchsorted([t0, t0 + pd.Timedelta(minutes=w)])
        p = z["close"].iloc[i0:i1].reindex(pd.date_range(t0, periods=w, freq="1min")).ffill().fillna(r["p0930"]).to_numpy()
        us, al = (p > r["tepe"]).sum() * 2 >= w, (p < r["dip"]).sum() * 2 >= w
        sat.append((p[-1], 1 if us and p[-1] > r["tepe"] else -1 if al and p[-1] < r["dip"] else 0))
        fi.append(M.gir_cik(z, g, (pd.Timestamp("09:31") + pd.Timedelta(minutes=w)).strftime("%H:%M")))
    y = d[["p0930", "tepe", "dip", "buyuk", "esik"]].join(pd.DataFrame(sat, index=d.index, columns=["p1000", "yon"]))
    f = pd.DataFrame(fi, index=d.index, columns=["giris", "cikis"])
    r = np.log(f["cikis"] / f["giris"])
    f["sigma"] = np.sqrt(G.onceki_gunler(r ** 2, "mean"))
    y["tipik"] = G.onceki_gunler(np.log(y["p1000"] / y["p0930"]).abs(), "median")
    m = y["esik"].notna()
    return y[m], f[m]


def rapor(d, f, tam, b, csv: str | None) -> None:
    yil = len(d) / A.GUN_YIL
    bir = A.getiriler(d, f, d["yon"].where(d["buyuk"], 0))
    u = uzaklik(d)
    iki = bir[(u.reindex(bir.index) >= SINIR).to_numpy()]
    esik = ortak_esik(bir["olcekli"], (u.reindex(bir.index) >= SINIR).to_numpy())
    k = A.karar(iki["olcekli"], yil)
    print(f"=== VERSİYON 2: n {k['n']}, etkin n {k['etkin_n']}, z {k['z']:.3f}, ortak eşik {esik:.3f}, "
          f"net Sharpe {k['sharpe_yil']:.2f}, geçti {k['z'] >= esik}")
    print("ham yüzde z:", round(A.karar(iki["net"], yil)["z"], 2), "| başabaş kayma bp", round(A.ek_kayma(iki, yil, 0.0), 1),
          "| 0,5 kayması bp", round(A.ek_kayma(iki, yil, 0.5), 1),
          "| en iyi 5 çıkınca net bp", round(iki["net"].sort_values().iloc[:-5].mean() * 1e4, 1))
    sak = A.getiriler(d, f, d["yon"].where(~d["buyuk"] & (u >= SINIR), 0))
    tip = d["tip"].reindex(iki.index)
    s = [A.ozet("versiyon 2", iki), A.ozet("atılan yakınlar", bir.drop(iki.index)), A.ozet("sakin gece, uzak", sak),
         A.ozet("kabul", iki[tip == "kabul"]), A.ozet("ret", iki[tip == "ret"]),
         A.ozet("alış", iki[iki["yon"] == 1]), A.ozet("satış", iki[iki["yon"] == -1])]
    print(pd.DataFrame(s).round(3).to_string(index=False))
    print(pd.DataFrame([A.ozet(str(a), z) for a, z in iki.groupby([g.year for g in iki.index])]).round(3).to_string(index=False))
    print("\n=== KESİM KOMŞULARI (rapor): atılan pay -> n, net Sharpe")
    for q in (0, 1 / 6, 1 / 4, 1 / 3, 5 / 12, 1 / 2, 2 / 3):
        c = u.quantile(q) if q else -np.inf
        t = bir[(u.reindex(bir.index) >= c).to_numpy()]
        print(f"{q:.2f}: {len(t)}, {A.karar(t['olcekli'], yil)['sharpe_yil']:.2f}")
    print("\n=== PENCERE PLATOSU (rapor; kural 30 dakika kalır; 10:01 spread'i kullanıldı)")
    sat = []
    for w in PENCERELER:
        y, h = pencere_tablosu(b, tam, w)
        h = h.join(f[["sp_gir", "sp_cik"]])
        t1 = A.getiriler(y, h, y["yon"].where(y["buyuk"], 0))
        t2 = A.getiriler(y, h, y["yon"].where(y["buyuk"] & (uzaklik(y) >= SINIR), 0))
        a, c = A.karar(t1["olcekli"], yil), A.karar(t2["olcekli"], yil)
        sat.append((w, a["n"], a["sharpe_yil"], t1["net"].mean() * 1e4, c["n"], c["sharpe_yil"], t2["net"].mean() * 1e4))
    print(pd.DataFrame(sat, columns=["dakika", "n1", "Sharpe1", "net_bp1", "n2", "Sharpe2", "net_bp2"]).round(2).to_string(index=False))
    if csv:
        o = iki.assign(gun=pd.to_datetime([str(g) for g in iki.index])).set_index("gun")[["net", "olcekli", "yon"]]
        o.to_parquet(csv)


def barlar(kim):
    from veri_kalitesi import yukle
    ham, tan = yukle(kim)
    return G.duz_barlar(ham, tan)[0]


if __name__ == "__main__":
    if sys.argv[1] == "sinir":
        d, _, _ = A.girdiler(sys.argv[2])
        u = uzaklik(d).dropna()
        print("bütün kırılımlar:", len(u), "| çeyrek, üçte bir, orta, üçte iki:", u.quantile([.25, 1 / 3, .5, 2 / 3]).round(3).tolist())
        yb = pd.Index([g.year for g in u.index])
        print("yıllara göre üçte bir sınırı:", u.groupby(yb).quantile(1 / 3).round(2).to_dict())
        bk = u[d["buyuk"].reindex(u.index)]
        print("büyük gecede kalan pay:", round((bk >= u.quantile(1 / 3)).mean(), 2), "işlem", int((bk >= u.quantile(1 / 3)).sum()))
    else:
        t, m, csv = sys.argv[2:5]
        rapor(*A.girdiler([t, m]), barlar(m), csv)
