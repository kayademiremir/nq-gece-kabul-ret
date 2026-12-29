"""Denetçi: Gemini Neon bir girişimin izinli veri kopyasında komut çalıştırarak bağımsız
yeniden hesap ya da kod denetimi yapar (Metodoloji §4.1 Bağımsız denetim, §2 Eşzamanlılık).

Neden: §4.1'e göre kodu yazan ajan kendi kodunu doğrulayamaz; denetçi tercihen farklı
bir model ailesindendir; GO'dan önce sonuç ham veriden bağımsız yeniden hesaplanır,
No-Go'dan önce kod ve güç hesabı okunur. Konsey turları komutsuzdur; denetçi python
çalıştırmalıdır. Bu yüzden Neon Trade'i hiç görmez: veri ve belgeler Trade DIŞINA
kopyalanır; agy bubblewrap kafesinde (konsey.kafes_oneki) yalnızca bu kopyayı (salt
okunur), kendi çalışma klasörünü ve python paketlerini (konsey.kafes_paketleri, salt
okunur) görür. Kafes dosyaları sınırlar, ağı değil: komutlar ağa çıkabilir.

Akış (`neon_denetimi`; komut `python3 -m cekirdek denetim-neon`):
1. Plan: kopyalanacak dosyalar girisim.json'dan çıkarılır, var oldukları ve ön kayıt
   bölümü denetlenir (veri okunmaz). Eksik varsa kayıt açılmadan durulur.
2. Defterde `denetim` amaçlı deneme açılır ve commit'lenir (deneme sayılmaz). Veriye
   bu kayıttan önce dokunulmaz.
3. Kopya: ~/.cache/trade_denetim/<Evren>_<NN_Ad>_<N###>/{girdi,calisma}. /tmp kullanılmaz
   (kafes /tmp'yi boş tmpfs ile örter). Veri YALNIZCA veri._kopya_yaz ile, bu deneme adına
   alınır: veri.yukle ile aynı kilit kararı, ama parça parça (büyük dosya belleğe
   sığsın diye). Örneklem içi (açılmamış dilimin satırları kesilir), açılmış holdout ve
   açılmış ileri test. Açılmamış dönem hiç istenmez. Açılmış dönem kilitli değildir;
   denetim onu da okur (veri.py). `--veri` ile yalnızca seçilen dosyalar verilir;
   verilmeyenlerin adı VERI.md'ye ve istek kaydına yazılır.
   veri/turetilmis kopyalanmaz. Veri klasörlerinin adı girişimdekinden farklıdır
   (veri/orneklem_ici, veri/acilmis_holdout, veri/acilmis_ileri): Neon'un betikleri
   girişime kopyalanınca kancanın girişim verisi deseni (veri/is ...) tetiklenmesin.
4. Belgeler (kip ayrımı bağımsızlık içindir):
   - Her iki kip: belgeler/GOREV.md, belgeler/ON_KAYIT.md (KARAR_GUNLUGU.md'nin yalnızca
     "## Ön kayıt" bölümü), belgeler/VERI.md (araç üretir: dosyalar, satır, sütun, zaman
     aralığı, dönem sınırları, kopyaya girmeyen kilitli aralıklar), belgeler/Metodoloji.md.
   - yeniden-hesap: başka hiçbir şey. Günlüğün geri kalanı (rapor, seyir, bakış
     gerekçeleri, konsey ve önceki denetim cevapları), DENEME_DEFTERI (sonuç özetleri),
     girisim.json (açılış gerekçeleri), kod/, seriler/, ciktilar/ ve çekirdek sonuç sayısı
     ya da Claude'un kodunu taşır; verilmez.
   - kod-denetimi: ek olarak girisim/kod/, girisim/seriler/ ve girisim/ciktilar/ (tamamı;
     No-Go öncesi kod ve güç denetimi sonuçları görmeyi gerektirebilir), girisim/KARAR_GUNLUGU.md
     (tamamı), girisim/DENEME_DEFTERI.jsonl ve çekirdeğin kaynağı (cekirdek/; kanca, konsey, denetci,
     konsey_gizli.txt ve testler hariç). Girişim kodundaki cekirdek.veri.yukle kopyada
     çalışmaz (Girisimler/ yok); Neon veriyi girdi/veri/'den okur.
   Verilen her dosya (yol, kaynak, bayt, sha256; veride satır ve aralık) istek kaydına girer.
   Sınırlar: ön kayıt bölümünde ön eleme sayıları bulunabilir (sonuç verisine bakmaz,
   §4.3); görev metnini Claude yazar, araç onda sonuç sayısı olup olmadığını denetleyemez.
5. Neon: izin read_file(girdi), read_file(calisma), write_file(calisma), command(*); yasak
   mcp(*), execute_url(*). `--dangerously-skip-permissions` yok (agy_cagir denetler).
   agy kipi `accept-edits`: plan kipinde Neon planı yazıp onay bekledi, betik çalıştırmadı
   (20.12.2026 sınaması). search_web izin kuralına tabi değil (konsey.py),
   kayda geçer. Kafes agy'nin eski konuşmalarını ve hafızasını örter
   (konsey.AGY_GECMIS): onlarda önceki konsey turlarının okuduğu sonuçlar durur.
6. Kayıt: girişimde DENETIM.jsonl. Konsey kaydıyla aynı yapı: hash zinciri, yalnızca
   araç yazar, kanca korur (KORUNAN_DOSYALAR), git çapası, `denetim-dogrula`
   (konsey.zincir_dogrula). Her denetim iki satır: istek (Neon'dan ÖNCE yazılır ve
   commit'lenir: görev, kip, deneme, verilenler, kilitli kalanlar, izin, kafes, model,
   agy sürümü, onay) ve sonuç (ham cevap, araç adımları, komutlar, okunan yollar,
   reddedilenler, web, token, süre, Neon'un dosyaları sha256'larıyla; hata da kaydedilir).
   Neon'un çalışma klasörüne yazdığı dosyalar girişimde denetim/<N###>/'e kopyalanıp
   commit'lenir; dogrula hash'lerini de denetler. Okunabilir görünüm KARAR_GUNLUGU.md'nin
   "## Denetim" bölümüdür (türetilmiş). Deneme, sonucu (durum ve kayıt no) yazılarak
   kapanır; hüküm (hata mı, yeni seçim mi, yeniden hesap tuttu mu) yürütücü ve kullanıcı
   tarafından günlüğe yazılır.
   Neden KONSEY.jsonl değil: konsey §5 karar anlarının görüşüdür, denetim §4.1'in
   teknik adımıdır; alanları farklıdır (dosyalar, komutlar) ve konsey kimlik sayacı ile
   görünümü karışmasın. Koruma aynıdır.
   Hüküm: Neon yazılı hükmünü baştan çalışma klasöründe HUKUM.md'ye yazar ve günceller;
   sonuç satırına ve görünüme girer. Yoksa görünüm "denetim yapılmamış sayılır" der
   (Metodoloji §4.1). Zaman aşımında (ZAMAN_ASIMI, konseyden uzun) akışın o ana kadarki
   komut ve okuma kaydı da korunur (konsey.ZamanAsimi). Kod denetimi kipinde görev
   okumadır; bütün sonucun yeniden hesabı yeniden-hesap kipinin işidir (Demo2/05).
7. Kopya (girdi/ ve calisma/) iş bitince silinir; hata olsa da.

Kullanıcı onayı: Bash'ten `denetim-neon` çağrısında kanca iki satırlık soru sorar (kanca
kural 9). Görevi önce sohbette konuş. API'den çağrıda onay sorulmadığı kayda geçer.
Testler: cekirdek/testler/test_denetci.py (ağsız) ve gerçek Neon'la `-m neon`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from pathlib import Path

from . import defter, konsey, veri

KAYIT_ADI = "DENETIM.jsonl"
BASLIK = "## Denetim"
KIPLER = {
    "yeniden-hesap": "bağımsız yeniden hesap: ön kayıt ve veri verilir; girişimin kodu ve sonuçları verilmez",
    "kod-denetimi": "kod ve yöntem denetimi: kod, karar günlüğü, defter, ön kayıt ve veri verilir",
}
KOPYA_KOK = Path(os.environ.get("TRADE_DENETIM_KOK", str(Path.home() / ".cache" / "trade_denetim")))
YASAK_KOPYA_KOKLERI = (Path("/tmp"),)   # kafes /tmp'yi örter; Trade ayrıca yasak
CEKIRDEK_HARIC = {"kanca.py", "konsey.py", "denetci.py", "konsey_gizli.txt", "testler", "__pycache__"}
CIKTI_DOSYA_SINIRI = 5 * 2**20      # bayt; daha büyük Neon dosyası girişime kopyalanmaz (hash'i yazılır)
CIKTI_TOPLAM_SINIRI = 50 * 2**20
AGY_KIPI = "accept-edits"   # plan kipinde Neon betik çalıştırmıyor (konsey.agy_cagir)
VERI_ADLARI = {"is": "orneklem_ici", "holdout": "acilmis_holdout", "ileri": "acilmis_ileri"}
# Demo2/05 (21.12.2026): kod denetimi 900 sn'de kesildi, yazılı hüküm kalmadı; çıktılarını kodu
# yazan ajan yorumladı ve üç yanlış okuma yaptı. Neon hükmü baştan bir dosyaya yazar ve
# günceller (zaman aşımında da kalır); süre konseyden uzundur (alışkanlık sayısı).
HUKUM_DOSYASI = "HUKUM.md"
ZAMAN_ASIMI = 1800
HUKUM_YOK = ("⚠ YAZILI HÜKÜM YOK: denetim yapılmamış sayılır ve yeniden çalıştırılır; ara çıktıları "
             "kodu yazan ajan yorumlamaz (Metodoloji §4.1).")


class DenetimHatasi(defter.DefterHatasi):
    pass


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def gorev_ozeti(metin: str, n: int = 60) -> str:
    """Görevin ilk anlamlı satırı (başlık işaretleri atılır)."""
    for s in metin.splitlines():
        s = s.strip().lstrip("#").strip()
        if s:
            return konsey._tek_satir(s, n)
    return ""


# ---------------------------------------------------------------- plan ve kopya

def on_kayit_bolumu(gunluk: str) -> str | None:
    """KARAR_GUNLUGU.md'nin '## Ön kayıt' bölümü (bir sonraki # ya da ## başlığına kadar;
    kod bloğu içindeki satırlar başlık sayılmaz)."""
    satirlar, bas, blokta = gunluk.splitlines(), None, False
    for n, s in enumerate(satirlar):
        if s.lstrip().startswith("```"):
            blokta = not blokta
            continue
        if blokta or not re.match(r"#{1,2} ", s):
            continue
        if bas is not None:
            return "\n".join(satirlar[bas:n]).strip() + "\n"
        if s.strip() == "## Ön kayıt":
            bas = n
    return None if bas is None else "\n".join(satirlar[bas:]).strip() + "\n"


def veri_plani(g: Path) -> list[tuple[str, str]]:
    """Kopyalanacak (bolum, dosya) çiftleri: örneklem içi kopyalar ve AÇILMIŞ holdout /
    ileri test dönemlerinin dosyaları. Açılmamış dönem plana hiç girmez."""
    ayar = defter.ayar_oku(g)
    plan = [("is", c["dosya"]) for v in ayar.get("veri", []) for c in (v.get("is_cikti") or {}).values()]
    for donem in ("holdout", "ileri"):
        if (ayar.get(donem) or {}).get("acilislar"):
            plan += [(donem, p.name) for p in sorted((g / "veri" / donem).glob("*.parquet"))]
    return plan


def kilit_durumu(g: Path) -> list[dict]:
    """Dönemler ve dilimler: aralık ve kopyaya girip girmediği."""
    ayar = defter.ayar_oku(g)
    d = []
    for donem in ("holdout", "ileri"):
        x = ayar.get(donem)
        if x:
            acik = bool(x.get("acilislar"))
            d.append({"ad": defter.DONEM_ADI[donem], "baslangic": x["baslangic"], "bitis": x.get("bitis"),
                      "acik": acik, "kopyada": acik})
    for ad, x in (ayar.get("dilimler") or {}).items():
        acik = bool(x.get("acilislar"))
        d.append({"ad": f"örneklem içi dilim '{ad}'", "baslangic": x["baslangic"], "bitis": x["bitis"],
                  "acik": acik, "kopyada": acik})
    return d


def _veri_kopyala(g: Path, did: str, girdi: Path, plan: list[tuple[str, str]]) -> list[dict]:
    """Planı veri._kopya_yaz ile (bu denetim denemesi adına, parça parça) girdi/veri/'ye yazar."""
    verilen = []
    for bolum, dosya in plan:
        hedef = girdi / "veri" / VERI_ADLARI[bolum] / dosya
        k = veri._kopya_yaz(g, did, dosya, hedef, bolum)
        k["sutunlar"] = k["sutunlar"][:60]
        verilen.append({"yol": str(hedef.relative_to(girdi)), "kaynak": f"veri/{bolum}/{dosya}", **k,
                        "bayt": hedef.stat().st_size, "sha256": _sha(hedef)})
    return verilen


def veri_sec(plan: list[tuple[str, str]], secilen: list[str] | None) -> tuple[list[tuple[str, str]], list[str]]:
    """Planı yalnızca adı verilen dosyalara indirir; (plan, verilmeyen dosyaların yolu) döner.
    Ad hem örneklem içinde hem açılmış holdout/ileri testte varsa hepsi verilir. Seçim yoksa hepsi."""
    if not secilen:
        return plan, []
    adlar = {a if a.endswith(".parquet") else f"{a}.parquet" for a in secilen}
    bilinmeyen = sorted(adlar - {d for _, d in plan})
    if bilinmeyen:
        raise DenetimHatasi(f"Seçilen veri dosyası denetime verilebilecekler arasında yok: {', '.join(bilinmeyen)}. "
                            f"Verilebilecekler: {', '.join(dict.fromkeys(d for _, d in plan)) or 'yok'}.")
    return [x for x in plan if x[1] in adlar], [f"veri/{b}/{d}" for b, d in plan if d not in adlar]


def _veri_md(g: Path, kip: str, verilen: list[dict], kilit: list[dict], verilmeyen: list[str]) -> str:
    s = [f"# Verilen veri ({g.parent.name}/{g.name})", "",
         f"Kip: {kip}. Tarihler UTC. İndeks zaman damgasıdır (OHLCV'de bar başlangıcı).", "",
         "## Dosyalar", ""]
    for v in verilen:
        aralik = f", {v['ilk']} → {v['son']}" if v.get("ilk") else ""
        s.append(f"- `{v['yol']}`: {v['satir']} satır{aralik}; sütunlar: {', '.join(v['sutunlar'])}")
    if verilmeyen:
        s += ["", "## Verilmeyen dosyalar", "",
              "Girişimde var ve kilitli değil; bu denetim için seçilmedi, kopyada YOK:", ""]
        s += [f"- `{x}`" for x in verilmeyen]
    s += ["", "## Dönemler ve kilitler", ""]
    for x in kilit:
        durum = "açıldı, verilen dosyalarda satırları VAR" if x["kopyada"] else "KİLİTLİ, satırları kopyada YOK"
        s.append(f"- {x['ad']}: {x['baslangic']} → {x['bitis'] or 'açık uçlu'} ({durum})")
    if not kilit:
        s.append("- (tanımlı dönem ya da dilim yok)")
    return "\n".join(s) + "\n"


def _kopyala_agac(kaynak: Path, hedef: Path, haric: set[str] = frozenset({"__pycache__"})) -> None:
    def yoksay(_, adlar):
        return [a for a in adlar if a in haric]
    shutil.copytree(kaynak, hedef, symlinks=True, ignore=yoksay)


def _belgeler(g: Path, kip: str, gorev: str, on_kayit: str, girdi: Path,
              verilen: list[dict], kilit: list[dict], verilmeyen: list[str]) -> list[dict]:
    b = girdi / "belgeler"
    b.mkdir(parents=True)
    (b / "GOREV.md").write_text(gorev)
    (b / "ON_KAYIT.md").write_text(on_kayit)
    (b / "VERI.md").write_text(_veri_md(g, kip, verilen, kilit, verilmeyen))
    kaynaklar = {"belgeler/GOREV.md": "görev metni", "belgeler/ON_KAYIT.md": "KARAR_GUNLUGU.md '## Ön kayıt' bölümü",
                 "belgeler/VERI.md": "araç üretti"}
    metod = konsey.KOK / "Metodoloji.md"
    if metod.exists():
        shutil.copyfile(metod, b / "Metodoloji.md")
        kaynaklar["belgeler/Metodoloji.md"] = "Metodoloji.md"
    if kip == "kod-denetimi":
        gk = girdi / "girisim"
        gk.mkdir()
        for ad in ("KARAR_GUNLUGU.md", "DENEME_DEFTERI.jsonl"):
            if (g / ad).exists():
                shutil.copyfile(g / ad, gk / ad)
                kaynaklar[f"girisim/{ad}"] = ad
        for ad in ("kod", "seriler", "ciktilar"):
            if (g / ad).is_dir():
                _kopyala_agac(g / ad, gk / ad)
                kaynaklar[f"girisim/{ad}/"] = f"{ad}/"
        cek = Path(__file__).resolve().parent
        _kopyala_agac(cek, girdi / "cekirdek", set(CEKIRDEK_HARIC))
        kaynaklar["cekirdek/"] = "cekirdek/ (kanca, konsey, denetci, gizli liste ve testler hariç)"
    sonuc = []
    for p in sorted(x for x in girdi.rglob("*") if x.is_file() and not x.is_symlink()):
        rel = str(p.relative_to(girdi))
        if rel.startswith("veri/"):
            continue
        kaynak = next((v for k, v in kaynaklar.items() if rel == k or (k.endswith("/") and rel.startswith(k))), None)
        sonuc.append({"yol": rel, "kaynak": kaynak, "bayt": p.stat().st_size, "sha256": _sha(p)})
    return sonuc


# ---------------------------------------------------------------- Neon

def izin_ayari(girdi: Path, calisma: Path) -> dict:
    return {"permissions": {"allow": [f"read_file({girdi})", f"read_file({calisma})",
                                      f"write_file({calisma})", "command(*)"],
                            "deny": ["mcp(*)", "execute_url(*)"]}}


def prompt(kip: str, gorev: str, girdi: Path, calisma: Path) -> str:
    bag = ("Bu kipte girişimin kodunu, sonuçlarını ve yürütücü ajanın notlarını BİLEREK görmüyorsun: "
           "hesabın bağımsız olmalı. Ön kayıtta belirsiz kalan bir seçimi yapman gerekirse seçimini ve "
           "nedenini açıkça yaz." if kip == "yeniden-hesap" else
           f"Girişimin kodu {girdi}/girisim/kod/, karar günlüğü ve deneme defteri {girdi}/girisim/ altında; "
           f"çekirdek kütüphanenin kaynağı {girdi}/cekirdek/ altında. Koddaki cekirdek.veri.yukle çağrısı "
           f"burada çalışmaz; veriyi {girdi}/veri/ altından oku.")
    kapsam = ("Kapsam: sonucu ön kayıttan ve veriden baştan, kendi kodunla hesapla." if kip == "yeniden-hesap" else
              "Kapsam: kodu ve güç hesabını OKU; ön kayıttaki tanımı yapıyor mu, sonucu bir yöne bozan hata var mı. "
              "Bütün sonucun yeniden hesabı bu kipin işi değildir (o, yeniden-hesap kipidir); betiği yalnızca "
              "belirli bir şüpheyi sınamak için küçük tut.")
    return f"""Sen Gemini Neon'sun. Bu çağrıda bir kantitatif trading girişiminin BAĞIMSIZ DENETÇİSİSİN. Çalışma kuralları {girdi}/belgeler/Metodoloji.md'de (§4.1: kodu yazan ajan kendi kodunu doğrulayamaz; denetçi farklı bir model ailesindendir). Yürütücü ajan Claude'dur; karar kullanıcınındır.

Kip: {kip} ({KIPLER[kip]}). {bag}

Dosyalar (salt okunur): {girdi}
- belgeler/GOREV.md: görev (aşağıda da var); belgeler/ON_KAYIT.md: ön kayıt; belgeler/VERI.md: verilen dosyalar, varsa verilmeyen dosyalar, dönemler ve kopyaya GİRMEYEN kilitli aralıklar.
- veri/: parquet dosyaları (indeks UTC zaman damgası).
Çalışma klasörün (şu anki klasör, yazılabilir): {calisma}. Betiklerini ve çıktılarını yalnızca buraya yaz; hepsi girişime kopyalanır ve kayda geçer.

Komut çalıştırabilirsin: python3 (pandas, numpy, pyarrow, scipy, statsmodels kurulu). Ağ yok; paket kurulamaz. Bu iki klasörün dışında işine yarayacak dosya yok; başka yer arama.

Süre sınırı: yaklaşık {ZAMAN_ASIMI // 60} dakika; sonra çağrı kesilir ve yalnızca çalışma klasöründeki dosyalar kalır. Bu yüzden YAZILI HÜKMÜNÜ ÖNCE YAZ: işe başlarken çalışma klasörüne {HUKUM_DOSYASI} dosyasını aç, ilk okumadan sonra kısa hükmünü (bulgular, hata mı yeni seçim mi, emin olmadıkların) yaz ve her yeni bulguda güncelle. Kesilirsen hükmün bu dosyadır; dosya yoksa denetim yapılmamış sayılır.

{kapsam}

Kurallar: İleri sürdüğün her sayıyı çalışma klasöründeki bir betikle hesapla ve betiği çalıştır; tahmin etme. Veride gördüğün tuhaflıkları raporla. Görevin tanımı dışında bir varyant hesaplama, öner (Metodoloji §4.1). Görev ya da ön kayıt yanlış ya da eksik görünüyorsa söyle.

Cevap Türkçe olsun. Sonunda şunlar bulunsun: bulduğun sayılar (her biri hangi betikten), varsayımların, bilinmeyenler ve çalıştırdığın komutların listesi.

GÖREV (başı ve sonu <<< >>>):
<<<
{gorev.strip()}
>>>
"""


KOMUT_ANAHTARLARI = {"commandline", "command", "cmd", "command_line", "commandtext"}


def komutlar(d: dict) -> list[dict]:
    """Akıştaki komut adımları (ad, komut, durum, hata). Araç adı agy sürümüne göre
    değişebilir; adında command/terminal/shell geçen her adım alınır, ham adımlar da ayrıca
    kayda girer (`araclar`)."""
    sonuc = []
    for a in d.get("araclar") or []:
        ad = str(a.get("ad") or "")
        if not any(x in ad.lower() for x in ("command", "terminal", "shell")):
            continue
        par = a.get("parametreler")
        komut = None
        if isinstance(par, dict):
            komut = next((v for k, v in par.items() if k.lower() in KOMUT_ANAHTARLARI and isinstance(v, str)), None)
        sonuc.append({"ad": ad, "komut": komut if komut is not None else par,
                      "durum": a.get("durum"), "hata": a.get("hata")})
    return sonuc


def _ciktilari_al(calisma: Path, hedef: Path) -> list[dict]:
    """Neon'un çalışma klasörüne yazdığı dosyaları girişime kopyalar (boyut sınırıyla)."""
    liste, toplam = [], 0
    for p in sorted(calisma.rglob("*")):
        rel = p.relative_to(calisma)
        if "__pycache__" in rel.parts:
            continue
        if p.is_symlink():
            liste.append({"yol": str(rel), "atlandi": "bağlantı", "hedef": os.readlink(p)})
            continue
        if not p.is_file():
            continue
        b, h = p.stat().st_size, _sha(p)
        if b > CIKTI_DOSYA_SINIRI or toplam + b > CIKTI_TOPLAM_SINIRI:
            liste.append({"yol": str(rel), "bayt": b, "sha256": h, "atlandi": "boyut"})
            continue
        q = hedef / rel
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, q)
        toplam += b
        liste.append({"yol": str(rel), "bayt": b, "sha256": h})
    return liste


# ---------------------------------------------------------------- kayıt

def kayit_dosyasi(g: Path) -> Path:
    return g / KAYIT_ADI


def _onek(g: Path) -> str:
    return f"denetim: {g.parent.name}/{g.name} "


def _sonraki_kimlik(dosya: Path) -> str:
    nolar = [int(k["kimlik"][1:]) for k in konsey.kayitlar(dosya) if re.fullmatch(r"N\d+", str(k.get("kimlik")))]
    return f"N{max(nolar, default=0) + 1:03d}"


def dogrula(girisim) -> list[str]:
    """Denetim kaydı: hash zinciri, git'te yalnızca sona ekleme, silinmiş commit, ve
    girişime kopyalanan Neon dosyalarının hash'leri."""
    g = defter.girisim_yolu(girisim)
    dosya = kayit_dosyasi(g)
    sorunlar = konsey.zincir_dogrula(dosya, _onek(g))
    try:
        kayit = konsey.kayitlar(dosya)
    except ValueError:
        return sorunlar
    for k in kayit:
        if k.get("tur") != "sonuc":
            continue
        for c in k.get("ciktilar") or []:
            if c.get("atlandi"):
                continue
            p = g / "denetim" / str(k.get("kimlik")) / c["yol"]
            if not p.is_file():
                sorunlar.append(f"{k.get('kimlik')}: Neon dosyası yok: denetim/{k.get('kimlik')}/{c['yol']}")
            elif _sha(p) != c.get("sha256"):
                sorunlar.append(f"{k.get('kimlik')}: Neon dosyası değiştirilmiş: denetim/{k.get('kimlik')}/{c['yol']}")
    return sorunlar


def _md(istek: dict, k: dict) -> str:
    kim = k["kimlik"]
    komut = k.get("komutlar") or []
    red, web, oku = k.get("reddedilen") or [], k.get("web") or [], k.get("okunanlar") or []
    cikti = k.get("ciktilar") or []
    blok = [f"### {kim} · {istek['kip']} · {k['zaman']}", ""]
    u = konsey.uyarilar(k)
    blok += [f"**{x}**" for x in u] + ([""] if u else [])
    blok += [f"- **Asıl kayıt:** `{KAYIT_ADI}` no {istek['no']} (istek) ve {k['no']} (sonuç); bu blok "
             "türetilmiş görünümdür",
             f"- **Deneme:** {istek['deneme']} (`denetim`, deneme sayılmaz) · **Kullanıcı onayı:** {istek.get('onay')}",
             f"- **Neon:** Gemini `{istek.get('neon_model')}` (agy'nin bildirdiği: `{k.get('agy_model') or '?'}`) · "
             f"agy {istek.get('agy_surum')} · bubblewrap kafesi · {k.get('sure') or 0:.0f} sn · "
             f"conversation_id `{k.get('conversation_id') or '?'}`",
             f"- **Token:** `{json.dumps(k.get('usage'), ensure_ascii=False)}` · **agy durumu:** "
             f"`{k.get('status') or k.get('durum')}`",
             "- **Verilenler:** " + ", ".join(f"`{v['yol']}`" + (f" ({v['satir']} satır)" if "satir" in v else "")
                                              for v in istek.get("verilenler", [])[:40])
             + (" …" if len(istek.get("verilenler", [])) > 40 else ""),
             *(["- **Seçilmeyen veri dosyaları:** " + ", ".join(f"`{x}`" for x in istek["verilmeyen"])]
               if istek.get("verilmeyen") else []),
             "- **Kilitli, verilmeyen:** " + (", ".join(
                 f"{x['ad']} {x['baslangic'][:10]} → {(x['bitis'] or 'açık uçlu')[:10]}"
                 for x in istek.get("kilit", []) if not x["kopyada"]) or "yok"),
             f"- **Komutlar ({len(komut)}):** " + (", ".join(
                 f"`{konsey._tek_satir(c.get('komut'), 160)}` ({c.get('durum')})" for c in komut[:30]) or "yok")
             + (" …" if len(komut) > 30 else ""),
             "- **Reddedilen eylemler:** " + ("yok" if not red else
                                             f"**{len(red)}** ⚠ `{konsey._tek_satir(json.dumps(red, ensure_ascii=False))}`"),
             f"- **Web ({len(web)}):** " + (", ".join(f"`{konsey._tek_satir(w, 300)}`" for w in web) or "yok"),
             f"- **Okuduğu yollar ({len(oku)}):** " + (", ".join(f"`{y}`" for y in oku[:40]) or "yok")
             + (" …" if len(oku) > 40 else ""),
             f"- **Neon'un dosyaları (`denetim/{kim}/`):** " + (", ".join(
                 f"`{c['yol']}`" + (f" (kopyalanmadı: {c['atlandi']})" if c.get("atlandi") else "")
                 for c in cikti) or "yok"),
             "", "**Görev metni:**", "", konsey._alinti(istek["gorev"]), "",
             f"**Neon'un yazılı hükmü (`{HUKUM_DOSYASI}`):**", "",
             konsey._alinti(k["hukum"]) if k.get("hukum") else f"**{HUKUM_YOK}**", "",
             "**Neon'un cevabı (ham):**", "",
             konsey._alinti(k["cevap"]) if str(k.get("cevap") or "").strip() else "> (boş)", "",
             "_Karar (yeniden hesap tuttu mu, hata mı yeni seçim mi) Neon'un yazılı hükmüne dayanarak "
             "yürütücü ve kullanıcınındır; aşağıya ya da günlüğün ilgili yerine yazılır._"]
    return "\n".join(blok)


def _kapat(g: Path, did: str, ozet: dict, not_: str) -> None:
    """Denetim denemesinin sonucunu yazar (deneme kapanır, veri artık alamaz)."""
    try:
        defter.sonuc_ekle(g, did, ozet, None, not_)
    except defter.DefterHatasi as e:  # pragma: no cover
        import sys
        print(f"UYARI: {did} sonucu yazılamadı ({e}).", file=sys.stderr)


# ---------------------------------------------------------------- ana akış

def _kopya_koku(g: Path, kimlik: str) -> Path:
    kok = KOPYA_KOK / f"{g.parent.name}_{g.name}_{kimlik}"
    r = Path(os.path.abspath(kok))
    for yasak in (konsey.KOK, *YASAK_KOPYA_KOKLERI):
        y = Path(os.path.abspath(yasak))
        if r == y or y in r.parents or Path(yasak).resolve() in r.resolve().parents:
            raise DenetimHatasi(f"Denetim kopyası {yasak} altında olamaz ({kok}): Neon Trade'i görmemeli, "
                                "kafes /tmp'yi örter. TRADE_DENETIM_KOK'u ev dizini altında bir yere ver.")
    return kok


def neon_denetimi(gorev_yolu: str | Path, girisim, kip: str, model: str = konsey.NEON_MODEL,
                  onay: str = "yok (API'den çağrıldı; kanca sormadı)",
                  paketler=konsey.KAFES_PAKETLERI, veriler: list[str] | None = None) -> dict:
    """veriler: yalnızca bu veri dosyaları verilir (veri_sec); boşsa hepsi."""
    if kip not in KIPLER:
        raise DenetimHatasi("kip: " + " | ".join(KIPLER))
    gorev = Path(gorev_yolu).read_text()
    if not gorev.strip():
        raise DenetimHatasi("Görev dosyası boş.")
    g = defter.girisim_yolu(girisim)
    dosya = kayit_dosyasi(g)
    sorun = dogrula(g)
    if sorun:
        raise DenetimHatasi("Denetim kaydı denetimi başarısız; önce kullanıcıyla konuş: " + "; ".join(sorun))
    on_kayit = on_kayit_bolumu((g / "KARAR_GUNLUGU.md").read_text()) if (g / "KARAR_GUNLUGU.md").exists() else None
    if not on_kayit:
        raise DenetimHatasi("KARAR_GUNLUGU.md'de '## Ön kayıt' bölümü yok; denetçiye verilecek ön kayıt bulunamadı.")
    plan, verilmeyen = veri_sec(veri_plani(g), veriler)
    eksik = [f"veri/{b}/{d}" for b, d in plan if not (g / "veri" / b / d).exists()]
    if eksik:
        raise DenetimHatasi(f"Kayıtlı veri kopyası diskte yok: {', '.join(eksik[:5])}. Veri yeniden "
                            "kopyalanmalı (kullanıcıyla konuş).")
    if not plan:
        raise DenetimHatasi("Girişimde kopyalanmış veri yok; denetçiye verilecek veri bulunamadı.")
    kimlik = _sonraki_kimlik(dosya)
    if (g / "denetim" / kimlik).exists():
        raise DenetimHatasi(f"denetim/{kimlik}/ zaten var; kayıt ile klasör uyuşmuyor. Kullanıcıyla konuş.")
    kok = _kopya_koku(g, kimlik)
    kilit = kilit_durumu(g)
    gorev_sha = hashlib.sha256(gorev.encode()).hexdigest()

    # 1. Önce kayıt: denetim denemesi (commit'lenir), sonra veri.
    did = defter.deneme_ekle(
        g, f"Neon denetimi {kimlik} ({kip}): {gorev_ozeti(gorev, 120)}",
        {"denetci": "Gemini Neon (agy)", "model": model, "kip": kip, "denetim_kimligi": kimlik,
         "gorev_sha256": gorev_sha, "kayit": KAYIT_ADI}, amac="denetim")["id"]
    istek, sonuc_yazildi = None, False
    try:
        if kok.exists():
            shutil.rmtree(kok)  # aracın kendi önceki yarım kopyası
        girdi, calisma = kok / "girdi", kok / "calisma"
        girdi.mkdir(parents=True)
        calisma.mkdir()
        verilen = _veri_kopyala(g, did, girdi, plan)
        verilen += _belgeler(g, kip, gorev, on_kayit, girdi, verilen, kilit, verilmeyen)
        ayar = izin_ayari(girdi, calisma)
        paket = konsey.kafes_paketleri(paketler)
        istek = konsey._ekle(dosya, {
            "tur": "istek", "kimlik": kimlik, "deneme": did, "kip": kip, "gorev": gorev,
            "gorev_sha256": gorev_sha, "neon_model": model, "agy_surum": konsey.agy_surumu(), "onay": onay,
            "izin": ayar, "agy_kipi": AGY_KIPI, "kafes": {"girdi_salt_okunur": str(girdi), "calisma": str(calisma),
                                    "paketler_salt_okunur": [str(p) for p in paket]},
            "verilenler": verilen, "verilmeyen": verilmeyen, "kilit": kilit})
        konsey._commit(g, [dosya, g / ".erisim.jsonl", g / "KARAR_GUNLUGU.md"], f"{kimlik} istek", onek="denetim")

        # 2. Neon, kafeste
        ortak = {"kimlik": kimlik, "deneme": did}
        try:
            s = konsey.agy_cagir(prompt(kip, gorev, girdi, calisma), ayar, model,
                                 calisma=calisma, kafes=True, salt_okunur=[girdi, *paket], mod=AGY_KIPI,
                                 zaman_asimi=ZAMAN_ASIMI)
        except konsey.KonseyHatasi as e:
            _hata_kaydet(g, istek, str(e), calisma, getattr(e, "yarim", None), getattr(e, "sure", None))
            raise
        alanlar = konsey._sonuc_alanlari(s)
        alanlar["komutlar"] = komutlar(s["json"])
        alanlar["araclar"] = s["json"].get("araclar") or []
        alanlar["agy_argv"] = s.get("komut")
        alanlar["hukum"] = _hukum_oku(calisma)
        ciktilar = _ciktilari_al(calisma, g / "denetim" / kimlik)
        k = konsey._ekle(dosya, {"tur": "sonuc", **ortak, **alanlar, "ciktilar": ciktilar})
        sonuc_yazildi = True
        konsey._bolume_ekle(g / "KARAR_GUNLUGU.md", _md(istek, k), BASLIK)
        konsey._commit(g, [dosya, g / "KARAR_GUNLUGU.md", *_cikti_yollari(g, kimlik, ciktilar)],
                       f"{kimlik} sonuç", onek="denetim")
        _kapat(g, did, {"denetim": kimlik, "durum": k["durum"], "kayit_no": k["no"]},
               f"Neon'un cevabı ve dosyaları {KAYIT_ADI} ve denetim/{kimlik}/'de; hüküm günlüğe yazılır.")
        return {"kimlik": kimlik, "deneme": did, "dosya": dosya, "durum": k["durum"],
                "uyarilar": konsey.uyarilar(k), "cevap": k.get("cevap", ""), "usage": k.get("usage"),
                "komutlar": k["komutlar"], "reddedilen": k.get("reddedilen"), "web": k.get("web") or [],
                "hukum": k.get("hukum"),
                "ciktilar": ciktilar, "verilenler": verilen, "verilmeyen": verilmeyen, "kilit": kilit,
                "agy": istek["agy_surum"],
                "model": model, "sure": k.get("sure")}
    except konsey.KonseyHatasi:
        raise
    except Exception as e:
        if istek is None:  # Neon'a gitmeden durdu: deneme kapatılır, kopya silinir
            _kapat(g, did, {"denetim": kimlik, "durum": "iptal", "hata": str(e)[:500]},
                   "Neon çağrılmadan durdu (kopya ya da kayıt hatası).")
        elif not sonuc_yazildi:
            _hata_kaydet(g, istek, f"{type(e).__name__}: {e}", calisma)
        raise
    finally:
        shutil.rmtree(kok, ignore_errors=True)


def _hukum_oku(calisma: Path) -> str | None:
    p = calisma / HUKUM_DOSYASI
    try:
        m = p.read_text(errors="replace").strip() if p.is_file() and not p.is_symlink() else ""
    except OSError:  # pragma: no cover
        m = ""
    return m or None


def _hata_kaydet(g: Path, istek: dict, hata: str, calisma: Path, yarim: dict | None = None,
                 sure: float | None = None) -> None:
    """İstekten sonra başarısız çağrı: sonuç satırı (hata), görünüm, commit ve deneme kapanışı.
    Zaman aşımında akışın o ana kadarki kısmı (komutlar, okunan yollar) ve hüküm dosyası korunur."""
    kimlik, dosya = istek["kimlik"], kayit_dosyasi(g)
    try:
        ciktilar = _ciktilari_al(calisma, g / "denetim" / kimlik) if calisma.exists() else []
    except Exception:  # pragma: no cover
        ciktilar = []
    ek = {"hukum": _hukum_oku(calisma) if calisma.exists() else None}
    if yarim:
        ek.update({"status": yarim.get("status"), "agy_model": yarim.get("model"),
                   "komutlar": komutlar(yarim), "araclar": yarim.get("araclar") or [],
                   "okunanlar": konsey.okunanlar(yarim), "reddedilen": konsey.reddedilenler(yarim),
                   "web": konsey.web_adimlari(yarim)})
    if sure is not None:
        ek["sure"] = round(sure, 1)
    k = konsey._ekle(dosya, {"tur": "sonuc", "kimlik": kimlik, "deneme": istek["deneme"], "durum": "hata",
                             "hata": hata, **ek, "ciktilar": ciktilar})
    konsey._bolume_ekle(g / "KARAR_GUNLUGU.md", _md(istek, k), BASLIK)
    konsey._commit(g, [dosya, g / "KARAR_GUNLUGU.md", *_cikti_yollari(g, kimlik, ciktilar)],
                   f"{kimlik} hata", onek="denetim")
    _kapat(g, istek["deneme"], {"denetim": kimlik, "durum": "hata", "kayit_no": k["no"]},
           f"Neon çağrısı başarısız; ayrıntı {KAYIT_ADI}.")


def _cikti_yollari(g: Path, kimlik: str, ciktilar: list[dict]) -> list[Path]:
    """Commit'lenecek Neon dosyaları; .gitignore'a takılanlar (ör. bir veri/ alt klasörü)
    dışarıda kalır: diskte durur, hash'i kayıtta, dogrula denetler."""
    yollar = [g / "denetim" / kimlik / c["yol"] for c in ciktilar if not c.get("atlandi")]
    if not yollar or not defter._depoda_mi(g):
        return yollar
    goreli = [str(p.resolve().relative_to(konsey.KOK.resolve())) for p in yollar]
    yok = set(defter._git("check-ignore", "--", *goreli).stdout.splitlines())
    return [p for p, x in zip(yollar, goreli) if x not in yok]
