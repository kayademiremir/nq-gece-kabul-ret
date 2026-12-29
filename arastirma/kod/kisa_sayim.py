"""D018: 5/3 fikri kaç işlem ekler? Yalnızca sayım; getiri hesaplanmaz."""
import sys

import numpy as np
import pandas as pd

import ana_test as A
import versiyon2 as V

no = sys.argv[1]
d, f, tam = A.girdiler(no)
y, _ = V.pencere_tablosu(V.barlar(no), tam, 5)      # 09:30-09:35, en az 3 dakika dışarıda, 09:35'te dışarıda
u5, u30 = V.uzaklik(y), V.uzaklik(d)
s = u5.quantile(1 / 3)
print("5 dakikalık kırılım (bütün geceler):", int((y["yon"] != 0).sum()), "| kendi alt üçte bir sınırı:", round(s, 3))
print("yıllara göre sınır:", u5.dropna().groupby([g.year for g in u5.dropna().index]).quantile(1 / 3).round(2).to_dict())
ana = d["buyuk"] & (d["yon"] != 0)
yakin, uzak = ana & (u30 < V.SINIR), ana & (u30 >= V.SINIR)
for ad, esik in (("kendi sınırı", s), ("0,70", 0.70)):
    ok = (y["yon"] == d["yon"]) & (u5 >= esik)
    ek = yakin & ok
    print(f"5/3 {ad}: atılan {int(yakin.sum())} yakından {int(ek.sum())} geri gelir | zaten alınan {int(uzak.sum())} içinde 5/3 de tamam {int((uzak & ok).sum())}")
    print("   yıllar", pd.Series([g.year for g in d.index[ek]]).value_counts().sort_index().to_dict(), "| tip", d["tip"][ek].value_counts().to_dict(),
          "| 10:00 uzaklığı medyan", round(u30[ek].median(), 2), "| 09:35 fiyatından geri çekilenler",
          int(((np.log(d["p1000"] / y["p1000"]) * d["yon"])[ek] < 0).sum()))
print("yakınların 10:00 uzaklığı medyan", round(u30[yakin].median(), 2))
