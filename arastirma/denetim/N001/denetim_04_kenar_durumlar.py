"""Denetim Betiği 4:
İki yönlü hata ve veri tuhaflığı taraması:
1. Yarım gün gecelerinin 20 günlük eşik hesabından dışlanması (gunler.py:62) -> z'ye etkisi.
2. Yarım gün kapanışı: 12:59 bar kapanışı (13:00 tam) vs 13:00 bar kapanışı (13:01) -> z'ye etkisi.
3. Gece hareketinde log getiri vs basit yüzde getiri -> fark var mı?
4. 16:00, 09:29, 09:59, 10:01, 15:30 barlarının eksik olduğu günler, devre kesici günleri.
5. TBBO yüksek spread (>10 tick) günleri ve 10 sn penceresindeki kotasyon sayısı (en az kaç?).
6. etkin_n iç hesabı (L, rho_1..rho_L) — hem 266 hem 268 işlem serisinde.
7. 2019/2020 dosya birleşim sınırı (2019-12-31 -> 2020-01-02) ve 2019-02-07 / 2019-02-12'nin
   ham veriden adım adım doğrulaması.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

GIRDI = Path("/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N001/girdi")
VERI = GIRDI / "veri" / "orneklem_ici"
sys.path.insert(0, str(GIRDI))
sys.path.insert(0, str(GIRDI / "girisim" / "kod"))

from cekirdek import istatistik, zaman
import gunler as G
import maliyet as M
import ana_test as A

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
d_kod = d_tam[~d_tam["eksik"] & d_tam["esik"].notna()].copy()

# f_kod ve f_tam (tek ısınma)
f_tam = M.giris_cikis(b, d_tam)
r_tam = np.log(f_tam["cikis"] / f_tam["giris"])
f_tam["sigma"] = np.sqrt((r_tam ** 2).rolling(M.SIGMA_N).mean()).shift(1)

f_kod = M.giris_cikis(b, d_kod)
r_kod = np.log(f_kod["cikis"] / f_kod["giris"])
f_kod["sigma"] = np.sqrt((r_kod ** 2).rolling(M.SIGMA_N).mean()).shift(1)

q = pd.read_parquet(VERI / "nq_tbbo_2018_2026.parquet", columns=["bid_px_00", "ask_px_00", "instrument_id"])
s_sp = M.gun_spread(q)
s_sp.index = [t.date() for t in pd.DatetimeIndex(s_sp.index)]
kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates("instrument_id")
ad = kim.set_index("instrument_id")["symbol"]
y_q = q.index.tz_convert(G.NY).tz_localize(None).normalize()
vd = ad.reindex(q["instrument_id"].groupby(y_q).agg("first")).values
vd_ser = pd.Series(vd, index=[t.date() for t in sorted(set(y_q))])

for df_f, df_d in ((f_kod, d_kod), (f_tam, d_tam)):
    df_f[["sp_gir", "sp_cik"]] = s_sp.reindex(df_f.index)
    ayni = vd_ser.reindex(df_f.index).values == df_d["kontrat"].str.split("_").str[0].values
    df_f.loc[~ayni, ["sp_gir", "sp_cik"]] = np.nan
    yil_ix = pd.Index([g.year for g in df_f.index])
    df_f["sp_gir"] = df_f["sp_gir"].fillna(df_f.groupby(yil_ix)["sp_gir"].transform("mean"))
    df_f["sp_cik"] = df_f["sp_cik"].fillna(df_f.groupby(yil_ix)["sp_cik"].transform("mean"))

yil_val = len(d_kod) / A.GUN_YIL
ana_kod = A.getiriler(d_kod, f_kod, d_kod["yon"].where(d_kod["buyuk"], 0))
z_baz = A.karar(ana_kod["olcekli"], yil_val)["z"]
print(f"Baz z (D007): {z_baz:.6f}")

# 1. Yarım günlerin geceleri de 20 günlük eşiğe katılsaydı?
print("\n=== 1. Yarım gün geceleri 20 günlük eşiğe dahil edilseydi ===")
gunler_ay = [g for g in dur.index if dur[g] in ("acik", "yarim")]
gr = {k: v.sort_index() for k, v in b[["open", "high", "low", "close", "volume", "kontrat"]].groupby("kontrat")}
gece_tum = {}
for onceki, g in zip(gunler_ay[:-1], gunler_ay[1:]):
    k = gr[akt[g]]
    ix = k.index
    t_kap = zaman.yerel_ani_utc([onceki], "16:00" if dur[onceki] == "acik" else "13:00", G.NY)[0]
    t930 = zaman.yerel_ani_utc([g], "09:30", G.NY)[0]
    i_kap, i930 = ix.searchsorted([t_kap, t930])
    j = i_kap if i_kap < len(ix) and ix[i_kap] == t_kap else i_kap - 1
    gece_tum[g] = float(np.log(k["close"].iat[i930 - 1] / k["close"].iat[j]))
gece_tum_s = pd.Series(gece_tum)
esik_yarimli = gece_tum_s.abs().rolling(G.GECE_N).median().shift(1)
buyuk_yarimli = (d_kod["gece"].abs() > esik_yarimli.reindex(d_kod.index))
fark_yg = d_kod.index[buyuk_yarimli != d_kod["buyuk"]]
fark_yg_islem = [g for g in fark_yg if d_kod.loc[g, "yon"] != 0 and pd.notna(f_kod.loc[g, "sigma"])]
print(f"buyuk değişen gün: {len(fark_yg)}, bunlardan işlem günü (yon!=0 & sigma var): {len(fark_yg_islem)} -> {fark_yg_islem}")
ana_yg = A.getiriler(d_kod, f_kod, d_kod["yon"].where(buyuk_yarimli, 0))
k_yg = A.karar(ana_yg["olcekli"], yil_val)
print(f"  Yarım gün geceleri eşiğe dahil (mevcut f_kod ile): n={k_yg['n']}, z={k_yg['z']:.6f} (fark={k_yg['z']-z_baz:+.6f})")
# Hem tek ısınma hem yarım gün geceleri birlikte?
ana_yg_tek = A.getiriler(d_kod, f_tam.reindex(d_kod.index), d_kod["yon"].where(buyuk_yarimli, 0))
k_yg_tek = A.karar(ana_yg_tek["olcekli"], yil_val)
print(f"  Tek ısınma + yarım gün geceleri eşiğe dahil: n={k_yg_tek['n']}, z={k_yg_tek['z']:.6f}")

# 2. Yarım gün resmî kapanışı: 12:59 bar kapanışı (13:00:00) vs 13:00 bar kapanışı (13:01:00)
print("\n=== 2. Yarım gün kapanışı: 12:59 barı (13:00 tam) vs 13:00 barı (13:01) ===")
d_1259 = d_tam.copy()
for g in d_1259.index:
    onc = d_1259.loc[g, "onceki"]
    if dur[onc] == "yarim":
        k = gr[d_1259.loc[g, "kontrat"]]
        t1259 = zaman.yerel_ani_utc([onc], "12:59", G.NY)[0]
        i = k.index.searchsorted(t1259)
        j = i if i < len(k.index) and k.index[i] == t1259 else i - 1
        d_1259.loc[g, "p1601"] = float(k["close"].iat[j])
d_1259["gece"] = np.log(d_1259["p0930"] / d_1259["p1601"])
d_1259["esik"] = d_1259["gece"].abs().rolling(G.GECE_N).median().shift(1)
d_1259["buyuk"] = (d_1259["gece"].abs() / d_1259["esik"]) > 1
d_1259_k = d_1259.reindex(d_kod.index)
fark_1259 = d_kod.index[d_1259_k["buyuk"] != d_kod["buyuk"]]
fark_1259_islem = [g for g in fark_1259 if d_kod.loc[g, "yon"] != 0 and pd.notna(f_kod.loc[g, "sigma"])]
print(f"buyuk değişen gün: {len(fark_1259)} ({list(fark_1259)}), işlem günü olan: {fark_1259_islem}")
ana_1259 = A.getiriler(d_1259_k, f_kod, d_1259_k["yon"].where(d_1259_k["buyuk"], 0))
print(f"  12:59 kapanışıyla z={A.karar(ana_1259['olcekli'], yil_val)['z']:.6f} (fark={A.karar(ana_1259['olcekli'], yil_val)['z']-z_baz:+.6f})")

# 3. Gece hareketi: log getiri vs basit yüzde getiri vs puan değişimi
print("\n=== 3. Gece hareketi birimi (log vs basit yüzde) ===")
gece_basit = d_tam["p0930"] / d_tam["p1601"] - 1.0
esik_basit = gece_basit.abs().rolling(G.GECE_N).median().shift(1)
buyuk_basit = (gece_basit.abs() > esik_basit).reindex(d_kod.index)
fark_basit = d_kod.index[buyuk_basit != d_kod["buyuk"]]
fark_basit_islem = [g for g in fark_basit if d_kod.loc[g, "yon"] != 0 and pd.notna(f_kod.loc[g, "sigma"])]
print(f"Log vs basit yüzde: buyuk değişen gün={len(fark_basit)}, işlem günü={fark_basit_islem}")

# 4. Eksik bar kontrolleri (16:00, 09:29, 09:59, 10:01, 15:30)
print("\n=== 4. Dakika barı eksiklikleri (tüm 1744 tam açık gün) ===")
eksikler = {k: [] for k in ("p1601_tam", "09:29", "09:59", "10:01", "15:30")}
for g, row in d_tam.iterrows():
    ix = gr[row["kontrat"]].index
    onc = row["onceki"]
    t_kap = zaman.yerel_ani_utc([onc], "16:00" if dur[onc] == "acik" else "13:00", G.NY)[0]
    if t_kap not in ix:
        eksikler["p1601_tam"].append((str(g), str(onc), row["kontrat"]))
    for s in ("09:29", "09:59", "10:01", "15:30"):
        t = zaman.yerel_ani_utc([g], s, G.NY)[0]
        if t not in ix:
            eksikler[s].append(str(g))
for k_ad, lst in eksikler.items():
    print(f"  {k_ad:10s} eksik sayısı: {len(lst)} -> {lst[:10]}")

# Sınır eşitlikleri (p1000 == tepe veya p1000 == dip)
print(f"  p1000 == tepe gün sayısı: {int((d_kod['p1000'] == d_kod['tepe']).sum())}, p1000 == dip: {int((d_kod['p1000'] == d_kod['dip']).sum())}")

# 5. TBBO yüksek spread ve az kotasyon kontrolü
print("\n=== 5. TBBO Spread Tuhaflıkları ===")
y_q_tz = q.index.tz_convert(G.NY)
sn_q = np.asarray(y_q_tz.hour * 3600 + y_q_tz.minute * 60 + y_q_tz.second)
gun_q = y_q_tz.date
for ad_w, t0 in (("giris 10:01", 36060), ("cikis 15:30", 55800)):
    m = (sn_q >= t0) & (sn_q < t0 + 10)
    w = q[m]
    g_w = gun_q[m]
    sp_w = (w["ask_px_00"] - w["bid_px_00"]) / M.TICK
    grp = sp_w.groupby(g_w).agg(n="size", p90=lambda x: x.quantile(0.9), mx="max")
    print(f"  {ad_w}: gün={len(grp)}, min kotasyon/10sn={int(grp['n'].min())} (gün: {grp['n'].idxmin()}), "
          f"p90>10 tick gün={int((grp['p90'] > 10).sum())}")
    buyuk_sp = grp[grp["p90"] > 10]
    if len(buyuk_sp):
        for g_s, r_s in buyuk_sp.iterrows():
            is_tr = g_s in ana_kod.index
            print(f"    {g_s}: n={int(r_s['n'])}, p90={r_s['p90']:.2f}, max={r_s['mx']:.2f}, D007_islem={is_tr}")

# 6. etkin_n iç hesabı (266 ve 268)
print("\n=== 6. etkin_n İç Hesabı ===")
ana_268 = A.getiriler(d_kod, f_tam.reindex(d_kod.index), d_kod["yon"].where(d_kod["buyuk"], 0))
for ad_e, arr in (("D007 (n=266)", ana_kod["olcekli"].to_numpy()), ("Tek ısınma (n=268)", ana_268["olcekli"].to_numpy())):
    n = len(arr)
    x = arr - arr.mean()
    v = np.dot(x, x) / n
    nw = int(np.floor(4 * (n / 100) ** (2 / 9)))
    rho1 = float(np.clip(np.dot(x[:-1], x[1:]) / np.dot(x, x), -0.97, 0.97))
    alfa = 4 * rho1 ** 2 / ((1 - rho1) ** 2 * (1 + rho1) ** 2)
    andrews = int(np.ceil(1.1447 * (alfa * n) ** (1 / 3)))
    L = max(nw, andrews)
    rhos = [float(np.dot(x[:-k], x[k:]) / n / v) for k in range(1, L + 1)]
    toplam = sum((1 - k / (L + 1)) * rhos[k - 1] for k in range(1, L + 1))
    print(f"  {ad_e}: nw={nw}, andrews={andrews}, L={L}, rhos={[round(r, 4) for r in rhos]}, 1+2*toplam={1+2*toplam:.4f}, etkin_n={istatistik.etkin_n(arr):.4f}")

# 7. 2019/2020 sınır günü ve 2019-02-07 / 2019-02-12 ayrıntılı doğrulama
print("\n=== 7. 2020-01-02 Sınır Günü ve Düşen 2 İşlem Günü Ayrıntıları ===")
for g_chk in (pd.Timestamp("2019-02-07").date(), pd.Timestamp("2019-02-12").date(), pd.Timestamp("2020-01-02").date()):
    rd = d_tam.loc[g_chk]
    rf = f_tam.loc[g_chk]
    print(f"  {g_chk}: onceki={rd['onceki']}, kontrat={rd['kontrat']}, p1601={rd['p1601']}, p0930={rd['p0930']}, "
          f"gece_bp={rd['gece']*1e4:+.2f}, esik_bp={rd['esik']*1e4:.2f}, buyuk={rd['buyuk']}, "
          f"tepe={rd['tepe']}, dip={rd['dip']}, ust_dk={rd['ust_dk']}, alt_dk={rd['alt_dk']}, p1000={rd['p1000']}, "
          f"yon={rd['yon']}, tip={rd['tip']}, giris={rf['giris']}, cikis={rf['cikis']}, sigma_bp={rf['sigma']*1e4:.2f}, "
          f"sp=({rf['sp_gir']:.2f}, {rf['sp_cik']:.2f})")
