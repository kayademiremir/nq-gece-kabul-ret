# Karar günlüğü: ABD_Endeks / 01_GeceKabulRet

Açılış: 2026-12-29T07:42:47Z · Tür: teori · Evrendeki sıra: 1

## Ön kayıt

### 1. Girişim

- **Ad ve veri evreni:** 01_GeceKabulRet, ABD_Endeks (NQ).
- **Evrendeki sıra:** 1.
- **Tür ve arama genişliği:** Teori ucu. Tek ana kural (§2). Eşik deneme sayısına göre konur; birbirine benzeyen versiyonlarda (ör. stoplu ve stopsuz) benzerlik hesaba katılır.
- **Önceki girişimlerle benzerlik ve aktarılan deneme ya da aday sayısı:** Evrenin ilk girişimi; aktarılan 0.

### 2. Hipotez

- **Kullanıcının cümlesiyle:** "Gece kayda değer hareket eden NQ'yu, sabah gelen büyük oyuncular ilk yarım saatte gece aralığının belirgin dışına çıkarıp orada tutarsa, fiyat o yönde gitmeye eğilimlidir. Sebep: NY'deki büyük oyuncular, gecenin nispeten hacimsiz hareketini ya kabul ya da reddeder." Fikir kullanıcının; 2023-2025 arasında gözlemlediğini düşünüyor. Kurallar 29.12.2026'da konuşularak netleşti.
- **Okunan teori notları:** Yok (evrenin ilk girişimi).
- **Test edilen tam ifade:** Kullanıcı 29.12.2026'da, kaynak taramasından önce onayladı.
  - **Gece hareketi:** önceki işlem gününün 16:01 fiyatından bugün 09:30'a net değişim (NY saati). Hafta sonunda cuma 16:01'den; önceki gün yarım günse o günün resmî kapanışından.
  - **Kayda değer gece:** net değişimin mutlak değeri, önceki 20 gecenin mutlak net değişimlerinin ortancasından büyük.
  - **Sınırlar:** Londra 08:00'den (çoğu gün 03:00 NY) 09:30 NY'ye kadarki en yüksek ve en düşük fiyat. Asya bilerek dışarıda: kullanıcıya göre düşük hacimli hareketi anlamsız.
  - **Karar:** 09:30-10:00'ın en az 15 dakikası (toplam, 1 dakikalık kapanışlarla) aynı sınırın dışında ve 10:00'daki fiyat da o sınırın dışında. En az uzaklık şartı yok.
  - **Yön:** tepenin üstünde alış, dibin altında satış. Gece yönüyle aynıysa "kabul", tersse "ret".
  - **Giriş ve çıkış:** 10:01'de giriş, 15:30'da çıkış, stop yok. Günde en çok bir işlem.
  - **İşlem yok:** fiyat aralığın içindeyse ya da yarım günse. 08:30 veri günleri dahil.
  - **Dışarıda bırakılanlar:** hacim, stop ve en az uzaklık. Sonradan eklenen her versiyon deneme sayılır.

### 3. Mekanizma ya da arama uzayı

- **Teori ucu:**
  - **Kim ödüyor, neden zorunda:** NY'de tek seferde giremeyecek kadar büyük emri olanlar; emri böldükleri için kalan parçaları daha kötü fiyattan doldururlar. Kimler olduğu taramada adlandırılacak.
  - **Ne zaman:** ilk parçalar 09:30-10:00'da yönü belli eder, kalanı güne yayılır. Çıkış 15:30, son 30 dakikanın kapanış akışından uzak durmak için.
  - **Gecenin rolü (kullanıcı):** büyük gece ya ince hacimde sapmış fiyattır (NY düzeltir, ret) ya da gerçek bilgidir (NY katılır, kabul). Sakin gecede yargılanacak bir şey yoktur.
  - **Neden hâlâ ödüyor, neden herkes yapmıyor:** açık. NQ'da kapasite büyük olasılıkla büyük, yani küçük kapasite savunması yok. Tarama ve ön elemede zorlanacak.
  - **Doz-tepki (kurala girmez, aday sayılmaz):** (1) gece hareketi (tipik geceye oranla) büyüdükçe etki büyür; (2) fiyatın sınıra uzaklığı (tipik ilk yarım saat hareketine oranla) arttıkça etki büyür. Uzaklık iki ölçüyle: 10:00 fiyatı ve 30 dakikanın ortalaması; ret ve kabul ayrı. Rette ters dönebilir: fiyat dünkü kapanışın altına indiyse düzeltilecek sapma kalmamıştır. Gruplar kendi oynaklıklarına bölünerek karşılaştırılır.
  - **Diğer beklentiler:** ret kabulden güçlü; 10:00'da dışarıda olan günler, 15 dakikayı dışarıda geçirip içeri dönenlerden iyi.
  - **Halkalar (hepsi taramadan önce [Ç]):**
    - Büyük oyuncular gece hareketini açılışta kabul ya da reddeder [Ç].
    - Bu karar 09:30-10:00'da gece sınırının dışında tutunma olarak görünür [Ç].
    - Emirler güne yayılır [Ç].
    - Kalan parçalar fiyatı öngörülebilir biçimde iter; piyasa bunu 10:00'da baştan fiyatlamaz [Ç]. En zayıf halka.
    - Gece hareketi ince hacimde oluşur [Ç]; hacim ön elemede ölçülür.
  - **Bilinirlik:** Açılış aralığı kırılımı çok bilinen bir fikir; fark gece hareketi ve gece aralığı. Kaynağı ve sonrası taramadan sonra yazılacak. Bizimkine çok benzeyen bir kuralı ABD endekslerinde 2010-2018 ya da 2026 verisiyle sınayan çalışmaların yalnızca künyesi ve dönemi yazılır, sonucu açılmaz.
- **Madencilik ucu:** Uygulanmaz (teori girişimi).
  - **Hücre sayısı:** Uygulanmaz.

### 4. Veri

- **Enstrüman ve dönem:** NQ, 2010-06 → 2026-10-16 (1 dakikalık; spread için TBBO 2016'dan itibaren).
- **Örneklem içi ve holdout ayrımı:** Kullanıcının seçimi: geliştirme 2019-01 → 2025-12 (gözlem yılları burada kalır); OOS 2010-06 → 2018-12 ve 2026-01 → 2026-10-16. Araçta 2019 öncesi kilitli dilim, 2026 holdout olarak tanımlanır (veri kopyalanmadan önce).
- **Holdout temiz mi:** Dönem evrende açılmış ya da başka bir girişimin örneklem içinde kalmışsa (`python3 -m cekirdek donem-kullanimi`) u kaç, mekanizma neden farklı? Holdout tabanı u ile değişmez; bu yoldan çıkan GO şartlıdır (Metodoloji §2).
- **Holdout okuma kuralı:** Ne zaman ve kim tarafından açılacak. Holdout kodu açılıştan önce örneklem içi veriyle kuru çalıştırılır.
- **Örneklem kenarındaki olaylar:** Penceresi veri başlangıcından önceye, holdout sınırının öbür yanına ya da yayımlanmamış bir girdiye düşen olaylar nasıl ele alınır? Kaç tane olması bekleniyor?
- **Vekil kullanımı:** Doğrudan ölçülemeyen bir şey varsa, vekil neyi kaybediyor?
- **Sonucu değiştirebilecek veri işleme seçimleri:** Sürekli kontrat ayarı, roll tarihi, uç değer, boşluk doldurma.

### 5. Ön eleme

Sonuç verisine bakmadan doldurulur.

- **Beklenen brüt hareket ve maliyete oranı:** Rakamı ve kaynağını yaz (makaledeki rakam, koşulsuz volatilite, bilinen maliyet). Makale varsa en güncel dönemin rakamı; net verildiyse brüte çevrimi; bizim piyasaya nasıl taşındığı (sabit büyüklük mü, oynaklığa ölçekli mi; koşulsuz mu, sinyale koşullu mu). Bilinen ileriye bakma hatası varsa makalesiz sayılır. Maliyet tick cinsinden, işlem yapılacak kontrat (mikro ya da standart); ücretler resmî tarifeden (kaynağıyla), spread ve derinlik hedef pencerede veriden ölçülerek (gerçekçi kötü ucuyla, abartılmaz) ve çok günlük pozisyonda roll maliyeti dahil. Veriyle ölçülemeyen kayma (gecikme, yarış, kuyruk sırası) maliyete konmaz; adıyla yazılır, sonuçta başabaş kayma ve 0,5 kayması olarak raporlanır, canlıda ölçülür (Metodoloji §4.3).
- **Üst sınır ve gereken hareket (Metodoloji §4.3):**
  - **Üst sınır (eleme kapısı):** (aşınmasız brüt − ölçülebilen maliyet) / işlem başına σ × √(yıllık bağımsız işlem). Yıllık net 1,0'ın altındaysa fikir elenir.
  - **Gereken brüt hareket:** ölçülebilen maliyet + 1,0 / √(yıllık işlem) × işlem başına σ.
  - **İzin verilen azami aşınma:** 1 − gereken brüt / aşınmasız brüt. §3.2'deki ortalamayla (%58) karşılaştırılır; tek başına elemez. Aşınma oranı seçilmez.
  - **Makale yoksa:** üst sınır uydurulmaz; gereken brüt hareket yazılır ve makul mü diye teste girmeye birlikte karar verilir.
- **Karar testinin gücü:** Örneklem içi uzunluk, aday sayısı ve eşikle (yön önceden belirlenmemişse iki yönlü), medyan adayda gerçek net Sharpe 1,0'ı görme olasılığı ve %80 güçle görülebilen en küçük net Sharpe (`istatistik.gorme_olasiligi`, `mde_sr`; `n_deneme` ile; ızgarada aşağıdaki güç hesabıyla, tablo ya da formülden değil). %80'in altındaysa ne yapılacağı. **%50'nin altındaysa durulur ve birlikte karar verilir** (Metodoloji §4.3): arama daraltılır, teoriye kayılır, veri beklenir ya da fikir ön elemede bırakılır; sürdürülürse bu büyüklükte bir etkinin bu ailede neden makul olduğu ve örneklemin bu aile için harcanacağı yazılır.
- **Kapasite tahmini:** Pencere (saat, gün, kontrat), pencerenin hacmi ve spread'i, tahmin edilen kapasite ve hesap yolu ([Y01]). Benim büyüklüğüme yetiyor mu (işlem yapılacak kontratın defteri), büyük oyuncuya neden yetmiyor (dayanak varlığın toplam likiditesi), düşük maliyetli hızlı oyuncu neden almıyor? Madencilikte pencere henüz belli değilse ne yapıldığı yazılır; hacme bakıp pencere seçmek ön eleme değil aramadır.
- **Etki biçimi varsayımı:** Yığılmış (belli bir anda sabit büyüklük), gürültüyle orantılı, eşit yayılmış ya da başka; bir ya da birkaç. Teori girişiminde de yazılır. Aramayı kısıtlamaz; sonradan başka bir biçime bakmak yeni bir seçimdir.
  - **Kör noktalar:** Bu biçim ve tasarımla görülemeyecek etkiler (ör. ızgaradan kısa, yönü günden güne değişen, bütün güne yayılmış, yalnızca seçilmeyen bir gün tipinde olan).
- **Gece ve hafta sonu taşıma:** Pozisyon gece ya da hafta sonu taşınıyor mu? Taşınıyorsa: buna izin veren bir prop firması var mı (resmî kural belgesinden), fiyat boşluğu riski hesaba göre ne kadar, yılda kaç bağımsız işlem çıkıyor ve ileri test bu yüzden ne kadar sürer? Taşınmıyorsa "uygulanmaz".
- **Izgara adımı ve eksenlerin güç hesabı (madencilik; teoride "uygulanmaz"):** Sonuç verisine bakmadan, koşulsuz gürültüyle (`istatistik.izgara_gucu`). Bu keşif gücüdür (brüt hareket); karar testinin gücü yukarıda.
  - Izgaraya verilen etki, en küçük etkinin brüt karşılığıdır: ölçülebilen maliyet + 1,0 / √(yıllık işlem) × işlem başına σ. Rakamı ve maliyetin kaynağını yaz; `izgara_gucu`'na maliyet açıkça verilir.
  - Aday adımlar ve eksenler; her birinin hücre sayısı, eşiği ve bu etkiyi yakalama olasılığı (aracın tablosu).
  - Seçilen: yakalama olasılığı %80'in üstünde kalan en ince adım ve eksen seçimi. Hiçbiri %80'e ulaşmıyorsa ızgaranın %80 güçle görebildiği en küçük yıllık net Sharpe ve 1,0'ı yakalama olasılığı yazılır; bu olasılık %50'nin altındaysa yukarıdaki durak.
- **Ayak izi kontrolü (varsa):** Ne ölçülecek (oynaklık, hacim, uç hareket, spread), nerede (pencere, gün tipi), hangi sonuç neyi değiştirir (`dagilim.harita`). Teoride ancak burada önceden yazılmışsa ve getiriye dokunmuyorsa ön eleme sayılır; madencilikte keşif denemesidir. Yoksa "uygulanmaz" yaz.
- **Veri kalitesi:** Kritik veri ikinci bir kaynakla doğrulandı mı? Seçilen sözleşme, ölçülen anlarda en likit sözleşmeyle aynı mı? Önce evren listesinin veri notları okunur. Girişime kopyalanan her enstrüman ve kilitli olmayan her dönem, kullanılsın kullanılmasın, ilk dokunuşta saat kayması, kesinti ve bozuk fiyat için denetlenir (getiriye bakmadan); sonuç denetlenen dönemle birlikte evren listesinin veri notlarına yazılır. Bozuk fiyat tanısı fiyatla orantılı (yüzde ya da bps) ve bar ile kotasyon karşılaştırılarak yapılır; aykırı satır sayısı raporlanır, ortalama uyum oranıyla yetinilmez. Bir işlemi ya da günü karar anından sonraki bilgiyle dışlayan temizlik kuralı yazılmaz (Metodoloji §4.1).
- **Arama alanı daralırsa:** Ön eleme alanı şu büyüklüğün altına indirirse durup kullanıcıyla konuşulur:
- **Sonuç:** Geçti ya da elendi. Elendiyse varsayımlarıyla birlikte karar günlüğüne yazılır.

### 6. Test

- **Ölçülecek şey:**
- **Getiri birimi:** Tick mi, yüzde mi, oynaklığa bölünmüş mü? Örneklemdeki fiyat düzeyi aralığı ve yıllara göre σ yazılır; fiyat düzeyi örneklemde belirgin değişiyorsa birim gerekçesiyle seçilir (sabit tick'lik bir etki ya da eşik, fiyat katlandıkça başka bir şey ölçer). Maliyet tick cinsinden tutulur ve getiri birimine her işlemin kendi fiyatıyla (oynaklığa bölünmüşse karar anında bilinen σ ile) çevrilir; ön elemedeki maliyet/σ dönemlere göre yazılır.
- **Karar anı ve dolum varsayımı:** Sinyal hangi bilgiyle, hangi anda üretiliyor; hangi fiyattan dolum varsayılıyor?
- **Maliyet varsayımı:** Komisyon ve hedef pencerede ölçülen spread (gerçekçi kötü ucuyla); karar bununla verilir. Veriyle ölçülemeyen kayma maliyete konmaz; başabaş kayma (net ortalamayı sıfırlayan ek kayma) ve 0,5 kayması (net Sharpe'ı 0,5'e düşüren ek kayma; Sharpe örneklem içi ve holdout birlikte) raporlanır. GO olursa canlıdaki ilk kayma kontrolünün işlem sayısı burada yazılır.
- **Karşılaştırma:** Teori ucunda negatif kontrol (etkinin olmaması gereken yer ve zaman). Madencilikte boş (null) dağılım (rastgele giriş ya da permütasyon). Kaydırma ya da blok permütasyonunda en küçük kaydırma sinyal ve tutma ufkundan uzun olur; kısa kaydırma sinyali kendi getirisine sızdırır ve testi gevşetir.
- **Sentetik sınama (testlerin testi, Metodoloji §4.1):** Kenarsız ve kenarlı senaryolar; enjekte edilen etki, sentetik veride gerçekleşen Sharpe olarak ölçülür ve raporlanır (oynaklık değişkense hedeflenenden sapar ve güç yanlış görünür).
- **Karar istatistiğinin sağlamlığı:** Ağır kuyruklu ya da varyansı değişen veride karar istatistiği neye duyarlı (birkaç oynak gün, birkaç büyük işlem)? Sağlam bir alternatif karar ölçütü mü olacak, yoksa yalnızca rapora mı yazılacak?
- **Madencilikte keşif turları:** Her turun kendi gürültü ölçüsü (ör. karıştırılmış verideki tepe değerin %90'lık değeri), kaç karıştırmayla hesaplanacağı ve tepe eşiğe çok yakınsa ne olacağı. Keşfin tepesi gürültüdeyse doğrulamaya geçilmez.
- **Deneme planı:** Her deneme rolüyle ve amacıyla (`test`, `kesif`, `mekanizma`, `on_eleme`, `veri_kalitesi`, `denetim`).

### 7. Karar ölçütleri

Bu bölüm birlikte doldurulur.

- **Deneme bütçesi:** Bir referanstır, kota değildir.
- **Başarı ölçütü ve eşikler:** Arama genişliği, deneme sayısı ve evrendeki sıra dikkate alınarak. Sonraki süzgeçler (doğrulama, holdout, ileri test) ve hepsinden şans eseri geçme olasılığı. Aynı veriyi paylaşan süzgeçlerin olasılıkları çarpılmaz, birlikte simüle edilir (çarpım sahte geçişi küçük gösterir); yalnızca ayrı veriler (ör. örneklem içi ve holdout) çarpılır.
  - Evren satırı: evrende teste giren girişim sayısı (k) ve GO sayısı; edge'siz stratejinin bütün süzgeçlerden geçme olasılığı p; beklenen sahte GO sayısı k × p ve en az bir sahte GO olasılığı 1 − (1 − p)^k. Teste girip GO almayan her 10 girişimde konsey toplanır (Metodoloji §4.3).
  - Birden çok karar ölçütü varsa, ayrışırlarsa ne yapılacağı önceden yazılır. Ayrışma aynı türden ölçütler arasında kurulur (iki anlamlılık testi ya da iki eşik). Ölçütlerden biri yalnızca işaretse, anlamlı olmayan her pozitif sonuç ayrışma üretir.
- **Karar testi:** Ön elemedeki güç hangi testle hesaplandıysa karar da onunla verilir (deneme sayısıyla yükselen eşik ya da en iyi adayın permütasyonu). DSR yalnızca raporlanır, karar vermez: daha sert olduğu için güç hesabının gördüğü bir etkiyi eler (5 adayda, 8 yılda, gerçek Sharpe 1,0 iken güç yaklaşık %69 yerine %49).
- **DSR varsayımı (rapor için):** Tek test serisi varsa denemeler arası Sharpe varyansı hesaplanamaz; kullanılacak varsayım (ör. becerisiz deneme için 1/(T−1)) burada yazılır ve onaylanır.
- **Holdout alt tabanı:** Anlamlılık değil, önceden yazılmış alt taban (ör. 2 yılda net Sharpe ≥ 0,5). Edge'i olmayan bir stratejinin ve gerçek Sharpe'ı 1,0 olan bir stratejinin bu tabanı geçme olasılığı. u > 1 ise taban değişmez, GO şartlıdır.
- **Holdout iyi çıkarsa ne olacak:**
- **Holdout kötü çıkarsa ne olacak:**
- **Holdout'ta karşılaştırma bazı beklentiden saparsa ne olacak:** Ör. negatif kontrol sıfırdan belirgin ayrılırsa.
- **Canlı, bırakma ve büyütme:** GO küçük hesapta canlıdır; ileri test canlı izlemenin kendisidir. Bırakma kuralı (net Sharpe 1,0'dan anlamlı biçimde kötü olmak; "henüz anlamlı değil" sebep değildir; kontrol anları ve bütün anlar için toplam yanlış bırakma olasılığı), büyütme kuralı (hangi kanıtla, hangi adımlarla) ve başlangıç büyüklüğü. İlk kayma kontrolü: kaç işlemde, dolum hangi kotasyonla karşılaştırılarak; ortalama kayma 0,5 kaymasını aşarsa durulur (kâra ve zarara bakılmaz). Prop düşüş limiti hesap riskidir, bırakma kuralı değildir. Holdout temiz değilse (u > 1) GO şartlıdır: büyütme yalnızca girişim açıldıktan sonra oluşan veriye bakar.
- **Bırakma koşulu:** No-Go hangi durumda "etki yok", hangi durumda "güç yetmedi" diye yazılır? "Güç yetmedi"de %80 güçle dışlanan büyüklük birimiyle (net ya da brüt, hangi maliyetle) ve etki biçimiyle yazılır.

### 8. Onay

- **Tarih:**
- **Kullanıcı onayı:**

## Kayıtlar

### 2026-12-29 · Kaynak taraması ve okuma (kural sabitlendikten sonra; kuralı değiştirmedi)

- **Tarama:** `Kaynaklar/TARAMA_GUNLUGU.md` T015. Claude 29, Neon 150 aday, 24'ü ortak. Teoriyi aynen sınayan hakemli çalışma bulunamadı. Aşağıdaki dördü tam metinden okundu (sayfa = PDF sayfası, çalışma kâğıdı ya da kabul edilmiş sürüm).
- **van Kervel ve Menkveld (2019, JF; TI 2017-092/IV sürümü).** İsveç endeks hisseleri, 2011-01 → 2013-03, dört büyük yatırımcı, 5.136 büyük emir. Emir başına ortalama 156 parça ve dört saatten biraz uzun süre (s. 6). En bilgili üçte birlik grupta bilginin yarısı fiyata yaklaşık üç saatte giriyor (s. 35-36); bu grubun ortalama kalıcı etkisi yaklaşık 16 baz puan (s. 35). Hızlı oyuncular yedi saatten sonra emirle aynı yöne geçiyor, kurumlar da katılımını yaklaşık %50 kısıyor (s. 7-8). Sınır: tek hisse, piyasa hareketi çıkarılmış getiri; emrin varlığı biliniyor, biz bilmiyoruz.
- **Chordia, Roll ve Subrahmanyam (2005, JFE; Haziran 2004 sürümü).** NYSE'nin en büyük 150 hissesi, 1996, 1999, 2002. Emir dengesizliği saatlerce, hatta günlerce sürüyor (s. 13, 16), ama gelecek getiriyi en çok 30 dakika (1996), 10 dakika (1999), 5 dakika (2002) öngörüyor (s. 15). Teorinin "kalan parçalar fiyatı iter" halkasına en güçlü karşı kanıt. Sınır: tek hisse ve koşulsuz; büyük geceden sonrası ayrı sınanmamış.
- **Farmer ve diğ. (2013, QF; arXiv 1102.5457).** Kuram. Fiyatın öngörülemezliğini kanıtlamıyor, **varsayıyor** ("We assume that transaction prices are a martingale", s. 11). Neon'un özeti bunu kanıt gibi yazmıştı; düzeltildi, karşı kanıt sayılmaz.
- **Lou, Polk ve Skouras (2019, JFE; kabul edilmiş sürüm).** Küçük işlemler açılışta, büyük işlemler kapanışa yakın yoğunlaşıyor; ama bu ölçüm 1993-2000 hisse verisi, sonrasında emir bölme bağı bozuyor (s. 24). Kurumsal sahiplik gece değil gündüz getirisiyle birlikte artıyor; görüşülen portföy yöneticilerine göre tipik yönetici açılışta işlem yapmıyor (s. 25). "Büyükler kararını 09:30-10:00'da verir" halkasını zayıflatıyor, "büyükler gün içinde fiyatı iter" halkasıyla uyumlu.
- **Gece hacmi (E01 notu, Boyarchenko ve diğ. 2023, s. 2):** S&P 500 vadelisinde 18:00-02:00 hacmi ABD seansının 50-100'de biri (2009-2020).
- **Halka etiketleri (güncel):** Asya'da ince hacim [M] (ES için; NQ'da ön elemede ölçülecek). Emirler saatlere yayılır [M] (hisse). Kalan parçalar fiyatı öngörülebilir biçimde iter: **[M] aleyhte** (Chordia), bilgili emirlerde kısmen lehte (van Kervel). Karar ilk yarım saatte görünür [Ç], elimizdeki kanıt aleyhte. Dışarıda tutunma bu kararı gösterir [Ç].
- **Kilitli dönemle ilgili görülenler:** Kırılım çalışmalarının metinleri açılmadı, ama bazı başlıklar sonucunu söylüyor (Fetna 2026: vadelilerde açılış aralığı kırılımı maliyeti karşılamıyor). Neon'un özetinde Sodikov ve diğ. (2026) çalışmasından NQ 2009-2025 gece boşluğunun orta noktasına 11:00'e kadar dönme oranı görüldü; işlem kuralımızı sınamıyor. İkisi de kural commit'lendikten (5498941) sonra görüldü.

### 2026-12-29 · Grant ve Chen: yalnızca özet

- Tam metne ne Claude ne Neon ulaşabildi (`Kaynaklar/TARAMA_GUNLUGU.md` T016). İkisi de **yalnızca özet**: ipucu, [M] kanıtı ya da üst sınır değil.
- **Grant, Wolf ve Yu (2005, JBF):** ABD endeks vadelisi, 1987-11 → 2002-09. Büyük açılış hareketinden sonra gün içi anlamlı **geri dönüş**, yukarı açılışlarda daha belirgin; alış-satış farkından sonra anlamlılık keskin azalıyor. Ret bacağıyla uyumlu, kabul bacağının aleyhine.
- **Chen (2012, IREF):** Tayvan endeks vadelisi, 2001-2006. Açılışın ilk 10 dakikasının yönü kapanışa kadar **sürüyor**, maliyetten sonra da kârlı deniyor. Açılış penceresinin yön taşıdığı fikriyle uyumlu.
- Makale rakamı üst sınır olarak kullanılamıyor: ön eleme "makale yoksa" yoluyla yapılacak (gereken brüt hareket hesaplanır).
- Örneklem içi dilim 'oos_2019_oncesi' kilitlendi (2026-12-29T08:24:06Z): 2010-06-06T00:00:00Z → 2019-01-01T00:00:00Z.

### 2026-12-29 · Veri ve ön eleme (D001, D002; sinyale göre getiri hesaplanmadı)

- **Dönemler kilitlendi:** 2019 öncesi kilitli dilim (`oos_2019_oncesi`), 2026-01-01 → 2026-10-17 holdout. u = 1.
- **Veri işleme seçimleri:** Vade, önceki seansların hacmiyle seçilir (`roll.hacim_kurali`, seans başı 18:00 NY). Bir günün bütün fiyatları, önceki günün 16:01'i dahil, o günün vadesinden okunur; roll farkı getiriye girmez. Eksik dakikada son kapanış taşınır. Gece hareketi log getiridir. İlk 20 gün eşik oluşana kadar dışarıda.
- **Gün durumu:** Veriden çıkarıldı; 2020-2025'te NYSE resmî listesiyle 1.566 günün hepsinde aynı. 2019'un resmî listesi çekirdekte yok (ICE sitesi otomatik erişime kapalı); ana testten önce resmî kaynaktan tamamlanacak.
- **Gün sayıları (1.724 gün, 6,87 yıl):** büyük gece 215 kabul, 53 ret (yılda 3-15), 587 işlemsiz. Sakin gece 145 kabul, 109 ret. Büyük gecede 15 dakikayı dışarıda geçirip 10:00'da içeri dönen 42 gün.
- **Ret günleri:** 10:00'a kadar gece hareketinin geri verilen payı medyan %57; %19'unda tamamı geri verilmiş.
- **Gece hacmi (NQ, ABD seansına oran, medyan):** Asya %9, Avrupa %17; saat başına ABD, Asya'nın 15 katı.
- **Gereken hareket:** yılda 39 işlem, büyük gecelerde 10:01-15:30 σ 103 bp. Net Sharpe 1,0 için işlem başına net 16,5 bp (0,16 σ), 0,5 için 8,2 bp. Makale rakamı yok; teste girme kararı birlikte.
- **Maliyet (geçici):** 1 tick 2019'da 0,32 bp, 2025'te 0,11 bp. Gidiş dönüş 5-10 tick bile çoğu yıl 1-2 bp eder, gereken hareketin yanında küçük. Resmî ücret tarifesi ve spread ölçümü eksik: araç `tbbo_2018_2026_zip` içindeki günlük parquet dosyalarını kopyalayamıyor.
- **Güç:** gerçek net Sharpe 1,0'ı görme olasılığı 1 adayda 0,84, 2 adayda 0,75, 4 adayda 0,65 (Bonferroni; benzer versiyonlarda daha yüksek). %80 güçle görülebilen en küçük net Sharpe 0,95. Durma çizgisinin (0,50) üstünde.
- **Etki biçimi varsayımı:** 10:01-15:30 arasına yayılmış, işlemler arasında bağımsız.
- **Alt sınavların gücü:** ret ile kabul farkı ancak yaklaşık 39 bp ise %80 güçle görülür; büyük ile sakin gece farkı 22 bp ise. İkisi de tek başına hüküm veremez.
- **Kapasite ([Y01], Y = 1):** 2025'te 10:01-10:05 medyan hacim 8.557 kontrat (3,9 milyar $). Sharpe 1,0 düzeyindeki bir etkiden yılda en çok yaklaşık 7 milyon $, 0,5 düzeyinde 0,9 milyon $ çıkar. Bizim büyüklüğümüze yeter. Büyük fon için küçük, küçük nicel fonlar için ilgi çekici: "neden bitirmediler" sorusu açık kalıyor.
- **Kontrol:** Günlük tablo 150 rastgele günde düz dilimlemeyle yeniden hesaplandı, fark 0 (`kod/on_eleme_kontrol.py`).

### 2026-12-29 · Spread ve maliyet (D003; getiri hesaplanmadı)

- **Veri:** `nq_tbbo_2018_2026` (araç düzeltmesi 950931a). 1.724 günün hepsi var, bozuk kotasyon yok. Dakikanın son işlemi 1 dakikalık kapanışla %99,4 eşit; 1 bp'den uzak 14 dakika. 25 roll gününde TBBO'nun vadesi bizimkinden farklı, spread ölçümüne girmedi.
- **NYSE takvimi:** Yönetim 2010-06 → 2019 ve 2026'yı ekledi (8a4f658). 2019 listesi veriden çıkan gün durumlarıyla aynı; yukarıdaki eksik kapandı.
- **Spread (NQ, ilk 10 saniyenin gün medyanı, yıl ortalaması; tick):** 10:01 girişte 2019'da 1,0, 2025'te 2,7; 15:30 çıkışta 1,0 ve 2,0. Saat tam 10:00'da 2025 ortalaması 5,8 tick: 10:01 girişi maliyeti düşürüyor.
- **Ücret:** MNQ borsa ücreti tek yön 0,35 $ (IBKR'nin CME tablosu; CME'nin kendi belgesi otomatik erişime kapalı). Her şey dahil gerçekçi kötü uç tek yön 0,95 $ (NinjaTrader ücretsiz plan 0,94 $), gidiş dönüş 1,90 $ = 3,8 tick.
- **Ölçülebilen maliyet, gidiş dönüş:** her işlemin kendi gününde ölçülen %90'lık spread'in girişte ve çıkışta yarısı + 3,8 tick. Ortalama 2019'da 5,1 tick (1,6 bp), 2025'te 7,0 tick (0,8 bp). Gereken net 16,5 bp'nin %5-10'u; gereken brüt yaklaşık 17,5 bp.
- **Vekil:** MNQ'nun kendi kotasyonu elimizde yok, NQ'nunki kullanıldı. MNQ daha genişse maliyet biraz artar; canlıda ölçülür.
- **Eksik:** 2010-2015 için TBBO yok. O dönemin spread varsayımı eşiklerle birlikte, OOS açılmadan yazılacak.

## Konsey

### K001 · Tur 1 · 2026-12-29T10:28:38Z

- **Asıl kayıt:** `KONSEY.jsonl` no 1 (istek) ve 2 (sonuç); bu blok türetilmiş görünümdür
- **Sorulma:** bu kayıttaki 1. Tur 1; aynı soru (`sha256:6a81467a6a4be98f`) 1. kez
- **Kullanıcı onayı:** kanca · §5.3 (eşikler ve karşılaştırma bazı)
- **Claude'un görüşü mühürlendi:** `Claude Opus 5.6` · `sha256:21d04560ec413583fe73f7775fb05e9afc06297a89f56b4dd6e6613fd5eeb001` (Trade dışında; Neon'a gösterilmedi, izin ayarında yasak; metni Tur 2'de yazılır)
- **Neon:** Gemini `gemini-4-neon-high` (agy'nin bildirdiği model: `gemini-4-neon-high`) · agy 1.6.5 · plan modu, sandbox, izin kipi `request-review` · conversation_id `793ade3b-007a-45c4-8f0d-f03b7609c349` · 345 sn
- **Token kullanımı:** `{"input_tokens": 173166, "output_tokens": 43038, "thinking_tokens": 33034, "cache_read_tokens": 557331, "total_tokens": 216204}`
- **agy durumu:** `SUCCESS`
- **Reddedilen eylemler:** yok
- **Web (0):** yok
- **Okuduğu yollar (21):** `read_file:Metodoloji.md`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/KARAR_GUNLUGU.md`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/DENEME_DEFTERI.jsonl`, `read_file:Girisimler/ABD_Endeks/GIRISIM_LISTESI.md`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/kod/on_eleme_kontrol.py`, `read_file:cekirdek/istatistik.py`, `read_file:Kaynaklar/TARAMA_GUNLUGU.md`, `read_file:cekirdek/roll.py`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/kod/veri_kalitesi.py`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/kod/on_eleme.py`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/kod/spread.py`, `read_file:Kaynaklar/TARAMA_GUNLUGU.md`, `read_file:Girisimler/ABD_Endeks/01_GeceKabulRet/kod/gunler.py`, `read_file:cekirdek/zaman.py`, `read_file:Kaynaklar/TARAMA_GUNLUGU.md`, `read_file:Metodoloji_KararKaydi.md`, `read_file:cekirdek/takvim.py`, `read_file:Kaynaklar/ContextNotları/00_DIZIN.md`, `read_file:Kaynaklar/TARAMA_GUNLUGU.md`, `read_file:Kaynaklar/ContextNotları/Y01_Kapasite_Tahmini.md`, `read_file:cekirdek/takvimler/NYSE.csv`
- **İzin:** okuma kökü `.`; okuma yasağı: `Data's`, `.git`, `/home/kaya/.local/share/trade_konsey/muhur/abd_endeks_01_k001_claude.md`, 13 girişim `veri/` klasörü; her zaman yasak: write_file(*), command(*), mcp(*), execute_url(*); web: read_url(*) izinli, search_web kurala tabi değil; ikisi de kayıtlı

**Soru metni:**

> Girişim: `Girisimler/ABD_Endeks/01_GeceKabulRet`. Kural, kaynak okumaları ve ön eleme `KARAR_GUNLUGU.md` dosyasında, önce onu oku.
>
> **Veri:** NQ 1 dakikalık 2010-06 → 2026-10; alış satış fiyatları 2016'dan itibaren. Geliştirme 2019-2025. Kilitli OOS: 2010-06 → 2018-12 ve 2026-01 → 2026-10.
>
> **Ön eleme:** Büyük gecelerde 215 kabul, 53 ret; sakin gecelerde 145 ve 109. Yılda 39 işlem. Net Sharpe 1,0 için işlem başına net 16,5 baz puan gerekiyor, maliyet yaklaşık 1 baz puan. Tek denemede güç %84. Sinyalden sonraki getiriye henüz bakılmadı.
>
> **Sorular:**
> 1. Teorinin en zayıf halkası hangisi, neden?
> 2. Kuralda teoriyi yanlış ölçen ya da ileriye bakan bir tanım var mı?
> 3. Karşılaştırmalar (sakin gece, ret ile kabul, gece büyüklüğü, uzaklık, 10:00'da içeri dönenler) bu teoriyi sıradan açılış kırılımından ayırabiliyor mu? Eksik ya da fazla olan ne?
> 4. Bu ön elemeyle teste girilmeli mi?
> 5. Karar ölçütleri ne olmalı: geliştirme eşiği, iki OOS döneminin tabanı, ikisi ters sonuç verirse hüküm, 2010-2015 için maliyet varsayımı?
>
> Kural sabittir. Değişiklik önerebilirsin, ama her değişiklik yeni deneme sayılır. Kilitli dönemlerde benzer bir kuralı sınayan çalışmaların sonucunu arama ve yazma.

**Neon'un görüşü (Tur 1, Claude'un görüşünü görmeden; ham):**

> **Özet görüş:** Ön elemenin nicel kapıları (güç %84, maliyet ~1 bp) temiz olduğu ve evrenin ilk girişimi olduğu için **tek ana denemeyle teste girilmeli**, ancak teori temeli ve kural-teori uyumu zayıf olduğundan önsel beklenti düşük tutulup sonuç kötü gelirse kural kurcalanmadan kapatılmalıdır. Ana karar eşiği geliştirme döneminde tek yönlü `α = 0,05` (net Sharpe ≥ 0,63; etkin n ile) olmalı; iki OOS dönemi sırayla açılmalı (önce 8,5 yıllık `2010–2018` ≥ 0,50 tabanıyla, geçerse 0,79 yıllık `2026` ≥ 0,0 tabanı ve −0,50 çöküş sınırıyla) ve `2010–2018` başarısızsa `2026` sonucu ne olursa olsun hüküm No-Go olmalıdır.
>
> ---
>
> ### 1. Teorinin en zayıf halkası hangisi, neden?
>
> **En zayıf halka: "Bölünmüş büyük emirlerin kalan parçaları 10:01–15:30 arasında fiyatı öngörülebilir biçimde aynı yönde iter; piyasa bunu 10:00'da baştan fiyatlamaz"** (`KARAR_GUNLUGU.md` satır 38) — ve bunun ayrılmaz parçası olan **"kim ödüyor, neden hâlâ arbitrajla bitmedi?"** sorusunun cevapsız kalması.
>
> - **Kanıt:**
>   - **Doğrudan aleyhte ampirik kanıt:** Chordia, Roll ve Subrahmanyam (2005, JFE, s. 15; `KARAR_GUNLUGU.md` satır 110) 1996–2002 NYSE hisselerinde bile emir dengesizliğinin saatlerce sürmesine karşın gelecek getiriyi öngörme süresinin 2002'de **5 dakikaya** indiğini gösteriyor. Elektronik NQ vadelisinde (2025'te 10:01–10:05 arası 5 dakikada 3,9 milyar $ hacim; `KARAR_GUNLUGU.md` satır 132) herkesin ekranında açıkça görülen 09:30–10:00 kırılımının ardından 5,5 saat boyunca öngörülebilir sürüklenme kalması çok ağır bir iddiadır.
>   - **Karekök etki ve emir bölme paradoksu:** Literatür (Bouchaud, Farmer & Lillo 2009; Sato, Fujiwara & Kanazawa 2025; `TARAMA_GUNLUGU.md` T015) emir akışının uzun hafızalı olmasına karşın piyasa yapıcıların asimetrik fiyatlamasıyla fiyat yolunun neredeyse difüzif kaldığını gösteriyor. Lehine okunan van Kervel & Menkveld (2019, s. 35–36; `KARAR_GUNLUGU.md` satır 109) ise yalnızca en bilgili üçte birlik grupta, tek hissede ve **emrin varlığının dışarıdan bilindiği** durumda ~16 bp kalıcı etki buluyor.
>   - **Aktör boşluğu ve hayatta kalma sebebi yokluğu:** `KARAR_GUNLUGU.md` satır 28'de "Kimler olduğu taramada adlandırılacak" denmiş, fakat tarama sonrası da zorunlu bir aktör adlandırılamamış (`Metodoloji.md` §4.2: *"Kurumsallar bir aktör değildir"*). Pedersen'in üç koruma kalkanından (`Metodoloji.md` §3.1) hiçbiri bu kuralı korumuyor: küçük kapasite yok (Sharpe 1,0'da yıllık ~7 milyon $, küçük nicel fonlar ve hızlı masalar için cazip; `KARAR_GUNLUGU.md` satır 132), rahatsızlık yok (tek likit vadeli, gün içi, standart 1 dk OHLCV), yüksek kapasiteli risk primi yok (5,5 saatlik gün içi pencere).
> - **İkincil ama kuralı doğrudan zedeleyen iki zayıflık:**
>   1. **Açılış aktörü ve pencere uyumsuzluğu:** Lou, Polk ve Skouras (2019, s. 25; `KARAR_GUNLUGU.md` satır 112) tipik kurumsal yöneticilerin açılışta işlem yapmaktan kaçındığını gösteriyor. Gün içi momentum literatürünün (Gao vd. 2018; Baltussen vd. 2021; `TARAMA_GUNLUGU.md` T015) kanıtladığı zorunlu akış (negatif gamma + kaldıraçlı ETF dengelemesi) ise bu kuralın **bilerek dışarıda bıraktığı 15:30–16:00** kapanış penceresinde yoğunlaşıyor.
>   2. **Tek kuralda iki farklı mekanizma:** "Kabul" bilgiye katılım/momentum, "Ret" ise ince hacimde sapmış gece fiyatının dünkü kapanışa düzeltilmesidir. Düzeltme hedefe ulaşınca bitmesi gereken bir yakınsama mekanizmasıdır; 15:30'a kadar aynı yönde itiş üretmesi için ayrı bir gerekçe gerekir.
>
> ---
>
> ### 2. Kuralda teoriyi yanlış ölçen ya da ileriye bakan bir tanım var mı?
>
> #### A. İleriye bakma (lookahead) denetimi
> - **Kural metninin kendisinde (`KARAR_GUNLUGU.md` satır 15–24) ileriye bakma yok:** Gece eşiği önceki 20 geceyle (`shift(1)`), sınırlar `08:00 Londra–09:30 NY` ile, karar `09:30–09:59` kapanışlarıyla (`p1000` = `10:00:00`), giriş `10:01:00` açılışıyla (1 dakikalık temiz tampon) ve kontrat seçimi önceki seans hacmiyle (`roll.py` satır 165–173) kurulmuş.
> - **Ancak mevcut kodda düzeltilmesi gereken gerçek bir ileriye bakma ve iki uç-durum kusuru var:**
>   1. **Kodda ileriye bakma (`kod/gunler.py` satır 41–53, `kod/on_eleme.py` satır 18):** `gun_durumu()`, bugünün `acik / yarim / kapali` olup olmadığını **15:30–16:00 (`dk >= 930`) ve 13:00–13:15 (`dk >= 780`) bar sayılarına bakarak** belirliyor. 2019–2025'te resmî NYSE listesiyle tesadüfen 0 fark vermiş olması ileriye bakmayı kaldırmaz: 2010–2018 OOS'ta (ör. öğleden sonra borsa/Globex kesintisi) veya canlıda 10:01 sonrası bir kesinti olursa o gün sonradan silinir (`Metodoloji.md` §4.1 ihlali). **Düzeltme:** Ana testte ve OOS'ta `gun_durumu()` yerine önceden bilinen resmî `cekirdek/takvimler/NYSE.csv` (2010–2026 hazır) doğrudan kullanılmalı.
>   2. **Devre kesici dakikalarının yapay "tutunma" sayılması (`kod/gunler.py` satır 82–83, `DENEME_DEFTERI.jsonl` D001):** 09:30–10:00 arası eksik dakikalar `ffill()` ile dolduruluyor. D001'deki Mart 2020'nin 4 seviye-1 devre kesici gününde piyasa 15 dakika durduğunda, işlem olmayan bu 15 dakika "dışarıda tutunma" olarak sayılabilir.
>   3. **Eksik `10:01` / `15:30` barı (`kod/on_eleme.py` satır 65–66) ve yarım gün kapanış saati (`kod/gunler.py` satır 69):** Ana testte `searchsorted` ile `10:01` veya `15:30` barı eksikse (devre kesici/kesinti) sessizce başka bir saate ya da güne atlamamak için açık kural yazılmalı. Küçük tutarsızlık: ön kayıt önceki yarım gün için "resmî kapanış" (`13:00`) derken kod `13:00` bar kapanışını (`13:01`) alıyor — `16:01` ile uyumlu ama ön kayıtta netleştirilmeli.
>
> #### B. Teoriyi yanlış ölçen tanımlar (5 somut uyumsuzluk)
> 1. **Gece hareketi (`16:01–09:30`) ile sınırların (`08:00 Londra–09:30`) pencere uyuşmazlığı — EN BÜYÜK ÖLÇÜM HATASI (kanıt: `KARAR_GUNLUGU.md` satır 16–18, 124–125):**
>    - Büyük gecelerde `p0930` yapısal olarak gece yönündeki Avrupa sınırına (`tepe` veya `dip`) çok yakındır. Bu yüzden **Kabul** tetiklemek geometrik olarak çok kolay (sınırı azıcık geçmek yetiyor), **Ret** tetiklemek ise tüm Avrupa aralığını tersine aşmayı gerektirdiği için çok zordur.
>    - **Doğrudan kanıt:** Büyük gecelerde **215 Kabul'e karşı yalnızca 53 Ret** (4,06:1 oran), sakin gecelerde **145 Kabul'e karşı 109 Ret** (1,33:1) çıkıyor (`KARAR_GUNLUGU.md` satır 124). Yani teori "Ret Kabul'den güçlü" derken (`KARAR_GUNLUGU.md` satır 33), kural fiilen **%80 Kabul stratejisi** ölçüyor!
>    - Üstelik Ret tetiklendiğinde, 10:00 itibarıyla gece hareketinin **medyanda %57'si, günlerin %19'unda ise %100+'ü zaten geri verilmiş** durumda (`KARAR_GUNLUGU.md` satır 125). Ayrıca 16:05–17:00 bilanço hareketi sonrası dar bir Avrupa bandından hafif geri çekilme, fiyat dünkü kapanışın çok üstündeyken bile "Ret" etiketi alıyor.
> 2. **08:30 makro verisi, 16:05–17:00 Big Tech bilançoları ve 10:00 makro verisinin karışması (`KARAR_GUNLUGU.md` satır 23, 139):**
>    - 08:30 CPI/NFP/PPI ve 16:05–17:00 bilanço şokları "gecenin ince hacimli hareketi" değildir; NY aktörleri o anlarda zaten piyasadadır.
>    - 10:00 ET ise büyük makro veri saatidir (2025'te 10:00:00–10:00:10 spread'inin **5,8 tick**'e fırlaması bunun kanıtı; `KARAR_GUNLUGU.md` satır 139). Karar `10:00:00` (veri öncesi), giriş `10:01:00` (veri sonrası) olduğu için, 10:00 makro günlerinde karar anındaki tablo ile dolum anındaki piyasa kopar.
> 3. **"Kayda değer gece" = 20 günlük medyan (%50) (`kod/gunler.py` satır 86–88):**
>    - Günlerin tam yarısını (855 / 1.704 gün) "büyük gece" saymak, 51. yüzdelikteki sıradan bir geceyi "NY'nin yargılamak zorunda kaldığı aşırı hareket" sınıfına sokup mekanizmayı seyreltir.
> 4. **"Belirgin dışına çıkarıp orada tutarsa" vs. 0 tampon ve parçalı 15 dakika (`KARAR_GUNLUGU.md` satır 13 vs. 19; `kod/gunler.py` satır 84–91):**
>    - Sınırı 1 tick (2025'te 0,11 bp) geçen ve ardışık olmayan 15 dakika ile sert, tutunmuş kırılım aynı kefeye konuyor.
> 5. **Küçük kod kenar durumu (`kod/gunler.py` satır 93):** `gece == 0` olursa `np.sign(0) == 0 != ±1` olduğundan sakin gecede yanlışlıkla `"ret"` etiketlenir (büyük gecede olmaz).
>
> *(Not: Kural sabittir; bu maddeleri kuralı sessizce değiştirmek için değil, eğer kullanıcı "bu kural benim fikrimi ölçmüyor" derse henüz sonuç verisine hiç bakılmamışken bilinçli karar verebilmesi — ya da kural sabit kalacaksa test çıktısının doğru yorumlanması — için ayırdım.)*
>
> ---
>
> ### 3. Karşılaştırmalar bu teoriyi sıradan açılış kırılımından ayırabiliyor mu? Eksik ya da fazla olan ne?
>
> **Kısa cevap: Hayır, mevcut haliyle sıradan açılış kırılımından (ORB / ilk yarım saat momentumu) ve endeks drift'inden ayırmaya yetmiyor.**
>
> Mevcut beş karşılaştırmanın değerlendirmesi:
> - **Sakin gece vs. büyük gece:** Teorinin "büyük gece şartı"nı test eder, **ama iki kusuru var**: (1) Güç zayıf (fark ≥ 22 bp olmalı; `KARAR_GUNLUGU.md` satır 131); (2) **Bileşim yanlılığı** var — büyük geceler %80 Kabul / %20 Ret, sakin geceler %57 Kabul / %43 Ret! Doğrudan toplu kıyas elma-armut kıyaslaması olur; mutlaka **Kabul-vs-Kabul** ve **Ret-vs-Ret** ayrı (ve kendi oynaklıklarına bölünmüş) kıyaslanmalı.
> - **Ret vs. Kabul:** **Gücü neredeyse kör** (53 Ret günüyle fark ancak 39 bp ise %80 güçle görülür; `KARAR_GUNLUGU.md` satır 131). Üstelik Ret geometrik olarak tüm Avrupa aralığını tersine kırmayı gerektirdiği için, Ret günleri zaten çok daha sert 09:30–10:00 momentumuna sahiptir; Ret > Kabul çıksa bile bu "geceyi reddetme"den değil sıradan güçlü açılış momentumundan gelebilir.
> - **Gece büyüklüğü doz-tepkisi:** Faydalı bir **teşhis** (özellikle oynaklığa bölünerek ve Kabul/Ret ayrı bakılarak — çünkü Sodikov vd. 2026 bulgusuna göre aşırı büyük boşluklarda geri dönüş kırılabilir; `TARAMA_GUNLUGU.md` T015). Ancak 268 işlem bölündüğünde istatistiksel gücü düşüktür, karar ölçütü olamaz.
> - **Uzaklık doz-tepkisi (2 ölçü × Kabul/Ret):** **FAZLA ve sıradan kırılımdan AYIRMIYOR.** Sıradan bir 09:30–10:00 ORB de "10:00'da daha uzağa giden kırılım daha güçlüdür" öngörür. 53 Ret gününü bir de iki ayrı uzaklık ölçüsüyle dilimlere bölmek saf gürültü üretir. Yapılacaksa tek ölçüyle (`10:00` uzaklığı / tipik 30 dk hareketi) ve yalnızca teşhis olarak tutulmalı.
> - **10:00'da içeri dönenler (42 gün):** **FAZLA / çok düşük güç.** 42 günde `σ = 103 bp` ile standart hata ~16 bp; üstelik başarısız kırılımın (fakeout) kötü çıkması sıradan ORB ile tamamen aynı öngörüdür. En fazla tek satırlık yan not olmalı.
>
> **Eksik olan kritik karşılaştırmalar (mutlaka eklenmeli):**
> 1. **Sıradan açılış yönü / kırılımı bazı (gece aralığı olmadan):** Aynı 268 büyük gece gününde (ve tüm günlerde) gece aralığına hiç bakmadan yalnızca `sign(p1000 - p0930)` (ilk 30 dk yönü) ile 10:01–15:30'a girmek. Eğer saf ilk 30 dk yönü bizim kuralımız kadar (veya daha iyi) sonuç veriyorsa, "Avrupa gece aralığı + 15 dk tutunma" hikayesi gereksizdir; elimizdeki şey sıradan açılış momentumudur.
> 2. **NQ boğa piyasası drift'i ve uzun/kısa ayrımı:** 2019–2025 NQ'da çok güçlü yukarı trend dönemiydi. Kuralın alış/satış (long/short) dağılımı dengesizse (özellikle 215 Kabul'de), pozitif getiri piyasada uzun durma drift'inden gelebilir. **Alış ve satış ayrı getirileri** ile **dairesel kaydırmalı permütasyon** (`cekirdek/istatistik.py` satır 147–174: sabit yön drift'ini null'da tutar) raporlanmalı.
> 3. **08:30 makro günleri hariç/dahil teşhisi (kural seçimi değil, mekanizma kontrolü):** Getiri gerçekten ince gece hareketinden mi geliyor, yoksa 08:30 veri günlerinden mi?
>
> ---
>
> ### 4. Bu ön elemeyle teste girilmeli mi?
>
> **Evet, tek ana deneme olarak teste girilmeli — fakat iki net şerhle:**
>
> - **Neden evet:**
>   1. Nicel ön eleme kapılarının tamamını geçiyor: tek adayda gerçek net Sharpe 1,0'ı görme gücü **%84** (`Metodoloji.md` §4.3'teki %50 durağının çok üstünde, MDE = 0,95), ölçülebilen gidiş-dönüş maliyet **0,8–1,6 bp** (gereken 16,5 bp'nin %5–10'u; `KARAR_GUNLUGU.md` satır 129, 141) ve 2019–2025 1m + TBBO verisi temiz.
>   2. Kullanıcının kendi gözlemine dayanan, evrenin **1. girişimi** (`u = 1`). Tek bir denemeyi geliştirme verisinde koşmanın maliyeti düşüktür: başarısız olursa OOS'a hiç dokunulmadan kapatılır ve farklı mekanizmalı gelecek girişimlere deneme aktarılmaz (`Metodoloji.md` §4.4).
> - **İki şerh:**
>   1. **Düşük önsel beklenti ve kurcalamama disiplini:** Literatürdeki karşı kanıtlar ve aktör eksikliği yüzünden başarı olasılığı bence düşüktür. Geliştirme sonucu zayıf çıkarsa "stop ekleyelim / eşiği %75 yapalım / sadece Ret'i deneyelim" sarmalına girilmemeli; her değişiklik yeni denemedir ve gücü hızla düşürür (4 adayda %65; `KARAR_GUNLUGU.md` satır 129).
>   2. **Alternatif seçenek (kullanıcı takdirine):** Eğer kullanıcı 2. sorudaki ölçüm uyumsuzluğunu (özellikle %80 Kabul / %20 Ret dengesizliğini ve 16:01–09:30 ile Londra aralığı farkını) *"bu kural benim aklımdaki teoriyi bozuyor"* diye değerlendiriyorsa, **getiriye henüz hiç bakılmamışken** kuralı test öncesi netleştirmek tek temiz penceredir. Mevcut sorudaki "kural sabittir" çerçevesinde ise mevcut kuralla tek deneme yapılmasını öneriyorum.
>
> ---
>
> ### 5. Karar ölçütleri ne olmalı?
>
> *(Aşağıdaki olasılıklar normal yaklaşımla hesaplanmıştır; `T_IS = 6,87` yıl [√T = 2,621], `T_OOS1 ≈ 8,5` yıl [`2010-06 → 2018-12`, 20 günlük ısınma sonrası; √T = 2,915], `T_OOS2 ≈ 0,79` yıl [`2026-01 → 2026-10-16`, `esik` için Aralık 2025'in son 20 gecesi kullanılarak ısınma kaybı olmadan; √T = 0,889]. Ana test kodu kalın kuyruk ve otokorelasyon için `istatistik.psr` ve `etkin_n` kullanacak, ayrıca sentetik veride `kalibre` ile doğrulanacaktır.)*
>
> #### A. Geliştirme dönemi (2019–2025, 6,87 yıl) eşiği
> - **Getiri birimi:** Yüzde/log getiri (2019–2025'te NQ ~3 kat arttığı için sabit puan/tick kullanılmamalı; maliyet her işlemin kendi günündeki fiyatıyla bp'ye çevrilmeli).
> - **Ana karar eşiği:** Ön elemedeki güç hesabıyla aynı test — **ölçülebilen maliyet sonrası yıllık net Sharpe** üzerinden tek yönlü anlamlılık testi (`α = 0,05 / n_aday`, etkin n ile `PSR(0) ≥ 1 − α/n_aday`):
>   - **1 deneme (`n_aday = 1`):** `z ≥ 1,645` → **yıllık net Sharpe ≥ 0,63** (`P(geçer | SR=0) = %5,0`; `P(geçer | SR=1,0) = %84`).
>   - *(Yeni varyant eklenirse referans bütçe en çok 3 deneme: 2 adayda `z ≥ 1,96` → net Sharpe ≥ 0,75; 3 adayda `z ≥ 2,13` → ≥ 0,81; 4 adayda `z ≥ 2,24` → ≥ 0,86.)*
> - **Sağlamlık ve drift barajı (OOS'a geçiş ön koşulu):**
>   - En iyi 5 işlem çıkarılmış ortalama getiri **> 0** (`Metodoloji.md` §4.5).
>   - Dairesel kaydırmalı permütasyonda (`istatistik.permutasyon_testi`) gözlenen getiri boş dağılım ortalamasının üstünde (tek yönlü `p ≤ 0,10` veya drift-temizlenmiş net Sharpe > 0) — yani kâr salt 2019–2025 NQ boğa drift'inden gelmiyor olmalı. *(Ayrışma kuralı: IS `PSR(0) ≥ 0,95` geçer ama permütasyon/uç-işlem kontrolünden kalırsa OOS'a geçilmez, neden incelenip konseye getirilir.)*
>   - DSR yalnızca rapora yazılır (`sr_varyans = 1/(T−1)` varsayımıyla, tek deneme varsa), karar vermez (`KARAR_GUNLUGU.md` satır 96–97).
>
> #### B. İki OOS döneminin açılış sırası ve tabanları
> İki OOS dönemi istatistiksel olarak eşdeğer değildir: `2010–2018` (~8,5 yıl, ~330 işlem [varsayım: yılda ~39 işlem]) geliştirme döneminden bile **uzun** güçlü bir doğrulama dilimidir; `2026` (~0,79 yıl, ~31 işlem [varsayım]) ise yıllık Sharpe standart hatası **1,13** olan çok kısa bir güncellik penceresidir.
>
> - **Açılış sırası:** Önce yalnızca **OOS-1 (`2010–2018`)** açılmalı. OOS-1 tabanı geçemezse **OOS-2 (`2026`) hiç açılmadan** girişim kapatılmalıdır (2026 verisi evrenin gelecek girişimleri için temiz `u = 0` kalır).
> - **OOS-1 (`2010-06 → 2018-12`, ~8,5 yıl) tabanı:** **Net Sharpe ≥ 0,50**
>   - Edge = 0 geçme olasılığı: **%7,2** (`1 − Φ(0,50 × 2,915)`)
>   - Gerçek Sharpe 1,0 geçme olasılığı: **%92,8**
>   - Gerçek Sharpe 0,75 geçme olasılığı: **%76,7**
>   - *(0,50 hem `Metodoloji.md` §4.3'teki "altı çalıştırmaya değmez" çizgisiyle uyumlu hem de 8,5 yılda sahte pozitifleri %93 eliyor.)*
> - **OOS-2 (`2026-01 → 2026-10-16`, ~0,79 yıl) tabanı:** **Net Sharpe ≥ 0,0** (çöküş sınırı: **−0,50**)
>   - *Neden 0,50 değil?* 0,79 yılda 0,50 tabanı, **gerçek Sharpe'ı 1,0 olan bir stratejiyi %32,8 olasılıkla öldürür** (`Φ(0,50 × 0,889) = 0,672`), edge'siz stratejiyi ise yine %32,8 geçirir — kötü bir takas.
>   - **≥ 0,0 tabanında:** Edge = 0 geçme **%50,0**; gerçek Sharpe 1,0 geçme **%81,3** (`Φ(0,889)`).
>   - **−0,50 çöküş sınırında:** Gerçek Sharpe 1,0'ın −0,50'nin altına düşme olasılığı yalnızca **%9,1** (`1 − Φ(1,50 × 0,889)`).
> - **Birleşik olasılıklar (bağımsız dönemler, 1 aday):**
>   - Üç süzgeci (`IS ≥ 0,63`, `OOS-1 ≥ 0,50`, `OOS-2 ≥ 0,0`) şansla geçme olasılığı: `0,05 × 0,072 × 0,50 =` **%0,18** (binde 1,8).
>   - Gerçek Sharpe 1,0'ın üçünü birden geçme olasılığı: `0,84 × 0,928 × 0,813 =` **%63,1** *(OOS-2 için −0,50 sınırı kullanılırsa şans geçişi %0,24, gerçek 1,0 geçişi %70,5)*.
>
> #### C. İki OOS ters sonuç verirse hüküm
> 1. **OOS-1 geçti (`≥ 0,50`) ve OOS-2 geçti (`≥ 0,0`):** Bağımsız denetçi ham veriden yeniden hesapladıktan sonra **GO** (küçük/ucuz prop hesabında canlı, önceden yazılmış ilk kayma kontrolü — öneri: ilk 15–20 işlemde ortalama kayma `0,5 kaymasını` aşarsa durdurma — ve bırakma/büyütme kurallarıyla).
> 2. **OOS-1 geçti (`≥ 0,50`), OOS-2 başarısız (`< 0,0`):**
>    - **`−0,50 ≤ SR_2026 < 0,0`:** 15+ yıllık güçlü kanıtı 31 işlemlik gürültüyle öldürmemek için **Şartlı GO** (en küçük kontratla canlı izleme; maliyet/dolum incelemesi yapılır ve büyütme yalnızca girişim sonrası canlı veriye bağlanır).
>    - **`SR_2026 < −0,50`:** **No-Go / Bekletme** (yakın dönem aşınma veya rejim kırılması şüphesi; gerçek 1,0'da bu olasılık %9,1).
> 3. **OOS-1 başarısız (`< 0,50`), OOS-2 geçti (`≥ 0,0`):** **Kesin No-Go.** *(Zaten sıralı açılışla OOS-2'ye hiç bakılmamış olur; ikisi birlikte açılsa bile 8,5 yıllık temiz OOS'un reddettiği bir mekanizmayı 31 işlemlik 2026 kurtaramaz — bu tam olarak 2023–2025 gözlem yanlılığı / aşırı uyum imzasıdır.)*
> 4. **İkisi de başarısız:** **Kesin No-Go ("etki yok")** — toplam ~15,4 yılda %80 güçle dışlanan büyüklük `mde_sr(15,4) ≈ 0,63` net Sharpe olduğundan 1,0 kesinlikle dışlanır.
> - **Karşılaştırma bazı OOS'ta saparsa:** OOS-1'de sakin gece ≥ büyük gece (Kabul/Ret eşleştirilmiş ve oynaklığa bölünmüş) veya saf `09:30–10:00` yönü bizim kuralımızı belirgin biçimde geçerse, kural tabanı geçse dahi **GO öncesi konsey toplanır** (çünkü kâr gece kabul/ret teorisinden değil başka bir mekanizmadan geliyordur; mekanizmasız strateji daha sıkı izleme/bırakma ister — `Metodoloji.md` §3.4).
>
> #### D. 2010–2015 için maliyet varsayımı (TBBO yok)
> - **Kanıt ve ölçek tuzağı:**
>   - `KARAR_GUNLUGU.md` satır 139–141'e göre 2019'da NQ `10:01` medyan spread'i 1,0 tick, `%90'lık spread` katkısı gidiş-dönüş **1,3 tick** (`5,1 − 3,8`), 1 tick = `0,32 bp`. 2025'te fiyat ~3 katına çıkınca spread tick cinsinden 2,7'ye çıkmış ama bp cinsinden neredeyse sabit kalmış (`~0,30 bp`).
>   - **Önemli tuzak:** CME **MNQ kontratını Mayıs 2019'da çıkardı.** 2010–2015'te NQ ~1.800–4.700 seviyesindeydi (1 tick = **0,56–1,39 bp**; 2010'da 1 standart NQ kontratının nominal büyüklüğü ~40.000 $, bugünkü 1 MNQ'nun ~44.000 $'ıyla neredeyse aynı!). Eğer 2010'a sabit **3,8 tick** MNQ ücreti uygulanırsa, o gün var olmayan ~4.000 $'lık sanal bir kontrata 1,90 $ komisyon bindirilmiş olur (2010'da sırf komisyon **~4,75 bp**, toplam maliyet **~7+ bp**'ye şişer!).
> - **Önerilen varsayım (2010–2015):**
>   - **Spread (gidiş-dönüş):** **2,0 tick** (her bacakta %90'lık spread = 2,0 tick; 2019'daki 1,3 tick'in ~%50 üstünde ihtiyatlı kötü uç, her işlemin kendi günündeki fiyatıyla bp'ye çevrilir — 2010'da ~2,5 bp, 2015'te ~1,1 bp).
>   - **Ücret (gidiş-dönüş):** **1,0 tick** (standart NQ'nun gerçekçi kötü uç her şey dahil ücreti ~5,0 $ = 1,0 tick; 2010'da ~1,25 bp, 2015'te ~0,56 bp).
>   - **Toplam (2010–2015):** Gidiş-dönüş **3,0 tick** (~3,75 bp [2010] → ~1,65 bp [2015]; 2019'un 1,6 bp'sinden yine daha muhafazakâr, ama yapay mikro-ücret çarpıtması yok).
>   - **2016–2018:** Eldeki gerçek TBBO verisinden aynı `%90'lık spread` formülü ölçülür; ücret için tutarlılık adına ya gerçek NQ ücreti (**1,0 tick**, çünkü MNQ Mayıs 2019 öncesi yoktu) ya da 2019–2025 ile birebir kıyas için **3,8 tick** (2016–2018'de 1,3–2,1 bp, ciddi çarpıtma yapmaz) seçilir ve OOS açılmadan kilitlenir. **Benim tercihim:** Mayıs 2019 öncesinin tamamında **1,0 tick NQ ücreti** (2010–2015'te +2,0 tick spread = 3,0 tick; 2016–2018'de +ölçülen TBBO spread), ayrıca 2010–2018 için 2019'un 5,1 tick'iyle duyarlılık satırının raporda verilmesi.
>
> ---
>
> ### Bilinmeyenler ve varsayımlar özeti
> - **Varsayımlar:** OOS-1 (`2010–2018`) ve OOS-2 (`2026`) işlem sıklıklarının geliştirme dönemine (~39 işlem/yıl) ve oynaklık yapısına benzer olduğu; işlemlerin bağımsız ve kabaca normal dağıldığı (ana testte `etkin_n`, `psr` ve `kalibre` ile kontrol edilecek); 2010–2015'te NQ'nun 10:01 ve 15:30 %90'lık spread'inin 2,0 tick'i aşmadığı.
> - **Bilinmeyenler:** Sinyal sonrası 2019–2025 getirisi (henüz hesaplanmadı); MNQ'nun kendi TBBO spread'i (NQ vekil kullanıldı; `KARAR_GUNLUGU.md` satır 142); 2010–2015'te gerçek NQ spread dağılımı ve 08:30/10:00 makro günlerinin 268 büyük gece işlemi içindeki payı; 2010–2018'de `gunler.py`'nin roll günlerindeki `p1601` eksik-bar oranı.
> - **Web araması:** Yapılmadı (kilitli dönem sonuçlarına erişim riskinden kaçınıldı).
>
> ---
>
> ### Okunan dosyalar
> - [Metodoloji.md](file:///home/kaya/Desktop/Trade/Metodoloji.md)
> - [Metodoloji_KararKaydi.md](file:///home/kaya/Desktop/Trade/Metodoloji_KararKaydi.md)
> - [KARAR_GUNLUGU.md](KARAR_GUNLUGU.md)
> - [DENEME_DEFTERI.jsonl](DENEME_DEFTERI.jsonl)
> - [GIRISIM_LISTESI.md](file:///home/kaya/Desktop/Trade/Girisimler/ABD_Endeks/GIRISIM_LISTESI.md)
> - [gunler.py](kod/gunler.py)
> - [veri_kalitesi.py](kod/veri_kalitesi.py)
> - [on_eleme.py](kod/on_eleme.py)
> - [on_eleme_kontrol.py](kod/on_eleme_kontrol.py)
> - [spread.py](kod/spread.py)
> - [istatistik.py](file:///home/kaya/Desktop/Trade/cekirdek/istatistik.py)
> - [roll.py](file:///home/kaya/Desktop/Trade/cekirdek/roll.py)
> - [zaman.py](file:///home/kaya/Desktop/Trade/cekirdek/zaman.py)
> - [takvim.py](file:///home/kaya/Desktop/Trade/cekirdek/takvim.py)
> - [NYSE.csv](file:///home/kaya/Desktop/Trade/cekirdek/takvimler/NYSE.csv)
> - [TARAMA_GUNLUGU.md](file:///home/kaya/Desktop/Trade/Kaynaklar/TARAMA_GUNLUGU.md) (T001 başı ve T015–T016 bölümleri)
> - [00_DIZIN.md](file:///home/kaya/Desktop/Trade/Kaynaklar/ContextNotları/00_DIZIN.md)
> - [Y01_Kapasite_Tahmini.md](file:///home/kaya/Desktop/Trade/Kaynaklar/ContextNotları/Y01_Kapasite_Tahmini.md)
