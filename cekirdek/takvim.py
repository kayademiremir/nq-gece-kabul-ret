"""Takvim çekirdeği.

İki kaynak, bir karşılaştırma (Metodoloji §4.1 ve §4.3: takvim resmî kaynaktan alınır,
kritik veri mümkünse ikinci kaynakla doğrulanır):

1. Resmî liste: `cekirdek/takvimler/<ad>.csv`. Sütunlar:
     tarih (YYYY-MM-DD, seans tarihi), durum (kapali | erken_kapanis),
     kapanis_yerel (HH:MM, yalnızca erken_kapanis için), kaynak (URL ya da belge adı)
   Kaynak sütunu boş bırakılamaz. Liste, bir girişim o borsaya ihtiyaç duyduğunda
   resmî kaynaktan doldurulur; makaleden ya da üçüncü taraf kütüphaneden alınmaz.
2. Veriden çıkarılan seanslar: bar verisinin seans tarihine göre özeti.

`karsilastir` ikisinin uyuşmadığı günleri listeler. Uyuşmazlık otomatik düzeltilmez;
karar günlüğüne yazılır.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import zaman

TAKVIM_KLASORU = Path(__file__).resolve().parent / "takvimler"
DURUMLAR = {"kapali", "erken_kapanis"}


def resmi_takvim_oku(ad_ya_da_yol: str | Path) -> pd.DataFrame:
    yol = Path(ad_ya_da_yol)
    if not yol.suffix:
        yol = TAKVIM_KLASORU / f"{ad_ya_da_yol}.csv"
    df = pd.read_csv(yol, dtype=str, comment="#").fillna("")
    eksik = {"tarih", "durum", "kapanis_yerel", "kaynak"} - set(df.columns)
    if eksik:
        raise ValueError(f"{yol}: eksik sütun {eksik}")
    if (df["kaynak"].str.strip() == "").any():
        raise ValueError(f"{yol}: kaynağı boş satır var; resmî kaynak zorunlu.")
    if not set(df["durum"]) <= DURUMLAR:
        raise ValueError(f"{yol}: bilinmeyen durum {set(df['durum']) - DURUMLAR}")
    if ((df["durum"] == "erken_kapanis") & (df["kapanis_yerel"] == "")).any():
        raise ValueError(f"{yol}: erken_kapanis satırında kapanis_yerel boş.")
    if df["tarih"].duplicated().any():
        raise ValueError(f"{yol}: aynı tarih birden fazla kez var.")
    df["tarih"] = pd.to_datetime(df["tarih"]).dt.date
    return df


def veriden_seanslar(ts_utc, bolge_adi: str, gun_baslangici: str,
                     hacim=None) -> pd.DataFrame:
    """Bar zaman damgalarından seans özeti: ilk/son bar (UTC ve yerel), bar sayısı, hacim."""
    t = pd.DatetimeIndex(zaman.utc_yap(ts_utc))
    st = zaman.seans_tarihi(t, bolge_adi, gun_baslangici)
    df = pd.DataFrame({"seans": st.values, "ts": t})
    df["hacim"] = 1 if hacim is None else pd.Series(hacim).values
    g = df.groupby("seans")
    ozet = pd.DataFrame({
        "ilk_bar_utc": g["ts"].min(),
        "son_bar_utc": g["ts"].max(),
        "bar_sayisi": g.size(),
        "hacim": g["hacim"].sum(),
    })
    tz = zaman.bolge(bolge_adi)
    ozet["son_bar_yerel"] = ozet["son_bar_utc"].dt.tz_convert(tz).dt.strftime("%H:%M")
    ozet.index.name = "seans"
    return ozet


def karsilastir(veriden: pd.DataFrame, resmi: pd.DataFrame, bas, bit,
                min_bar: int = 1, kapanis_toleransi_dk: int = 15) -> pd.DataFrame:
    """Resmî liste ile veriden çıkan seansları karşılaştırır; uyuşmazlıkları döndürür.

    Kontroller (bas..bit arası hafta içi günler):
    - resmî 'kapali' ama veride seans var (bar_sayisi >= min_bar)
    - resmî açık (listede yok) ama veride seans yok
    - resmî 'erken_kapanis' ama son bar resmî kapanıştan tolerans kadar sonra
    - listede yok ama son bar o gün alışılmışın çok erkeninde (medyandan 2 saatten erken)
    """
    gunler = pd.bdate_range(bas, bit).date
    resmi_i = resmi.set_index("tarih")
    v = veriden[veriden["bar_sayisi"] >= min_bar]
    satirlar = []
    medyan_son = None
    if len(v):
        dk = v["son_bar_yerel"].str.slice(0, 2).astype(int) * 60 + v["son_bar_yerel"].str.slice(3, 5).astype(int)
        medyan_son = float(dk.median())
    for g in gunler:
        r = resmi_i.loc[g] if g in resmi_i.index else None
        var = g in v.index
        if r is not None and r["durum"] == "kapali" and var:
            satirlar.append((g, "resmi_kapali_veride_seans_var", int(v.loc[g, "bar_sayisi"])))
        elif r is None and not var:
            satirlar.append((g, "resmi_acik_veride_seans_yok", 0))
        elif var:
            son = v.loc[g, "son_bar_yerel"]
            son_dk = int(son[:2]) * 60 + int(son[3:5])
            if r is not None and r["durum"] == "erken_kapanis":
                k = r["kapanis_yerel"]
                k_dk = int(k[:2]) * 60 + int(k[3:5])
                if son_dk > k_dk + kapanis_toleransi_dk:
                    satirlar.append((g, f"erken_kapanis_{k}_ama_son_bar_{son}", int(v.loc[g, "bar_sayisi"])))
            elif r is None and medyan_son is not None and son_dk < medyan_son - 120:
                satirlar.append((g, f"listede_yok_ama_son_bar_erken_{son}", int(v.loc[g, "bar_sayisi"])))
    return pd.DataFrame(satirlar, columns=["tarih", "uyusmazlik", "bar_sayisi"])
