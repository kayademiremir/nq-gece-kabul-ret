"""Kaynak taraması: akademik literatürü iki bağımsız gözle (Claude ve Neon) taramak,
bulunanları araçla doğrulamak ve hepsini kayda geçirmek.

Neden (kullanıcı kararı, 21.12.2026): yeni kaynak gerektiğinde ajanlar genel web
aramasına ya da hafızalarına dayanıyordu. Hafıza en bilinen fikirlere kayıyor (§4.2,
"en olası cevap"), hangi aramanın yapıldığı ve neyin seçildiği kayda geçmiyordu, uydurma
ya da düşük kaliteli yerlerde yayımlanmış kaynak ayıklanamıyordu.

Akış (`python3 -m cekirdek kaynak-neon SORU.md --claude-liste LISTE.json`):
1. Soru ve Claude'un listesi (kendi araması: OpenAlex, SSRN vb.) Neon'dan ÖNCE kayda
   yazılır ve commit'lenir: Claude'un listesi Neon'unkini görmeden kilitlenir. Neon
   kafeste Trade'i göremediği için listeyi de göremez.
2. Neon (agy, accept-edits) bubblewrap kafesinde, Trade'i görmeden, Google'ın
   Scientific Literature eklentisiyle (OpenAlex, arXiv, açık erişimli PDF) anahtar kelime
   araması ve atıf zinciri (ileri ve geri) yapar; TARAMA.md (özet) ve kaynaklar.json
   (yapılandırılmış liste, her aramasıyla) yazar. Kafeste ağ açıktır (eklenti ister).
3. Doğrulama araçla yapılır, ajanlarla değil: her kaynak kimliğiyle (OpenAlex ID, DOI,
   ssrn:N) OpenAlex'te, olmazsa Crossref'te aranır; başlık ve yıl karşılaştırılır.
   Bulunamayan ya da tutmayan kaynak elenir (uydurma kaynak burada takılır). Yayın yeri
   ayrıca değerlendirilir ve zayıfsa işaretlenir, elenmez (aşağıda "Yayın yeri").
4. Birleştirme: iki liste OpenAlex kimliğiyle eşlenir; örtüşme ve Chapman tahmini
   (yakala-yeniden-yakala) yazılır. OpenAlex'te olmayan kaynaklar (çoğunlukla yalnızca
   SSRN'de duranlar) Neon'un erişemediği ayrı bir dilimdir: tahmine girmez.
5. Neon ikinci kez çağrılır (Tur B, hata denetimi): yalnızca Claude'un bulduğu
   kaynaklara bakar, ilgisiz, yanlış sınıflanmış ya da künyesi tutmayan var mı yazar.
   Görüşler birleştirilmez (konseydeki Tur 2 mantığı).
6. Kısa liste kullanıcıyla seçilir; PDF'ler kullanıcı onayıyla indirilir
   (HamKaynaklar/), okuma notu bugünkü biçimde yazılır. Bunlar bu aracın dışında.

Yayın yeri (22.12.2026): bilinen bir kurum serisi ya da çalışma kâğıdı deposu (SERILER)
değilse derginin JUFO derecesine bakılır (Finlandiya Yayın Forumu; dergi ISSN'iyle, açık
API). 1–3 kabul, 0 zayıf, derecesi yoksa "elle bak" diye işaretlenir. Neden JUFO: önceki
ölçüt OpenAlex'in is_core alanıydı ve T001'de SCIRP, IBIMA ve MDPI dergilerini uyarısız
geçirdi. Elle yazılmış bir yayıncı listesi yerine uzman panellerinin güncellenen
derecesi kullanılır. 0 "yağmacı" demek değildir: JUFO, MDPI ve Frontiers dergilerinin
çoğunu 2025'te toptan 0'a indirdi, içlerinde iyi makale olabilir. Zayıf yayın yeri tek
başına eleme sebebi değildir (kullanıcı kararı); T001'de Neon'un talimatı tersini
söylüyordu ve ilgili birkaç çalışma bu yüzden "elendi" yazıldı. JUFO'ya ulaşılamazsa
tarama durmaz, not düşülür.

Kayıt: Kaynaklar/TARAMA.jsonl (hash zinciri, yalnızca araç yazar, kanca korur, git
çapası; `kaynak-dogrula`) ve türetilmiş görünüm Kaynaklar/TARAMA_GUNLUGU.md. Neon'un
indirdiği PDF'ler Trade'e kopyalanmaz (ad, boyut, sha256 kayda girer); çalışma klasörü
silinir.

Sınamalar (21.12.2026, test_konsey_neon.py): kafeste search_web var ama başlık yerine
yönlendirme bağlantısı döndürüyor; URL okuma aracı yok; komutla ağa çıkılıyor; eklenti
başsız çağrıda çalışıyor, OPENALEX_API_KEY'i agy veriyor; Lou-Yan-Zhang (2013) için
Neon'un ve OpenAlex bağlayıcısının sonuçları (DOI, atıf, ilk 5 atıf yapan) birebir aynı.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import KOK, defter, konsey

KAYNAK_KOK = KOK / "Kaynaklar"
KAYIT_ADI = "TARAMA.jsonl"
GUNLUK_ADI = "TARAMA_GUNLUGU.md"
BASLIK = "## Taramalar"
TARAMA_KOK = Path(os.environ.get("TRADE_TARAMA_KOK", str(Path.home() / ".cache" / "trade_tarama")))
YASAK_KOKLER = (Path("/tmp"),)   # kafes /tmp'yi örter; Trade ayrıca yasak
UV = Path.home() / ".local" / "bin" / "uv"
OZET_DOSYASI = "TARAMA.md"
LISTE_DOSYASI = "kaynaklar.json"
DENETIM_DOSYASI = "DENETIM.md"
ZAMAN_ASIMI = 1800     # arama (Tur A); atıf zinciri birkaç tur sürebilir
ZAMAN_ASIMI_B = 900    # hata denetimi (Tur B)
AGY_KIPI = "accept-edits"
KARARLAR = ("aday", "elendi")
BASLIK_ESIGI = 0.85    # normalize başlık benzerliği; altı "uyuşmuyor"
YIL_FARKI = 3          # çalışma kâğıdı ile dergi sürümü arasında olağan fark
# Dergi derecesi aranmadan ciddi sayılan kurum serileri, çalışma kâğıdı depoları ve
# üniversite yayınevi kitapları (yayın yerinin ya da yayımlayan kurumun adında geçen
# parça; küçük harf).
SERILER = ("ssrn", "national bureau of economic research", "nber", "federal reserve",
           "finance and economics discussion series", "staff report", "bank for international settlements",
           "european central bank", "bank of england", "imf", "international monetary fund", "repec",
           "research papers in economics", "arxiv", "cepr", "centre for economic policy research",
           "bank of canada", "reserve bank", "central bank", "bundesbank", "banque de france",
           "banca d'italia", "bank of italy", "bank of japan", "office of financial research",
           "liberty street economics", "feds notes", "current issues in economics and finance",
           "university press ebooks")
OPENALEX = "https://api.openalex.org"
CROSSREF = "https://api.crossref.org"
JUFO = "https://jufo-rest.csc.fi/v1.1"
HTTP_ZAMAN = 30


class TaramaHatasi(defter.DefterHatasi):
    pass


# ---------------------------------------------------------------- liste biçimi

LISTE_BICIMI = """{
  "aramalar": [
    {"yer": "openalex | arxiv | ssrn | crossref | ...", "sorgu": "anahtar kelime ya da 'ileri: W123' / 'geri: W123'",
     "sonuc_sayisi": 0, "not": ""}
  ],
  "kaynaklar": [
    {"kimlik": "W123 | 10.xxxx/yyy | ssrn:1234567", "baslik": "...", "yil": 2013,
     "nasil": "hangi aramadan ya da hangi makalenin atıf zincirinden bulundu",
     "karar": "aday | elendi", "gerekce": "neden aday ya da neden elendi (bir iki cümle)",
     "tam_metin": "okundu | özet | gerekli"}
  ]
}"""


def liste_oku(metin: str, kim: str) -> dict:
    """Liste JSON'unu okur ve biçimini denetler. Eksik alan hata değil, işarettir; kimliği
    ve başlığı olmayan kaynak doğrulanamaz ve öyle kaydedilir."""
    try:
        d = json.loads(metin)
    except ValueError as e:
        raise TaramaHatasi(f"{kim} listesi JSON değil: {e}")
    if not isinstance(d, dict) or not isinstance(d.get("kaynaklar"), list):
        raise TaramaHatasi(f"{kim} listesinde 'kaynaklar' listesi yok. Biçim:\n{LISTE_BICIMI}")
    d.setdefault("aramalar", [])
    if not isinstance(d["aramalar"], list):
        raise TaramaHatasi(f"{kim} listesinde 'aramalar' liste değil.")
    for i, k in enumerate(d["kaynaklar"]):
        if not isinstance(k, dict):
            raise TaramaHatasi(f"{kim} listesinin {i + 1}. kaynağı nesne değil.")
    return d


# ---------------------------------------------------------------- doğrulama

def _normal_baslik(s) -> str:
    """Aksanları atar, küçük harfe çevirir, harf ve rakam dışını boşluk yapar. Latin dışı
    yazılar (Kiril, Çince vb.) korunur: ASCII'ye zorlamak onları silip benzerliği 0 yapıyordu
    (T001'de Rusça bir başlık 'tutmuyor' sayıldı, 21.12.2026)."""
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    return " ".join(re.sub(r"[\W_]+", " ", s).split())


def baslik_benzerligi(a, b) -> float:
    x, y = _normal_baslik(a), _normal_baslik(b)
    if not x or not y:
        return 0.0
    return difflib.SequenceMatcher(None, x, y).ratio()


def _anahtar() -> str | None:
    """OpenAlex anahtarı: ortamdan ya da ~/.env'den (değeri hiçbir yere yazılmaz)."""
    k = os.environ.get("OPENALEX_API_KEY")
    if k:
        return k.strip()
    p = Path.home() / ".env"
    try:
        for s in p.read_text().splitlines():
            if s.strip().startswith("OPENALEX_API_KEY="):
                return s.split("=", 1)[1].strip().strip("'\"") or None
    except OSError:
        pass
    return None


def _getir(url: str) -> dict | None:
    """JSON GET; 404'te None. Ağ hatası TaramaHatasi (doğrulama yapılamadı, sessizce
    'bulunamadı' sayılmaz)."""
    istek = urllib.request.Request(url, headers={"User-Agent": "trade-kaynak/1.0"})
    for deneme in range(3):
        try:
            with urllib.request.urlopen(istek, timeout=HTTP_ZAMAN) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code in (429, 500, 502, 503) and deneme < 2:
                time.sleep(2 * (deneme + 1))
                continue
            raise TaramaHatasi(f"{url.split('?')[0]}: HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError) as e:
            if deneme < 2:
                time.sleep(2)
                continue
            raise TaramaHatasi(f"{url.split('?')[0]}: {e}")
    return None  # pragma: no cover


def _openalex(yol: str, **param) -> dict | None:
    k = _anahtar()
    if k:
        param["api_key"] = k
    q = ("?" + urllib.parse.urlencode(param)) if param else ""
    return _getir(f"{OPENALEX}/{yol}{q}")


def kimlik_coz(kimlik) -> tuple[str, str] | None:
    """('openalex', 'W123') | ('doi', '10.x/y') | None. ssrn:N, SSRN adresi ve doi.org
    adresleri DOI'ye çevrilir."""
    s = str(kimlik or "").strip()
    if not s:
        return None
    m = re.search(r"(?:openalex\.org/)?\b(W\d{4,})\b", s)
    if m:
        return ("openalex", m.group(1))
    m = re.fullmatch(r"(?i)ssrn[:\s]*(\d+)", s) or re.search(r"(?i)abstract_?id=(\d+)", s) \
        or re.search(r"(?i)ssrn\.com/abstract=(\d+)", s)
    if m:
        return ("doi", f"10.2139/ssrn.{m.group(1)}")
    m = re.search(r"(10\.\d{4,9}/\S+)", s)
    if m:
        return ("doi", m.group(1).rstrip(".,;)").lower())
    return None


_DERECELER: dict[str, int | None] = {}   # ISSN → JUFO derecesi; süreç içi önbellek
_JUFO_HATALARI: list[str] = []          # JUFO_HATA_SINIRI'na ulaşınca artık denenmez
JUFO_HATA_SINIRI = 3   # JUFO çökerse her dergi için zaman aşımı beklenmesin


def jufo_derecesi(issnler) -> int | None:
    """Derginin JUFO derecesi (0–3); JUFO'da yoksa ya da derecesiz ise None. ISSN'ler
    sırayla denenir (basılı ve elektronik ayrı olabilir). Ağ hatası TaramaHatasi."""
    for issn in dict.fromkeys(str(i).upper() for i in issnler if i):
        if issn not in _DERECELER:
            bulunan = []
            for kanal in _getir(f"{JUFO}/etsi.php?issn={urllib.parse.quote(issn)}") or []:
                d = _getir(f"{JUFO}/kanava/{kanal['Jufo_ID']}")
                d = (d[0] if d else {}) if isinstance(d, list) else (d or {})
                if str(d.get("Level") or "").isdigit():
                    bulunan.append(int(d["Level"]))
            _DERECELER[issn] = max(bulunan) if bulunan else None
        if _DERECELER[issn] is not None:
            return _DERECELER[issn]
    return None


def _yer_hukmu(ad: str | None, kurum: str | None, issnler) -> dict:
    """Yayın yeri ciddi mi: kurum serisi ya da JUFO derecesi en az 1. Değilse nedeni."""
    if any(x in f"{ad or ''} | {kurum or ''}".lower() for x in SERILER):
        return {"seri": True, "derece": None, "ciddi": True, "yer_notu": None}
    try:
        if len(_JUFO_HATALARI) >= JUFO_HATA_SINIRI:
            raise TaramaHatasi("JUFO bu çalışmada bırakıldı")
        derece = jufo_derecesi(issnler)
    except TaramaHatasi as e:
        if len(_JUFO_HATALARI) < JUFO_HATA_SINIRI:
            _JUFO_HATALARI.append(str(e))
        return {"seri": False, "derece": None, "ciddi": False,
                "yer_notu": "yayın yeri bakılamadı (JUFO'ya ulaşılamadı)"}
    notu = {None: "yayın yeri derecelendirilmemiş (JUFO'da yok), elle bak",
            0: "yayın yeri zayıf (JUFO 0)"}.get(derece)
    return {"seri": False, "derece": derece, "ciddi": notu is None, "yer_notu": notu}


def _yer(w: dict) -> dict:
    src = ((w.get("primary_location") or {}).get("source") or {})
    ad = src.get("display_name") or None
    return {"yayin_yeri": ad, "yer_turu": src.get("type"),
            **_yer_hukmu(ad, src.get("host_organization_name"), [src.get("issn_l"), *(src.get("issn") or [])])}


def _openalex_kayit(w: dict) -> dict:
    return {"openalex_id": str(w.get("id") or "").rsplit("/", 1)[-1] or None,
            "doi": (str(w.get("doi") or "").replace("https://doi.org/", "") or None),
            "dogru_baslik": w.get("display_name") or w.get("title"), "dogru_yil": w.get("publication_year"),
            "atif": w.get("cited_by_count"), "tur": w.get("type"),
            "acik_erisim": (w.get("open_access") or {}).get("oa_url"), **_yer(w)}


def dogrula_kaynak(k: dict) -> dict:
    """Tek kaynağı doğrular. Dönen: durum ('dogrulandi' | 'uyusmuyor' | 'bulunamadi' |
    'kimliksiz'), kaynak ('openalex' | 'crossref' | 'baslik'), eşleşen künye ve notlar."""
    kim = kimlik_coz(k.get("kimlik"))
    baslik, yil = k.get("baslik"), k.get("yil")
    w, nereden = None, None
    if kim and kim[0] == "openalex":
        w, nereden = _openalex(f"works/{kim[1]}"), "openalex"
    elif kim:
        w, nereden = _openalex(f"works/doi:{kim[1]}"), "openalex"
        if w is None:
            c = _getir(f"{CROSSREF}/works/{urllib.parse.quote(kim[1], safe='/')}")
            if c and c.get("message"):
                m = c["message"]
                ct = m.get("container-title") or []
                yer = ct[0] if ct else None
                inst = m.get("institution")
                if not yer and isinstance(inst, list) and inst and isinstance(inst[0], dict):
                    yer = inst[0].get("name")
                yil_c = ((m.get("issued") or {}).get("date-parts") or [[None]])[0][0]
                kayit = {"openalex_id": None, "doi": m.get("DOI", kim[1]).lower(),
                         "dogru_baslik": (m.get("title") or [None])[0], "dogru_yil": yil_c,
                         "atif": m.get("is-referenced-by-count"), "tur": m.get("type"), "acik_erisim": None,
                         "yayin_yeri": yer or ("SSRN" if kim[1].startswith("10.2139/ssrn") else None),
                         "yer_turu": None}
                kayit.update(_yer_hukmu(kayit["yayin_yeri"], m.get("publisher"), m.get("ISSN") or []))
                return _karsilastir(k, kayit, "crossref")
    elif baslik:
        r = _openalex("works", search=str(baslik)[:300], per_page=3)
        aday = [x for x in (r or {}).get("results") or []]
        if aday:
            en = max(aday, key=lambda x: baslik_benzerligi(baslik, x.get("display_name")))
            if baslik_benzerligi(baslik, en.get("display_name")) >= BASLIK_ESIGI:
                w, nereden = en, "baslik"
        if w is None:
            return {"durum": "bulunamadi", "kaynak": "baslik",
                    "not": "kimlik yok; başlıkla OpenAlex'te eşleşen kayıt bulunamadı"}
    else:
        return {"durum": "kimliksiz", "kaynak": None, "not": "kimlik de başlık da yok"}
    if w is None:
        return {"durum": "bulunamadi", "kaynak": nereden,
                "not": f"{kim[1] if kim else '?'} OpenAlex'te ve Crossref'te yok"}
    return _karsilastir(k, _openalex_kayit(w), nereden)


def _karsilastir(k: dict, kayit: dict, nereden: str) -> dict:
    notlar = []
    durum = "dogrulandi"
    if k.get("baslik"):
        b = baslik_benzerligi(k["baslik"], kayit.get("dogru_baslik"))
        kayit["baslik_benzerligi"] = round(b, 3)
        if b < BASLIK_ESIGI:
            durum = "uyusmuyor"
            notlar.append(f"başlık tutmuyor (benzerlik {b:.2f})")
    else:
        notlar.append("listede başlık yok; kimlikle bulundu")
    try:
        if k.get("yil") and kayit.get("dogru_yil") and abs(int(k["yil"]) - int(kayit["dogru_yil"])) > YIL_FARKI:
            durum = "uyusmuyor"
            notlar.append(f"yıl tutmuyor ({k['yil']} ≠ {kayit['dogru_yil']})")
    except (TypeError, ValueError):
        notlar.append(f"yıl okunamadı ({k.get('yil')!r})")
    if not kayit.get("ciddi"):
        notlar.append(kayit.get("yer_notu") or "yayın yeri belirsiz")
    return {"durum": durum, "kaynak": nereden, **kayit, "not": "; ".join(notlar) or None}


def dogrula_liste(liste: dict) -> list[dict]:
    """Listedeki her kaynak için kaynak + doğrulama alanları."""
    sonuc = []
    for k in liste.get("kaynaklar") or []:
        try:
            d = dogrula_kaynak(k)
        except TaramaHatasi as e:
            d = {"durum": "dogrulanamadi", "kaynak": None, "not": f"ağ hatası: {e}"}
        sonuc.append({"liste": {a: k.get(a) for a in ("kimlik", "baslik", "yil", "nasil", "karar",
                                                      "gerekce", "tam_metin")}, "dogrulama": d})
    return sonuc


# ---------------------------------------------------------------- birleştirme

def _anahtar_kaynak(x: dict) -> str | None:
    d = x["dogrulama"]
    if d.get("durum") not in ("dogrulandi",):
        return None
    if d.get("openalex_id"):
        return d["openalex_id"]
    if d.get("doi"):
        return "doi:" + d["doi"].lower()
    return None


def chapman(n1: int, n2: int, m: int) -> float | None:
    """Chapman tahmini (yakala-yeniden-yakala, küçük örneklem düzeltmeli):
    N = (n1+1)(n2+1)/(m+1) - 1. İki arama bağımsız ve her kaynağın bulunma olasılığı
    benzer varsayılır; ikincisi çoğu zaman tutmaz (atıfı çok olan kolay bulunur), bu
    yüzden tahmin bir alt sınır gibi okunur."""
    if n1 <= 0 or n2 <= 0:
        return None
    return (n1 + 1) * (n2 + 1) / (m + 1) - 1


def birlestir(claude: list[dict], neon: list[dict]) -> dict:
    """İki doğrulanmış listeyi birleştirir. Yalnızca doğrulanmış kaynaklar eşlenir. Tahmine
    yalnızca 'aday' olanlar ve OpenAlex kimliği olanlar girer (Neon'un erişebildiği dilim)."""
    tablo: dict[str, dict] = {}
    for kim, liste in (("claude", claude), ("neon", neon)):
        for x in liste:
            a = _anahtar_kaynak(x)
            if a is None:
                continue
            satir = tablo.setdefault(a, {"anahtar": a, "dogrulama": x["dogrulama"], "bulan": {}})
            satir["bulan"][kim] = {"karar": x["liste"].get("karar"), "gerekce": x["liste"].get("gerekce"),
                                   "nasil": x["liste"].get("nasil"), "tam_metin": x["liste"].get("tam_metin")}

    def aday(s, kim):
        return kim in s["bulan"] and s["bulan"][kim].get("karar") == "aday"

    ortak_dilim = [s for s in tablo.values() if s["dogrulama"].get("openalex_id")]
    c = sum(aday(s, "claude") for s in ortak_dilim)
    n = sum(aday(s, "neon") for s in ortak_dilim)
    m = sum(aday(s, "claude") and aday(s, "neon") for s in ortak_dilim)
    disarida = [s["anahtar"] for s in tablo.values() if not s["dogrulama"].get("openalex_id")]
    tahmin = chapman(c, n, m)
    return {"tablo": sorted(tablo.values(), key=lambda s: (-(s["dogrulama"].get("atif") or 0), s["anahtar"])),
            "claude_aday": c, "neon_aday": n, "ortak_aday": m,
            "birlesik_aday": c + n - m, "tahmin": None if tahmin is None else round(tahmin, 1),
            "openalex_disi": disarida,
            "sayim": {kim: _sayim(l) for kim, l in (("claude", claude), ("neon", neon))}}


def _sayim(liste: list[dict]) -> dict:
    s: dict[str, int] = {}
    for x in liste:
        d = x["dogrulama"].get("durum") or "?"
        s[d] = s.get(d, 0) + 1
    return s


def yalniz_claude(b: dict) -> list[dict]:
    """Tur B'ye gidecekler: yalnızca Claude'un bulduğu doğrulanmış kaynaklar."""
    return [s for s in b["tablo"] if "claude" in s["bulan"] and "neon" not in s["bulan"]]


# ---------------------------------------------------------------- Neon

def izin_ayari(calisma: Path) -> dict:
    return {"permissions": {"allow": [f"read_file({calisma})", f"write_file({calisma})", "command(*)",
                                      "read_url(*)"],
                            "deny": ["mcp(*)", "execute_url(*)"]}}


def prompt_a(soru: str, calisma: Path) -> str:
    return f"""Sen bir kantitatif trading araştırma ekibinde kaynak tarayıcısısın. Bu soruyu bir başka model (Claude) de senden bağımsız olarak taradı; listesini görmüyorsun, o da seninkini görmedi. Amaç: konuyla ilgili GERÇEK akademik çalışmaları (dergi makaleleri, çalışma kâğıtları: SSRN, NBER, merkez bankaları vb.) olabildiğince eksiksiz bulmak.

Çalışma klasörün: {calisma} (yalnızca buraya yazabilirsin; Trade'i ve başka bir yeri görmüyorsun). İnternete komutla çıkabilirsin. Tarayıcın yok; SSRN'e doğrudan erişemezsin, SSRN makaleleri OpenAlex'te kayıtlıdır.

Araçlar: Scientific Literature eklentisinin becerilerini kullan: literature-search-openalex (arama, atıf zinciri: `filter works --filter "cites:W.."` ileri, `referenced_works` geri), literature-search-arxiv, gerektiğinde paper-finder (yalnızca açık erişimli PDF; {calisma}/pdf/ altına) ve paper-processing. Her becerinin kendi talimatını oku. Lisans/koşul bildirimlerini yanıtına koyman gerekmez; dosyaları çalışma klasöründe kalabilir.

Yöntem:
1. Sorudaki tohum makaleleri ve anahtar kelimeleri OpenAlex'te ara.
2. Atıf zinciri: tohumlardan ve bulduğun önemli adaylardan ileri (onlara atıf yapanlar) ve geri (kaynakçaları) git; en az iki tur. Yeni önemli aday çıkmayınca dur.
3. Her kaynağı soruyla ilgisine göre "aday" ya da "elendi" diye işaretle, gerekçesini yaz. İlgisizleri listeye koymana gerek yok; sınırdakileri "elendi" ile yaz.
4. Önemli adayların özetini, açık erişimliyse tam metnini oku.

KURALLAR:
- Uydurma yok: her kaynağın OpenAlex kimliği (W...) ya da DOI'si olmalı ve onu araçtan almış olmalısın. Hafızandan künye yazma. Listen araçla tek tek doğrulanacak; bulunamayan ya da başlığı tutmayan kaynak elenir ve bu kayda geçer.
- Yayın yerinin zayıf olması tek başına eleme sebebi değildir: çalışma soruyla ilgiliyse "aday" yaz ve gerekçeye yayın yerinin neden zayıf olduğunu ekle. Eleme sebebi ilgisizlik ya da çalışmanın kendisindeki (veri, yöntem) ciddi kusurdur.
- Yaptığın her aramayı (sorgu ve atıf zinciri adımı) listenin "aramalar" bölümüne yaz.

ÇIKTI (ikisi de zorunlu; önce {OZET_DOSYASI}'yi aç ve ilerledikçe güncelle, süre sınırın {ZAMAN_ASIMI // 60} dakika):
- {calisma}/{OZET_DOSYASI}: kısa tarama özeti: neyi aradın, literatürün ana kolları, en önemli 5-10 aday ve neden, kapsamda gördüğün boşluklar.
- {calisma}/{LISTE_DOSYASI}: şu biçimde JSON:
{LISTE_BICIMI}
  "tam_metin": tam metni okuduysan "okundu", yalnızca özeti okuduysan "özet", önemli ama tam metnine erişemediysen "gerekli".

SORU:
<<<
{soru.strip()}
>>>
"""


def prompt_b(soru: str, yalniz: list[dict], calisma: Path) -> str:
    satirlar = []
    for s in yalniz:
        d, c = s["dogrulama"], s["bulan"]["claude"]
        satirlar.append(f"- {s['anahtar']} · {d.get('dogru_baslik')} ({d.get('dogru_yil')}, "
                        f"{d.get('yayin_yeri') or '?'}) · Claude'un kararı: {c.get('karar')} · gerekçe: "
                        f"{c.get('gerekce') or '-'} · nasıl bulundu: {c.get('nasil') or '-'}")
    liste = "\n".join(satirlar) or "- (yok)"
    return f"""Bu bir hata denetimi turudur. Az önce aşağıdaki soru için kaynak taraması yaptın. Aynı soruyu Claude da senden bağımsız taradı. Aşağıdakiler YALNIZCA Claude'un bulduğu kaynaklardır (künyeleri araçla OpenAlex/Crossref'te doğrulandı). Bir kısmı yalnızca SSRN'de durduğu için senin erişemediğin kaynaklar olabilir.

Görevin aramak değil, hata bulmak. Her kaynak için gerekirse OpenAlex becerisiyle bak ve kısaca yaz:
- soruyla gerçekten ilgili mi;
- Claude'un kararı (aday/elendi) yerinde mi;
- künye ya da yayın yeri hakkında bir sorun var mı.
Sonra: bu kaynakları görünce senin taramanda kaçan önemli bir kol ya da kaynak var mı? Varsa OpenAlex kimliğiyle yaz.
Görüşleri birleştirme, kendi listeni değiştirme; yalnızca hataları ve kaçanları yaz.

ÇIKTI: {calisma}/{DENETIM_DOSYASI} (önce aç, ilerledikçe güncelle; süre sınırın {ZAMAN_ASIMI_B // 60} dakika).

SORU:
<<<
{soru.strip()}
>>>

YALNIZCA CLAUDE'UN BULDUKLARI:
{liste}
"""


def _dosya_oku(p: Path) -> str | None:
    try:
        m = p.read_text(errors="replace").strip() if p.is_file() and not p.is_symlink() else ""
    except OSError:  # pragma: no cover
        m = ""
    return m or None


def _dosyalar(calisma: Path) -> list[dict]:
    """Neon'un çalışma klasöründeki dosyalar (Trade'e kopyalanmaz). PDF'ler ve üst düzey
    dosyalar ad, boyut ve sha256 ile; geri kalanı (PDF işleme ara çıktıları: parçalar,
    şekiller) klasör başına sayı ve toplam boyutla. T001'de 1.188 ara dosya kaydı 700 KB'a
    şişirmişti (21.12.2026)."""
    sonuc, ozet = [], {}
    for p in sorted(calisma.rglob("*")):
        if not p.is_file() or p.is_symlink() or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(calisma)
        if len(rel.parts) == 1 or p.suffix.lower() == ".pdf":
            sonuc.append({"yol": str(rel), "bayt": p.stat().st_size,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        else:
            o = ozet.setdefault(str(rel.parent), {"yol": str(rel.parent) + "/", "dosya": 0, "bayt": 0})
            o["dosya"] += 1
            o["bayt"] += p.stat().st_size
    return sonuc + sorted(ozet.values(), key=lambda o: o["yol"])


def _neon_alanlari(s: dict) -> dict:
    from . import denetci
    a = konsey._sonuc_alanlari(s)
    a["komutlar"] = denetci.komutlar(s["json"])
    a["araclar"] = s["json"].get("araclar") or []
    return a


# ---------------------------------------------------------------- kayıt

def kayit_dosyasi() -> Path:
    return KAYNAK_KOK / KAYIT_ADI


def gunluk_dosyasi() -> Path:
    return KAYNAK_KOK / GUNLUK_ADI


ONEK = "tarama: "


def dogrula() -> list[str]:
    return konsey.zincir_dogrula(kayit_dosyasi(), ONEK)


def _sonraki_kimlik(dosya: Path) -> str:
    nolar = [int(k["kimlik"][1:]) for k in konsey.kayitlar(dosya) if re.fullmatch(r"T\d+", str(k.get("kimlik")))]
    return f"T{max(nolar, default=0) + 1:03d}"


def _commit(dosyalar: list[Path], mesaj: str) -> None:
    import sys
    try:
        dosyalar = [d for d in dosyalar if d.exists() and defter._depoda_mi(d)]
        if not dosyalar:
            return
        goreli = [str(d.resolve().relative_to(KOK.resolve())) for d in dosyalar]
        with defter.yazma_kilidi(dosyalar[0]):  # öteki oturum aynı kaydı bu üç adımın arasında commit'lemesin
            r = defter._git("add", "--", *goreli)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip())
            if defter._git("diff", "--cached", "--quiet", "--", *goreli).returncode:
                r = defter._git("commit", "-q", "-m", f"{ONEK}{mesaj}", "--", *goreli)
                if r.returncode != 0:
                    raise RuntimeError(r.stderr.strip())
    except Exception as e:
        print(f"UYARI: tarama commit'i yapılamadı ({e}); kayıt diskte, git çapası eksik.", file=sys.stderr)


def _gunluk_hazirla(dosya: Path) -> None:
    if not dosya.exists():
        dosya.write_text("# Kaynak taramaları\n\nAkademik literatür taramaları: soru, Claude'un ve Neon'un "
                         "bağımsız aramaları, araçla doğrulama ve birleşik liste. Bu dosya türetilmiş "
                         f"görünümdür; asıl kayıt `{KAYIT_ADI}` (yalnızca araç yazar). Hangi kaynağın "
                         "alınacağına kullanıcıyla birlikte karar verilir.\n\n" + BASLIK + "\n")


def _isaret(d: dict) -> str:
    return {"dogrulandi": "✓", "uyusmuyor": "✗ tutmuyor", "bulunamadi": "✗ yok", "kimliksiz": "✗ kimliksiz",
            "dogrulanamadi": "? ağ"}.get(d.get("durum"), "?")


def _aramalar_md(kim: str, aramalar: list) -> list[str]:
    if not aramalar:
        return [f"- **{kim}:** (arama yazılmamış)"]
    return [f"- **{kim} ({len(aramalar)}):** " + "; ".join(
        f"{konsey._tek_satir(a.get('yer'), 20)}: `{konsey._tek_satir(a.get('sorgu'), 120)}`"
        + (f" ({a.get('sonuc_sayisi')})" if a.get("sonuc_sayisi") not in (None, "") else "")
        for a in aramalar[:60] if isinstance(a, dict)) + (" …" if len(aramalar) > 60 else "")]


def _md(istek: dict, k: dict) -> str:
    kim = k["kimlik"]
    b = k.get("birlesim") or {}
    blok = [f"### {kim} · {konsey._tek_satir(istek['soru'].strip().splitlines()[0].lstrip('# '), 90)} · "
            f"{k['zaman']}", ""]
    u = konsey.uyarilar(k)
    if not k.get("neon_ozet") and k.get("durum") != "hata":
        u.append(f"⚠ NEON {OZET_DOSYASI} YAZMADI.")
    if k.get("neon_liste_hatasi"):
        u.append(f"⚠ NEON'UN LİSTESİ OKUNAMADI: {konsey._tek_satir(k['neon_liste_hatasi'], 200)}")
    blok += [f"**{x}**" for x in u] + ([""] if u else [])
    tb = k.get("tur_b") or {}
    blok += [f"- **Asıl kayıt:** `{KAYIT_ADI}` no {istek['no']} (istek) ve {k['no']} (sonuç); bu blok "
             "türetilmiş görünümdür",
             f"- **Kullanıcı onayı:** {istek.get('onay')} · **Claude:** `{istek.get('claude_model')}`, listesi "
             f"Neon'dan önce kaydedildi (`sha256:{istek['claude_liste_hash'][:16]}`)",
             f"- **Neon:** Gemini `{istek.get('neon_model')}` (agy'nin bildirdiği: `{k.get('agy_model') or '?'}`) · "
             f"agy {istek.get('agy_surum')} · kafes · Tur A {k.get('sure') or 0:.0f} sn"
             + (f", Tur B {tb.get('sure') or 0:.0f} sn" if tb else "")
             + f" · komut {len(k.get('komutlar') or [])} · token `{json.dumps(k.get('usage'), ensure_ascii=False)}`",
             "- **Reddedilen eylemler:** " + ("yok" if not k.get("reddedilen") else
                                             f"**{len(k['reddedilen'])}** ⚠ `{konsey._tek_satir(json.dumps(k['reddedilen'], ensure_ascii=False))}`"),
             "- **Doğrulama:** " + " · ".join(f"{a}: " + ", ".join(f"{d} {n}" for d, n in sorted(s.items()))
                                             for a, s in (b.get("sayim") or {}).items()),
             f"- **Örtüşme (aday, OpenAlex dilimi):** Claude {b.get('claude_aday')} · Neon {b.get('neon_aday')} · "
             f"ortak {b.get('ortak_aday')} · birleşik {b.get('birlesik_aday')} · Chapman tahmini "
             f"{b.get('tahmin') if b.get('tahmin') is not None else '—'} (iki aramanın bulma olasılıkları "
             "benzer değilse alt sınır gibi okunur)",
             f"- **OpenAlex dışı (yalnızca Claude, tahmine girmez):** {len(b.get('openalex_disi') or [])}",
             "", "**Aramalar:**", ""]
    blok += _aramalar_md("Claude", istek.get("claude_liste", {}).get("aramalar") or [])
    blok += _aramalar_md("Neon", (k.get("neon_liste") or {}).get("aramalar") or [])
    blok += ["", "**Birleşik liste (doğrulanmış; atıf sayısına göre):**", "",
             "| Kaynak | Yıl | Yayın yeri | Atıf | Claude | Neon | Not |", "|---|---|---|---|---|---|---|"]
    for s in b.get("tablo") or []:
        d = s["dogrulama"]
        yer = (d.get("yayin_yeri") or "?") + ("" if d.get("ciddi") else " ⚠")
        hucre = {x: (s["bulan"][x]["karar"] if x in s["bulan"] else "—") for x in ("claude", "neon")}
        blok.append(f"| {konsey._tek_satir(d.get('dogru_baslik'), 90)} (`{s['anahtar']}`) | {d.get('dogru_yil') or '?'} "
                    f"| {konsey._tek_satir(yer, 40)} | {d.get('atif') if d.get('atif') is not None else '?'} "
                    f"| {hucre['claude']} | {hucre['neon']} | {konsey._tek_satir(d.get('not') or '', 80)} |")
    elenen = [(a, x) for a, l in (("Claude", k.get("claude_dogrulama") or []), ("Neon", k.get("neon_dogrulama") or []))
              for x in l if x["dogrulama"].get("durum") != "dogrulandi"]
    blok += ["", f"**Doğrulanamayan ya da tutmayan ({len(elenen)}):**", ""]
    blok += [f"- {a}: `{konsey._tek_satir(x['liste'].get('kimlik'), 60)}` “{konsey._tek_satir(x['liste'].get('baslik'), 80)}” "
             f"→ {_isaret(x['dogrulama'])}: {konsey._tek_satir(x['dogrulama'].get('not'), 150)}"
             for a, x in elenen] or ["- yok"]
    blok += ["", "**Soru:**", "", konsey._alinti(istek["soru"]), "",
             f"**Neon'un tarama özeti (`{OZET_DOSYASI}`):**", "",
             konsey._alinti(k["neon_ozet"]) if k.get("neon_ozet") else "> (yok)", "",
             f"**Neon'un hata denetimi (Tur B, yalnızca Claude'un bulduklarına; `{DENETIM_DOSYASI}`):**", "",
             konsey._alinti(tb.get("denetim") or tb.get("cevap") or "") if (tb.get("denetim") or tb.get("cevap"))
             else ("> (yalnızca Claude'un bulduğu kaynak yok; Tur B çalışmadı)" if not tb else "> (boş)"), "",
             "_Kısa liste ve indirme kullanıcıyla birlikte seçilir; Neon'un indirdiği PDF'ler Trade'e "
             "kopyalanmadı (adları kayıtta)._"]
    return "\n".join(blok)


# ---------------------------------------------------------------- ana akış

def neon_taramasi(soru_yolu: str | Path, claude_liste_yolu: str | Path, claude_model: str,
                  model: str = konsey.NEON_MODEL, onay: str = "yok (API'den çağrıldı; kanca sormadı)") -> dict:
    if not claude_model or not claude_model.strip() or " " in claude_model.strip():
        raise TaramaHatasi("Claude'un model adı ve sürümü gerekli, boşluksuz: --claude-model.")
    soru = Path(soru_yolu).read_text()
    if not soru.strip():
        raise TaramaHatasi("Soru dosyası boş.")
    ham = Path(claude_liste_yolu).read_bytes()
    claude_liste = liste_oku(ham.decode(), "Claude'un")
    if not UV.exists():
        raise TaramaHatasi(f"uv bulunamadı ({UV}); eklenti betikleri uv ile çalışır.")
    KAYNAK_KOK.mkdir(parents=True, exist_ok=True)
    dosya, gunluk = kayit_dosyasi(), gunluk_dosyasi()
    sorun = dogrula()
    if sorun:
        raise TaramaHatasi("Tarama kaydı denetimi başarısız; önce kullanıcıyla konuş: " + "; ".join(sorun))
    r_kok, r_trade = Path(os.path.abspath(TARAMA_KOK / "x")), Path(os.path.abspath(KOK))
    if r_kok == r_trade or r_trade in r_kok.parents or any(Path(y) in r_kok.parents for y in YASAK_KOKLER):
        raise TaramaHatasi(f"Tarama klasörü Trade ya da /tmp altında olamaz ({TARAMA_KOK}); TRADE_TARAMA_KOK'u "
                           "ev dizini altında bir yere ver.")
    # Klasör adı numaraya bağlı değildir: aynı anda başlayan iki tarama birbirinin klasörünü silemez.
    TARAMA_KOK.mkdir(parents=True, exist_ok=True)
    kok = Path(tempfile.mkdtemp(prefix="tarama_", dir=TARAMA_KOK))
    calisma = kok / "calisma"
    calisma.mkdir()
    ayar = izin_ayari(calisma)
    istek, sonuc_yazildi = None, False
    try:
        # 1. Önce kayıt: soru ve Claude'un listesi (Neon'dan önce, commit'li); numara kilit altında verilir
        istek = konsey._ekle(dosya, {
            "tur": "istek", "kimlik": None, "soru": soru, "soru_hash": konsey.soru_ozeti(soru),
            "claude_model": claude_model.strip(), "claude_liste": claude_liste,
            "claude_liste_hash": hashlib.sha256(ham).hexdigest(), "onay": onay,
            "neon_model": model, "agy_surum": konsey.agy_surumu(), "izin": ayar, "agy_kipi": AGY_KIPI,
            "kafes": {"calisma": str(calisma), "salt_okunur": [str(UV)]}}, kimlik=_sonraki_kimlik)
        kimlik = istek["kimlik"]
        _commit([dosya], f"{kimlik} istek")

        # 2. Neon, Tur A (arama)
        try:
            s = konsey.agy_cagir(prompt_a(soru, calisma), ayar, model, calisma=calisma, kafes=True,
                                 salt_okunur=[UV], mod=AGY_KIPI, zaman_asimi=ZAMAN_ASIMI)
            alanlar = _neon_alanlari(s)
        except konsey.KonseyHatasi as e:
            yarim = getattr(e, "yarim", None)
            alanlar = {"durum": "hata", "hata": str(e)}
            if yarim:
                from . import denetci
                alanlar.update({"status": yarim.get("status"), "komutlar": denetci.komutlar(yarim),
                                "araclar": yarim.get("araclar") or [], "web": konsey.web_adimlari(yarim)})
            if getattr(e, "sure", None) is not None:
                alanlar["sure"] = round(e.sure, 1)
        neon_ozet = _dosya_oku(calisma / OZET_DOSYASI)
        neon_liste, liste_hatasi = {"aramalar": [], "kaynaklar": []}, None
        lm = _dosya_oku(calisma / LISTE_DOSYASI)
        if lm:
            try:
                neon_liste = liste_oku(lm, "Neon'un")
            except TaramaHatasi as e:
                liste_hatasi = str(e)
        else:
            liste_hatasi = f"{LISTE_DOSYASI} yok"

        # 3. Doğrulama ve birleştirme (araç)
        c_dog = dogrula_liste(claude_liste)
        n_dog = dogrula_liste(neon_liste)
        b = birlestir(c_dog, n_dog)

        # 4. Neon, Tur B (yalnızca Claude'un bulduklarına hata denetimi)
        tur_b = None
        yalniz = yalniz_claude(b)
        if yalniz and alanlar.get("durum") != "hata":
            try:
                sb = konsey.agy_cagir(prompt_b(soru, yalniz, calisma), ayar, model, calisma=calisma, kafes=True,
                                      salt_okunur=[UV], mod=AGY_KIPI, zaman_asimi=ZAMAN_ASIMI_B)
                ab = _neon_alanlari(sb)
                tur_b = {k: ab.get(k) for k in ("durum", "status", "cevap", "usage", "sure", "reddedilen",
                                                 "komutlar", "web", "conversation_id")}
            except konsey.KonseyHatasi as e:
                tur_b = {"durum": "hata", "hata": str(e), "sure": getattr(e, "sure", None)}
            tur_b["denetim"] = _dosya_oku(calisma / DENETIM_DOSYASI)
            tur_b["verilen"] = [s["anahtar"] for s in yalniz]

        k = konsey._ekle(dosya, {"tur": "sonuc", "kimlik": kimlik, **alanlar, "neon_ozet": neon_ozet,
                                 "neon_liste": neon_liste, "neon_liste_hatasi": liste_hatasi,
                                 "claude_dogrulama": c_dog, "neon_dogrulama": n_dog,
                                 "birlesim": {a: v for a, v in b.items()}, "tur_b": tur_b,
                                 "dosyalar": _dosyalar(calisma)})
        sonuc_yazildi = True
        _gunluk_hazirla(gunluk)
        konsey._bolume_ekle(gunluk, _md(istek, k), BASLIK)
        _commit([dosya, gunluk], f"{kimlik} sonuç")
        return {"kimlik": kimlik, "dosya": dosya, "gunluk": gunluk, "durum": k.get("durum"),
                "uyarilar": konsey.uyarilar(k), "birlesim": b, "neon_ozet": neon_ozet,
                "liste_hatasi": liste_hatasi, "tur_b": tur_b, "sure": k.get("sure"), "usage": k.get("usage"),
                "komut_sayisi": len(k.get("komutlar") or []), "model": model, "agy": istek["agy_surum"]}
    except Exception as e:
        if istek is not None and not sonuc_yazildi:  # istekten sonra beklenmeyen hata: kayıt kapanır
            konsey._ekle(dosya, {"tur": "sonuc", "kimlik": kimlik, "durum": "hata",
                                 "hata": f"{type(e).__name__}: {e}", "dosyalar": _dosyalar(calisma)})
            _commit([dosya], f"{kimlik} hata")
        raise
    finally:
        shutil.rmtree(kok, ignore_errors=True)
