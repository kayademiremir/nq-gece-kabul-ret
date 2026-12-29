"""NQ gece kabul/ret modeli: tek dosyada, ham dakikalık veriden sonuca.

    pip install -r requirements.txt
    python model.py --bar veri/*.dbn.zst                       # yalnızca 1 dakikalık veri yeter
    python model.py --bar veri/ohlcv/*.dbn.zst --tbbo veri/tbbo/*.dbn.zst   # spread'i de ölç (birebir sonuç)

Dosyalar: Databento GLBX.MDP3, sembol NQ.FUT (parent), şema ohlcv-1m, 2010-06-06 -> 2026-12-29.
İsteğe bağlı: NQ.v.0 (continuous), şema tbbo. Sonuç `sonuc.csv`'ye yazılır ve `islemler.csv` ile karşılaştırılır.
Saatler New York; bar damgası barın başlangıcıdır.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

BURASI = Path(__file__).resolve().parent
NY, TICK, PENCERE = "America/New_York", 0.25, 20
GECE, UZAKLIK, DISARIDA, TUTUNMA = 0.60, 0.70, 15, 10        # modelin bütün ayarları
DONEMLER = {"2010-2018": ("2010-06-07", "2018-12-31", None), "2019-2025": ("2019-01-02", "2025-12-31", None),
            "2026": ("2025-08-04", "2026-12-28", "2026-01-01")}      # son sütun: öncesi yalnızca ısınma
# --tbbo verilmezse kullanılan yıllık ortalama spread (tick): 10:01 ve 15:30. 2010-2015 varsayımdır, ölçülmedi.
YILLIK_SPREAD = {**{y: (2.0, 2.0) for y in range(2010, 2016)}, 2016: (1.21, 1.13), 2017: (1.18, 1.10), 2018: (1.77, 1.65),
                 2019: (1.39, 1.21), 2020: (2.55, 2.37), 2021: (2.27, 1.99), 2022: (3.17, 2.67), 2023: (2.21, 2.00),
                 2024: (2.69, 2.18), 2025: (3.68, 2.77), 2026: (4.21, 3.05)}


def ucret(yil: int) -> float:
    """Gidiş dönüş ücret (tick). 2019'dan önce MNQ yoktu: NQ, 5 $ = 1 tick. Sonra MNQ, 1,90 $ = 3,8 tick."""
    return 1.0 if yil < 2019 else 3.8


def an(gun, saat: str, bolge: str = NY) -> pd.Timestamp:
    return pd.Timestamp(f"{gun} {saat}", tz=bolge).tz_convert("UTC")


# ---------------------------------------------------------------- veri

def oku(yollar, sutunlar) -> pd.DataFrame:
    p = []
    for y in map(str, yollar):
        if y.endswith(".parquet"):
            d = pd.read_parquet(y)
        else:
            import databento
            d = databento.DBNStore.from_file(y).to_df()
        p.append(d[sutunlar])
    return pd.concat(p).sort_index(kind="stable")


def vade(yil: int, ay: str) -> pd.Timestamp:
    """CME Kural 359: vade ayının üçüncü cuması, hisse açılışı. Tatile denk gelirse önceki gün (2026 ve 2027 Haziran)."""
    g = [d for d in pd.date_range(f"{yil}-{'HMUZ'.index(ay) * 3 + 3:02d}-01", periods=21) if d.dayofweek == 4][2]
    if (yil, ay) in ((2026, "M"), (2027, "M")):
        g -= pd.Timedelta(days=1)
    return an(g.date(), "09:30")


def kontratlar(b: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Her bara vadesini yazar (NQZ5 hem 2015 hem 2025'tir) ve her seansın aktif vadesini seçer: önceki seansta daha geç
    bir vadenin hacmi aktif olanı geçtiyse ona geçilir, geri dönülmez."""
    b = b[~b["symbol"].str.contains("-", regex=False)].copy()
    vd = np.empty(len(b), "datetime64[ns]"); t = b.index.values
    for s, i in b.groupby("symbol").indices.items():
        e = np.array([vade(y, s[2]).tz_localize(None).to_datetime64() for y in range(2009, 2041) if y % 10 == int(s[3])], "datetime64[ns]")
        vd[i] = e[np.searchsorted(e, t[i] - np.timedelta64(1, "D"))]
    b["vade"] = vd
    b["seans"] = (b.index.tz_convert(NY).tz_localize(None) + pd.Timedelta(hours=6)).date       # seans 18:00'de başlar
    h = b.groupby(["seans", "vade"])["volume"].sum().unstack(fill_value=0).sort_index()
    bitis = {v: (pd.Timestamp(v, tz="UTC").tz_convert(NY).tz_localize(None) + pd.Timedelta(hours=6)).date() for v in h.columns}
    aktif, k, once = {}, None, None
    for g, r in h.iterrows():
        sonra = [v for v in h.columns if (k is None or v > k) and bitis[v] > g]
        if k is None:
            k = sonra[0]
        elif sonra:
            aday = max(sonra, key=lambda v: once[v])
            if bitis[k] <= g or once[aday] > once[k]:
                k = aday
        aktif[g] = k; once = r
    return b, pd.Series(aktif), b.groupby("vade")["symbol"].first()


def takvim(bas: str, bit: str) -> pd.Series:
    c = pd.read_csv(BURASI / "NYSE.csv").set_index("tarih")["durum"]
    g = pd.bdate_range(bas, bit)
    return pd.Series([c.get(str(x.date()), "acik") for x in g], index=g.date)


def olculen_spread(tbbo: pd.DataFrame) -> pd.DataFrame:
    """Günün 10:01:00 ve 15:30:00'dan sonraki ilk 10 saniyesinde alış satış farkının %90'lık değeri (tick)."""
    y = tbbo.index.tz_convert(NY); sn = np.asarray(y.hour * 3600 + y.minute * 60 + y.second); c = {}
    for ad, t in (("sp_gir", 36060), ("sp_cik", 55800)):
        m = (sn >= t) & (sn < t + 10); q = tbbo[m]
        c[ad] = ((q["ask_px_00"] - q["bid_px_00"]) / TICK).groupby(y[m].date).quantile(.9)
    c["kimlik"] = tbbo["instrument_id"].groupby(y.date).first()
    return pd.DataFrame(c)


# ---------------------------------------------------------------- günler

def onceki(x: pd.Series, olcu: str) -> pd.Series:
    """Önceki 20 ölçülen günün ortancası ya da ortalaması; bugünü içermez."""
    return getattr(x.dropna().rolling(PENCERE), olcu)().shift(1).reindex(x.index)


def gunler(b, aktif, durum) -> tuple[pd.DataFrame, dict]:
    gr = {v: z.sort_index() for v, z in b.groupby("vade")}
    acik = [g for g in durum.index if durum[g] != "kapali"]; sat = []
    for once, g in zip(acik[:-1], acik[1:]):
        if durum[g] != "acik":
            continue                                                                   # yarım günde işlem yok
        r = {"gun": g, "vade": aktif.get(g)}; sat.append(r)
        if r["vade"] is None:
            continue
        z = gr[r["vade"]]; ix = z.index; c = z["close"].to_numpy()
        tk = an(once, "16:00" if durum[once] == "acik" else "13:00")
        ik, i0, i9, i10, ig, ic, i17 = ix.searchsorted([tk, an(g, "08:00", "Europe/London"), an(g, "09:30"), an(g, "10:00"), an(g, "10:01"), an(g, "15:30"), an(g, "17:00")])
        if ig < ic:
            r.update(giris=z["open"].iat[ig], cikis=z["open"].iat[ic] if ic < i17 else c[i17 - 1])
        j = ik if ik < len(ix) and ix[ik] == tk else ik - 1
        if j < 0 or tk - ix[j] > pd.Timedelta(minutes=5) or i9 <= i0 or i10 <= i9:
            continue
        dk = pd.Series(c[i9:i10], ix[i9:i10]).reindex(pd.date_range(an(g, "09:30"), periods=30, freq="1min")).ffill().fillna(c[i9 - 1])
        tepe, dip = z["high"].iloc[i0:i9].max(), z["low"].iloc[i0:i9].min(); p10 = c[i10 - 1]
        yon = 1 if (dk > tepe).sum() >= DISARIDA and p10 > tepe else -1 if (dk < dip).sum() >= DISARIDA and p10 < dip else 0
        r.update(gece=np.log(c[i9 - 1] / c[j]), ilk30=np.log(p10 / c[i9 - 1]), yon=yon, sinir=tepe if yon == 1 else dip, p10=p10)
    d = pd.DataFrame(sat).set_index("gun")
    d["ortanca"] = onceki(d["gece"].abs(), "median")
    d["gece_orani"] = d["gece"].abs() / d["ortanca"]
    d["uzaklik"] = np.log(d["p10"] / d["sinir"]) * d["yon"] / onceki(d["ilk30"].abs(), "median")
    d["sigma"] = np.sqrt(onceki(np.log(d["cikis"] / d["giris"]) ** 2, "mean"))
    return d, gr


def spread_ekle(d, olcum, sembol_kimlik) -> pd.DataFrame:
    yil = np.array([g.year for g in d.index])
    if olcum is None:
        d["sp_gir"], d["sp_cik"] = zip(*(YILLIK_SPREAD[y] for y in yil)); return d
    s = olcum.reindex(d.index); son = max(olcum.index)
    ayni = np.array([sembol_kimlik.get((g, k)) == v for g, k, v in zip(d.index, s["kimlik"], d["vade"])])
    for k in ("sp_gir", "sp_cik"):
        x = s[k].where(ayni)                                                           # kotasyon başka vadedense sayılmaz
        d[k] = x.fillna(x.rolling(60, min_periods=1).mean().shift(1).where([g <= son for g in d.index]))
        d[k] = d[k].fillna(x.dropna().rolling(60, min_periods=1).mean().reindex(d.index).ffill().shift(1)).fillna(2.0)
        d.loc[yil < 2016, k] = 2.0
    return d


# ---------------------------------------------------------------- işlemler

def islemler(d, gr) -> pd.DataFrame:
    s = []
    for g, r in d[(d["yon"] != 0) & (d["gece_orani"] > GECE) & (d["uzaklik"] >= UZAKLIK) & d["sigma"].notna() & d["giris"].notna()].iterrows():
        z = gr[r["vade"]]; ix = pd.date_range(an(g, "10:01"), an(g, "15:30"), freq="1min")
        w = z[["open", "close"]].reindex(ix); c = w["close"].ffill().iloc[:-1]
        ic = ((c <= r["sinir"]) if r["yon"] == 1 else (c >= r["sinir"])).to_numpy()      # sınırda ya da içeride
        q = pd.Series(ic).rolling(TUTUNMA).sum().to_numpy()                              # ilk bakış 10 kapanış dolunca
        v = np.flatnonzero((q * 2 >= TUTUNMA) & ic); cikis, saat = r["cikis"], "15:30"
        if len(v):
            son = w["open"].iloc[v[0] + 1:].dropna()
            if len(son):
                cikis, saat = son.iloc[0], son.index[0].tz_convert(NY).strftime("%H:%M")
        erken = saat != "15:30"; sc = max(r["sp_gir"], r["sp_cik"]) if erken else r["sp_cik"]
        net = r["yon"] * np.log(cikis / r["giris"]) - (r["sp_gir"] / 2 + ucret(g.year)) * TICK / r["giris"] - sc / 2 * TICK / cikis
        s.append((str(g), int(r["yon"]), int(erken), saat, net, net / r["sigma"]))
    return pd.DataFrame(s, columns=["gun", "yon", "erken_cikis", "cikis_saati", "net", "olcekli_net"])


def etkin_n(x) -> float:
    """Otokorelasyona göre düzeltilmiş gözlem sayısı (Newey-West), işlem sayısını aşamaz."""
    x = np.asarray(x, float) - np.mean(x); n = len(x); g = max(1, int(4 * (n / 100) ** (2 / 9)))
    v = 1 + 2 * sum((1 - k / (g + 1)) * (x[k:] * x[:-k]).sum() / (x * x).sum() for k in range(1, g + 1))
    return min(n, n / max(v, 1e-9))


def ozet(t, yil) -> dict:
    x = t["olcekli_net"]; sh = x.mean() / x.std(ddof=1); e = t["net"].cumsum()
    return {"işlem": len(t), "yıl": round(yil, 2), "net Sharpe": round(sh * np.sqrt(etkin_n(x) / yil), 2), "Sharpe (düzeltmesiz)": round(sh * np.sqrt(len(t) / yil), 2),
            "net bp": round(t["net"].mean() * 1e4, 1), "medyan bp": round(t["net"].median() * 1e4, 1), "erken çıkış": int(t["erken_cikis"].sum()),
            "en derin düşüş %": round((e.cummax().clip(lower=0) - e).max() * 100, 1)}


def hesapla(bar: pd.DataFrame, tbbo: pd.DataFrame | None = None):
    olcum = None if tbbo is None else olculen_spread(tbbo)
    hepsi, oz = [], {}
    for ad, (bas, bit, ilk) in DONEMLER.items():
        x = bar[(bar.index >= pd.Timestamp(bas, tz="UTC") - pd.Timedelta(days=1)) & (bar.index < pd.Timestamp(bit, tz="UTC") + pd.Timedelta(days=1))]
        if x.empty:
            continue
        b, aktif, _ = kontratlar(x)
        d, gr = gunler(b, aktif, takvim(bas, bit))
        kim = {}
        if olcum is not None:
            n = b.index.tz_convert(NY); m = (n.hour >= 9) & (n.hour < 16)
            kim = b[m].groupby([n[m].date, "instrument_id"])["vade"].first().to_dict()
        d = spread_ekle(d, olcum, kim)
        t = islemler(d, gr); y = d["ortanca"].notna()
        if ilk:
            t = t[t["gun"] >= ilk]; y = y[[str(g) >= ilk for g in y.index]]
        oz[ad] = ozet(t, y.sum() / 251); hepsi.append(t.assign(donem=ad))
    return pd.concat(hepsi, ignore_index=True), pd.DataFrame(oz).T


def karsilastir(t: pd.DataFrame) -> bool:
    r = pd.read_csv(BURASI / "islemler.csv"); r = r[r["donem"].isin(t["donem"].unique())]
    j = r.merge(t, on=["donem", "gun"], how="outer", suffixes=("_ref", ""), indicator=True); iki = j[j["_merge"] == "both"]
    f = (iki["net_ref"] - iki["net"]).abs() * 1e4
    print(f"\nislemler.csv ile: ortak {len(iki)}/{len(r)} işlem, yalnız referansta {(j['_merge'] == 'left_only').sum()}, yalnız sizde {(j['_merge'] == 'right_only').sum()}, "
          f"yön farkı {int((iki['yon_ref'] != iki['yon']).sum())}, erken çıkış farkı {int((iki['erken_cikis_ref'] != iki['erken_cikis']).sum())}, net farkı en çok {f.max():.3f} baz puan")
    return len(iki) == len(r) == len(t) and (iki["yon_ref"] == iki["yon"]).all()


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--bar", nargs="+", required=True); a.add_argument("--tbbo", nargs="+")
    o = a.parse_args()
    bar = oku(o.bar, ["open", "high", "low", "close", "volume", "symbol", "instrument_id"])
    t, oz = hesapla(bar, oku(o.tbbo, ["bid_px_00", "ask_px_00", "instrument_id"]) if o.tbbo else None)
    t.to_csv("sonuc.csv", index=False); print(oz.to_string())
    ok = karsilastir(t); print("SONUÇ:", "aynı işlemler" if ok else "FARK VAR")
    sys.exit(0 if ok else 1)
