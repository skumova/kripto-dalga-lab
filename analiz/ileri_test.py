"""Geçmiş anlık taramaları (git geçmişindeki sonuc/anlik_tum.csv sürümleri) okuyup liste kurallarının ileri getirisini ölçer.
Kullanım: git fetch --unshallow (gerekirse); python analiz/ileri_test.py [ufuk_saat=16]"""
import subprocess, io, sys, pandas as pd, numpy as np
UFUK = float(sys.argv[1]) if len(sys.argv) > 1 else 16
rows = subprocess.run(["git", "log", "--format=%h %cI", "origin/main", "--", "sonuc/anlik_tum.csv"], capture_output=True, text=True).stdout.split("\n")
dfs = []
for r in rows:
    if not r.strip(): continue
    h, t = r.split()
    d = pd.read_csv(io.StringIO(subprocess.run(["git", "show", f"{h}:sonuc/anlik_tum.csv"], capture_output=True, text=True).stdout)); d["ts"] = pd.Timestamp(t).tz_convert("UTC"); dfs.append(d)
A = pd.concat(dfs, ignore_index=True)
A = A[~(A.coin.str.fullmatch(r"[A-Z]{3,6}B") & ~A.coin.isin(["BNB", "ARB", "ORB", "COMB", "SUB", "CRB", "WLFIB"]) & (A.fiyat > 5))]
A = A.sort_values("ts").drop_duplicates(["coin", pd.Grouper(key="ts", freq="30min")] if False else ["coin", "ts"])
ts = sorted(A.ts.unique()); Pv = A.pivot_table(index="ts", columns="coin", values="fiyat")
out = []
for t in ts:
    fut = [u for u in ts if pd.Timedelta(hours=UFUK * 0.6) <= u - t <= pd.Timedelta(hours=UFUK * 1.6)]
    if not fut: continue
    u = min(fut, key=lambda u: abs((u - t) - pd.Timedelta(hours=UFUK)))
    x = A[A.ts == t].copy(); x["fwd"] = x.coin.map(Pv.loc[u] / Pv.loc[t] - 1); x = x.dropna(subset=["fwd"]); x["ex"] = x.fwd - x.fwd.median(); out.append(x)
D = pd.concat(out); D["di"] = D.pdi4 - D.mdi4; D["gun"] = D.ts.dt.floor("D")
bo = (D.coin != "BTC") & ((D.rsi1 > 80) | ((D.hacim4 >= 5) & (D.mum4 > 0))) & ((D.uzama_atr > 1.5) | (D.h24 > 0.1))
K = {"evren": D.coin != "", "momentum_lider": (D.yapi >= 3) & (D.rs7 >= 0.15) & (D.adx4 >= 30) & (D.di >= 20) & (D.rsi1 <= 78) & (D.hacim4 < 5) & (D.qv24 >= 5e6) & ~bo,
     "blowoff": bo, "plan_4H_tipi": (D.e4_20 > D.e4_50) & (D.fiyat > D.e4_50) & (D.adx4 > 25) & (D.pdi4 > D.mdi4) & (D.uzama_atr <= 1.5) & (D.rsi1 < 72),
     "plan_1H_tipi": (D.e1_20 > D.e1_50) & (D.adx1 > 25) & (D.pdi1 > D.mdi1) & (D.uzama1 <= 1.0) & (D.rsi1 < 72) & (D.fiyat > D.e4_50),
     "15m_geri_cekilme": (D.e1_20 > D.e1_50) & (D.e15_20 > D.e15_50) & D.uzama15.between(-0.5, 1.2) & D.rsi15.between(40, 66),
     "kesif_4H_kesisim": D.kesisim4 == True, "kesif_4H_hacim": (D.hacim4 >= 3) & (D.mum4 > 0), "24s_hacim_patlamasi": D.hacim_k >= 3}
# ---- 🧪 Alternatif taramalar (21.12): ana liste plan_4H; bunlar ileri testte izlenir, kanıt birikirse terfi eder
p4 = K["plan_4H_tipi"]; ev_h24 = D.groupby("ts").h24.transform("median")
K.update({
    "alt_4H_derin_geri": p4 & (D.rsi1 < 45),                               # trend içinde derin geri çekilme
    "alt_4H_sakin_hacim": p4 & (D.hacim4 < 1),                             # geri çekilme düşük hacimle (sağlıklı)
    "alt_4H_gunluk_trend": p4 & (D.fiyat > D.d20) & D.rsiD.between(50, 68),  # 4H plan + günlük trend onayı
    "alt_sikisma": (D.adx4 < 18) & (D.fiyat > D.e4_50) & D.uzama_atr.between(-0.5, 0.5) & (D.hacim4 < 1),
    "alt_dayanikli": (D.h24 > ev_h24 + 0.03) & (ev_h24 < 0) & (D.yapi >= 2) & (D.hacim_k < 3),
    "alt_asiri_satim": (D.rsi4 < 30) & (D.rsiD > 40),
    **({"trn_rsi2_connors_4H": D.tv_rsi2_4H == True, "trn_zskor_dip_1H": D.tv_zskor_dip_1H == True, "trn_bb_alt_trendde_1H": D.tv_bb_alt_1H == True,
        "trn_taker_alim_1H": D.tv_taker_1H == True, "trn_dusuk_oynaklik": (D.groupby("ts").vol30.rank(pct=True) <= 0.1) & (D.r30 > 0),
        "trn_trend_dip_taker": ((D.tv_rsi2_4H == True) | (D.tv_zskor_dip_1H == True) | (D.tv_bb_alt_1H == True)) & (D.tv_taker_1H == True)} if "tv_rsi2_4H" in D.columns else {}),
    "alt_guclu_kapanis": (D.ust_kap4 >= 0.8) & (D.mum4 > 0) & D.hacim4.between(1.2, 3) & (D.rsi1 < 72),
})
print(f"tarama {D.ts.nunique()} · gözlem {len(D)} · coin {D.coin.nunique()} · ufuk ~{UFUK}s · {D.ts.min():%d.%m %H:%M} – {D.ts.max():%d.%m %H:%M} UTC")
R = []
for k, m in K.items():
    d = D[m & (D.qv24 >= 2e6)]
    if not len(d): continue
    R.append(dict(liste=k, n=len(d), coin=d.coin.nunique(), ort_ex=100 * d.ex.mean(), med_ex=100 * d.ex.median(), gecen=100 * (d.ex > 0).mean(), buyuk=100 * (d.fwd > 0.05).mean(), kotu=100 * (d.fwd < -0.05).mean(),
                  gunler=" / ".join(f"{v:+.1f}" for v in d.groupby("gun").ex.mean().mul(100))))
print(pd.DataFrame(R).round(1).to_string(index=False))

D["saat"] = (D.ts + pd.Timedelta(hours=3)).dt.hour
D["grup"] = np.where(D.saat.isin([1, 5, 9, 13, 17, 21]), "01/05/09/13/17/21", np.where(D.saat.isin([3, 7, 11, 15, 19, 23]), "4H_kapanis", "diger"))
print("\n== Tarama saati grubuna göre (evrenin ham ortalama ileri getirisi + listelerin evrene göre farkı)")
print("evren ham:", D.groupby("grup").fwd.mean().mul(100).round(2).to_dict(), "| gözlem:", D.groupby("grup").ts.nunique().to_dict())
for k in ["momentum_lider", "15m_geri_cekilme", "plan_1H_tipi", "plan_4H_tipi", "blowoff"]:
    d = D[K[k] & (D.qv24 >= 2e6)]
    print(k, d.groupby("grup").ex.agg(["size", "mean"]).assign(mean=lambda x: (x["mean"] * 100).round(2)).to_dict("index"))
