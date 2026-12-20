# GİL walk-forward model + değerlendirme
import numpy as np, pandas as pd, lightgbm as lgb
from gil.ozellik import OZELLIKLER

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
    for a in hedef:
        t0 = pd.Timestamp(a + "-01"); egit = T[T.t < t0 - pd.Timedelta(days=2)]
        test = T.ay == a
        if len(egit) < 20000 or not test.any(): continue
        # yerel LightGBM API (scikit-learn bağımlılığı yok); parametreler spec'teki sklearn adlarının birebir karşılığı
        prm = dict(objective="regression", learning_rate=p["learning_rate"], num_leaves=p["num_leaves"], min_data_in_leaf=p["min_child_samples"],
                   bagging_fraction=p["subsample"], bagging_freq=p["subsample_freq"], feature_fraction=p["colsample_bytree"], lambda_l2=p["reg_lambda"],
                   verbose=-1, num_threads=4, seed=7)
        y = egit.R.clip(-1.5, 2.5)
        m = lgb.train(prm, lgb.Dataset(egit[OZELLIKLER].astype("float32"), label=y), num_boost_round=p["n_estimators"])
        T.loc[test, "skor"] = m.predict(T.loc[test, OZELLIKLER].astype("float32")); onem.append(pd.Series(m.feature_importance(), index=OZELLIKLER))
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
    sonuc = dict(ilk5_R=ust.R.mean(), evren_R=D.R.mean(), fark=ust.R.mean() - D.R.mean(), pozitif_ay=(f > 0).mean(), t=t, ay_sayisi=len(f))
    # dilim analizi: skor ondalıkları
    D["dilim"] = D.groupby("t").skor.rank(pct=True).mul(10).clip(upper=9.999).astype(int)
    dil = D.groupby("dilim").agg(n=("R", "size"), ort_R=("R", "mean"), ex8=("ex8", "mean"))
    saat = pd.DataFrame({"evren": D.groupby("saat_tr").R.mean(), "ilk5": ust.groupby("saat_tr").R.mean()})
    return sonuc, ozet, ay, dil, saat
