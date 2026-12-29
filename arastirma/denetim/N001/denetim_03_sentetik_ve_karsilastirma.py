"""Denetim Betiği 3:
(A) sentetik.py güç hesabının birebir tekrarı ve kapsamlı analizi.
(B) ana_test.py karşılaştırma, doz-tepki, plato, başabaş kayma ve permütasyon tablolarının denetimi.
(C) Ön kayıt madde madde kenar durumlarının nicel kontrolü (yarım günler, 13:00 vs 12:59,
    gece==0, p_ort sınır içi, gecmeyen wick vs close, double-warmup'ın D008'e etkisi).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

GIRDI = Path("/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N001/girdi")
VERI = GIRDI / "veri" / "orneklem_ici"
sys.path.insert(0, str(GIRDI))
sys.path.insert(0, str(GIRDI / "girisim" / "kod"))

from cekirdek import istatistik, zaman
import gunler as G
import maliyet as M
import ana_test as A

# Ham veriyi yükle ve d_tam, d_kod, f_kod kur
s_cols = ["open", "high", "low", "close", "volume", "symbol", "instrument_id"]
ham = pd.concat([
    pd.read_parquet(VERI / "nq_1m_2019.ohlcv-1m.parquet", columns=s_cols),
    pd.read_parquet(VERI / "nq_1m_2020_2025.ohlcv-1m.parquet", columns=s_cols),
])
c_cols = ["raw_symbol", "instrument_id", "expiration", "instrument_class"]
tan = pd.concat([
    pd.read_parquet(VERI / "nq_tanim_2016_2019.definition.parquet", columns=c_cols),
    pd.read_parquet(VERI / "nq_tanim_2020.definition.parquet", columns=c_cols),
])
b, vt = G.duz_barlar(ham, tan)
akt = G.aktif_kontrat(b, vt)
dur = G.gun_durumu("2019-01-02", "2025-12-31")
d_tam = G.tablo(b, akt, dur)
d = d_tam[~d_tam["eksik"] & d_tam["esik"].notna()].copy()

f = M.giris_cikis(b, d)
r_real = np.log(f["cikis"] / f["giris"])
f["sigma"] = np.sqrt((r_real ** 2).rolling(M.SIGMA_N).mean()).shift(1)
q = pd.read_parquet(VERI / "nq_tbbo_2018_2026.parquet", columns=["bid_px_00", "ask_px_00", "instrument_id"])
s_sp = M.gun_spread(q)
s_sp.index = [t.date() for t in pd.DatetimeIndex(s_sp.index)]
kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates("instrument_id")
ad = kim.set_index("instrument_id")["symbol"]
y_q = q.index.tz_convert(G.NY).tz_localize(None).normalize()
vd = ad.reindex(q["instrument_id"].groupby(y_q).agg("first")).values
vd = pd.Series(vd, index=[t.date() for t in sorted(set(y_q))]).reindex(f.index)
f = f.join(s_sp)
ayni = vd.values == d["kontrat"].str.split("_").str[0].values
f.loc[~ayni, ["sp_gir", "sp_cik"]] = np.nan
yil_ix = pd.Index([g.year for g in f.index])
f["sp_gir"] = f["sp_gir"].fillna(f.groupby(yil_ix)["sp_gir"].transform("mean"))
f["sp_cik"] = f["sp_cik"].fillna(f.groupby(yil_ix)["sp_cik"].transform("mean"))

yil = len(d) / A.GUN_YIL

# === A. SENTETIK.PY GÜÇ HESABI DENETİMİ ===
print("=== A. sentetik.py Güç Hesabı Denetimi ===")
# 1. Gerçek r / f["sigma"] dağılımı (işaretsiz tüm günler ve işlem günleri)
z_real_all = (r_real / f["sigma"]).dropna()
ana = A.getiriler(d, f, d["yon"].where(d["buyuk"], 0))
df_mle_all, loc_all, scale_all = stats.t.fit(z_real_all)
df_mle_tr, loc_tr, scale_tr = stats.t.fit(ana["olcekli"])
print(f"Gerçek r/sigma (tüm günler, n={len(z_real_all)}): mean={z_real_all.mean():.4f}, std={z_real_all.std(ddof=1):.4f}, "
      f"skew={stats.skew(z_real_all):.4f}, kurt(normal=3)={stats.kurtosis(z_real_all, fisher=False):.4f}, "
      f"t-fit df={df_mle_all:.2f}, scale={scale_all:.4f}")
print(f"Gerçek olcekli (266 işlem): mean={ana['olcekli'].mean():.4f}, std={ana['olcekli'].std(ddof=1):.4f}, "
      f"skew={stats.skew(ana['olcekli']):.4f}, kurt={stats.kurtosis(ana['olcekli'], fisher=False):.4f}, "
      f"t-fit df={df_mle_tr:.2f}, scale={scale_tr:.4f}")
# Büyük gece günlerinde r/sigma std vs sakin gece günlerinde r/sigma std
z_buyuk = (r_real / f["sigma"])[d["buyuk"] & f["sigma"].notna()]
z_sakin = (r_real / f["sigma"])[~d["buyuk"] & f["sigma"].notna()]
z_islem_brut = ana["olcekli_brut"]
print(f"Gerçek r/sigma std: büyük geceler={z_buyuk.std(ddof=1):.4f} (n={len(z_buyuk)}), "
      f"sakin geceler={z_sakin.std(ddof=1):.4f} (n={len(z_sakin)}), "
      f"işlem günleri={z_islem_brut.std(ddof=1):.4f} (n={len(z_islem_brut)})")

# 2. sentetik.py birebir tekrarı + teşhis metrikleri
gercek_sigma = f["sigma"].bfill().to_numpy()
yon = d["yon"].where(d["buyuk"], 0)
is_gunu = (yon != 0).to_numpy()
mal_arr = (((f["sp_gir"] + f["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / f["giris"]).to_numpy()

rng = np.random.default_rng(11)
R = 1500
print("\nsentetik.py birebir tekrarı (seed=11, R=1500):")
for sr in (0.0, 0.5, 1.0):
    gec, sh, std_olc_list, eff_n_list, sh_latent_list = 0, [], [], [], []
    for _ in range(R):
        g = f.copy()
        gur = rng.standard_t(4, len(g)) / np.sqrt(2)
        r = gercek_sigma * gur
        if sr:
            r = r + np.where(is_gunu, yon.to_numpy() * (sr / np.sqrt(is_gunu.sum() / yil) * gercek_sigma + mal_arr), 0)
        else:
            r = r + np.where(is_gunu, yon.to_numpy() * mal_arr, 0)
        g["cikis"] = g["giris"] * np.exp(r)
        g["sigma"] = np.sqrt((pd.Series(r, index=g.index) ** 2).rolling(20).mean()).shift(1)
        gt = A.getiriler(d, g, yon)
        k = A.karar(gt["olcekli"], yil)
        gec += k["gecti"]
        sh.append(k["sharpe_yil"])
        std_olc_list.append(gt["olcekli"].std(ddof=1))
        eff_n_list.append(k["etkin_n"])
        # Gerçek sigma ile bölünseydi (latent Sharpe)
        m_tr = is_gunu & g["sigma"].notna().to_numpy()
        lat = (yon.to_numpy()[m_tr] * r[m_tr] - mal_arr[m_tr]) / gercek_sigma[m_tr]
        sh_latent_list.append(istatistik.sharpe(lat) * np.sqrt(len(lat) / yil))
    print(f"  SR={sr}: gecme={gec/R:.4f}, gerceklesen_SR={np.mean(sh):.4f}, latent_SR={np.mean(sh_latent_list):.4f}, "
          f"ort_std(olcekli)={np.mean(std_olc_list):.4f}, ort_etkin_n={np.mean(eff_n_list):.2f}, n={k['n']}")

# 3. Teşhis: sentetik.py'deki etkiyi gerçek ölçekli SR=1.0 verecek şekilde + normal/t(5)/t(6) + tek ısınma karşılaştırması
print("\nsentetik.py duyarlılık teşhisleri (R=1500, seed=11):")
for ad_s, df_t, kalibre_carpan in [
    ("t(4), verilen=1.0 (mevcut)", 4, 1.0),
    ("t(4), gerçekleşen SR=1.0 olacak girdi (~1.053)", 4, 1.0 / 0.95),
    ("t(6), verilen=1.0 (gerçek kurt≈5'e yakın)", 6, 1.0),
    ("normal, verilen=1.0", None, 1.0),
]:
    rng2 = np.random.default_rng(11)
    gec, sh, stds = 0, [], []
    sr_in = 1.0 * kalibre_carpan
    for _ in range(R):
        g = f.copy()
        if df_t is None:
            gur = rng2.standard_normal(len(g))
        else:
            gur = rng2.standard_t(df_t, len(g)) / np.sqrt(df_t / (df_t - 2))
        r = gercek_sigma * gur + np.where(is_gunu, yon.to_numpy() * (sr_in / np.sqrt(is_gunu.sum() / yil) * gercek_sigma + mal_arr), 0)
        g["cikis"] = g["giris"] * np.exp(r)
        g["sigma"] = np.sqrt((pd.Series(r, index=g.index) ** 2).rolling(20).mean()).shift(1)
        gt = A.getiriler(d, g, yon)
        k = A.karar(gt["olcekli"], yil)
        gec += k["gecti"]; sh.append(k["sharpe_yil"]); stds.append(gt["olcekli"].std(ddof=1))
    print(f"  {ad_s:48s}: gecme={gec/R:.4f}, ort_SR={np.mean(sh):.4f}, ort_std(olc)={np.mean(stds):.4f}")

# === B. KARŞILAŞTIRMA, DOZ, PLATO VE RAPOR METRİKLERİNİN DENETİMİ ===
print("\n=== B. Karşılaştırma, Doz, Plato ve Rapor Metrikleri Denetimi ===")
# Başabaş kayma: ölçekli vs ham net
bb_olcekli = A.ek_kayma(ana, yil, 0.0)
bb_ham_net = ana["net"].mean() * 1e4
kayma_05 = A.ek_kayma(ana, yil, 0.5)
print(f"Başabaş kayma (ek_kayma, ölçekli ort=0): {bb_olcekli:.4f} bp | ham net ort=0: {bb_ham_net:.4f} bp | 0,5 kayması: {kayma_05:.4f} bp")

# Dairesel permütasyon: brüt vs net
m_p = d["buyuk"] & f["sigma"].notna()
p_brut = istatistik.permutasyon_testi((np.log(f["cikis"] / f["giris"]) / f["sigma"])[m_p], d["yon"][m_p], n_perm=5000, seed=1)
print(f"Dairesel permütasyon (brüt, ölçekli, seed=1): p={p_brut['p']:.4f}, ist={p_brut['istatistik']:.5f}, null_ort={p_brut['null_ort']:.5f}")

# Karşılaştırmalar ve geri dönenler
sakin = A.getiriler(d, f, d["yon"].where(~d["buyuk"], 0))
ilk = np.sign(d["p1000"] - d["p0930"]).astype(int)
gecmeyen = d["buyuk"] & (d["ust_dk"] == 0) & (d["alt_dk"] == 0)
mom = A.getiriler(d, f, ilk.where(gecmeyen, 0))
don = pd.Series(np.where(d["ust_dk"] >= 15, 1, -1), index=d.index)
geri_don = A.getiriler(d, f, don.where(d["buyuk"] & d["geri_donen"], 0))
print(f"Karşılaştırma n'leri: ana={len(ana)}, sakin={len(sakin)}, mom(gecmeyen)={len(mom)}, geri_donen={len(geri_don)}")
print(f"  geri_donen toplam d içinde={int((d['buyuk'] & d['geri_donen']).sum())}, sigma.notna ile={len(geri_don)} (çift ısınmadan düşen={int((d['buyuk'] & d['geri_donen'] & f['sigma'].isna()).sum())})")
print(f"  sakin toplam d içinde={int((~d['buyuk'] & (d['yon'] != 0)).sum())}, sigma.notna ile={len(sakin)} (düşen={int((~d['buyuk'] & (d['yon'] != 0) & f['sigma'].isna()).sum())})")
print(f"  gecmeyen toplam={int(gecmeyen.sum())}, ilk==0 olan={int((gecmeyen & (ilk == 0)).sum())}, sigma NaN olan={int((gecmeyen & f['sigma'].isna()).sum())}")
print(f"  ust_dk>=15 VE alt_dk>=15 aynı anda olan gün: {int(((d['ust_dk'] >= 15) & (d['alt_dk'] >= 15)).sum())}")

# gecmeyen: kapanışla hiç geçmeyen vs bar high/low ile hiç geçmeyen
gr = {k: v.sort_index() for k, v in b[["high", "low", "kontrat"]].groupby("kontrat")}
wick_gecen = 0
for g_d in d.index[gecmeyen]:
    z = gr[d.loc[g_d, "kontrat"]]
    t930 = zaman.yerel_ani_utc([g_d], "09:30", G.NY)[0]
    t10 = zaman.yerel_ani_utc([g_d], "10:00", G.NY)[0]
    w = z[(z.index >= t930) & (z.index < t10)]
    if (w["high"].max() > d.loc[g_d, "tepe"]) or (w["low"].min() < d.loc[g_d, "dip"]):
        wick_gecen += 1
print(f"  gecmeyen ({int(gecmeyen.sum())} gün) içinde high/low fitiliyle sınırı geçen gün: {wick_gecen}")

# DOZ 1: grup bazlı std kontrolü ("Gruplar kendi oynaklıklarına bölünerek")
tum = A.getiriler(d, f, d["yon"])
oran = d["oran"].reindex(tum.index)
g_d1 = pd.qcut(oran, 3, labels=["küçük", "orta", "büyük"])
print("\nDOZ 1 ayrıntılı (kendi oynaklıklarına bölünme kontrolü):")
for c in g_d1.cat.categories:
    sub = tum[g_d1 == c]
    print(f"  {c:6s}: n={len(sub)}, net_bp={sub['net'].mean()*1e4:+.2f}, std_net_bp={sub['net'].std(ddof=1)*1e4:.2f}, "
          f"grup_SR(net)={istatistik.sharpe(sub['net']):+.4f}, olcekli_ort={sub['olcekli'].mean():+.4f}, "
          f"std_olc={sub['olcekli'].std(ddof=1):.4f}, grup_SR(olc)={istatistik.sharpe(sub['olcekli']):+.4f}")

# DOZ 2: tipik==0 veya NaN, p_ort sınır içinde olanlar
tipik = np.log(d["p1000"] / d["p0930"]).abs().rolling(20).median().shift(1)
sinir = pd.Series(np.where(d["yon"] == 1, d["tepe"], d["dip"]), index=d.index)
tip = d["tip"].reindex(ana.index)
print(f"\nDOZ 2 kontrolleri: tipik==0 sayısı={int((tipik == 0).sum())}, ana içinde tipik NaN={int(tipik.reindex(ana.index).isna().sum())}")
for ad_u, fy in (("10:00 fiyatı", d["p1000"]), ("30 dk ortalaması", d["p_ort"])):
    u = (np.log(fy / sinir) * d["yon"] / tipik).reindex(ana.index)
    print(f"  {ad_u}: negatif uzaklık (sınır içinde) sayısı={int((u < 0).sum())}, min={u.min():.3f}, max={u.max():.3f}")
    for a in ("kabul", "ret"):
        z_a = ana[tip == a]
        w_a = pd.qcut(u[tip == a].dropna(), 3, labels=["yakın", "orta", "uzak"])
        vals = [f"{c}:{z_a.loc[w_a.index[w_a == c], 'olcekli'].mean():+.3f}(n={int((w_a == c).sum())})" for c in w_a.cat.categories]
        print(f"    {a:5s}: " + ", ".join(vals))

# PLATO: n=40, 60'ta yil paydası etkisi
print("\nPLATO kontrolleri (n=10,20,40,60; q=0.50):")
for n_p in (10, 20, 40, 60):
    e = d["gece"].abs().rolling(n_p).quantile(0.5).shift(1)
    t_p = A.getiriler(d, f, d["yon"].where(d["gece"].abs() > e, 0))
    gecerli_gun = int((e.notna() & f["sigma"].notna()).sum())
    sr_kod = A.karar(t_p["olcekli"], yil)["sharpe_yil"]
    sr_etkin_yil = A.karar(t_p["olcekli"], gecerli_gun / A.GUN_YIL)["sharpe_yil"]
    print(f"  n={n_p:2d}: işlem={len(t_p)}, geçerli_gün={gecerli_gun}/1724, SR(yil=6.87)={sr_kod:.3f}, SR(gerçek_yil={gecerli_gun/251:.2f})={sr_etkin_yil:.3f}")

# === C. ÖN KAYIT KENAR DURUMLARI ===
print("\n=== C. Ön Kayıt Kenar Durumları ===")
# 1. Yarım günlerin gece eşiğine etkisi
print(f"2019-2025 yarım gün sayısı: {int((dur == 'yarim').sum())}")
# 2. gece == 0 olan gün sayısı
print(f"d içinde gece == 0 olan gün: {int((d['gece'] == 0).sum())}, bunlardan yon != 0: {int(((d['gece'] == 0) & (d['yon'] != 0)).sum())}")
# 3. Maliyet formülü: çıkış spread'i giris yerine cikis'a bölünseydi fark
mal_kod = ((f["sp_gir"] + f["sp_cik"]) / 2 + A.UCRET_TICK) * A.TICK / f["giris"]
mal_ayri = (f["sp_gir"] / 2 + A.UCRET_TICK / 2) * A.TICK / f["giris"] + (f["sp_cik"] / 2 + A.UCRET_TICK / 2) * A.TICK / f["cikis"]
m_ana = d["buyuk"] & (d["yon"] != 0) & f["sigma"].notna()
brut_ana = d.loc[m_ana, "yon"] * np.log(f.loc[m_ana, "cikis"] / f.loc[m_ana, "giris"])
olc_ayri = (brut_ana - mal_ayri[m_ana]) / f.loc[m_ana, "sigma"]
print(f"Çıkış maliyeti cikis fiyatına bölünseydi: max maliyet farkı={(mal_kod[m_ana]-mal_ayri[m_ana]).abs().max()*1e4:.5f} bp, "
      f"z farkı={A.karar(olc_ayri, yil)['z'] - A.karar(ana['olcekli'], yil)['z']:+.6f}")

# 4. Yarım günden sonraki günlerde 12:59 kapanışı (13:00 tam kapanış) vs 13:00 bar kapanışı (13:01) farkı
yarim_sonrasi = d[d["onceki"].map(lambda x: dur.get(x, "acik") == "yarim")]
print(f"d içinde önceki günü yarım gün olan gün sayısı: {len(yarim_sonrasi)}, bunlardan D007 işlem günü: {int(yarim_sonrasi.index.isin(ana.index).sum())}")
for g_y in yarim_sonrasi.index[yarim_sonrasi.index.isin(ana.index)]:
    print(f"  Yarım gün sonrası D007 işlemi: {g_y}, onceki={d.loc[g_y, 'onceki']}, oran={d.loc[g_y, 'oran']:.3f}, yon={d.loc[g_y, 'yon']}")

# 5. Çift ısınma düzeltilince yil = 1724/251 vs mevcut 266 işlemde gerçek aktif süre = 1704/251
print(f"\nSüre paydası kontrolü:")
print(f"  Mevcut 266 işlem, yil=1724/251 ({1724/251:.4f}): sharpe_yil={A.karar(ana['olcekli'], 1724/251)['sharpe_yil']:.4f}")
print(f"  Mevcut 266 işlem, yil=1704/251 ({1704/251:.4f}): sharpe_yil={A.karar(ana['olcekli'], 1704/251)['sharpe_yil']:.4f}")
