"""Testin testi: ana_test.karar, gerçek sinyal takvimi ve UYDURMA getirilerle.

Gerçek fiyatlardan yalnızca sigma düzeyi (işaretsiz) kullanılır. Etki, işlem gününde
sigma'nın sabit bir katı olarak yöne eklenir (ön kayıttaki etki biçimi).
"""
import sys

import numpy as np
import pandas as pd

from cekirdek import veri
import ana_test as A

no = sys.argv[1]
_, _, d = A.girdiler(no)      # ısınma günleri dahil; sigma simülasyonda baştan kurulur
f = veri.turet_oku(A.GIR, no, "islem_girdisi_tam_2019_2025")
yil = d["esik"].notna().sum() / A.GUN_YIL
gercek_sigma = f["sigma"].bfill().to_numpy()
yon = d["yon"].where(d["buyuk"], 0)
is_gunu = (yon != 0).to_numpy()
rng = np.random.default_rng(11)
R = 1500
for sr in (0.0, 0.5, 1.0):
    gec, sh = 0, []
    for _ in range(R):
        g = f.copy()
        gur = rng.standard_t(4, len(g)) / np.sqrt(2)
        mal = (((g["sp_gir"] + g["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / g["giris"]).to_numpy()
        r = gercek_sigma * gur
        if sr:
            r = r + np.where(is_gunu, yon.to_numpy() * (sr / np.sqrt(is_gunu.sum() / yil) * gercek_sigma + mal), 0)
        else:
            r = r + np.where(is_gunu, yon.to_numpy() * mal, 0)   # net sıfır
        g["cikis"] = g["giris"] * np.exp(r)
        g["sigma"] = np.sqrt((pd.Series(r, index=g.index) ** 2).rolling(20).mean()).shift(1)
        k = A.karar(A.getiriler(d, g, yon)["olcekli"], yil)
        gec += k["gecti"]; sh.append(k["sharpe_yil"])
    print(f"verilen net Sharpe {sr}: geçme oranı {gec / R:.3f}, gerçekleşen ortalama Sharpe {np.mean(sh):.2f}, işlem {k['n']}")
# Yön hatası denetimi: etki ters yöndeyse geçmemeli
g = f.copy(); r = gercek_sigma * rng.standard_t(4, len(g)) / np.sqrt(2) - np.where(is_gunu, yon.to_numpy() * 0.4 * gercek_sigma, 0)
g["cikis"] = g["giris"] * np.exp(r); g["sigma"] = np.sqrt((pd.Series(r, index=g.index) ** 2).rolling(20).mean()).shift(1)
print("ters yönlü güçlü etki: z", round(A.karar(A.getiriler(d, g, yon)["olcekli"], yil)["z"], 1))
