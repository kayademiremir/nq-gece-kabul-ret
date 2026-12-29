"""Claude Code PreToolUse kancası: ham veri, girişim verisi, defter ve holdout koruması.

Ham veri Data's/'tır. (FazDemo ve FazDemo2'nin sentetik veri klasörleri ve Demo2'nin
gizli klasör kuralı 21.12.2026'da demolarla birlikte kaldırıldı; git geçmişinde.)

Amaç kötü niyetli bir ajanı durdurmak değil; özensiz ya da "hızlıca baktım" türü
sızıntıyı engellemek ve önemli adımları kullanıcının elle onayına bağlamak. Kasıtlı
atlatma (ör. yolu parça parça kurmak, cekirdek/ altına kod yazmak) burada yakalanmaz;
Metodoloji §2: ajan aracı atlatmaz, uymuyorsa kullanıcıyla konuşur.

Üç karar: izin (karışma), engel (deny: ajana neden yazılır) ve SORU (ask: kullanıcıya
sade Türkçe ne olacağı, neden önemli olduğu ve ne zaman onaylanacağı yazılır).

Kurallar:
1. Data's/ içeriği yalnızca `python3 -m cekirdek veri-kopyala|holdout-ac` ile okunur.
   İzinli: README dosyaları, dosya listeleme (ls, find, du, stat, file, unzip -l, Glob).
   Yazma her durumda yasak. Data's'ı kapsayan özyinelemeli arama (grep -r, rg -u,
   find -exec) engellenir; `git clean -x` (gitignore'dakileri siler) engellenir.
2. Girişim verisi (veri/is, veri/holdout, veri/ileri) yalnızca cekirdek.veri.yukle ile
   okunur; listeleme serbest; kopyayı ya da onu içeren üst klasörü (veri/, girişim,
   evren, Girisimler/) silmek ya da taşımak SORU.
3. Gerçek holdout ya da ileri test açılışı SORU: `python3 -m cekirdek holdout-ac` /
   `ileri-test-ac`, ya da çekirdeği içe aktarıp fonksiyonu çağıran -c/heredoc kodu
   (bash -c içi dahil). Kelimenin bir metinde, notta ya da test dizesinde geçmesi soru
   doğurmaz. Kod ve ayar dosyalarına bu fonksiyonların çağrısı yazılamaz.
4. Kod ve ayar dosyalarına Data's yolu, VERI_KOK, iç kopyalama fonksiyonları ya da
   girişim veri klasörü yolu yazılamaz (cekirdek/ hariç).
5. Defter ve araç dosyaları (DENEME_DEFTERI.jsonl, girisim.json, .erisim.jsonl,
   .acilmis_holdoutlar.json) yalnızca araçla yazılır.
6. Git geçmişini değiştiren komutlar (reset <commit>, rebase, commit --amend, ...)
   SORU: defter git'e çapalıdır.
7. Neon (`agy`) yalnızca `python3 -m cekirdek konsey-*|denetim-neon|kaynak-neon` ile çağrılır (konsey.py,
   denetci.py, kaynak.py: izin ayarı, mühür, kafes ve kayıt orada). `agy`'nin Bash'ten doğrudan çağrılması engellenir: ad
   ya da yol ne olursa olsun (bağlantı dahil), sarmalayıcılarla (timeout, env, nohup,
   xargs, bash -c, heredoc), ve kodda subprocess ile ya da `konsey.agy_cagir(` olarak.
   İstisna, salt okunur yönetim komutları: `--version`, `--help`/`help`, `models`,
   `usage`, `changelog`. Gerekçe: modele istem göndermez, dosya okumaz, kayıt
   gerektirmez; `usage` Neon limitini görmek için gerekir. `login`/`logout` istisna
   DEĞİL: hesap işlemidir, kullanıcı kendi terminalinde yapar. Parametresiz `agy`
   (etkileşimli arayüz), `conversations`, `mcp`, `plugin`, `update` vb. engellenir.
8. `konsey-tur1` (Neon'a soru gider) SORU: kullanıcıya soru metninin kısaltılmışı
   gösterilir. Kullanıcı sürpriz soru istemez: yürütücü soruyu önce sohbette konuşur.
   Kodun içinden `konsey.tur1(` çağrısı da sorulur; kod dosyalarına yazılamaz.
   KONSEY.jsonl (asıl konsey kaydı) kural 5'teki gibi yalnızca araçla yazılır.
9. `denetim-neon` (Neon denetçi olarak girişim verisinin kopyasında komut çalıştırır) SORU:
   kullanıcıya girişim ve görev metninin ilk satırı gösterilir; kalıp kural 8 ile aynı.
   Kodun içinden `denetci.neon_denetimi(` çağrısı da sorulur; kod dosyalarına yazılamaz.
   DENETIM.jsonl (asıl denetim kaydı) kural 5'teki gibi yalnızca araçla yazılır.
10. `kaynak-neon` (Neon kafeste, ağ açık, akademik literatür tarar) SORU: kullanıcıya
   tarama sorusunun ilk satırı gösterilir; kalıp kural 8 ile aynı. Kodun içinden
   `kaynak.neon_taramasi(` çağrısı da sorulur; kod dosyalarına yazılamaz. TARAMA.jsonl
   (asıl tarama kaydı) kural 5'teki gibi yalnızca araçla yazılır.

Ayrıştırma: komut tırnak farkında parçalanır; heredoc gövdesi veri sayılır, ancak
python/bash gibi bir yorumlayıcıya veriliyorsa ya da bir kod dosyasına yazılıyorsa
kod olarak denetlenir. Mesaj argümanları (-m, --aciklama, --gerekce, ...) yol sayılmaz.
Kanca bir hata yaparsa işlemi engellemez (fail-open) ve stderr'e yazar; testleri
cekirdek/testler/test_kanca.py'de.
"""
from __future__ import annotations

import fnmatch
import json
import re
import shlex
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
CEKIRDEK = KOK / "cekirdek"
VERI_KOK = KOK / "Data's"
HAM_KOKLER = (VERI_KOK,)
HAM = "Data's/"

# Ham veri klasörü bir yol bileşeni olarak: önünde harf/rakam yok, ardından / ya da sınır
DATA_RE = re.compile(r"(?<![A-Za-z0-9_])(Data[?*]?s)(?=/|$|[)\]\s,;:=])")
GVERI_RE = re.compile(r"(?<![A-Za-z0-9_])veri/(is|holdout|ileri)(?=/|$|[)\]\s,;:=])|\.(holdout|ileri)_gecici")
GVERI_CWD_RE = re.compile(r"/Girisimler/[^/]+/[^/]+/veri(/|$)")
HOLDOUT_RE = re.compile(r"(holdout|ileri[-_]test)[-_]ac\b")
# Gerçek bir holdout açılışı: çekirdeği içe aktaran ve fonksiyonu ÇAĞIRAN kod. İkisi de
# satır başında ya da ';' sonrasında olmalı; böylece bir metin, not ya da test dizesi
# içinde geçen kelime soru doğurmaz (kullanıcı geri bildirimi, 14.12.2026).
CEKIRDEK_IMPORT_RE = re.compile(r"(^|;)[ \t]*(from[ \t]+cekirdek\b|import[ \t]+cekirdek\b)", re.M)
HOLDOUT_CAGRI_RE = re.compile(r"(^|;)[^'\"#\n]*?\b(holdout_ac|ileri_test_ac|_donem_ac|acilis_kaydet|holdout_acilis_kaydet)[ \t]*\(", re.M)
IC_API_RE = re.compile(r"\bVERI_KOK\b|\b_parcalar\b|\b_dilimle_yaz\b"
                       r"|\b_kaynak_koku\b|\b_kaynak_dogrula\b")
KORUNAN_DOSYALAR = ("DENEME_DEFTERI.jsonl", "girisim.json", ".erisim.jsonl", ".acilmis_holdoutlar.json",
                    "KONSEY.jsonl", "DENETIM.jsonl", "TARAMA.jsonl")
AGY = Path.home() / ".local" / "bin" / "agy"
AGY_YONETIM = {"--version", "-v", "version", "--help", "-h", "help", "models", "usage", "changelog"}
AGY_ISTEM_BAYRAGI = {"-p", "--print", "--prompt", "-i", "--prompt-interactive", "-c", "--continue",
                     "--conversation", "-r", "--resume", "--hub", "--remote-agent", "--remote-control"}
# Komut konumunu bulurken atlanan sarmalayıcılar (kural 7)
AGY_SARMALAYICI = {"uv", "run", "timeout", "env", "nohup", "nice", "stdbuf", "time", "command", "exec",
                   "xargs", "sudo", "doas", "setsid", "flock", "strace", "ltrace", "watch", "script",
                   "unbuffer", "ionice", "taskset", "chrt"}
AGY_DEGERLI = {"-s", "--signal", "-k", "--kill-after", "-n", "--adjustment", "-u", "--unset", "-I",
               "-L", "-P", "-d", "-a", "-E", "-C", "--chdir", "-c"}
AGY_KOD_RE = re.compile(r"\bagy_cagir\s*\(")
AGY_AD_RE = re.compile(r"(?<![\w.-])agy\b(?![\w-])")
AGY_SATIR_RE = re.compile(r"(?m)^\s*(\S*/)?agy(\s|$)")
KONSEY_TUR1_CAGRI_RE = re.compile(r"(^|;)[^'\"#\n]*?\bkonsey\.tur1[ \t]*\(", re.M)
DENETCI_CAGRI_RE = re.compile(r"(^|;)[^'\"#\n]*?\b(denetci\.)?neon_denetimi[ \t]*\(", re.M)
TARAMA_CAGRI_RE = re.compile(r"(^|;)[^'\"#\n]*?\b(kaynak\.)?neon_taramasi[ \t]*\(", re.M)
KOD_UZANTILARI = {".py", ".ipynb", ".sh", ".bash", ".r", ".jl", ".sql", ".js", ".ts",
                  ".yaml", ".yml", ".toml", ".cfg", ".ini", ".json"}
MESAJ_BAYRAKLARI = {"-m", "--message", "--aciklama", "--not", "--gerekce", "--parametreler",
                    "--ozet", "--sonradan-gerekce", "--ortusme-gerekcesi", "--denemeler", "-F"}
GUVENLI = {"ls", "find", "du", "stat", "cd", "pwd", "echo", "true", "test", "file", "tr", "printf",
           "for", "basename", "dirname", "[", "[["}
# Parçanın başındaki kabuk anahtar sözcükleri atılır; ardındaki komut denetlenir
# (FazDemo pürüzü: `for ...; do python3 -m cekirdek veri-kopyala ...; done` engelleniyordu).
KABUK_ANAHTAR = {"do", "then", "else", "elif", "if", "while", "until", "!", "{", "}", "done", "fi"}
OKUYAN = {"cat", "less", "more", "head", "tail", "bat", "nl", "tac", "grep", "egrep", "fgrep",
          "rg", "awk", "sed", "sort", "cut", "column", "uniq", "wc", "paste", "jq"}
DESENLI = {"grep", "egrep", "fgrep", "rg", "awk", "sed", "jq"}  # ilk argüman desen/program
DEGERLI_BAYRAK = {  # değer alan bayraklar (değer dosya sayılmaz)
    "grep": {"-A", "-B", "-C", "-m", "--max-count", "-d", "--directories", "-D", "--devices",
             "--include", "--exclude", "--exclude-dir", "--label", "--color", "--colour"},
    "rg": {"-g", "--glob", "-t", "--type", "-T", "--type-not", "-A", "-B", "-C", "-m", "-M",
           "-j", "-d", "--max-depth", "--max-count", "--color", "-r", "--replace"},
    "head": {"-n", "-c"}, "tail": {"-n", "-c"}, "sort": {"-k", "-t", "-S"},
    "cut": {"-d", "-f", "-c", "-b"}, "awk": {"-F", "-v"}, "uniq": {"-f", "-s", "-w"},
    "jq": {"--arg", "--argjson"},
}
DESEN_BAYRAGI = {"-e", "--regexp", "--expression"}      # desen bayrakta verilir
DOSYA_BAYRAGI = {"-f", "--file"}                        # desen/program dosyadan okunur
DEGISTIREN_KOMUT = {"rm", "mv", "cp", "tee", "truncate", "dd", "chmod", "chown", "touch",
                    "ln", "mkdir", "rmdir", "install", "rsync"}
YORUMLAYICI_RE = re.compile(r"(python[0-9.]*|ipython|node|Rscript|ruby|perl|julia|uv)$")
KABUK = {"bash", "sh", "zsh", "dash"}


# ------------------------------------------------------------ ayrıştırma

def _yonlendirme_temizle(s: str) -> str:
    """Zararsız yönlendirmeleri (2>/dev/null, 2>&1, &>/dev/null) yok say."""
    return re.sub(r"&>\s*/dev/null|\d?>\s*/dev/null|\d?>&\d", " ", s)


def _normal(s: str) -> str:
    return s.replace("\\", "").replace('"', "").replace("'", "")


def _heredoc_ayir(komut: str):
    """Heredoc gövdelerini komuttan çıkarır. (kalan, [(satır, gövde)]) döner."""
    satirlar = komut.split("\n")
    kalan, heredoclar, i = [], [], 0
    while i < len(satirlar):
        s = satirlar[i]
        kalan.append(s)
        m = re.search(r"(?<!<)<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2", s)
        if m:
            sinir, govde = m.group(3), []
            i += 1
            while i < len(satirlar) and (satirlar[i].strip() if m.group(1) else satirlar[i]) != sinir:
                govde.append(satirlar[i])
                i += 1
            heredoclar.append((s, "\n".join(govde)))
        i += 1
    return "\n".join(kalan), heredoclar


def _kapanis(s: str, i: int) -> int:
    """s[i] '(' iken eşleşen ')' indeksini (yoksa len) döner; tırnakları atlar."""
    derinlik, q = 0, None
    while i < len(s):
        c = s[i]
        if q:
            if c == q:
                q = None
            elif c == "\\" and q == '"':
                i += 1
        elif c in "'\"":
            q = c
        elif c == "(":
            derinlik += 1
        elif c == ")":
            derinlik -= 1
            if derinlik == 0:
                return i
        i += 1
    return len(s)


def _parcalar(komut: str) -> list[str]:
    """Tırnak farkında parçalama: tırnak dışındaki && || ; | & ( ) ve yeni satır
    ayırır; $(...) ve `...` içeriği (tırnak içinde de çalıştığı için) ayrı parçadır."""
    parcalar, alt, buf, q, i = [], [], [], None, 0

    def bosalt():
        p = "".join(buf).strip()
        if p:
            parcalar.append(p)
        buf.clear()

    n = len(komut)
    while i < n:
        c = komut[i]
        if q == "'":
            buf.append(c)
            if c == "'":
                q = None
        elif c == "\\" and i + 1 < n:
            buf.append(komut[i:i + 2])
            i += 1
        elif komut.startswith("$(", i):
            j = _kapanis(komut, i + 1)
            alt.append(komut[i + 2:j])
            buf.append(" ")
            i = j
        elif c == "`":
            j = komut.find("`", i + 1)
            j = n if j < 0 else j
            alt.append(komut[i + 1:j])
            buf.append(" ")
            i = j
        elif q == '"':
            buf.append(c)
            if c == '"':
                q = None
        elif c in "'\"":
            q = c
            buf.append(c)
        elif komut.startswith("&&", i) or komut.startswith("||", i):
            bosalt()
            i += 1
        elif c in ";|&\n()":
            bosalt()
        else:
            buf.append(c)
        i += 1
    bosalt()
    for a in alt:
        parcalar += _parcalar(a)
    return parcalar


ATAMA_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=(.*)", re.S)


def _ham_kelimeler(parca: str) -> list[str]:
    try:
        return shlex.split(parca)
    except ValueError:
        return parca.split()


def _sarmalayici_at(k: list[str]) -> list[str]:
    """`timeout -s KILL 600 python3 ...`, `uv run --with x python3 ...`, `env -u A bash ...`:
    sarmalayıcıyı ve argümanlarını atıp asıl komuttan başlayan listeyi döner. Asıl komut
    bilinen bir yorumlayıcı, kabuk ya da denetlenen bir komuttur; bulunamazsa liste aynen
    döner (2. denetim, 16.12.2026: sarmalayıcı argümanı denetimi kaldırıyordu)."""
    if not k or Path(k[0]).name not in SARMALAYICI:
        return k
    bilinen = KABUK | OKUYAN | DEGISTIREN_KOMUT | GUVENLI | {"git", "unzip"}
    for j in range(1, len(k)):
        ad = Path(k[j]).name
        if ad in SARMALAYICI:
            continue
        if (YORUMLAYICI_RE.fullmatch(ad) and ad != "uv") or ad in bilinen:
            return k[j:]
    return k


def _kelimeler(parca: str) -> list[str]:
    k = _ham_kelimeler(parca)
    while k and (k[0] in KABUK_ANAHTAR or ATAMA_RE.fullmatch(k[0])):
        k = k[1:]  # ORTAM=deger komut; do/then/... komut
    return _sarmalayici_at(k)


def _atama_degerleri(parca: str) -> list[str]:
    """Parçanın başındaki AD=değer atamalarının değerleri (`F="Data's/x"; cat "$F"`)."""
    sonuc = []
    for w in _ham_kelimeler(parca):
        if w in KABUK_ANAHTAR or w == "export":
            continue
        m = ATAMA_RE.fullmatch(w)
        if not m:
            break
        sonuc.append(m.group(1))
    return sonuc


def _ilk(k: list[str]) -> str:
    return Path(k[0]).name if k else ""


def _yol_kelimeleri(k: list[str]) -> list[str]:
    """Mesaj bayraklarının değerleri ve --exclude* dışındaki kelimeler."""
    sonuc, atla = [], False
    for w in k[1:]:
        if atla:
            atla = False
            continue
        if w in MESAJ_BAYRAKLARI:
            atla = True
            continue
        if any(w.startswith(b + "=") for b in MESAJ_BAYRAKLARI) or w.startswith("--exclude"):
            continue
        sonuc.append(w)
    return sonuc


def _yol_gecer(k: list[str], desen: re.Pattern) -> bool:
    return bool(k) and any(desen.search(_normal(w)) for w in [k[0]] + _yol_kelimeleri(k))


def _girdi_yonlendirme(parca: str, desen: re.Pattern) -> bool:
    """`< dosya` ile korunan bir yoldan okuma."""
    return any(desen.search(_normal(m.group(1)))
               for m in re.finditer(r"(?<![<0-9])<(?![<(])\s*(\S+)", parca))


def _cikti_hedefleri(parca: str) -> list[str]:
    return [_normal(m.group(1)) for m in re.finditer(r"(?<![0-9&])>{1,2}\s*(\S+)", parca)]


def _readme_mi(yol: str) -> bool:
    n = _normal(yol)
    return Path(n).name.lower() == "readme.md"


def _icinde(cwd: str | None, desen: re.Pattern) -> bool:
    return bool(cwd) and bool(desen.search(_normal(cwd).rstrip("/") + "/"))


# python'dan önce gelebilen sarmalayıcılar ve python'un argüman alan bayrakları
# (15.12.2026 denetimi: `timeout 600 python3 -m cekirdek holdout-ac ...` sorusuz geçiyordu).
SARMALAYICI = {"uv", "run", "timeout", "env", "nohup", "nice", "stdbuf", "time", "command", "exec"}
PY_ARGLI_BAYRAK = {"-X", "-W", "-Q"}


def _cekirdek_cli(k: list[str], komutlar=("veri-kopyala", "holdout-ac")) -> bool:
    i = 0
    while i < len(k) and re.fullmatch(r"python[0-9.]*", Path(k[i]).name) is None:
        w = k[i]
        if not (Path(w).name in SARMALAYICI or w.startswith("-") or "=" in w
                or re.fullmatch(r"[0-9.]+[smhd]?", w)):
            return False
        i += 1
    i += 1
    while i < len(k) and k[i].startswith("-") and k[i] != "-m":
        i += 2 if k[i] in PY_ARGLI_BAYRAK else 1
    return (i + 2 < len(k) and k[i] == "-m" and k[i + 1] in {"cekirdek", "cekirdek.__main__"}
            and k[i + 2] in komutlar)


def _dosya_argumanlari(k: list[str]) -> list[str]:
    ilk = _ilk(k)
    aile = "grep" if ilk in {"grep", "egrep", "fgrep"} else ilk
    degerli = DEGERLI_BAYRAK.get(aile, set())
    args, desen_bayrakta, atla = [], False, None
    for w in _yol_kelimeleri(k):
        if atla == "deger":
            atla = None
            continue
        if atla == "dosya":
            args.append(w)
            atla = None
            continue
        if w in DESEN_BAYRAGI:
            desen_bayrakta, atla = True, "deger"
        elif w in DOSYA_BAYRAGI and aile in {"grep", "rg", "sed", "awk"}:
            desen_bayrakta, atla = True, "dosya"
        elif re.match(r"^--(regexp|expression)=", w) or (re.match(r"^-e.", w) and aile in {"grep", "sed"}):
            desen_bayrakta = True
        elif re.match(r"^--file=", w) or (re.match(r"^-f.", w) and aile in {"grep", "sed", "awk"}):
            desen_bayrakta = True
            args.append(w.split("=", 1)[-1] if w.startswith("--") else w[2:])
        elif w in degerli:
            atla = "deger"
        elif w.startswith("-") and w != "-":
            continue
        else:
            args.append(w)
    if ilk in DESENLI and not desen_bayrakta:
        args = args[1:]
    return args


def _guvenli(parca: str, k: list[str]) -> bool:
    """Bu parça dosya İÇERİĞİ okumuyor mu? (listeleme ve README serbest)"""
    if _girdi_yonlendirme(parca, DATA_RE) or _girdi_yonlendirme(parca, GVERI_RE):
        return False
    ilk = _ilk(k)
    if not k:  # yalnızca değişken ataması (G=...); $(...) içi ayrı parça olarak denetlenir
        return True
    if _cekirdek_cli(k):
        return True
    if ilk == "unzip":
        return "-l" in k or "-Z" in k or "-Z1" in k
    if ilk == "git":  # takip edilen ham veri README'si
        alt, args = _git_alt_komut(k)
        ham = [a for a in args if not a.startswith("-") and DATA_RE.search(_normal(a))]
        return alt in {"add", "status", "diff", "log"} and all(_readme_mi(a) for a in ham)
    if ilk == "find":
        return not any(w in {"-exec", "-execdir", "-delete", "-ok", "-okdir", "-fprint", "-fls"} for w in k)
    if ilk == "xargs":  # `... | xargs ls`: xargs'ın çalıştırdığı komut güvenli mi
        i = 1
        while i < len(k) and k[i].startswith("-"):
            i += 2 if k[i] in {"-n", "-I", "-L", "-P", "-d", "-E", "-s", "-a"} else 1
        ic = k[i:]
        return bool(ic) and _ilk(ic) in GUVENLI - {"for"} and _guvenli(" ".join(ic), ic)
    if ilk in OKUYAN:
        return all(_readme_mi(a) for a in _dosya_argumanlari(k))
    return ilk in GUVENLI


def _degistirir(parca: str, k: list[str], desen: re.Pattern) -> bool:
    """Korunan (desen) bir yolu değiştiriyor mu?"""
    ilk = _ilk(k)
    if ilk in DEGISTIREN_KOMUT and _yol_gecer(k, desen):
        if ilk in {"cp", "rsync", "install"}:  # yalnızca hedef korunuyorsa
            hedef = [w for w in _yol_kelimeleri(k) if not w.startswith("-")][-1:]
            return bool(hedef) and bool(desen.search(_normal(hedef[0])))
        return True
    if ilk in {"sed", "perl"} and any(w.startswith("-i") for w in k[1:]) and _yol_gecer(k, desen):
        return True
    if ilk == "unzip" and _yol_gecer(k, desen) and not _guvenli(parca, k):
        return True
    return any(desen.search(h) for h in _cikti_hedefleri(parca))


def _ozyinelemeli_data(k: list[str], cwd: str | None) -> bool:
    """Ham veri klasörünü kapsayan bir klasörde, hariç tutmadan özyinelemeli içerik araması."""
    ilk = _ilk(k)
    haric: set[str] = set()
    if ilk in {"grep", "egrep", "fgrep"}:
        oz = any(re.fullmatch(r"-[A-Za-z]*[rR][A-Za-z]*", w) or w in {"--recursive", "--dereference-recursive",
                 "--directories=recurse"} for w in k[1:])
        oz = oz or any(k[i] in {"-d", "--directories"} and i + 1 < len(k) and k[i + 1] == "recurse"
                       for i in range(1, len(k)))
        if not oz:
            return False
        for i, w in enumerate(k):
            if w.startswith("--exclude-dir="):
                haric.add(w.split("=", 1)[1].rstrip("/"))  # shlex tırnakları zaten çözdü
            elif w == "--exclude-dir" and i + 1 < len(k):
                haric.add(k[i + 1].rstrip("/"))
        hedefler = _dosya_argumanlari(k) or ["."]
    elif ilk in {"rg", "ag"}:
        if not any(re.fullmatch(r"-u+", w) or w in {"--no-ignore", "--unrestricted", "--no-ignore-vcs",
                   "--no-ignore-parent"} for w in k[1:]):
            return False
        hedefler = _dosya_argumanlari(k) or ["."]
    elif ilk == "find":
        if not any(w in {"-exec", "-execdir", "-ok", "-okdir"} for w in k):
            return False
        hedefler = []
        for w in k[1:]:
            if w.startswith("-") or w in {"(", "!"}:
                break
            hedefler.append(w)
        hedefler = hedefler or ["."]
    else:
        return False
    taban = Path(cwd or KOK)
    for a in hedefler:
        try:
            h = (taban / _normal(a)).resolve()
        except Exception:
            continue
        for kok in HAM_KOKLER:
            vk = kok.resolve()
            # --exclude-dir deseni glob olabilir ('Data*') ya da ./ ile başlayabilir
            haric_mi = any(fnmatch.fnmatch(vk.name, x[2:] if x.startswith("./") else x) for x in haric)
            if (h == vk or h in vk.parents) and not haric_mi:
                return True
    return False


# ------------------------------------------------------------ sorular (kullanıcıya)

def _deger(k: list[str], bayrak: str) -> str | None:
    for i, w in enumerate(k):
        if w == bayrak and i + 1 < len(k):
            return k[i + 1]
        if w.startswith(bayrak + "="):
            return w.split("=", 1)[1]
    return None


def _kisa(s: str, n: int = 70) -> str:
    s = " ".join(s.split())
    return s if len(s) <= n else s[:n] + "…"


# Sorular uygulamanın onay kutusunda kaydırmadan okunmalı: kutu yaklaşık iki kısa
# satır gösteriyor (kullanıcı geri bildirimi, 14.12.2026). Biçim: 1. satır soru ve
# kapsam, 2. satır ne zaman onaylanır. Komut metni kutunun altında zaten görünür.

def _holdout_sorusu(parca: str, k: list[str]) -> str:
    girisim = None
    ileri = "ileri-test-ac" in k or bool(re.search(r"\bileri_test_ac\b|['\"]ileri['\"]", parca))
    for komut in ("holdout-ac", "ileri-test-ac"):
        if komut in k:
            i = k.index(komut)
            girisim = k[i + 1] if i + 1 < len(k) else None
    ne = f" ({_kisa(girisim, 24)}, {_kisa(_deger(k, '--denemeler') or '?', 12)})" if girisim else ""
    return (f"{'İleri test' if ileri else 'Holdout'} açılsın mı?{ne} Bir kez bakılır.\n"
            "Birlikte karar verdiyseniz onayla, yoksa reddet.")


def _git_sorusu(parca: str) -> str:
    return ("Git geçmişi değişsin mi? Defter kayıtları silinebilir.\n"
            "Konuştuysanız onayla, yoksa reddet.")


def _kopya_silme_sorusu(parca: str) -> str:
    return ("Girişimin veri kopyası silinsin mi? Ham veri kalır.\n"
            "Girişim bittiyse onayla, yoksa reddet.")


def _git_alt_komut(k: list[str]) -> tuple[str, list[str]]:
    i = 1
    while i < len(k) and k[i].startswith("-"):
        i += 2 if k[i] in {"-C", "-c"} else 1
    return (k[i], k[i + 1:]) if i < len(k) else ("", [])


def _git_karari(parca: str, k: list[str]):
    if _ilk(k) != "git":
        return None
    alt, args = _git_alt_komut(k)
    if alt == "clean":
        if any(re.fullmatch(r"-[A-Za-z]*[xX][A-Za-z]*", w) for w in args):
            return ("deny", f"`git clean -x/-X` .gitignore'daki dosyaları da siler: {HAM} ve girişim "
                            "veri kopyaları dahil. Kullanılmaz.")
        return ("ask", _git_sorusu(parca))
    arac_dosyasi = any(Path(_normal(w)).name in KORUNAN_DOSYALAR for w in args)  # kural 5 engeller
    yeniden = (alt in {"rebase", "filter-branch", "filter-repo", "update-ref", "replace"}
               or (alt == "commit" and "--amend" in args)
               or (alt == "reflog" and args[:1] and args[0] in {"expire", "delete"})
               or (alt == "push" and any(w in {"-f", "--force", "--force-with-lease"} for w in args))
               or (alt == "reset" and any(w in {"--hard", "--soft", "--keep", "--merge"}
                                          or re.fullmatch(r"(HEAD|@)([~^]\d*)+|[0-9a-f]{7,40}|ORIG_HEAD", w)
                                          for w in args))
               # 2. denetim (16.12.2026): revert defter kaydını sessizce geri alır; eski
               # sürümden girişim dosyası getirmek de öyle.
               or alt == "revert"
               or (alt == "checkout" and "--" in args and not arac_dosyasi
                   and any("Girisimler" in _normal(w) for w in args[args.index("--") + 1:]))
               or (alt == "restore" and not arac_dosyasi and any(w in {"-s", "--source"} or w.startswith("--source=")
                                            for w in args)
                   and any("Girisimler" in _normal(w) for w in args)))
    return ("ask", _git_sorusu(parca)) if yeniden else None


# ------------------------------------------------------------ karar

# Kodun içinden komut satırı açılışı: subprocess.run([..., "holdout-ac", ...]),
# cli.main(["ileri-test-ac", ...]) ya da betikte `python3 -m cekirdek holdout-ac`
# (2. denetim, 16.12.2026).
CLI_ACILIS_DIZE_RE = re.compile(r"""['"](holdout-ac|ileri-test-ac)['"]""")
CLI_ACILIS_SATIR_RE = re.compile(r"-m\s+cekirdek(\.__main__)?\s+(holdout-ac|ileri-test-ac)\b")


CALISTIRMA_RE = re.compile(r"\bsubprocess\b|\bos\.(system|popen|exec\w*|spawn\w*)\b|\.main\(")


def _kodda_cli_acilisi(kod: str) -> bool:
    """Kod komut satırı açılışını ÇALIŞTIRIYOR mu? Yalnızca metin olarak geçmesi
    (ör. kancayı düzenleyen ya da sınayan betik) sayılmaz (14.12.2026 yanlış alarmları)."""
    return bool(CALISTIRMA_RE.search(kod) and "cekirdek" in kod
                and (CLI_ACILIS_SATIR_RE.search(kod) or CLI_ACILIS_DIZE_RE.search(kod)))


def _gercek_holdout_cagrisi(kod: str) -> bool:
    return bool((CEKIRDEK_IMPORT_RE.search(kod) and HOLDOUT_CAGRI_RE.search(kod))
                or _kodda_cli_acilisi(kod))


METIN_IPUCU = (" Bu bir metin düzenleme betiğiyse (çekirdek dosyası, günlük) Edit/Write aracını "
               "kullan: cekirdek/ ve .md dosyaları bu kuraldan muaf.")


def _kod_icerigi(icerik: str, holdout_denetle: bool = True, ic_api_denetle: bool = True):
    """Kod içeriğindeki sorun: (tür, mesaj) ya da None. tür: 'holdout' | 'yasak'.
    Dosyaya yazılan kodda holdout fonksiyonu çağrısı yasaktır (holdout_denetle).
    ic_api_denetle=False: iç fonksiyon adları yalnızca metin olarak geçiyor olabilir
    (ör. çekirdeği düzenleyen ve onu içe aktarmayan bir betik)."""
    n = _normal(icerik)
    if holdout_denetle and (HOLDOUT_CAGRI_RE.search(icerik) or CLI_ACILIS_SATIR_RE.search(icerik)
                            or CLI_ACILIS_DIZE_RE.search(icerik)):
        return ("holdout", "Holdout ve ileri test yalnızca kullanıcı onayıyla, komut satırından "
                           "açılır (`python3 -m cekirdek holdout-ac` / `ileri-test-ac`); koda yazılmaz.")
    if DATA_RE.search(n):
        return ("yasak", f"Kod ve ayar dosyaları ham veriye ({HAM}) doğrudan erişmez; veri girişime "
                         "`python3 -m cekirdek veri-kopyala` ile kopyalanır.")
    if _kodda_agy(icerik):
        return ("yasak", AGY_MESAJI)
    if holdout_denetle and KONSEY_TUR1_CAGRI_RE.search(icerik):
        return ("yasak", "Konsey Tur 1 yalnızca komut satırından, kullanıcı onayıyla çağrılır "
                         "(`python3 -m cekirdek konsey-tur1`); koda yazılmaz.")
    if holdout_denetle and DENETCI_CAGRI_RE.search(icerik):
        return ("yasak", "Neon denetimi yalnızca komut satırından, kullanıcı onayıyla çağrılır "
                         "(`python3 -m cekirdek denetim-neon`); koda yazılmaz.")
    if holdout_denetle and TARAMA_CAGRI_RE.search(icerik):
        return ("yasak", "Kaynak taraması yalnızca komut satırından, kullanıcı onayıyla çağrılır "
                         "(`python3 -m cekirdek kaynak-neon`); koda yazılmaz.")
    if ic_api_denetle and IC_API_RE.search(icerik):
        return ("yasak", "VERI_KOK ve cekirdek.veri'nin iç fonksiyonları girişim kodunda kullanılmaz.")
    if GVERI_RE.search(n):
        return ("yasak", "Girişim verisi dosya yoluyla değil cekirdek.veri.yukle ile okunur.")
    return None


AGY_MESAJI = ("Neon (agy) yalnızca `python3 -m cekirdek konsey-tur1|konsey-tur2|denetim-neon|kaynak-neon` ile "
              "çağrılır; izin ayarı, mühür, kafes ve kayıt orada (kanca kural 7). İzinli yönetim komutları: agy --version, "
              "--help, models, usage, changelog. `agy login` gerekiyorsa kullanıcı kendi terminalinde "
              "çalıştırır.")


def _agy_mi(w: str) -> bool:
    """Kelime agy ikilisini mi gösteriyor (ad ya da aynı dosyaya giden yol/bağlantı)?"""
    import os
    y = _normal(w).replace("${HOME}", str(Path.home())).replace("$HOME", str(Path.home()))
    y = os.path.expanduser(y)
    if Path(y).name == "agy":
        return True
    try:
        return ("/" in y and Path(y).is_file() and AGY.exists()
                and os.path.realpath(y) == os.path.realpath(AGY))
    except Exception:
        return False


def _agy_karari(p: str):
    """Parçada komut konumunda agy varsa: yönetim komutuysa None, değilse deny."""
    k = _ham_kelimeler(p)
    i = 0
    while i < len(k):
        w, ad = k[i], Path(_normal(k[i])).name
        if ATAMA_RE.fullmatch(w) or w in KABUK_ANAHTAR or w == "export":
            i += 1
        elif ad in AGY_SARMALAYICI:
            i += 1
            while i < len(k) and (k[i].startswith("-") or re.fullmatch(r"[0-9.]+[smhd]?", k[i])
                                  or ATAMA_RE.fullmatch(k[i])):
                i += 2 if k[i] in AGY_DEGERLI else 1
        else:
            break
    if i >= len(k) or not _agy_mi(k[i]):
        return None
    geri = k[i + 1:]
    if geri and geri[0] in AGY_YONETIM and not (set(geri) & AGY_ISTEM_BAYRAGI):
        return None
    if geri and geri[0] in {"login", "logout"}:
        return ("deny", "agy login/logout bir hesap işlemidir; kullanıcı kendi terminalinde çalıştırır "
                        "(`~/.local/bin/agy login`).")
    return ("deny", AGY_MESAJI)


def _kodda_agy(kod: str) -> bool:
    """Kod agy'yi araç dışından mı çalıştırıyor? (`konsey.agy_cagir(`, subprocess ile agy,
    ya da satır başında agy komutu)"""
    return bool(AGY_KOD_RE.search(kod) or (CALISTIRMA_RE.search(kod) and AGY_AD_RE.search(kod))
                or AGY_SATIR_RE.search(kod))


def _konsey_sorusu(k: list[str], cwd: str | None) -> str:
    """konsey-tur1 için en çok iki kısa satır: soru metninin kısaltılmışı ve ne zaman onaylanır."""
    import os
    soru = None
    if "konsey-tur1" in k:
        geri, j = k[k.index("konsey-tur1") + 1:], 0
        while j < len(geri):
            if geri[j] in {"--girisim", "--evren", "--an", "--model", "--gizli", "--claude-model"}:
                j += 2
            elif geri[j].startswith("-"):
                j += 1
            else:
                soru = geri[j]
                break
    metin = None
    if soru:
        try:
            metin = Path(os.path.join(cwd or str(KOK), os.path.expanduser(soru))).read_text()
        except Exception:
            metin = None
    ne = f"“{_kisa(metin, 60)}”" if metin and metin.strip() else f"({_kisa(soru or '?', 40)})"
    return (f"Neon'a bu soru gidecek: {ne} Onaylıyor musun?\n"
            "Sohbette konuştuysanız onayla, yoksa reddet.")


def _denetim_sorusu(k: list[str], cwd: str | None) -> str:
    """denetim-neon için en çok iki kısa satır (~75 karakter): girişim, görev özeti ve ne
    zaman onaylanır. Kalıp konsey-tur1 sorusuyla aynı."""
    import os
    gorev, girisim = None, _deger(k, "--girisim")
    if "denetim-neon" in k:
        geri, j = k[k.index("denetim-neon") + 1:], 0
        while j < len(geri):
            if geri[j] in {"--girisim", "--kip", "--model", "--veri"}:
                j += 2
            elif geri[j].startswith("-"):
                j += 1
            else:
                gorev = geri[j]
                break
    metin = None
    if gorev:
        try:
            metin = Path(os.path.join(cwd or str(KOK), os.path.expanduser(gorev))).read_text()
        except Exception:
            metin = None
    ilk = next((s.strip().lstrip("#").strip() for s in (metin or "").splitlines()
                if s.strip().lstrip("#").strip()), "")
    g = _kisa(Path(girisim.rstrip("/")).name, 16) if girisim else "?"
    on = f"Neon denetçi ({g}) komut çalıştıracak: "
    ne = f"“{_kisa(ilk, max(15, 75 - len(on) - 3))}”" if ilk else f"({_kisa(gorev or '?', 30)})"
    return f"{on}{ne}\nSohbette konuştuysanız onayla, yoksa reddet."


def _tarama_sorusu(k: list[str], cwd: str | None) -> str:
    """kaynak-neon için en çok iki kısa satır: tarama sorusunun ilk satırı ve ne zaman
    onaylanır. Kalıp konsey-tur1 sorusuyla aynı."""
    import os
    soru = None
    if "kaynak-neon" in k:
        geri, j = k[k.index("kaynak-neon") + 1:], 0
        while j < len(geri):
            if geri[j] in {"--claude-liste", "--claude-model", "--model"}:
                j += 2
            elif geri[j].startswith("-"):
                j += 1
            else:
                soru = geri[j]
                break
    metin = None
    if soru:
        try:
            metin = Path(os.path.join(cwd or str(KOK), os.path.expanduser(soru))).read_text()
        except Exception:
            metin = None
    ilk = next((s.strip().lstrip("#").strip() for s in (metin or "").splitlines()
                if s.strip().lstrip("#").strip()), "")
    on = "Neon kaynak taraması yapacak: "
    ne = f"“{_kisa(ilk, max(15, 75 - len(on) - 3))}”" if ilk else f"({_kisa(soru or '?', 30)})"
    return f"{on}{ne}\nSohbette konuştuysanız onayla, yoksa reddet."


def _cekirdekte(yol: str) -> bool:
    try:
        return CEKIRDEK.resolve() in (Path(yol) if Path(yol).is_absolute() else KOK / yol).resolve().parents
    except Exception:
        return False


def _bash(komut: str, cwd: str | None):
    kalan, heredoclar = _heredoc_ayir(_yonlendirme_temizle(komut))
    parcalar = [(p, _kelimeler(p)) for p in _parcalar(kalan)]

    # Heredoc gövdeleri: yorumlayıcıya gidiyorsa kod, kod dosyasına yazılıyorsa kod
    for satir, govde in heredoclar:
        once = satir.split("<<")[0]
        tuketici = _ilk(_kelimeler((_parcalar(once) or [""])[-1]))
        sonra = satir.split("<<", 1)[1]
        # `cat <<EOF | python3 -`: gövde borudan bir yorumlayıcıya gidiyor
        for p in _parcalar(sonra)[1:]:
            ad = _ilk(_kelimeler(p))
            if YORUMLAYICI_RE.fullmatch(ad) or ad in KABUK:
                tuketici = ad
                break
        hedefler = _cikti_hedefleri(sonra) + _cikti_hedefleri(once)
        kod = None
        if YORUMLAYICI_RE.fullmatch(tuketici) or tuketici in KABUK:
            if _gercek_holdout_cagrisi(govde):
                return ("ask", _holdout_sorusu(govde, []))
            if (YORUMLAYICI_RE.fullmatch(tuketici) and CEKIRDEK_IMPORT_RE.search(govde)
                    and KONSEY_TUR1_CAGRI_RE.search(govde) and not _kodda_agy(govde)):
                return ("ask", _konsey_sorusu([], cwd))
            if (YORUMLAYICI_RE.fullmatch(tuketici) and CEKIRDEK_IMPORT_RE.search(govde)
                    and DENETCI_CAGRI_RE.search(govde) and not _kodda_agy(govde)):
                return ("ask", _denetim_sorusu([], cwd))
            if (YORUMLAYICI_RE.fullmatch(tuketici) and CEKIRDEK_IMPORT_RE.search(govde)
                    and TARAMA_CAGRI_RE.search(govde) and not _kodda_agy(govde)):
                return ("ask", _tarama_sorusu([], cwd))
            kod = _kod_icerigi(govde, holdout_denetle=False,
                               ic_api_denetle=bool(CEKIRDEK_IMPORT_RE.search(govde)))
            if kod:
                kod = (kod[0], kod[1] + METIN_IPUCU)
            if tuketici in KABUK:
                ic = _bash(govde, cwd)
                if ic:
                    return ic
        for h in hedefler:
            if Path(h).name in KORUNAN_DOSYALAR:
                return ("deny", f"{Path(h).name} yalnızca `python3 -m cekirdek` araçlarıyla yazılır.")
            if DATA_RE.search(h):
                return ("deny", f"{HAM} salt okunurdur; hiçbir dosyası değiştirilmez.")
            if Path(h).suffix.lower() in KOD_UZANTILARI and not _cekirdekte(h):
                kod = kod or _kod_icerigi(govde)
        if kod:
            return ("deny", kod[1])

    # 7. Neon yalnızca araçla
    for p, k in parcalar:
        a = _agy_karari(p)
        if a:
            return a
        if "-c" in k and k.index("-c") + 1 < len(k) and YORUMLAYICI_RE.fullmatch(_ilk(k)):
            if _kodda_agy(k[k.index("-c") + 1]):
                return ("deny", AGY_MESAJI)

    # 6. Git geçmişi
    for p, k in parcalar:
        g = _git_karari(p, k)
        if g:
            return g

    # 8. Konsey Tur 1: Neon'a soru gider; kullanıcı soru metnini görüp onaylar
    # 9. Neon denetimi: Neon girişim verisinin kopyasında komut çalıştırır; aynı kalıp
    for p, k in parcalar:
        if _cekirdek_cli(k, ("konsey-tur1",)):
            return ("ask", _konsey_sorusu(k, cwd))
        if _cekirdek_cli(k, ("denetim-neon",)):
            return ("ask", _denetim_sorusu(k, cwd))
        if _cekirdek_cli(k, ("kaynak-neon",)):
            return ("ask", _tarama_sorusu(k, cwd))
        if "-c" in k and k.index("-c") + 1 < len(k) and YORUMLAYICI_RE.fullmatch(_ilk(k)):
            kod = k[k.index("-c") + 1]
            if CEKIRDEK_IMPORT_RE.search(kod) and KONSEY_TUR1_CAGRI_RE.search(kod):
                return ("ask", _konsey_sorusu([], cwd))
            if CEKIRDEK_IMPORT_RE.search(kod) and DENETCI_CAGRI_RE.search(kod):
                return ("ask", _denetim_sorusu([], cwd))
            if CEKIRDEK_IMPORT_RE.search(kod) and TARAMA_CAGRI_RE.search(kod):
                return ("ask", _tarama_sorusu([], cwd))

    # 3. Holdout açma: yalnızca gerçek açılış sorulur (CLI ya da çekirdeği çağıran -c kodu)
    for p, k in parcalar:
        if _cekirdek_cli(k, ("holdout-ac", "ileri-test-ac")):
            return ("ask", _holdout_sorusu(p, k))
        if "-c" in k and k.index("-c") + 1 < len(k):
            kod = k[k.index("-c") + 1]
            if YORUMLAYICI_RE.fullmatch(_ilk(k)) and _gercek_holdout_cagrisi(kod):
                return ("ask", _holdout_sorusu(p, k))
            if _ilk(k) in KABUK:
                ic = _bash(kod, cwd)
                if ic:
                    return ic

    # 5. Araç dosyaları
    for p, k in parcalar:
        for dosya in KORUNAN_DOSYALAR:
            if dosya not in p:
                continue
            d_re = re.compile(re.escape(dosya))
            alt, _ = _git_alt_komut(k) if _ilk(k) == "git" else ("", [])
            if _degistirir(p, k, d_re) or alt in {"checkout", "restore", "rm", "mv"}:
                return ("deny", f"{dosya} yalnızca `python3 -m cekirdek` araçlarıyla yazılır.")

    # 1. Data's
    for p, k in parcalar:
        if _ozyinelemeli_data(k, cwd):
            return ("deny", f"Bu özyinelemeli arama ham veri klasörünün ({HAM}) içini de tarar. "
                            "Hedefi daralt, `--exclude-dir=\"Data's\"` ekle ya da Grep aracını/rg'yi bayraksız kullan "
                            "(onlar .gitignore'a uyar).")
    data_cwd = _icinde(cwd, DATA_RE)
    atama = lambda p, desen: any(desen.search(_normal(v)) for v in _atama_degerleri(p))
    dokunan = [(p, k) for p, k in parcalar
               if data_cwd or _yol_gecer(k, DATA_RE) or _girdi_yonlendirme(p, DATA_RE)
               or atama(p, DATA_RE)]
    if dokunan:
        if any(_degistirir(p, k, DATA_RE) and not _cekirdek_cli(k) for p, k in dokunan) or \
                (data_cwd and any(_ilk(k) in DEGISTIREN_KOMUT for _, k in dokunan)):
            return ("deny", f"{HAM} salt okunurdur; hiçbir dosyası değiştirilmez.")
        # Okuma: zincirde geçen korunan yolların hepsi README ise içerik serbesttir;
        # zincirin öbür parçaları (cp, python betiği) denetlenmez (Demo2/01, 20.12.2026).
        yalniz_belge = not data_cwd and all(
            _readme_mi(w)
            for p, k in dokunan
            for w in ([k[0]] + _yol_kelimeleri(k) if k else [])
            + [m.group(1) for m in re.finditer(r"(?<![<0-9])<(?![<(])\s*(\S+)", p)]
            + _atama_degerleri(p)
            if DATA_RE.search(_normal(w)))
        guvensiz = [] if yalniz_belge else [p for p, k in parcalar if not _guvenli(p, k)]
        if guvensiz:
            return ("deny", f"Ham veri ({HAM}) içeriği doğrudan okunmaz. Veri girişime "
                            "`python3 -m cekirdek veri-kopyala` ile (holdout kesilerek) kopyalanır; "
                            "README ve dosya listesi serbest. Ham veriye dokunan bir zincirde her parça "
                            "listeleme, README ya da veri-kopyala olmalı; güvensiz sayılan parça: "
                            f"`{_kisa(guvensiz[0], 80)}`. Onu ayrı çalıştır. Araç uymuyorsa kullanıcıyla konuş.")

    # 2. Girişim verisi
    g_cwd = _icinde(cwd, GVERI_RE) or bool(cwd and GVERI_CWD_RE.search(_normal(cwd)))
    if g_cwd or any(_yol_gecer(k, GVERI_RE) or _girdi_yonlendirme(p, GVERI_RE) or atama(p, GVERI_RE)
                    for p, k in parcalar):
        izinli_cli = ("defter", "sonuc-ekle", "deneme-ekle", "veri-kopyala", "holdout-ac",
                      "ileri-test-tanimla", "ileri-test-ac", "dilim-tanimla", "dilim-ac",
                      "donem-kullanimi", "holdout-tanimla")
        guvensiz = [(p, k) for p, k in parcalar if not (_guvenli(p, k) or _cekirdek_cli(k, izinli_cli))]
        if guvensiz and all(_ilk(k) == "rm" for _, k in guvensiz):
            return ("ask", _kopya_silme_sorusu(" && ".join(p for p, _ in guvensiz)))
        if guvensiz:
            return ("deny", "Girişim verisi (veri/is, veri/holdout, veri/ileri) yalnızca "
                            "cekirdek.veri.yukle(girisim, deneme_id, dosya) ile, kayıtlı bir deneme "
                            "adına okunur. Listeleme serbest; listeleme başka komutlarla aynı "
                            f"zincirdeyse güvensiz sayılan parça: `{_kisa(guvensiz[0][0], 80)}`. "
                            "Onu ayrı çalıştır.")

    # 2b. Kopyayı içeren üst klasörü silmek (veri/, girişim, evren, Girisimler/) da SORU.
    # 14.12.2026: `rm -r <girişim>/veri` yukarıdaki desene uymadığı için sorusuz geçti.
    for p, k in parcalar:
        silen = _ilk(k) in {"rm", "rmdir", "mv"} or (_ilk(k) == "find" and "-delete" in k)
        if silen and any(_girisim_verisini_kapsar(w, cwd) for w in _yol_kelimeleri(k)
                         if not w.startswith("-")):
            return ("ask", _kopya_silme_sorusu(p))
    return None


def _girisim_verisini_kapsar(yol: str, cwd: str | None) -> bool:
    """yol; Girisimler/, bir evren, bir girişim ya da girişimin veri/ klasörü mü (ya da onları içeren bir üst klasör mü)?"""
    import os
    y = os.path.expanduser(_normal(yol))
    y = os.path.normpath(os.path.join(cwd or str(KOK), y))
    gir = str(KOK / "Girisimler")
    if gir == y or gir.startswith(y.rstrip("/") + "/"):
        return True
    if not y.startswith(gir + "/") or os.path.isfile(y):  # dosya (GIRISIM_LISTESI.md vb.) veri içermez
        return False
    p = y[len(gir) + 1:].split("/")
    if "." in p[-1].lstrip(".") and p[-1] != "veri":  # uzantılı ad: evren ve girişim klasörlerinde nokta yok
        return False
    return len(p) <= 2 or (len(p) == 3 and p[2] == "veri")


def karar(girdi: dict) -> tuple[str, str] | None:
    """(permissionDecision, gerekçe) ya da None (karışma)."""
    arac = girdi.get("tool_name", "")
    gi = girdi.get("tool_input", {}) or {}
    cwd = girdi.get("cwd")

    if arac == "Bash":
        return _bash(gi.get("command", ""), cwd)

    yol_ham = str(gi.get("file_path") or gi.get("notebook_path") or gi.get("path") or "")
    yol = _normal(yol_ham)

    if arac in {"Write", "Edit", "MultiEdit", "NotebookEdit"}:
        if DATA_RE.search(yol):
            return ("deny", f"{HAM} salt okunurdur.")
        if Path(yol).name in KORUNAN_DOSYALAR:
            return ("deny", f"{Path(yol).name} yalnızca `python3 -m cekirdek` araçlarıyla yazılır.")
        icerik = " ".join(str(gi.get(a, "")) for a in ("content", "new_string", "new_source"))
        for e in gi.get("edits", []) or []:
            icerik += " " + str(e.get("new_string", ""))
        if Path(yol).suffix.lower() in KOD_UZANTILARI and not _cekirdekte(yol_ham):
            sorun = _kod_icerigi(icerik)
            if sorun:
                return ("deny", sorun[1])
        return None

    if arac in {"Read", "NotebookRead"}:
        if DATA_RE.search(yol) and not _readme_mi(yol):
            return ("deny", f"Ham veri ({HAM}) içeriği doğrudan okunmaz (README serbest). "
                            "`python3 -m cekirdek veri-kopyala` kullan.")
        if GVERI_RE.search(yol):
            return ("deny", "Girişim verisi cekirdek.veri.yukle ile okunur.")
        return None

    if arac == "Grep":
        if (DATA_RE.search(yol) or (not yol and _icinde(cwd, DATA_RE))) and not _readme_mi(yol):
            return ("deny", f"Ham veri ({HAM}) içinde içerik araması yapılmaz.")
        if GVERI_RE.search(yol):
            return ("deny", "Girişim verisi içinde içerik araması yapılmaz.")
        return None
    return None


def main() -> int:
    try:
        girdi = json.load(sys.stdin)
        k = karar(girdi)
    except Exception as e:  # fail-open
        print(f"cekirdek.kanca hatası (işlem engellenmedi): {e}", file=sys.stderr)
        return 0
    if k is None:
        return 0
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                             "permissionDecision": k[0],
                                             "permissionDecisionReason": k[1]}},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
