"""Komut satırı: python3 -m cekirdek <komut> ...

Makinede `python` komutu yok; `python3` kullanılır. Girişimin `kod/` klasöründen çalışan
kod `cekirdek`'i bulmak için `PYTHONPATH=~/Desktop/Trade` ile çalıştırılır.

Yollar:
- girişim: 'Evren/NN_Ad' (Girisimler/ altına göre), 'Girisimler/Evren/NN_Ad' ya da tam yol.
- veri-kopyala kaynağı: depo köküne göre ("Data's/..."),
  kaynak köküne göre ("1_Endeks/..."), çalışma klasörüne göre ya da tam yol.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import defter, denetci, kaynak, konsey, veri

ORNEKLER = """örnekler:
  python3 -m cekirdek girisim-ac Endeks Rebalans --tur teori
  python3 -m cekirdek holdout-tanimla Endeks/01_Rebalans --baslangic 2024-01-01 --bitis 2026-01-01
  python3 -m cekirdek donem-kullanimi Endeks/01_Rebalans
  python3 -m cekirdek veri-kopyala Endeks/01_Rebalans "Data's/1_Endeks/ES/es_1m.dbn.zst" es_1m
  python3 -m cekirdek deneme-ekle Endeks/01_Rebalans --aciklama "ana test" --amac test
  python3 -m cekirdek defter Girisimler/Endeks/01_Rebalans
  python3 -m cekirdek konsey-tur1 ~/.local/share/trade_konsey/sorular/soru.md \\
      ~/.local/share/trade_konsey/muhur/claude.md --claude-model claude-opus-5-5 \\
      --girisim Endeks/01_Rebalans --an 3
  python3 -m cekirdek konsey-tur2 ~/.local/share/trade_konsey/sorular/soru.md \\
      ~/.local/share/trade_konsey/muhur/claude.md \\
      --claude-denetim ~/.local/share/trade_konsey/muhur/claude_denetim.md --girisim Endeks/01_Rebalans
  python3 -m cekirdek konsey-izin
  python3 -m cekirdek denetim-neon gorev.md --girisim Endeks/01_Rebalans --kip yeniden-hesap
  python3 -m cekirdek denetim-dogrula Endeks/01_Rebalans
  python3 -m cekirdek kaynak-neon ~/.local/share/trade_konsey/sorular/tarama.md \\
      --claude-liste ~/.local/share/trade_konsey/muhur/tarama_claude.json --claude-model claude-opus-5-5
  python3 -m cekirdek kaynak-dogrula
"""


def _liste(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m cekirdek", epilog=ORNEKLER,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)

    a = alt.add_parser("girisim-ac", help="Yeni girişim klasörü aç")
    a.add_argument("evren"); a.add_argument("ad")
    a.add_argument("--tur", required=True, choices=["teori", "madencilik"],
                   help="yelpazede hangi uca yakın; eşik arama genişliğine göre konur")

    a = alt.add_parser("holdout-tanimla", help="Holdout sınırını yaz (UTC)")
    a.add_argument("girisim"); a.add_argument("--baslangic", required=True)
    a.add_argument("--bitis"); a.add_argument("--sonradan-gerekce")
    a.add_argument("--ortusme-gerekcesi",
                   help="dönem evrende başka girişime dokunduysa: mekanizma neden farklı (sonuca bakmadan)")

    a = alt.add_parser("donem-kullanimi",
                       help="Döneme evrende dokunan girişimler ve u (varsayılan: girişimin holdout'u)")
    a.add_argument("girisim"); a.add_argument("--baslangic"); a.add_argument("--bitis")

    a = alt.add_parser("ileri-test-tanimla", help="Holdout'tan sonraki ileri test dönemini yaz (UTC)")
    a.add_argument("girisim"); a.add_argument("--baslangic", required=True)
    a.add_argument("--bitis"); a.add_argument("--sonradan-gerekce")

    a = alt.add_parser("dilim-tanimla", help="Örneklem içinde kilitli dilim (ör. doğrulama)")
    a.add_argument("girisim"); a.add_argument("ad")
    a.add_argument("--baslangic", required=True); a.add_argument("--bitis", required=True)
    a.add_argument("--sonradan-gerekce")

    a = alt.add_parser("dilim-ac", help="Kilitli dilimi adı verilen denemeler için aç")
    a.add_argument("girisim"); a.add_argument("ad")
    a.add_argument("--gerekce", required=True)
    a.add_argument("--denemeler", required=True, help="virgülle (ör. D005,D006)")

    a = alt.add_parser("veri-kopyala", help="Ham veriden (Data's/) holdout'u kesilmiş kopya")
    a.add_argument("girisim")
    a.add_argument("kaynak", help="dosya, tek türlü Binance klasörü (ör. .../binance_um/klines_1d) ya da "
                                  "günlük parquet zip'lerinin klasörü (ör. .../NQ/tbbo_2018_2026_zip)")
    a.add_argument("hedef_ad")
    a.add_argument("--zaman-sutunu"); a.add_argument("--sembol-filtre"); a.add_argument("--bas")
    a.add_argument("--naive-utc", action="store_true", help="dilimsiz zaman damgası UTC'dir (doğrulandıysa)")
    a.add_argument("--pencere", action="append", metavar="SS:DD-SS:DD",
                   help="günün yalnızca bu yerel saatleri, bitiş hariç (tekrarlanabilir; --bolge ile)")
    a.add_argument("--bolge", help="pencerenin saat dilimi (ör. New_York)")
    a.add_argument("--yalniz-holdout", "--yalniz-kilitli", dest="yalniz_holdout", action="store_true",
                   help="kaynak tamamen holdout ya da ileri test döneminde: satır kopyalanmadan "
                        "kaydedilir, dönem açılınca dilimlenir")

    a = alt.add_parser("deneme-ekle", help="Denemeyi çalıştırmadan ÖNCE deftere yaz")
    a.add_argument("girisim"); a.add_argument("--aciklama", required=True)
    a.add_argument("--parametreler", default="{}", help="JSON")
    a.add_argument("--amac", default="test", choices=list(defter.AMACLAR),
                   help="; ".join(f"{k}: {v}" for k, v in defter.AMACLAR.items()))
    a.add_argument("--duzeltir", help="amac duzeltme ise düzeltilen denemenin kimliği")
    a.add_argument("--karar", help="amac duzeltme ise 'hata' kararını veren denetim denemesinin kimliği")

    a = alt.add_parser("sonuc-ekle", help="Denemenin sonucunu ve getiri serisini yaz")
    a.add_argument("girisim"); a.add_argument("deneme_id")
    a.add_argument("--ozet", default="{}", help="JSON"); a.add_argument("--seri")
    a.add_argument("--not", dest="not_", default="")

    a = alt.add_parser("holdout-ac", help="Holdout'u aç (kullanıcı onayı gerekir)")
    a.add_argument("girisim"); a.add_argument("--gerekce", required=True)
    a.add_argument("--denemeler", required=True,
                   help="Holdout'u okuyacak deneme kimlikleri, virgülle (ör. D007)")
    a.add_argument("--ortusme-gerekcesi")

    a = alt.add_parser("ileri-test-ac", help="İleri test dönemini aç (kullanıcı onayı gerekir)")
    a.add_argument("girisim"); a.add_argument("--gerekce", required=True)
    a.add_argument("--denemeler", required=True,
                   help="İleri test dönemini okuyacak deneme kimlikleri, virgülle")

    a = alt.add_parser("defter", help="Defteri, deneme sayısını ve GO durumunu göster, zinciri doğrula")
    a.add_argument("girisim")

    a = alt.add_parser("konsey-tur1", help="Neon'un bağımsız görüşü (Claude'un görüşünü görmeden)")
    a.add_argument("soru", help="soru dosyası (Markdown); Tur 2'de aynı dosya verilir")
    a.add_argument("claude_gorusu", help="Claude'un Tur 1'den ÖNCE yazdığı görüş; Trade dışında, mühürlenir")
    a.add_argument("--claude-model", required=True, help="Claude'un model adı ve sürümü (ör. claude-opus-5-5)")
    a.add_argument("--girisim", help="girişim düzeyindeki soru; kayıt girişim klasörüne")
    a.add_argument("--evren", help="evren düzeyindeki soru (hipotez, arama alanı, yeni girişim); kayıt "
                   "Girisimler/<Evren>/'e. İkisi de yoksa depo kökü (yönetim ve metodoloji)")
    a.add_argument("--an", type=int, choices=sorted(konsey.AN_ADLARI), help="Metodoloji §5'teki karar anı")
    a.add_argument("--model", default=konsey.NEON_MODEL)
    a.add_argument("--gizli", action="append", default=[], help="ek gizli klasör (tekrarlanabilir)")

    a = alt.add_parser("konsey-tur2", help="Karşılıklı hata denetimi (Tur 1'den sonra; görüşler birleşmez)")
    a.add_argument("soru")
    a.add_argument("claude_gorusu", help="Tur 1'de mühürlenen dosyanın kendisi (değiştirilmemiş)")
    a.add_argument("--claude-denetim", required=True,
                   help="Claude'un Neon'un Tur 1'i üzerine yazdığı hata denetimi; Trade dışında, kalıcı")
    a.add_argument("--girisim"); a.add_argument("--evren"); a.add_argument("--model", default=konsey.NEON_MODEL)
    a.add_argument("--gizli", action="append", default=[])

    a = alt.add_parser("konsey-izin", help="Neon'a verilecek izin ayarını göster (çağrı yapmaz)")
    a.add_argument("--gizli", action="append", default=[])

    a = alt.add_parser("konsey-dogrula", help="KONSEY.jsonl zincirini ve git geçmişini denetle")
    a.add_argument("--girisim"); a.add_argument("--evren")

    a = alt.add_parser("konsey-tasi", help="Eski biçim (yalnızca Markdown) konsey kayıtlarını bir kez taşı")
    a.add_argument("--girisim"); a.add_argument("--aciklama", required=True)

    a = alt.add_parser("denetim-neon", help="Neon denetçi: izinli veri kopyasında komutla yeniden hesap "
                                            "ya da kod denetimi (kullanıcı onayı gerekir)")
    a.add_argument("gorev", help="görev metni (Markdown)")
    a.add_argument("--girisim", required=True)
    a.add_argument("--kip", required=True, choices=list(denetci.KIPLER),
                   help="; ".join(f"{k}: {v}" for k, v in denetci.KIPLER.items()))
    a.add_argument("--veri", action="append", metavar="DOSYA",
                   help="yalnızca bu veri dosyası verilir (ör. es_1m.parquet; tekrarlanabilir). Verilmezse "
                        "hepsi. Seçilmeyenler denetçiye adıyla bildirilir ve kayda girer")
    a.add_argument("--model", default=konsey.NEON_MODEL)

    a = alt.add_parser("denetim-dogrula", help="DENETIM.jsonl zincirini, git geçmişini ve Neon dosyalarını denetle")
    a.add_argument("girisim")

    a = alt.add_parser("kaynak-neon", help="Kaynak taraması: Neon kafeste literatür tarar, araç iki listeyi "
                                           "doğrular ve birleştirir (kullanıcı onayı gerekir)")
    a.add_argument("soru", help="tarama sorusu (Markdown): konu, tohum makaleler, kapsam")
    a.add_argument("--claude-liste", required=True,
                   help="Claude'un kendi taramasının listesi (JSON; biçim: cekirdek/kaynak.py LISTE_BICIMI)")
    a.add_argument("--claude-model", required=True, help="Claude'un model adı ve sürümü")
    a.add_argument("--model", default=konsey.NEON_MODEL)

    alt.add_parser("kaynak-dogrula", help="Kaynaklar/TARAMA.jsonl zincirini ve git geçmişini denetle")

    ns = ap.parse_args(argv)
    try:
        if ns.komut == "girisim-ac":
            print(defter.girisim_ac(ns.evren, ns.ad, ns.tur))
        elif ns.komut == "holdout-tanimla":
            g = defter.girisim_yolu(ns.girisim)
            print(defter.holdout_tanimla(g, ns.baslangic, ns.bitis, ns.sonradan_gerekce, ns.ortusme_gerekcesi))
        elif ns.komut == "donem-kullanimi":
            g = defter.girisim_yolu(ns.girisim)
            ho = defter.ayar_oku(g).get("holdout") or {}
            bas = defter._utc_iso(ns.baslangic) if ns.baslangic else ho.get("baslangic")
            bit = defter._utc_iso(ns.bitis) if ns.bitis else (None if ns.baslangic else ho.get("bitis"))
            if bas is None:
                raise defter.DefterHatasi("Holdout tanımlı değil; --baslangic ver.")
            dok = defter.donem_kullanimi(g, bas, bit)
            print(f"Dönem {bas} → {bit or 'açık uçlu'}")
            for d in dok:
                print(f"  {d['girisim']}: {', '.join(d['nasil'])}")
            u = 1 + len(dok)
            print(f"u = {u}" + ("" if u == 1 else f" → GO şartlı (Metodoloji §2)"))
        elif ns.komut == "veri-kopyala":
            print(json.dumps(veri.kopyala(ns.girisim, ns.kaynak, ns.hedef_ad, ns.zaman_sutunu,
                                          ns.sembol_filtre, ns.bas, ns.naive_utc,
                                          ns.yalniz_holdout, ns.pencere, ns.bolge),
                             ensure_ascii=False, indent=2))
        elif ns.komut == "deneme-ekle":
            g = defter.girisim_yolu(ns.girisim)
            k = defter.deneme_ekle(g, ns.aciklama, json.loads(ns.parametreler), ns.amac,
                                   ns.duzeltir, ns.karar)
            print(k["id"])
        elif ns.komut == "sonuc-ekle":
            g = defter.girisim_yolu(ns.girisim)
            defter.sonuc_ekle(g, ns.deneme_id, json.loads(ns.ozet), ns.seri, ns.not_)
            print("yazıldı")
        elif ns.komut == "holdout-ac":
            n = veri.holdout_ac(ns.girisim, ns.gerekce, _liste(ns.denemeler), ns.ortusme_gerekcesi)
            print(f"Holdout bakışı #{n} kaydedildi.")
            durum = defter.go_durumu(defter.girisim_yolu(ns.girisim))
            if durum.get("sartli"):
                print(f"u = {durum['u']}: bu holdout'tan çıkan GO "
                      "şartlıdır (büyütme yalnızca açılıştan sonraki veriye bakar).")
        elif ns.komut == "ileri-test-tanimla":
            g = defter.girisim_yolu(ns.girisim)
            print(defter.ileri_tanimla(g, ns.baslangic, ns.bitis, ns.sonradan_gerekce))
        elif ns.komut == "ileri-test-ac":
            n = veri.ileri_test_ac(ns.girisim, ns.gerekce, _liste(ns.denemeler))
            print(f"İleri test bakışı #{n} kaydedildi.")
        elif ns.komut == "dilim-tanimla":
            g = defter.girisim_yolu(ns.girisim)
            print(defter.dilim_tanimla(g, ns.ad, ns.baslangic, ns.bitis, ns.sonradan_gerekce))
        elif ns.komut == "dilim-ac":
            g = defter.girisim_yolu(ns.girisim)
            n = defter.dilim_ac(g, ns.ad, ns.gerekce, _liste(ns.denemeler))
            print(f"Dilim '{ns.ad}' bakışı #{n} kaydedildi.")
        elif ns.komut == "defter":
            g = defter.girisim_yolu(ns.girisim)
            for k in defter._kayitlar(g):
                if k["tur"] == "deneme":
                    ek = f" düzeltir={k['duzeltir']}" if k.get("duzeltir") else ""
                    print(f"{k['id']} [{k['amac']}{ek}] {k['zaman']} git={k['git']} :: {k['aciklama']}")
                else:
                    print(f"   └ sonuç {k['zaman']} :: {json.dumps(k['ozet'], ensure_ascii=False)}")
            print("Sayı:", defter.deneme_sayisi(g))
            print("Durum:", defter.go_durumu(g))
            s = defter.dogrula(g)
            print("Zincir:", "sağlam" if not s else "; ".join(s))
        elif ns.komut == "konsey-izin":
            print(json.dumps(konsey.izin_ayari(ns.gizli), ensure_ascii=False, indent=2))
            for p in konsey.gizli_klasorler(ns.gizli):
                if not p.exists():
                    print(f"UYARI: gizli klasör yok: {p}", file=sys.stderr)
        elif ns.komut == "konsey-tur1":
            # Bash'ten çağrıldıysa kanca soru metnini gösterip kullanıcıya sordu (kanca kural 8)
            r = konsey.tur1(ns.soru, ns.claude_gorusu, ns.claude_model, ns.girisim, ns.an,
                            ns.model, ns.gizli, onay="kanca", evren=ns.evren)
            for u in r["uyarilar"]:
                print(u)
            print(f"{r['kimlik']} Tur 1 kaydedildi: {r['dosya']} (durum: {r['durum']}, {r['zaman']}; "
                  f"bu kayıttaki {r['sorulma']}. Tur 1).")
            print(f"Claude'un görüşü mühürlendi: sha256:{r['muhur']}. Tur 2'ye kadar dosyayı değiştirme.")
            print(f"Neon {r['model']} · agy {r['agy']} · token {json.dumps(r['usage'], ensure_ascii=False)}")
            if r["reddedilen"]:
                print("Reddedilen eylemler:", json.dumps(r["reddedilen"], ensure_ascii=False))
            if r["web"]:
                print("Web:", "; ".join(r["web"]))
            if r["durum"] == "tamam":
                print("\n--- Neon, Tur 1 ---\n" + r["neon1"])
            else:
                print("Tur 1 görüş sayılmaz; sorunu giderip konsey-tur1'i yeniden çalıştır.")
        elif ns.komut == "konsey-tur2":
            r = konsey.tur2(ns.soru, ns.claude_gorusu, ns.girisim, ns.model, ns.gizli,
                            claude_denetim=ns.claude_denetim, evren=ns.evren)
            for u in r["uyarilar"]:
                print(u)
            print(f"{r['kimlik']} Tur 2 kaydedildi: {r['dosya']} (durum: {r['durum']}).")
            print(f"Neon {r['model']} · agy {r['agy']} · token {json.dumps(r['usage'], ensure_ascii=False)}")
            if r["reddedilen"]:
                print("Reddedilen eylemler:", json.dumps(r["reddedilen"], ensure_ascii=False))
            if r["web"]:
                print("Web:", "; ".join(r["web"]))
            print("\n--- Neon, Tur 1 ---\n" + r["neon1"] + "\n\n--- Neon, Tur 2 (hata denetimi) ---\n" + r["neon2"])
            print("\nGörüşler birleştirilmez: iki Tur 1 önerisini yan yana, hataları ve ayrılıkları "
                  "kullanıcıya getir. Hatalar düzeltilir; tercih kullanıcınındır.")
        elif ns.komut == "konsey-dogrula":
            s = konsey.dogrula(ns.girisim, ns.evren)
            print("Konsey kaydı:", "sağlam" if not s else "; ".join(s))
            return 0 if not s else 1
        elif ns.komut == "konsey-tasi":
            for k in konsey.md_tasi(ns.girisim, ns.aciklama):
                print(f"taşındı: no {k['no']} {k['kimlik']} {k['tur']}")
        elif ns.komut == "denetim-neon":
            # Bash'ten çağrıldıysa kanca görev özetini gösterip kullanıcıya sordu (kanca kural 9)
            r = denetci.neon_denetimi(ns.gorev, ns.girisim, ns.kip, ns.model, onay="kanca", veriler=ns.veri)
            for u in r["uyarilar"]:
                print(u)
            print(f"{r['kimlik']} ({ns.kip}) kaydedildi: {r['dosya']} · deneme {r['deneme']} (denetim) · "
                  f"durum {r['durum']} · {r['sure'] or 0:.0f} sn")
            print(f"Neon {r['model']} · agy {r['agy']} · token {json.dumps(r['usage'], ensure_ascii=False)}")
            print("Verilen:", ", ".join(v["yol"] for v in r["verilenler"]))
            if r["verilmeyen"]:
                print("Seçilmeyen veri dosyaları:", ", ".join(r["verilmeyen"]))
            kilitli = [x["ad"] for x in r["kilit"] if not x["kopyada"]]
            print("Kilitli, verilmeyen:", ", ".join(kilitli) or "yok")
            print(f"Komutlar ({len(r['komutlar'])}):", "; ".join(str(c.get("komut"))[:120] for c in r["komutlar"]))
            print("Neon'un dosyaları:", ", ".join(c["yol"] for c in r["ciktilar"]) or "yok")
            if r["reddedilen"]:
                print("Reddedilen eylemler:", json.dumps(r["reddedilen"], ensure_ascii=False))
            if r["web"]:
                print("Web:", "; ".join(r["web"]))
            print("\n--- Neon (denetçi) ---\n" + r["cevap"])
            print("\nHüküm yürütücü ve kullanıcınındır; günlüğe yaz.")
        elif ns.komut == "kaynak-neon":
            # Bash'ten çağrıldıysa kanca sorunun ilk satırını gösterip kullanıcıya sordu (kanca kural 10)
            r = kaynak.neon_taramasi(ns.soru, ns.claude_liste, ns.claude_model, ns.model, onay="kanca")
            b = r["birlesim"]
            for u in r["uyarilar"]:
                print(u)
            if r["liste_hatasi"]:
                print("UYARI: Neon'un listesi okunamadı:", r["liste_hatasi"])
            print(f"{r['kimlik']} kaydedildi: {r['dosya']} · görünüm {r['gunluk']} · durum {r['durum']} · "
                  f"Tur A {r['sure'] or 0:.0f} sn · komut {r['komut_sayisi']}")
            print("Doğrulama:", json.dumps(b["sayim"], ensure_ascii=False))
            print(f"Aday: Claude {b['claude_aday']} · Neon {b['neon_aday']} · ortak {b['ortak_aday']} · "
                  f"birleşik {b['birlesik_aday']} · Chapman {b['tahmin']} · OpenAlex dışı {len(b['openalex_disi'])}")
            if r["tur_b"]:
                print(f"Tur B (yalnızca Claude'un bulduğu {len(r['tur_b'].get('verilen') or [])} kaynak): "
                      f"durum {r['tur_b'].get('durum')}")
            print("Kısa liste kullanıcıyla seçilir.")
        elif ns.komut == "kaynak-dogrula":
            s = kaynak.dogrula()
            print("Tarama kaydı:", "sağlam" if not s else "; ".join(s))
            return 0 if not s else 1
        elif ns.komut == "denetim-dogrula":
            s = denetci.dogrula(ns.girisim)
            print("Denetim kaydı:", "sağlam" if not s else "; ".join(s))
            return 0 if not s else 1
    except defter.DefterHatasi as e:
        print(f"HATA: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
