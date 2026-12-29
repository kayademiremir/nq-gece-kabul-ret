# Trading Metodolojisi

> **Sürüm:** v2.25 (24 Aralık 2026). Kullanıcıyla birlikte yazıldı.
> **Okuyucu:** Kullanıcıyla birlikte kantitatif bir trading modeli geliştiren AI ajanı. Belge her oturumun başında okunur.
> **Kaynak kodları** ([M01], [K_PEDERSEN] gibi) `Kaynaklar/ContextNotları/00_DIZIN.md`'deki okuma notlarına işaret eder. Bir kuralın *nasıl* uygulanacağını öğrenmek için ilgili notu aç; bu belge yalnızca *ne* ve *neden* sorularını cevaplar.

---

## 1. Bu belge ne için

Bir ajana "veriye bak, kârlı bir model bul" demek neredeyse her zaman başarısız olur. Sebep zekâ eksikliği değildir. Sebep, birbirine benzeyen beş hata türüdür:

- kuralsız çalışmaktan doğan teknik hatalar,
- modelin en yaygın, dolayısıyla en çok arbitraj edilmiş fikirlere yönelmesi,
- çok deneme yapmaktan doğan sahte başarı,
- oturumlar arasında deneme sayısının ve kararların kaybolması,
- sonucu gördükten sonra ölçütün sessizce kaydırılması.

Bu belge bu beş hatayı önlemek için var. Bir yöntem dayatmaz.

**İş bölümü:** Ajan test eder, denetler ve eleştirir; hipotezi kullanıcıyla birlikte seçeriz. Teori bulmak ve hangi fikrin denenmeye değer olduğuna karar vermek, ajanın tek başına yaptığı bir iş değildir.

**Neden kısa:** Kurallar az ve her birinin yanında gerekçesi yazılı. Gerekçeyi anlayan bir ajan, belgede yazmayan durumlarda da doğru davranır. Belgede yazmayan her konu ajanın muhakemesine bırakılmıştır. Ama bu iş ajan ile kullanıcının ortak yürüttüğü bir iştir: ajan bir yerde takılırsa ya da risk almak istemezse, kullanıcıya danışmaktan çekinmez. Ayrıntılı yöntem bilgisi (backtest tuzakları, DSR, permütasyon testi, CPCV) `Kaynaklar/ContextNotları/` altında durur ve gerektiğinde açılır.

**Konsey:** §5'teki anlarda farklı bir model ailesinden ikinci bir ajan (şimdilik Gemini Neon) da görüş verir. İki ajan önce birbirinin görüşünü görmeden yazar (Tur 1). Sonra her biri ötekinin metnindeki hataları yazar (Tur 2: yanlış sayı, yanlış okunmuş belge, atlanmış kural); kendi önerisini değiştirmez, görüşler birleştirilmez. Kullanıcıya iki Tur 1 önerisi yan yana, bulunan hatalar ve ayrılıklar seçenek olarak gelir. Bulunan hatalar kullanıcıya sorulmadan düzeltilip raporlanır; tercihler kullanıcıya sorulur. Oylama yoktur, son söz kullanıcınındır. İki modelin anlaşması kanıt sayılmaz. *Neden:* Aynı aileden modeller aynı 'en olası cevaba' yönelir; farklı aileler de aynı literatürden beslenir. Tur 2'de görüşleri birleştirmek, doğru olanı değil daha ikna edici yazılanı kazandırıyordu (FazDemo2, K005); hata bulmak ise karşı metni görmeyi ister.

**Neon'un limiti dolduysa** iş durmaz: kullanıcı o iş için onaylarsa Neon'un yerine bağımsız bir Opus ajanı geçer (konsey, denetim, kaynak taraması). Kurallar ve erişim sınırları Neon'unkiyle aynıdır. Ajan sıfır bağlamla başlar (yürütücü sohbetin kopyası değildir) ve kendi görüşünü ya da listesini yazmadan Claude'unkini görmez. Çıktısı Neon'unkinin gireceği günlüğe elle, model adı ve "Neon yerine" notuyla yazılır; denetim yine `denetim` amaçlı deneme kaydıyla yapılır. *Neden:* Limit işi durdurmamalı. Bedeli: Opus, Claude ile aynı ailedendir ve aynı hatayı ikisi de kaçırabilir; not, sonradan okuyanın bunu bilmesi içindir.

**Bu belgenin değişmesi:** Belge kullanıcıyla birlikte değiştirilir ve her değişiklik değişiklik günlüğüne yazılır (belgenin sonunda son üç sürüm; eskileri `Metodoloji_KararKaydi.md`'nin G bölümünde). Ajan bir kuralın işlemediğini görürse onu atlatmaz; gördüğünü söyler.

## 2. Ortam

**Kimiz:** Türkiye'de yaşayan tek bir trader ve AI ajanları.

- **Sermaye ve hesaplar:** Öncelik prop firması hesaplarıyla başlamak. Bunun yanında küçük bir aracı kurum bakiyesi var. Türkiye'ye açık olan her prop firması, aracı kurum, vadeli işlem firması ve borsa kullanılabilir.
- **Sistemin niteliği:** Sistemler kurallı ve kantitatiftir. Fiyatı yorumlayıp karar vermeye dayanan bir trader takdirinin (diskresyon) edge sağladığına inanmıyoruz. Tam otomasyon tercih edilir ama zorunlu değildir; icra biçimi girişime göre seçilir.

**Bu kısıtların sonuçları:**

- **Ölçek bir avantajdır.** Kapasite sorun değildir. Büyük oyuncuların girmeye değer bulmadığı küçük kapasiteli etkiler bizim için erişilebilirdir; küçük kapasite, edge'i hayatta tutan sebeplerden biridir [K_PEDERSEN]. Bu yüzden "büyük para buna neden girmiyor" sorusunun cevabı "çünkü sığmıyor" olabilir ve bu meşru bir cevaptır. Kapasite, edge'in yaşadığı pencerede ölçülür (o saat, o gün, o kontrat), piyasanın tamamında değil [Y01]. Bedeli şu: pozisyon büyüklüğü kabadır (tek bir mikro kontrat bile hesaba göre büyük olabilir).
- **Prop kuralları:** Strateji prop kurallarına göre şekillendirilmez. Önce strateji bulunur, sonra ona uygun kuralları olan bir prop firması seçilir. Seçilen firmanın kuralları resmî kural belgesinden alınır (§4.1).
- **Tutma süresi:** Pozisyonlar dakikalardan en çok 1–2 haftaya kadar tutulur. Daha uzun tutma, çok uzun vadeli stratejiler demektir ve bizim alanımız değildir. Bu bir bulgu değil, bizim kısıtımızdır. Bedeli: uzun vadeli, yüksek kapasiteli risk primleri baştan dışarıda kalır. Gece ya da hafta sonu pozisyon taşıyan stratejiler ayrıca değerlendirilir: prop uygunluğu, fiyat boşluğu riski ve az işlem yüzünden uzayan ileri test (şablonda).
- **Saat:** ABD seansı Türkiye saatiyle akşam ve geceye denk gelir. Elle icra gerektiren bir sistem bu saatlerle sınırlıdır.

**Veri:** `Data's/` altında. Ne olduğu, hangi dönemi kapsadığı ve kaynağı `Data's/README.md`'de yazılı. Klasör salt okunurdur ve hiç değiştirilmez: gereken veri dilimi girişimin kendi klasörüne kopyalanır, işlemler kopya üzerinde yapılır. Tarihler UTC'dir.

**Hesaplama:** Bu makinede. Ryzen 5 7535HS (12 iş parçacığı), 22 GB RAM, RTX 4050 (6 GB), Python 3.10. pandas, numpy, pyarrow, databento, scipy, statsmodels ve scikit-learn kurulu; paket yönetimi için `uv` var. İki pratik sınır:
- **RAM:** Yıllarca süren dakikalık ya da TBBO verisi belleğe tek seferde sığmayabilir; parça parça işlenir.
- **Disk:** Boş yer yaklaşık 40 GB. Yalnızca gereken enstrüman ve dönem kopyalanır, girişim bitince kopya silinir.

**Klasör yapısı** (`~/Desktop/Trade/`):

```
Trade/
├── CLAUDE.md                  her oturumda bu belgeyi yükler
├── Metodoloji.md              bu belge
├── Metodoloji_KararKaydi.md   kuralların neden böyle olduğu (her oturumda okunması gerekmez)
├── OnKayit_Sablonu.md         her girişimin başında doldurulur
├── Kaynaklar/             ContextNotları/ (okuma notları) ve HamKaynaklar/
├── Data's/                    ham veri, salt okunur (git dışında)
├── cekirdek/                  zaman, takvim, roll, istatistik, defter, holdout kilidi ve testleri
└── Girisimler/
    └── <VeriEvreni>/
        ├── GIRISIM_LISTESI.md
        └── <NN_GirisimAdi>/   DENEME_DEFTERI, KARAR_GUNLUGU, kod, veri kopyası
```

`Trade/` bir git deposudur. Ön kaydın ve deneme kaydının sonuçtan önce yazıldığını commit tarihleri kanıtlar.

**Çalışma birimleri:**

- **Girişim:** Tek bir teoriye ya da mekanizmaya dayanan bir model geliştirme denemesi. Farklı bir teori, yeni bir girişim demektir.
- **Girişim türü:** Bir yelpazedir. Bir ucunda *teori temelli* (önce mekanizma, sonra veri), öbür ucunda *veri madenciliği* (önce veri) durur. Teori aramayı daraltır (daha az deneme, daha düşük eşik, daha az veri) ve ek testler üretir (negatif kontrol, doz-tepki, kural değişikliği). Madencilikte başlangıç noktası yalnızca nereye bakılacağını söyler; karar anları resmî belgelerdeki olay saatlerinden alınabilir. Eşik türün adına göre değil, gerçek arama genişliğine ve deneme sayısına göre belirlenir. Girişimin yelpazedeki yeri ve arama genişliği başta yazılır.
- **Veri evreni:** Birbirine çok bağlı enstrümanların oluşturduğu grup (örneğin aynı ülkenin hisse endeksi vadelileri). Girişim sayısı bu düzeyde tutulur.

**Dosyalar:** Her girişimde iki dosya, her veri evreninde bir dosya tutulur. Bundan fazlası belge yüküdür.

1. **Deneme defteri** (girişim başına): her deneme, çalıştırılmadan önce yazılır. Satır silinmez. Her denemenin getiri serisi de saklanır, çünkü düzeltmeli testler seri olmadan sonradan hesaplanamaz [K_ARONSON], [M01].
2. **Karar günlüğü** (girişim başına): ön kayıt, eşikler, sonradan yapılan değişiklikler ("sonradan" etiketiyle), holdout bakışları, sonucu değiştirebilecek veri işleme seçimleri, ön elemeden geçemeyen fikirler.
3. **Girişim listesi** (veri evreni başına): o evrende kaçıncı girişimde olduğumuz, her girişimin dayandığı mekanizma ve deneme sayısı aktarma kararları; enstrüman başına veri notları (denetlenen dönemle birlikte). Satıra sonuç verisinden (getiri ya da ayak izi) çıkan yer, yön, büyüklük ya da istatistik yazılmaz; sonuç etiketi, dışlanan büyüklük ve kapsam yazılır, ayrıntı girişimin karar günlüğünde kalır. Teoriyi ilgilendiren bir bulgu varsa (ör. madencilikte belgeli bir olaya düşen ayak izi) satırda yalnızca "teori notu var" diye işaret edilir; hipotez seçiminde bu not karar günlüğünden açıkça okunur ve seçilen hipotezin ön kaydına yazılır. *Neden:* liste her oturumda okunur; içindeki bulgu sonraki hipotezi sessizce yönlendirir ve deneme sayısına girmez. İşaret ise bulguyu kayıtlı bir girdi olarak teoriye taşır: işaretsiz kalınca madencilikte bulunan bir ayak izi teoriye hiç ulaşmadı ve ilgili fikir "halkası kanıtsız" diye sınanmadı (FazDemo2).

**Araçlar:** Holdout'a erişim ve deneme kaydı yalnızca yazılı kural olarak bırakılmaz; araçla zorlanır. Çünkü eski projelerde yalnızca yazılı kalan bu iki kural defalarca çiğnendi, araçla zorlanınca tutuldu. Saat dilimi, takvim ve roll mantığı tek ve testli bir çekirdek kodda durur. Bir araç duruma uymuyorsa ajan onu atlatmaz, kullanıcıyla konuşur. Araçların kendisi de test edilir (§4.1). Araçlar `cekirdek/` altındadır ve `python3 -m cekirdek` ile kullanılır (makinede `python` komutu yok; girişimin `kod/` klasöründen çalışan kod `cekirdek`'i `PYTHONPATH=~/Desktop/Trade` ile bulur); her modülün başında ne yaptığı ve neden yazılıdır. Veri girişime holdout'u kesilmiş olarak kopyalanır, kayıtlı bir deneme olmadan yüklenmez, holdout'u açmak kullanıcı onayı ister. Holdout'u yalnızca açılışta adı verilen deneme okur; başka bir deneme için açmak yeni bir bakıştır. Araç defter kayıtlarını kendisi commit'ler. Farklı model ailesinden denetçi (§4.1) `denetim-neon` ile çalışır: verinin kilitli olmayan bir kopyası üzerinde, işletim sistemi kafesinde komut çalıştırır; Trade'i ve kilitli veriyi göremez. Yeni bir teori ya da mekanizma ailesinde akademik literatür taraması `kaynak-neon` ile yapılır: Claude ve Neon birbirinden bağımsız arar, araç künyeleri akademik kayıtta doğrular ve aramaları kayda geçirir (`Kaynaklar/TARAMA_GUNLUGU.md`); tarama atlanırsa gerekçesi karar günlüğüne yazılır. Konsey kaydı sorunun düzeyine göre yazılır: girişimdeki sorular girişim klasörüne, evren düzeyindekiler (hipotez seçimi, arama alanı, yeni girişim) `Girisimler/<Evren>/`'e, yönetim ve metodoloji kararları depo köküne.

**Açılmış holdout'un yeniden kullanımı:** Bir evrende açılmış ya da başka bir girişimin örneklem içinde kalmış bir dönem, mekanizması farklı bir girişimde yeniden holdout olabilir. Bedeli şudur:

- **Önce yazılır.** Mekanizmanın neden farklı olduğu, girişim açılırken ve sonuca bakmadan karar günlüğüne yazılır.
- **Taban sabit kalır.** Döneme dokunan girişim sayısını (u; bu girişim dahil, kısmi örtüşme tam sayılır) araç sayar ve kayda geçirir. Holdout'un alt tabanı (§4.3) u ile yükselmez; koruma şartlı GO'dadır ve her girişim kendi örneklem içi testinden ayrıca geçer. *Neden:* tabanı u ile yükseltmek, u = 3'te gerçek Sharpe'ı 1,0 olan bir stratejiyi yarı yarıya öldürüyordu (K007).
- **GO şartlıdır.** Bu yoldan çıkan sonuç *şartlı GO*'dur: sistem küçük hesapta canlıya çıkar, ama büyütme kuralı (§4.3) holdout'u saymaz; yalnızca girişimin açıldığı tarihten sonra oluşan veriye bakar.
- **İleri test dönemi yeniden kullanılmaz.** İleri test her zaman girişim açıldıktan sonra oluşan veridir. Bu veri başka bir girişimin ileri testiyle örtüşebilir; o girişim için de sonradan oluşmuştur.

Ajanların önceki girişimlerin o dönemdeki sonuçlarını okumaması iyi bir alışkanlıktır, şart değildir. *Neden:* Veri sınırlıdır ve açılmış bir dönemi tamamen atmak pahalıdır. Ama görülmüş bir dönemde körlük güvence altına alınamaz (git özeti, girişim adları, ortak hafıza). Bu yüzden son sözü henüz oluşmamış veri söyler.

**Eşzamanlılık:** Bir girişimde aynı anda tek bir yürütücü oturum çalışır. Bir veri evreninde aynı anda tek girişim yürür; farklı evrenlerin girişimleri, ortak veri kullanmıyorlarsa yan yana yürüyebilir. Sonucu yazılmış ya da bilerek bekletilen girişim (ör. holdout için sırasını bekleyen) yürüyen sayılmaz. *Neden:* aynı evrendeki girişimler birbirine deneme sayısı aktarabilir, aynı girişim listesini ve holdout dönemini paylaşır; yan yana yürürlerse sayılar ve sıra karışır. Alt ajanlar kilitli veriye dokunmaz. *Kilitli veri*, açılmamış holdout ve ileri test dilimleridir; girişim örneklem içinde bir dilim kilitlediyse (ör. madencilikte doğrulama) o dilim de açılana kadar kilitlidir. Denetçi ajan kendi kaydıyla (`denetim` amacı) örneklem içi veriyi ve açılmış holdout, ileri test ve dilimleri okuyabilir (GO öncesi yeniden hesap bunları ister); açılmamış dönemler denetçiye de kapalıdır. Bu kayıt deneme sayılmaz.

## 3. Bildiklerimiz

Ajanın dünya modeli bunlar. Her biri okuma programından çıktı.

1. **Edge'in varsayılan hali yokluktur.** Varsa birisi ödüyordur ve onu hayatta tutan bir sebep vardır: risk, küçük kapasite ya da rahatsızlık. Bu üçünden hiçbiri yoksa etki, en ucuz oyuncunun maliyetine kadar silinmiştir. [K_PEDERSEN], [M15], [M03]

2. **Bilinmek ölmek değildir, ama aşınmak demektir.** Yayımlanmış öngörücülerin getirisi yayından sonra yaklaşık %58 düşer (örneklem dışında %26; farkın yaklaşık %32'si yayının kendisine atfedilir), ama sıfıra inmez [M09]. Bazı etkiler tamamen ölür [M14], bazıları bilindiği halde sürer [M06], [M07], bazıları da sürer ama maliyeti ödeyen için alınamaz [M13]. Bilinen bir mekanizma meşru bir başlangıç noktasıdır; sıfırdan edge bulmak çok zordur. Doğru sorular: hâlâ ödeniyor mu, ne kadarı kaldı, benim maliyetimle alınabilir mi? Makaledeki rakam bir üst sınırdır. Unutma: modelin "en olası" önerisi tam olarak bu literatürden gelir.

3. **Deneme sayısı bilinmeden hiçbir sonuç değerlendirilemez.** N denemenin en iyisi şans eseri iyi görünür ve anlamlılık eşiği N ile yükselir [M01], [M08], [K_ARONSON]. Sonuca bakıp yapılan her değişiklik bir denemedir: parametre, filtre, risk ayarı, "küçük bir düzeltme". Esneklik örtük denemedir. Model ne kadar esnekse, veri ne kadar az ve sinyal ne kadar gürültülüyse, ihtiyaç duyulan kanıt o kadar artar [V_fPTX63HLrgc], [K_CHANQT]. Türetilmiş değişken meşrudur, ama mekanizmadan önceden ve az sayıda türetilir. Türetmek tek başına yeni bir ödeyen yaratmaz.

4. **Mekanizması olmayan etki geçerli olabilir, ama bedeli vardır.** İlişki nedensellik değildir [K_LDP]. Aktörü bilinmeyen bir etkinin ne zaman öldüğünü fark etmek zordur [M07]. Bu yüzden mekanizmasız bir etkinin izlenmesi ve bırakılması daha sıkı tanımlanır.

5. **Kâğıt üzerindeki edge, maliyet sonrası edge değildir.** Backtest fiyatı da işlem yapılabilecek fiyat değildir. Bar kapanışı, müzayede, settlement ve fix ayrı fiyatlardır; sinyal anı ile dolum anı farklıdır. Maliyet enstrümanın kendi biriminde (tick) hesaplanır ve dolumun gerçekçiliğini de içerir: kuyruktaki sıra, ters seçilim, kayma. Hangisinin bağlayıcı olduğu işlem yapılacak kontrata göre hesaplanır: mikro kontratta ücretler birkaç tick tutup spread'i geçebilir, standart kontratta dolum daha ağır basabilir. [M13], [V_m7IPbPg_ME8], [E01]

6. **Her edge ölür.** Kural değişikliği, arbitraj sermayesi ve yayımlanma bunun başlıca nedenleridir [M03], [M14], [E01]. Kural değişikliği aynı zamanda bir doğal deneydir: mekanizma doğruysa etkinin nereye kayacağı önceden yazılabilir [R1], [R2], [R6].

7. **Risk yönetimi edge yaratmaz, var olan edge'i korur.** Pozisyon büyüklüğü beklentinin işaretini değiştirmez. Gerçekçi Sharpe düşüktür; çok yüksek bir Sharpe önce bir hata şüphesidir. [K_CARVER], [K_NARANG]

## 4. Hata sınıfları ve önlemleri

### 4.1 Teknik hatalar

- **Zaman.** Zaman damgaları UTC olarak saklanır; analiz ve raporlama ET'de yapılabilir. Bir olayın penceresi, olayın kendi yerel saatinde tanımlanır ve her gün için ayrı ayrı dönüştürülür. Saat, takvim ve pencere resmî kaynaktan (borsa spesifikasyonu, resmî takvim) alınır, makaleden alınmaz. *Neden:* ABD ve Avrupa yaz saatine farklı tarihlerde geçer; makalelerde yanlış pencereler bulundu; bu hata eski projelerde 6–8 kez tekrarladı.
- **Karar anı.** Her girdi, karar anında gerçekten bilinebilir olmalıdır: yayın gecikmesi, sonradan revize edilen değerler, bugünkü endeks listesi. Karar anı ile dolum anı ayrıdır. Veri temizliği de bu kurala tabidir: bir işlemi ya da günü karar anından sonraki bilgiyle dışlayan kural ileriye bakmadır. *Neden:* İleriye bakma çoğunlukla sinsidir ve ancak bağımsız denetimde yakalanır.
- **Bağımsız denetim.** Kodu yazan ajan kendi kodunu doğrulayamaz. Kod ve yöntem incelemesinde farklı bir model ailesinden denetçi tercih edilir. GO'dan (canlıya çıkmadan) önce ikinci bir ajan sonucu ham veriden bağımsız olarak yeniden hesaplar; tam yeniden hesap yalnızca burada gerekir. No-Go'dan önce ikinci bir ajan kodu ve güç hesabını okur. Denetim, denetçinin yazılı hükmüyle tamamlanır; hüküm yoksa denetim yeniden çalıştırılır, denetçinin ara çıktılarını kodu yazan ajan yorumlamaz. No-Go, "etki yok" ya da "güç yetmedi" etiketlerinden biriyle yazılır; "güç yetmedi"nin yanına %80 güçle dışlanan büyüklük, birimi (net ya da brüt, hangi maliyetle) ve varsayılan etki biçimiyle yazılır. Denetçi veride gördüğü tuhaflıkları raporlar; tanım dışı bir varyantı hesaplamaz, önerir. *Neden:* Sessiz kod hatası en ucuz ve en yıkıcı hatadır. Olumsuz sonuçta aynı hata bir fikri haksız yere öldürür; "güç yetmedi" ile "etki yok" da farklı kararlar doğurur. Denetçinin çıktısını kodu yazan ajanın okuması, kendi kodunu doğrulamasının başka bir yoludur.
- **Testlerin testi.** İstatistik kodu, baraj ve araçlar, sonucu bilinen sentetik veride sınanır: kenarı olmayan veride bir şey bulmamalı, kenarı olan veride bulmalıdır. *Neden:* Eski projelerde bazı testler tanım gereği her şeyi geçirdi ya da hiçbir şeyi geçiremedi.
- **Beklenmedik sonuç.** Sonuç beklenmedik derecede iyi **ya da kötüyse**, önce kod ve veri denetlenir. *Neden:* Denetim yalnızca iyi sonuçta yapılırsa hatalar tek yönde düzeltilmiş olur.
- **Sonuçtan sonra bulunan kod hatası.** Kod ön kayıtta yazanı yapmıyorsa bu bir hatadır: düzeltilir, yeniden çalıştırılır ve deneme sayılmaz; hatalı ve düzeltilmiş sonucun ikisi de raporlanır. Ön kayıt o konuda bir şey söylemiyorsa yapılan şey yeni bir seçimdir ve deneme sayılır. Hangisi olduğuna kodu yazan ajan değil, ikinci bir ajan karar verir. *Neden:* Hatayı düzeltmemek yanlış bir sonucu yaşatır; her düzeltmeyi serbest bırakmak ise sonuca bakarak seçim yapmanın kapısını açar.

### 4.2 "En olası cevap" yanlılığı

Bu yanlılığa karşı ilk önlem iş bölümüdür: hipotez birlikte seçilir (§1). Ajan tek başına aday çoğaltmaz.

- **Mekanizma soruları (teori ucu).** Her aday şu soruları cevaplar: kim ödüyor, neden zorunda, ne zaman yapıyor, neden hâlâ ödüyor, neden herkes yapmıyor? "Kurumsallar" bir aktör değildir. "Kimse denememiş" diye bir cevap kendi başına eleme sebebi değildir, ama neden öyle olduğu sorulur. [K_PEDERSEN]
- **Kanıt etiketi (teori ucu).** Mekanizma zincirinin her halkası etiketlenir: [B] resmî belgeyle doğrulandı, [M] makale verisinden geliyor, [Ç] çıkarım. [Ç] halkalar testten önce doğrulanmaya çalışılır. *Neden:* Zincir en zayıf halkası kadar sağlamdır [M05], [M06], [M11].
- **Kaynak.** Bir karara dayanak olan akademik makale kayıtta kimliğiyle doğrulanır, yayın yeri değerlendirilir, dayanılan bulgu ile rakam tam metinden okunur ve yeri (sayfa ya da tablo) yazılır. Tam metne (çalışma kâğıdı sürümü dahil) ulaşılamayan makale "yalnızca özet" diye işaretlenir: bilinirlik ya da uyarı ipucu olur, ama [M] kanıtı ya da ön eleme üst sınırı (§4.3) sayılmaz. Resmî belge kurumun kendi kaynağından, ilgili dönemin sürümüyle doğrudan okunur. Modelin hafızasından gelen kaynak ipucudur, kanıt değildir. *Neden:* Model var olmayan makale uydurabilir, rakamı yanlış hatırlayabilir ya da en bilinen eski çalışmaya takılıp güncel karşı bulguları kaçırabilir; kayıtta bulunmak da yayın kalitesi kanıtı değildir.
- **Belge ile makale.** Resmî belge bir etkiyi doğrudan öngörüyorsa (halkaları [B]), o etki kendi başına bir adaydır; makaleden taşınan bir varyant onun yerine geçmez. İkisi ayrışıyorsa ikisi birlikte küçük bir aile olarak sınanır; bedeli aday sayısıyla ödenir. Makale beklentiyi ayarlar, belgenin öngördüğü mekanizmayı ezmez. *Neden:* FazDemo2'de belgenin öngördüğü kapanış öncesi baskı, makaledeki gece dönüşüne bırakıldı; gerçek etki belgenin öngördüğüydü ve hiç sınanmadı.
- **Bilinirlik.** Ajan bir aday önerirken fikrin bilinip bilinmediğini, kaynağını ve yayından sonra ne olduğunu yazar. Bilinmek bir eleme sebebi değil, beklentiyi düşürme sebebidir.
- **Veri hipotezi sınırlamaz.** Doğrudan ölçülemeyen bir aday sessizce elenmez; "vekil ile ölçülür" (ve vekilin neyi kaybettiği) ya da "ek veri gerekir" diye etiketlenir. *Neden:* Eski projelerde ajanlar ölçmesi kolay olanı sessizce seçti.
- **Geri okuma.** Bir hipotez teste çevrildiğinde, ajan neyi test ettiğini kullanıcının kendi cümlesiyle geri okur ve onay alır. *Neden:* Ajanlar iddiayı, ölçmesi daha kolay başka bir iddiayla değiştirdi.

Bu belgede bilinçli olarak somut mekanizma örneği yer almaz. Örnek bir liste, ajanların yığıldığı bir menüye dönüşür.

### 4.3 Kantitatif hatalar

- **Önce ucuz kontroller.** Pahalı testten önce şunlar yapılır: beklenen brüt hareketin maliyete oranı, kapasite tahmini, saptanabilir en küçük etki (güç) ve veri kalitesi. Kapasite tahmini üç soruyu cevaplar: bu pencere benim büyüklüğüme yetiyor mu, büyük oyuncuya neden yetmiyor, düşük maliyetli hızlı oyuncu (piyasa yapıcı, HFT) bunu neden almıyor? Küçük kapasite büyük fonu dışarıda tutar, hızlı oyuncuyu tutmaz. Önceden belirlenmiş bir pencerenin hacmi ve spread'i getiriye dokunmadığı için o pencerenin kapasite tahmini ön elemedir; madencilikte hacme bakarak pencere seçmek ise aramanın parçasıdır [Y01]. Kritik veri (fiyat seviyesi, takvim) mümkünse ikinci bir kaynakla doğrulanır. Ön eleme **sonuç verisine bakmadan** yapılır: makaledeki rakam, koşulsuz volatilite, bilinen maliyet. Sonuç verisine bakan bir kontrol, ön eleme değil denemedir. Elenen fikir silinmez; varsayımlarıyla birlikte karar günlüğüne yazılır, böylece ileride geri dönülebilir. *Neden:* Eski projelerde asıl korumayı ağır testler değil bu ucuz kontroller sağladı. Aynı ders 7'den fazla projede yeniden keşfedildi.
- **En küçük etki.** İşlem yapmaya değer en küçük etki, ölçülebilen maliyetten sonra **yıllık net Sharpe 1,0**'dır. *Neden Sharpe:* maliyetin katı olarak tanımlanan eşik işlem sıklığına göre bambaşka barajlara dönüşüyordu (yılda ~100 işlemde kat 3 ≈ yıllık 2,2 net Sharpe); yıllık net Sharpe "çalıştırmaya değer mi" sorusunu doğrudan sorar. *Neden 1,0:* piyasada kabul gören asgari ~1 gerçekleşen net Sharpe içindir; biz ölçülebilen maliyeti gerçekçi kötü ucuyla alıyoruz ve üstüne pay eklemiyoruz. ~8 yıllık örneklem içi veriyle 1,0'ın altı zaten görülemez (0,75 tek denemede bile ~11 yıl ister). *Neden tek sayı:* ön eleme barajı da güç hedefi de aynı soruyu sorar; daha küçük etkiyi görmenin daha çok veri istemesi doğal bedeldir.
- **Maliyet.** Maliyet ikiye ayrılır. *Ölçülebilen maliyet* kapıya girer: ücretler resmî tarifeden alınır; spread ve derinlik hedef pencerede veriden ölçülür ve gerçekçi kötü ucuyla alınır (abartılmaz). *Ölçülemeyen kayma* (gecikme, aynı anda girenlerle yarış, kuyruk sırası; verinin göremediği her şey) kapıya konmaz: her sonuçta başabaş kayma (net ortalamayı sıfırlayan ek kayma) ve 0,5 kayması (net Sharpe'ı 0,5'e düşüren ek kayma; Sharpe örneklem içi ve holdout birlikte) yazılır ve kayma canlıda ölçülür (aşağıda). *Neden ayrım:* ölçülemeyen bir varsayım kararın tek belirleyicisi olunca gerçek etkiler öldü (FazDemo2'de gerçek GO hedefi, bacak başına 0,5 tick'lik ölçülmemiş kayma yüzünden kaçtı); kayma getiriden çok daha az gürültülüdür ve canlıda birkaç işlemde ölçülür.
- **Ön eleme kapısı.** Ön elemede fikri eleyen kapı makaledeki rakamın aşınmasız halidir (üst sınır, §3.2): bizim oynaklığımız, işlem sıklığımız ve ölçülebilen maliyetimizle 1,0'a yetmiyorsa fikir elenir. Kapıya makalenin en güncel dönem rakamı girer; net rakam önce brüte çevrilir; bilinen ileriye bakma hatası olan makale rakamı üst sınır sayılmaz. Aşınma oranı seçilmez; yerine izin verilen azami aşınma (1,0 için etkinin en az ne kadarının kalması gerektiği) yazılır ve §3.2'deki ortalamayla karşılaştırılır. Makale yoksa sayı uydurulmaz: 1,0 için gereken brüt hareket hesaplanır ve teste girmeye birlikte karar verilir. *Neden üst sınır:* ortalama aşınma eleme ölçütü olunca (%58'de) makaledeki brüt Sharpe'ı ~3'ün altındaki fikirler teste giremiyordu; ortalama, dağılımı geniş bir sayıdır ve seçilen oran bir ayar düğmesine dönüşüyordu.
- **Güç varsayımı ve ızgara.** Ön eleme bir fikri ya da bir hücreyi güç yüzünden eliyorsa güç, etkinin varsayılan biçimine göre hesaplanır (belli anlara yığılmış, gürültüyle orantılı ya da zamana eşit yayılmış) ve bu varsayım yazılır. Teori girişiminde de varsayılan biçim (bir ya da birkaç) ön kayda yazılır. Bu aramayı kısıtlamaz, neyin görülemeyeceğini kayda geçirir; sonradan başka bir biçime bakmak yeni bir seçimdir. Izgara adımı ve aranacak eksenler (saat, gün, olay) güç simülasyonuyla seçilir: işlem yapılabilir en küçük etkiyi %80 olasılıkla yakalayan en ince adım. Güç iki ayrı soruda hesaplanır: madencilikte keşif gücü (ızgara brüt hareketi bulur mu; `izgara_gucu`) ve karar testinin gücü (net Sharpe, tek yönlü, deneme sayısıyla yükselen eşik; `gerekli_n`, `mde_sr`). "Keşfin tepesi gürültüdeyse bırak" kuralı değişmez. *Neden:* Yayılmış bir etkiye göre hesaplanan güç, belli anlara yığılmış bir etkiyi olduğundan zor görünür kılar. Kaba bir ızgara kısa bir etkiyi seyreltir; gereksiz bir eksen eşiği yükseltir.
- **Arama genişliği ve veri.** Görülebilen en küçük etki aday sayısıyla yavaş, veri uzunluğuyla hızlı değişir (örnek sayılar karar kaydında): aramayı yarıya indirmek az kazandırır; 1,0'a yaklaşmak ya bir avuç adaya ya da daha uzun veriye bağlıdır. Ön eleme, tasarımın kendi güç hesabıyla, medyan adayda hem %80 güçle görülebilen en küçük net Sharpe'ı hem de 1,0'ı yakalama olasılığını yazar. Bu olasılık %50'nin altındaysa (gerçek Sharpe'ı 1,0 olan bir strateji bile testi beklenen sonuçla geçemiyorsa) durulur ve birlikte karar verilir: arama daraltılır, teoriye kayılır, veri beklenir ya da fikir ön elemede bırakılır. Yine de sürdürülürse bu büyüklükte bir etkinin bu ailede neden makul olduğu ve örneklemin bu aile için harcanacağı yazılır. Örneklem bölmesi (keşif ve doğrulama) bu hesaptan sonra kesinleşir. *Neden:* 1,0'ı göremeyen tasarım büyük olasılıkla "güç yetmedi" ile biter ve örneklemi o aile için harcar; ölçmeden seçilen bölme kör olabilir. Durak %80'de değil %50'de: arada kalan tasarım 1,0'ı çoğu zaman yine görür ve orada durmak rutin onaya dönüşür.
- **Dağılım haritası.** Yönsüz ayak izi (oynaklık, hacim, uç hareket ve spread'in gün tipine göre gün içi profilden sapması) nereye bakılacağını söyler, kanıt değildir. Madencilikte keşif denemesidir. Teoride mekanizma halkasını doğrulamak için kullanılırsa, getiriye dokunmuyorsa ve ön kayıtta önceden yazılmışsa ön eleme sayılır. Ayak izine bakıp hipotezi değiştirmek yeni bir seçimdir. Madencilikte belgeli bir olaya düşen ayak izi aday sayılmaz ama atılmaz: teori notu olarak kaydedilir (§2) ve teoride ilgili [Ç] halkasını doğrulayan kanıt olarak kullanılabilir; yönsüz olduğu için deneme sayılmaz. *Neden:* Yönü günden güne değişen zorunlu akışlar ortalama getiride görünmez, dağılımda iz bırakır.
- **Holdout.** Holdout'a bir kez bakılır ve varyant seçmek için kullanılmaz. Holdout kötü çıkarsa ne yapılacağı, ona bakmadan önce yazılır. Holdout'a ikinci kez bakılırsa bu bir felaket değildir, ama o veri artık bu girişim için holdout değildir. Yeni bir temiz test gerekir; en temizi, henüz oluşmamış veridir. Başka girişimlerde yeniden kullanımı §2'de. Holdout'ta anlamlılık aranmaz; anlamlılık örneklem içinde, deneme sayısıyla düzeltilerek aranır. Holdout'un ölçütü önceden sayıyla yazılmış bir alt tabandır (ör. 2 yıllık holdout'ta net Sharpe ≥ 0,5); yanına edge'i olmayan bir stratejinin ve gerçek Sharpe'ı 1,0 olan bir stratejinin onu geçme olasılığı yazılır. *Neden:* Veriyi gören araştırmacı seçimini ona göre yapar. Eski projelerde holdout 10–12 kez açıldı. Kısa holdout'ta anlamlılık şartı gerçek bir stratejiyi kabaca yarı yarıya öldürür; "anlamlı düşüş yok" testi ise neredeyse her şeyi geçirir.
- **Canlı, bırakma ve büyütme.** GO, sistemin küçük bir hesapta (ucuz prop hesabı) canlı çalışmaya başlamasıdır. Bırakma ve büyütme kuralları canlıdan önce yazılır. Bırakma, canlı sonucun işlem yapmaya değer en küçük etkiden (net Sharpe 1,0; makale rakamı, örneklem içi ya da holdout tahmini değil) anlamlı biçimde kötü olmasıyla tetiklenir; "canlıda henüz anlamlı değil" bırakma sebebi değildir. Yüksek bir beklentiden 1,0'ın üstünde kalan düşüş bırakma değil dolum, maliyet ve aşınma incelemesi sebebidir. Bırakma testi önceden yazılmış kontrol anlarında yapılır; birden çok an varsa toplam yanlış bırakma olasılığı birlikte hesaplanır. Ara bakışlar bırakma kararı doğurmaz (dolum denetimi ve hesap riski ayrıdır). Büyütme, birikmiş kanıt önceden yazılmış eşiği geçtikçe kademeli yapılır. Dolum ve ücretler canlıda maliyet varsayımıyla karşılaştırılır. Canlıdaki ilk kontrol kaymadır: ilk birkaç işlemde (sayısı önceden yazılır) dolum fiyatı sinyal anındaki kotasyonla işlem işlem karşılaştırılır; ortalama kayma 0,5 kaymasını aşarsa strateji durdurulur. Bu kontrol kâra ve zarara değil yalnızca kaymaya bakar. Sınır 1,0 değil 0,5'tir: 1,0 aramanın hedefidir, GO'nun şartı değildir; 0,5–1,0 arası bir sistem portföyde işe yarar, altı çalıştırmaya değmez (kullanıcı kararı). Prop hesabının düşüş limiti hesap riskidir, stratejiyi bırakma kararı değildir. İleri test, canlı izlemenin kendisidir. *Neden:* Gerçek Sharpe'ı 1,0 olan bir strateji bile bir yıl sonunda büyük olasılıkla henüz anlamlı değildir; anlamlılığı beklemek iyi stratejileri yıllarca bekletir. Referans sabit 1,0'dır, çünkü örneklem içi tahmin seçimle şişer, iki yıllık holdout tahmini ise iki yönde gürültülüdür: yüksek gelirse iyi stratejiyi erken bıraktırır, düşük gelirse edge'siz stratejiyi geç yakalatır. Bedeli bilinerek kabul edildi (K007): 1,0 vaat eden ama edge'i olmayan bir strateji bu kuralla 1 yılda ~%26, 2 yılda ~%41 olasılıkla yakalanır; beklenen zararı maliyet ve prop ücretiyle sınırlıdır, asıl bedeli zamandır.
- **Anlamlılık deneme sayısıyla birlikte değerlendirilir.** Sharpe; süre, deneme sayısı ve girişim sırası olmadan raporlanmaz. Hesaplarda n, satır sayısı değil etkin bağımsız gözlem sayısıdır; örtüşen pencereler ve az sayıda olay bu sayıyı düşürür. Eşik değerleri gerçek arama genişliğine, deneme sayısına ve girişim sırasına göre birlikte belirlenir. Girişim sayısına bölen otomatik bir düzeltme yoktur: sahte GO payını girişim sayısı değil, teste giren fikirlerin kalitesi belirler. Bunun yerine GO raporu, edge'siz bir stratejinin bütün süzgeçlerden şansla geçme olasılığını (p; aynı veriyi paylaşan süzgeçlerin olasılıkları çarpılmaz, birlikte simüle edilir), evrende beklenen sahte GO sayısını (teste giren girişim × p) ve en az bir sahte GO olasılığını yazar. Bir evrende teste giren ve GO almayan her 10 girişimde konsey toplanır (her girişim bir sayılır; adayları kendi aile düzeltmesindedir) ve "etki yok" ile "güç yetmedi" dağılımına bakar: eşik sıkılaştırılır, evren değiştirilir ya da çoğu "güç yetmedi" ise tasarım ve veri uzunluğu ele alınır. *Neden:* ardışık başarısızlık, o evrende fikir kalitesinin düşük olduğunun işaretidir; otomatik düzeltme ise ilk iyi fikirleri de öldürür. Yöntemler: [M01], [M08], [K_ARONSON], [V_OxNcA6RO_ZE].
- **Karşılaştırma.** Her sonuç, testten önce yazılmış bir karşılaştırmaya göre değerlendirilir. Teori temelli girişimde bu bir negatif kontroldür: etkinin olmaması gereken yer ve zaman. Veri madenciliğinde boş (null) dağılımdır: rastgele giriş ya da permütasyon. *Neden:* Bazsız bir sonuç, neyin sonucu olduğunu söylemez.
- **Deneme bütçesi.** Her girişim bağımsız bir deneme bütçesiyle başlar. Bütçe bir istatistik referansıdır, kota değildir. Bütçe fazla diye bol deneme yapılmaz, az diye ajan kendini kısıtlamaz. Kural belirlendikten sonra yeni bir arama açmak birlikte verilen bir karardır.

### 4.4 Oturumlar arası hafıza

Deneme sayısı ve kararlar dosyada yaşar, ajanın hafızasında değil (§2'deki üç dosya). *Neden:* Eski projelerde deneme sayısı sonradan tahmin edildi ve her yeni sohbette yeniden hatırlatılmak zorunda kalındı.

- Deneme, çalıştırılmadan **önce** deftere yazılır. "Hızlıca baktım" denemeleri ve raporlanmayan denemeler de dahildir.
- **Sayılar iki katmanda tutulur.** Denemeler girişim düzeyinde, girişimler veri evreni düzeyinde. Mekanizmaları yeterince farklı olan girişimler birbirine deneme sayısı aktarmaz; aynı ya da çok benzer şeyleri test edenler tamamen ya da kısmen aktarır. Aktarılan şey çoklu test yüküdür: tek denemede çok aday sınandıysa (ör. bir ızgara) birim deneme değil aday sayısıdır. Aktarımdan kaçmak için açılmamış holdout dönemi yeni girişimin örneklem içi yapılmaz: gücü düşüktür ve evrenin temiz denetimini harcar; aktarılmak istenmiyorsa karar girişim açıldıktan sonra oluşan veriye bırakılır. Ama girişim sayısı her zaman tutulur. *Neden:* 10 girişimden sonra bulunan bir sonuç ile 100 girişimden sonra bulunan aynı sonucun şans olma olasılığı farklıdır.
- Sonucu değiştirebilecek veri işleme seçimleri karar günlüğüne yazılır: sürekli kontrat ayarı, roll tarihi, uç değer, boşluk doldurma. *Neden:* Sonraki ajan aynı sonucu yeniden üretebilmelidir.

### 4.5 Raporlama ve kale direğini oynatma

- **Önce yazılır.** Başarı ölçütü, eşik, karşılaştırma bazı ve bırakma koşulu sonuçtan önce yazılır. Eşikler kesin ve değişmez değildir; potansiyeli olan bir şeyi kendi elimizle öldürmek istemeyiz. Ama sonuç görüldükten sonra yapılan her değişiklik birlikte karar verilerek yapılır ve "sonradan" etiketiyle kayda geçer. Bu kural ajanı da kullanıcıyı da bağlar.
- **Rapor dürüsttür.** Önce zayıflıkları, sonra hükmü verir. Kanıtı, varsayımı ve bilinmeyeni ayırır. "Kesin", "hatasız" ya da "N/N test geçti" gibi dil kullanmaz. Olumsuz sonucu yumuşatmaz; olumsuz sonuç da bir çıktıdır. *Neden:* Eski projelerde 12'den fazla rapor aşırı kesin dil kullandı ve olumsuz sonuçlar nötr cümlelere çevrildi.
- **Raporda bulunması gerekenler:** deneme sayısı ve girişim sırası, süre, etkin gözlem sayısı, ortalamanın yanında medyan, ve kâr birkaç işleme yığılıyorsa o işlemler çıkarılmış sonuç.

## 5. Birlikte karar verilen anlar

Yoruma açık bir karar ne ajan ne de kullanıcı tarafından tek başına verilir. Bu anlarda ajan durur, görüşünü gerekçesiyle sunar, karar birlikte verilir ve karar günlüğüne yazılır:

1. Hipotez ya da teori seçimi
2. Yeni bir girişim açmak; önceki girişimlere benzerlik ve deneme sayısının aktarılması
3. Eşiklerin ve karşılaştırma bazının belirlenmesi ya da sonradan değiştirilmesi
4. Bir aracın ya da kuralın duruma uymaması
5. Holdout'a bakmak
6. Ön elemeden geçemeyen bir fikre geri dönmek
7. GO (şartlı ya da gerçek), bırakma ya da devam kararı

Bu anlarda konsey toplanır (§1); bağımsız görüşler araçla (`cekirdek/konsey.py`) alınır. Görüşler, özellikle ayrılıklar, model adı ve sürümüyle karar günlüğüne girer. İkinci model dosya okur ama değiştiremez; ham ve kilitli veriyi okuyamaz. Yaptığı web aramaları ve okuduğu sayfalar kayda geçer.

Bu listenin dışındaki kararlarda ajan ilerler ve ne yaptığını raporlar; küçük bir belirsizlik ya da yan etki durma sebebi değildir. Gerçekten takılırsa danışır. Başka bir ajanın uyarısı, eski bir not ya da kendi eski planı kontrol edilecek bilgidir, kural değildir.

---

## Şablon

- **Ön kayıt:** `OnKayit_Sablonu.md`. Her girişimin başında, sonuç verisine bakmadan doldurulur.
- **Diğer dosyalar:** Deneme defteri, karar günlüğü ve girişim listesinin biçimi ilk girişimde birlikte belirlenir, şimdiden kalıp konmaz.
- **Mekanizma soruları:** §4.2'de.

## Değişiklik günlüğü

- **v2.25 (2026-12-24):** Kullanıcı kararı; konseye götürülmedi. §1: Neon'un limiti dolduğunda, kullanıcı onaylarsa aynı işleri bağımsız bir Opus ajanı yapar. Araçlar değişmedi; hiçbir araç Neon kaydını şart koşmuyor.
- **v2.24 (2026-12-24):** Kullanıcı kararı; konseye götürülmedi. §2 Eşzamanlılık: bir veri evreninde aynı anda tek girişim yürür, ortak veri kullanmayan farklı evrenler yan yana yürüyebilir. Önceki metin yalnızca aynı girişimde iki oturumu yasaklıyordu; "girişimler sırayla" kararı belgede değil ajan hafızasındaydı ve bütün evrenleri kapsıyordu.
- **v2.23 (2026-12-22):** Kullanıcı kararı; konseye götürülmedi. §5'in son paragrafı: liste dışında ajan ilerler ve raporlar; başka ajanın uyarısı, eski not ve eski plan kural değil, kontrol edilecek bilgidir. Önceki metin fazla sormayı teşvik ediyordu; Opus 5.6 gereğinden temkinli davranabiliyor ve başka ajanın uyarısını kural sayabiliyor (Anthropic'in Opus 5.6 yönlendirme rehberi).
- Eski sürümler (v0–v2.22): `Metodoloji_KararKaydi.md`, G bölümü.
