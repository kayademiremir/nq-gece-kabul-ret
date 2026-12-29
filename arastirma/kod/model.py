"""Son model (ön kayıt eki 6). Bütün ayarlar 2019-2025'te seçilir; 2010-2018 ve 2026 yalnızca sınavdır.

Gece: |gece| / önceki 20 gecenin ortancası > GECE. Ana işlem: 30 dakikanın çoğu ve 10:00 fiyatı dışarıda, uzaklık >= 0,70;
çıkış geçilen sınırda tutunma. 5/3 işlemi: 30 dakikanın çoğu dışarıda, ana işlem değil, ilk 5 dakika aynı yönde sinyal ve
kendi uzaklığı >= 0,58; çıkış gecenin öbür ucunda tutunma. Tutunma: son 10 kapanışın en az 5'i ve son kapanış ötede,
ilk bakış 10 kapanış dolunca. Giriş 10:01, en geç çıkış 15:30.

model.py bes <deneme>              5/3 2019-2025'te eklenir mi?
model.py onay <deneme>             2019-2025: sınav raporunun provası ve 5/3 onaylı işlemlerin karşılaştırması
model.py sinav <test> <mek> <parquet>          2010-2018, ikinci bakış (ön kayıt eki 7)
model.py prova26 <deneme>          2026 kodu 2025'te; kotasyonsuz son dönem ne kadar fark ettirir?
model.py prova26|sinav26 <deneme> kalite       veri denetimi ve durma ölçütleri; getiriye bakmaz
model.py sinav26 <test> <mek> <parquet>        2026 sınavı (holdout; yalnızca onayla açılır)
model.py gelistirme <deneme> <0|1> <parquet>   son modelin 2019-2025 serisi (1: 5/3 dahil)
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import zaman
import ana_test as A
import gunler as G
import oos1 as O
import stop_platosu as S
import versiyon2 as V

GECE, UZAK5 = 0.60, 0.58


def islemler(b, tam, f, gece: float = GECE) -> pd.DataFrame:
    """Bütün işlemler (ana ve 5/3): net, ölçekli net, işlem içi en kötü; stopsuz hâli yanında."""
    d = tam[tam["esik"].notna()]; f = f.loc[d.index]
    y5, _ = V.pencere_tablosu(b, tam, 5)
    cog = pd.Series(np.select([d["ust_dk"] >= G.TUTUNMA_DK, d["alt_dk"] >= G.TUTUNMA_DK], [1, -1], 0), index=d.index)
    ok = (d["oran"] > gece) & (cog != 0) & f["sigma"].notna() & f["giris"].notna()
    ana = ok & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR)
    onay = (y5["yon"].reindex(d.index) == cog) & (V.uzaklik(y5).reindex(d.index) >= UZAK5)      # 5/3 sinyali
    bes = ok & ~ana & onay
    m = ana | bes
    yon = d["yon"].where(ana, cog)                      # ana işlemde kuralın kendi yönü (15 üstte + 15 altta kalan gün, K004)
    d, f, cog, bes = d[m].assign(yon=yon[m]), f[m], cog[m], bes[m]
    gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
    fi, ic = [], []
    for g, r in d.iterrows():
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        o, h, l, c, son = S.izgara(gr[r["kontrat"]], t0, t2)
        gi, y = f.at[g, "giris"], int(r["yon"])
        sev = r["tepe"] if (y == 1) != bool(bes[g]) else r["dip"]          # ana: geçilen sınır, 5/3: öbür uç
        a, i = S.cikis_tutunma(c, son, gi, y, np.log(gi / sev) * y, 10, tam=True)
        kt = np.fmin.accumulate(np.nan_to_num(np.log((l if y == 1 else h) / gi) * y))
        fi.append(a); ic.append((kt[-1], kt[-1] if np.isnan(a) else kt[i]))
    br, ma, er = S.getiri(pd.DataFrame({"model": fi}, index=d.index), d, f)
    net = br - ma
    ic = pd.DataFrame(ic, index=d.index, columns=[S.YOK, "model"]) - ma[[S.YOK, "model"]]
    return pd.DataFrame({"yon": d["yon"], "oran": d["oran"], "onay": onay[m], "tip": d["tip"], "bes": bes, "iceride": tam.loc[d.index, "yon"] == 0, "net": net["model"], "olcekli": net["model"] / f["sigma"],
                         "ic": np.minimum(ic["model"], net["model"]), "erken": er["model"], "net_stopsuz": net[S.YOK],
                         "olcekli_stopsuz": net[S.YOK] / f["sigma"], "ic_stopsuz": np.minimum(ic[S.YOK], net[S.YOK]), "sigma": f["sigma"]})


def ozet(ad: str, t: pd.DataFrame, yil: float) -> dict:
    k = A.karar(t["olcekli"], yil)
    dd = O.tipik_dusus(t[["net"]], t[["ic"]].rename(columns={"ic": "net"}))["net"]
    return {"": ad, "işlem": len(t), "yılda": len(t) / yil, "net bp": t["net"].mean() * 1e4, "medyan bp": t["net"].median() * 1e4, "Sharpe": k["sharpe_etkin"], "z": k["z"],
            "stopsuz Sharpe": A.karar(t["olcekli_stopsuz"], yil)["sharpe_etkin"], "tipik düşüş %": dd * 100, "en kötü gün %": t["ic"].min() * 100,
            "0,5 kayması": A.ek_kayma(t, yil, .5), "en iyi 5 çıkınca": t["net"].sort_values().iloc[:-5].mean() * 1e4}


def grup(ad: str, t: pd.DataFrame) -> str:
    h = lambda s: f"{s.mean():+.3f} ± {s.std(ddof=1) / np.sqrt(len(s)):.3f}"
    return f"{ad}: {len(t)} işlem, model {t['net'].mean() * 1e4:+.1f} bp ({h(t['olcekli'])} sigma), stopsuz {t['net_stopsuz'].mean() * 1e4:+.1f} bp, erken çıkan {int(t['erken'].sum())}"


def yukle26(kim, prova: bool):
    """2026 sınavı: ısınma için önceki 5 ay, sonra holdout. prova: aynı kod 2025'i holdout sayar."""
    s = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
    c, q = ["raw_symbol", "instrument_id", "expiration", "instrument_class"], ["bid_px_00", "ask_px_00", "instrument_id"]
    from cekirdek import veri
    al = lambda ad, sut, bol: veri.yukle(A.GIR, kim, ad, bolum=bol, columns=sut)
    ham, tan, kot = al("nq_1m_2020_2025.ohlcv-1m", s, "is"), al("nq_tanim_2020.definition", c, "is"), al("nq_tbbo_2018_2026", q, "is")
    if not prova:
        ek = [v["hedef_ad"] for v in __import__("json").load(open(f"{sys.path[0]}/../girisim.json"))["veri"] if v["hedef_ad"].startswith("nq_1m_2026")]
        ham = pd.concat([ham] + [al(f"{x}.ohlcv-1m", s, "holdout") for x in ek])
        # Tanım dosyası 2025-12-31'de bitiyor; 2026'da işlem gören düz vadelerden yalnızca NQU7 eksik (8 bar, hiç aktif olmaz).
        # CME Kural 359: üçüncü cuma, 09:30 NY.
        u7 = pd.DataFrame([("NQU7", 0, pd.Timestamp("2027-09-17 09:30", tz=G.NY).tz_convert("UTC"), "F")], columns=c)
        tan, kot = pd.concat([tan, u7]), pd.concat([kot, al("nq_tbbo_2018_2026", q, "holdout")])
    y = 2025 if prova else 2026
    bas = pd.Timestamp(f"{y - 1}-08-01", tz="UTC")
    ham, kot = ham[ham.index >= bas], kot[kot.index >= bas]
    return ham, tan, kot, y


# 2010-2018'in kayıtlı grupları (D038): işlem sayısı, ölçekli net ortalama, dönemin yılı
ONCE = {"sakin": (100, -0.089), "momentum": (371, 0.054), "yil": 2109 / A.GUN_YIL}


def birlesik(t, sak, mom, yil: float) -> None:
    """Seçim dışı dönemler: 2010-2018 (D037) ve 2026. Kilitli veri yeniden okunmaz (ön kayıt eki 9)."""
    e = {k: pd.read_parquet(f"{sys.path[0]}/../seriler/{k}.parquet").assign(sigma=lambda q: q["net"] / q["olcekli"]) for k in ("D037", "D035")}
    ort = lambda n1, m1, x: (n1 * m1 + x.sum()) / (n1 + len(x))
    m, s, q = ort(len(e["D037"]), e["D037"]["olcekli"].mean(), t["olcekli"]), ort(*ONCE["sakin"], sak), ort(*ONCE["momentum"], mom)
    print(f"\n=== 2010-2018 + 2026 (seçim dışı): model {m:+.3f}, atılan en küçük geceler {s:+.3f}, ilk yarım saat yönü {q:+.3f} sigma | "
          f"KONSEY İŞARETİ: {'yandı' if m <= max(s, q) else 'yanmadı'}")
    k0 = t[["net", "olcekli", "sigma"]]
    for ad, x, y in (("2010-2018 + 2026", pd.concat([e["D037"], k0]), ONCE["yil"] + yil), ("2010-2026", pd.concat([e["D037"], e["D035"], k0]), (2109 + 1724) / A.GUN_YIL + yil)):
        k = A.karar(x["olcekli"], y); et = y * len(x) / min(len(x), k["etkin_n"])          # etkin gözleme göre
        print(f"{ad}: {len(x)} işlem, {y:.2f} yıl, net Sharpe {k['sharpe_etkin']:.2f}, z {k['z']:.2f}, net {x['net'].mean() * 1e4:.1f} bp, 0,5 kayması {A.ek_kayma(x, et, .5):.1f} bp, başabaş {A.ek_kayma(x, et, 0.):.1f} bp")


def rapor(b, tam, f, dosya=None, ilk=None, taban: float = O.TABAN) -> None:
    d = tam[tam["esik"].notna()]
    d = d if ilk is None else d[d.index >= ilk]
    yil = len(d) / A.GUN_YIL
    hep = islemler(b, tam, f, -1.0); hep = hep[~hep["bes"] & hep.index.isin(d.index)]                       # aynı kural, bütün geceler
    t = hep[hep["oran"] > GECE]
    assert t[["net", "olcekli"]].notna().all().all()
    if dosya:
        t.set_index(pd.to_datetime([str(g) for g in t.index]).rename("gun"))[["net", "olcekli", "yon"]].to_parquet(dosya)
    k = A.karar(t["olcekli"], yil); s, sinir = k["sharpe_etkin"], 1 - A.Z / np.sqrt(yil)
    print(f"\n=== HÜKÜM (son model): {yil:.2f} yıl, {len(t)} işlem, etkin n {k['etkin_n']}, z {k['z']:.2f}, net Sharpe {s:.3f}, taban {taban}: "
          + ("GEÇTİ" if s >= taban else f"KALDI | {'etki yok' if s < sinir else 'güç yetmedi'} (sınır {sinir:.2f}; %80 güçle dışlanan net Sharpe {taban + .842 / np.sqrt(yil):.2f})"))
    esk = hep[hep["oran"] > 1]
    print(pd.DataFrame([ozet("son model", t, yil), ozet("eski filtre (ortanca)", esk, yil)]).round(2).to_string(index=False))
    x = t.assign(olcekli=(t["olcekli"] * t["sigma"] - t["erken"] * 2 * A.TICK / f["giris"].reindex(t.index)) / t["sigma"])
    print("erken çıkışa 2 tick ek kayma ile Sharpe", round(A.karar(x["olcekli"], yil)["sharpe_etkin"], 2))
    print("\n=== GRUPLAR"); y = t["oran"] <= 1
    for ad, z in (("yeni eklenen geceler (0,60-1)", t[y]), ("ortancanın üstü", t[~y]), ("atılan en küçük geceler, aynı kural", hep[hep["oran"] <= GECE]),
                  ("kabul", t[t["tip"] == "kabul"]), ("ret", t[t["tip"] == "ret"]), ("alış", t[t["yon"] == 1]), ("satış", t[t["yon"] == -1])):
        print(grup(ad, z))
    df = f.loc[d.index]; ilk = np.sign(d["p1000"] - d["p0930"]).astype(int)
    mom = A.getiriler(d, df, ilk.where((d["oran"] > GECE) & (d["ust_dk"] == 0) & (d["alt_dk"] == 0), 0))
    print(f"sınır geçilmedi, ilk yarım saat yönü: {len(mom)} işlem, {mom['net'].mean() * 1e4:+.1f} bp ({mom['olcekli'].mean():+.3f} sigma)")
    sak = hep[hep["oran"] <= GECE]["olcekli"].mean()
    print("konsey işareti (model iki karşılaştırmadan da büyük değil):", bool(max(sak, mom["olcekli"].mean()) >= t["olcekli"].mean()))
    if ilk is not None:
        birlesik(t, hep[hep["oran"] <= GECE]["olcekli"], mom["olcekli"], yil)
    print("\n=== 5/3 ONAYI (izleme, kurala girmez)")
    print(grup("5/3 onaylı", t[t["onay"]])); print(grup("5/3 onaysız", t[~t["onay"]]))
    for ad, c in (("model", "olcekli"), ("stopsuz", "olcekli_stopsuz")):
        a, z = t.loc[t["onay"], c], t.loc[~t["onay"], c]
        print(f"fark ({ad}): {a.mean() - z.mean():+.3f} ± {np.sqrt(a.var() / len(a) + z.var() / len(z)):.3f} sigma")
    print("\n=== YILLAR")
    print(pd.DataFrame([{"yıl": q, "işlem": len(z), "net bp": z["net"].mean() * 1e4, "toplam %": z["net"].sum() * 100} for q, z in t.groupby([g.year for g in t.index])]).round(1).to_string(index=False))


if __name__ == "__main__":
    kip, no = sys.argv[1:3]
    pd.set_option("display.width", 250)
    if kip in ("prova26", "sinav26"):
        import datetime as dt
        ham, tan, kot, y = yukle26(no if kip == "prova26" or sys.argv[-1] == "kalite" else [no, sys.argv[3]], kip == "prova26")
        ilk, son = dt.date(y, 1, 1), min(dt.date(y, 12, 31), ham.index.max().tz_convert(G.NY).date())
        if kip == "prova26" and sys.argv[-1] == "kalite":
            kot = kot[kot.index < pd.Timestamp(f"{y}-09-22", tz="UTC")]
        if sys.argv[-1] == "kalite":
            O.kalite_hesap(ham, tan, kot, f"{y - 1}-08-04", str(son), y - 1, y - 1, olc=ilk); sys.exit()
        al = lambda k: O.girdi(ham, tan, k, f"{y - 1}-08-02", str(son), lambda q: A.UCRET_TICK)
        if kip == "sinav26":
            rapor(*al(kot), dosya=sys.argv[4], ilk=ilk, taban=-0.50); sys.exit()
        e = pd.read_parquet(f"{sys.path[0]}/../seriler/D035.parquet"); e = e[e.index.year == y]
        for ad, k in (("tam kotasyon", kot), ("22 Eylül'den sonra kotasyon yok", kot[kot.index < pd.Timestamp(f"{y}-09-22", tz="UTC")])):
            b, tam, f = al(k); t = islemler(b, tam, f); t = t[~t["bes"] & (t.index >= ilk)]
            n = (tam.index >= ilk).sum() / A.GUN_YIL; g = np.array([q >= dt.date(y, 9, 22) for q in t.index])
            print(f"{ad}: {len(t)} işlem, son dönemde {int(g.sum())}, D035 ile en büyük fark {np.abs(t['net'].to_numpy() - e['net'].to_numpy()).max() * 1e4:.3f} bp, "
                  f"net {t['net'].mean() * 1e4:.2f} bp, Sharpe {A.karar(t['olcekli'], n)['sharpe_etkin']:.3f}")
        rapor(b, tam, f, ilk=ilk, taban=-0.50); sys.exit()
    if kip == "sinav":
        ham, tan, kot = O.yukle([no, sys.argv[3]], "oos1")
        rapor(*O.girdi(ham, tan, kot, O.BAS, O.BIT, lambda y: 1.0, sabit_once=2016), dosya=sys.argv[4])
        sys.exit()
    _, _, tam = A.girdiler(no)
    from cekirdek import veri
    f = veri.turet_oku(A.GIR, no, "islem_girdisi_tam_2019_2025")
    b = V.barlar(no); yil = tam["esik"].notna().sum() / A.GUN_YIL
    if kip == "onay":
        rapor(b, tam, f)
    elif kip == "bes":
        e = islemler(b, tam, f, 1.0); t = islemler(b, tam, f)
        print(pd.DataFrame([ozet("denetim: ortanca, 5/3 yok (186 işlem, 1,15)", e[~e["bes"]], yil), ozet("alt 1/3 atılır, 5/3 yok", t[~t["bes"]], yil),
                            ozet("alt 1/3 atılır, 5/3 var", t, yil)]).round(2).to_string(index=False))
        x = t[t["bes"]]
        print(grup("5/3 hepsi", x)); print(grup("  10:00'da dışarıda", x[~x["iceride"]])); print(grup("  10:00'da içeride", x[x["iceride"]]))
        print("5/3 yıllar (bp, işlem):", {y: (round(z["net"].mean() * 1e4), len(z)) for y, z in x.groupby([g.year for g in x.index])})
        s0, s1 = (A.karar(q["olcekli"], yil)["sharpe_etkin"] for q in (t[~t["bes"]], t))
        print(f"KARAR: Sharpe {s0:.3f} -> {s1:.3f}: 5/3 {'EKLENİR' if s1 > s0 else 'EKLENMEZ'}")
    else:
        t = islemler(b, tam, f)
        t = t if sys.argv[3] == "1" else t[~t["bes"]]
        print(pd.DataFrame([ozet("son model 2019-2025", t, yil)]).round(3).to_string(index=False))
        print(pd.DataFrame([{"yıl": y, "işlem": len(z), "net bp": z["net"].mean() * 1e4, "toplam %": z["net"].sum() * 100} for y, z in t.groupby([g.year for g in t.index])]).round(1).to_string(index=False))
        t.set_index(pd.to_datetime([str(g) for g in t.index]).rename("gun"))[["net", "olcekli", "yon"]].to_parquet(sys.argv[4])
