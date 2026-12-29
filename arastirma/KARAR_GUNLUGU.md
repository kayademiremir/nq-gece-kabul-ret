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
