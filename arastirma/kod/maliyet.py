"""D005: her günün giriş anında bilinen oynaklığı ve ölçülen spread maliyeti (2019-2025).

Sinyale göre getiri HESAPLAMAZ. Oynaklık bütün günlerin 10:01-15:30 hareketinden,
yalnızca önceki 20 günden: karekök(ortalama(r^2)).
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import veri, zaman
import gunler as G
from veri_kalitesi import GIR, yukle

TICK, SIGMA_N = 0.25, 20


def gir_cik(z, g, giris: str) -> tuple[float, float]:
    """Bir günün giriş ve 15:30 çıkış fiyatı. Girişten 15:30'a kadar hiç bar yoksa işlem açılamaz: boş."""
    if z is None:
        return np.nan, np.nan
    t1, t2, son = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in (giris, "15:30", "17:00"))
    i, j, m = z.index.searchsorted([t1, t2, son])
    if i >= j:
        return np.nan, np.nan
    return z["open"].iat[i], z["open"].iat[j] if j < m else z["close"].iat[m - 1]


def giris_cikis(b: pd.DataFrame, d: pd.DataFrame) -> pd.DataFrame:
    """10:01 ve 15:30 barlarının açılışı. Bar yoksa o günün sonraki ilk barı, 15:30'dan
    sonra bar yoksa günün son barının kapanışı (karar günlüğü, K001)."""
    gr = {k: z.sort_index() for k, z in b[["open", "close"]].groupby(b["kontrat"])}
    sat = []
    for g, k in d["kontrat"].items():
        sat.append(gir_cik(gr.get(k), g, "10:01"))
    return pd.DataFrame(sat, index=d.index, columns=["giris", "cikis"])


def gun_spread(q: pd.DataFrame) -> pd.DataFrame:
    """İlk 10 saniyenin %90'lık spread'i (tick): giriş 10:01, çıkış 15:30."""
    y = q.index.tz_convert(G.NY)
    sn = np.asarray(y.hour * 3600 + y.minute * 60 + y.second)
    s = {}
    for ad, t0 in (("sp_gir", 36060), ("sp_cik", 55800)):
        m = (sn >= t0) & (sn < t0 + 10)
        w = q[m]
        gun = np.asarray(y[m].tz_localize(None).normalize())
        s[ad] = ((w["ask_px_00"] - w["bid_px_00"]) / TICK).groupby(gun).quantile(0.9)
    return pd.DataFrame(s)


def main(no: str) -> None:
    ham, tan = yukle(no)
    b, vt = G.duz_barlar(ham, tan)
    # Tam tablo: ilk 20 gün (eşik oluşmadan) dahil. Önceden kesilmiş tablo okunuyordu ve
    # oynaklık 20 gün daha geç başlıyordu (denetim N001, bulgu 1).
    d = G.tablo(b, G.aktif_kontrat(b, vt), G.gun_durumu("2019-01-02", "2025-12-31"))
    d["tipik"] = G.onceki_gunler(np.log(d["p1000"] / d["p0930"]).abs(), "median")
    f = giris_cikis(b, d)
    r = np.log(f["cikis"] / f["giris"])
    f["sigma"] = np.sqrt(G.onceki_gunler(r ** 2, "mean"))
    q = veri.yukle(GIR, no, "nq_tbbo_2018_2026", columns=["bid_px_00", "ask_px_00", "instrument_id"])
    s = gun_spread(q)
    s.index = [t.date() for t in pd.DatetimeIndex(s.index)]
    # Kotasyonun vadesi bizimkinden farklıysa (roll) önceki 60 günün ortalaması kullanılır
    kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates("instrument_id")
    ad = kim.set_index("instrument_id")["symbol"]
    y = q.index.tz_convert(G.NY).tz_localize(None).normalize()
    vd = ad.reindex(q["instrument_id"].groupby(y).agg("first")).values
    vd = pd.Series(vd, index=[t.date() for t in sorted(set(y))]).reindex(f.index)
    f = f.join(s)
    ayni = vd.values == d["kontrat"].str.split("_").str[0].values
    f.loc[~ayni, ["sp_gir", "sp_cik"]] = np.nan
    yil = pd.Index([g.year for g in f.index])
    print("spread'i önceki 60 günün ortalamasıyla doldurulan gün:", int(f["sp_gir"].isna().sum()))
    for s in ("sp_gir", "sp_cik"):      # yalnızca geçmiş (denetim N001, bulgu 2)
        f[s] = f[s].fillna(f[s].rolling(60, min_periods=1).mean().shift(1))
    print(f.assign(sigma_bp=f["sigma"] * 1e4).groupby(yil)[["sp_gir", "sp_cik", "sigma_bp"]].mean().round(2).to_string())
    print("sigma'sı olmayan gün:", int(f["sigma"].isna().sum()), "| bunlardan işlem günü:",
          int((f["sigma"].isna() & d["buyuk"] & (d["yon"] != 0)).sum()))
    eski = veri.turet_oku(GIR, no, "gunler_2019_2025")
    s = ["yon", "buyuk", "tip", "p1000", "tepe", "dip"]
    k = d[d["esik"].notna()]
    print("kesilmiş hâli eski tabloyla aynı:", len(k) == len(eski) and bool((k[s].to_numpy() == eski[s].to_numpy()).all()))
    veri.turet_yaz(GIR, no, "gunler_tam_2019_2025", d.assign(onceki=d["onceki"].astype(str)))
    veri.turet_yaz(GIR, no, "islem_girdisi_tam_2019_2025", f)


if __name__ == "__main__":
    main(sys.argv[1])
