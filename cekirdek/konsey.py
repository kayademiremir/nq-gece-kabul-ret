"""Konsey: §5'teki birlikte karar anlarında ikinci bir model ailesinin görüşü (Gemini Neon).

Konsey üç kişidir: kullanıcı, yürütücü Claude ajanı ve Gemini Neon. Neon'a Antigravity
CLI (`agy`) ile, başsız (print) modda, plan modunda ve sandbox'ta ulaşılır.

Neden: Aynı model ailesinden iki ajan aynı kör noktaları paylaşır; farklı bir aile
başka bir "en olası cevap" üretir (Metodoloji §4.2). Ama iki modelin anlaşması kanıt
değildir: ikisi de aynı literatürden ve aynı yanlış öncülden beslenebilir.

Kurallar (kullanıcı onayı, 19.12.2026):
1. İki ajan önce birbirinin görüşünü görmeden yazar: Claude görüşünü Tur 1'den önce
   yazıp mühürler, Neon bağımsız görüşünü verir (Tur 1). Sonra her biri ötekinin metnindeki
   hataları yazar (Tur 2, karşılıklı hata denetimi): Claude Neon'un Tur 1'ini denetler ve
   bunu Neon'un Tur 2'sinden önce Trade dışına yazar; Neon Claude'un görüşünü denetler.
   Kimse kendi önerisini değiştirmez, görüşler birleştirilmez; iki Tur 1 önerisi kullanıcıya
   yan yana gelir (Metodoloji v2.17, kullanıcı kararı 21.12.2026: Tur 2'de görüş birleştirmek
   daha ikna edici yazılanı kazandırıyordu, FazDemo2 K005).
2. Oylama yok, son söz kullanıcının. Görüşler, özellikle ayrılıklar, günlüğe yazılır.
3. İki modelin anlaşması kanıt sayılmaz.
4. Neon dosya okuyabilir ama değiştiremez; ham ve kilitli veriyi okuyamaz.
5. Her kayıtta model adı ve sürümü yazılır.

Araç bunları şöyle zorlar:
- Tur 2 yalnızca aynı soru (soru dosyasının SHA-256'sı) için başarılı bir Tur 1 kaydı
  varsa çalışır; aynı soru için ikinci Tur 1 ya da ikinci Tur 2 reddedilir.
- Mühür (kullanıcı kararı, 19.12.2026): Claude görüşünü Tur 1'den ÖNCE, Trade DIŞINDA
  ve kalıcı bir dosyaya yazar (MUHUR_KOK: ~/.local/share/trade_konsey/muhur/; soru dosyası
  SORU_KOK'a). Tur 1 dosyayı alır, Trade içindeyse reddeder (Neon Trade'i okuyabilir);
  mühür ya da soru yeniden başlatmada silinen bir yerdeyse (/tmp) de reddeder, çünkü Tur 2
  aynı iki dosyayı ister (Demo2/03'te silindi, 21.12.2026). İçeriğin SHA-256'sını Tur 1 kaydına
  yazar, dosyayı Neon'a göstermez ve yolunu izin ayarında ayrıca yasaklar. Tur 2 aynı
  dosyayı alır; hash Tur 1 kaydıyla eşleşmezse reddeder (görüş Neon'un Tur 1 cevabı
  görüldükten sonra değiştirilmiş olur). Mühürlü görüş günlüğe Tur 2'de yazılır.
  Böylece Claude'un bağımsızlığı da araçla zorlanır; önceki mtime/ctime denetimi
  gereksizleşti ve kaldırıldı.
- İzin ayarı her çağrıda yeniden üretilir (`izin_ayari`): okuma kökü Trade; yasak:
  Data's/, her girişimin veri/ klasörü (holdout, ileri test ve dilimler
  burada durur), `konsey_gizli.txt`'deki gizli klasörler ve mühürlü Claude görüşü;
  yazma, komut, MCP ve tarayıcıyla sayfa çalıştırma (execute_url) her zaman yasak. agy'de önce yasak uygulanır; başsız modda izin listesinde olmayan
  her eylem kendiliğinden reddedilir. veri/ klasörleri çağrı anında tek tek listelenir
  (var olmayanlar da: girişim çağrı sırasında veri kopyalayabilir).
- agy her çağrıda BOŞ bir geçici klasörde çalışır (Trade dışında); izin dosyası o
  klasörün yanında durur. `--dangerously-skip-permissions` hiçbir yolda kullanılmaz.
- Çıktı `stream-json` olarak okunur: yasak kuralına takılan okumalar `json` çıktısının
  `denied_actions` alanında görünmüyor, akıştaki araç adımlarında görünüyor (gerçek
  sınama, 19.12.2026). Kayıt, reddedilen eylemleri ve okunan yolları bu adımlardan yazar.
- Joker desen (`read_file(<kök>/*/*/veri)`) aynı sınamada veri/ altındaki dosyayı
  ENGELLEMEDİ; bu yüzden yasaklar tek tek, tam yolla yazılır.
- Web açık ama kayıtlı (kullanıcı kararı, 19.12.2026). Sınama (iki çağrı, 19.12.2026):
  `search_web` izin kurallarına TABİ DEĞİL; `search_web(*)` yasakken de arama yaptı.
  Kapatılmaya çalışılmaz. `read_url`: plan modunda URL okuma aracı YOK (20.12.2026
  sınaması: https ve file:// adreslerinin üçü de "araç yok"); yani Neon web'de arar ama
  sayfa açamaz, file:// ile yerel dosya da okuyamaz. `read_url(*)` yine izinli bırakıldı
  (kullanıcının "web açık" kararı). Her arama sorgusu ve okunan her URL akıştaki araç
  adımlarından kayda yazılır (`web_adimlari`).
- Komut ve fiziksel ayırma (20.12.2026 sınaması): agy'nin `--sandbox`'ı ağı kapatıyor ama
  komutların dosya erişimini çalışma klasörüyle SINIRLAMIYOR: Trade'i gizledi, ama /tmp
  ve ~/.cache okunup yazılabildi. Bu yüzden komut gereken işte (denetçi) sınırı işletim
  sistemi koyar: `agy_cagir(kafes=True)` agy'yi bubblewrap kafesinde, paylaşılan sunucusuz
  çalıştırır; ev dizini ve /tmp boş tmpfs, yalnızca çalışma klasörü (okuma-yazma) ve
  verilen kopya (salt okunur) görünür. Sınandı: Trade, ev komşusu ve /tmp görünmedi,
  salt okunur kopyaya yazılamadı. Konsey turları komutsuz kalır (HER_ZAMAN_YASAK).
  Kafeste python paketleri (~/.local altında) görünmez; `kafes_paketleri` yalnızca
  pandas/numpy/pyarrow/scipy/statsmodels ve bağımlılıklarının klasörlerini verir, denetçi
  bunları salt okunur bağlar (denetci.py). Kafes agy durumunun içindeki eski konuşmaları,
  hafızayı ve IDE profilini örter (AGY_GECMIS), ayar dosyalarını salt okunur yapar
  (AGY_AYAR). Sınandı (20.12.2026, test_denetci_neon): konuşma klasörü boş göründü, IDE
  profili görünmedi, settings.json'a dokunulamadı, agy çalıştı. Plan kipinde Neon komut
  çalıştırmıyor (onay bekliyor); denetçi `accept-edits` kipini kullanır (`mod`).

Kayıt (K001'den sonra, kullanıcı kararı, 19.12.2026):
- Asıl kayıt `KONSEY.jsonl`'dır: girişimde girişim klasöründe, evren düzeyindeki sorularda
  (`--evren`) `Girisimler/<Evren>/`'de, yönetim ve metodoloji sorularında depo kökünde. Yalnızca bu araç yazar; kanca elle yazmayı ve
  düzenlemeyi engeller (KORUNAN_DOSYALAR). Satırlar defter gibi hash zinciriyle bağlıdır;
  `dogrula` (komut: konsey-dogrula) git geçmişinde dosyanın yalnızca sona ekleyerek
  büyüdüğünü ve konsey commit'lerinin geçmişten silinmediğini denetler.
- Her tur iki satırdır: istek (soru, soru ve mühür hash'i, modeller, sürüm, izin ayarı,
  kullanıcı onayı; Neon'dan ÖNCE yazılıp commit'lenir) ve sonuç (ham cevap, token,
  conversation_id, reddedilen eylemler, okunan yollar, web adımları; hata da kaydedilir).
  Aynı ya da değiştirilmiş soruyu yeniden sormak yasak değildir; her Tur 1 isteği kayda
  girer ve özet kaçıncı kez sorulduğunu gösterir. Tur 2 mührü korunan kayıttan okur.
- Okunabilir görünüm türetilmiştir: girişimde KARAR_GUNLUGU.md'nin "## Konsey" bölümü,
  girişim dışında KONSEY_GUNLUGU.md. Metinler her satırı "> " ile başlayan alıntı olarak
  ham yazılır; model metnindeki başlıklar günlüğün yapısını bozmaz.
- Girişim dışı kayıt neden kökte: Metodoloji_KararKaydi.md kuralların gerekçesidir;
  GIRISIM_LISTESI.md girişim başına tek satırlık bir dizindir.
- Eski biçim (yalnızca Markdown) kayıtlar `md_tasi` ile bir kez taşınır; taşınan satırda
  `tasima` alanı neyin nereden alındığını yazar.

Kullanıcı onayı (yürütücü ajan için not): `konsey-tur1` Bash'ten çağrılınca kanca
kullanıcıya soru metnini gösterip onay sorar. Kullanıcı sürpriz soru istemez: soruyu ve
konseyi ÖNCE sohbette konuş, sonra komutu çalıştır. CLI istek kaydına `onay: kanca`
yazar; API'den (python içinden) çağrıda onay sorulmadığı kayda geçer.
Neon yalnızca bu araçla çağrılır: kanca `agy`'nin Bash'ten doğrudan çağrılmasını engeller
(salt okunur yönetim komutları hariç; ayrıntı kanca.py kural 7).

Komutlar: `python3 -m cekirdek konsey-tur1|konsey-tur2|konsey-izin|konsey-dogrula|konsey-tasi`.
Testler cekirdek/testler/test_konsey.py (ağsız) ve gerçek Neon'la `-m neon` işaretli
entegrasyon sınaması.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import GIRISIM_KOK, KOK, VERI_KOK, defter

AGY = Path.home() / ".local" / "bin" / "agy"
NEON_MODEL = "gemini-4-neon-high"
GECICI_KOK = Path(os.environ.get("KONSEY_GECICI", "/tmp/claude-1000/konsey"))
GIZLI_DOSYASI = Path(__file__).resolve().parent / "konsey_gizli.txt"
KONSEY_DOSYASI = KOK / "KONSEY_GUNLUGU.md"   # girişim dışı soruların türetilmiş görünümü
KONSEY_KAYIT = KOK / "KONSEY.jsonl"         # girişim dışı soruların asıl kaydı
BASLIK = "## Konsey"
ZAMAN_ASIMI = 900          # saniye; bir Neon çağrısı tipik olarak ~1 dk sürer
PROMPT_SINIRI = 120_000    # bayt; Linux'ta tek argüman en çok 128 KiB olabilir
HER_ZAMAN_YASAK = ["write_file(*)", "command(*)", "mcp(*)", "execute_url(*)"]
WEB_IZINLI = ["read_url(*)"]   # search_web izin kuralına tabi değil (sınama, 19.12.2026)
KALICI_KOK = Path.home() / ".local" / "share" / "trade_konsey"  # Trade dışında, kalıcı
MUHUR_KOK = KALICI_KOK / "muhur"    # önerilen yer; Trade dışında ve kalıcı her yer kabul edilir
SORU_KOK = KALICI_KOK / "sorular"
UCUCU_KOKLER = [Path("/tmp"), Path("/dev/shm"), Path("/run")]  # yeniden başlatmada silinir
GIRIS_IPUCLARI = ("login", "log in", "sign in", "sign-in", "signin", "authenticat", "oauth",
                  "credential", "not logged", "unauthorized", "unauthenticated")
GIRIS_MESAJI = ("Neon'a bağlanılamadı: agy oturumu açık değil gibi görünüyor. Kullanıcı kendi "
                "terminalinde `~/.local/bin/agy login` çalıştırmalı, sonra komut yeniden denenir.")
AN_ADLARI = {1: "hipotez ya da teori seçimi", 2: "yeni girişim; benzerlik ve deneme aktarımı",
             3: "eşikler ve karşılaştırma bazı", 4: "araç ya da kural duruma uymuyor",
             5: "holdout'a bakmak", 6: "ön elemeden geçemeyen fikre dönmek",
             7: "GO, bırakma ya da devam"}


class KonseyHatasi(defter.DefterHatasi):
    pass


class ZamanAsimi(KonseyHatasi):
    """agy süresinde bitmedi. yarim: o ana kadarki akış (_akis_ayikla(yarim=True)) ya da None."""

    def __init__(self, mesaj: str, yarim: dict | None = None, sure: float | None = None):
        super().__init__(mesaj)
        self.yarim, self.sure = yarim, sure


def _simdi_iso(t: float) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- izin

def gizli_klasorler(ek: list[str] | None = None) -> list[Path]:
    """konsey_gizli.txt'deki (satır başına bir yol, # yorum) ve `ek` ile verilen klasörler.
    Göreli yol Trade köküne göredir; ~ açılır."""
    satirlar = []
    if GIZLI_DOSYASI.exists():
        satirlar = [s.split("#", 1)[0].strip() for s in GIZLI_DOSYASI.read_text().splitlines()]
    sonuc = []
    for s in [s for s in satirlar if s] + list(ek or []):
        p = Path(os.path.expanduser(s))
        sonuc.append(p if p.is_absolute() else KOK / p)
    return sonuc


def _girisim_veri_klasorleri() -> list[Path]:
    """Her girişimin veri/ klasörü (var olsun olmasın) ve Girisimler/ altındaki her veri/."""
    k = set()
    if GIRISIM_KOK.exists():
        for evren in GIRISIM_KOK.iterdir():
            if evren.is_dir():
                for g in evren.iterdir():
                    if g.is_dir() and (g / "girisim.json").exists():
                        k.add(g / "veri")
        for kok, dirs, _ in os.walk(GIRISIM_KOK):
            if "veri" in dirs:
                k.add(Path(kok) / "veri")
                dirs.remove("veri")
    return sorted(k)


def _yol_bicimleri(p: Path) -> list[str]:
    """Yolun yazıldığı biçim ve (bağlantıysa) gerçek yolu: ikisi de yasaklanır."""
    a = str(Path(os.path.abspath(p)))
    b = str(p.resolve())
    return [a] if a == b else [a, b]


def izin_ayari(gizli_ek: list[str] | None = None, muhur=None) -> dict:
    """agy oturum ayarı. Okuma kökü Trade; yasaklar önce uygulanır. muhur: mühürlü Claude
    görüşünün (ve Tur 2'de Claude'un hata denetiminin) yolu ya da yolları (Trade dışında;
    yine de ayrıca yasaklanır)."""
    # .git: takip edilmiş gizli dosyaların (ör. eski demo anahtarları) eski sürümleri ve commit
    # mesajları orada durur (K001, 19.12.2026).
    yasak_klasorler = ([VERI_KOK, KOK / ".git"] + _girisim_veri_klasorleri()
                       + gizli_klasorler(gizli_ek))
    if muhur is not None:
        yasak_klasorler += [Path(m) for m in (muhur if isinstance(muhur, (list, tuple)) else [muhur])]
    deny, gorulen = [], set()
    for p in yasak_klasorler:
        for y in _yol_bicimleri(p):
            if y not in gorulen:
                gorulen.add(y)
                deny.append(f"read_file({y})")
    return {"permissions": {"allow": [f"read_file({KOK.resolve()})"] + WEB_IZINLI,
                            "deny": deny + HER_ZAMAN_YASAK}}


def izin_ozeti(ayar: dict) -> str:
    deny = [d[len("read_file("):-1] for d in ayar["permissions"]["deny"] if d.startswith("read_file(")]
    veri_n = sum(1 for d in deny if Path(d).name == "veri")
    diger = [_kisa_yol(d) for d in deny if Path(d).name != "veri"]
    return (f"okuma kökü `{_kisa_yol(ayar['permissions']['allow'][0][10:-1])}`; okuma yasağı: "
            f"{', '.join(f'`{d}`' for d in diger)}, {veri_n} girişim `veri/` klasörü; "
            f"her zaman yasak: {', '.join(HER_ZAMAN_YASAK)}; web: {', '.join(WEB_IZINLI)} izinli, "
            "search_web kurala tabi değil; ikisi de kayıtlı")


def _kisa_yol(y: str) -> str:
    try:
        return str(Path(y).relative_to(KOK.resolve())) or "."
    except ValueError:
        try:
            return str(Path(y).relative_to(KOK)) or "."
        except ValueError:
            return y


# ---------------------------------------------------------------- agy

def agy_surumu() -> str:
    try:
        r = subprocess.run([str(AGY), "--version"], capture_output=True, text=True, timeout=60)
        return (r.stdout.strip() or r.stderr.strip()).splitlines()[0] if r.returncode == 0 else "bilinmiyor"
    except Exception:
        return "bilinmiyor"


def _akis_ayikla(s: str, yarim: bool = False) -> dict | None:
    """`--output-format stream-json` çıktısını (satır başına bir olay) tek sözlüğe indirir:
    status, response, conversation_id, usage, denied_actions (result olayından), model ve
    permission_mode (init olayından) ve araclar: her araç adımının son hali
    {ad, parametreler, durum (DONE|ERROR|...), hata}. result olayı yoksa None.

    Neden stream-json: 19.12.2026 gerçek sınamasında Neon'un yasak kuralına takılan
    okumaları `--output-format json`'un `denied_actions` alanında GÖRÜNMEDİ (alan boştu;
    reddi yalnızca modelin kendi metni söylüyordu). Akıştaki araç adımları ret mesajını
    (state ERROR, "permission check failed") ve okunan dosyaları nesnel olarak verir.

    yarim: result olayı yoksa (zaman aşımı) o ana kadarki init ve araç adımları
    status 'ZAMAN_ASIMI' ve boş cevapla döner; hiç olay yoksa None (Demo2/05, 21.12.2026:
    zaman aşımında Neon'un komut ve okuma kaydı tamamen kayboluyordu)."""
    init, sonuc, adimlar = {}, None, {}
    for satir in s.splitlines():
        satir = satir.strip()
        if not satir.startswith("{"):
            continue
        try:
            o = json.loads(satir)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        if o.get("event") == "init":
            init = o.get("init") or {}
        elif o.get("event") == "result":
            sonuc = o.get("result") or {}
        elif o.get("event") == "step_update":
            u = o.get("step_update") or {}
            if u.get("step_type") == "tool":
                ti = u.get("tool_info") or {}
                hata = ti.get("error") or {}
                adimlar[u.get("step_index")] = {
                    "ad": u.get("tool_name") or ti.get("name"), "parametreler": ti.get("parameters"),
                    "durum": u.get("state"),
                    "hata": (hata.get("message") if isinstance(hata, dict) else str(hata)) or None}
        elif "response" in o and "status" in o:   # --output-format json biçimi
            sonuc = o
    if sonuc is None:
        if not yarim or not (init or adimlar):
            return None
        sonuc = {"status": "ZAMAN_ASIMI", "response": ""}
    d = dict(sonuc)
    d.setdefault("model", init.get("model"))
    d["permission_mode"] = init.get("permission_mode")
    d["araclar"] = [adimlar[k] for k in sorted(adimlar, key=lambda x: (x is None, x))]
    return d


def reddedilenler(d: dict) -> list:
    """agy'nin denied_actions alanı + izin denetimine takılan araç adımları."""
    red = d.get("denied_actions") or []
    red = list(red) if isinstance(red, list) else [red]
    for a in d.get("araclar") or []:
        if a.get("durum") == "ERROR" and "permission" in str(a.get("hata") or "").lower():
            red.append({"arac": a.get("ad"), "parametreler": a.get("parametreler"), "hata": a.get("hata")})
    return red


WEB_ARACLARI = {"search_web", "read_url_content", "open_browser_url", "read_browser_page",
                "browser_subagent", "read_resource"}


def web_adimlari(d: dict) -> list[str]:
    """Web adımları: arama sorgusu ya da URL, durumuyla (ör. `search_web: "x" (DONE)`)."""
    sonuc = []
    for a in d.get("araclar") or []:
        ad = str(a.get("ad") or "")
        if ad in WEB_ARACLARI or "url" in ad or ad.startswith("browser") or "web" in ad:
            par = a.get("parametreler")
            if isinstance(par, dict):
                deger = "; ".join(f"{k}={v}" for k, v in par.items()
                                  if isinstance(v, str) and v.strip())
            else:
                deger = str(par or "")
            sonuc.append(f"{ad}: {deger} ({a.get('durum')})")
    return sonuc


def okunanlar(d: dict) -> list[str]:
    """Başarıyla biten okuma adımlarının yolları (read_file, view_file, list_dir, ...)."""
    yollar = []
    for a in d.get("araclar") or []:
        if a.get("durum") == "DONE" and isinstance(a.get("parametreler"), dict):
            for k, v in a["parametreler"].items():
                if isinstance(v, str) and v.startswith("/") and k.lower() in {
                        "path", "absolutepath", "file_path", "directorypath", "searchpath", "uri"}:
                    yollar.append(f"{a.get('ad')}:{_kisa_yol(v)}")
    return yollar


def _giris_hatasi_mi(metin: str) -> bool:
    m = metin.lower()
    return any(i in m for i in GIRIS_IPUCLARI)


BWRAP = Path("/usr/bin/bwrap")
# agy'nin kendi durumunu (giriş, konuşmalar, günlük) tuttuğu yerler; kafeste görünür kalır.
AGY_DURUM = [Path.home() / ".gemini", Path.home() / ".local" / "share" / "antigravity",
             Path.home() / ".cache" / "antigravity", Path.home() / ".config" / "antigravity",
             Path.home() / ".config" / "Antigravity"]


_G = Path.home() / ".gemini"
# agy durumunun içinde komutlara gösterilmeyecek yerler (20.12.2026, denetçi sınaması): eski
# konuşmalar, "brain" ve örtük hafıza önceki konsey turlarında okunan Trade içeriğini (sonuçlar
# dahil) taşır; yeniden hesabın bağımsızlığını bozar. IDE durumu ve profili (çerezler) CLI'ya
# gerekmez. Kafeste bunların üstü boş tmpfs ile örtülür; agy yeni konuşmasını oraya yazar,
# kafesle birlikte silinir (konuşmanın tamamı akıştan kayda zaten geçer).
AGY_GECMIS = [_G / "antigravity-cli" / x for x in ("conversations", "brain", "implicit", "media_cas",
                                                   "persistent_terminals", "log")] + \
             [_G / "antigravity", _G / "history", _G / "tmp", Path.home() / ".config" / "Antigravity"]
# Tek dosya olarak duran geçmiş: kafeste boş bir geçici dosya bağlanır.
AGY_GECMIS_DOSYA = [_G / "antigravity-cli" / x for x in ("conversation_summaries.db", "conversation_summaries.db-shm",
                                                         "conversation_summaries.db-wal", "cli.log")]
# Komutların kalıcı olarak değiştirmemesi gereken agy ayarları (gelecek konsey çağrılarını
# etkilerdi): kafeste salt okunur.
AGY_AYAR = [_G / "settings.json", _G / "config", _G / "trustedFolders.json"]


def kafes_oneki(gorunur: list[Path], salt_okunur: list[Path] = (), gecici: Path | None = None) -> list[str]:
    """agy'yi bubblewrap kafesinde çalıştıran önek. Ev dizini ve /tmp boş tmpfs ile
    örtülür; yalnızca agy'nin kendi dosyaları, `gorunur` (okuma-yazma) ve `salt_okunur`
    klasörler geri bağlanır. Neden (sınama, 20.12.2026): agy'nin --sandbox'ı komutların
    dosya erişimini çalışma klasörüyle SINIRLAMIYOR (/tmp ve ~/.cache okunup yazılabildi);
    sınırı işletim sistemi koyar, agy'nin kendisi de kafesin içinde çalışır.
    agy durumunun içindeki geçmiş (AGY_GECMIS, AGY_GECMIS_DOSYA) örtülür, ayarları
    (AGY_AYAR) salt okunurdur. gecici: geçmiş dosyalarının yerine bağlanacak boş
    dosyaların klasörü (yoksa tek dosyalar örtülmez)."""
    ev = str(Path.home())
    on = [str(BWRAP), "--dev-bind", "/", "/", "--tmpfs", ev, "--tmpfs", "/tmp",
          "--ro-bind", str(AGY), str(AGY)]
    for p in AGY_DURUM:
        if p.exists():
            on += ["--bind", str(p), str(p)]
    for p in AGY_GECMIS:
        if p.is_dir():
            on += ["--tmpfs", str(p)]
    if gecici is not None:
        for i, p in enumerate(AGY_GECMIS_DOSYA):
            if p.is_file():
                bos = Path(gecici) / f"bos_{i}"
                bos.write_bytes(b"")
                on += ["--bind", str(bos), str(p)]
    for p in AGY_AYAR:
        if p.exists():
            on += ["--ro-bind", str(p), str(p)]
    for p in salt_okunur:
        on += ["--ro-bind", str(p), str(p)]
    for p in gorunur:
        on += ["--bind", str(p), str(p)]
    return on + ["--die-with-parent", "--"]


AGY_KIPLERI = ("plan", "accept-edits")   # "auto" ve --dangerously-skip-permissions kullanılmaz
KAFES_PAKETLERI = ("pandas", "numpy", "pyarrow", "scipy", "statsmodels")


def kafes_paketleri(adlar=KAFES_PAKETLERI) -> list[Path]:
    """Kafeste python3'ün içe aktarabilmesi için salt okunur bağlanacak yollar: verilen
    dağıtımlar ve (ek/extra olmayan) bağımlılıkları, yalnızca ev dizinindeki kurulumları.
    Her dağıtımın RECORD'undaki üst düzey girdiler (paket klasörü, .dist-info, .libs, tek
    dosyalık modül) tek tek bağlanır; site-packages'ın geri kalanı ve ev dizini kapalı
    kalır. Neden: pandas vb. ~/.local altında kurulu, kafes ev dizinini boş tmpfs ile örter
    (20.12.2026). Sistemdeki (/usr) kurulumlar kafeste zaten görünür."""
    from importlib import metadata
    try:
        from packaging.requirements import Requirement
    except ImportError:  # pragma: no cover
        Requirement = None
    ev = Path.home().resolve()
    gorulen, kuyruk, yollar = set(), list(adlar), []
    while kuyruk:
        ad = re.sub(r"[-_.]+", "-", kuyruk.pop(0)).lower()
        if ad in gorulen:
            continue
        gorulen.add(ad)
        try:
            dag = metadata.distribution(ad)
        except metadata.PackageNotFoundError:
            continue
        for r in dag.requires or []:
            if Requirement is not None:
                try:
                    req = Requirement(r)
                except Exception:
                    continue
                if req.marker is not None and not req.marker.evaluate({"extra": ""}):
                    continue
                kuyruk.append(req.name)
            elif "extra ==" not in r:
                kuyruk.append(re.match(r"[A-Za-z0-9._-]+", r).group(0))
        taban = Path(dag.locate_file("")).resolve()
        if ev not in taban.parents:
            continue
        ust = {Path(str(f)).parts[0] for f in (dag.files or []) if Path(str(f)).parts}
        for u in sorted(ust - {"..", "__pycache__"}):
            p = taban / u
            if p.exists() and p not in yollar:
                yollar.append(p)
    return yollar


def agy_cagir(prompt: str, ayar: dict, model: str = NEON_MODEL,
              calisma: Path | None = None, kafes: bool = False,
              salt_okunur: list[Path] = (), mod: str = "plan",
              zaman_asimi: int = ZAMAN_ASIMI) -> dict:
    """Neon'u boş bir geçici klasörde, plan modunda ve sandbox'ta çağırır.
    mod: agy yürütme kipi. Konsey plan kipindedir (yalnızca okur). Denetçi plan kipinde
      çalışamaz: 20.12.2026 sınamasında Neon planı yazıp onay bekledi, betik çalıştırmadı;
      denetçi `accept-edits` kullanır (izin listesi yine uygulanır, kafes sınırı koyar).
    calisma: verilirse agy bu klasörde çalışır (silinmez; sınama ve denetçi kopyası için).
    kafes: True ise agy bubblewrap kafesinde, paylaşılan sunucusuz (--no-server) çalışır;
      yalnızca calisma, izin dosyası ve salt_okunur klasörler görünür (kafes_oneki).
    Döner: {'json': ham JSON, 'sure': sn, 'komut': argv (prompt kısaltılmış)}."""
    if len(prompt.encode()) > PROMPT_SINIRI:
        raise KonseyHatasi(f"Prompt {len(prompt.encode())} bayt; sınır {PROMPT_SINIRI}. Soruyu "
                           "kısalt ya da Neon'a dosya yolunu ver (Trade içindeyse okuyabilir).")
    if not AGY.exists():
        raise KonseyHatasi(f"agy bulunamadı: {AGY}")
    GECICI_KOK.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="cagri_", dir=GECICI_KOK))
    try:
        if calisma is None:
            calisma = tmp / "calisma"
            calisma.mkdir()
        ayar_yolu = tmp / "izin.json"
        ayar_yolu.write_text(json.dumps(ayar, ensure_ascii=False, indent=2))
        # --disable-slash-commands KULLANILMAZ: agy onunla plan modunu kapatıyor (19.12.2026
        # sınaması: "--mode plan has no effect while slash command expansion is disabled").
        if mod not in AGY_KIPLERI:
            raise KonseyHatasi(f"agy kipi: {' | '.join(AGY_KIPLERI)}")
        argv = [str(AGY), "-p", prompt, "--model", model, "--mode", mod, "--sandbox",
                "--settings", str(ayar_yolu), "--output-format", "stream-json"]
        if kafes:
            # Paylaşılan sunucu kafesin dışında çalışır; araçlar orada koşmasın diye kapalı.
            argv = kafes_oneki([calisma, tmp], list(salt_okunur), gecici=tmp) + argv + ["--no-server"]
        assert "--dangerously-skip-permissions" not in argv
        t0 = time.time()
        try:
            r = subprocess.run(argv, cwd=calisma, capture_output=True, text=True,
                               timeout=zaman_asimi, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            def _metin(x):
                return x.decode(errors="replace") if isinstance(x, bytes) else str(x or "")
            cikti = " ".join(_metin(x) for x in (e.stdout, e.stderr) if x)
            if _giris_hatasi_mi(cikti):
                raise KonseyHatasi(GIRIS_MESAJI)
            raise ZamanAsimi(f"agy {zaman_asimi} sn içinde bitmedi.",
                             yarim=_akis_ayikla(_metin(e.stdout), yarim=True), sure=time.time() - t0)
        sure = time.time() - t0
        d = _akis_ayikla(r.stdout)
        if r.returncode != 0 or d is None:
            metin = (r.stdout + "\n" + r.stderr).strip()
            if _giris_hatasi_mi(metin):
                raise KonseyHatasi(GIRIS_MESAJI)
            raise KonseyHatasi(f"agy hata verdi (çıkış kodu {r.returncode}, {sure:.0f} sn): "
                               f"{metin[-600:] or '(çıktı yok)'}\nOturum kapalıysa kullanıcı "
                               "`~/.local/bin/agy login` çalıştırmalı.")
        if _giris_hatasi_mi(str(d.get("status", ""))) or (
                not str(d.get("response") or "").strip() and _giris_hatasi_mi(json.dumps(d))):
            raise KonseyHatasi(GIRIS_MESAJI)
        return {"json": d, "sure": sure, "stderr": r.stderr.strip()[-2000:],
                "komut": [a if a != prompt else f"<prompt {len(prompt)} karakter>" for a in argv]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- prompt

def _ortak_baglam(girisim: Path | None, ayar: dict) -> str:
    kok = KOK.resolve()
    # Yalnızca Trade içindeki yasaklar yazılır: mühürlü görüşün ve Trade dışındaki gizli
    # klasörlerin yolu Neon'a söylenmez (okuyamasa da nerede durduğunu bilmesin).
    yasak = [y for d in ayar["permissions"]["deny"] if d.startswith("read_file(")
             for y in [d[len("read_file("):-1]] if y == str(kok) or y.startswith(str(kok) + "/")]
    g = ""
    if _evren_mi(girisim):
        g = (f"\nBu soru şu veri evreniyle ilgili: {girisim.resolve()}\n"
             f"Önce o klasördeki GIRISIM_LISTESI.md dosyasını oku.\n")
    elif girisim is not None:
        g = (f"\nBu soru şu girişimle ilgili: {girisim.resolve()}\n"
             f"Önce o klasördeki KARAR_GUNLUGU.md ve DENEME_DEFTERI.jsonl dosyalarını, sonra "
             f"{girisim.resolve().parent / 'GIRISIM_LISTESI.md'} dosyasını oku. Kod girişimin kod/ "
             "klasöründe olabilir.\n")
    return f"""Sen Gemini Neon'sun ve üç kişilik bir konseyin üyesisin: kullanıcı (Türkiye'de yaşayan tek bir trader; son söz onun), yürütücü ajan Claude ve sen. Kullanıcıyla birlikte kantitatif bir trading modeli geliştiriyoruz. Çalışma kuralları {kok / 'Metodoloji.md'} dosyasında; konsey, o belgenin §5'indeki "birlikte karar verilen anlarda" toplanır. Önce o belgeyi oku.

Konsey kuralları: Oylama yok, karar kullanıcınındır. İki modelin aynı şeyi söylemesi kanıt sayılmaz; bu yüzden uzlaşmaya çalışma, kendi muhakemeni söyle. Görüşler, özellikle ayrılıklar, karar günlüğüne yazılır.

Bağımsızsın: Metodoloji bağlam içindir, sana bağlayıcı değildir. Bir kuralın, sorunun kendisinin ya da sorudaki çerçevenin yanlış olduğunu düşünüyorsan bunu söyle; soruda olmayan bir seçeneği önerebilir, soruyu yeniden çerçeveleyebilirsin.

Dosya erişimi: Yalnızca dosya okuyabilirsin; kök: {kok} (mutlak yol kullan). Dosya yazamaz, komut çalıştıramaz, MCP aracı kullanamazsın. Web'de arama yapabilir ve sayfa okuyabilirsin; her arama ve okunan her sayfa kayda geçer; kullandığın web kaynaklarını cevabında belirt. Şu klasörler okumaya kapalı (ham ve kilitli veri; denersen reddedilir, deneme): {', '.join(yasak)}; Trade dışındaki yollar da kapalı. Kapalı bir yere erişmen gerektiğini düşünürsen bunu cevabında söyle.{g}
Cevap Türkçe olsun. Biçim serbest; yalnızca kanıtı (hangi dosya, hangi satır, hangi kaynak), varsayımı ve bilinmeyeni ayırt edilebilir yaz ve sonunda okuduğun dosyaları listele.
"""


def tur1_promptu(soru: str, girisim: Path | None, ayar: dict, an: int | None) -> str:
    an_metni = f"\nKarar anı: §5.{an} ({AN_ADLARI[an]}).\n" if an else ""
    return (_ortak_baglam(girisim, ayar) + f"""
Bu birinci tur. Senden BAĞIMSIZ görüşün isteniyor; Claude'un görüşünü görmüyorsun, ikinci turda göreceksin.{an_metni}
Cevabın en başına görüşünü bir iki cümleyle yaz (iki görüşü yan yana koyabilmek için); gerisini istediğin gibi yaz.

SORU (başı ve sonu <<< >>>):
<<<
{soru.strip()}
>>>
""")


def tur2_promptu(soru: str, neon1: str, claude: str, claude_model: str,
                 girisim: Path | None, ayar: dict) -> str:
    return (_ortak_baglam(girisim, ayar) + f"""
Bu ikinci tur: karşılıklı hata denetimi. Aşağıda soru, birinci turdaki kendi görüşün ve Claude'un ({claude_model}) görüşü var. Claude kendi görüşünü senin birinci tur cevabını görmeden, Tur 1'den önce yazdı ve mühürledi; sonradan değiştirmedi. Claude da şu anda ayrıca senin birinci tur görüşündeki hataları yazdı; onu görmüyorsun.

Görevin Claude'un görüşündeki HATALARI bulmak: yanlış sayı ya da hesap, yanlış okunmuş belge ya da kaynak, atlanmış ya da yanlış uygulanmış kural, iç çelişki, ileriye bakma gibi teknik hata. Her hatayı kanıtıyla (dosya, satır, hesap) yaz. Kendi birinci tur görüşünde fark ettiğin hataları da ayrıca yaz.

Kendi önerini DEĞİŞTİRME ve "son görüş" yazma; görüşler birleştirilmez, iki öneri kullanıcıya yan yana gider ve seçimi o yapar. Bir tercihte (hangi aday, hangi sıra) Claude'dan ayrılıyorsan onu tartışma; en sonda "Ayrılıklar" başlığı altında her birini tek satırla adlandır. Hata yoksa "hata bulmadım" de.

SORU:
<<<
{soru.strip()}
>>>

SENİN BİRİNCİ TUR GÖRÜŞÜN:
<<<
{neon1.strip()}
>>>

CLAUDE'UN GÖRÜŞÜ:
<<<
{claude.strip()}
>>>
""")


# ---------------------------------------------------------------- kayıt

KAYIT_ADI = "KONSEY.jsonl"
SONUC_ALANLARI = ("durum", "status", "cevap", "conversation_id", "usage", "agy_model",
                  "permission_mode", "reddedilen", "okunanlar", "web", "sure", "stderr", "hata")


def soru_ozeti(soru: str) -> str:
    return hashlib.sha256(soru.strip().encode()).hexdigest()[:16]


def kayit_dosyasi(girisim: Path | None) -> Path:
    """Asıl kayıt (yalnızca araç yazar; kanca korur)."""
    return (girisim / KAYIT_ADI) if girisim is not None else KONSEY_KAYIT


def _evren_mi(hedef: Path | None) -> bool:
    """Hedef bir veri evreni klasörü mü (Girisimler/<Evren>), girişim değil mi?"""
    return hedef is not None and hedef.resolve().parent == GIRISIM_KOK.resolve()


def ozet_dosyasi(girisim: Path | None) -> Path:
    """Türetilmiş okunabilir görünüm: girişimde KARAR_GUNLUGU.md, evrende ve yönetimde
    KONSEY_GUNLUGU.md."""
    if girisim is None:
        return KONSEY_DOSYASI
    return girisim / ("KONSEY_GUNLUGU.md" if _evren_mi(girisim) else "KARAR_GUNLUGU.md")


def _hedef_adi(girisim: Path | None) -> str:
    if girisim is None:
        return "yonetim"
    return f"evren {girisim.name}" if _evren_mi(girisim) else f"{girisim.parent.name}/{girisim.name}"


def kayitlar(dosya: Path) -> list[dict]:
    if not dosya.exists():
        return []
    return [json.loads(s) for s in dosya.read_text().splitlines() if s.strip()]


def _ekle(dosya: Path, kayit: dict, kimlik=None) -> dict:
    """Sona ekler: sıra no, zaman, önceki hash ve kendi hash'i (defter ile aynı zincir).
    kimlik: yeni numarayı veren fonksiyon (dosya -> 'K001'). Okuma, numara ve ekleme tek
    kilit altındadır; aynı anda yazan iki oturum aynı numarayı alamaz, zinciri koparamaz."""
    with defter.yazma_kilidi(dosya):
        onceki = kayitlar(dosya)
        if kimlik is not None:
            kayit = {**kayit, "kimlik": kimlik(dosya)}
        kayit = {"no": len(onceki) + 1, "zaman": _simdi_iso(time.time()), **kayit,
                 "onceki": onceki[-1]["hash"] if onceki else None}
        kayit["hash"] = defter._hash(kayit)
        with dosya.open("a") as f:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    return kayit


def dogrula(girisim: str | Path | None = None, evren: str | None = None) -> list[str]:
    """Konsey kaydını denetler; sorun listesi döner (boşsa sorun bulunmadı).
    Hash zinciri ve sıra; git'teki her sürüm mevcut dosyanın başı mı (yalnızca sona
    ekleme); git geçmişinden çıkarılmış konsey commit'i (reflog)."""
    g = _girisim(girisim, evren)
    return zincir_dogrula(kayit_dosyasi(g), f"konsey: {_hedef_adi(g)} ")


def zincir_dogrula(dosya: Path, onek: str) -> list[str]:
    """Hash zincirli JSONL kaydını denetler (konsey ve denetim kaydı). onek: bu kayda ait
    commit mesajlarının başı; reflog'da olup geçmişte olmayan commit aranır."""
    if not dosya.exists():
        return []
    sorunlar, onceki = [], None
    satirlar = [s for s in dosya.read_text().splitlines() if s.strip()]
    for i, s in enumerate(satirlar, 1):
        try:
            k = json.loads(s)
        except ValueError:
            sorunlar.append(f"satır {i}: JSON değil")
            continue
        if k.get("no") != i:
            sorunlar.append(f"satır {i}: sıra numarası {k.get('no')}")
        if k.get("onceki") != onceki:
            sorunlar.append(f"satır {i}: zincir kopuk (önceki hash uyuşmuyor)")
        if defter._hash(k) != k.get("hash"):
            sorunlar.append(f"satır {i}: içerik değiştirilmiş (hash uyuşmuyor)")
        onceki = k.get("hash")
    if defter._depoda_mi(dosya):
        for surum in defter._gecmis_surumler(dosya):
            commitli = [s for s in surum.splitlines() if s.strip()]
            if satirlar[:len(commitli)] != commitli:
                sorunlar.append(f"git'teki bir sürümün {len(commitli)} satırı mevcut dosyanın başıyla "
                                "uyuşmuyor (satır silinmiş, değiştirilmiş ya da geri alınmış)")
                break
        reflog = defter._git("log", "--walk-reflogs", "--format=%H%x09%s").stdout.splitlines()
        gecmis = set(defter._git("log", "--format=%H").stdout.split())
        for h, _, m in (x.partition("\t") for x in reflog):
            if m.startswith(onek) and h not in gecmis:
                sorunlar.append(f"git geçmişinden çıkarılmış {onek.split(':')[0]} commit'i: {h[:8]} '{m}'")
                break
    return sorunlar


def _sonraki_kimlik(dosya: Path) -> str:
    nolar = [int(k["kimlik"][1:]) for k in kayitlar(dosya) if re.fullmatch(r"K\d+", str(k.get("kimlik")))]
    return f"K{max(nolar, default=0) + 1:03d}"


def _tur1_sorulmalari(kayit: list[dict]) -> list[dict]:
    """Her Tur 1 isteği (taşınmış eski kayıtlar dahil): yeniden sorma görünür olsun diye."""
    return [k for k in kayit if k["tur"] == "tur1_istek" or (k["tur"] == "tur1" and k.get("tasima"))]


def _alinti(metin: str) -> str:
    satirlar = metin.strip("\n").splitlines() or [""]
    return "\n".join(("> " + s) if s else ">" for s in satirlar)


def _bolume_ekle(dosya: Path, blok: str, baslik: str = BASLIK) -> None:
    """Bloğu `baslik` ('## Konsey') bölümünün sonuna ekler; bölüm yoksa dosyanın sonunda açar.
    Kilit altında: aynı anda yazan ikinci oturum birincinin bloğunu silmez."""
    with defter.yazma_kilidi(dosya):
        _bolume_yaz(dosya, blok, baslik)


def _bolume_yaz(dosya: Path, blok: str, baslik: str) -> None:
    if not dosya.exists():
        if _evren_mi(dosya.parent):
            dosya.write_text(f"# Konsey günlüğü: {dosya.parent.name} (evren düzeyindeki sorular)\n\n"
                             "Bu evrenin hipotez seçimi, arama alanı ve yeni girişim anlarında Neon'un "
                             "ve Claude'un görüşleri. Bu dosya türetilmiş görünümdür; asıl kayıt "
                             "`KONSEY.jsonl` (yalnızca araç yazar). Karar kullanıcınındır.\n\n")
        else:
            dosya.write_text("# Konsey günlüğü (girişim dışı sorular)\n\nYönetim ve metodoloji "
                             "düzeyindeki §5 anlarında Neon'un ve Claude'un görüşleri. Bu dosya türetilmiş "
                             "görünümdür; asıl kayıt `KONSEY.jsonl` (yalnızca araç yazar). Karar "
                             "kullanıcınındır.\n\n")
    satirlar = dosya.read_text().splitlines()
    basliklar, blokta = [], False
    for n, s in enumerate(satirlar):
        if s.lstrip().startswith("```"):
            blokta = not blokta
        elif not blokta and re.match(r"#{1,2} ", s):
            basliklar.append((n, s.rstrip()))
    blok_satir = blok.rstrip("\n").split("\n")
    i = next((n for n, s in basliklar if s == baslik), None)
    if i is None:
        while satirlar and not satirlar[-1].strip():
            satirlar.pop()
        satirlar += ["", baslik, "", *blok_satir]
    else:
        j = next((n for n, _ in basliklar if n > i), len(satirlar))  # sonraki # ya da ## başlığı
        k = j
        while k > i + 1 and not satirlar[k - 1].strip():
            k -= 1
        satirlar[k:k] = ["", *blok_satir] + ([""] if j < len(satirlar) else [])
    dosya.write_text("\n".join(satirlar).rstrip("\n") + "\n")


def _commit(girisim: Path | None, dosyalar: list[Path], mesaj: str, onek: str = "konsey") -> None:
    """Konsey kaydını ve görünümünü, yalnızca onları içeren bir commit'le çapalar.
    Başarısızsa kayıt diskte kalır; uyarı stderr'e yazılır (`konsey-dogrula` görür).
    onek: commit mesajının başı (denetci.py 'denetim' kullanır)."""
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
                r = defter._git("commit", "-q", "-m", f"{onek}: {_hedef_adi(girisim)} {mesaj}", "--", *goreli)
                if r.returncode != 0:
                    raise RuntimeError(r.stderr.strip())
    except Exception as e:
        print(f"UYARI: {onek} commit'i yapılamadı ({e}); kayıt diskte, git çapası eksik.", file=sys.stderr)


def _durum(cevap: str, status: str) -> str:
    if not cevap.strip():
        return "bos"
    if status.lower() not in {"success", "ok", "completed", "complete", "done"}:
        return "hata"
    return "tamam"


def _sonuc_alanlari(s: dict) -> dict:
    d = s["json"]
    cevap, status = str(d.get("response") or ""), str(d.get("status", "?"))
    return {"durum": _durum(cevap, status), "status": status, "cevap": cevap,
            "conversation_id": d.get("conversation_id"), "usage": d.get("usage"),
            "agy_model": d.get("model"), "permission_mode": d.get("permission_mode"),
            "reddedilen": reddedilenler(d), "okunanlar": okunanlar(d), "web": web_adimlari(d),
            "sure": round(s["sure"], 1), "stderr": s.get("stderr") or None}


def uyarilar(k: dict) -> list[str]:
    u = []
    if k.get("durum") == "hata" and k.get("hata"):
        u.append(f"⚠ ÇAĞRI BAŞARISIZ: {_tek_satir(k['hata'], 300)}")
    elif not str(k.get("cevap") or "").strip():
        u.append("⚠ NEON'UN CEVABI BOŞ. Bu tur görüş sayılmaz.")
    if k.get("status") and str(k["status"]).lower() not in {"success", "ok", "completed", "complete", "done"}:
        u.append(f"⚠ agy durumu: {k['status']!r}.")
    if k.get("reddedilen"):
        u.append(f"⚠ REDDEDİLEN EYLEMLER ({len(k['reddedilen'])}): Neon izin dışı bir şey denedi; aşağıda.")
    return u


def _tek_satir(m, n: int = 2000) -> str:
    m = " ".join(str(m or "").split()).replace("`", "'")
    return m if len(m) <= n else m[:n] + "…"


def _neon_satirlari(istek: dict, k: dict) -> list[str]:
    red, web, oku = k.get("reddedilen") or [], k.get("web") or [], k.get("okunanlar") or []
    return [f"- **Neon:** Gemini `{istek.get('neon_model')}` (agy'nin bildirdiği model: "
            f"`{k.get('agy_model') or '?'}`) · agy {istek.get('agy_surum')} · plan modu, sandbox, izin "
            f"kipi `{k.get('permission_mode') or '?'}` · conversation_id `{k.get('conversation_id') or '?'}` · "
            f"{k.get('sure') or 0:.0f} sn",
            f"- **Token kullanımı:** `{json.dumps(k.get('usage'), ensure_ascii=False)}`",
            f"- **agy durumu:** `{k.get('status') or k.get('durum')}`"
            + (f" · stderr: `{_tek_satir(k.get('stderr'))}`" if k.get("stderr") else ""),
            "- **Reddedilen eylemler:** " + ("yok" if not red else
                                             f"**{len(red)}** ⚠ `{_tek_satir(json.dumps(red, ensure_ascii=False))}`"),
            f"- **Web ({len(web)}):** " + (", ".join(f"`{_tek_satir(w, 300)}`" for w in web) or "yok"),
            f"- **Okuduğu yollar ({len(oku)}):** " + (", ".join(f"`{y}`" for y in oku[:60]) or "yok")
            + (" …" if len(oku) > 60 else ""),
            f"- **İzin:** {izin_ozeti(istek['izin']) if istek.get('izin') else '?'}"]


def _md_tur1(istek: dict, k: dict, onceki: list[dict]) -> str:
    ayni = [x for x in onceki if x.get("soru_hash") == istek["soru_hash"]]
    an = istek.get("an")
    blok = [f"### {k['kimlik']} · Tur 1 · {k['zaman']}", ""]
    blok += [f"**{u}**" for u in uyarilar(k)] + ([""] if uyarilar(k) else [])
    blok += [f"- **Asıl kayıt:** `{KAYIT_ADI}` no {istek['no']} (istek) ve {k['no']} (sonuç); bu blok "
             "türetilmiş görünümdür",
             f"- **Sorulma:** bu kayıttaki {len(onceki) + 1}. Tur 1; aynı soru (`sha256:{istek['soru_hash']}`) "
             f"{len(ayni) + 1}. kez" + ("" if not onceki else " · önceki Tur 1'ler: " + ", ".join(
                 f"{x['kimlik']} ({x['zaman'][:10]}, “{_tek_satir(x.get('soru'), 50)}”)" for x in onceki[-5:])),
             f"- **Kullanıcı onayı:** {istek.get('onay')}" + (f" · §5.{an} ({AN_ADLARI[an]})" if an else ""),
             f"- **Claude'un görüşü mühürlendi:** `{istek['claude_model']}` · `sha256:{istek['muhur']}` "
             "(Trade dışında; Neon'a gösterilmedi, izin ayarında yasak; metni Tur 2'de yazılır)"]
    blok += _neon_satirlari(istek, k)
    blok += ["", "**Soru metni:**", "", _alinti(istek["soru"]), "",
             "**Neon'un görüşü (Tur 1, Claude'un görüşünü görmeden; ham):**", "",
             _alinti(k["cevap"]) if str(k.get("cevap") or "").strip() else "> (boş)"]
    return "\n".join(blok)


def _md_tur2(istek: dict, k: dict) -> str:
    blok = [f"### {k['kimlik']} · Tur 2 · {k['zaman']}", ""]
    blok += [f"**{u}**" for u in uyarilar(k)] + ([""] if uyarilar(k) else [])
    blok += [f"- **Asıl kayıt:** `{KAYIT_ADI}` no {istek['no']} (istek) ve {k['no']} (sonuç)",
             f"- **Claude:** `{istek['claude_model']}` · mühür `sha256:{istek['muhur']}` Tur 1 kaydıyla eşleşti"]
    blok += _neon_satirlari(istek, k)
    blok += ["", f"**Claude'un mühürlü görüşü (`{istek['claude_model']}`, Tur 1'den önce yazıldı):**", "",
             _alinti(istek["claude"]), ""]
    if istek.get("claude_denetim"):
        blok += [f"**Claude'un hata denetimi (Neon'un Tur 1'i üzerine; Neon'un Tur 2'sinden önce yazıldı, "
                 f"`sha256:{istek['claude_denetim_hash']}`):**", "", _alinti(istek["claude_denetim"]), ""]
    blok += ["**Neon'un hata denetimi (Tur 2, Claude'un görüşü üzerine; ham):**", "",
             _alinti(k["cevap"]) if str(k.get("cevap") or "").strip() else "> (boş)", "",
             "_Görüşler birleştirilmez: iki Tur 1 önerisi kullanıcıya yan yana, ayrılıklar seçenek olarak "
             "gelir. Bulunan hatalar düzeltilir; tercih ve karar kullanıcınındır. İki modelin anlaşması "
             "kanıt sayılmaz._"]
    return "\n".join(blok)


def _girisim(girisim: str | Path | None, evren: str | None = None) -> Path | None:
    """Kaydın hedefi: girişim klasörü, veri evreni klasörü (Girisimler/<Evren>; evren
    düzeyindeki sorular: hipotez seçimi, arama alanı, yeni girişim) ya da None (yönetim ve
    metodoloji; depo kökü). Evren kaydı v2.18 sonrası eklendi (kullanıcı kararı, 21.12.2026):
    evren kararları kökteki yönetim kaydına karışıyor ve demo temizliğinde silinemiyordu."""
    if girisim not in (None, "") and evren not in (None, ""):
        raise KonseyHatasi("--girisim ve --evren birlikte verilmez: soru ya bir girişime ya bir evrene aittir.")
    if evren not in (None, ""):
        e = GIRISIM_KOK / str(evren)
        if not e.is_dir() or not _evren_mi(e):
            raise KonseyHatasi(f"Veri evreni bulunamadı: {evren} (beklenen: {GIRISIM_KOK}/<Evren>).")
        return e
    return None if girisim in (None, "") else defter.girisim_yolu(girisim)


def _ucucu_mu(yol: str | Path) -> bool:
    p = Path(os.path.abspath(yol))
    gercek = Path(yol).resolve()
    return any(k == q or k in q.parents for k in UCUCU_KOKLER for q in (p, gercek))


def _muhur_oku(yol: str | Path) -> tuple[Path, str, str]:
    """(yol, metin, sha256). Dosya Trade dışında ve dolu olmalı."""
    p = Path(yol)
    if not p.is_file():
        raise KonseyHatasi(f"Claude'un mühürlü görüş dosyası yok: {p}")
    gercek, kok = p.resolve(), KOK.resolve()
    if gercek == kok or kok in gercek.parents or KOK in Path(os.path.abspath(p)).parents:
        raise KonseyHatasi(f"Mühürlü görüş Trade içinde ({p}); Neon Trade'i okuyabilir. Görüşü "
                           f"Trade dışına yaz (ör. {MUHUR_KOK}/).")
    ham = p.read_bytes()
    metin = ham.decode()
    if not metin.strip():
        raise KonseyHatasi("Claude'un görüş dosyası boş.")
    return p, metin, hashlib.sha256(ham).hexdigest()


def _cagir_ve_kaydet(dosya: Path, g: Path | None, tur: str, istek: dict,
                     prompt: str, ayar: dict, model: str) -> dict:
    """İstek zaten kayıtlı ve commit'li. Neon'u çağırır; sonucu (hata dahil) kaydeder."""
    ortak = {a: istek[a] for a in ("kimlik", "soru_hash", "muhur", "claude_model")}
    try:
        s = agy_cagir(prompt, ayar, model)
    except KonseyHatasi as e:
        _ekle(dosya, {"tur": tur, **ortak, "durum": "hata", "hata": str(e)})
        _commit(g, [dosya], f"{istek['kimlik']} {tur} hata")
        raise
    return _ekle(dosya, {"tur": tur, **ortak, **_sonuc_alanlari(s)})


def tur1(soru_yolu: str | Path, claude_yolu: str | Path, claude_model: str,
         girisim: str | Path | None = None, an: int | None = None,
         model: str = NEON_MODEL, gizli_ek: list[str] | None = None,
         onay: str = "yok (API'den çağrıldı; kanca sormadı)", evren: str | None = None) -> dict:
    """Claude'un görüşünü mühürler (hash) ve Neon'un bağımsız görüşünü alır. Önce istek
    kaydı yazılır ve commit'lenir (her soruluş görünür olur), sonra Neon çağrılır."""
    if not claude_model or not claude_model.strip() or " " in claude_model.strip():
        raise KonseyHatasi("Claude'un model adı ve sürümü gerekli (kural 5), boşluksuz: --claude-model.")
    soru = Path(soru_yolu).read_text()
    if not soru.strip():
        raise KonseyHatasi("Soru dosyası boş.")
    cy, _, muhur = _muhur_oku(claude_yolu)
    for ad, y, kok in (("Soru dosyası", soru_yolu, SORU_KOK), ("Mühürlü görüş", cy, MUHUR_KOK)):
        if _ucucu_mu(y):
            raise KonseyHatasi(f"{ad} yeniden başlatmada silinen bir yerde ({y}); Tur 2 aynı dosyayı "
                               f"ister. Kalıcı bir yere yaz (ör. {kok}/).")
    g = _girisim(girisim, evren)
    dosya, ozet = kayit_dosyasi(g), ozet_dosyasi(g)
    onceki = _tur1_sorulmalari(kayitlar(dosya))
    ayar = izin_ayari(gizli_ek, cy)
    istek = _ekle(dosya, {"tur": "tur1_istek", "kimlik": None,  # numara kilit altında verilir
                          "soru_hash": soru_ozeti(soru), "soru": soru, "muhur": muhur,
                          "claude_model": claude_model.strip(), "an": an, "onay": onay,
                          "neon_model": model, "agy_surum": agy_surumu(), "izin": ayar},
                  kimlik=_sonraki_kimlik)
    _commit(g, [dosya], f"{istek['kimlik']} tur 1 istek")
    k = _cagir_ve_kaydet(dosya, g, "tur1", istek, tur1_promptu(soru, g, ayar, an), ayar, model)
    _bolume_ekle(ozet, _md_tur1(istek, k, onceki))
    _commit(g, [dosya, ozet], f"{k['kimlik']} tur 1")
    return {"kimlik": k["kimlik"], "dosya": dosya, "ozet": ozet, "durum": k["durum"],
            "uyarilar": uyarilar(k), "zaman": k["zaman"], "reddedilen": k.get("reddedilen"),
            "usage": k.get("usage"), "conversation_id": k.get("conversation_id"),
            "agy": istek["agy_surum"], "model": model, "muhur": muhur, "neon1": k.get("cevap", ""),
            "web": k.get("web") or [], "sorulma": len(onceki) + 1}


def tur2(soru_yolu: str | Path, claude_yolu: str | Path,
         girisim: str | Path | None = None, model: str = NEON_MODEL,
         gizli_ek: list[str] | None = None, claude_denetim: str | Path | None = None,
         evren: str | None = None) -> dict:
    """Karşılıklı hata denetimi. Claude'un Neon'un Tur 1'i üzerine yazdığı hata denetimini
    (claude_denetim; Trade dışında, kalıcı) Neon'u çağırmadan önce kaydeder; sonra Neon'dan
    Claude'un görüşündeki hataları ister. Neon Claude'un denetimini görmez. Aynı soru için
    başarılı bir Tur 1 ister; Claude'un görüş dosyasının hash'i o Tur 1'in korunan
    kaydındaki mühürle eşleşmelidir."""
    soru = Path(soru_yolu).read_text()
    g = _girisim(girisim, evren)
    dosya, ozet = kayit_dosyasi(g), ozet_dosyasi(g)
    oz = soru_ozeti(soru)
    tum = kayitlar(dosya)
    t1 = [k for k in tum if k["tur"] == "tur1" and k.get("soru_hash") == oz and k.get("durum") == "tamam"]
    if not t1:
        raise KonseyHatasi(f"Bu soru (sha256:{oz}) için {_kisa_yol(str(dosya))} içinde başarılı bir "
                           "Tur 1 kaydı yok. Önce `konsey-tur1` (aynı soru dosyası, aynı girişim).")
    t1 = t1[-1]
    if any(k["tur"] == "tur2" and k.get("kimlik") == t1["kimlik"] and k.get("durum") == "tamam" for k in tum):
        raise KonseyHatasi(f"Bu soru için Tur 2 zaten yapıldı ({t1['kimlik']}).")
    if claude_denetim is None:
        raise KonseyHatasi("Tur 2 karşılıklı hata denetimidir: Claude'un Neon'un Tur 1'i üzerine yazdığı "
                           "hata denetimi gerekli (--claude-denetim; Trade dışında, kalıcı bir yerde).")
    dy, denetim, denetim_hash = _muhur_oku(claude_denetim)
    if _ucucu_mu(dy):
        raise KonseyHatasi(f"Claude'un hata denetimi yeniden başlatmada silinen bir yerde ({dy}). "
                           f"Kalıcı bir yere yaz (ör. {MUHUR_KOK}/).")
    cy, claude, muhur = _muhur_oku(claude_yolu)
    if muhur != t1.get("muhur"):
        raise KonseyHatasi(f"Claude'un görüşü Tur 1'deki mühürle eşleşmiyor (dosya sha256:{muhur[:16]}…, "
                           f"mühür sha256:{str(t1.get('muhur'))[:16]}…). Görüş Tur 1'den sonra değiştirilmiş; "
                           "reddedildi. Mühürlü metni değiştirmeden ver; düzeltme Tur 2'den sonra "
                           "günlüğe ayrı yazılır.")
    ayar = izin_ayari(gizli_ek, [cy, dy])
    istek = _ekle(dosya, {"tur": "tur2_istek", "kimlik": t1["kimlik"], "soru_hash": oz, "muhur": muhur,
                          "claude_model": t1["claude_model"], "claude": claude, "tur1_no": t1["no"],
                          "claude_denetim": denetim, "claude_denetim_hash": denetim_hash,
                          "neon_model": model, "agy_surum": agy_surumu(), "izin": ayar})
    _commit(g, [dosya], f"{t1['kimlik']} tur 2 istek")
    prompt = tur2_promptu(soru, t1.get("cevap", ""), claude, t1["claude_model"], g, ayar)
    k = _cagir_ve_kaydet(dosya, g, "tur2", istek, prompt, ayar, model)
    _bolume_ekle(ozet, _md_tur2(istek, k))
    _commit(g, [dosya, ozet], f"{k['kimlik']} tur 2")
    return {"kimlik": k["kimlik"], "dosya": dosya, "ozet": ozet, "durum": k["durum"],
            "uyarilar": uyarilar(k), "neon1": t1.get("cevap", ""), "neon2": k.get("cevap", ""),
            "reddedilen": k.get("reddedilen"), "usage": k.get("usage"),
            "conversation_id": k.get("conversation_id"), "agy": istek["agy_surum"], "model": model,
            "claude_model": t1["claude_model"], "web": k.get("web") or []}


# ---------------------------------------------------------------- taşıma (bir kez)

_MD_ISARET = re.compile(r"^<!-- konsey (.*?) -->\s*$")


def _md_alinti_sonra(blok: list[str], baslik: str) -> str:
    """`baslik` ile başlayan satırdan sonraki ilk alıntı bloğunun metni."""
    i = next((n for n, s in enumerate(blok) if s.startswith(baslik)), None)
    if i is None:
        return ""
    j = i + 1
    while j < len(blok) and not blok[j].startswith(">"):
        j += 1
    govde = []
    while j < len(blok) and blok[j].startswith(">"):
        govde.append(blok[j][2:] if blok[j].startswith("> ") else blok[j][1:])
        j += 1
    return "\n".join(govde).strip("\n")


def md_tasi(girisim: str | Path | None = None, aciklama: str = "") -> list[dict]:
    """Eski biçimdeki (yalnızca Markdown, `<!-- konsey ... -->` işaretli) konsey kayıtlarını
    korunan kayda taşır. Bir kez kullanılır; taşınan kimlik zaten kayıtlıysa reddeder.
    Neon çağrılmaz; alanlar Markdown'dan okunur ve kayda `tasima` notu düşülür."""
    g = _girisim(girisim)
    dosya, ozet = kayit_dosyasi(g), ozet_dosyasi(g)
    satirlar = ozet.read_text().splitlines()
    bas = [n for n, s in enumerate(satirlar) if re.match(r"^### K\d+ · Tur \d · ", s)]
    var = {(k.get("kimlik"), k["tur"]) for k in kayitlar(dosya)}
    yeni = []
    for x, n in enumerate(bas):
        son = bas[x + 1] if x + 1 < len(bas) else next(
            (m for m in range(n + 1, len(satirlar)) if re.match(r"#{1,2} ", satirlar[m])), len(satirlar))
        blok = satirlar[n:son]
        isaret = next((dict(p.split("=", 1) for p in m.group(1).split() if "=" in p)
                       for s in blok if (m := _MD_ISARET.match(s))), None)
        if not isaret:
            continue
        tur = "tur" + isaret["tur"]
        if (isaret["kimlik"], tur) in var:
            raise KonseyHatasi(f"{isaret['kimlik']} {tur} zaten {KAYIT_ADI}'da; taşıma yinelenmez.")
        metin = "\n".join(blok)
        bul = lambda d: (m.group(1) if (m := re.search(d, metin, re.M)) else None)
        usage = bul(r"Token kullanımı:\*\* `(.+?)`$")
        k = {"tur": tur, "kimlik": isaret["kimlik"], "soru_hash": isaret.get("soru"),
             "muhur": isaret.get("muhur"), "claude_model": isaret.get("claude_model"),
             "durum": isaret.get("durum"), "status": bul(r"agy durumu:\*\* `([^`]+)`"),
             "cevap": _md_alinti_sonra(blok, "**Neon'un"),
             "conversation_id": bul(r"conversation_id `([^`]+)`"),
             "usage": json.loads(usage) if usage else None,
             "agy_model": bul(r"agy'nin bildirdiği model: `([^`]+)`"),
             "agy_surum": bul(r"· agy ([\w.]+) ·"), "neon_model": bul(r"Gemini `([^`]+)`"),
             "sure": float(bul(r"· (\d+) sn") or 0), "reddedilen": [],
             "okunanlar": re.findall(r"`([^`]+)`", bul(r"Okuduğu yollar \(\d+\):\*\* (.+)$") or ""),
             "web": [], "ozgun_zaman": satirlar[n].rsplit("· ", 1)[-1].strip(),
             "tasima": aciklama or "Markdown'dan taşındı"}
        if tur == "tur1":
            k["soru"] = _md_alinti_sonra(blok, "**Soru metni:**")
            k["onay"] = "yok (eski biçim; o sırada onay sorusu yoktu)"
        else:
            k["claude"] = _md_alinti_sonra(blok, "**Claude'un mühürlü görüşü")
            k["claude_model"] = k["claude_model"] or bul(r"\*\*Claude:\*\* `([^`]+)`")
        yeni.append(_ekle(dosya, k))
    if not yeni:
        raise KonseyHatasi(f"{_kisa_yol(str(ozet))} içinde taşınacak eski biçim kayıt yok.")
    _bolume_ekle(ozet, f"### Taşıma · {yeni[-1]['zaman']}\n\n"
                       f"{', '.join(sorted({k['kimlik'] for k in yeni}))} kaydı `{KAYIT_ADI}`'a taşındı "
                       f"(no {yeni[0]['no']}–{yeni[-1]['no']}): {aciklama} Yukarıdaki bloklar o kayıtların "
                       "türetilmiş görünümüdür; asıl kayıt artık korunan dosyadır.")
    _commit(g, [dosya, ozet], f"{'+'.join(sorted({k['kimlik'] for k in yeni}))} taşındı")
    return yeni
