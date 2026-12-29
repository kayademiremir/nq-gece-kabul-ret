# Bağımsız Kod ve Güç Denetimi Hükmü (ABD_Endeks / 01_GeceKabulRet — D007, N001)

- **Denetçi:** Gemini Neon (bağımsız denetçi, Metodoloji §4.1, kip: `kod-denetimi`)
- **Tarih:** 2026-12-29
- **Denetlenen dosyalar:** `girisim/kod/{gunler.py, maliyet.py, ana_test.py, sentetik.py, veri_kalitesi.py, on_eleme.py}`, `girisim/seriler/D007.parquet`, `belgeler/ON_KAYIT.md`, `girisim/KARAR_GUNLUGU.md`, `girisim/DENEME_DEFTERI.jsonl`, `cekirdek/{zaman.py, takvim.py, roll.py, istatistik.py, takvimler/NYSE.csv}`.
- **Çalışma betikleri:** `denetim_01_incele.py`, `denetim_02_rastgele20.py`, `denetim_03_sentetik_ve_karsilastirma.py`, `denetim_04_kenar_durumlar.py`, `denetim_05_ayrintilar.py`, `denetim_06_yarim_gun_detay.py`.

---

## 1. Bulgular Tablosu (Dosya/Satır, z'ye Yaklaşık Etki, Tür)

| # | Bulgu | Dosya ve Satır | z'ye Etkisi | Tür |
|---|---|---|---|---|
| 1 | **Çift ısınma hatası:** İlk 20 gün yerine ilk 40 açık günün işlemsiz bırakılması (Şubat 2019'daki `2019-02-07` ve `2019-02-12` işlemlerinin haksız düşmesi) | `on_eleme.py:23,82`, `maliyet.py:45,49` (yan etki: `ana_test.py:55,92`, `sentetik.py:16-36`) | **`+0,0863`** (`1,5731 → 1,6594`; **eşik 1,645 geçilir**) | **(a) Hata** |
| 2 | **Spread doldurmada ileriye bakma:** TBBO vade uyuşmazlığı olan 25 roll gününde (3 D007 işlem günü) spread'in gelecek günleri içeren yıl ortalamasıyla doldurulması | `maliyet.py:61-65` | **`+0,00003`** (`1,57311 → 1,57314`; ihmal edilebilir) | **(a) Hata (ileriye bakma)** |
| 3 | **Güç simülasyonunda çift ısınma + ters etki kontrolü kusuru:** `sentetik.py` 268 yerine 266 işlemle koşuyor (enjekte paydası 268) ve 40–42. satırda `g["sigma"]` güncellenmiyor | `sentetik.py:16-36, 40-42` | Ana test `z`: `0` (güç `0,777 → 0,789`, gerçekleşen SR `0,951 → 0,964`) | **(a) Hata** |
| 4 | **Yarım gün gecelerinin 20 gecelik eşikten dışlanması:** `tablo()` döngüsünün başında yarım günler atlandığı için 15 yarım günün gecesi 20 gecelik medyan eşiğine girmiyor | `gunler.py:62` | **`+0,1547`** (`1,5731 → 1,7278`, `n=269`; tek ısınma ile `1,8132`, `n=271`) | **(b) Yeni seçim** *(ön kayıt §2 açık belirtmiyor)* |
| 5 | **Yarım gün kapanış barı:** Önceki gün yarım günse `12:59` (`13:00` resmî kapanış) yerine `13:00` bar kapanışı (`13:01`) alınıyor | `gunler.py:67` | **`+0,0044`** (`1,5731 → 1,5775`, 1 gün: `2023-07-05`) | **(b) Yeni seçim** *(D004'te test öncesi belgelenmiş)* |
| 6 | **Çıkış maliyetinin `giris` fiyatına bölünmesi** (`cikis` yerine) | `ana_test.py:22` | **`-0,00011`** (ihmal edilebilir) | **(a) Küçük yaklaştırma / hata** |
| 7 | **Yıllık Sharpe'ta `etkin_n` eksikliği ve aktif süre paydası:** `karar()` `sharpe_yil`'de `etkin_n` kullanmıyor; 266 işlemde `yil = 1724/251` (`1704/251` yerine) | `ana_test.py:32,55` | Ana test `z`: `0` (mevcut 266'da `etkin_n=266`; `yil` düzeltilince SR `0,6002 → 0,6038`) | **(a) Hata / tutarsızlık** |
| 8 | **Karşılaştırma 2 ("sınır hiç geçilmedi"):** Yalnızca 1 dk kapanışları kontrol ediliyor; 242 günün 59'unda bar fitili (`high`/`low`) sınırı geçmiş | `ana_test.py:73` | Ana test `z`: `0` (yalnızca rapor) | **(b) Yeni seçim** |
| 9 | **DOZ 1 / PLATO / başabaş kayma küçük rapor farkları:** DOZ 1 grup içi `std` yerine günlük `sigma` ölçekli ortalamayı verir; PLATO `n=40,60` sabit `yil=6,87` kullanır; `ek_kayma` ham değil ölçekli ortalamayı sıfırlar (`8,231` vs `8,205 bp`) | `ana_test.py:36-44, 85-89, 100-107` | Ana test `z`: `0` (yalnızca rapor) | **(b) Yeni seçim / (a) küçük rapor kusuru (PLATO paydası)** |

---

## 2. Bulguların Ayrıntılı İncelemesi

### Bulgu 1 — Çift Isınma Hatası (Kararı Değiştiren Hata, tür: a)
- **Kod yolu:** `on_eleme.py:20-23` önce `gunler.tablo()` ile 1.744 tam açık günü (`2019-01-03 → 2025-12-31`) kurar, ilk 20 günü (`2019-01-03 → 2019-01-31`, `esik = NaN`) atar ve kalan 1.724 günü (`2019-02-01 → 2025-12-31`) `gunler_2019_2025` olarak kaydeder (`on_eleme.py:82`). Ardından `maliyet.py:45,49` bu zaten kesilmiş tabloyu okuyup `f["sigma"] = np.sqrt((r ** 2).rolling(20).mean()).shift(1)` hesaplar. Böylece `2019-02-01 → 2019-03-01` arasındaki **20 açık gün daha** `sigma = NaN` kalır.
- **Ön kayıtla çelişki (`ON_KAYIT.md §4`):** Ön kayıt *"Her dönemin ilk 20 günü eşik ve oynaklık oluşana kadar işlemsiz"* kuralını koyar. Oysa `2019-02-01` itibarıyla Ocak 2019'daki 20 açık günün (`2019-01-03 → 2019-01-31`; `2019-01-02` dahil 21 günün) 10:01–15:30 getirileri mevcuttur ve oynaklık bilinebilirdir (`2019-01-02`'nin dahil edilip edilmemesi `2019-02-01` sonrası için `max diff = 8,67e-19`, yani sıfır fark verir).
- **Ön kayıttaki yanlış atıf:** `ON_KAYIT.md §4`'teki *"geliştirmede bu yüzden 268 işlemden 2'si düşer (266 kalır)"* ifadesi, `D005`'in çift ısınma çıktısının yanlışlıkla "ilk 20 gün" sanılmasından kaynaklanır. 268 sayısı *zaten* ilk 20 gün düşüldükten sonraki (`2019-02-01 → 2025-12-31`) işlem sayısıdır; düşen 2 işlem 21–40. açık günlerdedir:
  - **`2019-02-07`:** `onceki=2019-02-06`, `kontrat=NQH9`, `gece=-88,56 bp` (eşik `52,56 bp`), `alt_dk=30`, `yon=-1` (`kabul`), `giris=6927,00`, `cikis=6888,50`, `sigma=66,66 bp`, `mal=1,73 bp`, `net=+54,00 bp`, `olcekli=+0,8101`.
  - **`2019-02-12`:** `onceki=2019-02-11`, `kontrat=NQH9`, `gece=+77,12 bp` (eşik `52,56 bp`), `ust_dk=18`, `yon=+1` (`kabul`), `giris=6985,25`, `cikis=7026,75`, `sigma=64,87 bp`, `mal=1,90 bp`, `net=+57,34 bp`, `olcekli=+0,8839`.
- **Düzeltilmiş sonuç (`denetim_01_incele.py`, `denetim_06_yarim_gun_detay.py`):**
  - Yalnızca tek ısınma düzeltilince: `n = 268`, `etkin_n = 268,0`, **`z = 1,659412`**, yıllık net Sharpe **`0,6332`**, **`gecti = True`** (`≥ 1,645`).
  - Hem tek ısınma hem ileriye bakmasız spread düzeltilince: `n = 268`, `etkin_n = 268,0`, **`z = 1,659430`**, yıllık net Sharpe **`0,6332`**, ham yüzde `z = 1,3339` (Sharpe `0,5090`), net ortalama `8,56 bp`, medyan `12,15 bp`, en iyi 5 çıkınca `1,86 bp`, başabaş kayma `8,62 bp`, 0,5 kayması `1,82 bp`.
- **Yan etkiler:** Aynı çift ısınma D008 karşılaştırmalarında sakin geceden 5 (`254 → 249`), momentumdan 3 (`241 → 238`), geri dönenlerden 1 (`42 → 41`) günü düşürmüştür. Düzeltilirken `ana_test.py:92`'deki DOZ 2 `tipik` serisi de tam tablo (`d_tam`) üzerinden hesaplanmalıdır.

### Bulgu 2 — Spread Doldurmada İleriye Bakma (tür: a, ihmal edilebilir etki)
- `maliyet.py:61-65`'te TBBO'daki vadesi `roll.hacim_kurali` vademizden farklı olan 25 günde spread değerleri `NaN` yapılıp aynı yılın gelecek günlerini de içeren `groupby(yil).transform("mean")` ile doldurulmaktadır.
- Bu 25 günün 3'ü D007 işlem günüdür: `2019-06-18` (TBBO `NQM9` vs aktif `NQU9`), `2020-09-15` (`NQU0` vs `NQZ0`), `2023-03-14` (`NQH3` vs `NQM3`).
- Geçmiş genişleyen ortalama (`expanding().mean().shift(1)`) ile doldurulduğunda `z` farkı **`+0,00003`** (`1,573112 → 1,573142`) olup ihmal edilebilirdir. Yine de Metodoloji §4.1 gereği ileriye bakma giderilmelidir.

### Bulgu 3 — Yarım Gün Gecelerinin 20 Gecelik Eşik Penceresinden Dışlanması (tür: b — yeni seçim)
- `gunler.py:62` `if durum[g] != "acik": continue` satırıyla 15 yarım günü döngünün başında atladığı için, yarım günlerin sabahındaki gece hareketleri 20 gecelik medyan eşiğine girmiyor.
- Yarım günler tatil arifesi olduğundan gece hareketleri küçük kalır (`2020-12-24`: `2,77 bp`, `2023-07-03`: `26,25 bp`, `2024-11-29`: `3,72 bp`). Bu geceler eşiğe katılsaydı 3 gün daha büyük gece sınıfına girerdi:
  - `2021-01-04`: `|gece|=32,72 bp`, eşik `40,07 → 26,44 bp`, `ret`, `net=+180,42 bp`, `olcekli=+2,6490`.
  - `2023-07-05`: `|gece|=38,18 bp`, eşik `42,54 → 34,57 bp`, `ret`, `net=+6,70 bp`, `olcekli=+0,0834`.
  - `2024-12-02`: `|gece|=24,38 bp`, eşik `25,03 → 21,45 bp`, `kabul`, `net=+27,31 bp`, `olcekli=+0,5172`.
- **Neden tür (b):** `ON_KAYIT.md §2` yarım gün gecelerinin 20 gecelik eşiğe dahil edilip edilmeyeceğini açıkça tanımlamıyor (benzer biçimde §6 oynaklığı da yalnızca tam günlerden oluşuyor). Bu nedenle bunu "kod hatası düzeltmesi" saymak doğru değildir; sonuç görüldükten sonra bunu değiştirmek Metodoloji §4.1 uyarınca **yeni bir seçim / yeni deneme** sayılır (yalnızca gelecekte ön kayıt yazımında netleştirilmesi önerilir).

---

## 3. Ön Kayıt (§2, §4, §6, §7) Madde Madde Uyum ve İleriye Bakma Denetimi

| Madde | Kod Yeri | Uyum / Bulgu |
|---|---|---|
| **Gece hareketi** | `gunler.py:67-85` | Uyumlu (log getiri, D002'de kayıtlı; basit yüzdeyle 0 işlem farkı). Önceki gün `16:00` bar kapanışı (`16:01`) → `09:30` öncesi son bar. Yarım gün kapanışı `13:00` barı (`13:01`, D004'te kayıtlı; `12:59` ile fark `z +0,0044`). |
| **Eşik (20 gece medyan)** | `gunler.py:86-88` | `shift(1)` ile ileriye bakma yok. Yarım gün geceleri hariç (Bulgu 3, tür b). |
| **Sınırlar (Londra 08:00, DST)** | `gunler.py:68-75`, `zaman.py:67-80` | **Tam uyumlu.** Her gün için ayrı `Europe/London` 08:00 → UTC dönüşümü yapılıyor. DST uyumsuz 23 işlem gününde doğru şekilde NY 04:00'e düşüyor (`denetim_02_rastgele20.py` bağımsız `zoneinfo` doğrulaması: 0 fark). |
| **15 dk ve 10:00 şartı** | `gunler.py:77-90` | **Tam uyumlu.** `[09:30, 10:00)` 30 adet 1 dk kapanış, eksik dk `ffill().fillna(p0930)`. `p1000 == tepe/dip` olan 3 günün tamamı sakin gece (`buyuk=False`), `D007`'ye etki `0`. |
| **Giriş ve çıkış barı** | `maliyet.py:17-27` | **Tam uyumlu.** `10:01` ve `15:30` bar açılışı; 1.744 tam açık günün tamamında `0` eksik bar. |
| **Vade seçimi** | `gunler.py:25-39`, `roll.py:48-174` | **Tam uyumlu.** Yalnızca düz vadeler (`"-"` süzülüyor), 10 yıllık tekrar (`NQZ9`, `NQZ0`) `_YYYY-MM` ile ayrılıyor, önceki seans hacmiyle ileriye bakmasız roll (28 roll, hiçbiri NYSE tatiline/yarım güne denk gelmiyor), günün tüm fiyatları (`p1601` dahil) tek aktif kontratta (`0` eksik `16:00/13:00` barı). |
| **Oynaklık (önceki 20 gün)** | `maliyet.py:45-49`, `on_eleme.py:23` | `shift(1)` ile ileriye bakma yok; ancak **çift ısınma hatası (Bulgu 1, tür a)** 21–40. günleri de `NaN` bırakıyor! |
| **Maliyet** | `maliyet.py:30-66`, `ana_test.py:22` | `[10:01:00, 10:01:10)` ve `[15:30:00, 15:30:10)` %90 spread yarısı + 3,8 tick MNQ. **25 roll gününde yıl ortalaması doldurma ileriye bakması (Bulgu 2, tür a)** ve çıkış maliyetini `giris`'e bölme (`-0,00011`). |
| **Etkin n, z, yıllık Sharpe** | `ana_test.py:28-33`, `istatistik.py:113-140` | D007 serisiyle birebir doğrulandı (`n=266`, `etkin_n=266,0`, `z=1,573112`, `sharpe_yil=0,600244`, lag 1–4 otokorelasyonları negatif `[-0,136, -0,013, -0,005, -0,091]`, `1+2Σ=0,7265`). `ana_test.py:32` `sharpe_yil`'de `etkin_n` düzeltmesi yapmıyor (mevcut veride fark `0`). |
| **İleriye bakma özeti** | Tümü | Sinyal, vade, takvim (`NYSE.csv`) ve `sigma` temiz (`veri_kalitesi.py:16-28`'deki `veriden_gun_durumu` artık ana hatta kullanılmıyor). Tek gerçek ileriye bakma `maliyet.py:64-65` spread doldurmadadır (`z` etkisi `+0,00003`). |

---

## 4. Bağımsız Yeniden Hesaplama Sonuçları

- **Rastgele 25 + 5 DST geçiş günü = 30 işlem günü (`denetim_02_rastgele20.py`):** `girisim/kod/` modülleri hiç kullanılmadan ham parquet dosyaları, `NYSE.csv` ve Python stdlib `zoneinfo` ile yön, giriş, çıkış, 20 günlük oynaklık, spread/maliyet, net getiri ve ölçekli getiri sıfırdan hesaplandı. **30/30 günde `D007.parquet` ile `< 1e-12` hassasiyetle tam uyum (`0/30` uyumsuzluk).** (Bu 30 günün tamamı `2019-03-04` sonrası olduğundan çift ısınma penceresinin dışındadır.)
- **Seriden z ve Sharpe (`denetim_01_incele.py`):** `D007.parquet` (266 satır) doğrudan okunarak hesaplandı: `n = 266`, `etkin_n = 266,0`, `olcekli ort = 0,112912`, `std = 1,170638`, `z = 1,573112` (tek yönlü `p_norm = 0,0578`, `p_t = 0,0584`, `PSR(0) = 0,9425`), yıllık net Sharpe = `0,600244`, ham net ortalama = `8,21 bp`, medyan = `11,90 bp`, en iyi 5 çıkınca = `1,45 bp`, ham `z = 1,2701`, ham yıllık Sharpe = `0,4846`. Raporlanan D007 değerleriyle birebir eşleşiyor.

---

## 5. Güç Hesabı (`sentetik.py`) ve Karşılaştırma/Doz Tabloları Denetimi

### `sentetik.py` (net Sharpe 1,0'da 0,78)
- Birebir tekrarlandı (`denetim_03_sentetik_ve_karsilastirma.py`, `seed=11, R=1500`): `SR=0,0 → 0,0460`, `SR=0,5 → 0,3293`, `SR=1,0 → 0,7767` (`gerceklesen_SR = 0,9505`, `latent_SR = 1,0094`).
- **Gerçekçilik:** `t(4)` gürültü seçimi gerçek veriye çok yakındır (gerçek `r/sigma` tüm günler MLE `df = 4,13`, işlem günleri `df = 4,90`; simüle `std(olcekli) = 1,191`, gerçek `1,171`).
- **0,84 formülünden 0,78'e düşüşün gerçek nedenleri ve kusurlar:**
  1. **Gizli vs gerçekleşen Sharpe (`1,009 → 0,951`):** Etki gizli oynaklığa (`gercek_sigma`) göre ekleniyor; 20 günlük gürültülü `g["sigma"]` kestirimi ve çift yumuşatma yüzünden gerçekleşen ölçekli Sharpe ~%5 düşüyor. Gerçekleşen ölçekli Sharpe `1,00` olacak şekilde ölçeklenince güç **`0,809`** oluyor.
  2. **`etkin_n`'nin tek yönlü kırpması:** IID sentetik veride bile ortalama `etkin_n = 255,7 / 266` çıkıyor; bu da yanlış pozitif oranını `0,050 → 0,046`'ya ve gücü ~2–3 puan aşağı çekiyor.
  3. **Çift ısınma kalıtımı (`sentetik.py:16-36`, tür a):** Enjekte paydası `is_gunu.sum() = 268` iken 2 işlem düşüp `n = 266` kalıyor. Tek ısınma (`n = 268`, `denetim_05_ayrintilar.py`) ile SR=1,0 gücü **`0,789`** (`gerceklesen_SR = 0,964`) oluyor.
  4. **Ters etki kontrolü (`sentetik.py:40-42`, tür a):** `g["sigma"]` yeniden hesaplanmıyor (güç sonucunu etkilemez).
- **Özet:** `sentetik.py` kaba hata taşımayan, gerçekçi derecede muhafazakâr bir güç simülasyonudur; yalnızca çift ısınma kalıtımı (`0,777 → 0,789`) ve latent/realized Sharpe ayrımı (`0,95` vs `1,00`, gerçekleşen 1,0'da `0,809`) düzeltilip açıkça not edilmelidir.

### Karşılaştırma, Doz ve Plato Tabloları (`ana_test.py:65-107`)
- Raporlanan bütün D008 rakamları (`denetim_03`) yeniden üretildi ve tutarlı bulundu.
- **Notlar:** (1) Çift ısınma sakin geceden 5, momentumdan 3, geri dönenlerden 1 günü düşürmüş (D002'de 42, D008'de 41). (2) Karşılaştırma 2 (`gecmeyen`) 242 günün 59'unda bar fitili sınırı geçmiş. (3) DOZ 1 grup içi standart sapmalar farklı (`1,068`, `0,997`, `1,275`), fakat grup Sharpe'ları (`-0,087`, `+0,172`, `+0,122`) sıralamayı değiştirmiyor. (4) DOZ 2 `30 dk ortalaması` uzaklığı 12 işlemde negatif (ortalama fiyat sınırın içinde, `min = -0,291`); ayrıca tek ısınma düzeltildiğinde `tipik` de `d_tam` üzerinden hesaplanmalı. (5) PLATO `n = 40, 60` satırları sabit `yil = 6,87` ile yıllandırıldığı için gerçek aktif süreye göre hafif aşağı sapıyor (`0,755 → 0,763`, `0,705 → 0,718`).

---

## 6. Veride Görülen Tuhaflıklar

1. **Mart 2020 fiyat limiti günleri (`denetim_04`, `denetim_05`):** 5 günde (`2020-03-09`, `03-12`, `03-13`, `03-16`, `03-18`) `09:29` barı eksik; `p0930` `09:06–09:24` arası son bardan taşınıyor. Özellikle `2020-03-16`'da Avrupa penceresinde yalnızca 29, `2020-03-18`'de 51 bar var (CME gece %5 limit kilitlenmesi); bunlardan 4'ü D007 işlem günüdür.
2. **TBBO yüksek spread günleri (`denetim_04`):** `sp <= 0` veya `NaN` yok (`0`), ancak 10 sn penceresinde tekil spread `49,0` tick'e kadar çıkıyor; `%90` spread'i `> 10 tick` olan 12 giriş günü (3'ü D007 işlemi: `2020-03-09`, `2020-03-16`, `2025-04-23`) ve 7 çıkış günü (2'si D007 işlemi: `2020-03-16`, `2020-03-18`) var; tarihsel kriz günleriyle uyumlu.
3. **TBBO–OHLCV roll farkı:** 25 günde (3'ü D007 işlemi) TBBO sürekli vadesi aktif vademizle uyuşmuyor.

---

## 7. Öneriler (Yeni Varyant Hesaplanmadı — Metodoloji §4.1)

1. **Hata düzeltmesi (deneme sayılmaz, §4.1):** `maliyet.py`'de `sigma`'yı kesilmemiş tam tablo (`d_tam`) üzerinden hesaplayıp çift ısınmayı giderin; `maliyet.py:64-65`'teki yıl ortalaması spread doldurmasını geçmiş kayan/genişleyen ortalamaya çevirin; `sentetik.py`'yi tek ısınmayla güncelleyin; hem hatalı (`z = 1,573`) hem düzeltilmiş (`z = 1,659`) D007 sonucunu birlikte raporlayarak OOS kararını kullanıcıya sunun.
2. **Ön kayıt netleştirmesi (yeni girişim/sürüm için):** Yarım gün gecelerinin 20 gecelik eşiğe dahil/hariç olma kuralı ve karşılaştırma 2'deki kapanış/fitil ayrımı ön kayda açıkça yazılmalıdır (mevcut girişimde yarım gün gecelerini dahil etmek sonuç sonrası **yeni seçim** olur, hata düzeltmesi sayılmaz).

---

## Tek Cümlelik Nihai Hüküm

**Hayır, D007'nin sonucu ön kayda göre doğru hesaplanmamıştır: `on_eleme.py:23` ile `maliyet.py:45,49` arasındaki çift ısınma hatası ön kayıttaki "ilk 20 gün" kuralına aykırı olarak ilk 40 açık günü işlemsiz bırakıp Şubat 2019'daki 2 geçerli işlemi düşürmüş ve kararı tersine çevirecek biçimde `z`'yi `1,659`'dan (`geçti`) `1,573`'e (`kaldı`) indirmiştir (ayrıca `maliyet.py:61-65`'te `z`'ye etkisi `+0,00003` olan yıl-ortalaması spread ileriye bakması vardır).**
