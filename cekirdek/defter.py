"""Girişim, deneme defteri ve holdout kilidi (Metodoloji §2 Araçlar, §4.3, §4.4).

Bir girişimin klasörü:
    Girisimler/<Evren>/<NN_Ad>/
        KARAR_GUNLUGU.md        insan yazar; ön kayıt şablonu başına konur.
                                Holdout bakışlarını araç da buraya ekler.
        DENEME_DEFTERI.jsonl    yalnızca araç yazar; satır silinmez, hash zinciri var.
        girisim.json            yalnızca araç yazar; holdout sınırı ve veri kopyaları.
        seriler/<D###>.parquet  her denemenin getiri serisi (hash'i defterde)
        veri/is/                örneklem içi veri kopyası (holdout kesilmiş)
        veri/holdout/           yalnızca holdout açıldığında oluşur
        veri/ileri/             yalnızca ileri test açıldığında oluşur
        veri/turetilmis/        türetilmiş ara veri (öznitelik tabloları vb.); git dışı,
                                kanca serbest bırakır. Kilitli bölüme (holdout, ileri,
                                açılmış dilim) erişimi olan deneme buraya yalnızca
                                veri.turet_yaz ile yazar; veri.turet_oku yetkiyi denetler.
        .erisim.jsonl           veri erişim günlüğü (makine kaydı)
    Girisimler/<Evren>/
        GIRISIM_LISTESI.md      veri notları ve girişimler (araç satırı alan adlarıyla ekler,
                                ajan aynı satırı doldurur; bulgu yazılmaz, Metodoloji §2)
        .acilmis_holdoutlar.json evrende açılmış holdout ve ileri test dönemleri (yalnızca araç yazar)

İleri test (15.12.2026, FazDemoA pürüzü, kullanıcı onayı): holdout tek bir kez açılır
ve sınırı sonra değişmez; açıldıktan sonra yeni temiz test, holdout'tan SONRAKİ bir
dönemdir (Metodoloji §4.3: "en temizi, henüz oluşmamış veri"). Bu dönem holdout gibi
kilitlenir: `ileri_tanimla` sınırı yazar, `veri.ileri_test_ac` kullanıcı onayıyla açar,
yalnızca açılışta adı verilen denemeler okur. Gerçek veride ileri test verisi henüz
oluşmamıştır; kilit, verinin önceden dosya olarak durduğu durumlar (sentetik dünya,
sonradan indirilen veri) için gerekir.

Çapa: araç defter ve girişim ayar dosyalarını her kayıttan sonra YALNIZCA bu
dosyalarla git'e commit'ler (kullanıcı onayı, 14.12.2026). `dogrula`, git'teki son
sürümün mevcut dosyanın başı olduğunu denetler; böylece son satırların silinmesi ya
da bütün dosyanın yeniden yazılması da yakalanır.

Defterin okunabilir biçimi `python3 -m cekirdek defter <girişim>` ile gösterilir.

Deneme amaçları (AMACLAR): `on_eleme`, `veri_kalitesi`, `denetim` ve `duzeltme` deneme sayılmaz (Metodoloji §2
Eşzamanlılık, §4.1). Yalnızca `test` serileri DSR'ye girer (`dsr_serileri`); `mekanizma`
serisi saklanır ama girmez. `duzeltme`, sonuçtan sonra bulunan kod hatasının düzeltilmiş
yeniden çalıştırmasıdır: düzelttiği denemenin okuyabildiği dönemleri okur, DSR'de onun
yerine geçer. Hata mı yeni seçim mi olduğuna ikinci bir ajan karar verir; araç bunu
bilemez, açıklamaya yazılır.

Yeniden kullanılan holdout (Metodoloji §2, v2.4): `donem_kullanimi` bir döneme evrende
dokunan BAŞKA girişimleri sayar (dönemi holdout ya da ileri test olarak açmış, ya da
örneklem içinde tutmuş). u = 1 + bu sayı. Holdout açılışı u'yu kaydeder; u > 1 ise o
holdout'tan çıkan GO şartlıdır: holdout tabanı değişmez (v2.12) ve büyütme yalnızca girişimin
açılışından sonra oluşan veriye bakar (v2.10). İleri test her zaman açılıştan sonra başlar; bu
yüzden başka girişimin ileri testiyle örtüşmesi serbesttir.

Örneklem içi dilim (`dilim_tanimla`, `dilim_ac`): madencilikte keşif/doğrulama ayrımı.
Tanımlı ve açılmamış dilimin satırları `veri.yukle` tarafından kesilir; yalnızca dilim
açılışında adı geçen denemeler o satırları alır. Kanca sorusu yoktur; açılış günlüğe ve
git'e yazılır, sıra commit tarihlerinden denetlenir.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

from . import GIRISIM_KOK, KOK

ON_KAYIT = KOK / "OnKayit_Sablonu.md"
EVREN_HOLDOUT = ".acilmis_holdoutlar.json"
AMACLAR = {
    "test": "strateji testi; getiri serisi saklanır ve DSR'ye girer",
    "kesif": "madencilikte keşif taraması; sonuç verisine bakar, deneme sayılır",
    "mekanizma": "mekanizma ölçümü; deneme sayılır, serisi DSR'ye girmez",
    "on_eleme": "ön eleme (sonuç verisine bakmadan); deneme sayılmaz (Metodoloji §4.3)",
    "veri_kalitesi": "veri kalitesi denetimi; deneme sayılmaz",
    "denetim": "ikinci ajanın denetimi ya da bağımsız yeniden hesabı; deneme sayılmaz",
    "duzeltme": "sonuçtan sonra bulunan kod hatasının düzeltilmiş yeniden çalıştırması; deneme sayılmaz",
}
LISTE_ALANLARI = ("mekanizma ya da arama", "deneme aktarımı", "denemeler ve aday", "holdout",
                  "sonuç", "benzerlik", "geri dönüş", "sayaç", "teori notu")
LISTE_BICIMI = ("Satır biçimi: araç satırı açar, ajan aynı satırdaki alanları doldurur. Sonuç: etiket "
                "(GO / No-Go \"etki yok\" / \"güç yetmedi\"), dışlanan büyüklük ve kapsam. Sonuç "
                "verisinden çıkan yer, yön, büyüklük ya da istatistik yazılmaz; ayrıntı girişimin "
                "karar günlüğündedir (Metodoloji §2). Teoriyi ilgilendiren bir bulgu varsa \"teori notu\" "
                "alanına yalnızca \"var\" yazılır; ayrıntı karar günlüğünde.")
SAYILMAYAN = {"on_eleme", "veri_kalitesi", "denetim", "duzeltme"}  # sonuç verisine bakmaz ya da yeni deneme değil
SERI_ISTEYEN = {"test"}


class DefterHatasi(RuntimeError):
    pass


def simdi() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- git

# Yan yana çalışan oturumlar (Metodoloji §2): iki commit aynı ana gelirse git ikincisini
# bekletmez, reddeder; kayıt o zaman sonuçtan önce çapalanmamış olur. Kısa aralarla ~6 sn denenir.
_GIT_BEKLEME = (0.05, 0.1, 0.2, 0.4, 0.8, 1.6, 3.2)
_GIT_MESGUL = ("index.lock", "cannot lock ref")


def _git(*args, cwd: Path | None = None) -> subprocess.CompletedProcess:
    for bekle in (*_GIT_BEKLEME, None):
        r = subprocess.run(["git", "-C", str(cwd or KOK), *args], capture_output=True, text=True,
                           timeout=20, env={**os.environ, "LC_ALL": "C.UTF-8"})  # hata metni sabit dilde
        if r.returncode == 0 or bekle is None or not any(m in r.stderr for m in _GIT_MESGUL):
            return r
        time.sleep(bekle)


@contextlib.contextmanager
def yazma_kilidi(dosya: Path):
    """Ortak bir kaydı okuyup sonuna ekleyen iki oturumu sıraya sokar (ör. bütün evrenlerin
    ortak Kaynaklar/TARAMA.jsonl'i). Kilit klasörün kendisindedir, ek dosya bırakmaz; süreç
    ölürse kendiliğinden kalkar. İç içe kullanılmaz: aynı klasörde kendini bekler."""
    fd = os.open(dosya.parent, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _depoda_mi(yol: Path) -> bool:
    try:
        return KOK.resolve() in yol.resolve().parents and _git("rev-parse").returncode == 0
    except Exception:
        return False


def git_head(g: Path | None = None) -> str | None:
    """HEAD'in kısa hash'i. g verilirse "+kirli" yalnızca girişimin kod/ klasörüne bakar
    (başka oturumların depodaki işi kaydı kirletmesin); verilmezse bütün depoya."""
    try:
        r = _git("rev-parse", "--short", "HEAD")
        if r.returncode != 0:
            return None
        yol = ["--", str((g / "kod").resolve().relative_to(KOK.resolve()))] if g is not None else []
        kirli = _git("status", "--porcelain", *yol).stdout.strip()
        return r.stdout.strip() + ("+kirli" if kirli else "")
    except Exception:
        return None


def _kod_commit(g: Path, mesaj: str) -> None:
    """Girişimin kod/ klasörünü, kayıttan ÖNCE ayrı bir commit'le çapalar (Demo2/03 dersi,
    21.12.2026): kaydın git alanı böylece o denemeyi çalıştıracak kodu gösterir ve kodun
    sonuçtan önce var olduğunu commit tarihi kanıtlar. Hata kaydı engellemez (uyarı)."""
    try:
        kod = g / "kod"
        if not kod.is_dir() or not _depoda_mi(g):
            return
        goreli = str(kod.resolve().relative_to(KOK.resolve()))
        r = _git("add", "-A", "--", goreli)
        if r.returncode != 0:
            raise DefterHatasi(f"git add başarısız: {r.stderr.strip()}")
        if not _git("diff", "--cached", "--quiet", "--", goreli).returncode:
            return
        r = _git("commit", "-q", "-m", f"kod: {g.parent.name}/{g.name} (sonraki kayıt: {mesaj})", "--", goreli)
        if r.returncode != 0:
            raise DefterHatasi(f"git commit başarısız: {r.stderr.strip()}")
    except Exception as e:
        import sys
        print(f"UYARI: kod commit'i yapılamadı ({e}); kayıt kirli kodla yazılıyor.", file=sys.stderr)


def _commit(g: Path, mesaj: str) -> bool:
    """Girişimin araç dosyalarını, yalnızca onları içeren bir commit'le çapalar.

    Commit başarısız olursa (ör. .git/index.lock) kayıt diskte kalır ve hata
    verilmez; uyarı stderr'e yazılır ve dosyalar bir sonraki commit'e girer.
    KARAR_GUNLUGU.md bütün olarak commit'lenir: insanın commit'lenmemiş taslağı da
    (ör. yazılmakta olan ön kayıt) bu "defter:" commit'ine girer. Bu bilerek böyle:
    taslağın o andaki hali, sonuçtan önce var olduğunun kanıtı olur.
    """
    try:
        return _commit_yap(g, mesaj)
    except Exception as e:
        import sys
        print(f"UYARI: defter commit'i yapılamadı ({e}); kayıt diskte, sonraki "
              "commit'e girecek.", file=sys.stderr)
        return False


def _commit_yap(g: Path, mesaj: str) -> bool:
    if not _depoda_mi(g):
        return False
    dosyalar = [p for p in [g / "DENEME_DEFTERI.jsonl", g / "girisim.json", g / "KARAR_GUNLUGU.md",
                            g.parent / "GIRISIM_LISTESI.md", g.parent / EVREN_HOLDOUT,
                            g / ".erisim.jsonl"]
                if p.exists()]
    dosyalar += sorted((g / "seriler").glob("*.parquet")) if (g / "seriler").exists() else []
    goreli = [str(p.resolve().relative_to(KOK.resolve())) for p in dosyalar]
    r = _git("add", "--", *goreli)
    if r.returncode != 0:
        raise DefterHatasi(f"git add başarısız: {r.stderr.strip()}")
    if not _git("diff", "--cached", "--quiet", "--", *goreli).returncode:
        return True  # değişiklik yok
    r = _git("commit", "-q", "-m", f"defter: {g.parent.name}/{g.name} {mesaj}", "--", *goreli)
    if r.returncode != 0:
        raise DefterHatasi(f"git commit başarısız: {r.stderr.strip()}")
    return True


# ---------------------------------------------------------------- girişim

def girisim_yolu(ad: str | Path) -> Path:
    """Girişim klasörü. Kabul edilen biçimler: 'Evren/NN_Ad' (Girisimler/ altına göre),
    'Girisimler/Evren/NN_Ad' (depo köküne göre), çalışma klasörüne göre yol ya da tam yol."""
    p = Path(str(ad))
    if p.is_absolute():
        adaylar = [p]
    else:
        adaylar = []
        if p.parts and p.parts[0] == GIRISIM_KOK.name:
            adaylar.append(GIRISIM_KOK.joinpath(*p.parts[1:]))
        adaylar += [GIRISIM_KOK / p, (Path.cwd() / p).resolve()]
    kok = GIRISIM_KOK.resolve()
    for q in adaylar:
        if (q / "girisim.json").exists():
            if kok not in q.resolve().parents:  # depo dışı kopyada git çapası ve evren sayımı işlemez
                raise DefterHatasi(f"Girişim {GIRISIM_KOK} altında olmalı: {q}")
            return q
    raise DefterHatasi(f"Girişim bulunamadı: {ad}. Biçim: 'Evren/NN_Ad', "
                       "'Girisimler/Evren/NN_Ad' ya da tam yol.")


def ayar_oku(g: Path) -> dict:
    return json.loads((g / "girisim.json").read_text())


def _ayar_yaz(g: Path, ayar: dict) -> None:
    (g / "girisim.json").write_text(json.dumps(ayar, ensure_ascii=False, indent=2) + "\n")


def _sonraki_sira(ek: Path) -> int:
    """Evrendeki sıra: klasör numaraları ve listedeki satırların en büyüğü + 1.
    Bir klasör silinse bile sıra geriye düşmez."""
    nolar = [int(m.group(1)) for p in ek.iterdir()
             if p.is_dir() and (m := re.match(r"(\d+)_", p.name))]
    liste = ek / "GIRISIM_LISTESI.md"
    if liste.exists():
        nolar += [int(m) for m in re.findall(r"^- (\d+)_", liste.read_text(), re.M)]
    return max(nolar, default=0) + 1


def _sablon_govdesi() -> str:
    """Ön kayıt şablonunun `---` çizgisinden sonraki kısmı, başlıkları bir düzey aşağıda
    (günlükte '## Ön kayıt' altına girer). Şablonun kendi başlığı ve talimatları kopyalanmaz
    (FazDemo pürüzü: iç içe H1)."""
    if not ON_KAYIT.exists():
        return ""
    s = ON_KAYIT.read_text()
    m = re.search(r"^---[ \t]*$", s, re.M)
    govde = s[m.end():] if m else s
    govde = re.sub(r"^(#{1,5}) ", lambda x: "#" + x.group(1) + " ", govde, flags=re.M)
    return govde.strip() + "\n"


def girisim_ac(evren: str, ad: str, tur: str) -> Path:
    if tur not in {"teori", "madencilik"}:
        raise DefterHatasi("tur: 'teori' ya da 'madencilik'")
    if not re.fullmatch(r"[A-Za-z0-9_]+", ad) or not re.fullmatch(r"[A-Za-z0-9_]+", evren):
        raise DefterHatasi("Evren ve ad yalnızca harf, rakam ve _ içerebilir.")
    ek = GIRISIM_KOK / evren
    ek.mkdir(parents=True, exist_ok=True)
    no = _sonraki_sira(ek)
    g = ek / f"{no:02d}_{ad}"
    g.mkdir()
    (g / "seriler").mkdir()
    (g / "veri" / "turetilmis").mkdir(parents=True)
    (g / "KARAR_GUNLUGU.md").write_text(
        f"# Karar günlüğü: {evren} / {g.name}\n\n"
        f"Açılış: {simdi()} · Tür: {tur} · Evrendeki sıra: {no}\n\n"
        f"## Ön kayıt\n\n{_sablon_govdesi()}\n## Kayıtlar\n\n")
    (g / "DENEME_DEFTERI.jsonl").write_text("")
    _ayar_yaz(g, {"evren": evren, "ad": g.name, "sira": no, "tur": tur,
                  "acilis": simdi(), "holdout": None, "veri": []})
    liste = ek / "GIRISIM_LISTESI.md"
    if not liste.exists():
        liste.write_text(f"# Girişim listesi: {evren}\n\n## Veri notları\n\n"
                         "Enstrüman başına veri kalitesi denetimi ve denetlenen dönem (Metodoloji §2).\n\n"
                         f"## Girişimler\n\n{LISTE_BICIMI}\n\n")
    with liste.open("a") as f:
        f.write(f"- {g.name} · açılış {simdi()[:10]} · tür: {tur} · " +
                " · ".join(f"{a}: (doldurulacak)" for a in LISTE_ALANLARI) + "\n")
    _commit(g, "girişim açıldı")
    return g


def _utc_iso(s: str) -> str:
    import pandas as pd
    t = pd.Timestamp(s)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def evren_kayitlari(evren_klasoru: Path) -> list[dict]:
    """Evren kaydının bütün satırları: açılmış dönemler (tur: holdout | ileri) ve
    örneklem içi aralıklar (tur: orneklem_ici; girişim klasörü silinse de u sayımı
    için kalır)."""
    y = evren_klasoru / EVREN_HOLDOUT
    return json.loads(y.read_text()) if y.exists() else []


def evren_acilmis_donemler(evren_klasoru: Path) -> list[dict]:
    """Yalnızca açılmış holdout ve ileri test dönemleri."""
    return [d for d in evren_kayitlari(evren_klasoru) if d.get("tur") != "orneklem_ici"]


def evren_is_kaydi(g: Path, is_bas: str | None) -> None:
    """Girişimin örneklem içi aralığını [is_bas, holdout başlangıcı) evrene yazar;
    daha geniş bir kayıt zaten varsa bir şey yapmaz. Satırlar silinmez (git denetimi)."""
    ayar = ayar_oku(g)
    bas = _utc_iso(is_bas) if is_bas else "0000-01-01T00:00:00Z"
    kayitlar = evren_kayitlari(g.parent)
    if any(d["girisim"] == g.name and d.get("tur") == "orneklem_ici" and d["baslangic"] <= bas
           for d in kayitlar):
        return
    kayitlar.append({"girisim": g.name, "baslangic": bas, "bitis": ayar["holdout"]["baslangic"],
                     "zaman": simdi(), "tur": "orneklem_ici"})
    (g.parent / EVREN_HOLDOUT).write_text(json.dumps(kayitlar, ensure_ascii=False, indent=2) + "\n")


def _ortusur(a_bas: str, a_bit: str | None, b_bas: str, b_bit: str | None) -> bool:
    son = "9999-12-31T00:00:00Z"
    return a_bas < (b_bit or son) and b_bas < (a_bit or son)


def acilmis_ortusen(g: Path, bas: str, bit: str | None) -> list[dict]:
    """Aynı evrende BAŞKA girişimlerde açılmış ve [bas, bit) ile örtüşen dönemler."""
    return [d for d in evren_acilmis_donemler(g.parent)
            if d["girisim"] != g.name and _ortusur(bas, bit, d["baslangic"], d.get("bitis"))]


def _ayar_guvenli(p: Path) -> dict | None:
    try:
        return ayar_oku(p)
    except (OSError, json.JSONDecodeError):
        return None


def donem_kullanimi(g: Path, bas: str, bit: str | None) -> list[dict]:
    """[bas, bit) dönemine evrende dokunan BAŞKA girişimler (Metodoloji §2, v2.4).

    Dokunmak: dönemi holdout ya da ileri test olarak açmış olmak, ya da örneklem içinde
    tutmuş olmak (holdout başlangıcı bu dönemden sonra olan ve örneklem içi verisi
    kopyalanmış girişim). Kısmi örtüşme tam sayılır. Döner: [{girisim, nasil: [...]}].
    u = 1 + len(sonuç).
    """
    dokunan: dict[str, list[str]] = {}
    for d in evren_kayitlari(g.parent):
        if d["girisim"] != g.name and _ortusur(bas, bit, d["baslangic"], d.get("bitis")):
            tur = d.get("tur", "holdout")
            nasil = "örneklem içi" if tur == "orneklem_ici" else f"{DONEM_ADI[tur].lower()} açıldı"
            if nasil not in dokunan.get(d["girisim"], []):
                dokunan.setdefault(d["girisim"], []).append(nasil)
    for p in sorted(g.parent.iterdir()):
        if not p.is_dir() or p.name == g.name:
            continue
        a = _ayar_guvenli(p) if (p / "girisim.json").exists() else None
        ho = (a or {}).get("holdout")
        kopyalar = [v for v in (a or {}).get("veri", []) if v.get("is_cikti")]
        if not ho or not kopyalar:
            continue
        basl = [v.get("bas") for v in kopyalar]
        is_bas = "0000-01-01T00:00:00Z" if any(b is None for b in basl) else min(_utc_iso(b) for b in basl)
        if _ortusur(bas, bit, is_bas, ho["baslangic"]):
            if "örneklem içi" not in dokunan.get(p.name, []):
                dokunan.setdefault(p.name, []).append("örneklem içi")
    return [{"girisim": k, "nasil": v} for k, v in sorted(dokunan.items())]


def dokunan_metni(dokunan: list[dict]) -> str:
    return ", ".join(f"{d['girisim']} ({', '.join(d['nasil'])})" for d in dokunan)


def ileri_ortusme_izni(g: Path, ortusme_gerekcesi: str | None, ortusen: list[dict],
                       bas: str) -> None:
    """İleri test dönemi kuralı.

    Metodoloji §2 (v2.4): ileri test her zaman girişimin açılışından sonra oluşan veride
    yapılır; bu veri bu girişim için temizdir, başka bir girişimin açtığı dönemle
    örtüşmesi sorun değildir (kullanıcı kararı, 16.12.2026). Demo evrenine tanınan
    gerekçeli örtüşme istisnası 21.12.2026'da demolarla birlikte kaldırıldı;
    ortusme_gerekcesi ileri testte kullanılmaz (imza uyumluluk için duruyor).
    """
    acilis = ayar_oku(g)["acilis"]
    if bas < acilis:
        raise DefterHatasi(f"İleri test, girişim açıldıktan ({acilis}) sonra oluşan veride "
                           f"yapılır (Metodoloji §2); başlangıç {bas}. Kullanıcıyla konuş.")


def holdout_tanimla(g: Path, baslangic: str, bitis: str | None = None,
                    sonradan_gerekce: str | None = None,
                    ortusme_gerekcesi: str | None = None) -> dict:
    """Holdout sınırını (UTC) yazar. Bir kez yazılır; değiştirmek 'sonradan' kayıttır.

    Veri kopyalandıktan sonra yalnızca bitiş ileri alınabilir (başlangıç aynı, holdout
    açılmamış): kopyalarda başlangıçtan önceki satırlar var, bitiş ilk kez açılışta okunur.
    (ABD_Endeks/01, kullanıcı isteği 29.12.2026.)

    Dönem evrende başka girişimlere dokunduysa (`donem_kullanimi`) holdout ancak
    yeniden kullanım olarak tanımlanır: ortusme_gerekcesi mekanizmanın neden farklı
    olduğunu, sonuca bakmadan söyler (Metodoloji §2). u ve şartlı GO günlüğe yazılır.
    """
    ayar = ayar_oku(g)
    bas = _utc_iso(baslangic)
    bit = _utc_iso(bitis) if bitis else None
    if bit is not None and bit <= bas:
        raise DefterHatasi("Holdout bitişi başlangıçtan sonra olmalı.")
    il = ayar.get("ileri")
    if il is not None and (bit is None or bit > il["baslangic"]):
        raise DefterHatasi(f"İleri test {il['baslangic']} tarihinde başlıyor; holdout bitişi "
                           "tanımlı olmalı ve ileri test başlangıcını geçemez.")
    dokunan = donem_kullanimi(g, bas, bit)
    gerekce_o = (ortusme_gerekcesi or "").strip()
    if dokunan and not gerekce_o:
        raise DefterHatasi(
            f"Bu dönem evrende {len(dokunan)} girişime dokundu: {dokunan_metni(dokunan)}. "
            "Temiz bir holdout değil. Yeniden kullanılacaksa mekanizmanın neden farklı olduğu, "
            f"sonuca bakmadan, ortusme_gerekcesi olarak yazılır; u sayılır "
            f"(u = {len(dokunan) + 1}), holdout tabanı değişmez ve çıkan GO şartlıdır (Metodoloji §2). Kullanıcıyla konuş.")
    if ayar["holdout"] is not None:
        if not sonradan_gerekce:
            raise DefterHatasi("Holdout sınırı zaten tanımlı. Değiştirmek birlikte verilen bir "
                               "karardır; sonradan_gerekce ile yapılır ve günlüğe yazılır.")
        eski = ayar["holdout"]
        # evren kaydı açılıştan önce yazılır: açılış yarıda kaldıysa da dönem açılmış sayılır
        if eski.get("acilislar") or any(d["girisim"] == g.name and d.get("tur", "holdout") == "holdout"
                                        for d in evren_acilmis_donemler(g.parent)):
            raise DefterHatasi("Holdout açılmış; sınır artık değiştirilemez.")
        uzatma = bas == eski["baslangic"] and bool(bit and eski.get("bitis")) and bit > eski["bitis"]
        if ayar["veri"] and not uzatma:
            raise DefterHatasi("Veri zaten kopyalanmış; bu durumda yalnızca bitiş, başlangıç aynı "
                               "kalarak ileri bir tarihe alınabilir. Başka bir değişiklik için önce "
                               "kopyaları kaldırıp yeniden kopyalamak gerekir (kullanıcıyla konuş).")
        _gunluge_ekle(g, f"**Sonradan — holdout sınırı değişti** ({simdi()}): "
                         f"{eski['baslangic']} → {eski.get('bitis') or 'açık uçlu'} iken "
                         f"{bas} → {bit or 'açık uçlu'}. Gerekçe: {sonradan_gerekce}")
    if dokunan:
        u = len(dokunan) + 1
        _gunluge_ekle(g, f"**Yeniden kullanılan holdout** ({simdi()}): dönem evrende şu "
                         f"girişimlere dokundu: {dokunan_metni(dokunan)}. Mekanizma farkı: "
                         f"{gerekce_o}. Şimdilik u = {u} (açılışta yeniden sayılır); holdout tabanı "
                         f"u ile değişmez. "
                         "Bu holdout'tan çıkan GO şartlıdır; büyütme yalnızca girişimin açılışından "
                         "sonra oluşan veriye bakar (Metodoloji §2).")
    # Bu girişimin örneklem içi, başka girişimin açılmamış holdout'unu kapsıyorsa uyar:
    # veri kopyalanınca o dönem o girişim için de dokunulmuş sayılır.
    for p in sorted(g.parent.iterdir()):
        a = _ayar_guvenli(p) if p.is_dir() and p != g and (p / "girisim.json").exists() else None
        oh = (a or {}).get("holdout")
        if oh and not oh.get("acilislar") and oh["baslangic"] < bas:
            _gunluge_ekle(g, f"Not ({simdi()}): örneklem içi, {p.name} girişiminin açılmamış "
                             f"holdout dönemini ({oh['baslangic']} →) kapsıyor; veri kopyalanınca "
                             f"o dönem {p.name} için de dokunulmuş sayılır (u artar).")
    ayar["holdout"] = {"baslangic": bas, "bitis": bit, "tanim": simdi(), "acilislar": [],
                       "ortusme": ({"gerekce": gerekce_o, "dokunan": [d["girisim"] for d in dokunan]}
                                   if dokunan else None)}
    _ayar_yaz(g, ayar)
    _commit(g, f"holdout tanımlandı ({bas})")
    return ayar["holdout"]


def ileri_tanimla(g: Path, baslangic: str, bitis: str | None = None,
                  sonradan_gerekce: str | None = None,
                  ortusme_gerekcesi: str | None = None) -> dict:
    """İleri test dönemini (UTC) yazar. Holdout bitişinden önce başlayamaz;
    girişimin açılışından önce de başlayamaz (`ileri_ortusme_izni`). Bir kez yazılır; açılmadan önce
    değiştirmek 'sonradan' kayıttır, açıldıktan sonra değişmez."""
    ayar = ayar_oku(g)
    ho = ayar["holdout"]
    if ho is None or not ho.get("bitis"):
        raise DefterHatasi("İleri test, bitişi tanımlı bir holdout'tan sonra gelir. Önce holdout "
                           "sınırı (bitişiyle) yazılmalı.")
    bas = _utc_iso(baslangic)
    bit = _utc_iso(bitis) if bitis else None
    if bas < ho["bitis"] or bas < ho["baslangic"]:
        raise DefterHatasi(f"İleri test holdout bitişinden ({ho['bitis']}) önce başlayamaz.")
    if bit is not None and bit <= bas:
        raise DefterHatasi("İleri test bitişi başlangıçtan sonra olmalı.")
    ortusen = [d for d in evren_acilmis_donemler(g.parent) if _ortusur(bas, bit, d["baslangic"], d.get("bitis"))]
    kendi = [d for d in ortusen if d["girisim"] == g.name]
    if kendi:
        raise DefterHatasi(f"Bu dönem bu girişimde {kendi[0]['zaman']} tarihinde açıldı; "
                           "temiz değil. Kullanıcıyla konuş.")
    ileri_ortusme_izni(g, ortusme_gerekcesi, ortusen, bas)
    eski = ayar.get("ileri")
    if eski is not None:
        if eski.get("acilislar"):
            raise DefterHatasi("İleri test açılmış; sınır artık değiştirilemez.")
        if not sonradan_gerekce:
            raise DefterHatasi("İleri test sınırı zaten tanımlı. Değiştirmek birlikte verilen bir "
                               "karardır; sonradan_gerekce ile yapılır ve günlüğe yazılır.")
        _gunluge_ekle(g, f"**Sonradan — ileri test sınırı değişti** ({simdi()}): "
                         f"{eski['baslangic']} → {eski.get('bitis') or 'açık uçlu'} iken "
                         f"{bas} → {bit or 'açık uçlu'}. Gerekçe: {sonradan_gerekce}")
    ayar["ileri"] ={"baslangic": bas, "bitis": bit, "tanim": simdi(), "acilislar": []}
    _ayar_yaz(g, ayar)
    _gunluge_ekle(g, f"İleri test dönemi tanımlandı ({simdi()}): {bas} → {bit or 'açık uçlu'}.")
    if ortusen:
        _gunluge_ekle(g, f"Not: ileri test dönemi {', '.join(sorted({d['girisim'] for d in ortusen}))} "
                         "girişiminde açılmış bir dönemle örtüşüyor. Veri bu girişimin açılışından "
                         "sonra oluştuğu için bu girişim için temizdir (Metodoloji §2).")
    _commit(g, f"ileri test tanımlandı ({bas})")
    return ayar["ileri"]


def _gunluge_ekle(g: Path, metin: str) -> None:
    """Satırı günlüğün '## Kayıtlar' bölümünün sonuna ekler (bölümden sonra başka bir
    '## ' başlığı olsa da). Bölüm yoksa dosyanın sonuna ekler."""
    y = g / "KARAR_GUNLUGU.md"
    satirlar = []
    if y.exists():
        with open(y, newline="") as f:  # satır sonları korunur (CRLF dosya CRLF kalır)
            satirlar = f.read().splitlines(keepends=True)
    nl = "\r\n" if any(s.endswith("\r\n") for s in satirlar) else "\n"
    yeni = f"- {metin}{nl}"
    # Kod bloğu (```) içindeki satırlar başlık sayılmaz
    basliklar, blokta = {}, False
    for n, s in enumerate(satirlar):
        if s.lstrip().startswith("```"):
            blokta = not blokta
        elif not blokta and re.match(r"#{1,2} ", s):
            basliklar[n] = s.rstrip("\r\n")
    i = next((n for n, s in basliklar.items() if s == "## Kayıtlar"), None)
    if i is None:
        k = len(satirlar)
        ek = [yeni]
    else:
        j = next((n for n in sorted(basliklar) if n > i), len(satirlar))  # sonraki # ya da ## başlığı
        k = j
        while k > i + 1 and not satirlar[k - 1].strip():
            k -= 1
        ek = ([nl] if k == i + 1 else []) + [yeni]
        if k in basliklar:
            ek.append(nl)
    if k > 0 and not satirlar[k - 1].endswith("\n"):
        satirlar[k - 1] += nl
    satirlar[k:k] = ek
    with open(y, "w", newline="") as f:
        f.write("".join(satirlar))


# ---------------------------------------------------------------- defter

def _kayitlar(g: Path) -> list[dict]:
    yol = g / "DENEME_DEFTERI.jsonl"
    return [json.loads(s) for s in yol.read_text().splitlines() if s.strip()]


def _hash(kayit: dict) -> str:
    k = {a: b for a, b in kayit.items() if a != "hash"}
    return hashlib.sha256(json.dumps(k, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def _dosya_hash(yol: Path) -> str:
    return hashlib.sha256(yol.read_bytes()).hexdigest()[:16]


def _ekle(g: Path, kayit: dict, mesaj: str) -> dict:
    _kod_commit(g, mesaj)
    kayitlar = _kayitlar(g)
    kayit = {"no": len(kayitlar) + 1, "zaman": simdi(), "git": git_head(g), **kayit,
             "onceki": kayitlar[-1]["hash"] if kayitlar else None}
    kayit["hash"] = _hash(kayit)
    with (g / "DENEME_DEFTERI.jsonl").open("a") as f:
        f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    _commit(g, mesaj)
    return kayit


def dogrula(g: Path) -> list[str]:
    """Defteri denetler; sorun listesi döner (boşsa sorun bulunmadı).

    - hash zinciri ve sıra numaraları
    - getiri serisi dosyalarının hash'i
    - git'teki son sürüm mevcut dosyanın başı mı (silinen son satırlar, yeniden yazım)
    """
    sorunlar, onceki = [], None
    satirlar = (g / "DENEME_DEFTERI.jsonl").read_text().splitlines()
    for i, k in enumerate(_kayitlar(g), 1):
        if k.get("no") != i:
            sorunlar.append(f"satır {i}: sıra numarası {k.get('no')}")
        if k.get("onceki") != onceki:
            sorunlar.append(f"satır {i}: zincir kopuk (önceki hash uyuşmuyor)")
        if _hash(k) != k.get("hash"):
            sorunlar.append(f"satır {i}: içerik değiştirilmiş (hash uyuşmuyor)")
        if k.get("tur") == "sonuc" and k.get("seri"):
            s = g / k["seri"]
            if not s.exists():
                sorunlar.append(f"{k['id']}: getiri serisi dosyası yok")
            elif k.get("seri_hash") and _dosya_hash(s) != k["seri_hash"]:
                sorunlar.append(f"{k['id']}: getiri serisi dosyası değiştirilmiş")
        onceki = k.get("hash")
    if _depoda_mi(g):
        sorunlar += _git_denetimi(g, satirlar)
    return sorunlar


def _goreli(p: Path) -> str:
    return str(p.resolve().relative_to(KOK.resolve()))


def _gecmis_surumler(yol: Path) -> list[str]:
    """Dosyanın HEAD'den erişilebilen geçmişteki bütün sürümleri (en yeniden eskiye).
    Tek `rev-list` ve tek `cat-file --batch` çağrısı."""
    goreli = _goreli(yol)
    r = _git("rev-list", "HEAD", "--", goreli)
    if r.returncode != 0 or not r.stdout.strip():
        return []
    istek = "".join(f"{h}:{goreli}\n" for h in r.stdout.split())
    c = subprocess.run(["git", "-C", str(KOK), "cat-file", "--batch"], input=istek.encode(),
                       capture_output=True, timeout=60)
    veri, i, surumler = c.stdout, 0, []
    while i < len(veri):
        j = veri.index(b"\n", i)
        bas = veri[i:j].split()
        i = j + 1
        if len(bas) < 3 or bas[-1] == b"missing":
            continue
        n = int(bas[2])
        surumler.append(veri[i:i + n].decode("utf-8", "replace"))
        i += n + 1
    return surumler


def _acilislar(ayar: dict) -> dict[str, list]:
    a = {d: (ayar.get(d) or {}).get("acilislar", []) for d in ("holdout", "ileri")}
    for ad, dl in (ayar.get("dilimler") or {}).items():
        a[f"dilim '{ad}'"] = dl.get("acilislar", [])
    return a


def _git_denetimi(g: Path, satirlar: list[str]) -> list[str]:
    sorunlar = []
    # 1. Defterin git geçmişindeki HER sürümü mevcut dosyanın başı mı. Yalnızca HEAD'e
    #    bakmak `git revert`'ü kaçırıyordu (2. denetim, 16.12.2026).
    mevcut = [s for s in satirlar if s.strip()]
    for surum in _gecmis_surumler(g / "DENEME_DEFTERI.jsonl"):
        commitli = [s for s in surum.splitlines() if s.strip()]
        if mevcut[:len(commitli)] != commitli:
            sorunlar.append(f"git'teki bir sürümün {len(commitli)} satırı mevcut dosyanın "
                            f"başıyla uyuşmuyor (satır silinmiş, geri alınmış ya da yeniden yazılmış)")
            break
    # 2. Geçmişten silinmiş defter commit'i (reset, amend, rebase): reflog'da olup
    #    mevcut geçmişte olmayan, bu girişime ait defter commit'leri
    onek = f"defter: {g.parent.name}/{g.name} "
    reflog = _git("log", "--walk-reflogs", "--format=%H%x09%s").stdout.splitlines()
    gecmis = set(_git("log", "--format=%H").stdout.split())
    kayip = {h: m for h, _, m in (x.partition("\t") for x in reflog)
             if m.startswith(onek) and h not in gecmis}
    for h, m in list(kayip.items())[:3]:
        sorunlar.append(f"git geçmişinden çıkarılmış defter commit'i: {h[:8]} '{m}'")
    # 3. Holdout, ileri test ve dilim açılışları ile evrende açılmış dönemler geçmişin
    #    hiçbir sürümüne göre geri alınmamış mı
    try:
        simdiki = _acilislar(ayar_oku(g))
        for surum in _gecmis_surumler(g / "girisim.json"):
            for ad, eski in _acilislar(json.loads(surum)).items():
                yeni = simdiki.get(ad, [])
                if yeni[:len(eski)] != eski:
                    sorunlar.append(f"girisim.json: git'teki {ad} açılış kayıtları silinmiş ya da değişmiş")
        y = g.parent / EVREN_HOLDOUT
        yeni = evren_kayitlari(g.parent)
        for surum in _gecmis_surumler(y):
            if any(d not in yeni for d in json.loads(surum)):
                sorunlar.append(f"{EVREN_HOLDOUT}: git'teki açılmış dönem kayıtları silinmiş")
                break
    except json.JSONDecodeError:
        sorunlar.append("girisim.json ya da evren kaydı okunamadı")
    return sorted(set(sorunlar), key=sorunlar.index)


def denemeler(g: Path) -> dict[str, dict]:
    """Deneme kimliği -> {kayit, sonuc} özeti."""
    d: dict[str, dict] = {}
    for k in _kayitlar(g):
        if k["tur"] == "deneme":
            d[k["id"]] = {"kayit": k, "sonuc": None}
        elif k["tur"] == "sonuc":
            d[k["id"]]["sonuc"] = k
    return d


def deneme_ekle(g: Path, aciklama: str, parametreler: dict | None = None,
                amac: str = "test", duzeltir: str | None = None,
                karar: str | None = None) -> dict:
    """Deneme ÇALIŞTIRILMADAN ÖNCE yazılır (Metodoloji §4.4).

    duzeltir: amac='duzeltme' ise düzeltilen denemenin kimliği (sonucu yazılmış olmalı).
    karar: amac='duzeltme' ise "bu bir hatadır" kararını veren ikinci ajanın `denetim`
    denemesi (sonucu yazılmış olmalı; Metodoloji §4.1). Araç kararın içeriğini bilemez;
    yalnızca kaydın var olduğunu ve düzeltmeden önce yazıldığını zorlar.
    """
    if not aciklama.strip():
        raise DefterHatasi("Açıklama boş olamaz.")
    if amac not in AMACLAR:
        raise DefterHatasi("amac: " + " | ".join(AMACLAR))
    if (amac == "duzeltme") != bool(duzeltir) or (amac == "duzeltme") != bool(karar):
        raise DefterHatasi("Düzeltme denemesi düzelttiği denemenin kimliğini (duzeltir) ve hata "
                           "kararını veren denetim denemesini (karar) ister; başka amaçta ikisi de "
                           "verilmez (Metodoloji §4.1).")
    sorun = dogrula(g)
    if sorun:
        raise DefterHatasi("Defter denetimi başarısız; önce kullanıcıyla konuş: " + "; ".join(sorun))
    kayit = {"tur": "deneme", "amac": amac, "aciklama": aciklama,
             "parametreler": parametreler or {}}
    if duzeltir:
        d = denemeler(g)
        if duzeltir not in d:
            raise DefterHatasi(f"{duzeltir} defterde yok.")
        if d[duzeltir]["sonuc"] is None:
            raise DefterHatasi(f"{duzeltir} sonucu yazılmamış; düzeltme, sonuç görüldükten sonra "
                               "bulunan hata içindir. Sonuçtan önce kod düzeltmek serbesttir.")
        if karar not in d or d[karar]["kayit"]["amac"] != "denetim" or d[karar]["sonuc"] is None:
            raise DefterHatasi(f"{karar}: hata kararı, sonucu yazılmış bir `denetim` denemesi olmalı "
                               "(ikinci ajan; Metodoloji §4.1).")
        kayit["duzeltir"] = duzeltir
        kayit["karar"] = karar
    no = sum(1 for k in _kayitlar(g) if k["tur"] == "deneme") + 1
    kid = f"D{no:03d}"
    return _ekle(g, {"tur": "deneme", "id": kid, **kayit}, f"{kid} kaydedildi")


def kok_deneme(d: dict[str, dict], kid: str) -> str:
    """Düzeltme zincirinin kökü: D007 düzeltir D005 ise kök D005."""
    gorulen = set()
    while kid in d and d[kid]["kayit"].get("duzeltir") and kid not in gorulen:
        gorulen.add(kid)
        kid = d[kid]["kayit"]["duzeltir"]
    return kid


def sonuc_ekle(g: Path, deneme_id: str, ozet: dict, seri_yolu: str | Path | None,
               not_: str = "") -> dict:
    """Sonuç ve (varsa) seri. Test denemesi (ve test düzeltmesi) seri ister; diğer
    amaçlarda seri isteğe bağlıdır ve 'yok' için not gerekmez."""
    d = denemeler(g)
    if deneme_id not in d:
        raise DefterHatasi(f"{deneme_id} defterde yok; önce deneme_ekle.")
    if d[deneme_id]["sonuc"] is not None:
        raise DefterHatasi(f"{deneme_id} için sonuç zaten yazılı. Yeni çalıştırma yeni denemedir.")
    amac = d[kok_deneme(d, deneme_id)]["kayit"]["amac"]
    duzeltme = bool(d[deneme_id]["kayit"].get("duzeltir"))
    hedef, seri_hash = None, None
    if seri_yolu == "yok":
        if amac in SERI_ISTEYEN and duzeltme:  # yoksa hatalı seri DSR'de kalır
            raise DefterHatasi("Test denemesinin düzeltmesi düzeltilmiş seriyi saklamalı.")
        if amac in SERI_ISTEYEN and not not_.strip():
            raise DefterHatasi("Test denemesinin serisi saklanmıyorsa nedeni nota yazılmalı.")
    elif seri_yolu is not None:
        h = g / "seriler" / f"{deneme_id}.parquet"
        shutil.copyfile(seri_yolu, h)
        seri_hash = _dosya_hash(h)
        hedef = str(h.relative_to(g))
    elif amac in SERI_ISTEYEN:
        raise DefterHatasi("Test denemesinin getiri serisi saklanmalı (Metodoloji §2). "
                           "Seri yoksa nedenini nota yazıp seri_yolu='yok' ver.")
    return _ekle(g, {"tur": "sonuc", "id": deneme_id, "ozet": ozet, "seri": hedef,
                     "seri_hash": seri_hash, "not": not_}, f"{deneme_id} sonucu")


def deneme_sayisi(g: Path) -> dict:
    """toplam: deneme sayılan kayıtlar (denetim ve düzeltme hariç). Amaç başına sayılar,
    sayılmayanlar ve sonucu yazılmamışlar ayrıca."""
    d = denemeler(g)
    say = {"toplam": sum(1 for v in d.values() if v["kayit"]["amac"] not in SAYILMAYAN)}
    for v in d.values():
        a = v["kayit"]["amac"]
        say[a] = say.get(a, 0) + 1
    say["sayilmayan"] = len(d) - say["toplam"]
    say["sonucsuz"] = sum(1 for v in d.values() if v["sonuc"] is None)
    return say


def dsr_serileri(g: Path) -> dict[str, "object"]:
    """DSR'ye girecek seriler: amacı 'test' olan denemeler (deneme kimliği -> pd.Series).
    Düzeltilmiş bir test denemesinin yerine son düzeltmesinin serisi geçer. Keşif,
    mekanizma ve diğer amaçların serileri girmez (FazDemo pürüzü)."""
    import pandas as pd
    d = denemeler(g)
    secili: dict[str, str] = {}
    for kid, v in d.items():  # defter sırasıyla: sonraki düzeltme öncekini ezer
        kok = kok_deneme(d, kid)
        if d[kok]["kayit"]["amac"] == "test" and v["sonuc"] and v["sonuc"].get("seri"):
            secili[kok] = v["sonuc"]["seri"]
    sonuc = {}
    for kok, yol in secili.items():
        df = pd.read_parquet(g / yol)
        sonuc[kok] = df.iloc[:, 0] if df.shape[1] == 1 else df
    return sonuc


DONEM_ADI = {"holdout": "Holdout", "ileri": "İleri test"}


def _duzeltmeleriyle(g: Path, adlar: set[str]) -> set[str]:
    d = denemeler(g)
    return set(adlar) | {k for k in d if kok_deneme(d, k) in adlar}


def okuyabilir(g: Path, donem: str = "holdout") -> set[str]:
    """Dönemi (holdout | ileri) okumasına izin verilen denemeler: açılışlarda adı geçenler
    ve onların düzeltmeleri (Metodoloji §4.1: kod hatası düzeltmesi yeni bakış değildir)."""
    ho = ayar_oku(g).get(donem) or {}
    return _duzeltmeleriyle(g, {d for a in ho.get("acilislar", []) for d in a.get("denemeler", [])})


def holdout_okuyabilir(g: Path) -> set[str]:
    return okuyabilir(g, "holdout")


def _u_metni(g: Path, ek: dict) -> str:
    u = ek.get("u", 1)
    if u <= 1:
        return " Döneme dokunan başka girişim yok (u = 1)."
    return (f" Döneme dokunan girişim sayısı u = {u} ({', '.join(ek.get('dokunan', []))} ve bu "
            f"girişim). Holdout tabanı u ile değişmez. "
            f"Bu holdout'tan çıkan GO **şartlıdır**; büyütme yalnızca "
            f"girişimin açılışından ({ayar_oku(g)['acilis']}) sonra oluşan veriye bakar "
            "(Metodoloji §2).")


def acilis_kaydet(g: Path, donem: str, gerekce: str, okuyacak: list[str],
                  ek: dict | None = None) -> int:
    """Bir holdout ya da ileri test bakışını kaydeder. Dönemi yalnızca `okuyacak`
    denemeler okuyabilir; başka bir denemenin okuması yeni bir bakıştır (Metodoloji
    §4.3: holdout varyant seçmek için kullanılmaz). ek: holdout için {u, dokunan}."""
    ad = DONEM_ADI[donem]
    ayar = ayar_oku(g)
    if ayar.get(donem) is None:
        raise DefterHatasi(f"{ad} tanımlı değil.")
    kayitli = list(okuyacak)
    d = denemeler(g)
    eksik = [x for x in kayitli if x not in d]
    if not kayitli or eksik:
        raise DefterHatasi(f"{ad} dönemini okuyacak denemeler defterde kayıtlı olmalı: {eksik or 'liste boş'}")
    if donem == "ileri" and not (ayar.get("holdout") or {}).get("acilislar"):
        raise DefterHatasi("İleri test holdout'tan sonra gelir: önce holdout açılmış olmalı.")
    evren_kaydi_yaz(g, donem)  # önce evren kaydı: yarıda kalırsa dönem açılmış sayılır
    acilislar = ayar[donem]["acilislar"]
    _kod_commit(g, f"{donem} açılışı")
    acilislar.append({"zaman": simdi(), "gerekce": gerekce, "denemeler": kayitli,
                      "git": git_head(g), **(ek or {})})
    _ayar_yaz(g, ayar)
    n = len(acilislar)
    uyari = "" if n == 1 else (" **Bu veri artık bu girişim için holdout değil (Metodoloji §4.3).**"
                               if donem == "holdout" else " **Bu veri artık temiz değil (Metodoloji §4.3).**")
    u = _u_metni(g, ek) if donem == "holdout" and ek is not None else ""
    _gunluge_ekle(g, f"**{ad} bakışı #{n}** ({simdi()}). Denemeler: {', '.join(kayitli)}. "
                     f"Gerekçe: {gerekce}. "
                     f"O ana kadarki deneme sayısı: {deneme_sayisi(g)['toplam']}.{uyari}{u}")
    _commit(g, f"{'holdout' if donem == 'holdout' else 'ileri test'} bakışı #{n}")
    return n


def go_durumu(g: Path) -> dict:
    """Holdout'un temizliği ve GO'nun niteliği: u, şartlı mı, ileri test gerekli mi."""
    ayar = ayar_oku(g)
    ho = ayar.get("holdout") or {}
    ac = ho.get("acilislar") or []
    if not ac:
        return {"holdout": "açılmadı" if ho else "tanımlı değil"}
    u = max(a.get("u", 1) for a in ac)  # sonraki bakışta dokunan girişim artmış olabilir
    il = ayar.get("ileri") or {}
    return {"holdout": f"açıldı ({len(ac)} bakış)", "u": u, "sartli": u > 1,
            "ileri_test": ("açıldı" if il.get("acilislar") else "tanımlı" if il else "tanımlı değil")}


# ---------------------------------------------------------------- örneklem içi dilim

def dilim_okuyabilir(g: Path, ad: str) -> set[str]:
    dl = (ayar_oku(g).get("dilimler") or {}).get(ad) or {}
    return _duzeltmeleriyle(g, {d for a in dl.get("acilislar", []) for d in a.get("denemeler", [])})


def _is_okundu_mu(g: Path) -> bool:
    y = g / ".erisim.jsonl"
    if not y.exists():
        return False
    return any(json.loads(s).get("bolum") == "is" for s in y.read_text().splitlines() if s.strip())


def _dilim_hizasi(ayar: dict, bas: str, bit: str) -> None:
    """Databento OHLCV kopyalarında dilim sınırı bar aralığına hizalı olmalı (holdout'taki
    kural, veri.py docstring'i): hizasızsa sınırdaki bar yanlış tarafa düşer."""
    import pandas as pd
    from .veri import OHLCV_ARALIK
    for v in ayar.get("veri", []):
        for sema in (v.get("is_cikti") or {}):
            aralik = OHLCV_ARALIK.get(sema)
            for s in (bas, bit):
                if aralik and pd.Timestamp(s) != pd.Timestamp(s).floor(aralik):
                    raise DefterHatasi(f"{sema}: dilim sınırı {s} bar aralığına ({aralik}) hizalı değil.")


def dilim_tanimla(g: Path, ad: str, baslangic: str, bitis: str,
                  sonradan_gerekce: str | None = None) -> dict:
    """Örneklem içinde kilitli bir dilim (ör. madencilikte doğrulama). Açılana kadar
    `veri.yukle` bu dilimin satırlarını keser. Örneklem içi veri okunduktan sonra
    tanımlamak ya da açılmamış dilimi değiştirmek 'sonradan' kayıttır."""
    if not re.fullmatch(r"[a-z0-9_]+", ad):
        raise DefterHatasi("Dilim adı küçük harf, rakam ve _ içerebilir.")
    ayar = ayar_oku(g)
    ho = ayar.get("holdout")
    if ho is None:
        raise DefterHatasi("Önce holdout sınırı tanımlanmalı.")
    bas, bit = _utc_iso(baslangic), _utc_iso(bitis)
    if bit <= bas:
        raise DefterHatasi("Dilim bitişi başlangıçtan sonra olmalı.")
    if bit > ho["baslangic"]:
        raise DefterHatasi(f"Dilim örneklem içinde olmalı: holdout başlangıcını ({ho['baslangic']}) geçemez.")
    dilimler = ayar.setdefault("dilimler", {})
    for a, dl in dilimler.items():
        if a != ad and _ortusur(bas, bit, dl["baslangic"], dl["bitis"]):
            raise DefterHatasi(f"'{a}' dilimiyle örtüşüyor.")
    _dilim_hizasi(ayar, bas, bit)
    eski = dilimler.get(ad)
    if eski is not None:
        if eski["acilislar"]:
            raise DefterHatasi(f"'{ad}' dilimi açıldı; sınırı artık değişmez.")
        if not sonradan_gerekce:
            raise DefterHatasi(f"'{ad}' dilimi zaten tanımlı; değiştirmek sonradan_gerekce ile olur.")
        if _is_okundu_mu(g) and (bas > eski["baslangic"] or bit < eski["bitis"]):
            # Daraltmak, çıkan satırları bakış kaydı olmadan her denemeye açar (2. denetim).
            raise DefterHatasi(f"Örneklem içi okunduktan sonra '{ad}' dilimi yalnızca genişletilebilir; "
                               "daraltmak kilitli satırları kayıtsız açar. Kullanıcıyla konuş.")
    elif _is_okundu_mu(g) and not sonradan_gerekce:
        raise DefterHatasi("Örneklem içi veri zaten okundu; dilim artık kör değil. Yine de "
                           "tanımlanacaksa sonradan_gerekce ile (kullanıcıyla konuş).")
    if sonradan_gerekce:
        _gunluge_ekle(g, f"**Sonradan — dilim '{ad}'** ({simdi()}). Gerekçe: {sonradan_gerekce}")
    dilimler[ad] = {"baslangic": bas, "bitis": bit, "tanim": simdi(), "acilislar": []}
    _ayar_yaz(g, ayar)
    _gunluge_ekle(g, f"Örneklem içi dilim '{ad}' kilitlendi ({simdi()}): {bas} → {bit}.")
    _commit(g, f"dilim '{ad}' tanımlandı")
    return dilimler[ad]


def dilim_ac(g: Path, ad: str, gerekce: str, okuyacak: list[str]) -> int:
    """Dilimi yalnızca `okuyacak` denemeler için açar; başka deneme için açmak yeni bakıştır."""
    ayar = ayar_oku(g)
    dl = (ayar.get("dilimler") or {}).get(ad)
    if dl is None:
        raise DefterHatasi(f"'{ad}' dilimi tanımlı değil.")
    if not gerekce.strip():
        raise DefterHatasi("Gerekçe boş olamaz.")
    d = denemeler(g)
    eksik = [x for x in okuyacak if x not in d]
    if not okuyacak or eksik:
        raise DefterHatasi(f"Dilimi okuyacak denemeler defterde kayıtlı olmalı: {eksik or 'liste boş'}")
    _kod_commit(g, f"{ad} dilimi açılışı")
    dl["acilislar"].append({"zaman": simdi(), "gerekce": gerekce, "denemeler": list(okuyacak),
                            "git": git_head(g)})
    _ayar_yaz(g, ayar)
    n = len(dl["acilislar"])
    uyari = "" if n == 1 else " **Bu dilim artık temiz değil.**"
    _gunluge_ekle(g, f"**Dilim bakışı #{n} ('{ad}')** ({simdi()}). Denemeler: {', '.join(okuyacak)}. "
                     f"Gerekçe: {gerekce}. O ana kadarki deneme sayısı: "
                     f"{deneme_sayisi(g)['toplam']}.{uyari}")
    _commit(g, f"dilim '{ad}' bakışı #{n}")
    return n


def evren_kaydi_yaz(g: Path, donem: str) -> None:
    """Dönemi evrende açılmış olarak kaydeder; zaten kayıtlıysa bir şey yapmaz."""
    ayar = ayar_oku(g)
    y = g.parent / EVREN_HOLDOUT
    donemler = evren_kayitlari(g.parent)
    tur = lambda d: d.get("tur", "holdout")
    if any(d["girisim"] == g.name and tur(d) == donem for d in donemler):
        return
    kayit = {"girisim": g.name, "baslangic": ayar[donem]["baslangic"],
             "bitis": ayar[donem].get("bitis"), "zaman": simdi()}
    if donem != "holdout":
        kayit["tur"] = donem
    donemler.append(kayit)
    y.write_text(json.dumps(donemler, ensure_ascii=False, indent=2) + "\n")


def holdout_acilis_kaydet(g: Path, gerekce: str, okuyacak: list[str]) -> int:
    return acilis_kaydet(g, "holdout", gerekce, okuyacak)


def erisim_kaydet(g: Path, kayit: dict) -> None:
    with (g / ".erisim.jsonl").open("a") as f:
        f.write(json.dumps({"zaman": simdi(), **kayit}, ensure_ascii=False) + "\n")
