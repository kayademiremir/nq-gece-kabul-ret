"""Zaman çekirdeği.

Kurallar (Metodoloji §4.1):
- Zaman damgaları UTC olarak saklanır (tz-aware, UTC).
- Bir olayın penceresi olayın kendi yerel saatinde tanımlanır ve HER GÜN İÇİN AYRI
  dönüştürülür. ABD ve Avrupa yaz saatine farklı tarihlerde geçer; sabit bir UTC
  farkı kullanmak bu haftalarda pencereyi bir saat kaydırır.
- Saatin kendisi (ör. "fix 16:00 Londra") resmî kaynaktan alınır. Bu modül saatleri
  bilmez; yalnızca dönüşümü doğru yapar.

Yaz saati geçişinde var olmayan (ileri atlanan) ya da iki kez yaşanan (geri alınan)
yerel saatler varsayılan olarak hata verir: sessizce bir yöne kaydırılmaz.
"""
from __future__ import annotations

import datetime as dt
from typing import Iterable

import numpy as np
import pandas as pd

# Kısaltmalar. Bir borsanın hangi saat dilimini kullandığı resmî spesifikasyondan
# alınır; burada borsa -> dilim eşlemesi bilerek yok, yalnızca şehir kısaltmaları var.
BOLGELER = {
    "UTC": "UTC",
    "CHICAGO": "America/Chicago",
    "NEW_YORK": "America/New_York",
    "LONDRA": "Europe/London",
    "FRANKFURT": "Europe/Berlin",
    "TOKYO": "Asia/Tokyo",
    "ISTANBUL": "Europe/Istanbul",
}


def bolge(ad: str) -> str:
    """Kısaltmayı ya da doğrudan IANA adını kabul eder."""
    return BOLGELER.get(ad.upper(), ad)


def _saat(s: str | dt.time) -> dt.time:
    if isinstance(s, dt.time):
        return s
    parcalar = [int(p) for p in s.split(":")]
    while len(parcalar) < 3:
        parcalar.append(0)
    return dt.time(*parcalar)


def utc_yap(ts, naive_utc_mi: bool = False):
    """Zaman damgalarını tz-aware UTC'ye çevirir.

    Naive (dilimsiz) girdi varsayılan olarak hata verir; çünkü naive bir damganın
    hangi saatte olduğu bilinmez. Girdinin UTC olduğu biliniyorsa naive_utc_mi=True.
    """
    t = pd.to_datetime(ts)
    tz = t.tz if isinstance(t, (pd.Timestamp, pd.DatetimeIndex)) else t.dt.tz
    if tz is None:
        if not naive_utc_mi:
            raise ValueError("Naive zaman damgası: saat dilimi bilinmiyor. "
                             "UTC olduğu biliniyorsa naive_utc_mi=True ver. (Seri.values ya da "
                             ".to_numpy() saat dilimini düşürür; pd.DatetimeIndex(seri) kullan.)")
        return t.tz_localize("UTC") if not isinstance(t, pd.Series) else t.dt.tz_localize("UTC")
    return t.tz_convert("UTC") if not isinstance(t, pd.Series) else t.dt.tz_convert("UTC")


def yerel_ani_utc(tarihler, saat: str | dt.time, bolge_adi: str,
                  var_olmayan: str = "raise", belirsiz: str = "raise") -> pd.DatetimeIndex:
    """Her tarih için yerel saatteki aynı anı ayrı ayrı UTC'ye çevirir.

    tarihler: tarih listesi (date, str ya da DatetimeIndex; saat kısmı yok sayılır)
    var_olmayan / belirsiz: pandas tz_localize seçenekleri; varsayılan 'raise'.
    """
    tz = bolge(bolge_adi)
    gunler = pd.DatetimeIndex(pd.to_datetime(list(tarihler) if not isinstance(tarihler, pd.DatetimeIndex) else tarihler)).normalize()
    if gunler.tz is not None:
        gunler = gunler.tz_localize(None)
    s = _saat(saat)
    fark = pd.Timedelta(hours=s.hour, minutes=s.minute, seconds=s.second)
    yerel = gunler + fark
    amb = "raise" if belirsiz == "raise" else belirsiz
    return yerel.tz_localize(tz, nonexistent=var_olmayan, ambiguous=amb).tz_convert("UTC")


def pencereler(tarihler, baslangic: str, bitis: str, bolge_adi: str,
               gece_yarisini_gecer: bool = False) -> pd.DataFrame:
    """Yerel saatte tanımlı [baslangic, bitis) penceresini her gün için UTC'ye çevirir.

    Dönen tablo: tarih (yerel takvim günü, pencerenin başladığı gün), bas_utc, bit_utc.
    bitis <= baslangic ise pencere gece yarısını geçiyor demektir; bunun kazara
    olmaması için gece_yarisini_gecer=True açıkça verilmelidir.
    """
    b, e = _saat(baslangic), _saat(bitis)
    if e <= b and not gece_yarisini_gecer:
        raise ValueError("bitis <= baslangic: pencere gece yarısını geçiyorsa "
                         "gece_yarisini_gecer=True ver.")
    gunler = pd.DatetimeIndex(pd.to_datetime(list(tarihler))).normalize()
    bas = yerel_ani_utc(gunler, b, bolge_adi)
    bit_gun = gunler + pd.Timedelta(days=1) if e <= b else gunler
    bit = yerel_ani_utc(bit_gun, e, bolge_adi)
    return pd.DataFrame({"tarih": gunler.date, "bas_utc": bas, "bit_utc": bit})


def pencereye_ata(ts_utc, pencere: pd.DataFrame) -> pd.Series:
    """Her zaman damgasını içine düştüğü pencerenin tarihine eşler; dışındakiler None.

    Pencereler [bas_utc, bit_utc) yarı açık aralıktır ve birbiriyle örtüşmemelidir.
    """
    p = pencere.sort_values("bas_utc").reset_index(drop=True)
    if (p["bas_utc"].iloc[1:].values < p["bit_utc"].iloc[:-1].values).any():
        raise ValueError("Pencereler örtüşüyor.")
    t = pd.DatetimeIndex(utc_yap(ts_utc))
    i = np.searchsorted(p["bas_utc"].values, t.values, side="right") - 1
    sonuc = np.full(len(t), None, dtype=object)
    gecerli = i >= 0
    ic = np.zeros(len(t), dtype=bool)
    ic[gecerli] = t.values[gecerli] < p["bit_utc"].values[i[gecerli]]
    sonuc[ic] = p["tarih"].values[i[ic]]
    return pd.Series(sonuc, index=t)


def seans_tarihi(ts_utc, bolge_adi: str, gun_baslangici: str) -> pd.Series:
    """İşlem günü (seans tarihi): yerel saat >= gun_baslangici ise ertesi takvim günü.

    Örnek: CME Globex'te seans bir önceki günün yerel 17:00'sinde başlar. Bunun
    gerçekten 17:00 olduğu ilgili ürünün resmî spesifikasyonundan doğrulanır.
    Hafta sonu ayrımı yapılmaz: Pazar 17:00 sonrası Pazartesi'ye düşer.
    Bilinen açık: Pazartesi tatillerinde (MLK, Presidents, Memorial, Labor Day) Globex
    Pazar akşamı açılıp Pazartesi öğlen durur; bu işlemlerin resmî işlem tarihi Salı
    olabilir [Ç]. Bu fonksiyon onları Pazartesi'ye atar. İlk girişimin takvimi
    doldurulurken CME'nin resmî tatil duyurusuyla doğrulanacak.
    """
    t = pd.DatetimeIndex(utc_yap(ts_utc))
    yerel = t.tz_convert(bolge(bolge_adi))
    s = _saat(gun_baslangici)
    saniye = yerel.hour * 3600 + yerel.minute * 60 + yerel.second
    esik = s.hour * 3600 + s.minute * 60 + s.second
    gun = yerel.tz_localize(None).normalize()
    gun = gun + pd.to_timedelta((saniye >= esik).astype(int), unit="D")
    return pd.Series(gun.date, index=t)
