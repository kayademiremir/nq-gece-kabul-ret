"""2010-06 -> 2018-12 sınavı (ön kayıt eki 4). Dilim yalnızca kullanıcı onayıyla açılır.

oos1.py sema <deneme>                 kilitli dosyalar okunabiliyor mu? Araç kilitli satırları keser, boş tablo döner
oos1.py kuru <deneme>                 2019-2025'te aynı kod: eski sonuçlarla birebir aynı mı?
oos1.py vade <deneme>                 2010-2015 yolu (üretilen vade, sabit maliyet) 2019-2025'te
oos1.py kalite <deneme>               2010-2018 veri kalitesi; getiriye bakmaz
oos1.py sinav <test> <mek> <parquet>  hüküm ve raporlar
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from cekirdek import takvim, veri, zaman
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
    d["tipik"] = np.log(d["p1000"] / d["p0930"]).abs().rolling(M.SIGMA_N).median().shift(1)
    f = M.giris_cikis(b, d)
    r = np.log(f["cikis"] / f["giris"])
    f["sigma"] = np.sqrt((r ** 2).rolling(M.SIGMA_N).mean()).shift(1)
    yil = pd.Series([g.year for g in f.index], index=f.index)
    if kot is None:
        f["sp_gir"] = f["sp_cik"] = 2.0
    else:
        s = M.gun_spread(kot)
        s.index = [t.date() for t in pd.DatetimeIndex(s.index)]
        y = kot.index.tz_convert(G.NY).tz_localize(None).normalize()
        w = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]]
        w = w[w.index >= kot.index.min() - pd.Timedelta(days=1)]
        ad = w.drop_duplicates("instrument_id").set_index("instrument_id")["symbol"]
        vd = ad.reindex(kot["instrument_id"].groupby(y).agg("first")).values
        vd = pd.Series(vd, index=[t.date() for t in sorted(set(y))]).reindex(f.index)
        f = f.join(s)
        f.loc[vd.values != d["kontrat"].str.split("_").str[0].values, ["sp_gir", "sp_cik"]] = np.nan
        olcum = yil >= (sabit_once or 0)
        print("kotasyonu olmayan ya da başka vadeden gün:", int((f["sp_gir"].isna() & olcum).sum()), "/", int(olcum.sum()))
        for k in ("sp_gir", "sp_cik"):
            f[k] = f[k].fillna(f[k].rolling(60, min_periods=1).mean().shift(1))
            f.loc[~olcum, k] = 2.0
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
            fi[k].append(a); sat.append(kt[-1] if i < 0 else kt[i])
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
    print(f"\n=== HÜKÜM (stopsuz versiyon 2): {len(d)} gün, {yil:.2f} yıl, {k['n']} işlem, etkin n {k['etkin_n']}, z {k['z']:.3f}, "
          f"net Sharpe {k['sharpe_yil']:.3f}, taban {TABAN}: {'GEÇTİ' if k['sharpe_yil'] >= TABAN else 'KALDI'}")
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
    print("konsey işareti (sakin ya da momentum versiyon 2'den kötü değil):", bool(max(o[1], o[2]) >= o[0]))
    print("\n=== YILLAR"); print(pd.DataFrame([A.ozet(str(a), z) for a, z in iki.groupby(yg(iki))]).round(3).to_string(index=False))

    e = d.index.isin(iki.index)
    net, x, ic, er = cikis_ekle(b, d[e], f[e])
    assert np.allclose(net[S.YOK], iki["net"])
    dd, sr = tipik_dusus(net, ic), pd.Series({a: A.karar(x[a], yil)["sharpe_yil"] for a in x})
    gercek = pd.Series(D.dusus(net.to_numpy(), ic.to_numpy())[0], index=net.columns)
    print("\n=== RİSK ÇIKIŞI (düşüşler %, 1x)")
    print(pd.DataFrame({"erken çıkan": er.sum(), "net bp": net.mean() * 1e4, "Sharpe": sr, "tipik düşüş": dd * 100, "gerçekleşen düşüş": gercek * 100,
                        "en kötü gün, gün içi": ic.min() * 100}).round(3).to_string())
    kucul, kayip = 1 - dd[CIKIS] / dd[S.YOK], sr[S.YOK] - sr[CIKIS]
    alindi = kucul >= DUSUS_PAY and kayip <= SHARPE_PAY
    print(f"{CIKIS}: tipik düşüş %{100 * kucul:.0f} küçüldü (en az %10), Sharpe kaybı {kayip:+.2f} (en çok 0,10): {'EKLENİR' if alindi else 'EKLENMEZ'}")

    y5, _ = V.pencere_tablosu(b, tam, 5)
    ek = d["buyuk"] & (d["yon"] != 0) & (u < V.SINIR) & (y5["yon"] == d["yon"]) & (V.uzaklik(y5) >= SINIR_53) & f["sigma"].notna()
    print("\n=== 5/3 (kâğıt üzerinde, hükme girmez): işlem", int(ek.sum()))
    if ek.sum():
        n3, x3, _, _ = cikis_ekle(b, d[ek], f[ek])
        for a in (S.YOK, CIKIS):
            hep = pd.concat([x[a], x3[a]]).sort_index()
            print(f"{a}: net {n3[a].mean() * 1e4:.1f} bp, ölçekli {x3[a].mean():.3f} ± {x3[a].std(ddof=1) / np.sqrt(len(x3)):.3f}; "
                  f"Sharpe eklenmeden {sr[a]:.2f}, eklenince {A.karar(hep, yil)['sharpe_yil']:.2f}")
    if dosya:
        ix = pd.to_datetime([str(g) for g in iki.index]).rename("gun")
        iki.set_index(ix)[["net", "olcekli", "yon"]].to_parquet(dosya)
    return {"iki": iki, "yil": yil, "k": k, "sr": sr, "dd": dd, "ek": int(ek.sum())}


def birlesik(iki, yil: float) -> None:
    """Geliştirme ve bu dönem birlikte (Metodoloji §4.3: 0,5 kayması ikisinden hesaplanır)."""
    e = pd.read_parquet(f"{sys.path[0]}/../seriler/D014.parquet")
    t = pd.concat([e.assign(sigma=e["net"] / e["olcekli"]), iki[["net", "olcekli", "sigma"]]])
    top = 1724 / A.GUN_YIL + yil
    print(f"\n=== GELİŞTİRMEYLE BİRLİKTE: {len(t)} işlem, Sharpe {A.karar(t['olcekli'], top)['sharpe_yil']:.2f}, "
          f"0,5 kayması {A.ek_kayma(t, top, 0.5):.1f} bp, başabaş {A.ek_kayma(t, top, 0.0):.1f} bp")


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
    from cekirdek import roll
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
    elif kip == "kalite":
        import veri_kalitesi as K
        ham, tan, kot = yukle(no, "oos1")
        print("ilk ve son bar", ham.index.min(), ham.index.max(), "| kotasyon", kot.index.min(), kot.index.max(), len(kot))
        K.denetle(ham, tan, BAS, BIT, 2010)
        b, d, f = girdi(ham, tan, kot, BAS, BIT, lambda y: 1.0, sabit_once=2016)
        print("eksik gün", int(d["eksik"].sum()), "| eşiği olan gün", int(d["esik"].notna().sum()), "| 09:30-10:00 barı 30'dan az gün", int((d["bar_pencere"] < 30).sum()))
    else:
        ham, tan, kot = yukle([no, sys.argv[3]], "oos1")
        r = rapor(*girdi(ham, tan, kot, BAS, BIT, lambda y: 1.0, sabit_once=2016), dosya=sys.argv[4])
        birlesik(r["iki"], r["yil"])
