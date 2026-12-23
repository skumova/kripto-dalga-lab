# Tek hipotez: ML ilk 5 yalnız BTC 4H yükseliş trendindeyken (kural: spec_ogrenme.json → rejim_testi)
import sys; sys.argv = [sys.argv[0], "prova"]
import numpy as np, pandas as pd
from gil.aylik import veri, egit, OZ, K, KOK
T = veri(); P = []
for a in [x for x in sorted(T.ay.unique()) if "2025-07" <= x <= "2026-11"]:
    D = T[T.ay == a].copy(); m = egit(T, pd.Timestamp(a + "-01"))[0]; D["skor"] = m.predict(D[OZ].astype("float32")); D["ilk5"] = D.groupby("t").skor.rank(ascending=False, method="first") <= K
    P.append(D[["t", "ay", "coin", "R", "btc_e4", "ilk5"]]); print(a, flush=True)
D = pd.concat(P); D["yukari"] = D.btc_e4 > 0; f = lambda v: "—" if pd.isna(v) else f"{v:+.3f}R"
def oz(x):
    if not len(x): return dict(n=0, R=np.nan, t=np.nan, poz=np.nan, ay=0)
    q = x.groupby("t").R.mean(); b = q.groupby(q.index.floor("2D")).mean(); m = q.groupby(q.index.strftime("%Y-%m")).mean(); return dict(n=len(x), R=q.mean(), t=b.mean() / b.std() * np.sqrt(len(b)), poz=int((m > 0).sum()), ay=len(m))
L = ["# ML yalnız BTC yükselirken — test", ""]; karar = None
for ad, s, e in [("Karar dönemi (2025-07 – 2026-07)", "2025-07", "2026-07"), ("Fikrin çıktığı dönem (2026-08 – 11, kanıt sayılmaz)", "2026-08", "2026-11")]:
    X = D[(D.ay >= s) & (D.ay <= e)]; L += [f"## {ad}", "", "| | İşlem | İşlem başı net | t | Kârlı ay |", "|---|---|---|---|---|"]
    for n, g in [("ML ilk 5, BTC yukarı", X[X.ilk5 & X.yukari]), ("ML ilk 5, BTC aşağı", X[X.ilk5 & ~X.yukari]), ("Tüm coinler, BTC yukarı", X[X.yukari]), ("Tüm coinler, BTC aşağı", X[~X.yukari])]:
        o = oz(g); L.append(f"| {n} | {o['n']:,} | {f(o['R'])} | {o['t']:.1f} | {o['poz']}/{o['ay']} |")
        if karar is None: karar = o["R"] > 0 and o["t"] >= 2 and o["poz"] >= 0.6 * o["ay"]
    L.append("")
L.insert(2, f"**{'✅ GEÇTİ' if karar else '❌ GEÇMEDİ'}**\n"); md = "\n".join(L); open(f"{KOK}/sonuc/ogrenme_rejim_rapor.md", "w").write(md); print(md)
