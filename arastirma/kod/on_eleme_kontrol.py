"""D002 eki: günlük tablonun düz dilimlemeyle yeniden hesabı ve kapasite. Getiri işareti yok."""
import sys

import numpy as np
import pandas as pd

from cekirdek import veri
from veri_kalitesi import GIR

d = veri.turet_oku(GIR, sys.argv[1], "gunler_2019_2025")
ham = pd.concat([veri.yukle(GIR, sys.argv[1], f, columns=["high", "low", "close", "volume", "symbol"])
                 for f in ("nq_1m_2019.ohlcv-1m", "nq_1m_2020_2025.ohlcv-1m")])
ham.index = ham.index.tz_convert("America/New_York")
rng = np.random.default_rng(7)
sec = d.iloc[sorted(rng.choice(len(d), 150, replace=False))]
hata = 0
for g, r in sec.iterrows():
    g = str(g)
    k = ham[(ham["symbol"] == r["kontrat"].split("_")[0])]
    k = k.loc[pd.Timestamp(r["onceki"], tz=k.index.tz):pd.Timestamp(g + " 10:05", tz=k.index.tz)]
    lon = pd.Timestamp(g + " 08:00", tz="Europe/London").tz_convert(k.index.tz)
    gece = k.loc[lon:pd.Timestamp(g + " 09:29", tz=k.index.tz)]
    w = k.loc[pd.Timestamp(g + " 09:30", tz=k.index.tz):pd.Timestamp(g + " 09:59", tz=k.index.tz)]["close"]
    ust, alt, son = (w > gece["high"].max()).sum(), (w < gece["low"].min()).sum(), w.iloc[-1]
    yon = 1 if ust >= 15 and son > gece["high"].max() else -1 if alt >= 15 and son < gece["low"].min() else 0
    if yon != r["yon"] or abs(gece["close"].iloc[-1] - r["p0930"]) > 1e-9:
        hata += 1; print("fark", g, yon, r["yon"], ust, r["ust_dk"], alt, r["alt_dk"])
print("150 rastgele günde fark:", hata)

s = ham[~ham["symbol"].str.contains("-", regex=False) & (ham.index.year == 2025)]
gun = s.groupby(s.index.date)["volume"].sum(); V = gun[gun > 1e5].median()
kap = s.between_time("15:59", "15:59"); kap = kap.loc[kap.groupby(kap.index.date)["volume"].transform("max") == kap["volume"]]["close"]
sg = np.log(kap).diff().std() * 1e4; F = kap.median() * 20
n = 39
for ad, E in (("Sharpe 1,0 düzeyi", 16.5), ("Sharpe 0,5 düzeyi", 8.2)):
    Q = V * (E / sg) ** 2
    print(f"{ad}: günlük hacim {V:,.0f}, günlük σ {sg:.0f} bp, Q* {Q:,.0f} kontrat; en iyi büyüklük {Q / 9:,.0f} kontrat; "
          f"yıllık en yüksek kâr {Q / 27 * E / 1e4 * F * n / 1e6:.1f} milyon $")
