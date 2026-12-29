"""D003: TBBO kalite kontrolü ve giriş/çıkış spread'i (2019-2025). Getiri hesaplanmaz.

TBBO satırı bir işlem ve o işlemden hemen önceki en iyi alış/satıştır. Ölçü, işlemin
yapılacağı ilk 10 saniyedeki kotasyonların gün medyanı ve gün %90'lık değeridir.
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import roll, veri
import gunler as G
from veri_kalitesi import GIR, yukle

TICK = 0.25


def main(deneme: str) -> None:
    q = veri.yukle(GIR, deneme, "nq_tbbo_2018_2026",
                   columns=["bid_px_00", "ask_px_00", "bid_sz_00", "ask_sz_00", "trade_px", "instrument_id"])
    print("satır", len(q), q.index.min(), q.index.max())
    g = veri.turet_oku(GIR, deneme, "gunler_2019_2025")
    g.index = [str(x) for x in g.index]
    y = q.index.tz_convert(G.NY)
    kod, tek = pd.factorize(y.tz_localize(None).normalize())
    q["gun"] = pd.DatetimeIndex(tek).strftime("%Y-%m-%d").to_numpy()[kod]
    q["sn"] = np.asarray(y.hour * 3600 + y.minute * 60 + y.second)
    q = q[q["gun"].isin(g.index)]
    bozuk = (q["bid_px_00"] <= 0) | (q["ask_px_00"] <= 0) | q[["bid_px_00", "ask_px_00"]].isna().any(axis=1)
    q["sp"] = (q["ask_px_00"] - q["bid_px_00"]) / TICK
    print("eksik/bozuk kotasyon", int(bozuk.sum()), "| ters ya da sıfır spread", int((q["sp"] <= 0).sum()),
          "| işlem kotasyondan %0,1'den uzak", int(((q["trade_px"] / ((q["bid_px_00"] + q["ask_px_00"]) / 2) - 1).abs() > 1e-3).sum()))
    q = q[~bozuk]

    # Vade ve fiyat uyumu: dakikanın son işlemi = 1 dakikalık barın kapanışı
    ham, tan = yukle(deneme)
    b, vt = G.duz_barlar(ham, tan)
    b = b.set_index("kontrat", append=True)["close"]
    b.index.names = ["ts", "kontrat"]
    kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates()
    cift = kim.groupby("instrument_id")["symbol"].nunique()
    print("iki sembolde kullanılan instrument_id:", int((cift > 1).sum()))
    ad = kim.drop_duplicates("instrument_id").set_index("instrument_id")["symbol"]
    q["sembol"] = ad.reindex(q["instrument_id"]).values
    bek = g["kontrat"].str.split("_").str[0]
    gk = q.groupby("gun")["sembol"].agg(lambda s: s.mode().iat[0])
    farkli = gk.index[gk.values != bek.reindex(gk.index).values]
    print("gün", len(gk), "/", len(g), "| vadesi bizimkinden farklı gün", len(farkli), list(farkli)[:12])
    son = q.assign(dk=q.index.floor("1min")).groupby(["dk"]).agg(px=("trade_px", "last"), gun=("gun", "last"))
    son = son[~son["gun"].isin(farkli)]
    kk = g["kontrat"].reindex(son["gun"]).values
    c = b.reindex(pd.MultiIndex.from_arrays([son.index, kk])).to_numpy()
    f = np.abs(son["px"].to_numpy() / c - 1) * 1e4
    print(f"dakika kapanışı karşılaştırması: {len(f)} dakika, eşit {np.mean(f < 1e-6):.1%}, 1 bp'den uzak {int((f > 1).sum())}, barı yok {int(np.isnan(f).sum())}")

    q = q[~q["gun"].isin(farkli)]
    q["yil"] = q["gun"].str[:4]
    for et, t0 in (("giriş 10:01:00-10", 36060), ("10:00:00-10", 36000), ("çıkış 15:30:00-10", 55800)):
        w = q[(q["sn"] >= t0) & (q["sn"] < t0 + 10)]
        gm = w.groupby("gun").agg(sp=("sp", "median"), kotu=("sp", lambda s: s.quantile(.9)), n=("sp", "size"),
                                  der=("bid_sz_00", "median"), der2=("ask_sz_00", "median"), px=("trade_px", "median"), yil=("yil", "first"))
        r = gm.groupby("yil").agg(gun=("sp", "size"), medyan=("sp", "median"), ort=("sp", "mean"), p90_gun=("sp", lambda s: s.quantile(.9)),
                                  kotu_ort=("kotu", "mean"), derinlik=("der", "median"), px=("px", "median"))
        r["ort_bp"] = r["ort"] * TICK / r["px"] * 1e4
        r["p90_bp"] = r["p90_gun"] * TICK / r["px"] * 1e4
        print(f"\n{et} sn, spread (tick):"); print(r.drop(columns="px").round(2).to_string())
        by = gm[g["buyuk"].reindex(gm.index).values]
        print(f"büyük gecelerde ortalama {by['sp'].mean():.2f}, sakin {gm.drop(by.index)['sp'].mean():.2f} tick")


if __name__ == "__main__":
    main(sys.argv[1])
