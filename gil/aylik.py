# Aylık öğrenme döngüsü: aday model (yeni veriyle) ↔ canlı model, ikisinin de görmediği son ayda yarışır. Kural: spec_ogrenme.json
# python -m gil.aylik            → gerçek döngü   |   python -m gil.aylik prova  → aynı kural geçmişte (ay ay) uygulanır, hiçbir model değişmez
import os, sys, json, time, shutil, numpy as np, pandas as pd, lightgbm as lgb
PROVA = len(sys.argv) > 1 and sys.argv[1] == "prova"
if not os.environ.get("GIL_BIT"): os.environ["GIL_BIT"] = "2026-11" if PROVA else (pd.Timestamp.now("UTC").tz_localize(None).to_period("M") - 1).strftime("%Y-%m")
import gil.ozellik as GO
from gil.veri import KOK
from gil.model import PIYASA
S = json.load(open(f"{KOK}/spec_gil_v2.json", encoding="utf-8")); O = json.load(open(f"{KOK}/spec_ogrenme.json", encoding="utf-8"))["aylik"]
GO.ETIKET.update(S["etiket_param"]); K = O["ilk_k"]; AMB = pd.Timedelta(days=O["ambargo_gun"]); MD = f"{KOK}/model"
OZ = [k for k in GO.OZELLIKLER if k not in PIYASA]

def egit(T, once):
    E = T[T.t < once - AMB]; p = S["model"]["parametre"]; y = E.R.clip(-1.5, 2.5); y = y - y.groupby(E.t).transform("mean")
    prm = dict(objective="regression", learning_rate=p["learning_rate"], num_leaves=p["num_leaves"], min_data_in_leaf=p["min_child_samples"], bagging_fraction=p["subsample"],
               bagging_freq=p["subsample_freq"], feature_fraction=p["colsample_bytree"], lambda_l2=p["reg_lambda"], verbose=-1, num_threads=4, seed=7)
    return lgb.train(prm, lgb.Dataset(E[OZ].astype("float32"), label=y), num_boost_round=p["n_estimators"]), len(E), E.t.max()

def sinav(m, D):
    s = pd.Series(m.predict(D[OZ].astype("float32")), index=D.index); u = D[s.groupby(D.t).rank(ascending=False, method="first") <= K]
    f = (u.groupby("t").R.mean() - D.groupby("t").R.mean()); g = f.groupby(f.index.floor("2D")).mean()
    return dict(ilk5=float(u.R.mean()), evren=float(D.R.mean()), fark=float(f.mean()), t=float(g.mean() / g.std() * np.sqrt(len(g))) if len(g) > 3 and g.std() > 0 else np.nan)

def veri():
    if os.environ.get("OGR_SENTETIK"):
        rng = np.random.default_rng(3); t = pd.date_range("2024-01-01", pd.Timestamp(os.environ["GIL_BIT"] + "-01") + pd.offsets.MonthEnd(1) + pd.Timedelta(hours=23), freq="h"); P = {}
        for k in ["BTC"] + [f"X{i}" for i in range(int(os.environ["OGR_SENTETIK"]))]:
            c = 100 * np.exp(np.cumsum(rng.normal(0, 0.012, len(t)))); q = rng.lognormal(14, .5, len(t))
            P[k] = pd.DataFrame(dict(o=np.r_[c[0], c[:-1]], h=c * 1.008, l=c * .992, c=c, qv=q, n=500.0, tbq=q * rng.uniform(.4, .6, len(t))), index=t).astype("float32")
    else:
        from gil.veri import panel; P = panel()
    return GO.tablo(P, S["evren"]["min_risk_pct"]).dropna(subset=["R"])
r = lambda v: "—" if v is None or pd.isna(v) else f"{v:+.3f}R"

def prova(T):
    aylar = [a for a in sorted(T.ay.unique()) if "2025-07" <= a <= "2026-11"]; ilk = pd.Timestamp(aylar[0] + "-01")
    donuk, _, _ = egit(T, ilk); canli = donuk; R = []
    for i, a in enumerate(aylar):
        b = pd.Timestamp(a + "-01"); D = T[T.ay == a]; aday = donuk if i == 0 else egit(T, b)[0]
        sd, sc, sa = sinav(donuk, D), sinav(canli, D), sinav(aday, D); dg = i > 0 and sa["fark"] > sc["fark"] and sa["fark"] > 0
        R.append(dict(ay=a, evren=sd["evren"], donuk=sd["fark"], dongu=sc["fark"], aday=sa["fark"], dongu_net=sc["ilk5"], donuk_net=sd["ilk5"], aday_net=sa["ilk5"], degisti=dg)); print(R[-1], flush=True)
        if dg: canli = aday
    R = pd.DataFrame(R); R.to_csv(f"{KOK}/sonuc/ogrenme_prova.csv", index=False)
    ts = lambda x: x.mean() / x.std() * np.sqrt(len(x))
    L = ["# Aylık öğrenme döngüsü — geçmiş prova", "", f"{aylar[0]} – {aylar[-1]}, {len(R)} ay. Her ay, modelin görmediği veride en yüksek skorlu 5 coin gerçek işlem kurallarıyla (stop 1,5×ATR4, hedef 2R, 48 saat, %0,3 maliyet) ölçüldü.", "",
         "| Yöntem | Evrene göre fark | t | Kârlı fark ayı | İşlem başı net |", "|---|---|---|---|---|"]
    for k, ad in [("donuk", "Hiç güncellenmeyen model"), ("dongu", "**Sınavlı aylık döngü (bizim kural)**"), ("aday", "Her ay sorgusuz güncelleme")]:
        L.append(f"| {ad} | {r(R[k].mean())} | {ts(R[k]):.1f} | {(R[k] > 0).sum()}/{len(R)} | {r(R[k + '_net'].mean())} |")
    L += ["", f"Evrenin işlem başı neti: {r(R.evren.mean())}. Döngü {int(R.degisti.sum())} kez model değiştirdi.", "", "<sub>Bu dönem GİL-v2 seçilirken görülmüştü; tablo modelin kârlılığını kanıtlamaz, yalnız güncelleme yöntemlerini karşılaştırır.</sub>"]
    return "\n".join(L)

def dongu(T):
    M = os.environ["GIL_BIT"]; b = pd.Timestamp(M + "-01"); D = T[T.ay == M]; meta = json.load(open(f"{MD}/gilv2_meta.json", encoding="utf-8")); eb = pd.Timestamp(meta["egitim_bit"])
    if D.t.dt.day.nunique() < 25: return f"# Aylık öğrenme — {M}\n\nBinance arşivinde {M} henüz tam değil; birkaç gün sonra tekrar denenecek. Model değişmedi."
    if eb >= b: return f"# Aylık öğrenme — {M}\n\nCanlı model bu ayı eğitimde görmüş (son veri {eb:%d.%m.%Y}); adil sınav yapılamaz. Model değişmedi."
    canli = lgb.Booster(model_file=f"{MD}/gilv2.txt"); sc = sinav(canli, D); gy = f"{MD}/gecmis.csv"
    aday, n, son = egit(T, b); sa = sinav(aday, D); ayni = (son - eb) < pd.Timedelta(days=7)
    dg = (not ayni) and sa["fark"] > 0          # 23.12 revizyon: her ay güncelle, tek şart adayın o ay evreni geçmesi (bkz. spec_ogrenme.json)
    G = pd.read_csv(gy) if os.path.exists(gy) else pd.DataFrame(); G = G[G.ay != M] if len(G) else G
    G = pd.concat([G, pd.DataFrame([dict(ay=M, canli_bit=str(eb), canli_fark=sc["fark"], canli_net=sc["ilk5"], aday_fark=sa["fark"], aday_net=sa["ilk5"], evren=sc["evren"], degisti=dg)])]); G.to_csv(gy, index=False)
    aski = len(G) >= 2 and bool((G.sort_values("ay").canli_fark.tail(2) <= 0).all()) and not dg
    json.dump(dict(aski=aski, son_ay=M, guncelleme=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())), open(f"{MD}/durum.json", "w"))
    if dg:
        os.makedirs(f"{MD}/arsiv", exist_ok=True); e = eb.strftime("%Y%m%d")
        for x in ("gilv2.txt", "gilv2_meta.json"): shutil.copy(f"{MD}/{x}", f"{MD}/arsiv/{e}_{x}")
        aday.save_model(f"{MD}/gilv2.txt"); meta.update(ozellikler=OZ, egitim_satir=int(n), egitim_bit=str(son), olusturma=time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), sinav_ayi=M)
        json.dump(meta, open(f"{MD}/gilv2_meta.json", "w"), ensure_ascii=False, indent=2)
    kr = "✅ Yeni model devreye alındı" if dg else ("ℹ️ Aday ile canlı model aynı veriyle eğitilmiş; bu ay yalnız sağlık kontrolü" if ayni else "Eski model kaldı; aday sınav ayında evreni geçemedi")
    return "\n".join([f"# Aylık öğrenme — {M}", "", f"**{kr}.**" + (" ⛔ ML askıya alındı: canlı model üst üste 2 ay evreni geçemedi." if aski else ""), "", "| Model | Evrene göre fark | t | İşlem başı net |", "|---|---|---|---|",
        f"| Canlı model (veri {eb:%d.%m.%Y}'e kadar) | {r(sc['fark'])} | {sc['t']:.1f} | {r(sc['ilk5'])} |", f"| Aday (veri {son:%d.%m.%Y}'e kadar) | {r(sa['fark'])} | {sa['t']:.1f} | {r(sa['ilk5'])} |", "", f"Evren: {r(sc['evren'])}. Yatırım tavsiyesi değildir."])

if __name__ == "__main__":
    T = veri(); md = prova(T) if PROVA else dongu(T)
    open(f"{KOK}/sonuc/ogrenme_{'prova' if PROVA else 'aylik'}_rapor.md", "w").write(md); print(md)
