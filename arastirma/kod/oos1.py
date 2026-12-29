"""2010-06 -> 2018-12 sınavı (ön kayıt eki 4). Dilim yalnızca kullanıcı onayıyla açılır.

oos1.py sema <deneme>                 kilitli dosyalar okunabiliyor mu? Araç kilitli satırları keser, boş tablo döner
oos1.py cikisli <mek>                 çıkışlı kural, iki dönem ayrı ve birlikte (rapor)
oos1.py kuru <deneme>                 2019-2025'te aynı kod: eski sonuçlarla birebir aynı mı?
oos1.py vade <deneme>                 2010-2015 yolu (üretilen vade, sabit maliyet) 2019-2025'te
oos1.py bozuk <deneme>                2019-2025'ten gün, bar ve kotasyon silinir: kod çöküyor mu, öteki günler değişiyor mu?
oos1.py kalite <deneme> [kuru]        2010-2018 (ya da prova için 2019-2025) veri kalitesi ve durma ölçütleri; getiriye bakmaz
oos1.py sinav <test> <mek> <parquet>  hüküm ve raporlar
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import roll, takvim, veri, zaman
import ana_test as A
import gunler as G
import maliyet as M
import stop_dusus as D
import stop_platosu as S
import versiyon2 as V

GIR = A.GIR
BAS, BIT = "2010-06-07", "2018-12-31"
TABAN, SINIR_53 = 0.50, 0.58
DUSUS_PAY, SHARPE_PAY = 0.10, 0.10                      # risk çıkışının şartı (D023 kararı)
CIKIS, IZLE = "sınır: 10 dk", "öbür uç: 10 dk"
AY = {3: "H", 6: "M", 9: "U", 12: "Z"}


def vade_uret(ilk: int, son: int) -> pd.DataFrame:
    """CME Kural 359: işlem, vade ayının üçüncü cuması hisse açılışında (09:30 NY) biter.
    Üçüncü cuma tatilse durur; 2010-2025'te böyle bir vade yok."""
    res = takvim.resmi_takvim_oku("NYSE").set_index("tarih")["durum"]
    s = []
    for y in range(ilk, son + 1):
        for a, k in AY.items():
            g = pd.date_range(f"{y}-{a:02d}-01", periods=21, freq="D")
            g = g[g.dayofweek == 4][2].date()
            if g in res.index and res[g] == "kapali":
                raise ValueError(f"{g} tatil; vadeyi resmî duyurudan al")
            s.append((f"NQ{k}{y % 10}", 0, zaman.yerel_ani_utc([g], "09:30", G.NY)[0], "F"))
    return pd.DataFrame(s, columns=["raw_symbol", "instrument_id", "expiration", "instrument_class"])


def yukle(kim, donem: str):
    s = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
    c = ["raw_symbol", "instrument_id", "expiration", "instrument_class"]
    q = ["bid_px_00", "ask_px_00", "instrument_id"]
    al = lambda ad, sut: pd.concat([veri.yukle(GIR, kim, x, columns=sut) for x in ad])
    if donem == "oos1":
        ham = al(("nq_1m_2010_2015.ohlcv-1m", "nq_1m_2016_2018.ohlcv-1m"), s)
        # Üretilen vadeler önce: aynı vadenin gerçek tanımı varsa o geçerli olur (roll.vadeler son satırı alır)
        tan = pd.concat([vade_uret(2010, 2019), al(("nq_tanim_2016_2019.definition",), c)])
        kot = al(("nq_tbbo_2016.tbbo", "nq_tbbo_2017.tbbo", "nq_tbbo_2018_2026"), q)
        return ham, tan, kot[kot.index < pd.Timestamp("2019-01-01", tz="UTC")]
    ham = al(("nq_1m_2019.ohlcv-1m", "nq_1m_2020_2025.ohlcv-1m"), s)
    return ham, al(("nq_tanim_2016_2019.definition", "nq_tanim_2020.definition"), c), al(("nq_tbbo_2018_2026",), q)


def girdi(ham, tan, kot, bas: str, bit: str, ucret, sabit_once=None):
    """Gün tablosu ve işlem girdisi; maliyet.main ile aynı hesap. ucret(yıl) -> tick.
    sabit_once: bu yıldan önce kotasyon yok, spread 2 tick sayılır (ölçülmedi, varsayım)."""
    b, vt = G.duz_barlar(ham, tan)
    d = G.tablo(b, G.aktif_kontrat(b, vt), G.gun_durumu(bas, bit))
    d["tipik"] = G.onceki_gunler(np.log(d["p1000"] / d["p0930"]).abs(), "median")
    f = M.giris_cikis(b, d)
    r = np.log(f["cikis"] / f["giris"])
    f["sigma"] = np.sqrt(G.onceki_gunler(r ** 2, "mean"))
    yil = pd.Series([g.year for g in f.index], index=f.index)
    if kot is None:
        f["sp_gir"] = f["sp_cik"] = 2.0
    else:
        s = M.gun_spread(kot)
        s.index = [t.date() for t in pd.DatetimeIndex(s.index)]
        y = kot.index.tz_convert(G.NY).tz_localize(None).normalize()
        w = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]]
        w = w[w.index >= kot.index.min() - pd.Timedelta(days=1)]
        # Numara yıllar arasında yeniden kullanılabilir: eşleme aynı günün barlarından (konsey K003)
        n = w.index.tz_convert(G.NY); m = (n.hour >= 9) & (n.hour < 16)
        ad = w[m].groupby([n[m].tz_localize(None).normalize(), "instrument_id"])["symbol"].first()
        ilk = kot["instrument_id"].groupby(y).agg("first")
        vd = ad.reindex(pd.MultiIndex.from_arrays([ilk.index, ilk.values])).values
        vd = pd.Series(vd, index=[t.date() for t in ilk.index]).reindex(f.index)
        f = f.join(s)
        f.loc[vd.values != d["kontrat"].str.split("_").str[0].values, ["sp_gir", "sp_cik"]] = np.nan
        olcum = yil >= (sabit_once or 0)
        kapsam = olcum & np.array([g <= kot.index.max().date() for g in f.index])      # kotasyon dosyasının bittiği güne kadar
        yok = {k: int((f[k].isna() & kapsam).sum()) for k in ("sp_gir", "sp_cik")}
        yok_gun = set(f.index[f[["sp_gir", "sp_cik"]].isna().any(axis=1) & kapsam])
        for k in ("sp_gir", "sp_cik"):
            son = f[k].dropna().rolling(60, min_periods=1).mean().reindex(f.index).ffill().shift(1)
            sonra = np.array([g > kot.index.max().date() for g in f.index])               # kotasyon dosyası bittikten sonra
            f[k] = f[k].fillna(f[k].rolling(60, min_periods=1).mean().shift(1).mask(sonra)).fillna(son)   # orada son ölçülen 60 gün (K004)
            f.loc[~olcum, k] = 2.0
        kalan = int(f[["sp_gir", "sp_cik"]].isna().any(axis=1).sum())
        f[["sp_gir", "sp_cik"]] = f[["sp_gir", "sp_cik"]].fillna(2.0)     # öncesinde hiç ölçüm yoksa varsayım
        f.attrs.update(yok=yok_gun, kotasyonsuz=max(yok.values()), olculen=int(kapsam.sum()))
        print("kotasyonu olmayan ya da başka vadeden gün (giriş, çıkış):", list(yok.values()), "/", int(kapsam.sum()), "| öncesinde ölçüm olmadığı için 2 tick sayılan:", kalan)
        print(f.assign(sigma_bp=f["sigma"] * 1e4).groupby(yil)[["sp_gir", "sp_cik", "sigma_bp"]].mean().round(2).to_string())
    f["ucret"] = yil.map(ucret)
    return b, d, f


def cikis_ekle(b, d, f):
    """Stopsuz ve iki tutunma çıkışı: net, ölçekli net ve işlem içi en kötü değer (log, net)."""
    gr = {k: z.sort_index() for k, z in b[["open", "high", "low", "close"]].groupby(b["kontrat"])}
    sin, ob = (d["tepe"].where(d["yon"] == s, d["dip"]) for s in (1, -1))
    fi, ic = {CIKIS: [], IZLE: []}, []
    for g, r in d.iterrows():
        t0, t2 = (zaman.yerel_ani_utc([g], s, G.NY)[0] for s in ("10:01", "15:30"))
        o, h, l, c, son = S.izgara(gr[r["kontrat"]], t0, t2)
        gi, y = f.at[g, "giris"], int(r["yon"])
        kt = np.fmin.accumulate(np.nan_to_num(np.log((l if y == 1 else h) / gi) * y))
        sat = [kt[-1]]
        for k, sev in ((CIKIS, sin[g]), (IZLE, ob[g])):
            a, i = S.cikis_tutunma(c, son, gi, y, np.log(gi / sev) * y, 10)
            fi[k].append(a); sat.append(kt[-1] if np.isnan(a) else kt[i])
        ic.append(sat)
    br, ma, er = S.getiri(pd.DataFrame(fi, index=d.index), d, f)
    ad = [S.YOK, CIKIS, IZLE]
    net = (br - ma)[ad]
    return net, net.div(f["sigma"], axis=0), np.minimum(pd.DataFrame(ic, index=d.index, columns=ad) - ma[ad], net), er[ad]


def tipik_dusus(net, ic, n: int = 4000) -> pd.Series:
    """Dönem uzunluğunda yeniden çekilişlerde gün içi dahil en derin düşüşün medyanı (net yüzde toplamı)."""
    rng = np.random.default_rng(5); x, m = net.to_numpy(), ic.to_numpy(); v = []
    for _ in range(4):
        ix = rng.integers(0, len(x), (n // 4, len(x))); v.append(D.dusus(x[ix], m[ix])[0])
    return pd.Series(np.median(np.concatenate(v), 0), index=net.columns)


def rapor(b, tam, f, dosya=None) -> dict:
    m = tam["esik"].notna()
    d, f = tam[m], f[m]
    yil = len(d) / A.GUN_YIL
    yg = lambda t: np.array([g.year for g in t.index])
    u = V.uzaklik(d)
    bir = A.getiriler(d, f, d["yon"].where(d["buyuk"], 0))
    iki = A.getiriler(d, f, d["yon"].where(d["buyuk"] & (u >= V.SINIR), 0))
    k = A.karar(iki["olcekli"], yil)
    assert iki[["net", "olcekli"]].notna().all().all()
    if dosya:                                            # rapordan önce: rapor çökerse seri kaybolmasın
        iki.set_index(pd.to_datetime([str(g) for g in iki.index]).rename("gun"))[["net", "olcekli", "yon"]].to_parquet(dosya)
    gecti, etki_yok = k["sharpe_etkin"] >= TABAN, 1 - A.Z / np.sqrt(yil)
    print(f"\n=== HÜKÜM (stopsuz versiyon 2): {len(d)} gün, {yil:.2f} yıl, {k['n']} işlem, etkin n {k['etkin_n']}, z {k['z']:.3f}, "
          f"net Sharpe {k['sharpe_etkin']:.3f} (satır sayısıyla {k['sharpe_yil']:.3f}), taban {TABAN}: {'GEÇTİ' if gecti else 'KALDI'}"
          + ("" if gecti else f" | etiket: {'etki yok' if k['sharpe_etkin'] < etki_yok else 'güç yetmedi'} (sınır {etki_yok:.2f}; %80 güçle dışlanan net Sharpe {TABAN + .842 / np.sqrt(yil):.2f})"))
    print("ham yüzde Sharpe", round(A.karar(iki["net"], yil)["sharpe_yil"], 2), "| ana kural (uzaklıksız) Sharpe", round(A.karar(bir["olcekli"], yil)["sharpe_yil"], 2),
          "| başabaş kayma bp", round(A.ek_kayma(iki, yil, 0.0), 1), "| 0,5 kayması bp", round(A.ek_kayma(iki, yil, 0.5), 1),
          "| en iyi 5 çıkınca net bp", round(iki["net"].sort_values().iloc[:-5].mean() * 1e4, 1))
    c51 = iki["brut"] - 5.1 * A.TICK / f["giris"].reindex(iki.index)
    print("toplam 5,1 tick maliyetle Sharpe", round(A.karar(c51 / iki["sigma"], yil)["sharpe_yil"], 2))

    sak = A.getiriler(d, f, d["yon"].where(~d["buyuk"] & (u >= V.SINIR), 0))
    ilk = np.sign(d["p1000"] - d["p0930"]).astype(int)
    mom = A.getiriler(d, f, ilk.where(d["buyuk"] & (d["ust_dk"] == 0) & (d["alt_dk"] == 0), 0))
    tip = d["tip"].reindex(iki.index)
    t = pd.DataFrame([A.ozet("versiyon 2", iki), A.ozet("sakin gece, aynı kural", sak), A.ozet("büyük gece, sınır geçilmedi, ilk yarım saat", mom),
                      A.ozet("atılan yakınlar", bir.drop(iki.index)), A.ozet("kabul", iki[tip == "kabul"]), A.ozet("ret", iki[tip == "ret"]),
                      A.ozet("alış", iki[iki["yon"] == 1]), A.ozet("satış", iki[iki["yon"] == -1])])
    print("\n=== KARŞILAŞTIRMA"); print(t.round(3).to_string(index=False))
    o = t["olcekli_ort"]
    print("konsey işareti (versiyon 2 ikisinden de büyük değil; 2026'dan önce konsey):", bool(max(o[1], o[2]) >= o[0]))
    print("\n=== YILLAR"); print(pd.DataFrame([A.ozet(str(a), z) for a, z in iki.groupby(yg(iki))]).round(3).to_string(index=False))

    if not gecti:
        print("\nTaban geçilmedi: risk çıkışı ve 5/3 yazdırılmaz.")
        return {"iki": iki, "yil": yil, "k": k}
    e = d.index.isin(iki.index)
    net, x, ic, er = cikis_ekle(b, d[e], f[e])
    assert np.allclose(net[S.YOK], iki["net"])
    dd, sr = tipik_dusus(net, ic), pd.Series({a: A.karar(x[a], yil)["sharpe_etkin"] for a in x})
    gercek = pd.Series(D.dusus(net.to_numpy(), ic.to_numpy())[0], index=net.columns)
    print("\n=== RİSK ÇIKIŞI (düşüşler %, 1x)")
    print(pd.DataFrame({"erken çıkan": er.sum(), "net bp": net.mean() * 1e4, "Sharpe": sr, "tipik düşüş": dd * 100, "gerçekleşen düşüş": gercek * 100,
                        "en kötü gün, gün içi": ic.min() * 100}).round(3).to_string())
    kucul, kayip = 1 - dd[CIKIS] / dd[S.YOK], sr[S.YOK] - sr[CIKIS]
    alindi = kucul >= DUSUS_PAY and kayip <= SHARPE_PAY and sr[CIKIS] >= TABAN
    print(f"{CIKIS}: tipik düşüş %{100 * kucul:.0f} küçüldü (en az %10), Sharpe kaybı {kayip:+.2f} (en çok 0,10), kendisi {sr[CIKIS]:.2f} (en az {TABAN}): {'EKLENİR' if alindi else 'EKLENMEZ'}")
    kay = (net[CIKIS] - er[CIKIS] * 2 * A.TICK / f["giris"][e]) / f["sigma"][e]
    print("erken çıkışa 2 tick ek kayma ile Sharpe", round(A.karar(kay, yil)["sharpe_etkin"], 2))

    y5, _ = V.pencere_tablosu(b, tam, 5)
    ek = d["buyuk"] & (d["yon"] != 0) & (u < V.SINIR) & (y5["yon"] == d["yon"]) & (V.uzaklik(y5) >= SINIR_53) & f["sigma"].notna()
    print("\n=== 5/3 (kâğıt üzerinde, hükme girmez): işlem", int(ek.sum()))
    if ek.sum():
        n3, x3, _, _ = cikis_ekle(b, d[ek], f[ek])
        for a in (S.YOK, CIKIS):
            hep = pd.concat([x[a], x3[a]]).sort_index()
            print(f"{a}: net {n3[a].mean() * 1e4:.1f} bp, ölçekli {x3[a].mean():.3f} ± {x3[a].std(ddof=1) / np.sqrt(len(x3)):.3f}; "
                  f"Sharpe eklenmeden {sr[a]:.2f}, eklenince {A.karar(hep, yil)['sharpe_yil']:.2f}")
    return {"iki": iki, "yil": yil, "k": k, "sr": sr, "dd": dd, "ek": int(ek.sum())}


def birlesik(iki, yil: float) -> None:
    """Geliştirme ve bu dönem birlikte (Metodoloji §4.3: 0,5 kayması ikisinden hesaplanır)."""
    e = pd.read_parquet(f"{sys.path[0]}/../seriler/D014.parquet")
    t = pd.concat([e.assign(sigma=e["net"] / e["olcekli"]), iki[["net", "olcekli", "sigma"]]])
    top = 1724 / A.GUN_YIL + yil
    print(f"\n=== GELİŞTİRMEYLE BİRLİKTE: {len(t)} işlem, Sharpe {A.karar(t['olcekli'], top)['sharpe_yil']:.2f}, "
          f"0,5 kayması {A.ek_kayma(t, top, 0.5):.1f} bp, başabaş {A.ek_kayma(t, top, 0.0):.1f} bp")


def kalite(no: str, donem: str) -> None:
    """Getiri hesaplamaz. Durma ölçütleri ön kayıt eki 5'te; biri tutmazsa sınav çalıştırılmaz."""
    kalite_hesap(*yukle(no, donem), *((BAS, BIT, 2016, 2010) if donem == "oos1" else ("2019-01-02", "2025-12-31", 2019, 2020)))


def kalite_hesap(ham, tan, kot, bas: str, bit: str, ilk: int, resmi_yil: int, olc=None) -> None:
    """olc: durma ölçütleri yalnızca bu günden sonrasıyla hesaplanır; öncesi ısınmadır (konsey K004)."""
    import veri_kalitesi as K
    print("bar", ham.index.min(), "->", ham.index.max(), "| kotasyon", kot.index.min(), "->", kot.index.max(), len(kot))
    K.denetle(ham, tan, bas, bit, resmi_yil)
    b, d, f = girdi(ham, tan, kot, bas, bit, lambda y: 1.0, sabit_once=ilk)
    akt = G.aktif_kontrat(b, roll.vadeler(tan))
    if olc is not None:
        t0 = pd.Timestamp(olc, tz=G.NY)
        gunler = [g for g in d.index if g >= olc]
        d = d.loc[gunler]
        ham, b, kot = ham[ham.index >= t0], b[b.index >= t0], kot[kot.index >= t0]
        olculen = [g for g in gunler if g <= kot.index.max().tz_convert(G.NY).date()]
        f.attrs.update(kotasyonsuz=sum(g in f.attrs["yok"] for g in olculen), olculen=len(olculen))
        bas = str(olc)
    dur, res = K.veriden_gun_durumu(b, akt), G.gun_durumu(bas, bit)
    fark = [(str(g), dur.get(g, "kapali"), res[g]) for g in res.index if dur.get(g, "kapali") != res[g]]
    bosluk = [x for x in fark if x[2] != "kapali" and x[0] not in set(map(str, b["seans"].unique()))]     # sağlayıcıda hiç veri yok: eksik gün payına girer
    fark = [x for x in fark if x not in bosluk]
    gr = {k: z.sort_index() for k, z in b[["open"]].groupby(b["kontrat"])}
    an = lambda s: [(d.at[g, "kontrat"] in gr) and zaman.yerel_ani_utc([g], s, G.NY)[0] in gr[d.at[g, "kontrat"]].index for g in d.index]
    e1, e2, ek = ~np.array(an("10:01")), ~np.array(an("15:30")), d["eksik"].astype(bool).to_numpy()
    sorun = e1 | e2 | ek
    print("eksik gün", int(ek.sum()), "| 10:01 barı yok", int(e1.sum()), "| 15:30 barı yok", int(e2.sum()), "|", [str(g) for g in d.index[sorun]][:15],
          "| eşiği olan gün", int(d["esik"].notna().sum()))
    x = b[b["kontrat"].values == akt.reindex(b["seans"]).values]
    y = x.index.tz_convert(G.NY); dk = np.asarray(y.hour * 60 + y.minute); ay = np.asarray(y.month)
    sic = [float(np.median(x["volume"][(dk == 570) & np.isin(ay, m)]) / max(np.median(x["volume"][(dk == 569) & np.isin(ay, m)]), 1)) for m in ((12, 1, 2), (6, 7, 8))]
    bozuk = ((kot["bid_px_00"] <= 0) | ~(kot["ask_px_00"] > kot["bid_px_00"])).mean()
    gun = kot.index.tz_convert(G.NY).tz_localize(None).normalize()
    w = ham[~ham["symbol"].str.contains("-", regex=False)]; w = w[w.index >= kot.index.min() - pd.Timedelta(days=1)]
    cok = w.groupby("instrument_id")["symbol"].nunique()
    sp = (kot["ask_px_00"] - kot["bid_px_00"]) / A.TICK
    print(f"kotasyon: bozuk pay {bozuk:.5f}, spread medyan {sp.median():.1f}, %99 {sp.quantile(.99):.1f}, en çok {sp.max():.0f} tick | gün içinde birden çok vade {int((kot['instrument_id'].groupby(gun).nunique() > 1).sum())} gün"
          f" | birden çok sembolde kullanılan instrument_id {int((cok > 1).sum())}")
    o = {"yinelenen bar": (int(b.reset_index().duplicated([b.index.name or "index", "kontrat"]).sum()), 0),
         "tutarsız ya da sıfır fiyat": (int(((b["high"] < b[["open", "close"]].max(axis=1)) | (b["low"] > b[["open", "close"]].min(axis=1)) | (b["low"] <= 0)).sum()), 0),
         "resmî takvimden farklı gün": (len(fark), 0), "eksik gün ya da bar payı": (round(sorun.mean(), 4), .01),
         "bozuk kotasyon payı": (round(float(bozuk), 5), .001), "kotasyonsuz gün payı": (round(f.attrs["kotasyonsuz"] / f.attrs["olculen"], 4), .05),
         "09:30 hacim sıçraması 2 kattan az mevsim": (sum(s < 2 for s in sic), 0)}
    print("\n=== DURMA ÖLÇÜTLERİ (değer, en çok)"); print(pd.DataFrame(o, index=["değer", "en çok"]).T.to_string())
    print("hiç verisi olmayan gün:", bosluk, "| takvim farkları:", fark[:10], "| hacim sıçraması (kış, yaz):", np.round(sic, 1).tolist())
    print("SONUÇ:", "DUR: " + ", ".join(k for k, v in o.items() if v[0] > v[1]) if any(v[0] > v[1] for v in o.values()) else "devam")


def bozuk(no: str) -> None:
    """2019-2025 verisinden bilerek gün, bar ve kotasyon siler. Yalnızca farkları yazar."""
    import datetime as dt
    ham, tan, kot = yukle(no, "kuru")
    a = girdi(ham, tan, kot, "2019-01-02", "2025-12-31", lambda y: A.UCRET_TICK)
    def sil(x, g, s1, s2):
        t = [zaman.yerel_ani_utc([dt.date.fromisoformat(g)], s, G.NY)[0] for s in (s1, s2)]
        return x[~((x.index >= t[0]) & (x.index < t[1]))]
    h = sil(ham, "2023-05-09", "00:00", "23:59")                                     # bütün gün (seansın çoğu) yok
    h = sil(h, "2022-03-23", "15:50", "16:30"); h = sil(h, "2021-04-14", "10:01", "15:31")   # 16:00 barı; bütün işlem süresi
    h = sil(h, "2024-02-07", "15:30", "17:05"); h = sil(h, "2020-08-05", "10:01", "10:04")   # 15:30 sonrası; giriş barı
    q = sil(kot, "2019-01-02", "00:00", "23:59"); q = sil(q, "2019-01-03", "00:00", "23:59")
    z = girdi(h, tan, q, "2019-01-02", "2025-12-31", lambda y: A.UCRET_TICK)
    d0, d1 = a[1], z[1]
    ayni = lambda k: np.isclose(d0[k].astype(float), d1[k].astype(float), equal_nan=True)
    print("silinen veriyle eksik günler:", [str(g) for g in d1.index[d1["eksik"].astype(bool)]])
    for k in ("esik", "tipik", "yon"):
        print(k, "değişen gün:", [str(g) for g in d0.index[~ayni(k)]][:25])
    print("işlemi olmayan gün:", [str(g) for g in z[2].index[z[2]["giris"].isna()]], "| 2020-08-05 girişi 10:04 barından:", bool(z[2].at[dt.date(2020, 8, 5), "giris"] != a[2].at[dt.date(2020, 8, 5), "giris"]))
    print("eşiksiz gün (ısınma dışında):", int(d1["esik"].isna().sum() - d0["esik"].isna().sum()), "| boş spread:", int(z[2][["sp_gir", "sp_cik"]].isna().sum().sum()))
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        r = rapor(*z)
    print("rapor çökmeden bitti; işlem sayısı", r["k"]["n"])


def cikisli(no: str) -> None:
    """Çıkışlı kural (sınır 10 dk): iki dönem ayrı ve birlikte. Yalnızca rapor; yeni varyant yok."""
    parca = {}
    for ad, donem, bas, bit, uc, sb in (("2010-2018", "oos1", BAS, BIT, 1.0, 2016), ("2019-2025", "kuru", "2019-01-02", "2025-12-31", A.UCRET_TICK, None)):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            b, d, f = girdi(*yukle(no, donem), bas, bit, lambda y, u=uc: u, sabit_once=sb)
        m = d["esik"].notna(); yil = m.sum() / A.GUN_YIL
        e = m & d["buyuk"] & (d["yon"] != 0) & (V.uzaklik(d) >= V.SINIR) & f["sigma"].notna() & f["giris"].notna()
        net, x, ic, er = cikis_ekle(b, d[e], f[e])
        parca[ad] = (net, x, ic, er, f.loc[e, "sigma"], yil)
    parca["birlikte"] = tuple(pd.concat([parca[a][i] for a in ("2010-2018", "2019-2025")]) for i in range(5)) + (sum(parca[a][5] for a in ("2010-2018", "2019-2025")),)
    for ad, (net, x, ic, er, sg, yil) in parca.items():
        dd = tipik_dusus(net, ic); fark = x[CIKIS] - x[S.YOK]
        print(f"\n=== {ad}: {len(net)} işlem, {yil:.2f} yıl")
        for a in (S.YOK, CIKIS):
            k = A.karar(x[a], yil); t = pd.DataFrame({"net": net[a], "sigma": sg})
            print(f"{a}: Sharpe {k['sharpe_etkin']:.2f} (etkin n {k['etkin_n']}), z {k['z']:.2f}, net {net[a].mean() * 1e4:.1f} bp, medyan {net[a].median() * 1e4:.1f}, en iyi 5 çıkınca {net[a].sort_values().iloc[:-5].mean() * 1e4:.1f}, "
                  f"isabet {(net[a] > 0).mean():.2f}, 0,5 kayması {A.ek_kayma(t, yil, .5):.1f} bp, başabaş {A.ek_kayma(t, yil, 0.):.1f} bp, tipik düşüş %{dd[a] * 100:.1f}, en kötü gün (gün içi) %{ic[a].min() * 100:.1f}")
        g = er[CIKIS]
        print(f"çıkışın farkı {fark.mean():+.3f} ± {fark.std(ddof=1) / np.sqrt(len(fark)):.3f} sigma | erken kapanan {int(g.sum())}: kapatılmasa {net[S.YOK][g].mean() * 1e4:.0f} bp, kapatılınca {net[CIKIS][g].mean() * 1e4:.0f} bp")
        if ad == "birlikte":
            yl = np.array([i.year for i in net.index]); print("yıllık toplam net %, çıkışlı:", (net[CIKIS].groupby(yl).sum() * 100).round(1).to_dict())


def kuru(no: str) -> None:
    ham, tan, kot = yukle(no, "kuru")
    b, tam, f = girdi(ham, tan, kot, "2019-01-02", "2025-12-31", lambda y: A.UCRET_TICK)
    _, f0, tam0 = A.girdiler(no)
    m = tam["esik"].notna()
    print("işlem girdisi saklananla aynı:", bool(np.allclose(f.loc[m, f0.columns], f0, equal_nan=True)),
          "| gün tablosu aynı:", bool((tam[["yon", "buyuk", "kontrat", "tepe", "dip", "p1000"]] == tam0[["yon", "buyuk", "kontrat", "tepe", "dip", "p1000"]]).all().all()))
    r = rapor(b, tam, f)
    e = pd.read_parquet(f"{sys.path[0]}/../seriler/D014.parquet")
    print("\nD014 ile en büyük fark:", float(np.abs(e["net"].to_numpy() - r["iki"]["net"].to_numpy()).max()),
          "| beklenen: Sharpe 1,133, çıkış 1,160 ve 1,159, 5/3 işlemi 14")


def vade_provasi(no: str) -> None:
    """2010-2015 yolu: tanım dosyası yerine üretilen vadeler (2019-2025), kotasyon yok."""
    ham, tan, _ = yukle(no, "kuru")
    tam, f0 = A.girdiler(no)[2], veri.turet_oku(GIR, no, "islem_girdisi_tam_2019_2025")
    u = vade_uret(2019, 2025)
    a, z = roll.vadeler(u), roll.vadeler(tan)
    j = a.merge(z, on="sembol", suffixes=("_uret", "_gercek"))
    j = j[(j["vade_uret"] - j["vade_gercek"]).abs() < pd.Timedelta(days=365)]
    print("üretilen vade", len(a), "| resmî tanımda bulunan", len(j), "| farklı olan", int((j["vade_uret"] != j["vade_gercek"]).sum()))
    son = tan[pd.to_datetime(tan["expiration"], utc=True) >= pd.Timestamp("2026-01-01", tz="UTC")]
    _, d, f = girdi(ham, pd.concat([u, son]), None, "2019-01-02", "2025-12-31", lambda y: 1.0)
    m = d["esik"].notna()
    print("sinyaller aynı:", all(bool((d[k] == tam[k]).all()) for k in ("yon", "buyuk")), "| fiyatlar aynı:", bool(np.allclose(f[["giris", "cikis"]], f0[["giris", "cikis"]])))
    x = A.getiriler(d[m], f[m], d["yon"].where(d["buyuk"] & (V.uzaklik(d) >= V.SINIR), 0)[m])
    print("toplam 3 tick ile maliyet (tick, en az ve en çok):", (x["maliyet"] * f["giris"].reindex(x.index) / A.TICK).agg(["min", "max"]).round(2).tolist(),
          "| Sharpe", round(A.karar(x["olcekli"], m.sum() / A.GUN_YIL)["sharpe_yil"], 2))


if __name__ == "__main__":
    kip, no = sys.argv[1:3]
    if kip == "sema":
        for x, ad in zip(yukle(no, "oos1"), ("bar", "tanım", "kotasyon")):
            print(ad, len(x), "satır |", dict(x.dtypes.astype(str)), "| indeks", x.index.dtype)
    elif kip == "kuru":
        kuru(no)
    elif kip == "vade":
        vade_provasi(no)
    elif kip == "cikisli":
        cikisli(no)
    elif kip == "bozuk":
        bozuk(no)
    elif kip == "kalite":
        kalite(no, sys.argv[3] if len(sys.argv) > 3 else "oos1")
    else:
        ham, tan, kot = yukle([no, sys.argv[3]], "oos1")
        r = rapor(*girdi(ham, tan, kot, BAS, BIT, lambda y: 1.0, sabit_once=2016), dosya=sys.argv[4])
        birlesik(r["iki"], r["yil"])
