# Bağımsız Denetim Hükmü (ABD_Endeks / 01_GeceKabulRet — N002)

- **Denetçi:** Gemini Neon (bağımsız denetim, kip: `yeniden-hesap`)
- **Tarih:** 2026-12-29
- **Kapsam:** `GOREV.md` tanımlarının üç dönemde (A: 2010-06-07 → 2018-12-31, B: 2019-01-02 → 2025-12-31, C: 2026-01-02 → 2026-12-28) ham veriden bağımsız yeniden hesabı.
- **Üretilen çıktı:** `islemler.csv` (580 satır; kaynak betik: `06_yeniden_hesap.py`).

---

## 1. Dönem Bazlı Sonuçlar

| Dönem | Tarih Aralığı | Geçerli Tam Gün (20g medyanlı) | Yıl (`/251`) | İşlem Sayısı | Erken Çıkan | Ortalama Net (bp) | Medyan Net (bp) | Yıllık Net Sharpe (Ham) | Yıllık Net Sharpe (Düzeltilmiş — Muhafazakâr NW, `n_eff <= n`) | Yıllık Net Sharpe (Düzeltilmiş — Sınırsız NW Bartlett) | Yıllık Net Sharpe (Düzeltilmiş — Sınırsız AR(1) lag-1) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **A** | 2010-06-07 → 2018-12-31 | 2109 | 8,4024 | 305 | 118 (%38,7) | +11,65 | −2,78 | **1,0154** | **0,9795** | 0,9795 | 0,9841 |
| **B** | 2019-01-02 → 2025-12-31 | 1724 | 6,8685 | 241 | 86 (%35,7) | +20,91 | +8,99 | **1,6078** | **1,6078** | 1,8307 | 1,8217 |
| **C** | 2026-01-02 → 2026-12-28 | 246 | 0,9801 | 34 | 10 (%29,4) | +28,95 | +31,69 | **2,4878** | **2,4878** | 3,0811 | 3,3148 |

*Kaynak betik: `06_yeniden_hesap.py`. Ek kırılımlar (`06_yeniden_hesap.py`, `08_elle_dogrulama_ve_ek_kontrol.py`):*
- **Yön dağılımı (Alış / Satış):** A: 170 / 135; B: 145 / 96; C: 21 / 13.
- **Brüt ve Maliyet ortalamaları (bp):** A: brüt +13,61 (medyan −0,69), maliyet 1,95 (medyan 1,74); B: brüt +22,14 (medyan +12,40), maliyet 1,22 (medyan 1,12); C: brüt +29,63 (medyan +32,32), maliyet 0,69 (medyan 0,68).
- **Yoğunlaşma / En iyi 5 işlem çıkarılmış (ölçekli nete göre, Metodoloji §4.5):**
  - A (`n=300`): ort. net +8,82 bp, ham Sharpe **0,7462** (tümü: 1,0154).
  - B (`n=236`): ort. net +16,85 bp, ham Sharpe **1,3632** (tümü: 1,6078).
  - C (`n=29`): ort. net +5,31 bp, ham Sharpe **0,8203** (tümü: 2,4878 — C'de işlem sayısı az olduğundan kârın önemli bölümü en iyi 5 işlemde toplanmış; yıllık değerlendirmede küçük örneklem uyarısıdır).
- **A dönemi medyan uyarısı:** A'da ortalama net +11,65 bp pozitif iken medyan net −2,78 bp negatiftir (sağa çarpık dağılım: kayıplar erken çıkışla sınırlanırken kazançlar 15:30'a kadar kuyrukta toplanıyor).

### Otokorelasyon Düzeltmesi Yöntemi (Tanım #13)

İşlem sırasındaki ölçekli net serisi $y_1, \dots, y_n$ için örneklem otokorelasyonları $\hat{\rho}_k = \frac{\sum_{t=k+1}^{n} (y_t - \bar{y})(y_{t-k} - \bar{y})}{\sum_{t=1}^{n} (y_t - \bar{y})^2}$ hesaplandı:
- **A:** $\hat{\rho}_1 = +0{,}0313, \hat{\rho}_2 = +0{,}0198, \hat{\rho}_3 = -0{,}0441, \hat{\rho}_4 = +0{,}0373, \hat{\rho}_5 = +0{,}0462$
- **B:** $\hat{\rho}_1 = -0{,}1243, \hat{\rho}_2 = -0{,}0620, \hat{\rho}_3 = +0{,}0746, \hat{\rho}_4 = -0{,}0379, \hat{\rho}_5 = +0{,}0682$
- **C:** $\hat{\rho}_1 = -0{,}2794, \hat{\rho}_2 = +0{,}1197, \hat{\rho}_3 = -0{,}0974, \hat{\rho}_4 = +0{,}0606, \hat{\rho}_5 = -0{,}0904$

Birincil yöntem olarak **Newey-West (Bartlett çekirdekli) varyans şişirme faktörü (VIF)** kullanıldı: gecikme uzunluğu $L = \max(1, \lfloor 4(n/100)^{2/9} \rfloor)$ (A: $L=5$, B: $L=4$, C: $L=3$),
$$\text{VIF} = 1 + 2 \sum_{k=1}^{L} \left(1 - \frac{k}{L+1}\right)\hat{\rho}_k, \qquad n_{\text{eff}} = \frac{n}{\text{VIF}}, \qquad \text{SR}_{\text{adj}} = \text{SR}_{\text{ham}} \sqrt{\frac{n_{\text{eff}}}{n}}.$$
- A'da $\text{VIF} = 1{,}0746$, $n_{\text{eff}} = 283{,}81 / 305$ → $\text{SR}_{\text{adj}} = 0{,}9795$.
- B'de ($\text{VIF} = 0{,}7713$) ve C'de ($\text{VIF} = 0{,}6519$) lag-1 otokorelasyonu negatif olduğu için sınırsız $n_{\text{eff}}$ sırasıyla $312{,}47 > 241$ ve $52{,}15 > 34$ çıkarak Sharpe'ı *yukarı* taşımaktadır. Muhafazakâr istatistik raporlaması gereği $n_{\text{eff}} = \min(n, n/\text{VIF})$ üst sınırı konulduğunda B ve C'nin düzeltilmiş Sharpe değerleri ham değerleriyle eşit kalır (1,6078 ve 2,4878). Karşılaştırma kolaylığı için hem muhafazakâr (üstten sınırlı) hem de sınırsız NW Bartlett ve AR(1) lag-1 ($n_{\text{eff}} = n(1-\hat{\rho}_1)/(1+\hat{\rho}_1)$) sonuçları tabloda birlikte verildi.
- Sıfır dolgulu günlük takvim serisinde (`09_ek_dogrulama.py`) NW VIF tüm dönemlerde 1'in altındadır (A: 0,9611; B: 0,8131; C: 0,9434).

---

## 2. Tanımda Belirsiz Bulunan Noktalar ve Seçilen Yorumlar

1. **Erken çıkışta spread formülü (Tanım #11):**
   - *Belirsizlik:* "Erken çıkışta giriş ve çıkış spread'inin büyüğü" ifadesi, yalnızca erken çıkış bacağının spread'inin mi $\max(s_{\text{in}}, s_{\text{out}})$ alınacağını yoksa hem giriş hem çıkış bacağının mı bu değerle değiştirileceğini açıkça belirtmiyor.
   - *Seçim ve gerekçe:* Giriş gerçekten 10:01'de gerçekleştiğinden ve 10:01 kotasyonu bilindiğinden yalnızca erken çıkış bacağında $\max(s_{\text{in}}, s_{\text{out}})$ kullanıldı (TBBO dosyaları yalnızca 09:59–10:04 ve 15:28–15:33 pencerelerini içerdiği için gün içi erken çıkış anının kotasyonu dosyada yok).
   - *Duyarlılık (`07_duyarlilik_ve_tuhaf_veri.py`):* Her iki bacakta da $\max$ alınsaydı Sharpe değişimi A'da −0,0009 (1,0154 → 1,0144), B'de −0,0003 (1,6078 → 1,6075), C'de 0,0000 olurdu; etki ihmal edilebilir.
2. **"Önceki 60 günün ölçülenlerinin ortalaması" vs "son ölçülen 60 gün" ve yarım günler (Tanım #11):**
   - *Belirsizlik:* 60 günlük pencere son 60 *ölçülen* gün mü, yoksa son 60 *tam işlem günü* içindeki ölçümler mi? Yarım günlerin 10:01 kotasyonu havuza giriyor mu?
   - *Seçim ve gerekçe:* 2026-09-21 sonrası ifadesiyle ("son ölçülen 60 günün ortalaması") tutarlı olacak biçimde, her bacak için ayrı ayrı son 60 ölçülen günün ortalaması alındı.
   - *Duyarlılık (`07_duyarlilik_ve_tuhaf_veri.py`):* 2026-09-21 sonrası için yarım günlü ve yalnızca tam günlü 60 ölçüm ortalaması **birebir aynıdır** (giriş 4,4883, çıkış 3,1700 tick). Son 60 tam gün içindeki 59 ölçüm alınsa fark ~0,09 tick (< 0,005 bp) düzeyindedir.
3. **10 saniyelik TBBO pencere ucu ve yüzdelik tanımı (Tanım #11):**
   - *Seçim:* `[10:01:00, 10:01:10)` ve `[15:30:00, 15:30:10)` yarı-açık aralıkları, `ts_event` zaman damgası ve standart doğrusal interpolasyonlu `%90` (`np.quantile(..., 0.90)`) kullanıldı.
   - *Duyarlılık (`04_detay_kontrol.py`):* Kapalı aralık `<= 10s` ile fark 2000+ gün içinde yalnızca 1 günde 0,1 tick (ortalama fark 0,00005 tick).
4. **2016–2017 TBBO dosyalarında vade eşlemesi (Tanım #11):**
   - *Belirsizlik/Veri özelliği:* `nq_tbbo_2016.tbbo.parquet` ve `nq_tbbo_2017.tbbo.parquet` dosyalarında `symbol` sütunu sürekli sembol `NQ.v.0` olarak kayıtlıdır; gerçek kontrat adı `symbol` sütununda yoktur.
   - *Seçim:* `instrument_id` sütunu `nq_tanim_2016_2019.definition.parquet` üzerinden gerçek kontrat `(maturity_year, maturity_month)` kimliğine birebir eşlendi (`02_tbbo_incele.py`). Böylece 2016–2017'de yalnızca 1 günde (`2016-12-12`) TBBO vadesinin aktif vadeden farklı olduğu tespit edildi. (Eğer `symbol == aktif_vade` diye doğrudan metin karşılaştırması yapılsaydı 2016–2017'nin tamamı yanlışlıkla "başka vade" sayılıp fallback'e düşerdi!)
5. **Soğuk başlangıçta ilk gün (Tanım #1, #2, #14):**
   - A (2010-06-07) ve B (2019-01-02) dönemlerinin ilk günlerinde önceki NYSE gününe ait barlar ilgili dönem dosyasında yoktur (`nq_1m_2010_2015` 2010-06-06 18:00 NY'de, `nq_1m_2019` 2019-01-01 18:00 NY'de başlar). Dolayısıyla bu iki gün `P1601` kurulamadığı için Tanım #2 gereği atlanır; ilk günün aktif vadesi ilk seansın en hacimli kontratı olarak başlatılır ve 20 günlük pencereler ertesi günden itibaren dolar. C dönemi 2025 sonuyla ısınır; 2025-09-01'den bağımsız başlatıldığında da C'nin tüm 34 işlemi `1,11e-16` farkla birebir aynı çıkar (`09_ek_dogrulama.py`).
6. **Otokorelasyon düzeltmesinde negatif otokorelasyon davranışı (Tanım #13):**
   - Tanım belirli bir çekirdek, gecikme kuralı veya `n_eff <= n` sınırı belirtmediğinden, yukarıda hem muhafazakâr (üstten `n` ile sınırlı NW Bartlett) hem sınırsız NW Bartlett ve AR(1) lag-1 değerleri birlikte raporlandı.

---

## 3. İleriye Bakma ve Veri Sorunları / Tuhaflıkları

### İleriye Bakma Değerlendirmesi
- **Sinyal, vade roll'u, 20 günlük eşikler, oynaklık (`sigma`) ve erken çıkış tetiklemesi:** Tamamen karar anında bilinen geçmiş veriye dayanır; ileriye bakma tespit edilmedi.
- **Erken çıkış maliyetinde gün içi ileri bilgi kullanımı (Tanım #11):** Erken çıkış yapan işlemlerde çıkış spread'i olarak $\max(\text{spread}_{10:01}, \text{spread}_{15:30})$ kullanılması, örneğin 11:17'de kapanan bir işlem için henüz gözlenmemiş olan 15:30:00–15:30:10 kotasyon bilgisini maliyet hesabına sokar. Bu kural giriş/çıkış kararını veya işlem seçimini etkilemez ve TBBO verisinin gün ortasında bulunmaması sebebiyle muhafazakâr bir maliyet vekili olarak tasarlanmıştır; ancak teknik anlamda gün içi ileri bilgi kullanımıdır.

### Veride Tespit Edilen Sorunlar ve Tuhaflıklar
1. **2014 yılında 6 tam NYSE günü ham OHLCV dosyasında tamamen eksik (`07_duyarlilik_ve_tuhaf_veri.py`):**
   - `nq_1m_2010_2015.ohlcv-1m.parquet` dosyasında `2014-06-12`, `2014-06-13`, `2014-09-23`, `2014-09-24`, `2014-09-25` ve `2014-12-31` tarihlerinde **0 bar** vardır.
   - Bunun doğrudan sonucu olarak ertesi işlem günlerinde (`2014-06-16`, `2014-09-26`, `2015-01-02`) önceki gün kapanışı (`P1601`) kurulamamakta ve toplam **9 tam gün** A döneminden ve 20 günlük pencerelerden düşmektedir. Ayrıca `2014-06-12`/`13` tam Haziran vade roll haftasına denk geldiğinden, normalde 16 Haziran'da geçilecek olan `NQU4` roll'u 17 Haziran'a sarkmıştır (16 Haziran zaten `P1601` eksikliğinden işlem dışıdır).
2. **2018–2025 TBBO dosyasında 23 adet negatif (çapraz) spread satırı (`02_tbbo_incele.py`):**
   - `nq_tbbo_2018_2026.parquet` içinde `ask_px_00 < bid_px_00` olan 23 satır (`-23,75` ile `-114,00` puan arası) vardır. Tümü `10:00:05`–`10:00:13` NY arasında (10:00 ekonomik veri açıklamasındaki çapraz defter anları) yer aldığından bizim `10:01:00` ve `15:30:00` pencerelerimizi etkilememektedir (`03_uc_durum_incele.py`).
3. **2016–2017 TBBO sembol biçimi uyumsuzluğu (`01_veri_incele.py`, `02_tbbo_incele.py`):**
   - 2016–2017 TBBO dosyaları indeks olarak `ts_recv` ve sembol olarak `NQ.v.0` kullanırken, 2018–2026 TBBO dosyaları indeks olarak `ts_event` ve gerçek kontrat sembolünü (`NQH8` vb.) kullanmaktadır. 2016–2017'de gerçek vade yalnızca `instrument_id` üzerinden tanım dosyasıyla çözülerek doğrulanabilir.
4. **Roll günlerinde TBBO vade uyuşmazlığı (`06_yeniden_hesap.py`, `07_duyarlilik_ve_tuhaf_veri.py`):**
   - A döneminde 1 tam gün (`2016-12-12`), B+C dönemlerinde 28 tam günde TBBO dosyası o günün aktif vadesini değil bir önceki vadeyi içermektedir. Bunların 5'i işlem gününe denk gelmiş ve Tanım #11 gereği 60 günlük ortalama spread uygulanmıştır. (2026-09-21 sonrası TBBO bulunmayan dönemde ise 9 işlem 60 günlük sabit ortalamayı kullanmıştır.)
5. **Pazar günü 17:59 NY tekil barı (`08_elle_dogrulama_ve_ek_kontrol.py`):**
   - `nq_1m_2016_2018.ohlcv-1m.parquet` içinde `2018-08-05 17:59:00-04:00` (Pazar, CME 18:00 açılışından 1 dakika önce) tarihli 73 hacimli tek bir `NQU8` barı bulunmaktadır. Vade ortasında olduğu için roll kararını etkilememiştir.
6. **Limit-down / Devre kesici eksik bar günleri (`06_yeniden_hesap.py`, `08_elle_dogrulama_ve_ek_kontrol.py`):**
   - 09:29 barı eksik (limit-down nedeniyle `P0930` yedeği çalışan) 6 gün: `2015-08-24` (09:24), `2020-03-09` (09:23), `2020-03-12` (09:24), `2020-03-13` (09:24), `2020-03-16` (09:18), `2020-03-18` (09:06).
   - 09:30–09:59 arasında NYSE Level 1 devre kesicisi nedeniyle 13–14 dakikası eksik 3 işlem günü: `2020-03-09` (16/30 bar), `2020-03-12` (17/30 bar), `2020-03-16` (16/30 bar).
   - 10:01–15:29 arasında devre kesici eksikliği olan 1 işlem günü: `2020-03-18` (12:58–13:10 arası 13 bar eksik; erken çıkış 12:54'te, devre kesiciden 4 dakika önce tetiklenmiştir).
   - Tüm 580 işlemde `P1601` 5-dakika yedeği, 10:01 giriş yedeği, 15:30 çıkış yedeği ve 15:29 erken çıkış sınır durumu **0 kez** yaşanmıştır.

---

## 4. Ham Barlardan Bağımsız Elle Doğrulama (10+ İşlem)

Sabit tohumla (`seed=20261229`) üç dönemden katmanlı rastgele seçilen **10 işlem** (`2011-03-03`, `2014-02-24`, `2015-01-12`, `2018-05-21`, `2019-02-21`, `2019-04-23`, `2019-12-27`, `2021-09-13`, `2026-07-22`, `2026-11-09`) ham parquet dosyalarından bağımsız olarak tek tek yeniden hesaplanmıştır (`08_elle_dogrulama_ve_ek_kontrol.py`). Ayrıca `2026-11-09`'un önceki 20 günlük yuvarlanan pencereleri (`gece_orani`, `uzaklik`, `sigma`) ve ABD/İngiltere yaz saati uyumsuzluk haftasındaki `2016-03-23` (Londra 08:00 = NY 04:00 EDT + 2016 TBBO `instrument_id` eşlemesi) ham parquet'ten ayrıca doğrulanmıştır (`09_ek_dogrulama.py`). Tüm kontrollerde maksimum mutlak fark `< 1,1e-14` (10/10 tam eşleşme) çıkmıştır.

---

## 5. Tek Cümlelik Hüküm

Üç dönemin ham OHLCV, tanım ve TBBO dosyalarından bağımsız yeniden hesabı, yukarıda belgelenen küçük yorum seçimleri ve 2014 eksik günleri ile erken çıkış maliyetindeki 15:30 spread kullanımı şerhleriyle birlikte, `GOREV.md` tanımına uygun olarak tamamlanmış ve 10 rastgele işlemde ham barlardan tam olarak doğrulanmıştır.
