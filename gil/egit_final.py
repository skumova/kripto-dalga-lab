# GİL final model: seçili spec ile TÜM mevcut veride (saklı sınav dahil, sınav açıldıktan sonra) eğitilir → model/<surum>.txt + meta
import os, json, time, hashlib, numpy as np, pandas as pd, lightgbm as lgb
import gil.ozellik as GO
from gil.veri import panel, KOK
from gil.ozellik import tablo, OZELLIKLER
from gil.model import PIYASA
SP = os.environ.get("GIL_SPEC", "spec_gil_v2.json"); S = json.load(open(os.path.join(KOK, SP), encoding="utf-8"))
GO.ETIKET.update(S.get("etiket_param", {}))
t0 = time.time(); P = panel(); T = tablo(P, S["evren"].get("min_risk_pct", 0.0)); del P
T = T.dropna(subset=["R"])
OZ = [k for k in OZELLIKLER if not (S["model"].get("kesitsel") and k in PIYASA)]
y = T.R.clip(-1.5, 2.5); y = y - y.groupby(T.t).transform("mean") if S["model"].get("kesitsel") else y
p = S["model"]["parametre"]
prm = dict(objective="regression", learning_rate=p["learning_rate"], num_leaves=p["num_leaves"], min_data_in_leaf=p["min_child_samples"],
           bagging_fraction=p["subsample"], bagging_freq=p["subsample_freq"], feature_fraction=p["colsample_bytree"], lambda_l2=p["reg_lambda"], verbose=-1, num_threads=4, seed=7)
m = lgb.train(prm, lgb.Dataset(T[OZ].astype("float32"), label=y), num_boost_round=p["n_estimators"])
ad = S["surum"].lower().replace("-", ""); os.makedirs(os.path.join(KOK, "model"), exist_ok=True)
m.save_model(os.path.join(KOK, "model", f"{ad}.txt"))
meta = dict(surum=S["surum"], spec=SP, spec_hash=hashlib.sha256(open(os.path.join(KOK, SP), "rb").read()).hexdigest()[:12], ozellikler=OZ,
            etiket=S.get("etiket_param", {}), min_risk_pct=S["evren"].get("min_risk_pct", 0.0), egitim_satir=int(len(T)), egitim_bit=str(T.t.max()),
            olusturma=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))
json.dump(meta, open(os.path.join(KOK, "model", f"{ad}_meta.json"), "w"), ensure_ascii=False, indent=2)
imp = pd.Series(m.feature_importance(), index=OZ).sort_values(ascending=False)
L = [f"# {S['surum']} — final model", "", f"Eğitim: {len(T):,} satır · {T.coin.nunique()} coin · {T.t.min()} – {T.t.max()} · {time.time()-t0:.0f} sn", "",
     "Model canlı tarayıcıda GÖLGE modda kullanılır: skor gösterilir ve kaydedilir; alım kararı tek başına skorla verilmez.", "", "## En önemli 15 özellik", ""] + [f"- {k}: {v}" for k, v in imp.head(15).items()]
open(os.path.join(KOK, "sonuc", f"{ad}_final_rapor.md"), "w").write("\n".join(L)); print("\n".join(L))
