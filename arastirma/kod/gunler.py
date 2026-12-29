"""NQ günlük tablosu: gece hareketi, sınırlar, karar ve gün etiketleri (ön kayıt §2).

Sinyale göre GETİRİ HESAPLAMAZ: ön eleme bu modülle sayım yapar. İşlem getirisi ana
testin kendi modülünde hesaplanacak.

Fiyat anları (1 dakikalık bar, damga bar başlangıcı):
- 16:01 fiyatı = 16:00 barının kapanışı; yarım günde 13:00 barının kapanışı.
- 09:30 fiyatı = 09:30'dan önceki son barın kapanışı.
- 10:00 fiyatı = 10:00'dan önceki son barın kapanışı (karar yalnızca bunu kullanır).
Kontrat: önceki seansların hacmiyle seçilir (roll.hacim_kurali). Bir günün bütün
fiyatları, önceki günün 16:01'i dahil, o günün aktif kontratından okunur.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from cekirdek import roll, takvim, zaman

NY = "America/New_York"
GECE_N = 20        # önceki gece sayısı (ön kayıt)
TUTUNMA_DK = 15    # pencerenin en az bu kadarı dışarıda (ön kayıt)


def duz_barlar(ham: pd.DataFrame, tanim: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Vadeler arası farkları atar, her bara vadesini yazar. Döner: barlar, vade tablosu."""
    vt = roll.vadeler(tanim)
    b = ham[~ham["symbol"].str.contains("-", regex=False)].copy()
    b["kontrat"] = roll.kontrat_ata(b["symbol"], b.index, vt)
    b["seans"] = zaman.seans_tarihi(b.index, "NEW_YORK", "18:00").values
    b["volume"] = b["volume"].astype("int64")
    return b, vt


def aktif_kontrat(b: pd.DataFrame, vt: pd.DataFrame) -> pd.Series:
    h = b.groupby(["seans", "kontrat"], as_index=False)["volume"].sum().rename(columns={"volume": "hacim"})
    a = roll.hacim_kurali(h, vt, "NEW_YORK", "18:00")
    return a.set_index("seans")["kontrat"]


def gun_durumu(bas, bit) -> pd.Series:
    """Resmî NYSE takviminden: hafta içi günler -> acik | yarim | kapali. Gün, kendi
    öğleden sonraki verisine bakılarak seçilmez (konsey K001, Neon: ileriye bakma)."""
    res = takvim.resmi_takvim_oku("NYSE").set_index("tarih")["durum"]
    ad = {"kapali": "kapali", "erken_kapanis": "yarim"}
    g = pd.bdate_range(bas, bit).date
    return pd.Series([ad[res[x]] if x in res.index else "acik" for x in g], index=g)


def onceki_gunler(x: pd.Series, olcu: str) -> pd.Series:
    """Önceki 20 ÖLÇÜLEN günün ortancası ya da ortalaması. Eksik gün atlanır ve kendi değeri boş
    kalır (o gün işlem yok); sonraki 20 günü boşaltmaz (konsey K003, Neon)."""
    r = x.dropna().rolling(GECE_N)
    return getattr(r, olcu)().shift(1).reindex(x.index)


def tablo(b: pd.DataFrame, aktif: pd.Series, durum: pd.Series) -> pd.DataFrame:
    """Her açık gün için bir satır. `durum`: seans -> acik | yarim | kapali."""
    gunler = [g for g in durum.index if durum[g] in ("acik", "yarim")]
    gr = {k: v.sort_index() for k, v in b[["open", "high", "low", "close", "volume", "kontrat"]].groupby("kontrat")}

    def an(g, saat, bolge=NY):
        return zaman.yerel_ani_utc([g], saat, bolge)[0]

    sat = []
    for onceki, g in zip(gunler[:-1], gunler[1:]):
        if durum[g] != "acik":
            continue
        kon = aktif.get(g)
        if kon is None:                         # o seansta hiç bar yok
            sat.append({"gun": g, "onceki": onceki, "kontrat": None, "eksik": True})
            continue
        k = gr[kon]
        ix = k.index
        t_kap = an(onceki, "16:00" if durum[onceki] == "acik" else "13:00")
        t0, t930, t10 = an(g, "08:00", "Europe/London"), an(g, "09:30"), an(g, "10:00")
        i_kap, i0, i930, i10 = ix.searchsorted([t_kap, t0, t930, t10])
        r = {"gun": g, "onceki": onceki, "kontrat": kon}
        # 16:00 barı tam yerinde olmalı; yoksa ondan önceki 5 dakika içindeki son bar
        j = i_kap if i_kap < len(ix) and ix[i_kap] == t_kap else i_kap - 1
        if j < 0 or (t_kap - ix[j]) > pd.Timedelta(minutes=5) or i930 <= i0 or i10 <= i930:
            r["eksik"] = True
            sat.append(r)
            continue
        c, hi, lo, v = (k[s].to_numpy() for s in ("close", "high", "low", "volume"))
        r.update(eksik=False, p1601=c[j], p0930=c[i930 - 1], tepe=hi[i0:i930].max(), dip=lo[i0:i930].min(),
                 p1000=c[i10 - 1], bar_gece=i930 - i0, bar_pencere=i10 - i930, hacim_pencere=int(v[i930:i10].sum()))
        # Eksik dakikada fiyat değişmemiştir: son kapanış taşınır
        p = pd.Series(c[i930:i10], index=ix[i930:i10]).reindex(pd.date_range(t930, periods=30, freq="1min")).ffill()
        p = p.fillna(r["p0930"]).to_numpy()
        r.update(ust_dk=int((p > r["tepe"]).sum()), alt_dk=int((p < r["dip"]).sum()), p_ort=p.mean())
        sat.append(r)
    d = pd.DataFrame(sat).set_index("gun")
    d["gece"] = np.log(d["p0930"] / d["p1601"])
    d["esik"] = onceki_gunler(d["gece"].abs(), "median")   # yalnızca önceki geceler
    d["oran"] = d["gece"].abs() / d["esik"]
    d["buyuk"] = d["oran"] > 1
    ust = (d["ust_dk"] >= TUTUNMA_DK)
    alt = (d["alt_dk"] >= TUTUNMA_DK)
    d["yon"] = np.select([ust & (d["p1000"] > d["tepe"]), alt & (d["p1000"] < d["dip"])], [1, -1], 0)
    d["geri_donen"] = (ust | alt) & (d["yon"] == 0)   # 15 dakika dışarıda, 10:00'da içeride
    d["tip"] = np.where(d["yon"] == 0, "yok", np.where(np.sign(d["gece"]) == d["yon"], "kabul", "ret"))
    return d
