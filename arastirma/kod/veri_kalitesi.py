"""D001: NQ 2019-2025 veri kalitesi (getiriye bakmadan). Çıktı ekrana özet yazar."""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import takvim, veri, zaman
import gunler as G

GIR = "ABD_Endeks/01_GeceKabulRet"


def veriden_gun_durumu(b: pd.DataFrame, aktif: pd.Series) -> pd.Series:
    """Veriden: 'acik' (15:30'dan sonra bar var), 'yarim' (13:00-13:15'te bar var, sonra
    yok ve 09:30-13:00 hacmi normal) ya da 'kapali'. NYSE kapalıyken Globex öğlene kadar
    çalışır; yarım günden 13:00-13:15 barlarıyla ayrılır."""
    x = b[b["kontrat"].values == aktif.reindex(b["seans"]).values]
    y = x.index.tz_convert(G.NY)
    dk = y.hour * 60 + y.minute
    ayni = np.asarray(y.date) == x["seans"].values
    t = pd.DataFrame({"seans": x["seans"].values,
                      "gec": ayni & (dk >= 930) & (dk < 960),
                      "ogle": ayni & (dk >= 780) & (dk < 795)}).groupby("seans").sum()
    return pd.Series(np.select([t["gec"] >= 15, t["ogle"] >= 8], ["acik", "yarim"], "kapali"), index=t.index)


def yukle(deneme: str):
    s = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
    ham = pd.concat([veri.yukle(GIR, deneme, f, columns=s) for f in ("nq_1m_2019.ohlcv-1m", "nq_1m_2020_2025.ohlcv-1m")])
    c = ["raw_symbol", "instrument_id", "expiration", "instrument_class"]
    tan = pd.concat([veri.yukle(GIR, deneme, f, columns=c)
                     for f in ("nq_tanim_2016_2019.definition", "nq_tanim_2020.definition")])
    return ham, tan


def main(deneme: str) -> None:
    denetle(*yukle(deneme), "2019-01-02", "2025-12-31", 2020)


def denetle(ham, tan, bas: str, bit: str, resmi_yil: int) -> None:
    b, vt = G.duz_barlar(ham, tan)
    print("satır", len(ham), "düz vade", len(b), "yinelenen (an, kontrat)", int(b.reset_index().duplicated([b.index.name or "index", "kontrat"]).sum()))
    akt = G.aktif_kontrat(b, vt)
    d = akt[akt != akt.shift()]
    print("roll günleri:", [(str(i), k) for i, k in d.items()][:40])
    dur = veriden_gun_durumu(b, akt)

    # Veriden çıkan gün durumu, resmî NYSE listesiyle (2020-2025)
    res = takvim.resmi_takvim_oku("NYSE").set_index("tarih")
    is_gun = [g.date() for g in pd.bdate_range(bas, bit)]
    vd = dur.reindex(is_gun).fillna("kapali")
    rs = pd.Series({g: {"kapali": "kapali", "erken_kapanis": "yarim"}[res.loc[g, "durum"]] if g in res.index else "acik" for g in is_gun})
    son = [g for g in is_gun if g.year >= resmi_yil]
    fark = [(str(g), vd[g], rs[g]) for g in son if vd[g] != rs[g]]
    print(f"{resmi_yil} sonrası gün:", len(son), "resmî listeyle uyuşmayan:", fark)
    if resmi_yil > is_gun[0].year:
        print("2019 veriden kapalı/yarım:", [(str(g), vd[g]) for g in is_gun if g.year == 2019 and vd[g] != "acik"])

    x = b[b["kontrat"].values == akt.reindex(b["seans"]).values].sort_index()
    y = x.index.tz_convert(G.NY)
    dk = np.asarray(y.hour * 60 + y.minute)
    acik = np.isin(x["seans"].values, [g for g in vd.index if vd[g] == "acik"]) & (np.asarray(y.date) == x["seans"].values)
    s = x[acik & (dk >= 570) & (dk < 930)].groupby("seans").size()
    print("09:30-15:30 bar (beklenen 360): en az", int(s.min()), "| 360'tan az gün", int((s < 360).sum()), "|", s[s < 350].to_dict())
    g = x[acik & (dk >= 180) & (dk < 570)].groupby("seans").size()
    print("03:00-09:30 bar (beklenen 390): medyan", g.median(), "| 370'ten az gün", int((g < 370).sum()))

    # Saat kayması: 09:30 hacim sıçraması kışın ve yazın NY 09:30'da mı?
    hac = x["volume"].to_numpy()
    for ad, ay in (("kış", (12, 1, 2)), ("yaz", (6, 7, 8))):
        m = acik & np.isin(np.asarray(y.month), ay)
        p = pd.Series(hac[m]).groupby(dk[m]).median()
        print(ad, "09:28-09:31 medyan hacim", p.reindex([568, 569, 570, 571]).tolist())
    # Avrupa açılışı: saat farkı 4 olan haftalarda hacim sıçraması 03:00'te mi 04:00'te mi?
    gun = pd.Index(sorted(set(x["seans"].values[acik])))
    lon = pd.Series(zaman.yerel_ani_utc(gun, "08:00", "Europe/London").tz_convert(G.NY).hour, index=gun)
    for h in sorted(lon.unique()):
        m = acik & (lon.reindex(x["seans"]).to_numpy() == h)
        p = pd.Series(hac[m]).groupby(dk[m]).median()
        print(f"Londra 08:00 = NY {h:02d}:00 ({int((lon == h).sum())} gün): medyan hacim 02:55-03:05 {p.loc[175:184].mean():.0f}, "
              f"önceki 10 dk {p.loc[165:174].mean():.0f}; 04:00-04:09 {p.loc[240:249].mean():.0f}, 03:50-03:59 {p.loc[230:239].mean():.0f}")

    # Bozuk fiyat: aynı kontratta bir dakikalık sıçrayıp geri dönen kapanış ve bar içi uçlar (yüzde)
    r = np.log(x["close"]).groupby(x["kontrat"]).diff()
    ters = r.groupby(x["kontrat"]).shift(-1)
    sic = (r.abs() > 0.005) & (ters.abs() > 0.005) & (np.sign(r) != np.sign(ters)) & ((r + ters).abs() < 0.001)
    uc = np.log(x["high"] / x["low"])
    print("sıçrayıp dönen kapanış (>%0,5):", int(sic.sum()), "| bar içi >%1,5:", int((uc > 0.015).sum()),
          "| tutarsız OHLC:", int(((x["high"] < x[["open", "close"]].max(axis=1)) | (x["low"] > x[["open", "close"]].min(axis=1))).sum()),
          "| fiyat <= 0:", int((x["low"] <= 0).sum()))
    print(uc[uc > 0.015].sort_values(ascending=False).head(12).round(4).to_string())


if __name__ == "__main__":
    main(sys.argv[1])
