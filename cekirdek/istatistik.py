"""İstatistik araçları (Metodoloji §4.3). Yöntemler: [M01], [M08], [K_ARONSON].

Bütün Sharpe değerleri DÖNEM BAŞINA (yıllıklandırılmamış) hesaplanır; yıllıklandırma
yalnızca raporlamada yapılır. Formüllerin kaynağı:
- PSR: Bailey & López de Prado (2012), "The Sharpe Ratio Efficient Frontier".
- Beklenen en yüksek Sharpe ve DSR: Bailey & López de Prado (2014), "The Deflated
  Sharpe Ratio". Kurtosis normal = 3 (fazlalık değil).

Bağımlı gözlemler: PSR'deki n, satır sayısı değil ETKİN gözlem sayısıdır (Metodoloji
§4.3). Otokorelasyonlu ya da örtüşen pencereli getiride ham n ile PSR/DSR yanlış
pozitif üretir; bu yüzden `ozet` her zaman etkin n kullanır.

DSR, denemeler arası Sharpe varyansını ister. Varsayılan bir değer bilerek yok:
defterde saklanan getiri serilerinden `denemeler_arasi_sr_varyansi` ile hesaplanır.

Bu araçlar eşik koymaz; eşik arama genişliğine, deneme sayısına ve girişim sırasına
göre birlikte belirlenir.

Güç ve eşik kalibrasyonu (Faz 0.5, FazDemo pürüzü: her girişimde elle simülasyon):
- `esik_z`: tek yönlü eşik α/u (u: bölen; deneme ya da aday sayısı).
- `gerekli_n` / `mde_sr`: ortalaması sıfırdan büyük mü testinde güç (t = SR·√n
  yaklaşımı). İleri testin ve şartlı GO döneminin süresi buradan.
- `gorme_olasiligi`: eldeki yıl ve aday sayısıyla belli bir yıllık Sharpe'ı görme olasılığı.
- `seyrelme_carpani`: etkiden kaba bir ızgara t'yi √(etki/hücre) kadar küçültür
  (Metodoloji §4.3 güç varsayımı).
- `kalibre`: herhangi bir istatistiği, sonucu bilinen sentetik veride sınar
  (kenarsızda yanlış pozitif oranı, kenarlıda güç). Yığılmış etki gibi analitik
  formülü olmayan biçimler buradan.
- `kantil_guven_araligi`: gürültü eşiğinin (null kantili) kaç karıştırmayla ne kadar
  belirsiz olduğu; sınırdaki durum için.
- `suzgec_carpimi`: ardışık bağımsız (ayrı verideki) süzgeçlerden şans eseri geçme olasılığı.

Izgara ve eksen gücü (Faz 0.6, Metodoloji §4.3 güç varsayımı; gerekçe karar kaydı E):
- `izgara_gucu`: işlem yapılabilir en küçük etki (brüt karşılığı; keşif gücü) varsayılan biçimde
  (yığılmış, gürültüyle orantılı, eşit yayılmış) olsaydı, her aday ızgara adımı ve gün
  ekseni seçimiyle yakalanma olasılığı. Eşik `esik_z` ile hücre sayısına göre, güç ve
  yanlış pozitif oranı `kalibre` ile. %80'i koruyan en ince adımı önerir.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

EULER = 0.5772156649015329


def _temiz(r) -> np.ndarray:
    r = np.asarray(r, dtype=float)
    return r[~np.isnan(r)]


def sharpe(r) -> float:
    r = _temiz(r)
    s = r.std(ddof=1)
    return float(r.mean() / s) if s > 0 else np.nan


def psr(r, sr_esik: float = 0.0, n: float | None = None) -> float:
    """Olasılıksal Sharpe: gerçek Sharpe'ın sr_esik'ten büyük olma olasılığı.

    n: kullanılacak gözlem sayısı. Verilmezse satır sayısı kullanılır; bu yalnızca
    gözlemler bağımsızsa doğrudur. Bağımlı gözlemde etkin_n verilmelidir.
    """
    r = _temiz(r)
    n_kul = len(r) if n is None else float(n)
    if n_kul <= 1:
        return np.nan
    sr = sharpe(r)
    g3 = stats.skew(r)
    g4 = stats.kurtosis(r, fisher=False)
    payda = np.sqrt(max(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2, 1e-12))
    return float(stats.norm.cdf((sr - sr_esik) * np.sqrt(n_kul - 1) / payda))


def beklenen_max_sharpe(n_deneme: int, sr_varyans: float) -> float:
    """N bağımsız becerisiz denemenin en iyisinin beklenen Sharpe'ı (dönem başına).

    sr_varyans: denemeler arasındaki Sharpe tahminlerinin varyansı.
    """
    if n_deneme < 2:
        return 0.0
    z1 = stats.norm.ppf(1 - 1 / n_deneme)
    z2 = stats.norm.ppf(1 - 1 / (n_deneme * np.e))
    return float(np.sqrt(sr_varyans) * ((1 - EULER) * z1 + EULER * z2))


def denemeler_arasi_sr_varyansi(seriler) -> float:
    """Denemelerin (dönem başına) Sharpe'larının varyansı. En az iki seri gerekir."""
    srs = [sharpe(s) for s in seriler]
    srs = [s for s in srs if np.isfinite(s)]
    if len(srs) < 2:
        raise ValueError("Denemeler arası varyans için en az iki geçerli seri gerekir. "
                         "Tek deneme varsa varyans bilinçli bir varsayımla verilir ve "
                         "raporda yazılır (ör. becerisiz deneme için 1/(T-1)).")
    return float(np.var(srs, ddof=1))


def dsr(r, n_deneme: int, sr_varyans: float, n: float | None = None) -> float:
    """Şişirilmiş (deflated) Sharpe: seçilen denemenin, N denemenin şans eseri en
    iyisinden daha iyi olma olasılığı. n: etkin gözlem sayısı (bkz. psr)."""
    return psr(r, beklenen_max_sharpe(n_deneme, sr_varyans), n=n)


def etkin_n(r, ortusme: int = 1, max_gecikme: int | None = None) -> float:
    """Etkin bağımsız gözlem sayısı: n / (1 + 2 Σ w_k ρ_k).

    ortusme > 1: getiriler `ortusme` uzunluklu örtüşen pencerelerden geliyor demektir.
      Otokorelasyon ortusme-1 gecikmeye kadar yapısal olarak vardır; bu durumda kesik
      (ağırlıksız, w_k = 1) çekirdek k = 1..ortusme-1 için kullanılır. Bartlett
      ağırlıkları bu yapıyı küçümser ve n'yi şişirir.
    ortusme = 1: Bartlett ağırlıkları w_k = 1 - k/(L+1). L, Newey-West kuralı ile
      Andrews (1991) AR(1) eklenti kuralının büyüğüdür (ya da max_gecikme). Andrews
      kuralı kalıcı otokorelasyonda gecikmeyi uzatır; Newey-West tek başına φ≈0.8'de
      n'yi yaklaşık iki kat şişiriyordu (ikinci denetim, 14.12.2026).
    Toplam negatifse payda 1'e kırpılır (n şişirilmez). Sonuç n'yi aşamaz.
    """
    r = _temiz(r)
    n = len(r)
    x = r - r.mean()
    v = np.dot(x, x) / n
    if v == 0 or n < 3:
        return float(n)
    if ortusme > 1:
        L = max_gecikme or (ortusme - 1)
        agirlik = lambda k: 1.0
    else:
        if max_gecikme:
            L = max_gecikme
        else:
            nw = int(np.floor(4 * (n / 100) ** (2 / 9)))
            rho = float(np.clip(np.dot(x[:-1], x[1:]) / np.dot(x, x), -0.97, 0.97))
            alfa = 4 * rho ** 2 / ((1 - rho) ** 2 * (1 + rho) ** 2)
            andrews = int(np.ceil(1.1447 * (alfa * n) ** (1 / 3)))
            L = max(nw, andrews)
        agirlik = lambda k: 1 - k / (L + 1)
    L = min(L, n - 2)
    toplam = 0.0
    for k in range(1, L + 1):
        rho = np.dot(x[:-k], x[k:]) / n / v
        toplam += agirlik(k) * rho
    return float(min(n, n / max(1 + 2 * toplam, 1.0)))


def ortusen_pencere_n(n: int, pencere: int) -> float:
    """h uzunluklu örtüşen pencerelerle n gözlem ≈ n/h bağımsız gözlem."""
    return n / pencere


def permutasyon_testi(getiri, pozisyon, n_perm: int = 2000, seed: int | None = None,
                      yontem: str = "dairesel") -> dict:
    """Sinyalin getiriyle hizasını bozarak boş dağılım kurar.

    istatistik: ortalama(pozisyon * getiri).
    yontem='dairesel': pozisyon serisi rastgele miktarda dairesel kaydırılır; pozisyonun
    kendi otokorelasyonunu ve yön oranını korur (karıştırmaya göre daha dürüst null).
    yontem='karistir': pozisyon sırası tamamen karıştırılır (bağımsız işlemler için).
    p = (1 + #{null >= gözlenen}) / (1 + n_perm), tek yönlü.

    Yorum tuzağı: bu test ZAMANLAMA becerisini sınar. Hep aynı yönde duran (sabit
    pozisyon) ya da çoğunlukla aynı yönde duran bir strateji drift'i alsa da null'u
    geçemez (sabit pozisyonda p = 1). Drift'in kendisi ayrı bir soru olarak sınanır.
    Dairesel yöntem güçlü otokorelasyonda da yanlış pozitif üretebilir (sentetik
    testte ~%8); sonuç etkin n ve negatif kontrolle birlikte okunur.
    """
    g = np.asarray(getiri, dtype=float)
    p = np.asarray(pozisyon, dtype=float)
    m = ~(np.isnan(g) | np.isnan(p))
    g, p = g[m], p[m]
    rng = np.random.default_rng(seed)
    gozlenen = float(np.mean(p * g))
    n = len(g)
    null = np.empty(n_perm)
    for i in range(n_perm):
        if yontem == "dairesel":
            q = np.roll(p, rng.integers(1, n))
        elif yontem == "karistir":
            q = rng.permutation(p)
        else:
            raise ValueError("yontem: dairesel | karistir")
        null[i] = np.mean(q * g)
    return {"istatistik": gozlenen, "p": float((1 + (null >= gozlenen).sum()) / (1 + n_perm)),
            "null_ort": float(null.mean()), "null_std": float(null.std())}


def ozet(r, n_deneme: int, girisim_sirasi: int, yillik_carpan: float, sr_varyans: float,
         ortusme: int, uc_islem_cikar: int = 5) -> dict:
    """Raporda bulunması gerekenler (Metodoloji §4.5) için tek tablo.

    PSR ve DSR etkin n ile hesaplanır. sr_varyans: denemeler arası Sharpe varyansı
    (denemeler_arasi_sr_varyansi). ortusme: getiriler örtüşen pencereden geliyorsa
    pencere uzunluğu, gelmiyorsa 1. Varsayılanı bilerek yok: unutulursa etkin n
    sessizce şişer.
    yillik_carpan: r'de yılda kaç gözlem (satır) olduğu; örtüşen gözlemler dahil. Yıllık
    Sharpe bağımlılığa göre düzeltilir: dönem Sharpe'ı × √(yillik_carpan × etkin n / gözlem).
    Düzeltme olmadan 20 günlük örtüşen pencerede gerçek 1,0 yaklaşık 4,5 görünür.
    """
    r = pd.Series(r).dropna()
    n_e = etkin_n(r.values, ortusme=ortusme)
    sonuc = {
        "gozlem": len(r),
        "etkin_n": round(n_e, 1),
        "ortalama": float(r.mean()),
        "medyan": float(r.median()),
        "sharpe_donem": sharpe(r.values),
        "sharpe_yillik": sharpe(r.values) * np.sqrt(yillik_carpan * n_e / max(len(r), 1)),
        "psr_0": psr(r.values, n=n_e),
        "dsr": dsr(r.values, n_deneme, sr_varyans, n=n_e),
        "deneme_sayisi": n_deneme,
        "sr_varyans": sr_varyans,
        "girisim_sirasi": girisim_sirasi,
    }
    if len(r) > 2 * uc_islem_cikar:
        kirpik = r.drop(r.sort_values().index[-uc_islem_cikar:])
        sonuc[f"en_iyi_{uc_islem_cikar}_cikarilmis_ortalama"] = float(kirpik.mean())
    else:
        sonuc["uc_islem_cikarma"] = f"yapılmadı: {len(r)} gözlem, 2×{uc_islem_cikar}'ten az"
    return sonuc


# ---------------------------------------------------------------- güç ve eşik

def esik_z(alfa: float = 0.05, u: int = 1) -> float:
    """Tek yönlü z (≈ t) eşiği, anlamlılık düzeyi α/u. u: bölen (deneme ya da aday sayısı).
    Yeniden kullanılan holdout'ta eşik ya da taban girişim sayısına bölünmez (Metodoloji §2)."""
    if not (0 < alfa < 1) or u < 1:
        raise ValueError("0 < alfa < 1 ve u >= 1 olmalı.")
    return float(stats.norm.ppf(1 - alfa / u))


def gerekli_n(sr_donem: float, alfa: float = 0.05, guc: float = 0.8, u: int = 1,
              n_deneme: int = 1) -> float:
    """Dönem başına Sharpe'ı sr_donem olan bir etkiyi tek yönlü α/(u·n_deneme) düzeyinde
    `guc` olasılıkla görmek için gereken bağımsız gözlem sayısı: ((z + z_güç) / SR)².
    Karar testinin gücüdür (net Sharpe; Metodoloji §4.3); izgara_gucu keşif gücüdür.
    n_deneme: deneme bütçesi; eşik Bonferroni ile yükselir. Bağımsız denemeler için
    yaklaşımdır; denemeler birbirine çok benziyorsa (DSR'deki gibi) fazla sıkıdır.
    Yıllık Sharpe S için n yıl cinsinden ((z + z_güç) / S)²'dir: işlem sıklığı sadeleşir.
    Örtüşen ya da otokorelasyonlu gözlemde bu sayı ETKİN n'dir (etkin_n). Normal
    yaklaşımdır: n küçükken (≈ 30'un altı) t testinin gerçek gücü biraz düşük kalır
    (SR = 0,5, n = 25'te ≈ 0,78); orada `kalibre` ile doğrula."""
    if sr_donem <= 0 or n_deneme < 1:
        raise ValueError("sr_donem pozitif ve n_deneme >= 1 olmalı.")
    return float(((esik_z(alfa, u * n_deneme) + stats.norm.ppf(guc)) / sr_donem) ** 2)


def mde_sr(n: float, alfa: float = 0.05, guc: float = 0.8, u: int = 1,
           n_deneme: int = 1) -> float:
    """n bağımsız gözlemle `guc` olasılıkla görülebilen en küçük dönem başına Sharpe
    (eşik ve n_deneme: gerekli_n)."""
    if n <= 0 or n_deneme < 1:
        raise ValueError("n pozitif ve n_deneme >= 1 olmalı.")
    return float((esik_z(alfa, u * n_deneme) + stats.norm.ppf(guc)) / np.sqrt(n))


def gorme_olasiligi(sr_yillik: float, yil: float, n_deneme: int, iki_yonlu: bool,
                    alfa: float = 0.05) -> float:
    """Gerçek yıllık net Sharpe'ı sr_yillik olan bir etkinin `yil` yıllık veride karar
    testini geçme olasılığı. Ön elemedeki %50 durağı bununla hesaplanır (Metodoloji §4.3).
    Eşik gerekli_n ile aynıdır (Bonferroni, α/n_deneme). iki_yonlu: yön önceden
    belirlenmemişse True; eşik α/(2·n_deneme) olur ve yalnızca doğru yöndeki geçiş sayılır.
    gerekli_n ve mde_sr'nin iki yönlü karşılığı için n_deneme iki katı verilir."""
    if yil <= 0 or n_deneme < 1:
        raise ValueError("yil pozitif ve n_deneme >= 1 olmalı.")
    e = esik_z(alfa, n_deneme * (2 if iki_yonlu else 1))
    return float(stats.norm.cdf(sr_yillik * np.sqrt(yil) - e))


def seyrelme_carpani(etki_suresi: float, hucre_suresi: float) -> float:
    """Toplam hareketi `etki_suresi` içinde düzgün gerçekleşen bir etki, `hucre_suresi`
    uzunluklu tek bir hücrede ölçülürse t istatistiği, etkiyle aynı uzunluktaki hücreye
    göre bu çarpanla küçülür: √(kısa/uzun). Hücre uzunsa sinyal aynı kalır, gürültü √süre
    ile büyür; hücre kısaysa sinyal süreyle, gürültü √süreyle küçülür. Birimler aynı olmalı."""
    if etki_suresi <= 0 or hucre_suresi <= 0:
        raise ValueError("süreler pozitif olmalı.")
    return float(np.sqrt(min(etki_suresi, hucre_suresi) / max(etki_suresi, hucre_suresi)))


def kalibre(istatistik, uret_null, uret_etkili=None, esik: float | None = None,
            alfa: float = 0.05, n_sim: int = 1000, seed: int | None = None) -> dict:
    """Bir karar istatistiğini sonucu bilinen sentetik veride sınar (Metodoloji §4.1
    "testlerin testi").

    istatistik(x) -> float; uret_null(rng) -> x (etkisiz veri); uret_etkili(rng) -> x
    (varsayılan biçimdeki etkiyle veri). esik verilmezse null dağılımının 1-α kantili
    kullanılır. Döner: esik, yanlis_pozitif (null'da esik'i geçme oranı), guc (etkilide),
    ve eşiğin kendi belirsizliği (esik_ci, yalnızca esik null'dan kestirildiyse).
    """
    rng = np.random.default_rng(seed)
    uret = lambda: np.array([istatistik(uret_null(rng)) for _ in range(n_sim)], dtype=float)
    null = uret()
    sonuc: dict = {"n_sim": n_sim}
    if esik is None:
        esik = float(np.quantile(null, 1 - alfa))
        sonuc["esik_ci"] = kantil_guven_araligi(null, 1 - alfa)
        null = uret()  # eşiği kestiren örneklemde oran tanım gereği ≈ α olurdu (2. denetim)
    sonuc["esik"] = float(esik)
    sonuc["yanlis_pozitif"] = float(np.mean(null >= esik))
    if uret_etkili is not None:
        etkili = np.array([istatistik(uret_etkili(rng)) for _ in range(n_sim)], dtype=float)
        sonuc["guc"] = float(np.mean(etkili >= esik))
    return sonuc


def kantil_guven_araligi(degerler, q: float, guven: float = 0.95) -> tuple[float, float]:
    """Örneklem kantilinin dağılımdan bağımsız güven aralığı (sıra istatistikleri,
    binom). Ör. 200 karıştırmadan kestirilen %90'lık gürültü eşiğinin ne kadar oynak
    olduğunu söyler; gözlenen tepe bu aralığın içindeyse sonuç sınırdadır."""
    x = np.sort(_temiz(degerler))
    n = len(x)
    if n < 2 or not (0 < q < 1):
        raise ValueError("en az iki değer ve 0 < q < 1 gerekir.")
    a = (1 - guven) / 2
    alt = int(stats.binom.ppf(a, n, q))          # 1 tabanlı alt sıra
    ust = int(stats.binom.ppf(1 - a, n, q)) + 1  # 1 tabanlı üst sıra
    # Örneklem kuyruğu yetmiyorsa sınır açık kalır; kırpmak aralığı sessizce daraltırdı
    # (2. denetim: n=20, q=0,99'da kapsama 0,17'ye düşüyordu).
    lo = float(x[alt - 1]) if alt >= 1 else -np.inf
    hi = float(x[ust - 1]) if ust <= n else np.inf
    return lo, hi


def suzgec_carpimi(oranlar) -> float:
    """Bağımsız ardışık süzgeçlerin (keşif, doğrulama, holdout, ileri test) her birini
    şans eseri geçme olasılıklarının çarpımı: hepsinden şans eseri geçme olasılığı.
    Yalnızca ayrı verideki süzgeçler için (ör. örneklem içi ve holdout). Aynı veriyi paylaşan
    süzgeçler pozitif bağımlıdır ve çarpım şansla geçmeyi olduğundan küçük gösterir (Demo2/04:
    0,012 yazıldı, gerçeği ~0,048); onlar birlikte simüle edilir (Metodoloji §4.3, v2.14)."""
    p = 1.0
    for o in oranlar:
        if not (0 <= o <= 1):
            raise ValueError("oranlar 0 ile 1 arasında olmalı.")
        p *= o
    return float(p)


# ---------------------------------------------------------------- ızgara ve eksen gücü

BICIMLER = ("yigilmis", "orantili", "yayilmis")


def _hucre_ortalamasi(bicim: str, etki: float, var_kum: np.ndarray, sinir: np.ndarray,
                      bas: int, bit: int) -> np.ndarray:
    """Her hücrede, etkinin görüldüğü bir günde beklenen toplam hareket.

    yigilmis / yayilmis: etki [bas, bit) içinde dakikaya eşit bölünür; hücre örtüşen payı
      alır (doğrusal birikim). İkisinin farkı yalnızca süredir.
    orantili: hücredeki etki, örtüşen parçanın gürültüsüyle orantılıdır:
      etki × σ(örtüşme) / σ(bölge). Bölgenin içindeki her hücrenin sinyal/gürültüsü aynıdır
      (eski ön eleme kuralının örtük varsayımı; karar kaydı E, tablo). Toplanabilir değildir:
      bölgeyi K hücreye bölmek her hücreye tam sinyal/gürültü verir ama hücre başına etki
      √(1/K)'ya düşer. Bu yüzden izgara_gucu ince hücreleri maliyet koşuluyla eler.
    """
    lo = np.maximum(sinir[:-1], bas)
    hi = np.maximum(np.minimum(sinir[1:], bit), lo)
    if bicim == "orantili":
        return etki * np.sqrt((var_kum[hi] - var_kum[lo]) / (var_kum[bit] - var_kum[bas]))
    return etki * (hi - lo) / (bit - bas)


def izgara_gucu(etki: float, bicim: str, sigma_dk, n_gun: float, adimlar, sure: int | None = None,
                konum: int | None = None, eksenler: list[dict] | None = None, alfa: float = 0.05,
                iki_yonlu: bool = True, hedef_guc: float = 0.8, maliyet: float | None = None,
                n_sim: int = 1000, seed: int | None = None) -> dict:
    """Izgara adımı ve gün eksenleri için güç simülasyonu (Metodoloji §4.3, karar kaydı E).

    Soru: "Maliyeti karşılayacak büyüklükte bir etki bu biçimde olsaydı, bu ızgarayla
    görebilir miydik?" Bu KEŞİF gücüdür: hücrede brüt hareketin sıfırdan farkı sınanır.
    Karar testinin (holdout öncesi örneklem içi test) gücü net Sharpe ile `gerekli_n` /
    `mde_sr`'den hesaplanır; ikisi karıştırılmaz (Metodoloji §4.3, v2.10). Arama aralığı (ör. 08:30–15:00) `adim` dakikalık bitişik hücrelere
    bölünür; ızgara aralığın başından başlar, son hücre kısa kalabilir. Her hücrede günlük
    toplam hareketin ortalaması günler boyunca t ile sınanır.

    etki: işlem yapılabilir en küçük etkinin brüt karşılığı, sigma_dk ile aynı birimde
      (ör. tick): ölçülebilen maliyet + SR_hedef / √(yıllık işlem) × işlem başına σ
      (SR_hedef yıllık net 1,0; Metodoloji §4.3). `maliyet` ayrıca ve zorunlu olarak
      verilir. Pozitif verilir; yön simetriktir.
    bicim: 'yigilmis' (etki `sure` dakikada; pencere uzayınca sabit kalır),
      'orantili' (gürültüyle aynı hızda büyür; `sure` verilmezse bütün aralık),
      'yayilmis' (bütün aralığa eşit yayılmış eğilim; pencereyle doğru orantılı büyür).
    sigma_dk: arama aralığının her dakikası için günlük gürültünün standart sapması
      (dizi; uzunluğu aralığın dakika sayısı). Gün içi profil (U şekli) buradan girer.
    n_gun: aramadaki gün sayısı (keşif dilimi).
    adimlar: aday ızgara adımları (dakika), ör. [60, 30, 15, 10, 5].
    sure: etkinin süresi (dakika). yigilmis için zorunlu; yayilmis için verilmez.
    konum: etkinin aralık başından itibaren başlangıç dakikası. None ise yeri bilinmiyor
      demektir: her simülasyonda [0, aralık − sure] içinden rastgele seçilir ve güç
      bilinmeyen hizalamaya göre ortalanır. Verilirse (ör. geçmiş bir aramayı yeniden
      incelerken) o hizalama için hesaplanır.
    eksenler: gün ekseni adayları, her biri {'ad', 'kategori', 'etki_payi'} ve isteğe bağlı
      'hedef_payi'. etki_payi: etkinin görüldüğü günlerin payı. hedef_payi: etkinin düştüğü
      kategorinin günlerin içindeki payı (verilmezse 1/kategori, eşit kategoriler).
      - etki_payi ≤ hedef_payi: etki tek kategoride (ör. yalnızca salı: kategori 5,
        etki_payi 0,2; makro günü: kategori 2, hedef_payi 0,05, etki_payi 0,05).
      - etki_payi = 1: etki her gün, her kategoride (eksen yalnızca bedel öder); bu durum
        eşit kategorilerle modellenir.
      Arası (etki birden çok kategoriye ama her güne değil) modellenmez, hata verir.
      Birden çok eksende etki_payi'lar bağımsız kesişim olarak çarpılır (ör. salı ve
      makro günü: 0,2 × 0,05).
      Her eksen açık/kapalı bütün alt kümeler denenir (en çok 4 eksen). Eksen açıksa hücre
      sayısı kategoriyle çarpılır ve hücre başına gün sayısı hedef kategorinin payına iner;
      kapalıysa etki seyrelir (√p; karar kaydı E).
    alfa: aile düzeyinde yanlış pozitif oranı; eşik Bonferroni: esik_z(α/2, hücre) çift
      yönlü, esik_z(α, hücre) tek yönlü; aynı kuyruk olasılığı t(gün − 1) kantiline
      çevrilir.
    maliyet: gidiş-dönüş maliyeti (etkiyle aynı birim); zorunlu (K002, 20.12.2026). Bir satır
      ancak hücrede alınan ortalama etki (etki × eksen payı × hucre_etkisi) maliyeti
      karşılıyorsa işlem yapılabilir sayılır ve seçilebilir (Metodoloji §4.3: "işlem
      yapılabilir en küçük etkiyi yakalayan"). Yoksa ince ızgara, etkinin maliyetin altında
      kalan küçük bir parçasını "yakalayıp" seçilebilirdi (özellikle orantılı biçimde).
      Ölçüt tek hücreye göredir: yığılmış etkide fiilen "adım ≥ etki süresinin
      maliyet/etki katı" demektir. Bitişik hücreleri birleştirerek
      işlem yapılabilecek daha ince bir ızgara bu ölçütle elenir; tablo yine gösterir.
      Orantılı biçimde güç sütunu ince adımda yüksek kalır (her hücrenin sinyal/gürültüsü
      aynı, hücre sayısı arttıkça yakalama şansı artar); orada seçimi maliyet koşulu yapar.

    Yakalama: etkiyle örtüşen hücrelerden en az biri etkinin yönünde eşiği geçer.
    Yanlış pozitif: kenarsız veride herhangi bir hücrenin eşiği geçmesi (`kalibre` bunu
    her satır için ayrıca simüle eder; Bonferroni bağımsız hücrede α'nın hemen altında kalır).

    Model ve sınırları: hücrelerin günlük toplamı normal kabul edilir; t, serbestlik
    derecesi (hücre başına gün − 1) olan merkezsel olmayan t'den çekilir. Bitişik hücreler
    bağımsızdır. Kategoriler eşit değilse boş hücrelerin serbestlik derecesi de hedef
    kategorininki alınır (yaklaşık). Yanlış pozitif sütunu eşikle aynı modelden gelir; yalnızca
    eşiğin aritmetiğini sınar, kalın kuyruk ya da gün içi bağımlılığı göremez. Hücre başına gün sayısı küçükse ya da veri ağır kuyrukluysa sonuç
    `kalibre` ile kendi veri üreticinde doğrulanır. Etkinin olmadığı günlerin karışımından
    gelen ek varyans yok sayılır (küçük etkide ihmal edilebilir). Güç simülasyonla
    kestirilir; n_sim = 1000'de standart hatası ≈ 0,013, %80 sınırındaki satırlarda
    n_sim artırılır.

    Döner: {'tablo': DataFrame (adim, eksenler, hucre, gun_hucre, esik, guc,
    yanlis_pozitif, hucre_etkisi, islem_etkisi, islem_yapilabilir), 'secilen': işlem
    yapılabilir ve gücü hedef_guc'ü geçen en ince adım (eşitse gücü yüksek olan eksen
    seçimi) ya da None, 'varsayim': girdiler}. hucre_etkisi, etkiyle en çok örtüşen
    hücrenin aldığı payın hizalamalar üzerindeki ortalamasıdır; islem_etkisi =
    etki × eksen payı × hucre_etkisi.
    """
    if bicim not in BICIMLER:
        raise ValueError("bicim: " + " | ".join(BICIMLER))
    sig = np.asarray(sigma_dk, dtype=float)
    if sig.ndim != 1 or len(sig) < 1 or not np.all(np.isfinite(sig)) or np.any(sig <= 0):
        raise ValueError("sigma_dk pozitif değerli bir dizi olmalı (aralığın her dakikası için).")
    if etki < 0 or n_gun < 2:
        raise ValueError("etki >= 0 ve n_gun >= 2 olmalı.")
    aralik = len(sig)
    if bicim == "yigilmis" and not sure:
        raise ValueError("yigilmis biçim etkinin süresini (sure) ister.")
    if bicim == "yayilmis":
        if sure is not None or konum is not None:
            raise ValueError("yayilmis biçim bütün aralığa yayılır; sure ve konum verilmez.")
        sure, konum = aralik, 0
    sure = int(sure or aralik)
    if not (1 <= sure <= aralik):
        raise ValueError("sure 1 ile aralık uzunluğu arasında olmalı.")
    if konum is not None and not (0 <= konum <= aralik - sure):
        raise ValueError("konum, etki aralığın içinde kalacak biçimde verilmeli.")
    eksenler = list(eksenler or [])
    if len(eksenler) > 4:
        raise ValueError("En çok 4 eksen: her eksen hücre sayısını katlar.")
    eksen_modeli = []  # (gün çarpanı, etki payı, kopya sayısı) eksen açıkken
    for e in eksenler:
        k_, p_ = int(e["kategori"]), float(e["etki_payi"])
        s_ = e.get("hedef_payi")
        if k_ < 2 or not (0 < p_ <= 1):
            raise ValueError("eksen: kategori >= 2 ve 0 < etki_payi <= 1.")
        if s_ is not None and not (0 < float(s_) < 1):
            raise ValueError("eksen: 0 < hedef_payi < 1.")
        if p_ == 1:
            if s_ is not None and not np.isclose(float(s_), 1 / k_):
                raise ValueError("eksen: etki her gündeyse (etki_payi 1) kategoriler eşit alınır; "
                                 "hedef_payi verilmez.")
            eksen_modeli.append((1 / k_, 1.0, k_))
        else:
            s_ = 1 / k_ if s_ is None else float(s_)
            if p_ > s_ + 1e-12:
                raise ValueError(f"eksen '{e['ad']}': etki_payi ({p_}) hedef kategorinin payını "
                                 f"({s_:.3g}) aşıyor; etki birden çok kategoriye düşüyor. Araç "
                                 "yalnızca tek kategoriyi ya da her günü (etki_payi 1) modeller.")
            eksen_modeli.append((s_, p_ / s_, 1))
    if maliyet is None:
        # K002 (20.12.2026): sessiz "etki / 3" varsayımı kaldırıldı.
        raise ValueError("maliyet verilmeli: ölçülebilen gidiş-dönüş maliyeti, etkiyle aynı "
                         "birimde (Metodoloji §4.3).")
    if maliyet < 0:
        raise ValueError("maliyet >= 0 olmalı.")
    adimlar = sorted({int(a) for a in adimlar}, reverse=True)
    if not adimlar or adimlar[-1] < 1:
        raise ValueError("adimlar pozitif tam sayılar olmalı.")

    var_kum = np.concatenate([[0.0], np.cumsum(sig ** 2)])
    konumlar = np.arange(aralik - sure + 1) if konum is None else np.array([int(konum)])
    satirlar = []
    rng0 = np.random.default_rng(seed)
    for adim in adimlar:
        sinir = np.unique(np.concatenate([np.arange(0, aralik, adim), [aralik]]))
        K = len(sinir) - 1
        sig_h = np.sqrt(var_kum[sinir[1:]] - var_kum[sinir[:-1]])
        mu = np.array([_hucre_ortalamasi(bicim, 1.0, var_kum, sinir, k, k + sure) for k in konumlar])
        hucre_etkisi = float(mu.max(axis=1).mean())
        for i in range(2 ** len(eksenler)):
            ac = [j for j in range(len(eksenler)) if i >> j & 1]
            kapali = [j for j in range(len(eksenler)) if not i >> j & 1]
            M = K * int(np.prod([int(eksenler[j]["kategori"]) for j in ac])) if ac else K
            n_h = n_gun * float(np.prod([eksen_modeli[j][0] for j in ac])) if ac else float(n_gun)
            pay = (float(np.prod([eksen_modeli[j][1] for j in ac]))
                   * float(np.prod([float(eksenler[j]["etki_payi"]) for j in kapali])))
            kopya = int(np.prod([eksen_modeli[j][2] for j in ac])) if ac else 1
            islem_etkisi = etki * pay * hucre_etkisi
            satir = {"adim": adim, "eksenler": ",".join(eksenler[j]["ad"] for j in ac) or "-",
                     "hucre": M, "gun_hucre": n_h, "hucre_etkisi": hucre_etkisi,
                     "islem_etkisi": islem_etkisi,
                     "islem_yapilabilir": bool(islem_etkisi >= maliyet - 1e-12)}
            if n_h < 3:
                satirlar.append({**satir, "esik": np.nan, "guc": np.nan, "yanlis_pozitif": np.nan})
                continue
            df_ = n_h - 1
            # α/M esik_z'den; aynı kuyruk olasılığı t(df) kantiline çevrilir (normal z, az
            # günlü hücrede t'nin kalın kuyruğu yüzünden yanlış pozitifi α'nın üstüne çıkarır).
            z = esik_z(alfa / 2, M) if iki_yonlu else esik_z(alfa, M)
            esik = float(stats.t.isf(stats.norm.sf(z), df_))
            satir["esik"] = esik
            ncp_kat = etki * pay / sig_h * np.sqrt(n_h)  # hücre başına, mu=1 için

            def t_cek(rng, ncp, m):
                return (rng.standard_normal(m) + ncp) / np.sqrt(rng.chisquare(df_, m) / df_)

            def uret_null(rng, M=M):
                return {"t": t_cek(rng, 0.0, M), "hedef": None}

            def uret_etkili(rng, mu=mu, ncp_kat=ncp_kat, kopya=kopya):
                # Etkiyle örtüşen hücreler; etki her gündeyse açık eksenin her kategorisinde
                k = rng.integers(len(mu))
                hedef = mu[k] > 0
                ncp = np.tile((mu[k] * ncp_kat)[hedef], kopya)
                return {"t": t_cek(rng, ncp, len(ncp)), "hedef": True}

            def istatistik(x):
                if x["hedef"] is None:
                    return float(np.max(np.abs(x["t"]) if iki_yonlu else x["t"]))
                return float(np.max(x["t"])) if len(x["t"]) else -np.inf

            k = kalibre(istatistik, uret_null, uret_etkili, esik=esik, n_sim=n_sim,
                        seed=int(rng0.integers(2 ** 31)))
            satirlar.append({**satir, "guc": k["guc"], "yanlis_pozitif": k["yanlis_pozitif"]})
    tablo = pd.DataFrame(satirlar, columns=["adim", "eksenler", "hucre", "gun_hucre", "esik",
                                            "guc", "yanlis_pozitif", "hucre_etkisi",
                                            "islem_etkisi", "islem_yapilabilir"])
    gecen = tablo[(tablo["guc"] >= hedef_guc) & tablo["islem_yapilabilir"]]
    secilen = None
    if len(gecen):
        en_ince = gecen[gecen["adim"] == gecen["adim"].min()]
        secilen = en_ince.sort_values("guc", ascending=False).iloc[0].to_dict()
    return {"tablo": tablo, "secilen": secilen,
            "varsayim": {"etki": etki, "bicim": bicim, "sure": sure, "konum": konum,
                         "aralik": aralik, "n_gun": n_gun, "alfa": alfa, "iki_yonlu": iki_yonlu,
                         "hedef_guc": hedef_guc, "maliyet": maliyet, "n_sim": n_sim,
                         "eksenler": [dict(e) for e in eksenler]}}
