"""Son model (ön kayıt eki 6). Bütün ayarlar 2019-2025'te seçilir; 2010-2018 ve 2026 yalnızca sınavdır.

Gece: |gece| / önceki 20 gecenin ortancası > GECE. Ana işlem: 30 dakikanın çoğu ve 10:00 fiyatı dışarıda, uzaklık >= 0,70;
çıkış geçilen sınırda tutunma. 5/3 işlemi: 30 dakikanın çoğu dışarıda, ana işlem değil, ilk 5 dakika aynı yönde sinyal ve
kendi uzaklığı >= 0,58; çıkış gecenin öbür ucunda tutunma. Tutunma: son 10 kapanışın en az 5'i ve son kapanış ötede,
ilk bakış 10 kapanış dolunca. Giriş 10:01, en geç çıkış 15:30.

model.py bes <deneme>              5/3 2019-2025'te eklenir mi?
model.py gelistirme <deneme> <0|1> <parquet>   son modelin 2019-2025 serisi (1: 5/3 dahil)
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import oos1 as O
import stop_platosu as S
import versiyon2 as V

GECE, UZAK5 = 0.60, 0.58


def islemler(b, tam, f, gece: float = GECE) -> pd.DataFrame:
    """Bütün işlemler (ana ve 5/3): net, ölçekli net, işlem içi en kötü; stopsuz hâli yanında."""
    d = tam[tam["esik"].notna()]; f = f.loc[d.index]
    y5, _ = V.pencere_tablosu(b, tam, 5)
    cog = pd.Series(np.select([d["ust_dk"] >= G.TUTUNMA_DK, d["alt_dk"] >= G.TUTUNMA_DK], [1, -1], 0), index=d.index)
    ok = (d["oran"] > gece) & (cog != 0) & f["sigma"].notna() & f["giris"].notna()
    ana = ok & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR)
    bes = ok & ~ana & (y5["yon"].reindex(d.index) == cog) & (V.uzaklik(y5).reindex(d.index) >= UZAK5)
    m = ana | bes
    d, f, cog, bes = d[m].assign(yon=cog[m]), f[m], cog[m], bes[m]
    gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
    fi, ic = [], []
    for g, r in d.iterrows():
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        o, h, l, c, son = S.izgara(gr[r["kontrat"]], t0, t2)
        gi, y = f.at[g, "giris"], int(r["yon"])
        sev = r["tepe"] if (y == 1) != bool(bes[g]) else r["dip"]          # ana: geçilen sınır, 5/3: öbür uç
        a, i = S.cikis_tutunma(c, son, gi, y, np.log(gi / sev) * y, 10, tam=True)
        kt = np.fmin.accumulate(np.nan_to_num(np.log((l if y == 1 else h) / gi) * y))
        fi.append(a); ic.append((kt[-1], kt[-1] if np.isnan(a) else kt[i]))
    br, ma, er = S.getiri(pd.DataFrame({"model": fi}, index=d.index), d, f)
    net = br - ma
    ic = pd.DataFrame(ic, index=d.index, columns=[S.YOK, "model"]) - ma[[S.YOK, "model"]]
    return pd.DataFrame({"yon": d["yon"], "bes": bes, "iceride": tam.loc[d.index, "yon"] == 0, "net": net["model"], "olcekli": net["model"] / f["sigma"],
                         "ic": np.minimum(ic["model"], net["model"]), "erken": er["model"], "net_stopsuz": net[S.YOK],
                         "olcekli_stopsuz": net[S.YOK] / f["sigma"], "ic_stopsuz": np.minimum(ic[S.YOK], net[S.YOK]), "sigma": f["sigma"]})


def ozet(ad: str, t: pd.DataFrame, yil: float) -> dict:
    k = A.karar(t["olcekli"], yil)
    dd = O.tipik_dusus(t[["net"]], t[["ic"]].rename(columns={"ic": "net"}))["net"]
    return {"": ad, "işlem": len(t), "yılda": len(t) / yil, "net bp": t["net"].mean() * 1e4, "medyan bp": t["net"].median() * 1e4, "Sharpe": k["sharpe_etkin"], "z": k["z"],
            "stopsuz Sharpe": A.karar(t["olcekli_stopsuz"], yil)["sharpe_etkin"], "tipik düşüş %": dd * 100, "en kötü gün %": t["ic"].min() * 100,
            "0,5 kayması": A.ek_kayma(t, yil, .5), "en iyi 5 çıkınca": t["net"].sort_values().iloc[:-5].mean() * 1e4}


def grup(ad: str, t: pd.DataFrame) -> str:
    h = lambda s: f"{s.mean():+.3f} ± {s.std(ddof=1) / np.sqrt(len(s)):.3f}"
    return f"{ad}: {len(t)} işlem, model {t['net'].mean() * 1e4:+.1f} bp ({h(t['olcekli'])} sigma), stopsuz {t['net_stopsuz'].mean() * 1e4:+.1f} bp, erken çıkan {int(t['erken'].sum())}"


if __name__ == "__main__":
    kip, no = sys.argv[1:3]
    _, _, tam = A.girdiler(no)
    from cekirdek import veri
    f = veri.turet_oku(A.GIR, no, "islem_girdisi_tam_2019_2025")
    b = V.barlar(no); yil = tam["esik"].notna().sum() / A.GUN_YIL
    pd.set_option("display.width", 250)
    if kip == "bes":
        e = islemler(b, tam, f, 1.0); t = islemler(b, tam, f)
        print(pd.DataFrame([ozet("denetim: ortanca, 5/3 yok (186 işlem, 1,15)", e[~e["bes"]], yil), ozet("alt 1/3 atılır, 5/3 yok", t[~t["bes"]], yil),
                            ozet("alt 1/3 atılır, 5/3 var", t, yil)]).round(2).to_string(index=False))
        x = t[t["bes"]]
        print(grup("5/3 hepsi", x)); print(grup("  10:00'da dışarıda", x[~x["iceride"]])); print(grup("  10:00'da içeride", x[x["iceride"]]))
        print("5/3 yıllar (bp, işlem):", {y: (round(z["net"].mean() * 1e4), len(z)) for y, z in x.groupby([g.year for g in x.index])})
        s0, s1 = (A.karar(q["olcekli"], yil)["sharpe_etkin"] for q in (t[~t["bes"]], t))
        print(f"KARAR: Sharpe {s0:.3f} -> {s1:.3f}: 5/3 {'EKLENİR' if s1 > s0 else 'EKLENMEZ'}")
    else:
        t = islemler(b, tam, f)
        t = t if sys.argv[3] == "1" else t[~t["bes"]]
        print(pd.DataFrame([ozet("son model 2019-2025", t, yil)]).round(3).to_string(index=False))
        print(pd.DataFrame([{"yıl": y, "işlem": len(z), "net bp": z["net"].mean() * 1e4, "toplam %": z["net"].sum() * 100} for y, z in t.groupby([g.year for g in t.index])]).round(1).to_string(index=False))
        t.set_index(pd.to_datetime([str(g) for g in t.index]).rename("gun"))[["net", "olcekli", "yon"]].to_parquet(sys.argv[4])
