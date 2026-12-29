# NQ gece kabul/ret modeli

**English summary.** An intraday model for Nasdaq-100 futures (NQ/MNQ). After a notable overnight move, if price spends most of 09:30–10:00 ET outside the London-session range and is still far enough outside at 10:00, the model enters in that direction at 10:01 and exits at 15:30, or earlier if price settles back inside. Every parameter was chosen on 2019–2025. It was then tested on 2010–2018 and once on 2026. This repo contains the rule, a single-file reproduction script, the list of all 580 trades and the full research log, including failed ideas and our own bugs. Profitable in backtests; **not yet proven live**. Not investment advice. The rest is in Turkish; any AI assistant can walk you through it.

---

Teoriye dayalı, kuralları sonuçtan önce yazılmış ve her denemesi sayılmış bir gün içi model. **Geçmiş testlerde kârlı, canlıda henüz kanıtlanmadı.** Yatırım tavsiyesi değildir.

## Teori

Gece piyasası görece hacimsizdir. Belirgin bir gece hareketinden sonra New York'taki büyük oyuncular ilk yarım saatte bu hareketi ya **kabul** eder ya da **reddeder**: fiyatı gece aralığının dışına çıkarıp orada tutarlar. Büyük emirler tek anda bitmediği için fiyatın gün içinde aynı yönde gitmesi beklenir.

## Kural

Saatler New York'tur.

1. **Gece:** Önceki kapanıştan (16:00 barının kapanışı) 09:30'a net hareket, son 20 gecenin ortancasının 0,60 katından büyük olmalı. Kabaca en küçük üçte bir atılır.
2. **Sınırlar:** Londra 08:00 ile New York 09:30 arasının en yükseği ve en düşüğü.
3. **Karar:** 09:30–10:00'ın en az 15 dakikası aynı sınırın dışında kapanmalı, 10:00 fiyatı da dışarıda olmalı.
4. **Uzaklık:** 10:00 fiyatının sınıra uzaklığı, son 20 günün tipik ilk yarım saat hareketinin en az 0,70 katı olmalı.
5. **Giriş:** 10:01. Üst sınırın üstünde alış, alt sınırın altında satış.
6. **Çıkış:** Girişten sonraki son 10 dakika kapanışının en az 5'i ve sonuncusu geçilen sınırın içine dönmüşse sonraki dakika çıkılır (en erken 10:11). Yoksa 15:30'da.

Yarım günlerde işlem yok. Günde en fazla bir işlem. Tam tanım tek dosyada: [`model.py`](model.py).

## Sonuçlar

Maliyet dahil (ölçülen spread ve komisyon):

| Dönem | Rolü | İşlem | Net Sharpe | İşlem başına net | Sıradan işlem (medyan) |
|---|---|---|---|---|---|
| 2019–2025 | Bütün ayarlar burada seçildi | 241 | 1,61 | 20,9 bp | 9,0 bp |
| 2010–2018 | Sınav (iki kez bakıldı) | 305 | 0,98 | 11,7 bp | −2,8 bp |
| 2026 (28 Aralık'a kadar) | Sınav (bir kez bakıldı) | 34 | 2,49 | 28,9 bp | 31,7 bp |
| **2010–2018 + 2026** | **Seçim yapılmayan dönemler** | **339** | **1,15** | **13,4 bp** | |

## Zayıf yanlar

- **2019–2025 iyimserdir.** Ayarlar o dönemin sonucuna bakılarak seçildi. 1,61 beklenti değildir; bizim gerçekçi beklentimiz 0,6–1,0.
- **2010–2018 tam temiz değil.** İlk bakıştan sonra gece filtresi değişti (gerekçesi 2019–2025'ten geldi) ve döneme ikinci kez bakıldı. İlk bakışta, eski filtreyle ve çıkışsız kural 0,54 ile, 0,50'lik tabanı kıl payı geçti.
- **2010–2018'de kazanç çıkış kuralına dayanıyor.** Son model çıkışsız 0,47'de kalıyor.
- **2026 yalnızca 34 işlem.** En iyi 5'i çıkınca ortalama 28,9'dan 3,4 bp'ye düşüyor.
- **Mekanizma kanıtlanmadı.** Büyük oyuncuların gerçekten böyle davrandığını doğrudan ölçmedik.
- **Maliyet varsayımları.** 2010–2015 spread'i ve 2019 öncesi komisyon varsayımdır. MNQ'nun kendi spread'i yerine NQ'nunki kullanıldı. Gerçek dolum kayması ölçülmedi.

## Kendin doğrula

Ham veri burada yok, lisansı dağıtmaya uygun değil. [Databento](https://databento.com)'dan indir:

| Veri seti | Sembol | Şema | Aralık |
|---|---|---|---|
| `GLBX.MDP3` | `NQ.FUT` (parent) | `ohlcv-1m` | 2010-06-06 → 2026-12-29 |

```bash
pip install -r requirements.txt
```
```bash
python model.py --bar veri/*.dbn.zst
```

Kod işlemleri baştan hesaplar ve [`islemler.csv`](islemler.csv) ile karşılaştırır. Beklenen: **580/580 işlem, yön farkı 0**.

Spread verisi olmadan beklenen çıktı (medyan yukarıdaki tablodan biraz farklıdır, çünkü spread yıllık ortalamadır):

| Dönem | İşlem | Net Sharpe | Net bp | Medyan bp | Erken çıkış |
|---|---|---|---|---|---|
| 2010–2018 | 305 | 0,98 | 11,7 | −2,8 | 118 |
| 2019–2025 | 241 | 1,61 | 20,9 | 11,3 | 86 |
| 2026 | 34 | 2,49 | 28,9 | 31,7 | 10 |

- Spread verisi olmadan yıllık ortalama spread kullanılır; net getiri işlem başına en çok birkaç baz puan oynar, işlemler aynı kalır.
- Birebir net getiri için `NQ.v.0` (continuous) `tbbo` verisi de gerekir: 2016-01 → 2026-09-21. `--tbbo` ile verilir.
- Bizim dosyalarda bar sayısı (vadeler arası farklar dahil): 2010–2015 2.075.313, 2016–2018 1.321.325, 2019 462.799, 2020–2025 3.065.330, 2026 541.276.
- 2014'te altı günün verisi sağlayıcıda da yok: 12–13 Haziran, 23–25 Eylül, 31 Aralık.

## Nasıl geldik

Denemeler çalıştırılmadan önce deftere yazıldı: [`arastirma/DENEME_DEFTERI.jsonl`](arastirma/DENEME_DEFTERI.jsonl). Tek istisna D026: sonucu bir prova sırasında istemeden görüldü ve sonradan sayıldı. **Sonuca bakan 20 deneme** var; veri kontrolü, ön eleme, denetim ve hata düzeltmeleri ayrıca kayıtlı. Bazı denemelerde çok seçenek sınandı, bu yüzden deneme sayısı tek başına arama genişliğini göstermez.

| Adım | Ne oldu | Kayıt |
|---|---|---|
| Ana kural | Eşiği kıl payı geçti, Sharpe 0,63 | D007, D012 |
| Uzaklık şartı | Yakın kırılımlar kaybettiriyordu; en yakın üçte bir atıldı | D014–D017 |
| Stoplar | 16 çıkış denendi. ATR stopları kötüleştirdi, hiçbiri Sharpe ölçütünü geçemedi | D022 |
| Tutunma çıkışı | Düşüşü küçülttüğü için tek aday olarak, şartı önceden yazılıp 2010–2018'e götürüldü | D023 |
| 2010–2018, ilk bakış | Kural 0,54 ile geçti, çıkış üç şartını sağladı | D029, D030 |
| Gece filtresi | Ortanca yerine alt üçte bir atıldı | D033 |
| 5/3 fikri | İlk 5 dakikayla ek işlem almak; işe yaramadı, eklenmedi | D026, D034 |
| 2010–2018, ikinci bakış | Son model geçti | D037, D038 |
| 2026 | Bir kez açıldı, geçti | D043, D044 |
| Bağımsız hesap | İkinci bir yapay zekâ, kodumuzu görmeden 580 işlemi yeniden hesapladı | N002 |

**Hatalarımız da kayıtta.** En önemlileri: ısınma dönemini iki kez saymak, eksik günde sonraki 20 günü düşüren kod, 5/3 fikrini önce yanlış kodlamak ve bağımsız hesabın bulduğu yuvarlama hatası. Hepsi düzeltildi, eski ve yeni sonuç birlikte yazıldı.

## Depoda ne var

- [`model.py`](model.py), [`islemler.csv`](islemler.csv), [`NYSE.csv`](NYSE.csv): modeli yeniden üretmek için gereken her şey.
- [`arastirma/KARAR_GUNLUGU.md`](arastirma/KARAR_GUNLUGU.md): bütün hikâye; ön kayıtlar, kararlar, sonuçlar, iki yapay zekânın birbirini eleştirdiği konsey turları.
- [`arastirma/kod/`](arastirma/kod): araştırmanın asıl kodu. Kendi veri kilidimize bağlı olduğu için doğrudan çalışmaz; çalıştırmak için `model.py`'yi kullan.
- [`arastirma/denetim/`](arastirma/denetim): bağımsız denetimlerin hükmü ve betikleri.
- [`Metodoloji.md`](Metodoloji.md), [`cekirdek/`](cekirdek): çalışma kurallarımız ve onları zorlayan araçlar.

## Git geçmişi hakkında

`arastirma/` klasörünün commit'leri özel depomuzdan **asıl saatleriyle** aktarıldı; her commit'in altında asıl kimliği (`Kaynak-commit`) yazıyor. Kuralların sonuçlardan önce yazıldığı buradan izlenebilir. Saatler kendi bilgisayarımızındır, bağımsız bir kurum onaylamadı.

Aktarırken çıkarılanlar: giriş ve çıkış fiyatlarını içeren iki dosya (veri lisansı), başka projelerimizin adını içeren ham konsey dosyası (metinleri karar günlüğünde duruyor), veri erişim kaydı ve kişisel hesap tutarı.

Araştırmayı insan yönetti; kodu ve testleri Claude yazdı, bağımsız denetimi Gemini Neon yaptı.

## Lisans

[MIT](LICENSE): herkes kullanabilir, değiştirebilir ve paylaşabilir; garanti verilmez. Piyasa verisi bu lisansa dahil değildir, onu kendi sağlayıcından alırsın.
