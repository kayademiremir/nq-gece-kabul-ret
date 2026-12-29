"""Roll çekirdeği: her seans için hangi vadenin kullanılacağı ve sürekli seri.

Veri işleme seçimleri sonucu değiştirebilir (Metodoloji §4.4); bu yüzden hiçbir
kuralın varsayılanı yok: roll kuralı ve ayar yöntemi her girişimde açıkça seçilir
ve karar günlüğüne yazılır. Ürünün resmî roll ya da vade takvimi resmî kaynaktan
doğrulanır (bkz. Kaynaklar/ContextNotları/R3_ROLL_Kural_Belgeleri.md).

İleriye bakma kuralları:
- hacim_kurali, bir seansın vadesini yalnızca ÖNCEKİ seansların hacmiyle seçer.
- getiri her zaman aynı kontratın iki fiyatı arasında hesaplanır; roll anında iki
  farklı kontratın fiyatı birbirinden çıkarılmaz.
- Geriye ayarlı (back-adjusted) fiyat SEVİYESİ gelecekteki roll farklarını içerir.
  Seviyeye dayalı bir sinyal (ör. "fiyat X'in üstünde") ayarlı seriyle kurulmaz;
  getiri ve fark tabanlı hesaplar için kullanılır.

Tek sembollü sürekli dosya (NQ.v.0, CL.c.0 gibi; Data's/ içindeki vadelilerin çoğu):
vade değişse de sembol aynı kalır, değişen yalnızca instrument_id'dir. Kontrat anahtarı
olarak sembol kullanılırsa iki vadenin fiyat farkı sessizce getiri olur.
- `kontrat` sütununa instrument_id yazılır; `aktif`, her seansın son instrument_id'sidir.
  `surekli` sembolün kontrat diye verilmesini reddeder.
- Eşleme UTC günüyle değişir, yani geçiş ABD seansının içine (00:00 UTC) düşer; o seansın
  geçişten önceki barları seriye girmez.
- Eski ve yeni vade üst üste binmediği için 'fark' ve 'oran' ayarı kurulamaz. Geçişi aşan
  bir işlemin getirisi de hesaplanamaz; ne yapılacağı ön kayda yazılır.

Bütün vadeleri içeren dosya (NQ.FUT, GC.FUT gibi): CME sembolünde yıl tek hanelidir,
yani `NQZ5` hem Aralık 2015 hem Aralık 2025 vadesidir. Sembol tek başına, instrument_id de
yıllar arasında yeniden kullanılabildiği için tek başına anahtar olmaz. Sıra:
  vt = vadeler(tanim); barlar["kontrat"] = kontrat_ata(barlar["symbol"], barlar.index, vt)
- Vadeler arası farklar (`NQM1-NQM2`) önce süzülür.
- Tanım dosyası olmayan yılların vadeleri (NQ/ES 2010–2015) resmî takvimden alınıp `tanim`a
  satır olarak eklenir; eklenmezse kontrat_ata hata verir, bar on yıl sonraki vadeye yazılmaz.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import zaman


# Tek haneli yıl on yılda bir tekrarlar. Aynı vadenin tanımı en çok birkaç gün oynar; bir
# vade de on yıl önceden işlem görmez. İki sınır bu boşluğun içinde, sonuca etkisi yok.
_TEKRAR_ARALIGI = pd.Timedelta(days=365)
_EN_UZAK_VADE = pd.Timedelta(days=int(9.5 * 365))


def vadeler(tanim: pd.DataFrame) -> pd.DataFrame:
    """Databento definition kayıtlarından düz (outright) vadeleri çıkarır.

    Beklenen sütunlar: raw_symbol, instrument_id, expiration, instrument_class.
    Spread'ler (instrument_class != 'F') atılır. Dönen tablo vadeye göre sıralıdır;
    sütunlar sembol (raw_symbol), instrument_id, vade ve kontrat. `kontrat` her vadede
    ayrıdır: sembol tekrarlamıyorsa kendisi, tekrarlıyorsa vade ayıyla (NQZ5_2015-12).
    Bir vadenin birden çok kaydı varsa tablodaki son satır geçerlidir.
    """
    d = tanim[tanim["instrument_class"].astype(str) == "F"]
    d = d[["raw_symbol", "instrument_id", "expiration"]].copy()
    d = d.rename(columns={"raw_symbol": "sembol", "expiration": "vade"})
    d["sembol"] = d["sembol"].astype(str)
    d["vade"] = zaman.utc_yap(d["vade"])
    d["_satir"] = range(len(d))
    d = d.sort_values(["sembol", "vade"], kind="stable")
    d["_kez"] = (d.groupby("sembol")["vade"].diff() > _TEKRAR_ARALIGI).groupby(d["sembol"]).cumsum()
    d = d.sort_values("_satir").drop_duplicates(["sembol", "_kez"], keep="last")
    tekrar = d.duplicated("sembol", keep=False)
    d["kontrat"] = d["sembol"].where(~tekrar, d["sembol"] + "_" + d["vade"].dt.strftime("%Y-%m"))
    return d.drop(columns=["_satir", "_kez"]).sort_values("vade").reset_index(drop=True)


def kontrat_ata(semboller, zamanlar, vade_tablosu: pd.DataFrame) -> np.ndarray:
    """Her barın sembolünü, o anda işlem gören vadenin `kontrat` adına çevirir.

    Bir sembolün barı, vadesi o andan sonraki ilk kontrata aittir. Tabloda olmayan sembol,
    son vadesinden sonraki bar ya da vadesi on yıl ileride görünen bar (eski vade tabloda
    eksik) hata verir; sessizce atılmaz ve yanlış vadeye yazılmaz.
    """
    _vade_tablosu_denetle(vade_tablosu)
    b = pd.DataFrame({"sembol": np.asarray(semboller).astype(str),
                      "an": pd.DatetimeIndex(zaman.utc_yap(pd.DatetimeIndex(zamanlar)))})
    vt = vade_tablosu.sort_values("vade")
    cikti = np.empty(len(b), dtype=object)
    for sembol, g in b.groupby("sembol", sort=False):
        v = vt[vt["sembol"] == sembol]
        if v.empty:
            raise ValueError(f"'{sembol}' vade tablosunda yok. Vadeler arası farksa önce süz; "
                             "vadeyse tanımını tabloya ekle.")
        vade = pd.DatetimeIndex(v["vade"])
        i = vade.searchsorted(pd.DatetimeIndex(g["an"] - pd.Timedelta(days=1)))  # vade gününe pay
        son = i == len(vade)
        uzak = ~son & ((vade[np.minimum(i, len(vade) - 1)] - pd.DatetimeIndex(g["an"])) > _EN_UZAK_VADE)
        if son.any() or uzak.any():
            an = g["an"][son | uzak].iloc[0]
            raise ValueError(f"'{sembol}' için {an} anında işlem gören vade tabloda yok (tablodaki "
                             f"vadeler: {', '.join(vade.strftime('%Y-%m-%d'))}). O yılın vadesini "
                             "resmî takvimden `tanim`a ekle.")
        cikti[g.index] = v["kontrat"].to_numpy()[i]
    return cikti


def _vade_tablosu_denetle(vt: pd.DataFrame) -> None:
    """Aynı ad iki vadeyi gösteriyorsa biri ötekinin yerine geçer; sessiz kalmasın."""
    cift = vt["kontrat"].duplicated()
    if cift.any():
        raise ValueError(f"Vade tablosunda '{vt['kontrat'][cift].iloc[0]}' birden çok kez var. "
                         "Tabloyu `vadeler` ile kur; aynı sembollü vadeleri ayrı adlandırır.")


def takvim_kurali(vade_tablosu: pd.DataFrame, seanslar, islem_gunu_once: int,
                  bolge_adi: str, gun_baslangici: str) -> pd.DataFrame:
    """Vadeden `islem_gunu_once` seans önce bir sonraki kontrata geçer.

    seanslar: kullanılacak seans tarihleri. Resmî takvimden alınması tercih edilir;
      veriden alınırsa eksik bir gün geçişi bir seans erkene kaydırır.
    Bir kontrat, vade seansından islem_gunu_once seans öncesine kadar (o seans hariç)
    aktiftir. Vade seansı, vade anının seans tarihidir. islem_gunu_once=0 ise vade
    seansında yeni kontrata geçilir.
    Tablodaki her vadeye sırayla geçer. İnce ara ayları olan üründe (altın gibi) tabloya
    yalnızca kullanılacak aylar verilir; hangileri olduğu ön kayda yazılır.
    Bir seans için aktif kontrat yoksa (bütün vadeler dolmuş) hata verir.
    """
    _vade_tablosu_denetle(vade_tablosu)
    s = pd.Index(sorted(pd.to_datetime(pd.Index(seanslar)).date))
    vt = vade_tablosu.sort_values("vade").reset_index(drop=True).copy()
    vt["vade_seans"] = zaman.seans_tarihi(vt["vade"], bolge_adi, gun_baslangici).values
    # Veri bitişinden sonraki vadeler için sayımı hafta içi günlerle uzat (yaklaşık;
    # yalnızca serinin son birkaç seansını etkiler).
    son_vade = max(vt["vade_seans"])
    uzanti = pd.bdate_range(pd.Timestamp(s[-1]) + pd.Timedelta(days=1),
                            pd.Timestamp(son_vade) + pd.Timedelta(days=1)).date
    s_say = s.append(pd.Index(uzanti)) if len(uzanti) else s
    gecis = []
    for vs in vt["vade_seans"]:
        i = s_say.searchsorted(vs)  # vade seansının (ya da sonrakinin) sırası
        j = max(i - islem_gunu_once, 0)
        gecis.append(s_say[j])
    vt["gecis_seansi"] = gecis
    aktif = []
    for g in s:
        aday = vt[vt["gecis_seansi"] > g]
        if not len(aday):
            raise ValueError(f"{g}: aktif kontrat yok; vade tablosu bu seansı kapsamıyor.")
        aktif.append(aday["kontrat"].iloc[0])
    return pd.DataFrame({"seans": s, "kontrat": aktif})


def hacim_kurali(gunluk_hacim: pd.DataFrame, vade_tablosu: pd.DataFrame,
                 bolge_adi: str, gun_baslangici: str) -> pd.DataFrame:
    """ÖNCEKİ seansta daha geç bir vadenin hacmi aktif vadeninkini geçtiyse ona geçer.

    gunluk_hacim: sütunlar seans, kontrat, hacim (yalnızca düz vadeler).
    Daha geç vadelerin hepsine bakılır ve en hacimlisi seçilir (eşitlikte en yakını).
    Yalnızca bir sonraki vadeye bakmak altında işlemiyordu: Şubat'tan sonraki vade işlem
    görmeyen Mart olduğu için Nisan'a geçiş Şubat dolana kadar bekliyordu.
    Geri dönüş yok: bir kez geçildikten sonra eski vadeye dönülmez.
    İlk seansın vadesi: vade seansı o seanstan sonra olan en yakın kontrat (önceki seans
    olmadığından ince bir ara ay olabilir; ikinci seansta düzelir).
    Vade seansında, hacim geçilmemiş olsa da daha geç vadelerin en hacimlisine geçilir.
    """
    _vade_tablosu_denetle(vade_tablosu)
    vt = vade_tablosu.sort_values("vade").reset_index(drop=True)
    sira = list(vt["kontrat"])
    vade_seans = dict(zip(vt["kontrat"],
                          zaman.seans_tarihi(vt["vade"], bolge_adi, gun_baslangici).values))
    piv = gunluk_hacim.pivot_table(index="seans", columns="kontrat", values="hacim",
                                   aggfunc="sum").fillna(0.0).sort_index()
    fazla = [c for c in piv.columns if c not in vade_seans]
    if fazla:
        raise ValueError(f"Hacim tablosundaki '{fazla[0]}' vade tablosunda yok ({len(fazla)} kontrat). "
                         "Adları `kontrat_ata` ile ver; vadeler arası farkları süz.")
    seanslar = list(piv.index)
    aktif, k = [], None
    for n, g in enumerate(seanslar):
        g = pd.Timestamp(g).date()
        sonraki = [c for c in (sira if k is None else sira[sira.index(k) + 1:]) if vade_seans[c] > g]
        if not sonraki and (k is None or vade_seans[k] <= g):
            raise ValueError(f"{g}: vadesi dolmamış kontrat yok; vade tablosu eksik.")
        if k is None:
            k = sonraki[0]
        elif sonraki:
            h = piv.loc[seanslar[n - 1]]
            aday = max(sonraki, key=lambda c: h.get(c, 0.0))  # eşitlikte ilk, yani en yakın
            if vade_seans[k] <= g or h.get(aday, 0.0) > h.get(k, 0.0):
                k = aday
        aktif.append(k)
    return pd.DataFrame({"seans": seanslar, "kontrat": aktif})


def _kontrat_anahtari_denetle(b: pd.DataFrame) -> None:
    """Bir `kontrat` değeri tek bir vadeyi göstermiyorsa hata verir (bkz. modül başı)."""
    surekli_ad = b["kontrat"].astype(str).str.fullmatch(r".+\.[a-z]\.\d+")
    if surekli_ad.any():
        raise ValueError(f"'{b['kontrat'][surekli_ad.values].iloc[0]}' bir vade değil, sürekli "
                         "sembol: vade değişse de aynı kalır. kontrat olarak instrument_id ver.")
    if "instrument_id" in b.columns:
        n = b.groupby("kontrat")["instrument_id"].nunique()
        if (n > 1).any():
            raise ValueError(f"'{n[n > 1].index[0]}' altında birden çok instrument_id var; iki ayrı "
                             "vade tek kontrat sayılır. Tek sembollü sürekli dosyada kontrat olarak "
                             "instrument_id, bütün vadeleri içeren dosyada `kontrat_ata` adını ver.")


def surekli(barlar: pd.DataFrame, aktif: pd.DataFrame, bolge_adi: str,
            gun_baslangici: str, ayar: str) -> pd.DataFrame:
    """Aktif vadeleri birleştirip sürekli seri üretir.

    barlar: index UTC zaman damgası; sütunlar kontrat, open, high, low, close (+ ek).
            Birden fazla kontratın barları aynı tabloda olabilir.
    aktif:  seans -> kontrat (takvim_kurali ya da hacim_kurali çıktısı).
    ayar:   'yok' | 'fark' | 'oran'. Geriye doğru ayar; roll farkı, eski kontratın
            son barı ile yeni kontratın AYNI andaki barı arasından ölçülür.

    Çıktıya iki sütun eklenir:
      getiri: aynı kontratın bir önceki barına göre basit getiri (kontratlar arası
              karıştırılmaz; roll'dan sonraki ilk bar, yeni kontratın kendi önceki
              barına göre hesaplanır).
      roll_farki: roll noktalarında uygulanan fark/oran (diğer satırlarda NaN).
    """
    if ayar not in {"yok", "fark", "oran"}:
        raise ValueError("ayar: 'yok' | 'fark' | 'oran' — açıkça seçilmeli.")
    _kontrat_anahtari_denetle(barlar)
    b = barlar.copy()
    b.index = pd.DatetimeIndex(zaman.utc_yap(b.index))
    b = b.sort_index()
    b["getiri"] = b.groupby("kontrat")["close"].pct_change()
    b["seans"] = zaman.seans_tarihi(b.index, bolge_adi, gun_baslangici).values
    harita = dict(zip(pd.to_datetime(aktif["seans"]).dt.date, aktif["kontrat"]))
    istenen = b["seans"].map(harita)
    eksik = set(istenen.dropna()) - set(b["kontrat"])
    if eksik:
        raise ValueError(f"Aktif vade '{sorted(map(str, eksik))[0]}' barlarda hiç yok; adlar tutmuyorsa "
                         "o seanslar sessizce düşerdi. İki tabloda da `kontrat_ata` adını kullan.")
    secili = b[b["kontrat"].values == istenen.values].copy()

    secili["roll_farki"] = np.nan
    if ayar == "yok" or secili.empty:
        return secili

    # Roll noktaları: kontratın değiştiği ilk seans
    kontrat_s = secili.groupby("seans")["kontrat"].first()
    degisim = kontrat_s.ne(kontrat_s.shift()) & kontrat_s.shift().notna()
    fiyat_sut = [c for c in ["open", "high", "low", "close"] if c in secili.columns]
    carpanlar = pd.Series(1.0 if ayar == "oran" else 0.0, index=secili.index)
    for seans in kontrat_s.index[degisim]:
        eski = kontrat_s.shift().loc[seans]
        yeni = kontrat_s.loc[seans]
        onceki_seans_barlari = secili[(secili["seans"] < seans)]
        if onceki_seans_barlari.empty:
            continue
        son_an = onceki_seans_barlari.index.max()
        e = b[(b.index == son_an) & (b["kontrat"] == eski)]["close"]
        y = b[(b.index <= son_an) & (b["kontrat"] == yeni)]["close"]
        if e.empty or y.empty or y.index.max() != son_an:
            raise ValueError(f"{seans}: roll farkı için {eski} ve {yeni} aynı anda "
                             f"barı yok ({son_an}). Roll noktasını ya da veriyi kontrol et.")
        once = secili.index < secili[secili["seans"] == seans].index.min()
        if ayar == "fark":
            f = float(y.iloc[-1] - e.iloc[0])
            carpanlar[once] += f
        else:
            f = float(y.iloc[-1] / e.iloc[0])
            carpanlar[once] *= f
        secili.loc[secili[secili["seans"] == seans].index.min(), "roll_farki"] = f
    for c in fiyat_sut:
        secili[c] = secili[c] + carpanlar if ayar == "fark" else secili[c] * carpanlar
    return secili
