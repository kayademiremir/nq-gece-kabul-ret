# Ön kayıt şablonu

Her girişimin başında, sonuç verisine bakmadan önce doldurulur. `girisim-ac` bu dosyanın `---` çizgisinden sonraki kısmını girişimin `KARAR_GUNLUGU` dosyasına "Ön kayıt" başlığı altına kopyalar. Gerekçesi `Metodoloji.md` §4.3 ve §4.5'te.

- **Boş alan bırakılmaz.** Uygulanmayan bir alana "uygulanmaz" ve nedeni yazılır. Eski projelerde ön kayıtta eksik kalan alanlar, sonuç görüldükten sonra "netleştirme" adı altında doldurulmuştu.
- **Bu şablon bir başlangıç noktasıdır.** Girişime uymayan bir alan varsa ajan bunu atlatmaz; şablonun nasıl uyarlanacağını kullanıcıyla konuşur.
- **Sıra.** §1–5 baştan doldurulur. §6–7, ön elemeden sonra ve sonuç verisine bakan ilk denemeden önce yazılabilir; ön eleme sonuç verisine bakmadığı için bu kuralı çiğnemez.
- **Denemeler rolüyle yazılır,** numarayla değil ("ana test", "bağımsız yeniden hesap", "holdout testi"). Numaralar araç verir ve bir adım düşünce kayar.
- **Değişiklikler:** Ön kayıt onaylandıktan sonra yapılan her değişiklik karar günlüğüne ayrı bir kayıt olarak yazılır. Sonuç görüldükten sonra yapılmışsa "sonradan" etiketi alır.
- **Sonradan eklenen testler:** Girişim sürerken bu ön kaydın kapsamadığı yeni bir test gerekirse, test çalıştırılmadan önce aynı alanlarla kısa bir ek kayıt yazılır.

---

## 1. Girişim

- **Ad ve veri evreni:**
- **Evrendeki sıra:** Bu evrende kaçıncı girişim.
- **Tür ve arama genişliği:** Yelpazede nerede (teori ucu, madencilik ucu ya da arası)? Eşik türün adına göre değil buna göre konur.
- **Önceki girişimlerle benzerlik ve aktarılan deneme ya da aday sayısı:** Birlikte verilen kararı gerekçesiyle yaz. Tek denemede çok aday sınanmışsa birim aday sayısıdır (Metodoloji §4.4).

## 2. Hipotez

- **Kullanıcının cümlesiyle:** Ajan seçenek sunduysa hangilerini sunduğunu da yaz.
- **Okunan teori notları:** Evren listesinde "teori notu var" işaretli girişimlerin notları okundu mu? Hipotez bir teori notundan sonra seçildiyse hangisi ve ne kanıtlıyor (Metodoloji §2).
- **Test edilen tam ifade:** Ajanın geri okuması. Kullanıcı onayladı mı?

## 3. Mekanizma ya da arama uzayı

- **Teori ucu:**
  - Kim ödüyor, neden zorunda, ne zaman yapıyor, neden hâlâ ödüyor, neden herkes yapmıyor? İsteğe bağlı: teori etkinin neyle büyüyüp küçüleceğini de söylüyorsa en çok 1–2 değişken ve beklenen yön buraya yazılır; yalnızca teoriyi sınıyorsa (doz-tepki) deftere yazılır ama aday sayılmaz, kurala süzgeç ya da ağırlık olarak girerse aday sayılır.
  - Mekanizma zincirinin her halkası için kanıt etiketi: [B] resmî belge, [M] makale verisi, [Ç] çıkarım.
  - Bilinirlik: fikir bilinen ya da yayımlanmış mı, kaynağı ne, yayından sonra ne oldu?
- **Madencilik ucu:** Neyin arandığı ve arama uzayının sınırları. Başlangıç noktası yalnızca nereye bakılacağını söyler; karar anları resmî belgelerdeki olay saatlerinden alınabilir.
  - **Hücre sayısı:** Kural, parametre, enstrüman ve karar anı sayısı. Toplam hücre sayısı elle sayılmaz; kod veri olmadan kuru çalıştırılarak üretilir ve buraya o çıktı yazılır.

## 4. Veri

- **Enstrüman ve dönem:**
- **Örneklem içi ve holdout ayrımı:** Hangi dönem hangisi. Örneklem içi bölünecekse (keşif ve doğrulama) aday dilim açılışta kilitlenir (araçta `dilim-tanimla`) ve ön eleme kilitsiz kısımla yapılır; kesin bölme §5'teki güç hesabından sonra yazılır. Bölme gerekmezse dilim kayıtlı olarak açılır; araç daraltmaya izin vermez.
- **Holdout temiz mi:** Dönem evrende açılmış ya da başka bir girişimin örneklem içinde kalmışsa (`python3 -m cekirdek donem-kullanimi`) u kaç, mekanizma neden farklı? Holdout tabanı u ile değişmez; bu yoldan çıkan GO şartlıdır (Metodoloji §2).
- **Holdout okuma kuralı:** Ne zaman ve kim tarafından açılacak. Holdout kodu açılıştan önce örneklem içi veriyle kuru çalıştırılır.
- **Örneklem kenarındaki olaylar:** Penceresi veri başlangıcından önceye, holdout sınırının öbür yanına ya da yayımlanmamış bir girdiye düşen olaylar nasıl ele alınır? Kaç tane olması bekleniyor?
- **Vekil kullanımı:** Doğrudan ölçülemeyen bir şey varsa, vekil neyi kaybediyor?
- **Sonucu değiştirebilecek veri işleme seçimleri:** Sürekli kontrat ayarı, roll tarihi, uç değer, boşluk doldurma.

## 5. Ön eleme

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

## 6. Test

- **Ölçülecek şey:**
- **Getiri birimi:** Tick mi, yüzde mi, oynaklığa bölünmüş mü? Örneklemdeki fiyat düzeyi aralığı ve yıllara göre σ yazılır; fiyat düzeyi örneklemde belirgin değişiyorsa birim gerekçesiyle seçilir (sabit tick'lik bir etki ya da eşik, fiyat katlandıkça başka bir şey ölçer). Maliyet tick cinsinden tutulur ve getiri birimine her işlemin kendi fiyatıyla (oynaklığa bölünmüşse karar anında bilinen σ ile) çevrilir; ön elemedeki maliyet/σ dönemlere göre yazılır.
- **Karar anı ve dolum varsayımı:** Sinyal hangi bilgiyle, hangi anda üretiliyor; hangi fiyattan dolum varsayılıyor?
- **Maliyet varsayımı:** Komisyon ve hedef pencerede ölçülen spread (gerçekçi kötü ucuyla); karar bununla verilir. Veriyle ölçülemeyen kayma maliyete konmaz; başabaş kayma (net ortalamayı sıfırlayan ek kayma) ve 0,5 kayması (net Sharpe'ı 0,5'e düşüren ek kayma; Sharpe örneklem içi ve holdout birlikte) raporlanır. GO olursa canlıdaki ilk kayma kontrolünün işlem sayısı burada yazılır.
- **Karşılaştırma:** Teori ucunda negatif kontrol (etkinin olmaması gereken yer ve zaman). Madencilikte boş (null) dağılım (rastgele giriş ya da permütasyon). Kaydırma ya da blok permütasyonunda en küçük kaydırma sinyal ve tutma ufkundan uzun olur; kısa kaydırma sinyali kendi getirisine sızdırır ve testi gevşetir.
- **Sentetik sınama (testlerin testi, Metodoloji §4.1):** Kenarsız ve kenarlı senaryolar; enjekte edilen etki, sentetik veride gerçekleşen Sharpe olarak ölçülür ve raporlanır (oynaklık değişkense hedeflenenden sapar ve güç yanlış görünür).
- **Karar istatistiğinin sağlamlığı:** Ağır kuyruklu ya da varyansı değişen veride karar istatistiği neye duyarlı (birkaç oynak gün, birkaç büyük işlem)? Sağlam bir alternatif karar ölçütü mü olacak, yoksa yalnızca rapora mı yazılacak?
- **Madencilikte keşif turları:** Her turun kendi gürültü ölçüsü (ör. karıştırılmış verideki tepe değerin %90'lık değeri), kaç karıştırmayla hesaplanacağı ve tepe eşiğe çok yakınsa ne olacağı. Keşfin tepesi gürültüdeyse doğrulamaya geçilmez.
- **Deneme planı:** Her deneme rolüyle ve amacıyla (`test`, `kesif`, `mekanizma`, `on_eleme`, `veri_kalitesi`, `denetim`).

## 7. Karar ölçütleri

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

## 8. Onay

- **Tarih:**
- **Kullanıcı onayı:**
