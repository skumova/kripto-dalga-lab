# ALFA-CIKIS-v1: Alpha coinlerinde çıkış kuralı. python -m hacim.alfa_cikis
import json, time, hashlib, os, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_alfa_cikis.json", "rb").read(); H = hashlib.sha256(HAM).hexdigest()[:12]; Z = json.loads(HAM); M = Z["masraf"]
KR = [("iz", .03, .03, .03)] + [("hedef", s, h, 0) for s in Z["stop"] for h in Z["hedef"]] + [("iz", s, a, i) for s in Z["stop"] for a, i in Z["iz"] if (s, a, i) != (.03, .03, .03)] + [("yarim", s, h, i) for s in Z["stop"] for h, i in Z["yarim"]]
def ad(k): t, s, a, i = k; return f"stop %{100*s:.0f}, " + (f"+%{100*a:.0f}'da hepsini sat" if t == "hedef" else f"+%{100*a:.0f}'dan sonra tepeden %{100*i:.0f} düşünce sat" if t == "iz" else f"+%{100*a:.0f}'da yarısını sat, kalanı tepeden %{100*i:.0f} düşünce (en az girişten)")
def cik(o, h, l, c, k):
    t, s, a, i = k; g = o[0]; net = lambda r: r * (1 - M) - (1 + M); ilk = lambda m: int(np.flatnonzero(m)[0]) if m.any() else 10 ** 7; tp = np.maximum.accumulate(np.r_[g, h[:-1]])
    if t == "iz": sv = np.where(tp >= (1 + a) * g, np.maximum((1 - s) * g, (1 - i) * tp), (1 - s) * g); x = ilk(l <= sv); return net(min(sv[x], o[x]) / g if x < 10 ** 7 else c[-1] / g)
    x, y = ilk(l <= (1 - s) * g), ilk(h >= (1 + a) * g)
    if x <= y and x < 10 ** 7: return net(min((1 - s) * g, o[x]) / g)
    if y == 10 ** 7: return net(c[-1] / g)
    if t == "hedef": return net(1 + a)
    r = c[-1] / g; O, HH, L = o[y + 1:], h[y + 1:], l[y + 1:]
    if len(O): q = np.maximum.accumulate(np.r_[h[y], HH[:-1]]); sv = np.maximum(g, (1 - i) * q); x = ilk(L <= sv); r = min(sv[x], O[x]) / g if x < 10 ** 7 else r
    return net(.5 * (1 + a) + .5 * r)
def cek(sy, bas):
    p = []; son = None
    for _ in range(75):
        d = C.kl(sy, "1m", 1000, **({"endTime": son} if son else {}))
        if d is None or not len(d): break
        p.append(d); b = d.index[0]
        if b <= bas or (son and int(b.timestamp() * 1000) - 1 >= son): break
        son = int(b.timestamp() * 1000) - 1
    if not p: return None
    d = pd.concat(p); return d[~d.index.duplicated()].sort_index()
def main():
    kontrol(H, "ALFA-CIKIS-v1"); t0 = time.time(); ex = ThreadPoolExecutor(12); y2 = f"{HT.OUT}/hacim_dakika2_model.txt"; m1 = lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika_model.txt"); SK = C.Skor(m1, lgb.Booster(model_file=y2) if os.path.exists(y2) else m1)
    for s in A.alpha_liste(5e5, 3e5) or []:
        n = A.ALPHA_AD.get(s, s)
        if n.replace("·α", "").isascii(): C.AMAP.setdefault(n + "USDT", s)
    ac = [k[:-4] for k in C.AMAP]; son = C.simdi().floor("h"); bas = son - pd.Timedelta(days=39.5); S = C.sessizler(ex, ac); ac = [c for c in ac if c in S]; B = dict(zip(["BTC"] + ac, ex.map(lambda c: cek(c + "USDT", bas), ["BTC"] + ac))); b = B.pop("BTC").c.asfreq("min").ffill(); print(len(ac), "alpha", f"{time.time()-t0:.0f} sn", flush=True); P, D = [], {}
    for c, d in B.items():
        if d is None or len(d) < 2000: continue
        ix = pd.date_range(max(bas, d.index[0]).ceil("min"), son, freq="min"); X, u = C.puanla(None, {c + "USDT": d}, c, ["USDT"], ix, b, S); se = S[c].ses.reindex(ix.floor("h")).fillna(False).values.astype(bool); p = np.zeros(len(ix))
        for gr, w in (("sessiz", se), ("hareketli", ~se)):
            if w.any(): p[w] = SK(X[w], gr)
        p[:780] = 0; D[c] = u; P.append(pd.DataFrame(dict(t=ix, p=p, coin=c)))
    P = pd.concat(P); P["s"] = P.t.dt.floor("h"); W = P.groupby(["coin", "s"]).p.max().reset_index(); E = {}
    for g in pd.date_range(bas.ceil("D") + pd.Timedelta(days=1), son, freq="D"): v = W[(W.s >= g - pd.Timedelta(days=1)) & (W.s < g)].p.sort_values(ascending=False).values; E[g] = max(v[min(100, len(v) - 1)], .06) if len(v) else 2.
    P["e"] = P.t.dt.floor("D").map(E); Q = P[P.p >= P.e].sort_values("t"); R = []; sn = {}
    for r in Q.itertuples():
        if r.coin in sn and r.t < sn[r.coin] + pd.Timedelta(hours=12): continue
        sn[r.coin] = r.t; u = D[r.coin]; u = u[(u.index > r.t)].iloc[:1440]
        if len(u) < 1440: continue
        o, h, l, c = (u[k].values for k in "ohlc"); R.append([r.t, r.coin, *[cik(o, h, l, c, k) for k in KR], h.max() / o[0] - 1])
    T = pd.DataFrame(R); ks = son - pd.Timedelta(days=13); i, j = (T[0] < ks - pd.Timedelta(days=1)).values, (T[0] >= ks).values; N = T.iloc[:, 2:-1].values.astype(float); tp = T.iloc[:, -1].values; a, s_ = 100 * N[i].mean(0), 100 * N[j].mean(0); k = int(a.argmax())
    def haric(x): z = pd.Series(N[j][:, x]).groupby(T[1][j].values).agg(["sum", "size"]); z = z.sort_values("sum").iloc[:-3]; return 100 * z["sum"].sum() / z["size"].sum()
    gec = j.sum() >= 50 and s_[k] >= s_[0] + .5 and haric(k) > haric(0)
    L = ["# Alpha coinlerinde çıkış: ne zaman satmalı?", "", f"{len(D)} Alpha coin · {i.sum()} seçim + {j.sum()} sınav sinyali (son 13 gün) · spec `{H}` · masraf dahil · coinler bugünkü listeden, sonuçlar şişkin olabilir", "", f"24 saatte +%10 gören: seçim %{100*(tp[i]>=.1).mean():.0f}, sınav %{100*(tp[j]>=.1).mean():.0f} · +%20 gören: %{100*(tp[i]>=.2).mean():.0f} / %{100*(tp[j]>=.2).mean():.0f}", "", "| Kural | Seçim ort. | Sınav ort. | Sınav, en iyi 3 coin hariç | Sınav artıda |", "|---|---|---|---|---|"]
    for x in np.argsort(-a): L.append(f"| {ad(KR[x])}{' **(bugünkü)**' if x == 0 else ''} | %{a[x]:+.2f} | %{s_[x]:+.2f} | %{haric(x):+.2f} | %{100*(N[j][:,x]>0).mean():.0f} |")
    L += ["", f"Seçilen: {ad(KR[k])}", "", f"## Karar: {'GEÇTİ' if gec else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_alfa_cikis_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
