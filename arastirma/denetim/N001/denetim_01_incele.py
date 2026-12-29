"""Denetim Betiği 1: D007.parquet incelemesi, z ve Sharpe yeniden hesabı,
ham veriden gunler + maliyet + ana_test yeniden kurulumu ve ilk şüphelerin sayısal testi.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

GIRDI = Path("/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N001/girdi")
sys.path.insert(0, str(GIRDI))
sys.path.insert(0, str(GIRDI / "girisim" / "kod"))

from cekirdek import istatistik, roll, takvim, zaman
import gunler as G
import maliyet as M
import ana_test as A

# 1. D007.parquet incelemesi ve z / Sharpe hesabı
d007 = pd.read_parquet(GIRDI / "girisim" / "seriler" / "D007.parquet")
print("=== 1. D007.parquet ===")
print("shape:", d007.shape)
print("columns:", list(d007.columns))
print("dtypes:\n", d007.dtypes)
print("head:\n", d007.head(5))
print("tail:\n", d007.tail(5))
print("NaN sayısı:\n", d007.isna().sum())

olcekli = d007["olcekli"].to_numpy(float)
net = d007["net"].to_numpy(float)
n_satir = len(olcekli)
n_etkin = istatistik.etkin_n(olcekli)
sr_donem = istatistik.sharpe(olcekli)
z_hesap = sr_donem * np.sqrt(min(n_satir, n_etkin))
yil_d007 = 1724 / 251.0
sr_yil = sr_donem * np.sqrt(n_satir / yil_d007)
sr_yil_etkin = sr_donem * np.sqrt((n_satir / yil_d007) * (n_etkin / n_satir))
psr0 = istatistik.psr(olcekli, 0.0, n=n_etkin)
from scipy import stats
skew_o = stats.skew(olcekli)
kurt_o = stats.kurtosis(olcekli, fisher=False)
print(f"\nD007 serisinden:")
print(f"  n={n_satir}, etkin_n={n_etkin:.6f}, min(n,etkin_n)={min(n_satir, n_etkin):.6f}")
print(f"  olcekli ort={olcekli.mean():.6f}, std(ddof=1)={olcekli.std(ddof=1):.6f}, sr_donem={sr_donem:.6f}")
print(f"  z={z_hesap:.6f}, tek yonlu p(norm)={stats.norm.sf(z_hesap):.6f}, p(t, df=n-1)={stats.t.sf(z_hesap, n_satir-1):.6f}")
print(f"  sharpe_yil (len/yil)={sr_yil:.6f}, sharpe_yil (etkin)={sr_yil_etkin:.6f}")
print(f"  skew={skew_o:.4f}, kurt(normal=3)={kurt_o:.4f}, PSR(0, etkin_n)={psr0:.6f}")

# Ham net getiri
n_etkin_net = istatistik.etkin_n(net)
sr_net = istatistik.sharpe(net)
z_net = sr_net * np.sqrt(min(n_satir, n_etkin_net))
sr_net_yil = sr_net * np.sqrt(n_satir / yil_d007)
print(f"  ham net: ort={net.mean()*1e4:.4f} bp, medyan={np.median(net)*1e4:.4f} bp, etkin_n={n_etkin_net:.4f}, z={z_net:.6f}, sr_yil={sr_net_yil:.6f}")
print(f"  en iyi 5 cikarilmis net ort={np.sort(net)[:-5].mean()*1e4:.4f} bp")

# 2. Ham veriyi oku ve gunler.py / maliyet.py / ana_test.py adımlarını birebir tekrarla
print("\n=== 2. Ham veriden yeniden kurulum (kodun adımlarıyla) ===")
veri_dir = GIRDI / "veri" / "orneklem_ici"
s_cols = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
ham = pd.concat([
    pd.read_parquet(veri_dir / "nq_1m_2019.ohlcv-1m.parquet", columns=s_cols),
    pd.read_parquet(veri_dir / "nq_1m_2020_2025.ohlcv-1m.parquet", columns=s_cols),
])
c_cols = ["raw_symbol", "instrument_id", "expiration", "instrument_class"]
tan = pd.concat([
    pd.read_parquet(veri_dir / "nq_tanim_2016_2019.definition.parquet", columns=c_cols),
    pd.read_parquet(veri_dir / "nq_tanim_2020.definition.parquet", columns=c_cols),
])
b, vt = G.duz_barlar(ham, tan)
akt = G.aktif_kontrat(b, vt)
dur = G.gun_durumu("2019-01-02", "2025-12-31")
d_tam = G.tablo(b, akt, dur)

print(f"d_tam satır: {len(d_tam)}, ilk gün: {d_tam.index[0]}, son gün: {d_tam.index[-1]}")
print(f"eksik gün sayısı: {int(d_tam['eksik'].sum())}, eksik günler: {list(d_tam.index[d_tam['eksik']])}")
print(f"esik NaN sayısı: {int(d_tam['esik'].isna().sum())}")
print("esik NaN olan gün aralığı:", d_tam.index[d_tam["esik"].isna()][0], "->", d_tam.index[d_tam["esik"].isna()][-1])

d_kod = d_tam[~d_tam["eksik"] & d_tam["esik"].notna()].copy()
print(f"d_kod (gunler_2019_2025) satır: {len(d_kod)}, ilk gün: {d_kod.index[0]}, son gün: {d_kod.index[-1]}")

# Maliyet (kodun birebir yolu: d_kod üzerinde)
f_kod = M.giris_cikis(b, d_kod)
r_kod = np.log(f_kod["cikis"] / f_kod["giris"])
f_kod["sigma"] = np.sqrt((r_kod ** 2).rolling(M.SIGMA_N).mean()).shift(1)

q = pd.read_parquet(veri_dir / "nq_tbbo_2018_2026.parquet", columns=["bid_px_00", "ask_px_00", "instrument_id"])
s_sp = M.gun_spread(q)
s_sp.index = [t.date() for t in pd.DatetimeIndex(s_sp.index)]

kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates("instrument_id")
ad = kim.set_index("instrument_id")["symbol"]
y_q = q.index.tz_convert(G.NY).tz_localize(None).normalize()
vd = ad.reindex(q["instrument_id"].groupby(y_q).agg("first")).values
vd = pd.Series(vd, index=[t.date() for t in sorted(set(y_q))]).reindex(f_kod.index)
f_kod = f_kod.join(s_sp)
ayni = vd.values == d_kod["kontrat"].str.split("_").str[0].values
f_kod_ham_sp = f_kod[["sp_gir", "sp_cik"]].copy()
f_kod.loc[~ayni, ["sp_gir", "sp_cik"]] = np.nan
yil_ix = pd.Index([g.year for g in f_kod.index])
sp_eksik_mask = f_kod["sp_gir"].isna() | f_kod["sp_cik"].isna()
print(f"spread doldurulan gün (sp_gir NaN): {int(f_kod['sp_gir'].isna().sum())}, (sp_cik NaN): {int(f_kod['sp_cik'].isna().sum())}")
f_kod["sp_gir"] = f_kod["sp_gir"].fillna(f_kod.groupby(yil_ix)["sp_gir"].transform("mean"))
f_kod["sp_cik"] = f_kod["sp_cik"].fillna(f_kod.groupby(yil_ix)["sp_cik"].transform("mean"))

ana_kod = A.getiriler(d_kod, f_kod, d_kod["yon"].where(d_kod["buyuk"], 0))
yil_val = len(d_kod) / A.GUN_YIL
k_kod = A.karar(ana_kod["olcekli"], yil_val)
print("Yeniden kurulan ana_kod karar:", k_kod)

# D007.parquet ile birebir karşılaştır
d007_cmp = d007.copy()
d007_cmp.index = pd.to_datetime(d007_cmp.index).date
ortak_gunler = ana_kod.index.equals(d007_cmp.index)
max_diff_net = np.max(np.abs(ana_kod["net"].values - d007_cmp["net"].values)) if ortak_gunler else np.nan
max_diff_olc = np.max(np.abs(ana_kod["olcekli"].values - d007_cmp["olcekli"].values)) if ortak_gunler else np.nan
yon_esit = (ana_kod["yon"].values == d007_cmp["yon"].values).all() if ortak_gunler else False
print(f"D007.parquet ile birebir uyum: gunler_esit={ortak_gunler}, yon_esit={yon_esit}, max_diff_net={max_diff_net:.2e}, max_diff_olc={max_diff_olc:.2e}")

# 3. ÇİFT ISINMA (DOUBLE WARMUP) HATASI ANALİZİ
print("\n=== 3. Çift Isınma (Double Warmup) İncelemesi ===")
sigma_nan_gunler = f_kod.index[f_kod["sigma"].isna()]
print(f"d_kod içinde sigma NaN olan günler: {len(sigma_nan_gunler)} gün, {sigma_nan_gunler[0]} -> {sigma_nan_gunler[-1]}")
dusen_islemler = d_kod.index[f_kod["sigma"].isna() & d_kod["buyuk"] & (d_kod["yon"] != 0)]
print(f"Düşen 2 işlem günü: {list(dusen_islemler)}")

# Doğru ısınma: sigma d_tam (2019-01-03'ten itibaren, hatta 2019-01-02 de dahil mi?) üzerinden hesaplansaydı
# 2019-01-02'yi de kontrol edelim!
print("\nd_tam ilk 3 gün:", list(d_tam.index[:3]))
print("durum ilk 5 açık gün:", [g for g in dur.index if dur[g] == "acik"][:5])

# İki durum: (i) d_tam üzerinden (2019-01-03..), (ii) 2019-01-02 dahil tüm açık günler üzerinden
acik_gunler_2019 = [g for g in dur.index if dur[g] == "acik"]
d_acik_tam = pd.DataFrame({"kontrat": akt.reindex(acik_gunler_2019).values}, index=acik_gunler_2019)
f_tam_0103 = M.giris_cikis(b, d_tam)
r_tam_0103 = np.log(f_tam_0103["cikis"] / f_tam_0103["giris"])
f_tam_0103["sigma"] = np.sqrt((r_tam_0103 ** 2).rolling(M.SIGMA_N).mean()).shift(1)

f_tam_0102 = M.giris_cikis(b, d_acik_tam)
r_tam_0102 = np.log(f_tam_0102["cikis"] / f_tam_0102["giris"])
f_tam_0102["sigma"] = np.sqrt((r_tam_0102 ** 2).rolling(M.SIGMA_N).mean()).shift(1)

# d_kod günlerinde sigma karşılaştırması
f_fix = f_kod.copy()
f_fix["sigma"] = f_tam_0103["sigma"].reindex(f_fix.index)
print("\nDüşen 2 işlem gününün ayrıntıları (d_tam 2019-01-03'ten başlayan sigma ile):")
for g in dusen_islemler:
    row_d = d_kod.loc[g]
    row_f = f_fix.loc[g]
    brut = row_d["yon"] * np.log(row_f["cikis"] / row_f["giris"])
    mal = ((row_f["sp_gir"] + row_f["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / row_f["giris"]
    net_g = brut - mal
    olc_g = net_g / row_f["sigma"]
    print(f"  {g}: yon={row_d['yon']}, tip={row_d['tip']}, giris={row_f['giris']}, cikis={row_f['cikis']}, "
          f"sigma_bp={row_f['sigma']*1e4:.2f}, mal_bp={mal*1e4:.2f}, brut_bp={brut*1e4:.2f}, net_bp={net_g*1e4:.2f}, olcekli={olc_g:.4f}")

ana_fix_0103 = A.getiriler(d_kod, f_fix, d_kod["yon"].where(d_kod["buyuk"], 0))
k_fix_0103 = A.karar(ana_fix_0103["olcekli"], yil_val)
print("Çift ısınma düzeltilince (d_tam, 268 işlem) karar:", k_fix_0103)
print(f"  z farkı: {k_fix_0103['z'] - k_kod['z']:+.6f} ({k_kod['z']:.6f} -> {k_fix_0103['z']:.6f})")

# 2019-01-02 de dahil olursa?
f_fix2 = f_kod.copy()
f_fix2["sigma"] = f_tam_0102["sigma"].reindex(f_fix2.index)
diff_sigma_0102 = (f_fix["sigma"] - f_fix2["sigma"]).abs().max()
print(f"2019-01-02 dahil sigma farkı (d_kod günlerinde max): {diff_sigma_0102:.2e}")

# 4. SPREAD YIL ORTALAMASI İLERİYE BAKMA ANALİZİ
print("\n=== 4. Spread Doldurma (Yıl Ortalaması Lookahead) İncelemesi ===")
sp_doldurulan_gunler = f_kod.index[sp_eksik_mask]
islem_ve_doldurulan = [g for g in sp_doldurulan_gunler if g in ana_kod.index]
print(f"Toplam spread doldurulan gün: {len(sp_doldurulan_gunler)}, bunlardan D007 işlem günü: {len(islem_ve_doldurulan)}")
for g in islem_ve_doldurulan:
    sp_fill_gir, sp_fill_cik = f_kod.loc[g, "sp_gir"], f_kod.loc[g, "sp_cik"]
    sp_raw_gir, sp_raw_cik = f_kod_ham_sp.loc[g, "sp_gir"], f_kod_ham_sp.loc[g, "sp_cik"]
    # Önceki 20 günün ortalamasıyla doldurulsaydı (lookahead olmadan):
    loc_i = f_kod.index.get_loc(g)
    prev_gir = f_kod["sp_gir"].iloc[max(0, loc_i-20):loc_i].mean()
    prev_cik = f_kod["sp_cik"].iloc[max(0, loc_i-20):loc_i].mean()
    print(f"  {g}: doldurulan=({sp_fill_gir:.2f}, {sp_fill_cik:.2f}), ham_tbbo_farkli_vade=({sp_raw_gir}, {sp_raw_cik}), "
          f"onceki_20g_ort=({prev_gir:.2f}, {prev_cik:.2f}), vd_tbbo={vd.loc[g]}, d_kontrat={d_kod.loc[g, 'kontrat']}")

# Geçmiş yıl/kayan ortalama ile doldurulunca z'ye etkisi
f_sp_past = f_kod.copy()
f_sp_past.loc[sp_eksik_mask, ["sp_gir", "sp_cik"]] = np.nan
f_sp_past["sp_gir"] = f_sp_past["sp_gir"].fillna(f_sp_past["sp_gir"].expanding().mean().shift(1))
f_sp_past["sp_cik"] = f_sp_past["sp_cik"].fillna(f_sp_past["sp_cik"].expanding().mean().shift(1))
ana_sp_past = A.getiriler(d_kod, f_sp_past, d_kod["yon"].where(d_kod["buyuk"], 0))
k_sp_past = A.karar(ana_sp_past["olcekli"], yil_val)
print(f"Spread geçmiş genişleyen ortalama ile doldurulunca z: {k_sp_past['z']:.6f} (fark: {k_sp_past['z'] - k_kod['z']:+.6f})")
