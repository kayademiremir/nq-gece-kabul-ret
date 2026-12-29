"""D031: 5/3'ün kullanıcının anlattığı hâli kaç işlem ekler? Yalnızca sayım (2019-2025); getiri hesaplanmaz.
Fark: 10:00'da fiyatın dışarıda olması şart değil. İlk 5 dakika kendi uzaklığıyla sinyal verdi ve 30 dakikanın
çoğunluğu aynı tarafta dışarıda; 30 dakikanın kendi uzaklık şartı sağlanmıyor."""
import sys

import numpy as np
import pandas as pd

import ana_test as A
import versiyon2 as V

no = sys.argv[1]
d, f, tam = A.girdiler(no)
y, _ = V.pencere_tablosu(V.barlar(no), tam, 5)
cog = pd.Series(np.select([d["ust_dk"] >= 15, d["alt_dk"] >= 15], [1, -1], 0), index=d.index)
s = d["buyuk"] & (cog != 0) & (y["yon"] == cog) & (V.uzaklik(y) >= 0.58) & f["sigma"].notna()
alinan = (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR)
disarida, iceride = s & ~alinan & (d["yon"] != 0), s & (d["yon"] == 0)
yil = lambda m: pd.Series([g.year for g in d.index[m]]).value_counts().sort_index().to_dict()
print("eklenen, 10:00'da dışarıda ama yakın:", int(disarida.sum()), "| eklenen, 10:00'da içeride:", int(iceride.sum()), yil(iceride))
sin = pd.Series(np.where(cog == 1, d["tepe"], d["dip"]), index=d.index)
print("içeride olanlar: 10:00'da sınırdan içeri uzaklık (sigma) medyan", round((np.log(sin / d["p1000"]) * cog / f["sigma"])[iceride].median(), 2),
      "| 10:01 girişinde de içeride:", int((((f["giris"] - sin) * cog) < 0)[iceride].sum()))
r = np.log(d["p1000"] / y["p1000"]) * cog
print("09:35'ten 10:00'a geri çekilmeyen (şart değil):", int((r[disarida | iceride] >= 0).sum()), "/", int((disarida | iceride).sum()))
