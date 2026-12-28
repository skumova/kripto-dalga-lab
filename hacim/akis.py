# Alım-satım akışı (betimsel): python -m hacim.akis — tetik/akis.txt ilk satır: "BARD"
import time, numpy as np, pandas as pd
import anlik as A, hacim.test as HT, hacim.canli_iz as C
TR = pd.Timedelta(hours=3)
def islemler(s, saat=6, sinir=60):
    son = int(time.time() * 1000); bas = son - saat * 3600000; a = A.get("aggTrades", {"symbol": s, "limit": 1000}) or []; p = list(a)
    for _ in range(sinir):
        if not a or a[0]["T"] < bas or a[0]["a"] <= 1: break
        a = A.get("aggTrades", {"symbol": s, "fromId": max(a[0]["a"] - 1000, 0), "limit": 1000}) or []; p = a + p
    d = pd.DataFrame([dict(id=x["a"], t=pd.to_datetime(x["T"], unit="ms"), p=float(x["p"]), q=float(x["q"]), al=not x["m"]) for x in p]).drop_duplicates("id"); d["tut"] = d.p * d.q; return d[d.t >= pd.to_datetime(bas, unit="ms")].sort_values("t")
def main():
    t0 = time.time(); c = open(f"{HT.KOK}/tetik/akis.txt").read().split()[0]; sy = [s for s in (c + "USDT", c + "TRY", c + "USDC") if A.get("ticker/price", {"symbol": s})]; kur = float(A.get("ticker/price", {"symbol": "USDTTRY"})["price"])
    k_ = lambda s: 1 / kur if s.endswith("TRY") else 1.; D = {s: islemler(s) for s in sy}; now = pd.Timestamp.now("UTC").tz_localize(None); L = [f"# {c} alım-satım akışı", "", f"{now+TR:%d.%m %H:%M} TR · tutarlar $ · USDTTRY {kur:.2f}", "", "## Saatlik: alıcı mı satıcı mı baskın (piyasa emri)", "", "| Saat | Hacim | Alıcı payı | Net alım | Büyük işlem net (en büyük %1) | Kapanış |", "|---|---|---|---|---|---|"]
    H = pd.concat([d.assign(s=s, usd=d.tut * k_(s)) for s, d in D.items()]); H["h"] = H.t.dt.floor("h"); H["em"] = H.s + H.t.astype(str) + H.al.astype(str); E = H.groupby(["em", "s", "al", "h"], as_index=False).agg(usd=("usd", "sum"), t=("t", "min"), p=("p", "last")); b = E.usd.quantile(.99); ana = D[sy[0]]
    for h, g in H.groupby("h"): e = E[(E.h == h) & (E.usd >= b)]; al = g.usd[g.al].sum(); to = g.usd.sum(); x = ana[ana.t.dt.floor("h") == h]; L.append(f"| {h+TR:%H:%M} | {to:,.0f} | %{100*al/to:.0f} | {2*al-to:+,.0f} | {e.usd[e.al].sum()-e.usd[~e.al].sum():+,.0f} ({e.al.sum()} al / {(~e.al).sum()} sat) | {x.p.iloc[-1] if len(x) else float('nan'):.5g} |")
    L += ["", f"Büyük emir eşiği: {b:,.0f} $", "", "## Parite payı (6 saat)", ""] + [f"- {s}: {(d.tut*k_(s)).sum():,.0f} $ · alıcı payı %{100*d.tut[d.al].sum()/d.tut.sum():.0f} · veri {d.t.min()+TR:%H:%M}'den" for s, d in D.items() if len(d)] + ["", "## En büyük 10 emir (6 saat)", ""] + [f"- {r.t+TR:%H:%M:%S} {r.s} {'ALIM' if r.al else 'SATIŞ'} {r.usd:,.0f} $ @ {r.p:.5g}" for r in E.sort_values("usd", ascending=False).head(10).itertuples()]
    L += ["", "## Hangi fiyatta ne kadar el değiştirdi (TRY, 6 saat)", "", "| Fiyat | Hacim (TL) | Alıcı payı |", "|---|---|---|"]; T = D.get(c + "TRY")
    if T is not None:
        T = T.assign(b=(T.p / .05).apply(np.floor) * .05)
        for x, g in sorted(T.groupby("b"), reverse=True): L.append(f"| {x:.2f}–{x+.05:.2f} | {g.tut.sum():,.0f} | %{100*g.tut[g.al].sum()/g.tut.sum():.0f} |")
        L += ["", f"Ortalama işlem fiyatı (6 saat): {T.tut.sum()/T.q.sum():.3f} TL"]
    L += ["", "## Emir defteri (8 ölçüm, 10 sn arayla; ortanca)", "", "| Parite | Uzaklık | Alış emri | Satış emri | Alış / satış | En düşük–en yüksek |", "|---|---|---|---|---|---|"]; S = {s: [] for s in sy}
    for i in range(8):
        for s in sy: S[s].append(A.get("depth", {"symbol": s, "limit": 1000}))
        time.sleep(10)
    for s in sy:
        M = {w: [] for w in (.01, .02, .05)}; dv = {}
        for o in S[s]:
            B, K = (np.array(o[z], float) for z in ("bids", "asks")); m = (B[0, 0] + K[0, 0]) / 2
            for w in M: M[w].append(((B[B[:, 0] >= m * (1 - w)].prod(axis=1).sum()) * k_(s), (K[K[:, 0] <= m * (1 + w)].prod(axis=1).sum()) * k_(s)))
            for z, a in (("alış", B[B[:, 0] >= m * .92]), ("satış", K[K[:, 0] <= m * 1.08])):
                for p, q in a[np.argsort(-a.prod(axis=1))[:5]]: dv.setdefault((z, p), []).append(p * q)
        for w, v in M.items(): v = np.array(v); r = v[:, 0] / v[:, 1]; L.append(f"| {s} | ±%{100*w:.0f} | {np.median(v[:,0]):,.0f} | {np.median(v[:,1]):,.0f} | {np.median(r):.2f} | {r.min():.2f}–{r.max():.2f} |")
        S[s] = (m, B[0, 0], K[0, 0], sorted(((z, p, len(v), np.median(v)) for (z, p), v in dv.items() if len(v) >= 5), key=lambda x: -x[1]))
    for s in sy: m, b1, a1, dv = S[s]; L += ["", f"### {s} kalıcı duvarlar (8 ölçümün en az 5'inde) · alış {b1:g} / satış {a1:g}", ""] + [f"- {z.upper()} {p:g}: {t:,.0f} {'TL' if s.endswith('TRY') else '$'} ({n}/8)" for z, p, n, t in dv]
    if c + "TRY" in sy:
        o = A.get("depth", {"symbol": c + "TRY", "limit": 1000}); L += ["", "## Piyasa emriyle satarsan (TRY defteri)", ""]
        for tl in (50000, 110000, 225000):
            k, gel = tl / float(o["bids"][0][0]), 0.; ad = k
            for p, q in o["bids"]:
                x = min(k, float(q)); gel += x * float(p); k -= x
                if k <= 0: break
            L.append(f"- {tl:,} TL'lik satış: ortalama {gel/(ad-k):.3f} TL (kayma %{100*(gel/(ad-k)/float(o['bids'][0][0])-1):.2f})")
    q = C.kl("BTCUSDT", "15m", 6); L += ["", "BTC 15 dk kapanışları: " + " · ".join(f"{i+TR:%H:%M} {r.c:.0f}{'' if r.kapali else ' (açık)'}" for i, r in q.iterrows()), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_akis_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
