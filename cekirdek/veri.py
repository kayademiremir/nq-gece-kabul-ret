"""Veri kopyası ve kayıtlı yükleme (Metodoloji §2 Veri, §4.3 Holdout).

Kaynak kökü Data's/'tır (kayıttaki `kaynak` o köke göreli yoldur).

- `kopyala`: Data's/'tan girişime yalnızca holdout sınırından ÖNCEKİ satırları kopyalar.
  Holdout satırları girişim klasörüne hiç gelmez.
- `holdout_ac`: aynı kaynakların holdout dilimini önce geçici klasöre kopyalar, bakışı
  kaydeder, sonra veri/holdout/'a taşır. Yarıda kalırsa yeniden çalıştırılabilir.
  Holdout'u yalnızca açılışta adı verilen denemeler okuyabilir; başka bir deneme için
  yeniden açmak yeni bir bakıştır. Claude Code kancası holdout açmayı kullanıcı
  onayına bağlar.
- `ileri_test_ac`: aynısını holdout'tan sonraki ileri test dönemi için yapar (veri/ileri/).
  İleri test denemesi, zaten açılmış holdout'u da okuyabilir (dönem sınırında süreklilik
  için, ör. önceki günün kapanışı): açılmış holdout artık holdout değildir (§4.3) ve
  ileri test açılışı kullanıcı onaylıdır. Bu okuma erişim günlüğüne ayrıca işaretlenir.
- Kaynaklar açılıştan ÖNCE kaydedilir: bir dönem açıldıktan sonra kaydedilen kaynağın o
  dönemdeki satırları dilimlenmez.
- `yukle`: girişim verisini yalnızca defterde kayıtlı ve sonucu henüz yazılmamış
  deneme kimlikleriyle verir; örneklem içinde kilitli dilim varsa onun satırlarını keser;
  her erişimi .erisim.jsonl'e yazar. Denetim kopyası aynı kilit kararıyla (`_okuma_izni`)
  ama dosyayı belleğe almadan, parça parça yazılır (`_kopya_yaz`).
- Yeniden kullanılan holdout: `holdout_ac` dönemin evrende kaç girişime dokunduğunu (u)
  açılışta yeniden sayar ve kaydeder (Metodoloji §2, v2.4).
- Denetim (20.12.2026): amacı `denetim` olan deneme AÇILMIŞ holdout'u, açılmış ileri
  testi ve açılmış dilimi de okur. Neden: kilitli veri açılmamış dönemlerdir (Metodoloji
  §2); GO öncesi bağımsız yeniden hesap holdout sonucunu da hesaplar (§4.1). Açılmamış
  dönem ve dilim denetime de kapalıdır. İlk okuma günlüğe yazılır (`cekirdek/denetci.py`).

Zaman filtresi satırın indeks damgasına göre yapılır: OHLCV'de bar BAŞLANGICI
(ts_event), diğer Databento şemalarında ts_recv. Bu yüzden OHLCV'de holdout sınırı bar
aralığına hizalı olmalıdır (ör. ohlcv-1d için gün başı UTC); hizasızsa araç reddeder.

Desteklenen biçimler: .dbn.zst/.dbn (Databento), Databento .zip (içindeki .dbn.zst
dosyaları şemaya göre ayrı çıktılara), .parquet, .csv, Binance Vision .zip'i (içinde tek
CSV) ya da böyle zip'lerden oluşan bir klasör, günlük parquet zip'i ya da klasörü. Başka
bir biçim gerekirse araç atlatılmaz; kullanıcıyla konuşulup buraya eklenir.

Günlük parquet zip'i (29.12.2026): içinde `NQ/2018-01-02.parquet` gibi günlük dosyalar olan
zip ya da böyle zip'lerin klasörü (NQ TBBO) TEK kaynaktır. zaman_sutunu verilir; sütun ya da
parquet indeksi olabilir, verilmezse hata mesajı dosyadaki sütunları yazar. Tamsayı zamanın
birimi (ms, µs, ns) her dosyada değerinden anlaşılır. Dosya adındaki günün hangi saat dilimine
göre olduğu da veriden bulunur (GUNLUK_BOLGELER): bütün dosyaların bütün satırları aynı
dilimde kendi gününe düşmeli, yoksa araç durur. Bulunan birim ve dilim kopyanın kaydına
(`is_cikti` içinde `gunluk`) yazılır. NQ TBBO'da birim milisaniye, gün New York günüdür: bir
dosya ertesi UTC gününe 4–5 saat taşar. Bu yüzden dönem kesimi dosya adıyla değil satırın
damgasıyla yapılır; yalnızca dönemden bir günden uzak dosyalar hiç açılmaz.

Gün içi pencere (29.12.2026): `pencereler` (ör. ["10:00-10:05", "15:29-15:35"]) ve
`pencere_bolgesi` (ör. New_York) verilirse her günün yalnızca bu yerel saatleri kopyalanır;
başlangıç dahil, bitiş hariç. Saat, her satır için o günün yaz saatine göre çevrilir. Pencere
kaynağın kaydına yazılır: holdout ve ileri test açılınca aynısı uygulanır.

Binance klasörü (24.12.2026): `klines_1d` gibi bir klasör TEK kaynaktır: bütün coinler ve
aylar `symbol` sütunuyla tek çıktıya yazılır (arşivde klasör başına ~20 bin dosya var; dosya
başına ayrı kopya ayrı kayıt ve commit demekti). `sembol_filtre` yalnızca seçilen coinleri
okur; zaman_sutunu verilmez. Mumlarda indeks bar BAŞLANGICIDIR (open_time). Coin adı ve
dönem dosya adından gelir; tamamen istenen dönemin dışında kalan dosya hiç açılmaz. Araç
tahmin etmez, durur: başlıksız dosya yalnızca mumda kabul edilir (sütun sırası Binance'in
README'sinde yazılı), tanınmayan başlık, dönemi dosya adıyla uyuşmayan satır ve belirsiz
zaman birimi hatadır. Zaman birimi dosyadan anlaşılır: spot veri 2025'ten itibaren
mikrosaniyedir (aynı README), gerisi milisaniye. Satırlar ham haliyle kopyalanır:
`liquidationSnapshot` (tasfiye emirleri) dosyalarında her satır iki kez yazılıdır, tekrarı
girişim kodu atar.
"""
from __future__ import annotations

import io
import re
import shutil
import zipfile
import zlib
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from . import KOK, VERI_KOK, defter
from .zaman import bolge as bolge_adi

PARCA = 2_000_000
ZIP_YAN_DOSYALAR = {"metadata.json", "condition.json", "manifest.json", "symbology.json"}
OHLCV_ARALIK = {"ohlcv-1s": "1s", "ohlcv-1m": "1min", "ohlcv-1h": "1h", "ohlcv-1d": "1D",
                **{f"ohlcv-{n}m": f"{n}min" for n in (3, 5, 15, 30)},   # Binance mum aralıkları
                **{f"ohlcv-{n}h": f"{n}h" for n in (2, 4, 6, 8, 12)}}
BINANCE_AD = re.compile(r"(?P<sembol>.+)-(?P<tur>fundingRate|metrics|liquidationSnapshot|\d+(?:s|m|h|d|w|mo))"
                        r"-(?P<donem>\d{4}-\d{2}(?:-\d{2})?)\.zip")
BINANCE_MUM = ["open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
               "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]
BINANCE_ZAMAN = {"fundingRate": "calc_time", "metrics": "create_time",  # mum dışındaki türler
                 "liquidationSnapshot": "time"}
BINANCE_METIN = {"side", "order_type", "time_in_force", "order_status"}  # tasfiye emrinin metin sütunları
BINANCE_PAY = pd.Timedelta(days=2)   # dosya adındaki dönemin iki yanında kabul edilen taşma
GUNLUK_AD = re.compile(r"(?P<klasor>.*/)?(?P<gun>\d{4}-\d{2}-\d{2})\.parquet")
GUNLUK_PAY = pd.Timedelta(days=1)    # dosyadaki gün UTC günü olmayabilir; dosya seçiminde bırakılan pay
GUNLUK_BOLGELER = ("UTC", "America/New_York", "America/Chicago")
ZAMAN_BIRIMI = (("ms", 10**12), ("us", 10**15), ("ns", 10**18))   # 1970'ten beri; 2001–2286 arası


def _kaynak_koku(evren: str) -> Path:
    """Bütün evrenler yalnızca Data's/'tan okur (demoların sentetik klasörleri 21.12.2026'da
    kaldırıldı)."""
    return VERI_KOK.resolve()


def _kaynak_dogrula(kaynak: str | Path, evren: str) -> Path:
    """Kaynak yolu: tam yol, çalışma klasörüne göre, depo köküne göre ("Data's/...")
    ya da kaynak köküne göre ("1_Endeks/..."). Kaynak kökünün
    dışındaki bir dosya kabul edilmez."""
    kok = _kaynak_koku(evren)
    p = Path(str(kaynak))
    adaylar = [p] if p.is_absolute() else [Path.cwd() / p, KOK / p, kok / p]
    adaylar = [a.resolve() for a in adaylar]
    icerde = [a for a in adaylar if kok in a.parents]
    if not icerde:
        raise defter.DefterHatasi(f"{evren} evreninde kaynak {kok.name}/ altında olmalı: {kaynak}")
    for a in icerde:
        if a.exists():
            return a
    raise defter.DefterHatasi(f"Kaynak yok: {icerde[0]}")


def _binance_dosyalari(p: Path) -> list[tuple[Path, str, str, pd.Timestamp, pd.Timestamp]]:
    """(yol, sembol, tür, dönem başı, dönem sonu); klasörde tek tür olmalı."""
    yollar = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
    eslesen = [(y, BINANCE_AD.fullmatch(y.name)) for y in yollar]
    yabanci = [y.name for y, m in eslesen if m is None]
    if yabanci or not eslesen:
        raise defter.DefterHatasi(f"{p.name}: Binance adıyla uyuşmayan dosya var: {yabanci[:3]}. Araç bu "
                                  "biçimi bilmiyor; kullanıcıyla konuş." if yabanci else f"{p.name}: klasör boş.")
    turler = {m["tur"] for _, m in eslesen}
    # Fiyat ve premium index mumlarının dosya adları aynıdır; üst klasör verilirse karışırlar.
    if len(turler) > 1 or len({y.name for y in yollar}) < len(yollar):
        raise defter.DefterHatasi(f"{p.name}: klasörde birden çok veri türü var ({sorted(turler)}). "
                                  "Tek türün klasörünü ver (ör. binance_um/klines_1d).")
    cikti = []
    for y, m in eslesen:
        b = pd.Timestamp(m["donem"], tz="UTC")
        e = b + (pd.Timedelta(days=1) if len(m["donem"]) == 10 else pd.offsets.MonthBegin(1))
        cikti.append((y, m["sembol"], m["tur"], b, e))
    return cikti


def _zaman_birimi(s: pd.Series) -> str:
    """1970'ten beri sayılan tamsayı zamanın birimi; bütün değerler aynı birimde olmalı."""
    for birim, alt in ZAMAN_BIRIMI:
        if s.min() >= alt and s.max() < 10 * alt:
            return birim
    raise ValueError(f"'{s.name}' zaman birimi belirsiz ({s.min()} – {s.max()})")


def _binance_zamani(s: pd.Series, naive_utc: bool) -> pd.DatetimeIndex:
    if pd.api.types.is_integer_dtype(s):
        return pd.DatetimeIndex(pd.to_datetime(s, unit=_zaman_birimi(s), utc=True)).as_unit("ns")
    t =pd.to_datetime(s)
    if t.dt.tz is None and not naive_utc:
        raise ValueError(f"'{s.name}' dilimsiz (naive). UTC olduğu README ya da kaynak belgeyle "
                         "doğrulandıysa naive_utc=True (--naive-utc) ver")
    return pd.DatetimeIndex(pd.to_datetime(s, utc=True)).as_unit("ns")


def _binance_oku(yol: Path, sembol: str, tur: str, b, e, naive_utc: bool) -> pd.DataFrame:
    """Tek Binance zip'i; hata mesajı dosyanın adını taşır."""
    try:
        with zipfile.ZipFile(yol) as z:
            uyeler = z.namelist()
            if len(uyeler) != 1 or not uyeler[0].endswith(".csv"):
                raise ValueError(f"zip içinde tek CSV bekleniyordu: {uyeler[:3]}")
            ham = z.read(uyeler[0])
        ilk = ham.split(b"\n", 1)[0].decode("utf-8-sig").strip().split(",")
        mum = tur not in BINANCE_ZAMAN
        zaman = "open_time" if mum else BINANCE_ZAMAN[tur]
        basliksiz = ilk[0].isdigit()
        if basliksiz and not (mum and len(ilk) == len(BINANCE_MUM)):
            raise ValueError(f"başlık satırı yok ({len(ilk)} sütun); sütunlar tahmin edilmez")
        if not basliksiz and (ilk != BINANCE_MUM if mum else zaman not in ilk):
            raise ValueError(f"tanınmayan başlık: {ilk}")
        adlar = BINANCE_MUM if mum else ilk
        metin = {"symbol", *BINANCE_ZAMAN.values(), "open_time", "close_time"}
        df = pd.read_csv(io.BytesIO(ham), header=None, names=adlar, skiprows=0 if basliksiz else 1,
                         usecols=[a for a in adlar if a != "ignore"], encoding="utf-8-sig",
                         dtype={a: str if a in BINANCE_METIN else "float64" for a in adlar if a not in metin})
        if df.empty:
            raise ValueError("satır yok")
        if "symbol" in df.columns:
            if not (df["symbol"] == sembol).all():
                raise ValueError(f"'symbol' sütunu dosya adıyla uyuşmuyor: {df['symbol'].unique()[:3]}")
            df = df.drop(columns="symbol")
        t = _binance_zamani(df[zaman], naive_utc)
        if t.min() < b - BINANCE_PAY or t.max() >= e + BINANCE_PAY:
            raise ValueError(f"satırlar dosya adındaki dönemin dışında: {t.min()} – {t.max()}")
        if mum:
            df["close_time"] = _binance_zamani(df["close_time"], naive_utc)
        df = df.set_index(t.rename(zaman)).drop(columns=zaman)
        df.insert(0, "symbol", sembol)
        return df
    except (ValueError, TypeError, zipfile.BadZipFile, zlib.error) as h:
        raise defter.DefterHatasi(f"{yol.name}: {h}. Araç tahmin etmez; kullanıcıyla konuş.") from h


def _binance_parcalari(p: Path, zaman_sutunu, naive_utc, bas, bit, sembol_filtre):
    dosyalar = _binance_dosyalari(p)
    tur = dosyalar[0][2]
    if tur not in BINANCE_ZAMAN and f"ohlcv-{tur}" not in OHLCV_ARALIK:
        raise defter.DefterHatasi(f"Araç {tur} mum aralığını bilmiyor; kullanıcıyla konuş.")
    if zaman_sutunu:
        raise defter.DefterHatasi("Binance zip'inde zaman_sutunu verilmez; araç türden bilir.")
    sema = "tablo" if tur in BINANCE_ZAMAN else f"ohlcv-{tur}"
    biriken, n = [], 0
    for yol, sembol, _, b, e in dosyalar:
        if sembol_filtre and not re.fullmatch(sembol_filtre, sembol):
            continue
        if (bit is not None and b - BINANCE_PAY >= bit) or (bas is not None and e + BINANCE_PAY <= bas):
            continue
        df = _binance_oku(yol, sembol, tur, b, e, naive_utc)
        if biriken and list(df.columns) != list(biriken[0].columns):
            raise defter.DefterHatasi(f"{yol.name}: sütunlar önceki dosyalardan farklı: {list(df.columns)}")
        biriken.append(df)
        n += len(df)
        if n >= PARCA:
            yield sema, pd.concat(biriken)
            biriken, n = [], 0
    if biriken:
        yield sema, pd.concat(biriken)


def _gunluk_zipleri(p: Path) -> list[Path] | None:
    """p günlük parquet zip'i ya da böyle zip'lerin klasörüyse zip'leri, değilse None döner."""
    yollar = sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
    if not yollar or any(y.suffix != ".zip" or BINANCE_AD.fullmatch(y.name) for y in yollar):
        return None
    parquet_var = False
    for y in yollar:
        try:
            with zipfile.ZipFile(y) as z:
                parquet_var |= any(u.endswith(".parquet") for u in z.namelist())
        except zipfile.BadZipFile as h:
            raise defter.DefterHatasi(f"{y.name}: zip açılamıyor ({h}).") from h
    return yollar if parquet_var else None


def _gunluk_dosyalari(zipler: list[Path]) -> list[tuple[pd.Timestamp, Path, str]]:
    """(gün, zip, zip içindeki dosya), güne göre sıralı. Aynı gün iki kez olamaz; dosyalar tek
    alt klasörde (tek enstrüman) olmalı."""
    gunler, klasorler = {}, set()
    for y in zipler:
        with zipfile.ZipFile(y) as z:
            for u in z.namelist():
                if u.endswith("/") or Path(u).name in ZIP_YAN_DOSYALAR:
                    continue
                m = GUNLUK_AD.fullmatch(u)
                if not m:
                    raise defter.DefterHatasi(f"{y.name}: adı YYYY-AA-GG.parquet olmayan dosya var: {u}. "
                                              "Araç tahmin etmez; kullanıcıyla konuş.")
                if m["gun"] in gunler:
                    raise defter.DefterHatasi(f"{m['gun']} günü iki kez var: {gunler[m['gun']][0].name}, {y.name}.")
                gunler[m["gun"]] = (y, u)
                klasorler.add(m["klasor"])
    if len(klasorler) > 1:
        raise defter.DefterHatasi(f"Zip'lerde birden çok alt klasör var: {sorted(map(str, klasorler))}. "
                                  "Tek enstrümanın zip'ini ver.")
    return [(pd.Timestamp(g, tz="UTC"), *gunler[g]) for g in sorted(gunler)]


def _gunluk_oku(ham: bytes, uye: str, zaman_sutunu, naive_utc) -> pd.DataFrame:
    if not zaman_sutunu:
        sema = pq.read_schema(io.BytesIO(ham))
        raise defter.DefterHatasi("parquet için zaman_sutunu verilmeli. Dosyadaki sütunlar: "
                                  + ", ".join(f"{a.name} ({a.type})" for a in sema))
    df = _zamana_indeksle(pd.read_parquet(io.BytesIO(ham)), uye, zaman_sutunu, naive_utc)
    if df.index.hasnans:
        raise defter.DefterHatasi(f"{uye}: '{zaman_sutunu}' boş olan satır var.")
    return df


def _gun_bolgeleri(idx: pd.DatetimeIndex, gun: pd.Timestamp, uye: str, adaylar: list[str]) -> list[str]:
    """Adaylardan, dosyanın bütün satırlarının dosya adındaki güne düştüğü saat dilimleri."""
    ilk, son = idx.min(), idx.max()
    uyan = [b for b in adaylar if ilk.tz_convert(b).date() == gun.date() == son.tz_convert(b).date()]
    if not uyan:
        raise defter.DefterHatasi(
            f"{uye}: satırlar dosya adındaki günün dışında: {ilk} – {son} (denenen saat dilimleri: "
            f"{', '.join(adaylar)}; önceki dosyalar da bunlara uydu). Araç tahmin etmez; kullanıcıyla konuş.")
    return uyan


def _gunluk_parcalari(zipler: list[Path], zaman_sutunu, naive_utc, bas, bit):
    dosyalar = [(gun, yol, uye) for gun, yol, uye in _gunluk_dosyalari(zipler)
                if (bit is None or gun - GUNLUK_PAY < bit)
                and (bas is None or gun + pd.Timedelta(days=1) + GUNLUK_PAY > bas)]
    acik = {y: zipfile.ZipFile(y) for y in dict.fromkeys(yol for _, yol, _ in dosyalar)}
    biriken, n, sutunlar = [], 0, None
    ozet = {"dosya": 0, "birim": {}, "gun_dilimi": list(GUNLUK_BOLGELER)}

    def parca():
        d = pd.concat(biriken)
        d.attrs["gunluk"] = dict(ozet)
        return "tablo", d

    try:
        for gun, yol, uye in dosyalar:
            try:
                df = _gunluk_oku(acik[yol].read(uye), uye, zaman_sutunu, naive_utc)
            except (zipfile.BadZipFile, zlib.error, pa.ArrowInvalid) as h:
                raise defter.DefterHatasi(f"{yol.name} / {uye}: okunamadı ({h}).") from h
            if df.empty:
                continue
            ozet["dosya"] += 1
            ozet["gun_dilimi"] = _gun_bolgeleri(df.index, gun, uye, ozet["gun_dilimi"])
            birimler = ozet["birim"].setdefault(yol.name, [])
            if df.attrs["birim"] not in birimler:
                birimler.append(df.attrs["birim"])
            if sutunlar is not None and list(df.columns) != sutunlar:
                raise defter.DefterHatasi(f"{uye}: sütunlar önceki dosyalardan farklı: {list(df.columns)}")
            sutunlar = list(df.columns)
            biriken.append(df)
            n += len(df)
            if n >= PARCA:
                yield parca()
                biriken, n = [], 0
        if biriken:
            yield parca()
    finally:
        for z in acik.values():
            z.close()


def _zamana_indeksle(df: pd.DataFrame, ad: str, zaman_sutunu: str, naive_utc: bool) -> pd.DataFrame:
    """zaman_sutunu'nu (sütun ya da parquet indeksi) UTC zaman indeksi yapar."""
    if zaman_sutunu not in df.columns and zaman_sutunu in df.index.names:
        df = df.reset_index()
    if zaman_sutunu not in df.columns:
        raise defter.DefterHatasi(f"{ad}: '{zaman_sutunu}' yok. Sütunlar: {list(df.columns)}, "
                                  f"indeks: {list(df.index.names)}")
    t, birim = df[zaman_sutunu], "tarih"
    if pd.api.types.is_integer_dtype(t) and len(t):
        try:
            birim = _zaman_birimi(t)
        except ValueError as h:
            raise defter.DefterHatasi(f"{ad}: {h}. Araç tahmin etmez; kullanıcıyla konuş.") from h
        t = pd.to_datetime(t, unit=birim, utc=True).dt.as_unit("ns")   # 1970'ten beri sayı UTC'dir
    else:
        t = pd.to_datetime(t)
    if t.dt.tz is None:
        if not naive_utc:
            raise defter.DefterHatasi(
                f"{ad}: '{zaman_sutunu}' dilimsiz (naive). UTC olduğu README ya da kaynak "
                "belgeyle doğrulandıysa naive_utc=True (--naive-utc) ver.")
        t = t.dt.tz_localize("UTC")
    else:
        t = t.dt.tz_convert("UTC")
    df = df.set_index(pd.DatetimeIndex(t, name=zaman_sutunu)).drop(columns=[zaman_sutunu])
    df.attrs = {"birim": birim}
    return df


def _pencere_coz(pencereler: list[str] | None, bolge: str | None) -> dict | None:
    """Kaynağın kaydına yazılan pencere: {"bolge", "saatler"}; pencere istenmediyse None."""
    if not pencereler:
        if bolge:
            raise defter.DefterHatasi("Pencere bölgesi verildi ama pencere yok.")
        return None
    if not bolge:
        raise defter.DefterHatasi("Pencere yerel saattir; bölgesi de verilmeli (ör. New_York).")
    try:
        pd.Timestamp("2024-01-01", tz="UTC").tz_convert(bolge_adi(bolge))
    except Exception as h:
        raise defter.DefterHatasi(f"Bilinmeyen saat dilimi: {bolge}") from h
    for p in pencereler:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d-(([01]\d|2[0-3]):[0-5]\d|24:00)", p) or p[:5] >= p[6:]:
            raise defter.DefterHatasi(f"Pencere aynı gün içinde ve SS:DD-SS:DD biçiminde olmalı: {p}. Gece "
                                      "yarısını geçen pencere ikiye bölünür (23:50-24:00 ve 00:00-00:10).")
    return {"bolge": bolge_adi(bolge), "saatler": list(pencereler)}


def _pencere_maskesi(idx: pd.DatetimeIndex, pencere: dict):
    yerel = idx.tz_convert(pencere["bolge"])
    dk = yerel.hour * 60 + yerel.minute
    m = pd.Series(False, index=range(len(idx))).values
    for p in pencere["saatler"]:
        b, e = (int(x[:2]) * 60 + int(x[3:]) for x in p.split("-"))
        m |= (dk >= b) & (dk < e)
    return m


def _parcalar(p: Path, zaman_sutunu: str | None, naive_utc: bool, bas=None, bit=None,
              sembol_filtre: str | None = None):
    """(sema_adi, DataFrame) parçaları üretir; index UTC zaman damgası. bas, bit ve
    sembol_filtre yalnızca çok dosyalı kaynakta gereksiz dosyaları açmamak içindir;
    satırları çağıran keser."""
    ad = p.name
    gunluk = _gunluk_zipleri(p) if p.is_dir() or ad.endswith(".zip") else None
    if gunluk:
        yield from _gunluk_parcalari(gunluk, zaman_sutunu, naive_utc, bas, bit)
    elif p.is_dir() or BINANCE_AD.fullmatch(ad):
        yield from _binance_parcalari(p, zaman_sutunu, naive_utc, bas, bit, sembol_filtre)
    elif ad.endswith(".dbn.zst") or ad.endswith(".dbn"):
        import databento as db
        st = db.DBNStore.from_file(str(p))
        for df in st.to_df(count=PARCA):
            yield str(st.schema), df
    elif ad.endswith(".zip"):
        import databento as db
        with zipfile.ZipFile(p) as z:
            uyeler = sorted(z.namelist())
            bilinmeyen = [u for u in uyeler if not (u.endswith(".dbn.zst") or u.endswith(".dbn"))
                          and Path(u).name not in ZIP_YAN_DOSYALAR and not u.endswith("/")]
            if bilinmeyen:
                raise defter.DefterHatasi(f"Zip içinde .dbn dışı veri dosyası var: {bilinmeyen[:3]}. "
                                          "Araç bu biçimi bilmiyor; kullanıcıyla konuş.")
            for uye in uyeler:
                if not (uye.endswith(".dbn.zst") or uye.endswith(".dbn")):
                    continue
                # Not: üye belleğe bütün olarak alınır; çok büyük üyelerde RAM'e dikkat.
                st = db.DBNStore.from_bytes(io.BytesIO(z.read(uye)))
                for df in st.to_df(count=PARCA):
                    yield str(st.schema), df
    elif ad.endswith(".parquet") or ad.endswith(".csv"):
        if not zaman_sutunu:
            raise defter.DefterHatasi("parquet/csv için zaman_sutunu verilmeli.")
        df = pd.read_parquet(p) if ad.endswith(".parquet") else pd.read_csv(p)
        yield "tablo", _zamana_indeksle(df, ad, zaman_sutunu, naive_utc)
    else:
        raise defter.DefterHatasi(f"Araç bu biçimi bilmiyor: {ad}. Atlatma; kullanıcıyla konuş.")


def _dilimle_yaz(p: Path, hedef_klasor: Path, hedef_ad: str, bas, bit,
                 zaman_sutunu, sembol_filtre, naive_utc: bool = False,
                 pencere: dict | None = None) -> dict:
    yazicilar: dict[str, tuple[pq.ParquetWriter, Path]] = {}
    satir: dict[str, int] = {}
    gunluk: dict = {}
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    try:
        for sema, df in _parcalar(p, zaman_sutunu, naive_utc, bas, bit, sembol_filtre):
            gunluk = df.attrs.get("gunluk", gunluk)
            df.attrs = {}   # özet kayda yazılır, parquet'in içine değil
            aralik = OHLCV_ARALIK.get(sema)
            for sinir in (bas, bit):
                if aralik and sinir is not None and sinir != sinir.floor(aralik):
                    raise defter.DefterHatasi(f"{sema}: sınır {sinir} bar aralığına ({aralik}) "
                                              "hizalı değil; sınırdaki bar yanlış tarafa düşer.")
            if sembol_filtre and "symbol" not in df.columns:
                raise defter.DefterHatasi(f"sembol_filtre verildi ama {sema} verisinde 'symbol' sütunu yok.")
            idx = pd.DatetimeIndex(df.index)
            if idx.tz is None:
                idx = idx.tz_localize("UTC")
            m = pd.Series(True, index=range(len(df))).values
            if bas is not None:
                m &= (idx >= bas)
            if bit is not None:
                m &= (idx < bit)
            if sembol_filtre:
                m &= df["symbol"].astype(str).str.fullmatch(sembol_filtre).values
            if pencere:
                m &= _pencere_maskesi(idx, pencere)
            df = df[m]
            if df.empty:
                continue
            df = df.copy()
            for c in df.columns:
                if isinstance(df[c].dtype, pd.CategoricalDtype):
                    df[c] = df[c].astype(str)
            tablo = pa.Table.from_pandas(df, preserve_index=True)
            if sema not in yazicilar:
                ad = hedef_ad if sema == "tablo" else f"{hedef_ad}.{sema}"
                yol = hedef_klasor / f"{ad}.parquet"
                if yol.exists():
                    raise defter.DefterHatasi(f"Hedef zaten var: {yol}")
                yazicilar[sema] = (pq.ParquetWriter(str(yol), tablo.schema), yol)
                satir[sema] = 0
            yaz, _ = yazicilar[sema]
            yaz.write_table(tablo.cast(yaz.schema))
            satir[sema] += len(df)
    finally:
        for yaz, _ in yazicilar.values():
            yaz.close()
    return {s: {"dosya": yazicilar[s][1].name, "satir": satir[s], **({"gunluk": gunluk} if gunluk else {})}
            for s in yazicilar}


def _holdout_satir_say(p: Path, bas, bit, zaman_sutunu, sembol_filtre, naive_utc,
                       pencere: dict | None = None) -> int:
    """Kaynağın [bas, bit) dilimindeki satır sayısı; hiçbir şey yazmaz."""
    n = 0
    for _, df in _parcalar(p, zaman_sutunu, naive_utc, bas, bit, sembol_filtre):
        idx = pd.DatetimeIndex(df.index)
        idx = idx.tz_localize("UTC") if idx.tz is None else idx
        m = idx >= bas
        if bit is not None:
            m &= idx < bit
        if sembol_filtre:
            if "symbol" not in df.columns:
                raise defter.DefterHatasi("sembol_filtre verildi ama veride 'symbol' sütunu yok.")
            m &= df["symbol"].astype(str).str.fullmatch(sembol_filtre).values
        if pencere:
            m &= _pencere_maskesi(idx, pencere)
        n += int(m.sum())
    return n


def kopyala(girisim, kaynak, hedef_ad: str, zaman_sutunu: str | None = None,
            sembol_filtre: str | None = None, bas: str | None = None,
            naive_utc: bool = False, yalniz_holdout: bool = False,
            pencereler: list[str] | None = None, pencere_bolgesi: str | None = None) -> dict:
    """pencereler, pencere_bolgesi: günün yalnızca bu yerel saatleri (bkz. modül başı).
    yalniz_holdout: kaynak tamamen holdout dönemindeyse (örneklem içi dilimi boş),
    hiçbir satır kopyalanmadan kaydedilir; holdout açıldığında dilimlenir. Açıkça
    istenir: boş bir kopyanın sessizce kaydedilmesi bir filtre hatasını gizleyebilir.
    (FazDemoA pürüzü, kullanıcı onayı 14.12.2026.)"""
    g = defter.girisim_yolu(girisim)
    ayar = defter.ayar_oku(g)
    if ayar["holdout"] is None:
        raise defter.DefterHatasi("Önce holdout sınırı tanımlanmalı (ön kayıt §4).")
    p = _kaynak_dogrula(kaynak, ayar["evren"])
    pencere = _pencere_coz(pencereler, pencere_bolgesi)
    bas_t = pd.Timestamp(defter._utc_iso(bas)) if bas else None
    ho =pd.Timestamp(ayar["holdout"]["baslangic"])
    if bas_t is not None and bas_t >= ho:
        raise defter.DefterHatasi("bas, holdout başlangıcından önce olmalı.")
    if any(v["hedef_ad"] == hedef_ad for v in ayar["veri"]):
        raise defter.DefterHatasi(f"'{hedef_ad}' adıyla bir kopya zaten var.")
    is_k = g / "veri" / "is"
    gecici = g / "veri" / f".kopya_gecici_{hedef_ad}"
    if gecici.exists():
        shutil.rmtree(gecici)  # önceki yarım kalmış kopya
    try:
        cikti = _dilimle_yaz(p, gecici, hedef_ad, bas_t, ho, zaman_sutunu,
                             sembol_filtre, naive_utc, pencere)
        if cikti and yalniz_holdout:
            raise defter.DefterHatasi("yalniz_holdout verildi ama kaynağın örneklem içi satırları "
                                      "var; normal kopya kullan.")
        if not cikti and not yalniz_holdout:
            raise defter.DefterHatasi("Kopyalanacak satır yok (dönem tamamen holdout'ta ya da "
                                      "filtre hiçbir satırı seçmedi). Kayıt yazılmadı. Kaynak "
                                      "tamamen holdout'taysa --yalniz-holdout ile kaydedilir.")
        if not cikti:
            hb = ayar["holdout"].get("bitis")
            n = _holdout_satir_say(p, ho, pd.Timestamp(hb) if hb else None, zaman_sutunu,
                                   sembol_filtre, naive_utc, pencere)
            il =ayar.get("ileri")
            if not n and il:
                n = _holdout_satir_say(p, pd.Timestamp(il["baslangic"]),
                                       pd.Timestamp(il["bitis"]) if il.get("bitis") else None,
                                       zaman_sutunu, sembol_filtre, naive_utc, pencere)
            if not n:
                raise defter.DefterHatasi("Kaynağın holdout ya da ileri test döneminde de satırı "
                                          "yok. Kayıt yazılmadı.")
        for dl in (ayar.get("dilimler") or {}).values():  # sonradan eklenen OHLCV kopyası
            defter._dilim_hizasi({"veri": [{"is_cikti": cikti}]}, dl["baslangic"], dl["bitis"])
        is_k.mkdir(parents=True, exist_ok=True)
        for c in cikti.values():
            if (is_k / c["dosya"]).exists():
                raise defter.DefterHatasi(f"Hedef zaten var: {is_k / c['dosya']}")
        for c in cikti.values():
            (gecici / c["dosya"]).rename(is_k / c["dosya"])
    finally:
        if gecici.exists():
            shutil.rmtree(gecici)
    kayit = {"kaynak": str(p.relative_to(_kaynak_koku(ayar["evren"]))), "hedef_ad": hedef_ad,
             "zaman_sutunu": zaman_sutunu, "sembol_filtre": sembol_filtre, "bas": bas,
             "naive_utc": naive_utc, "is_cikti": cikti, "yalniz_holdout": yalniz_holdout,
             **({"pencere": pencere} if pencere else {}), "zaman": defter.simdi()}
    ayar = defter.ayar_oku(g)
    ayar["veri"].append(kayit)
    defter._ayar_yaz(g, ayar)
    if cikti:  # u sayımı için örneklem içi aralık evrene de yazılır (klasör silinse de kalır)
        defter.evren_is_kaydi(g, bas)
    defter._commit(g, f"veri kopyası '{hedef_ad}'")
    return kayit


def holdout_ac(girisim, gerekce: str, okuyacak: list[str],
               ortusme_gerekcesi: str | None = None) -> int:
    """Holdout'u açar; yalnızca `okuyacak` denemeler okuyabilir."""
    return _donem_ac(girisim, "holdout", gerekce, okuyacak, ortusme_gerekcesi)


def ileri_test_ac(girisim, gerekce: str, okuyacak: list[str],
                  ortusme_gerekcesi: str | None = None) -> int:
    """İleri test dönemini açar; yalnızca `okuyacak` denemeler okuyabilir. Başka
    girişimin açtığı dönemle örtüşmesi serbesttir (defter.ileri_ortusme_izni)."""
    return _donem_ac(girisim, "ileri", gerekce, okuyacak, ortusme_gerekcesi)


def _donem_ac(girisim, donem: str, gerekce: str, okuyacak: list[str],
              ortusme_gerekcesi: str | None) -> int:
    g = defter.girisim_yolu(girisim)
    ayar = defter.ayar_oku(g)
    if not gerekce.strip():
        raise defter.DefterHatasi("Gerekçe boş olamaz.")
    if ayar.get(donem) is None:
        raise defter.DefterHatasi(f"{defter.DONEM_ADI[donem]} tanımlı değil.")
    ho = ayar[donem]
    hk = g / "veri" / donem
    gecici = g / "veri" / f".{donem}_gecici"
    # Kesinti sonrası devam: bakış kaydedilmiş ama taşıma yapılmamışsa yalnızca taşı
    if ho["acilislar"] and gecici.exists() and not hk.exists():
        defter.evren_kaydi_yaz(g, donem)  # kesinti kayıttan önce olduysa eksik kalmasın
        defter._commit(g, f"{'holdout' if donem == 'holdout' else 'ileri test'} açılışı tamamlandı")
        gecici.rename(hk)
        return len(ho["acilislar"])
    # Okuyacak denemeler, veri dilimlenmeden önce doğrulanır (2. denetim): geçersiz listeyle
    # kilitli satırlar geçici klasörde kalmasın.
    d_ = defter.denemeler(g)
    eksik = [x for x in okuyacak if x not in d_]
    if not okuyacak or eksik:
        raise defter.DefterHatasi(f"{defter.DONEM_ADI[donem]} dönemini okuyacak denemeler defterde "
                                  f"kayıtlı olmalı: {eksik or 'liste boş'}")
    gerekce_o = (ortusme_gerekcesi or "").strip()
    ek, yeni, ortusen = None, [], []
    if donem == "holdout":
        # u açılış anında yeniden sayılır: tanımdan (ya da önceki bakıştan) sonra döneme
        # dokunan yeni bir girişim varsa mekanizma farkı yeniden yazılır (Metodoloji §2).
        dokunan = defter.donem_kullanimi(g, ho["baslangic"], ho.get("bitis"))
        bilinen = set((ho.get("ortusme") or {}).get("dokunan") or [])
        bilinen |= {x for a in ho["acilislar"] for x in a.get("dokunan", [])}
        yeni = [d for d in dokunan if d["girisim"] not in bilinen]
        if yeni and not gerekce_o and not ho["acilislar"]:  # ikinci bakışta veri zaten holdout değil
            raise defter.DefterHatasi(
                f"Bu holdout dönemi tanımdan sonra şu girişimlere dokundu: "
                f"{defter.dokunan_metni(yeni)}; artık temiz değil. Yeniden kullanılacaksa "
                "mekanizma farkı ortusme_gerekcesi olarak yazılır, holdout tabanı değişmez ve GO "
                "şartlıdır (Metodoloji §2). Kullanıcıyla konuş.")
        ek = {"u": 1 + len(dokunan), "dokunan": [d["girisim"] for d in dokunan]}
    else:
        ortusen = defter.acilmis_ortusen(g, ho["baslangic"], ho.get("bitis"))
        defter.ileri_ortusme_izni(g, ortusme_gerekcesi, ortusen, ho["baslangic"])
    if donem == "ileri" and not ayar["holdout"]["acilislar"]:
        raise defter.DefterHatasi("İleri test holdout'tan sonra gelir: önce holdout açılmış olmalı.")
    if not ho["acilislar"]:
        # Önceki yarım kalmış deneme varsa temizle; o dosyalar hiç okunmadı.
        if gecici.exists():
            shutil.rmtree(gecici)
        bas = pd.Timestamp(ho["baslangic"])
        bit = pd.Timestamp(ho["bitis"]) if ho.get("bitis") else None
        for v in ayar["veri"]:
            p = _kaynak_dogrula(_kaynak_koku(ayar["evren"]) / v["kaynak"], ayar["evren"])
            _dilimle_yaz(p, gecici, v["hedef_ad"], bas, bit, v["zaman_sutunu"],
                         v["sembol_filtre"], v.get("naive_utc", False), v.get("pencere"))
    if yeni:
        defter._gunluge_ekle(g, f"**Yeniden kullanılan holdout açılışı** ({defter.simdi()}): "
                                f"tanımdan sonra dokunan: {defter.dokunan_metni(yeni)}. "
                                f"Mekanizma farkı: {gerekce_o}.")
    n = defter.acilis_kaydet(g, donem, gerekce, okuyacak, ek)
    if gecici.exists() and not hk.exists():
        gecici.rename(hk)
    return n


def yukle(girisim, deneme_id: str | list[str], dosya: str, bolum: str = "is",
          **okuma) -> pd.DataFrame:
    """Girişim verisini kayıtlı bir ya da birkaç deneme adına yükler.

    deneme_id: tek kimlik ya da kimlik listesi (veri bir kez yüklenip birkaç denemede
    kullanılıyorsa; ör. doğrulamada beş aday). Her biri kayıtlı ve sonucu yazılmamış
    olmalı; holdout/ileri için her biri okumaya yetkili olmalı.
    dosya: veri/<bolum>/ altındaki parquet adı (uzantılı ya da uzantısız); alt klasör
    ya da '..' içeremez.
    Örneklem içinde kilitli dilim varsa (defter.dilim_tanimla), listedeki her deneme o
    dilimi okumaya yetkili değilse dilimin satırları kesilir ve erişim günlüğüne yazılır.
    """
    iz = _okuma_izni(girisim, deneme_id, dosya, bolum)
    df = pd.read_parquet(iz["yol"], **okuma)
    if iz["kes"]:
        df = df[_dilim_disi(df.index, iz)]
    _okumayi_yaz(iz)
    return df


def _kopya_yaz(girisim, deneme_id: str | list[str], dosya: str, hedef: Path, bolum: str = "is") -> dict:
    """yukle ile aynı izin, kesme ve erişim kaydı; ama dosyayı belleğe almadan, PARCA satırlık
    parçalarla `hedef` parquet'ine yazar (denetim kopyası, denetci.py). Neden: 116 milyon
    satırlık dosya bütün olarak belleğe sığmıyordu (Altcoin/01, 26.12.2026). Tepe bellek 12
    sütunda ölçüldü: 24 milyon satırda 1,3 GB, 96 milyonda 1,5 GB. Erişim, satırlar diske
    yazılmadan önce kayda geçer. Döner: satır sayısı, sütunlar, ilk ve son zaman (indeks zaman
    damgasıysa)."""
    iz = _okuma_izni(girisim, deneme_id, dosya, bolum)
    n, ilk, son = 0, None, None
    # pre_buffer açıkken (varsayılan) okunan her şey dosya kapanana kadar bellekte birikir
    with pq.ParquetFile(str(iz["yol"]), pre_buffer=False) as kaynak:
        sema = kaynak.schema_arrow
        indeks = _indeks_sutunlari(sema)
        zaman = indeks[0] if len(indeks) == 1 and pa.types.is_timestamp(sema.field(indeks[0]).type) else None
        if iz["kes"] and zaman is None:
            _dilim_disi(None, iz)  # yukle ile aynı hata
        _okumayi_yaz(iz)
        hedef.parent.mkdir(parents=True, exist_ok=True)
        with pq.ParquetWriter(str(hedef), sema) as yaz:
            for b in kaynak.iter_batches(batch_size=PARCA):
                if zaman is not None:
                    idx = pd.DatetimeIndex(b.column(zaman).to_pandas())
                    if iz["kes"]:
                        m = _dilim_disi(idx, iz)
                        b, idx = b.filter(pa.array(m)), idx[m]
                    if len(idx) and not pd.isna(idx.min()):
                        ilk = idx.min() if ilk is None else min(ilk, idx.min())
                        son = idx.max() if son is None else max(son, idx.max())
                if b.num_rows:
                    yaz.write_batch(b)
                    n += b.num_rows
    k = {"satir": n, "sutunlar": [a for a in sema.names if a not in indeks]}
    if ilk is not None:
        k["ilk"], k["son"] = str(ilk), str(son)
    return k


def _indeks_sutunlari(sema: pa.Schema) -> list[str]:
    """Parquet'te pandas indeksini taşıyan sütunlar (RangeIndex sütun değildir)."""
    import json
    meta = (sema.metadata or {}).get(b"pandas")
    return [a for a in (json.loads(meta)["index_columns"] if meta else []) if isinstance(a, str)]


def _dilim_disi(idx, iz: dict):
    """Kesilecek dilimlerin DIŞINDA kalan satırların maskesi."""
    if not isinstance(idx, pd.DatetimeIndex):
        raise defter.DefterHatasi(f"{iz['ad']}: indeks zaman damgası değil; '{iz['kes'][0][0]}' dilim "
                                  "kilidi uygulanamıyor. Kullanıcıyla konuş.")
    idx = idx if idx.tz is not None else idx.tz_localize("UTC")
    m = pd.Series(True, index=range(len(idx))).values
    for _, bas, bit in iz["kes"]:
        m &= ~((idx >= bas) & (idx < bit))
    return m


def _okuma_izni(girisim, deneme_id: str | list[str], dosya: str, bolum: str) -> dict:
    """Okumanın kilit kararı; veriye dokunmaz. yukle ve _kopya_yaz aynı kararı kullanır.
    `kes`: bu denemelere kapalı olan ve satırları kesilecek dilimler (ad, başlangıç, bitiş)."""
    g = defter.girisim_yolu(girisim)
    kimlikler = [deneme_id] if isinstance(deneme_id, str) else list(deneme_id)
    if not kimlikler:
        raise defter.DefterHatasi("En az bir deneme kimliği gerekir.")
    d = defter.denemeler(g)
    for kid in kimlikler:
        if kid not in d:
            raise defter.DefterHatasi(f"{kid} defterde yok. Deneme çalıştırılmadan önce "
                                      "deftere yazılır (python3 -m cekirdek deneme-ekle ...).")
        if d[kid]["sonuc"] is not None:
            raise defter.DefterHatasi(f"{kid} sonucu yazılmış; yeni çalıştırma yeni denemedir "
                                      "(kod hatasıysa: amac duzeltme, Metodoloji §4.1).")
    if bolum not in {"is", "holdout", "ileri"}:
        raise defter.DefterHatasi("bolum: is | holdout | ileri")
    ek: dict = {}
    denetim = {k for k in kimlikler if d[k]["kayit"]["amac"] == "denetim"}
    if bolum in {"holdout", "ileri"}:
        ad_ = defter.DONEM_ADI[bolum]
        donem = defter.ayar_oku(g).get(bolum) or {}
        if not donem.get("acilislar"):
            raise defter.DefterHatasi(f"{ad_} açılmadı. Açmak birlikte verilen bir karardır (§5).")
        izinli = defter.okuyabilir(g, bolum)
        ileri_izinli = defter.okuyabilir(g, "ileri") if bolum == "holdout" else set()
        for kid in kimlikler:
            if kid in izinli:
                continue
            if kid in ileri_izinli:
                ek["ileri_test_denemesi"] = True  # açılmış holdout, süreklilik için
                continue
            if kid in denetim:  # açılmış dönem kilitli değil; denetim okur (§2, §4.1)
                ek.setdefault("denetim_acilmis", []).append(bolum)
                continue
            raise defter.DefterHatasi(
                f"{kid} {ad_.lower() if bolum == 'holdout' else 'ileri test'} açılışında "
                "adı geçen denemelerden değil. Bu dönem varyant seçmek için kullanılmaz "
                "(§4.3); bu deneme için açmak yeni bir bakıştır ve kullanıcıyla konuşulur.")
    duz = [k for k in kimlikler if d[k]["kayit"].get("duzeltir")]
    if duz:
        ek["duzeltme"] = duz
    ad = dosya if dosya.endswith(".parquet") else f"{dosya}.parquet"
    klasor = (g / "veri" / bolum).resolve()
    yol = (klasor / ad).resolve()
    if yol.parent != klasor:
        raise defter.DefterHatasi(f"Dosya adı veri/{bolum}/ dışını gösteriyor: {dosya}")
    if not yol.exists():
        raise defter.DefterHatasi(f"Dosya yok: {yol}")
    kes = []
    dilimler = (defter.ayar_oku(g).get("dilimler") or {}) if bolum == "is" else {}
    for dad, dl in dilimler.items():
        yetkili = defter.dilim_okuyabilir(g, dad)
        if dl.get("acilislar"):
            yetkili = yetkili | denetim  # açılmış dilim kilitli değil; denetim okur
        if all(k in yetkili for k in kimlikler):
            if any(k in denetim and k not in defter.dilim_okuyabilir(g, dad) for k in kimlikler):
                ek.setdefault("denetim_acilmis", []).append(f"dilim:{dad}")
            continue
        kes.append((dad, pd.Timestamp(dl["baslangic"]), pd.Timestamp(dl["bitis"])))
    if kes:
        ek["dilim_kesildi"] = [x[0] for x in kes]
    return {"g": g, "kimlikler": kimlikler, "d": d, "denetim": denetim, "duz": duz, "bolum": bolum,
            "ad": ad, "yol": yol, "kes": kes, "acik_dilim": len(kes) < len(dilimler), "ek": ek}


def _okumayi_yaz(iz: dict) -> None:
    """Okumayı günlüğe (kilitli bölümün ilk okuması) ve erişim kaydına yazar."""
    g, bolum, ek, kimlikler = iz["g"], iz["bolum"], iz["ek"], iz["kimlikler"]
    if iz["duz"] and (bolum in {"holdout", "ileri"} or iz["acik_dilim"]):
        _duzeltme_okumasini_yaz(g, iz["d"], iz["duz"], bolum)
    if ek.get("denetim_acilmis"):
        _denetim_okumasini_yaz(g, sorted(iz["denetim"]), ek["denetim_acilmis"])
    kimlik_alani = {"deneme": kimlikler[0]} if len(kimlikler) == 1 else {"denemeler": kimlikler}
    defter.erisim_kaydet(g, {**kimlik_alani, "bolum": bolum, "dosya": iz["ad"], **ek})


def _duzeltme_okumasini_yaz(g, d: dict, duz: list[str], bolum: str) -> None:
    """Düzeltme denemesinin kilitli veriyi (holdout, ileri test, açılmış dilim) İLK okuması
    günlüğe yazılır: deneme sayılmaz ama görünür olmalı (2. denetim, Metodoloji §4.1)."""
    import json
    y = g / ".erisim.jsonl"
    onceki = [json.loads(s) for s in y.read_text().splitlines() if s.strip()] if y.exists() else []
    for k in duz:
        if any(e.get("bolum") == bolum and k in ([e.get("deneme")] + (e.get("denemeler") or []))
               for e in onceki):
            continue
        ky = d[k]["kayit"]
        yer = {"holdout": "holdout", "ileri": "ileri test", "is": "açılmış dilim"}[bolum]
        defter._gunluge_ekle(g, f"Düzeltme denemesi {k} ({ky['duzeltir']}'in düzeltmesi, karar "
                                f"{ky.get('karar')}) {yer} verisini okudu ({defter.simdi()}); deneme "
                                "sayılmaz (Metodoloji §4.1).")


def _denetim_okumasini_yaz(g, kimlikler: list[str], yerler: list[str]) -> None:
    """Denetim denemesinin açılmış kilitli bölümü (holdout, ileri test, dilim) İLK okuması
    günlüğe yazılır: deneme ve yeni bakış sayılmaz ama görünür olmalı."""
    import json
    y = g / ".erisim.jsonl"
    onceki = [json.loads(s) for s in y.read_text().splitlines() if s.strip()] if y.exists() else []
    adlar = {"holdout": "açılmış holdout", "ileri": "açılmış ileri test"}
    for k in kimlikler:
        for yer in dict.fromkeys(yerler):
            if any(yer in (e.get("denetim_acilmis") or []) and k in ([e.get("deneme")] + (e.get("denemeler") or []))
                   for e in onceki):
                continue
            ad = adlar.get(yer) or f"açılmış '{yer.split(':', 1)[1]}' dilimi"
            defter._gunluge_ekle(g, f"Denetim denemesi {k} {ad} verisini okudu ({defter.simdi()}); "
                                    "açılmış dönem kilitli değildir, deneme ve yeni bakış sayılmaz "
                                    "(Metodoloji §2, §4.1).")


# ---------------------------------------------------------------- türetilmiş ara veri

TURET_META = b"cekirdek_kilit"


def _kilitli_erisim(g, kid: str) -> set[str]:
    """Denemenin okuyabildiği kilitli bölümler: holdout, ileri, dilim:<ad>."""
    alan = set()
    if kid in defter.okuyabilir(g, "holdout") or kid in defter.okuyabilir(g, "ileri"):
        alan.add("holdout")  # ileri test denemesi açılmış holdout'u süreklilik için okur
    if kid in defter.okuyabilir(g, "ileri"):
        alan.add("ileri")
    for ad in (defter.ayar_oku(g).get("dilimler") or {}):
        if kid in defter.dilim_okuyabilir(g, ad):
            alan.add(f"dilim:{ad}")
    return alan


def _kimlikler(g, deneme_id) -> list[str]:
    kimlikler = [deneme_id] if isinstance(deneme_id, str) else list(deneme_id)
    d = defter.denemeler(g)
    if not kimlikler or any(k not in d or d[k]["sonuc"] is not None for k in kimlikler):
        raise defter.DefterHatasi("Kayıtlı ve sonucu yazılmamış deneme kimlikleri gerekir.")
    return kimlikler


def turet_yaz(girisim, deneme_id, ad: str, df: pd.DataFrame) -> Path:
    """Türetilmiş ara veriyi veri/turetilmis/<ad>.parquet'e yazar. Yazan denemelerin
    okuyabildiği kilitli bölümler (holdout, ileri test, açılmış dilim) dosyanın meta
    verisine yazılır; `turet_oku` yalnızca bunların hepsini okuyabilen denemeye verir.
    Kilitli bölüme erişimi olan deneme türetilmiş veriyi yalnızca bu yolla yazar (2.
    denetim, 16.12.2026: aksi halde kilitli veriden türetilen tablo her denemeye açılır)."""
    import json
    g = defter.girisim_yolu(girisim)
    kimlikler = _kimlikler(g, deneme_id)
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", ad) or ad.startswith("."):
        raise defter.DefterHatasi("Ad yalnızca harf, rakam, _ . - içerebilir.")
    yol = g / "veri" / "turetilmis" / (ad if ad.endswith(".parquet") else f"{ad}.parquet")
    if yol.exists():
        raise defter.DefterHatasi(f"{yol.name} zaten var; yeni ad ver.")
    alan = sorted(set().union(*(_kilitli_erisim(g, k) for k in kimlikler)))
    tablo = pa.Table.from_pandas(df, preserve_index=True)
    meta = dict(tablo.schema.metadata or {})
    meta[TURET_META] = json.dumps({"kilit": alan, "yazan": kimlikler}).encode()
    yol.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(tablo.replace_schema_metadata(meta), str(yol))
    defter.erisim_kaydet(g, {"denemeler": kimlikler, "bolum": "turetilmis_yaz", "dosya": yol.name,
                             "kilit": alan})
    return yol


def turet_oku(girisim, deneme_id, ad: str, **okuma) -> pd.DataFrame:
    """turet_yaz ile yazılmış ara veriyi okur; meta verideki her kilitli bölümü okuyabilen
    denemelere verir."""
    import json
    g = defter.girisim_yolu(girisim)
    kimlikler = _kimlikler(g, deneme_id)
    klasor = (g / "veri" / "turetilmis").resolve()
    yol = (klasor / (ad if ad.endswith(".parquet") else f"{ad}.parquet")).resolve()
    if yol.parent != klasor or not yol.exists():
        raise defter.DefterHatasi(f"veri/turetilmis/ içinde yok: {ad}")
    meta = (pq.read_schema(str(yol)).metadata or {}).get(TURET_META)
    kilit = json.loads(meta)["kilit"] if meta else []
    for k in kimlikler:
        eksik = set(kilit) - _kilitli_erisim(g, k)
        if eksik:
            raise defter.DefterHatasi(f"{yol.name} kilitli bölümden türetildi ({', '.join(sorted(eksik))}); "
                                      f"{k} bunları okuyamaz (§4.3).")
    defter.erisim_kaydet(g, {"denemeler": kimlikler, "bolum": "turetilmis", "dosya": yol.name,
                             "kilit": kilit})
    return pd.read_parquet(yol, **okuma)
