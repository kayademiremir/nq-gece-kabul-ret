"""Denetim Betiği 2:
(A) Rastgele 25 işlem günü + kenar günlerin (DST, roll, yarım gün sonrası, devre kesici)
    girisim/kod modüllerini KULLANMADAN ham veriden bağımsız yeniden hesabı ve D007.parquet ile kıyas.
(B) Ham veri (OHLCV, definition, TBBO) tuhaflık ve kenar durum kontrolleri.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

GIRDI = Path("/home/kaya/.cache/trade_denetim/ABD_Endeks_01_GeceKabulRet_N001/girdi")
VERI = GIRDI / "veri" / "orneklem_ici"
TZ_NY = ZoneInfo("America/New_York")
TZ_LON = ZoneInfo("Europe/London")
TZ_UTC = ZoneInfo("UTC")

TICK = 0.25
UCRET_TICK = 3.8

# 1. Ham verileri oku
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
nyse = pd.read_csv(GIRDI / "cekirdek" / "takvimler" / "NYSE.csv", dtype=str, comment="#").fillna("")
nyse["tarih"] = pd.to_datetime(nyse["tarih"]).dt.date
nyse_map = dict(zip(nyse["tarih"], nyse["durum"]))
d007 = pd.read_parquet(GIRDI / "girisim" / "seriler" / "D007.parquet")
d007_idx = d007.copy()
d007_idx.index = pd.to_datetime(d007_idx.index).date

print("=== B. Ham Veri Kontrolleri ===")
# Sembol formatları
tum_sembol = sorted(ham["symbol"].astype(str).unique())
tiresiz = [s for s in tum_sembol if "-" not in s]
tireli = [s for s in tum_sembol if "-" in s]
print(f"OHLCV benzersiz sembol: toplam={len(tum_sembol)}, tiresiz={len(tiresiz)}, tireli={len(tireli)}")
print("Tiresiz semboller:", tiresiz)
# instrument_class dağılımı tanım dosyasında
print("Tanım instrument_class değerleri:", tan["instrument_class"].value_counts().to_dict())
f_sembol = set(tan.loc[tan["instrument_class"] == "F", "raw_symbol"].astype(str))
tiresiz_f_olmayan = set(tiresiz) - f_sembol
print("Tiresiz ama tanım'da instrument_class=='F' olmayan sembol:", tiresiz_f_olmayan)

# Düz vadeler ve vade tarihleri (bağımsız; 10 yıllık sembol tekrarını NQZ9_2019-12 gibi ayırarak)
tan_f = tan[tan["instrument_class"].astype(str) == "F"].copy()
tan_f["expiration"] = pd.to_datetime(tan_f["expiration"], utc=True)
tan_f["raw_symbol"] = tan_f["raw_symbol"].astype(str)
vade_say = tan_f.groupby("raw_symbol")["expiration"].apply(lambda s: s.dt.strftime("%Y-%m").nunique())
print("2019-2025 tanımında birden fazla yıl-ay'a sahip sembol:", vade_say[vade_say > 1].to_dict())
tan_f["vade_ay"] = tan_f["expiration"].dt.strftime("%Y-%m")
tan_f = tan_f.sort_values("expiration").drop_duplicates(["raw_symbol", "vade_ay"], keep="last")
tan_f["kontrat"] = tan_f["raw_symbol"] + "_" + tan_f["vade_ay"]
vade_son = tan_f.set_index("kontrat")["expiration"].sort_values()

# OHLCV düz vadeler: her bara vadesi bar zamanından sonraki (en yakın) kontratı ata
b = ham[~ham["symbol"].str.contains("-", regex=False)].copy()
b["symbol"] = b["symbol"].astype(str)
kontrat_arr = np.empty(len(b), dtype=object)
for sym, idx_grp in b.groupby("symbol").groups.items():
    sub_v = tan_f[tan_f["raw_symbol"] == sym].sort_values("expiration")
    exps = pd.DatetimeIndex(sub_v["expiration"])
    ts_grp = b.index.take(b.index.get_indexer_for(idx_grp)) if False else idx_grp
    # Pozisyon bazlı atama (yinelenen indeks güvenli)
b_reset = b.reset_index()
ts_col = b_reset.columns[0]
kontrat_arr = np.empty(len(b_reset), dtype=object)
for sym, gdf in b_reset.groupby("symbol", sort=False):
    sub_v = tan_f[tan_f["raw_symbol"] == sym].sort_values("expiration")
    exps = pd.DatetimeIndex(sub_v["expiration"])
    pos_v = exps.searchsorted(pd.DatetimeIndex(gdf[ts_col]) - pd.Timedelta(days=1))
    kontrat_arr[gdf.index.to_numpy()] = sub_v["kontrat"].to_numpy()[pos_v]
b["kontrat"] = kontrat_arr
# Seans tarihi (18:00 NY sonrası ertesi gün)
ts_ny = b.index.tz_convert(TZ_NY)
seans_saniye = ts_ny.hour * 3600 + ts_ny.minute * 60 + ts_ny.second
seans_tarih = (ts_ny.tz_localize(None).normalize() + pd.to_timedelta((seans_saniye >= 18 * 3600).astype(int), unit="D")).date
b["seans"] = seans_tarih

# Aktif kontrat (bağımsız hacim kuralı)
piv = b.groupby(["seans", "kontrat"])["volume"].sum().unstack(fill_value=0).sort_index()
vade_seans = {}
for kon, exp_ts in vade_son.items():
    exp_ny = exp_ts.tz_convert(TZ_NY)
    d_exp = exp_ny.date() + (dt.timedelta(days=1) if exp_ny.hour >= 18 else dt.timedelta(0))
    vade_seans[kon] = d_exp
sira = [kon for kon in vade_son.index if kon in piv.columns]

aktif_map = {}
cur = None
seans_list = list(piv.index)
for idx_s, g in enumerate(seans_list):
    sonraki = [c for c in (sira if cur is None else sira[sira.index(cur) + 1:]) if vade_seans[c] > g]
    if cur is None:
        cur = sonraki[0]
    elif sonraki:
        prev_h = piv.loc[seans_list[idx_s - 1]]
        aday = max(sonraki, key=lambda c: prev_h.get(c, 0))
        if vade_seans[cur] <= g or prev_h.get(aday, 0) > prev_h.get(cur, 0):
            cur = aday
    aktif_map[g] = cur

# Roll günlerini yazdır
roll_gunler = []
prev_k = None
for g in seans_list:
    if prev_k is not None and aktif_map[g] != prev_k:
        roll_gunler.append((g, prev_k, aktif_map[g]))
    prev_k = aktif_map[g]
print(f"Toplam roll sayısı (2019-2025): {len(roll_gunler)}")
print("Roll örnekleri (ilk 8):", [(str(g), a, c) for g, a, c in roll_gunler[:8]])
# Tatil gününe denk gelen seanslarda roll oldu mu?
tatil_roll = [(str(g), nyse_map.get(g, "acik"), a, c) for g, a, c in roll_gunler if g in nyse_map]
print("NYSE tatil/yarım güne denk gelen roll:", tatil_roll)

# İş günleri (2019-01-02 .. 2025-12-31)
is_gunleri = [x.date() for x in pd.bdate_range("2019-01-02", "2025-12-31")]
durum = {g: ("kapali" if nyse_map.get(g) == "kapali" else ("yarim" if nyse_map.get(g) == "erken_kapanis" else "acik"))
         for g in is_gunleri}
acik_ve_yarim = [g for g in is_gunleri if durum[g] in ("acik", "yarim")]

# Kontrata göre grupla
gr = {kon: df.sort_index() for kon, df in b.groupby("kontrat")}

def yerel_utc(g: dt.date, saat: int, dk: int, tz: ZoneInfo) -> pd.Timestamp:
    return pd.Timestamp(dt.datetime(g.year, g.month, g.day, saat, dk, tzinfo=tz)).tz_convert(TZ_UTC)

# Tüm tam açık günler için temel gece + 10:01-15:30 değerleri (bağımsız)
onceki_map = {}
for onc, g in zip(acik_ve_yarim[:-1], acik_ve_yarim[1:]):
    if durum[g] == "acik":
        onceki_map[g] = onc

# Kenar durum kontrolü: 16:00 / 13:00 barı eksik günler, yarım gün kapanış barları
eksik_kap = []
yarim_sonrasi_gunler = []
for g, onc in onceki_map.items():
    k = gr[aktif_map[g]]
    h_kap = 16 if durum[onc] == "acik" else 13
    t_kap = yerel_utc(onc, h_kap, 0, TZ_NY)
    if t_kap not in k.index:
        eksik_kap.append((str(g), str(onc), durum[onc], aktif_map[g]))
    if durum[onc] == "yarim":
        # Yarım günde 12:59, 13:00, 13:14, 13:15 barları var mı?
        t1259 = yerel_utc(onc, 12, 59, TZ_NY)
        t1300 = yerel_utc(onc, 13, 0, TZ_NY)
        t1314 = yerel_utc(onc, 13, 14, TZ_NY)
        t1315 = yerel_utc(onc, 13, 15, TZ_NY)
        yarim_sonrasi_gunler.append((
            str(g), str(onc),
            t1259 in k.index, t1300 in k.index, t1314 in k.index, t1315 in k.index,
            float(k.loc[t1259, "close"]) if t1259 in k.index else np.nan,
            float(k.loc[t1300, "close"]) if t1300 in k.index else np.nan,
        ))
print(f"Önceki gün 16:00/13:00 barı aktif kontratta eksik gün sayısı: {len(eksik_kap)} -> {eksik_kap[:10]}")
print(f"Yarım gün sonrası gün sayısı: {len(yarim_sonrasi_gunler)} (ilk 5):")
for row in yarim_sonrasi_gunler[:5]:
    print(" ", row)

# TBBO kontrolleri
q = pd.read_parquet(VERI / "nq_tbbo_2018_2026.parquet", columns=["bid_px_00", "ask_px_00", "instrument_id", "symbol"])
print(f"\nTBBO satır: {len(q)}, semboller (örnek): {q['symbol'].unique()[:10]}")
y_q = q.index.tz_convert(TZ_NY)
sn_q = y_q.hour * 3600 + y_q.minute * 60 + y_q.second
gun_q = y_q.date
q_win = q[(sn_q >= 36060) & (sn_q < 36070) | ((sn_q >= 55800) & (sn_q < 55810))].copy()
q_win["gun"] = gun_q[(sn_q >= 36060) & (sn_q < 36070) | ((sn_q >= 55800) & (sn_q < 55810))]
q_win["sp"] = (q_win["ask_px_00"] - q_win["bid_px_00"]) / TICK
# Aynı gün içinde birden fazla instrument_id veya symbol var mı?
gun_nid = q.groupby(gun_q)["instrument_id"].nunique()
print(f"TBBO'da gün içinde >1 instrument_id olan gün sayısı: {int((gun_nid > 1).sum())}")
if (gun_nid > 1).sum() > 0:
    print("  Örnek günler:", gun_nid[gun_nid > 1].head(10).to_dict())
print(f"TBBO giriş/çıkış 10 sn penceresinde sp <= 0: {int((q_win['sp'] <= 0).sum())}, NaN: {int(q_win['sp'].isna().sum())}, max sp (tick): {q_win['sp'].max():.2f}")

# TBBO instrument_id -> OHLCV sembol eşlemesi tutarlı mı? (TBBO'nun kendi symbol sütunu vs OHLCV'den çekilen!)
kim = ham[~ham["symbol"].str.contains("-", regex=False)][["instrument_id", "symbol"]].drop_duplicates()
id_multi = kim.groupby("instrument_id")["symbol"].nunique()
print(f"OHLCV'de birden fazla sembole bağlı instrument_id: {int((id_multi > 1).sum())}")
# TBBO'daki symbol sütunu ne içeriyor? (NQ.v.0 gibi sürekli sembol mü yoksa NQH9 gibi vade mi?)
print("TBBO symbol unique sayısı:", q["symbol"].nunique(), "| örnekler:", list(q["symbol"].unique()[:8]))

# === A. RASTGELE 25 İŞLEM GÜNÜNÜN BAĞIMSIZ YENİDEN HESABI ===
print("\n=== A. Rastgele 25 İşlem Günü + DST / Roll Kenar Günlerinin Bağımsız Yeniden Hesabı ===")
# Tüm açık günlerin gece ve 10:01-15:30 getirilerini bağımsız hesapla (20 günlük kayan pencereler için gerekli)
tam_gunler = sorted(onceki_map.keys())
gece_s = {}
ret_ic = {}
giris_s = {}
cikis_s = {}
for g in tam_gunler:
    onc = onceki_map[g]
    k = gr[aktif_map[g]]
    ix = k.index
    t_kap = yerel_utc(onc, 16 if durum[onc] == "acik" else 13, 0, TZ_NY)
    t930 = yerel_utc(g, 9, 30, TZ_NY)
    t1001 = yerel_utc(g, 10, 1, TZ_NY)
    t1530 = yerel_utc(g, 15, 30, TZ_NY)
    t1700 = yerel_utc(g, 17, 0, TZ_NY)
    i_kap = ix.searchsorted(t_kap)
    j_kap = i_kap if i_kap < len(ix) and ix[i_kap] == t_kap else i_kap - 1
    p1601 = float(k["close"].iat[j_kap])
    i930 = ix.searchsorted(t930)
    p0930 = float(k["close"].iat[i930 - 1])
    gece_s[g] = float(np.log(p0930 / p1601))
    i_g = ix.searchsorted(t1001)
    i_c = ix.searchsorted(t1530)
    i_son = ix.searchsorted(t1700)
    p_g = float(k["open"].iat[i_g])
    p_c = float(k["open"].iat[i_c]) if i_c < i_son else float(k["close"].iat[i_son - 1])
    giris_s[g] = p_g
    cikis_s[g] = p_c
    ret_ic[g] = float(np.log(p_c / p_g))

gece_ser = pd.Series(gece_s)
ret_ic_ser = pd.Series(ret_ic)

# TBBO günlük 10sn p90 spread (bağımsız)
y_q_sn = sn_q
m_gir = (y_q_sn >= 36060) & (y_q_sn < 36070)
m_cik = (y_q_sn >= 55800) & (y_q_sn < 55810)
sp_gir_raw = ((q.loc[m_gir, "ask_px_00"] - q.loc[m_gir, "bid_px_00"]) / TICK).groupby(gun_q[m_gir]).quantile(0.9)
sp_cik_raw = ((q.loc[m_cik, "ask_px_00"] - q.loc[m_cik, "bid_px_00"]) / TICK).groupby(gun_q[m_cik]).quantile(0.9)
# TBBO vade eşlemesi
ad_map = kim.drop_duplicates("instrument_id").set_index("instrument_id")["symbol"].to_dict()
tbbo_first_id = q["instrument_id"].groupby(gun_q).first()
tbbo_sym = tbbo_first_id.map(ad_map)

# Rastgele 25 işlem günü seç (sabit tohum)
rng = np.random.default_rng(20261229)
tum_d007_gun = list(d007_idx.index)
sec_25 = sorted(rng.choice(len(tum_d007_gun), 25, replace=False))
sec_gunler = [tum_d007_gun[i] for i in sec_25]

# Ayrıca DST uyumsuz haftalara (Londra 08:00 != NY 03:00) denk gelen D007 işlem günlerini bul
dst_uyumsuz_islem = []
for g in tum_d007_gun:
    t_lon_ny = yerel_utc(g, 8, 0, TZ_LON).tz_convert(TZ_NY)
    if t_lon_ny.hour != 3:
        dst_uyumsuz_islem.append((g, t_lon_ny.strftime("%H:%M")))
print(f"D007'de Londra 08:00 != NY 03:00 olan (DST geçiş haftası) işlem günü: {len(dst_uyumsuz_islem)}")
print("  Günler:", [(str(g), s) for g, s in dst_uyumsuz_islem])

# Seçilen 25 rastgele + 5 DST geçiş günü (tekrarsız) üzerinde tam bağımsız doğrulama
test_gunler = sorted(set(sec_gunler) | {g for g, _ in dst_uyumsuz_islem[:5]})
print(f"\nDoğrulanan toplam gün: {len(test_gunler)} (25 rastgele + DST kenar günleri)")
print(f"{'Tarih':10s} {'Yön(B/D)':8s} {'Giriş':9s} {'Çıkış':9s} {'Sig_bp':7s} {'Mal_bp':6s} {'Net_bp(B/D)':16s} {'Ölç(B/D)':16s} {'Durum'}")

uyumsuz = 0
for g in test_gunler:
    pos = tam_gunler.index(g)
    k = gr[aktif_map[g]]
    # Önceki 20 gece medyanı
    esik_g = float(gece_ser.iloc[pos - 20:pos].abs().median())
    buyuk_g = abs(gece_ser.iloc[pos]) > esik_g
    # Londra 08:00 -> NY 09:30
    t_lon = yerel_utc(g, 8, 0, TZ_LON)
    t_930 = yerel_utc(g, 9, 30, TZ_NY)
    t_1000 = yerel_utc(g, 10, 0, TZ_NY)
    w_gece = k[(k.index >= t_lon) & (k.index < t_930)]
    tepe = float(w_gece["high"].max())
    dip = float(w_gece["low"].min())
    p0930 = float(k[k.index < t_930]["close"].iloc[-1])
    w_karar = k[(k.index >= t_930) & (k.index < t_1000)]["close"]
    tam_dk = pd.date_range(t_930, periods=30, freq="1min", tz=TZ_UTC)
    p_ser = w_karar.reindex(tam_dk).ffill().fillna(p0930)
    ust_dk = int((p_ser > tepe).sum())
    alt_dk = int((p_ser < dip).sum())
    p1000 = float(k[k.index < t_1000]["close"].iloc[-1])
    if ust_dk >= 15 and p1000 > tepe:
        yon_b = 1
    elif alt_dk >= 15 and p1000 < dip:
        yon_b = -1
    else:
        yon_b = 0
    if not buyuk_g:
        yon_b = 0

    # Sigma: önceki 20 tam açık günün 10:01-15:30 RMS
    sigma_b = float(np.sqrt((ret_ic_ser.iloc[pos - 20:pos] ** 2).mean()))
    # Spread: TBBO vade eşleşiyorsa doğrudan, değilse yıl ortalaması notu
    vade_es = (tbbo_sym.get(g) == aktif_map[g].split("_")[0])
    if vade_es and g in sp_gir_raw.index and g in sp_cik_raw.index:
        sg, sc = float(sp_gir_raw.loc[g]), float(sp_cik_raw.loc[g])
        sp_not = ""
    else:
        # Yıl ortalaması ile doldurulmuş (lookahead notu)
        yil_g = g.year
        # Aynı yıl ve vadesi eşleşen günlerin ortalaması
        ayni_yil_gun = [x for x in tam_gunler[20:] if x.year == yil_g and tbbo_sym.get(x) == aktif_map[x].split("_")[0]]
        sg = float(sp_gir_raw.reindex(ayni_yil_gun).mean())
        sc = float(sp_cik_raw.reindex(ayni_yil_gun).mean())
        sp_not = "SP_YIL_ORT"

    brut_b = yon_b * np.log(cikis_s[g] / giris_s[g])
    mal_b = ((sg + sc) / 2.0 + UCRET_TICK) * TICK / giris_s[g]
    net_b = brut_b - mal_b
    olc_b = net_b / sigma_b

    row_d = d007_idx.loc[g]
    fark_net = abs(net_b - float(row_d["net"]))
    fark_olc = abs(olc_b - float(row_d["olcekli"]))
    ok = (yon_b == int(row_d["yon"])) and (fark_net < 1e-12) and (fark_olc < 1e-12)
    if not ok:
        uyumsuz += 1
    dur_str = ("OK" if ok else f"FARK(net={fark_net:.2e},olc={fark_olc:.2e})") + (f" [{sp_not}]" if sp_not else "")
    print(f"{str(g):10s} {yon_b:+d}/{int(row_d['yon']):+d}    {giris_s[g]:9.2f} {cikis_s[g]:9.2f} {sigma_b*1e4:7.2f} {mal_b*1e4:6.2f} "
          f"{net_b*1e4:+7.2f}/{float(row_d['net'])*1e4:+7.2f} {olc_b:+7.4f}/{float(row_d['olcekli']):+7.4f} {dur_str}")

print(f"\nToplam uyumsuz gün: {uyumsuz} / {len(test_gunler)}")
