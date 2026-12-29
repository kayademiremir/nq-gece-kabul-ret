"""Dağılım haritası: yönsüz ayak izi (Metodoloji §4.3; gerekçe karar kaydı E).

Zorunlu akışlar yönü günden güne değişse bile oynaklıkta, hacimde, uç hareket
sıklığında ve spread'de iz bırakır; ortalama getiriye bakan tarama bunları kaçırır.
Harita günün her dakikası için normal profili çıkarır ve gün tipine göre (ör. haftanın
günü, makro günü) profilden sapmayı, sapmanın gürültü bandıyla birlikte gösterir.
"Nereye bakılacağını" söyler; kanıt değildir.

Ne ölçülür (hepsi yönsüz; işaretli getiri hiç hesaplanmaz):
- oynaklik: |log getiri|, aynı vadede ardışık iki dakika barı arasında.
- hacim: dakika hacmi (bar yoksa 0).
- uc_hareket: bölünmüş |getiri|'si uc_kat'ı geçen dakikaların payı (günün tipik
  dakikasının uc_kat katı).
- spread: alış-satış farkı (bbo dosyası verilirse). bbo damgası dakika SONUdur
  (ts_recv); bir dakika geri alınıp aynı dakikanın barına eşlenir.
Her ölçü günün kendi düzeyine bölünür: gün düzeyindeki oynaklık ve hacim rejimi (GARCH,
yıllık hacim artışı) silinir, yalnızca gün içi biçim kalır; tipik bir dakika 1 olur.
Günün düzeyi, dakikaların bütün günlerin medyan profiline oranlarının medyanıdır.
Bu yüzden bütün günü kaplayan bir fark (ör. makro gününün genel olarak oynak olması)
görünmez; yalnızca belli dakikalara yığılmış iz görünür. Ayna etkisi: iz günün büyük bir
payını kaplıyorsa (sınamada %25) aynı tipin geri kalan dakikaları biraz düşük görünür ve
ters işaretli küçük izler çıkabilir; bunlar büyük bir pozitif izin yanındaysa ona aittir.

Sapma, gün tipinin dakika ortalamasının referanstan farkıdır. Referans, tip
ortalamalarının medyanıdır: bütün günlerin ortalaması olsaydı tek bir tipin izi referansa
karışır, öbür tipleri o dakikalarda sahte biçimde düşük gösterirdi. İki tip varsa medyan
ortalamadır ve ikisi birbirinin aynası olur. "Profil" çıktısı bu referanstır.

Gürültü bandı: gün tipi etiketleri günler arasında karıştırılır (permütasyon) ve her
(tip, dakika) için sapmanın boş dağılımı kurulur. z, ayrı bir karıştırma kümesinden
kestirilen ortalama ve std ile standartlaştırılır (aynı küme kullanılırsa aile testi
yanlış pozitif üretir). İki işaret verilir:
- isaret_nokta: hücrenin kendi p değeri ≤ α. Kenarsız veride hücrelerin ≈ α'sı
  işaretlenir; tek tek anlam taşımaz.
- isaret_aile: p_aile ≤ α; p_aile, karıştırılmış haritaların (bütün tipler ve dakikalar
  üzerinden) en büyük |z|'sinin hücrenin |z|'sine ulaşma oranıdır. Kenarsız veride bir
  ölçünün haritasında herhangi bir işaret çıkma olasılığı ≈ α'dır. aile_esigi bilgi
  içindir: |z| onu aşarsa işaretlenir.
Permütasyon günlerin değiştirilebilir olduğunu varsayar. Gün içi biçim zamanla
kayıyorsa ve gün tipi zamanda kümeleniyorsa (ör. yalnızca bir yıla düşen olay günleri)
band dar kalabilir; bu durumda sonuç yıllara bölünerek okunur.

Kullanım ve sayım (karar kaydı E, kullanıcı kararı):
- Madencilikte keşif denemesidir (`kesif`) ve yalnızca keşif diliminde yapılır.
  Araç veriyi `veri.yukle` ile okur; kilitli dilimler (doğrulama, holdout) bu yüzden
  gelmez.
- Teoride mekanizma halkasını doğrulamak için `on_eleme` olarak kullanılabilir; bu
  yalnızca ön kayıtta önceden yazılmışsa geçerlidir (araç bunu bilemez, ajan bilir).
  Ayak izine bakıp hipotezi değiştirmek yeni bir seçimdir.
- `mekanizma` (deneme sayılır), `denetim` ve `duzeltme` amaçları da kabul edilir. `denetim`
  deneme sayılmaz; araç onu kimin çalıştırdığını bilemez, ikinci ajan için olduğu ajanın
  sorumluluğudur (Metodoloji §2 Eşzamanlılık). `test` reddedilir: harita getiri serisi
  üretmez.
- Sınırları: bilinen olaylardaki iz zaten fiyatlanmıştır; her oynaklık artışının
  öngörülebilir bir yönü yoktur; ek oynaklık yaratmayan saf bir sürüklenmeyi (FazDemo E2
  gibi) göremez.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from . import defter, veri, zaman

METRIKLER = ("oynaklik", "hacim", "uc_hareket", "spread")
GUN_ADLARI = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
IZINLI_AMAC = {"kesif", "on_eleme", "mekanizma", "denetim", "duzeltme"}


def harita(girisim, deneme_id: str, dosya: str | list[str],
           bbo_dosya: str | list[str] | None = None,
           bolge_adi: str = "America/Chicago", gun_baslangici: str = "17:00",
           pencere: tuple[str, str] | None = None, gun_tipi="haftanin_gunu", kova: int = 1,
           uc_kat: float = 4.0, n_perm: int = 500, alfa: float = 0.05, min_gun: int = 20,
           min_kapsama: float = 0.9, seed: int | None = None, dislanan_gunler=None,
           fiyat: str = "close") -> dict:
    """Girişim verisinden dağılım haritası. Veri yalnızca kayıtlı bir denemeyle okunur.

    deneme_id: amacı kesif, on_eleme, mekanizma, denetim ya da duzeltme olan, sonucu
      yazılmamış deneme. Madencilik girişiminde on_eleme kabul edilmez (harita orada keşiftir).
    dosya: veri/is/ altındaki dakikalık OHLCV kopyası ya da (yıllara bölünmüşse) kopyaların
      listesi; liste birleştirilir, aynı damga ve vade iki dosyada varsa reddedilir (indeks
      UTC bar başlangıcı; sütunlar close, volume ve varsa symbol). Birden çok vade varsa
      her seans için o seansta en çok hacmi olan vade alınır.
    bbo_dosya: isteğe bağlı; dakika sonu alış/satış (bid_px, ask_px, varsa symbol); tek
      dosya ya da liste.
      Damgalar tam dakika sınırında olmalı (dakikanın son kotasyonu kendi damgasıyla
      verilirse eşleme bir dakika kayar; araç reddeder). symbol sütunu bar ve bbo'da ya
      ikisinde de olur ya da hiçbirinde.
    bolge_adi, gun_baslangici: seans tarihi ve dakika etiketi borsanın yerel saatinde
      (resmî spesifikasyondan; zaman.seans_tarihi).
    pencere: ('08:30', '15:00') gibi yerel [başlangıç, bitiş); verilmezse bütün seans.
    gun_tipi: 'haftanin_gunu', seans tarihinden etikete bir sözlük ya da pd.Series, ya
      da tarih -> etiket fonksiyonu. Etiketi olmayan günler yalnızca günlük düzey
      bölmesine girer; referansa ve tiplere girmez. En az iki tip gerekir: yalnızca olay
      günleri etiketlenirse öbürlerini de "diğer" diye etiketle (iki tipte ikisi
      birbirinin aynasıdır).
    kova: dakikaları bu genişlikte kovalara toplar (ızgara adımı; güç hesabı
      istatistik.izgara_gucu ile). Kovalar pencerenin (yoksa seansın) başından başlar,
      izgara_gucu'nun ızgarasıyla aynı.
    min_gun: bundan az günü olan tip haritaya alınmaz. min_kapsama: barlı dakika sayısı
      medyan günün bu payından az olan gün (erken kapanış, veri boşluğu) dışlanır. Bu
      göreli bir kuraldır: seyrek işlem gören üründe kısa günler eşiği geçebilir.
    dislanan_gunler: takvimle önceden bilinen günler (erken kapanış, yas; seans tarihi
      olarak); haritaya hiç girmez, günlük düzey hesabına da (Demo2/04, 21.12.2026).
      Etiketsiz bırakılan gün ise günlük düzey bölmesine girer.
    fiyat: 'close' (bar kapanışı) ya da 'orta' (bbo_dosya'nın dakika sonu kotasyon
      ortası; bar kapanışında hatalı satırlar varken). 'orta'da oynaklık ve uç hareket
      ardışık dakika sonu ortalarından, kapsama geçerli ortalı (alış > 0, satış ≥ alış)
      dakika sayısından hesaplanır; hacim yine bardan. Pencere verilirse ilk dakikanın
      getirisi tanımsızdır (pencere dışındaki önceki dakikaya bakılmaz).
    n_perm, alfa: permütasyon p'si en az 1/(1+n_perm) olabilir; α bunun altındaysa
      hiçbir şey işaretlenemez ve araç reddeder. Aile eşiği en büyük ⌊α(1+n_perm)⌋
      karıştırma değerine dayanır; bu sayı 20'den azsa eşik kararsızdır ve araç uyarır.
    """
    g = defter.girisim_yolu(girisim)
    d = defter.denemeler(g)
    if not isinstance(deneme_id, str):
        raise defter.DefterHatasi("Dağılım haritası tek bir deneme kimliğiyle çalışır.")
    amac = d.get(deneme_id, {}).get("kayit", {}).get("amac")
    if amac == "duzeltme":  # kurallar düzeltilen kök denemenin amacına uygulanır
        amac = d.get(defter.kok_deneme(d, deneme_id), {}).get("kayit", {}).get("amac")
    if amac is not None and amac not in IZINLI_AMAC:
        raise defter.DefterHatasi(
            f"{deneme_id} amacı '{amac}'. Dağılım haritası madencilikte keşif (`kesif`), teoride "
            "ön kayıtta yazılmışsa ön eleme (`on_eleme`) ya da mekanizma ölçümüdür (karar kaydı E).")
    if amac == "on_eleme" and defter.ayar_oku(g).get("tur") == "madencilik":
        raise defter.DefterHatasi("Madencilik girişiminde dağılım haritası keşif denemesidir "
                                  "(`kesif`), ön eleme sayılmaz (karar kaydı E).")
    _perm_denetle(n_perm, alfa)  # veri okunmadan önce
    if fiyat == "orta" and not bbo_dosya:
        raise ValueError("fiyat='orta' için bbo_dosya gerekir.")
    bar = _yukle_birlestir(g, deneme_id, dosya)
    bbo = _yukle_birlestir(g, deneme_id, bbo_dosya) if bbo_dosya else None
    mat = _matrisler(bar, bbo, bolge_adi, gun_baslangici, pencere, kova, uc_kat, min_kapsama,
                     dislanan_gunler=dislanan_gunler, fiyat=fiyat)
    etiket = _etiketler(mat["gunler"], gun_tipi)
    sonuc = _harita(mat, etiket, n_perm=n_perm, alfa=alfa, min_gun=min_gun, seed=seed)
    sonuc["parametreler"] = {"deneme": deneme_id, "amac": amac, "dosya": dosya, "bbo_dosya": bbo_dosya,
                             "bolge": bolge_adi, "gun_baslangici": gun_baslangici,
                             "pencere": pencere, "kova": kova, "uc_kat": uc_kat, "n_perm": n_perm,
                             "alfa": alfa, "min_gun": min_gun, "min_kapsama": min_kapsama,
                             "seed": seed, "fiyat": fiyat,
                             "takvimle_dislanan_gun": mat["takvimle_dislanan"]}
    return sonuc


def _yukle_birlestir(g, deneme_id: str, dosya: str | list[str]) -> pd.DataFrame:
    """Tek dosya ya da dosya listesi (ör. yıllık parçalar); her biri veri.yukle ile, aynı
    deneme adına okunur. Örtüşen satır (aynı damga ve vade) sessizce atılmaz, reddedilir."""
    adlar = [dosya] if isinstance(dosya, str) else list(dosya)
    if not adlar:
        raise defter.DefterHatasi("En az bir veri dosyası gerekir.")
    parcalar = [veri.yukle(g, deneme_id, a) for a in adlar]
    if len(parcalar) == 1:
        return parcalar[0]
    df = pd.concat(parcalar).sort_index(kind="stable")
    anahtar = [df.index] + ([df["symbol"].to_numpy()] if "symbol" in df.columns else [])
    if pd.MultiIndex.from_arrays(anahtar).duplicated().any():
        raise defter.DefterHatasi(f"Dosyalar örtüşüyor (aynı damga ve vade iki kez): {adlar}")
    return df


# ---------------------------------------------------------------- matrisler

def _ofset(idx: pd.DatetimeIndex, bolge_adi: str, bas_dk: int) -> np.ndarray:
    y = idx.tz_convert(zaman.bolge(bolge_adi))
    return ((y.hour * 60 + y.minute).values - bas_dk) % 1440


def _dk(s: str) -> int:
    t = zaman._saat(s)
    return t.hour * 60 + t.minute


def _matrisler(bar: pd.DataFrame, bbo: pd.DataFrame | None, bolge_adi: str,
               gun_baslangici: str, pencere, kova: int, uc_kat: float,
               min_kapsama: float, dislanan_gunler=None, fiyat: str = "close") -> dict:
    """Gün × dakika matrisleri (her gün kendi düzeyine bölünmüş)."""
    if fiyat not in ("close", "orta"):
        raise ValueError("fiyat: 'close' ya da 'orta'.")
    if fiyat == "orta" and bbo is None:
        raise ValueError("fiyat='orta' için bbo verisi gerekir.")
    if not isinstance(bar.index, pd.DatetimeIndex):
        raise defter.DefterHatasi("Bar verisinin indeksi zaman damgası (UTC bar başlangıcı) olmalı.")
    for c in ("close", "volume"):
        if c not in bar.columns:
            raise defter.DefterHatasi(f"Bar verisinde '{c}' sütunu yok.")
    if kova < 1:
        raise ValueError("kova >= 1 olmalı.")
    if bbo is not None and (("symbol" in bar.columns) != ("symbol" in bbo.columns)):
        raise defter.DefterHatasi("symbol sütunu bar ve bbo verisinin birinde var, öbüründe yok; "
                                  "spread vadeyle eşlenemez.")
    bas_dk = _dk(gun_baslangici)
    idx = pd.DatetimeIndex(zaman.utc_yap(bar.index))
    b = pd.DataFrame({"close": bar["close"].to_numpy(float), "volume": bar["volume"].to_numpy(float),
                      "symbol": bar["symbol"].astype(str).to_numpy() if "symbol" in bar.columns else "",
                      "ts": idx})
    b["seans"] = zaman.seans_tarihi(idx, bolge_adi, gun_baslangici).to_numpy()
    b["ofset"] = _ofset(idx, bolge_adi, bas_dk)
    takvimle = 0
    if dislanan_gunler is not None:
        disla = {pd.Timestamp(x).date() for x in dislanan_gunler}
        sd = pd.to_datetime(b["seans"]).dt.date
        takvimle = int(len(set(sd) & disla))
        b = b[~sd.isin(disla).to_numpy()]
        if b.empty:
            raise defter.DefterHatasi("Takvimle dışlanınca bar kalmadı.")
    # Seans başına tek vade: o seansta en çok hacmi olan
    hac = b.groupby(["seans", "symbol"])["volume"].sum().reset_index()
    sec = hac.sort_values(["seans", "volume", "symbol"], ascending=[True, False, True]) \
             .drop_duplicates("seans")[["seans", "symbol"]]
    b = b.merge(sec, on=["seans", "symbol"]).sort_values("ts").reset_index(drop=True)
    if b["ts"].duplicated().any():
        raise defter.DefterHatasi("Aynı vadede aynı dakikaya iki bar düşüyor; veri kalitesine bak.")
    # Getiri yalnızca aynı seansta bir önceki dakikanın barından (boşluk atlanmaz)
    onceki_ts = b["ts"].shift(1)
    ardisik = (b["ts"] - onceki_ts == pd.Timedelta(minutes=1)) & (b["seans"] == b["seans"].shift(1))
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.log(b["close"]).diff()
    b["mutlak"] = np.where(ardisik, np.abs(r), np.nan)
    o0 = 0
    if pencere is not None:
        o0, o1 = (_dk(pencere[0]) - bas_dk) % 1440, (_dk(pencere[1]) - bas_dk) % 1440
        o1 = o1 or 1440  # bitiş seans başlangıcına eşitse seansın sonu
        if o1 <= o0:
            raise ValueError("pencere seans içinde ileri gitmeli (seans başlangıcına göre).")
        b = b[(b["ofset"] >= o0) & (b["ofset"] < o1)]
    if b.empty:
        raise defter.DefterHatasi("Pencerede bar yok.")

    gunler, gi = np.unique(b["seans"].to_numpy(), return_inverse=True)
    dakikalar, mi = np.unique(b["ofset"].to_numpy(), return_inverse=True)
    D, M = len(gunler), len(dakikalar)
    hacim = np.zeros((D, M))
    hacim[gi, mi] = b["volume"].to_numpy()
    mutlak = np.full((D, M), np.nan)
    mutlak[gi, mi] = b["mutlak"].to_numpy()
    kapsama = np.bincount(gi, minlength=D)
    spread = None
    if bbo is not None:
        if not isinstance(bbo.index, pd.DatetimeIndex) or not {"bid_px", "ask_px"} <= set(bbo.columns):
            raise defter.DefterHatasi("bbo verisi: indeks zaman damgası, sütunlar bid_px ve ask_px.")
        qham = pd.DatetimeIndex(zaman.utc_yap(bbo.index))
        if (qham != qham.floor("min")).any():
            raise defter.DefterHatasi("bbo damgaları tam dakika sınırında değil. Dakika sonu kotasyonu "
                                      "(ör. TBBO'dan) dakika sınırına yazılarak verilmeli; aksi halde "
                                      "eşleme bir dakika kayar.")
        qidx = qham - pd.Timedelta(minutes=1)
        q = pd.DataFrame({"seans": zaman.seans_tarihi(qidx, bolge_adi, gun_baslangici).to_numpy(),
                          "ofset": _ofset(qidx, bolge_adi, bas_dk),
                          "symbol": bbo["symbol"].astype(str).to_numpy() if "symbol" in bbo.columns else "",
                          "sp": (bbo["ask_px"] - bbo["bid_px"]).to_numpy(float),
                          "bid": bbo["bid_px"].to_numpy(float), "ask": bbo["ask_px"].to_numpy(float)})
        q = q.merge(sec, on=["seans", "symbol"])
        if q.duplicated(["seans", "ofset"]).any():
            raise defter.DefterHatasi("Aynı vadede aynı dakikaya iki bbo satırı düşüyor; veri kalitesine bak.")
        gmap = {v: i for i, v in enumerate(gunler)}
        mmap = {v: i for i, v in enumerate(dakikalar)}
        qg = q["seans"].map(gmap)
        qm = q["ofset"].map(mmap)
        ok = qg.notna() & qm.notna() & np.isfinite(q["sp"]) & (q["sp"] > 0)
        spread = np.full((D, M), np.nan)
        spread[qg[ok].astype(int).to_numpy(), qm[ok].astype(int).to_numpy()] = q.loc[ok, "sp"].to_numpy()
        if fiyat == "orta":
            # Dakika sonu kotasyon ortası; getiri yalnızca ızgarada ardışık iki dakika arasında
            okm = qg.notna() & qm.notna() & (q["bid"] > 0) & (q["ask"] >= q["bid"])
            orta = np.full((D, M), np.nan)
            orta[qg[okm].astype(int).to_numpy(), qm[okm].astype(int).to_numpy()] = \
                ((q.loc[okm, "bid"] + q.loc[okm, "ask"]) / 2).to_numpy()
            with np.errstate(divide="ignore", invalid="ignore"):
                lo = np.log(orta)
            mutlak = np.full((D, M), np.nan)
            ard = np.diff(dakikalar) == 1
            mutlak[:, 1:][:, ard] = np.abs(np.diff(lo, axis=1))[:, ard]
            kapsama = np.isfinite(orta).sum(axis=1)

    tut = kapsama >= min_kapsama * np.median(kapsama)
    dislanan = int((~tut).sum())
    gunler = gunler[tut]

    def gunluk_bol(x):
        # Günün düzeyi = dakikaların bütün günlerin medyan profiline oranlarının medyanı.
        # Ortalama ya da düz medyan kullanılsaydı dakikalara yığılmış bir iz günün düzeyini
        # şişirir, aynı günün geri kalanını sahte biçimde düşük gösterirdi (ayna etkisi).
        # Oranın medyanı izin kapladığı pay %50'nin çok altındayken bu etkiyi küçük tutar.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            prof = np.nanmedian(x, axis=0)
            with np.errstate(invalid="ignore", divide="ignore"):
                oran = np.where(prof > 0, x / prof, np.nan)
            duzey = np.nanmedian(oran, axis=1, keepdims=True)
            olcek = np.nanmean(np.where(prof > 0, prof, np.nan))  # tipik dakika = 1
            duzey = np.where(duzey > 0, duzey, np.nanmean(x, axis=1, keepdims=True) / olcek)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(duzey > 0, x / (duzey * olcek), np.nan)

    mut = gunluk_bol(mutlak[tut])
    with np.errstate(invalid="ignore"):
        uc = np.where(np.isnan(mut), np.nan, (mut > uc_kat).astype(float))
    olculer = {"oynaklik": mut, "hacim": gunluk_bol(hacim[tut]), "uc_hareket": uc}
    if spread is not None:
        olculer["spread"] = gunluk_bol(spread[tut])
    # Kova: pencerenin başından itibaren; kova içinde ortalama (NaN'ler dışarıda)
    kv = (dakikalar - o0) // kova
    kovalar, ki = np.unique(kv, return_inverse=True)
    if kova > 1:
        for k, x in olculer.items():
            x0 = np.nan_to_num(x)
            c = (~np.isnan(x)).astype(float)
            s = np.zeros((x.shape[0], len(kovalar))); n = np.zeros_like(s)
            np.add.at(s.T, ki, x0.T); np.add.at(n.T, ki, c.T)
            with np.errstate(invalid="ignore"):
                olculer[k] = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    etiket = [f"{((bas_dk + o0 + k * kova) % 1440) // 60:02d}:{(bas_dk + o0 + k * kova) % 60:02d}"
              for k in kovalar]
    return {"gunler": pd.to_datetime(gunler).date, "dakika": etiket, "olculer": olculer,
            "dislanan_gun": dislanan, "takvimle_dislanan": takvimle}


def _etiketler(gunler, gun_tipi) -> np.ndarray:
    if isinstance(gun_tipi, str):
        if gun_tipi != "haftanin_gunu":
            raise ValueError("gun_tipi: 'haftanin_gunu', sözlük/Series ya da fonksiyon.")
        return np.array([GUN_ADLARI[d.weekday()] for d in gunler], dtype=object)
    if isinstance(gun_tipi, (pd.Series, dict)):
        # Anahtar tarih, Timestamp ya da 'YYYY-MM-DD' olabilir
        sozluk = {pd.Timestamp(k).date(): v for k, v in gun_tipi.items()}
        return np.array([sozluk.get(d) for d in gunler], dtype=object)
    if callable(gun_tipi):
        return np.array([gun_tipi(d) for d in gunler], dtype=object)
    raise ValueError("gun_tipi: 'haftanin_gunu', sözlük/Series ya da fonksiyon.")


# ---------------------------------------------------------------- harita

KUYRUK_EN_AZ = 20  # alışkanlık sayısı: eşiğin göreli Monte Carlo hatası ~1/√20 ≈ %22


def _perm_denetle(n_perm: int, alfa: float, uyar: bool = True) -> None:
    """Permütasyon sayısı α'ya yetiyor mu (Demo2/04, 21.12.2026: α 0,002'de 2000
    karıştırma eşiği en büyük 4 değere dayandırıyordu)."""
    if not (0 < alfa < 1) or n_perm < 20:
        raise ValueError("0 < alfa < 1 ve n_perm >= 20 olmalı.")
    kuyruk = int(np.floor(alfa * (1 + n_perm)))
    if kuyruk < 1:
        raise ValueError(f"alfa {alfa:g} için {n_perm} karıştırma az: p en az 1/(1+n_perm) olabilir, "
                         f"hiçbir şey işaretlenemez. En az {int(np.ceil(1 / alfa)) - 1} gerekir.")
    if uyar and kuyruk < KUYRUK_EN_AZ:
        warnings.warn(f"Aile eşiği en büyük {kuyruk} karıştırma değerine dayanıyor; kararsız. "
                      f"alfa {alfa:g} için en az {int(np.ceil(KUYRUK_EN_AZ / alfa)) - 1} karıştırma "
                      "önerilir.", stacklevel=3)


def _harita(mat: dict, etiket: np.ndarray, n_perm: int, alfa: float, min_gun: int,
            seed: int | None) -> dict:
    """Profil, tip sapması ve permütasyon bandı. Girdi: _matrisler çıktısı."""
    _perm_denetle(n_perm, alfa, uyar=False)
    gecerli = np.array([e is not None and e == e for e in etiket])
    sayim = pd.Series(etiket[gecerli]).value_counts()
    tipler = sorted(t for t, n in sayim.items() if n >= min_gun)
    if len(tipler) < 2:
        raise ValueError(f"En az {min_gun} günü olan en az iki gün tipi gerekir (bulunan: {tipler}). "
                         "Yalnızca olay günleri etiketlendiyse öbür günleri 'diğer' diye etiketle; "
                         "tek tipte referans o tipin kendisidir ve sapma her yerde sıfır çıkar.")
    tip_no = np.full(len(etiket), -1)
    for i, t in enumerate(tipler):
        tip_no[gecerli & (etiket == t)] = i
    G, D = len(tipler), len(etiket)
    rng = np.random.default_rng(seed)
    # İki ayrı karıştırma kümesi: A standartlaştırma (ortalama, std), B boş dağılım. Aynı
    # küme ikisine de kullanılınca karıştırılmış değer kendi std'sini şişirip kendi z'sini
    # küçültür, gözlenen değerde bu olmaz; aile eşiği kenarsız veride %8–11 yanlış pozitif
    # veriyordu (denetim, 17.12.2026).
    perm_a = [rng.permutation(tip_no) for _ in range(n_perm)]
    perm = [rng.permutation(tip_no) for _ in range(n_perm)]

    def tek_sicak(nolar):
        """(küme, gün) tip numaraları -> (küme, tip, gün) 0/1 dizisi."""
        nolar = np.atleast_2d(nolar)
        h = np.zeros((len(nolar), G, D))
        k, d = np.nonzero(nolar >= 0)
        h[k, nolar[k, d], d] = 1.0
        return h

    H = tek_sicak(tip_no)
    Ha = tek_sicak(np.array(perm_a))
    Hp = tek_sicak(np.array(perm))

    def sapma_hesapla(h, x0, c):
        # Referans: tip ortalamalarının medyanı. Bütün günlerin ortalaması referans olsaydı
        # tek bir tipin izi referansa karışır, öbür tipleri o dakikalarda sahte biçimde
        # düşük gösterirdi. İki tipte medyan ortalamadır; ikisi birbirinin aynası olur.
        # h: (küme, tip, gün); dönüş: sapma (küme, tip, dakika), referans (küme, dakika).
        with np.errstate(invalid="ignore", divide="ignore"):
            ort = (h @ x0) / (h @ c)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            ref = np.nanmedian(ort, axis=1)
        return ort - ref[:, None, :], ref
    profil, satirlar, esikler, izler = {}, [], {}, []
    for ad, x in mat["olculer"].items():
        x0 = np.nan_to_num(x)
        c = (~np.isnan(x)).astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            sap, P = sapma_hesapla(H, x0, c)
            sap, P = sap[0], P[0]
            Sa = sapma_hesapla(Ha, x0, c)[0]
            Sp = sapma_hesapla(Hp, x0, c)[0]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                mu, sd = np.nanmean(Sa, 0), np.nanstd(Sa, 0)
            sd = np.where(sd > 0, sd, np.nan)
            z = (sap - mu) / sd
            zp = np.abs((Sp - mu) / sd)
        profil[ad] = P
        # z tanımsızsa (hücrede hiç gözlem ya da karıştırmada hiç değişim yok, ör. uç hareket
        # hiç görülmemiş) p de tanımsızdır ve hücre işaretlenmez.
        tanimsiz = np.isnan(z)
        p_nokta = np.where(tanimsiz, np.nan,
                           (1 + np.sum(zp >= np.abs(z)[None], axis=0)) / (1 + n_perm))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            enb = np.nanmax(zp.reshape(n_perm, -1), axis=1)
            alt = np.nanquantile(Sp, alfa / 2, axis=0)
            ust = np.nanquantile(Sp, 1 - alfa / 2, axis=0)
        enb = np.nan_to_num(enb, nan=0.0)
        p_aile = np.where(tanimsiz, np.nan,
                          (1 + np.sum(enb[:, None, None] >= np.abs(z)[None], axis=0)) / (1 + n_perm))
        # İşaret p_aile ≤ α ile tanımlanır; eşik bilgi içindir: |z| bunu AŞARSA işaretlenir.
        izinli = int(np.floor(alfa * (1 + n_perm))) - 1  # en çok bu kadar karıştırma |z|'ye ulaşabilir
        esikler[ad] = float(np.sort(enb)[::-1][izinli]) if izinli >= 0 else np.inf
        for gi, t in enumerate(tipler):
            with np.errstate(invalid="ignore", divide="ignore"):
                oran = (sap[gi] + P) / P
            isaret_aile = ~tanimsiz[gi] & (np.nan_to_num(p_aile[gi], nan=1.0) <= alfa)
            for mi, dk in enumerate(mat["dakika"]):
                satirlar.append((t, dk, ad, sap[gi, mi], oran[mi], alt[gi, mi], ust[gi, mi], z[gi, mi],
                                 p_nokta[gi, mi], bool(p_nokta[gi, mi] <= alfa), p_aile[gi, mi],
                                 bool(isaret_aile[mi])))
            # Ardışık, aynı işaretli aile işaretlerini tek bir ize topla
            m = isaret_aile
            isaret = np.sign(np.nan_to_num(z[gi]))
            i = 0
            while i < len(m):
                if m[i]:
                    j = i
                    while j + 1 < len(m) and m[j + 1] and isaret[j + 1] == isaret[i]:
                        j += 1
                    seg = slice(i, j + 1)
                    izler.append({"tip": t, "metrik": ad, "bas": mat["dakika"][i],
                                  "son": mat["dakika"][j], "kova_sayisi": j - i + 1,
                                  "en_buyuk_z": float(z[gi, seg][np.nanargmax(np.abs(z[gi, seg]))]),
                                  "ortalama_oran": float(np.nanmean(oran[seg]))})
                    i = j + 1
                else:
                    i += 1
    sapma = pd.DataFrame(satirlar, columns=["tip", "dakika", "metrik", "sapma", "oran", "alt", "ust",
                                            "z", "p_nokta", "isaret_nokta", "p_aile", "isaret_aile"])
    izler_df = pd.DataFrame(izler, columns=["tip", "metrik", "bas", "son", "kova_sayisi",
                                            "en_buyuk_z", "ortalama_oran"])
    if len(izler_df):
        izler_df = izler_df.reindex(izler_df["en_buyuk_z"].abs().sort_values(ascending=False).index) \
                           .reset_index(drop=True)
    return {"profil": pd.DataFrame(profil, index=pd.Index(mat["dakika"], name="dakika")),
            "sapma": sapma, "aile_esigi": esikler, "ayak_izleri": izler_df,
            "gun_tipleri": {t: int(sayim[t]) for t in tipler},
            "gun_sayisi": D, "dislanan_gun": mat["dislanan_gun"]}
