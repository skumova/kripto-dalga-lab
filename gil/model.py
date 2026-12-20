# GİL walk-forward model + değerlendirme
import numpy as np, pandas as pd, lightgbm as lgb
from gil.ozellik import OZELLIKLER
PIYASA = ["btc_r4", "btc_r24", "btc_r72", "btc_r168", "btc_d4_e50", "btc_atrp", "btc_rsi4", "btc_e4", "genislik_e50", "piyasa_r24", "evren_n", "saat_tr", "gun"]

def kurallar(T):
    """Mevcut tarayıcı kurallarının 1h karşılıkları (kıyas için)."""
    k = {}
    k["momentum_lider"] = (T.k_rs168 >= 0.8) & (T.adx4 >= 30) & (T.di4 >= 20) & (T.rsi1 <= 78) & (T.vz4 < 5) & (T.e4 > 0)
    k["plan_1H"] = (T.e20_e50 > 0) & (T.adx1 > 25) & (T.di1 > 0) & (T.d_e20 <= 1) & (T.rsi1 < 72) & (T.d4_e50 > 0)
    k["blowoff"] = (T.rsi1 > 80) | ((T.vz4 >= 5) & (T.r4 > 0))
    return k

def walk_forward(T, spec, bit_ay):
    p = spec["model"]["parametre"]; aylar = sorted(T.ay.unique())
    bas = spec["donemler"]["gelistirme_tahmin"][0]; hedef = [a for a in aylar if bas <= a <= bit_ay]
    T = T.dropna(subset=["R"]).copy(); T["skor"] = np.nan; onem = []
    OZ = [k for k in OZELLIKLER if not (spec["model"].get("kesitsel") and k in PIYASA)]
    if spec["model"].get("kesitsel"): T["hedef"] = T.R.clip(-1.5, 2.5) - T.groupby("t").R.transform(lambda x: x.clip(-1.5, 2.5).mean())
    else: T["hedef"] = T.R.clip(-1.5, 2.5)
    for a in hedef:
        t0 = pd.Timestamp(a + "-01"); egit = T[T.t < t0 - pd.Timedelta(days=2)]
        test = T.ay == a
        if len(egit) < 8000 or not test.any(): continue
        # yerel LightGBM API (scikit-learn bağımlılığı yok); parametreler spec'teki sklearn adlarının birebir karşılığı
        prm = dict(objective="regression", learning_rate=p["learning_rate"], num_leaves=p["num_leaves"], min_data_in_leaf=p["min_child_samples"],
                   bagging_fraction=p["subsample"], bagging_freq=p["subsample_freq"], feature_fraction=p["colsample_bytree"], lambda_l2=p["reg_lambda"],
                   verbose=-1, num_threads=4, seed=7)
        m = lgb.train(prm, lgb.Dataset(egit[OZ].astype("float32"), label=egit.hedef), num_boost_round=p["n_estimators"])
        T.loc[test, "skor"] = m.predict(T.loc[test, OZ].astype("float32")); onem.append(pd.Series(m.feature_importance(), index=OZ))
        print(f"[model] {a}: eğitim {len(egit):,} satır, test {test.sum():,}", flush=True)
    imp = pd.concat(onem, axis=1).mean(1).sort_values(ascending=False) if onem else pd.Series(dtype=float)
    return T[T.skor.notna()], imp

def degerlendir(D, K=5):
    D = D.copy(); D["sira"] = D.groupby("t").skor.rank(ascending=False, method="first")
    ust = D[D.sira <= K]; alt = D[D.groupby("t").skor.rank(method="first") <= K]
    kr = kurallar(D)
    satir = {"ilk5 (model)": ust, "son5 (model)": alt, "evren": D}
    for k, m in kr.items(): satir[k] = D[m]
    ozet = pd.DataFrame({k: dict(n=len(x), ort_R=x.R.mean(), kazanma=(x.R > 0).mean(), ex8=x.ex8.mean()) for k, x in satir.items()}).T
    ay = pd.DataFrame({"ilk5": ust.groupby("ay").R.mean(), "evren": D.groupby("ay").R.mean(), "son5": alt.groupby("ay").R.mean(),
                       "momentum_lider": D[kr["momentum_lider"]].groupby("ay").R.mean(), "plan_1H": D[kr["plan_1H"]].groupby("ay").R.mean()})
    ay["fark"] = ay.ilk5 - ay.evren
    f = ay.fark.dropna(); t = f.mean() / (f.std(ddof=1) / np.sqrt(len(f))) if len(f) > 2 else np.nan
    duz = lambda x: (x.R + 0.001 / x.risk_pct).mean() if "risk_pct" in x else np.nan   # maliyet %0,30 → %0,20 (limit emir + BNB indirimi) duyarlılığı
    sonuc = dict(ilk5_R_m20=duz(ust), evren_R_m20=duz(D), ilk5_R=ust.R.mean(), evren_R=D.R.mean(), fark=ust.R.mean() - D.R.mean(), pozitif_ay=(f > 0).mean(), t=t, ay_sayisi=len(f))
    # dilim analizi: skor ondalıkları
    D["dilim"] = D.groupby("t").skor.rank(pct=True).mul(10).clip(upper=9.999).astype(int)
    dil = D.groupby("dilim").agg(n=("R", "size"), ort_R=("R", "mean"), ex8=("ex8", "mean"))
    saat = pd.DataFrame({"evren": D.groupby("saat_tr").R.mean(), "ilk5": ust.groupby("saat_tr").R.mean()})
    rej = pd.DataFrame({"evren": D.groupby(D.btc_e4 > 0).R.mean(), "ilk5": ust.groupby(ust.btc_e4 > 0).R.mean(),
                        "işlem_payı": D.groupby(D.btc_e4 > 0).size() / len(D)}).rename(index={True: "BTC 4H trend yukarı", False: "BTC 4H trend aşağı"}) if "btc_e4" in D else None
    return sonuc, ozet, ay, dil, saat, rej
