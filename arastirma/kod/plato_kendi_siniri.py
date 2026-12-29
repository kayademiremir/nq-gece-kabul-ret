"""D016: pencere platosu, uzaklık sınırı her pencerenin kendi dağılımının alt üçte biri.
Sınır bütün kırılımlardan (büyük ve sakin gece), kazanca bakmadan bulunur. Rapor."""
import sys

import pandas as pd

import ana_test as A
import versiyon2 as V

no = sys.argv[1]
d, f, tam = A.girdiler(no)
b, yil, sat = V.barlar(no), len(d) / A.GUN_YIL, []
for w in V.PENCERELER:
    y, h = V.pencere_tablosu(b, tam, w)
    h = h.join(f[["sp_gir", "sp_cik"]])
    u = V.uzaklik(y)
    c = u.quantile(1 / 3)
    hepsi = A.getiriler(y, h, y["yon"].where(y["buyuk"], 0))
    uz = u.reindex(hepsi.index) >= c
    k, a = A.karar(hepsi["olcekli"][uz], yil), hepsi["olcekli"][~uz]
    sat.append({"dakika": w, "sınır": c, "kalan": int(uz.sum()), "kalan %": 100 * uz.mean(), "Sharpe": k["sharpe_yil"], "z": k["z"],
                "kalan net bp": hepsi["net"][uz].mean() * 1e4, "atılan net bp": hepsi["net"][~uz].mean() * 1e4,
                "kalan ölçekli": hepsi["olcekli"][uz].mean(), "atılan ölçekli": a.mean(), "atılan sh": a.std() / len(a) ** 0.5})
print(pd.DataFrame(sat).round(2).to_string(index=False))
