# "X'i yakalamış mıydı?": coin için son ~21 saatin dakikalık iz puanı. tetik/sor.txt: "REQ BTC"
import json, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
def hepsi(bas):
    """bas (TR HH:MM) saatinden beri bütün coinlerde en yüksek izler ve sonrası; ayrıca aynı sürede en çok yükselenler."""
    ex = ThreadPoolExecutor(16); es = json.load(open(C.ESK)); m1, m2 = (lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika{k}_model.txt") for k in ("", "2")); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; hep = {x["symbol"] for x in Y if x["status"] == "TRADING"}; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; S = C.sessizler(ex, ac); son = C.simdi().floor("min") - C.DK; t0 = pd.Timestamp(f"{(son+C.TR).date()} {bas}") - C.TR; n = int((son - t0) / C.DK); ix = pd.date_range(son - pd.Timedelta(minutes=n + 725), son, freq="min")
    def cek(s): a = C.kl(s, "1m", 1000); return s, (pd.concat([C.kl(s, "1m", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1), a]) if a is not None and len(ix) > 1000 else a)
    pr = {c: [q for q in C.K.Q if c + q in hep] for c in S}; buf = {s: d for s, d in ex.map(cek, ["BTCUSDT"] + [c + q for c in pr for q in pr[c]]) if d is not None}; btc = buf["BTCUSDT"].c.asfreq("min").ffill(); R = []; lo = lambda p: np.log(p / (1 - p))
    for c in pr:
        if c + "USDT" not in buf: continue
        X, u = C.puanla(None, buf, c, pr[c], ix, btc); X, u = X[X.index >= t0], u[u.index >= t0]; se = S[c].ses.reindex(X.index.floor("h")).fillna(False).values.astype(bool); o = np.where(se, lo(m1.predict(X[C.F])) / lo(es["sessiz"][0]), lo(m2.predict(X[C.F])) / lo(es["hareketli"][0])); o = pd.Series(o, X.index); hr = u.h / u.c.shift(60).bfill() - 1
        for h, z in o.groupby(o.index.floor("h")):
            for e in (.6, .8, 1.):
                k = z.index[z >= e]
                if len(k): t = k[0]; g = u.c[t]; s_ = u[(u.index > t) & (u.index <= t + pd.Timedelta(hours=1))]; R.append(dict(e=e, t=t, coin=c, tur="sessiz" if se[X.index.get_loc(t)] else "hareketli", o=z[t], g=g, dk=len(s_), mx=s_.h.max() / g - 1 if len(s_) else np.nan, mn=s_.l.min() / g - 1 if len(s_) else np.nan, c=s_.c.iloc[-1] / g - 1 if len(s_) else np.nan))
        tp = u.h.idxmax(); dp = u.l[u.index <= tp].min(); R.append(dict(e=0, coin=c, t=tp, mx=u.h.max() / dp - 1, g=u.h.max(), c=u.c.iloc[-1] / u.h.max() - 1, o=o[o.index < tp].max() if (o.index < tp).any() else np.nan))
    R = pd.DataFrame(R); s = lambda t: f"{t+C.TR:%H:%M}"; L = [f"# {bas}–{s(son)} arası, {len(pr)} coin", ""]
    for e in (1., .8, .6): z = R[R.e == e]; L.append(f"- Eşik {e:.1f}: {len(z)} iz · 60 dk dolan {(z.dk>=60).sum()} · ≥+%3 gören {(z.mx>=.03).sum()} · ≥+%5 gören {(z.mx>=.05).sum()} · ortalama sonuç %{100*z.c.mean():+.2f} (masrafsız)")
    L += ["", "| Saat | Coin | Tür | İz | Fiyat | Sonra en çok | en az | şimdi/60dk | geçen dk |", "|---|---|---|---|---|---|---|---|---|"] + [f"| {s(r.t)} | {r.coin} | {r.tur} | {r.o:.2f} | {r.g:.5g} | %{100*r.mx:+.1f} | %{100*r.mn:+.1f} | %{100*r.c:+.1f} | {r.dk} |" for r in R[R.e == .6].sort_values("t").itertuples()]
    L += ["", "## Aynı sürede dipten tepeye en çok yükselenler", "", "| Coin | Yükseliş | Tepe saati | Tepeden sonra | Tepeden önceki en yüksek iz |", "|---|---|---|---|---|"] + [f"| {r.coin} | %{100*r.mx:.1f} | {s(r.t)} | %{100*r.c:+.1f} | {r.o:.2f} |" for r in R[R.e == 0].nlargest(12, "mx").itertuples()]
    print("\n".join(L)); open(f"{HT.OUT}/hacim_sor.md", "w").write("\n".join(L))
def main():
    q = open(f"{HT.KOK}/tetik/sor.txt").read().split()
    if q and q[0] == "HEPSI": return hepsi(q[1])
    ex = ThreadPoolExecutor(8); es = json.load(open(C.ESK)); M = {"sessiz": lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika_model.txt"), "hareketli": lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika2_model.txt")}; hep = {x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING"}; L = []
    def cek(s): a = C.kl(s, "1m", 1000); b = C.kl(s, "1m", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return pd.concat([b, a])
    btc = cek("BTCUSDT").c.asfreq("min").ffill(); son = C.simdi().floor("min") - C.DK; ix = pd.date_range(son - pd.Timedelta(minutes=1980), son, freq="min")
    for c in open(f"{HT.KOK}/tetik/sor.txt").read().split():
        pr = [q for q in C.K.Q if c + q in hep]; L += [f"# {c} — {son+C.TR:%d.%m %H:%M} (TR)", ""]
        if "USDT" not in pr: L += ["Binance spot USDT'de yok.", ""]; continue
        buf = {c + q: cek(c + q) for q in pr}; S = C.sessizler(ex, [c])[c]; X, u = C.puanla(None, buf, c, pr, ix, btc); X = X.iloc[720:]; h = X.index.floor("h"); se = S.ses.reindex(h).fillna(False).values.astype(bool); p = np.where(se, M["sessiz"].predict(X[C.F]), M["hareketli"].predict(X[C.F])); e1 = np.where(se, es["sessiz"][0], es["hareketli"][0]); Z = pd.DataFrame(dict(p=p, o=np.log(p / (1 - p)) / np.log(e1 / (1 - e1)), al=p >= e1, gr=np.where(se, "sessiz", "hareketli")), X.index); f = lambda x: f"{x:.5g}"
        uu = u.loc[X.index]; L += [f"Pariteler: {', '.join(pr)} · fiyat {f(u.c.iloc[-1])} · 24s öncesine yakın {f(uu.c.iloc[0])} · dönem en düşük {f(uu.l.min())} ({uu.l.idxmin()+C.TR:%H:%M}), en yüksek {f(uu.h.max())} ({uu.h.idxmax()+C.TR:%d.%m %H:%M})", "", "## Eşiği geçen dakikalar (saat başına ilk)", ""]; al = Z[Z.al].groupby(Z[Z.al].index.floor("h")).head(1)
        for t, r in al.iterrows(): g = u.c[t]; s = u[(u.index > t) & (u.index <= t + pd.Timedelta(hours=1))]; L.append(f"- {t+C.TR:%d.%m %H:%M} · {r.gr} · fiyat {f(g)} · sonraki 60 dk en çok %{100*(s.h.max()/g-1):+.1f}, en az %{100*(s.l.min()/g-1):+.1f}" if len(s) else f"- {t+C.TR:%d.%m %H:%M} · {f(g)}")
        if not len(al): L.append("Yok.")
        L += ["", "## Saat saat", "", "| Saat | Açılış | En yüksek | Kapanış | Değişim | Hacim $ | En yüksek iz (1,00 = eşik) | Dakikası |", "|---|---|---|---|---|---|---|---|"]
        for t, d in uu.groupby(uu.index.floor("h")): z = Z.loc[d.index]; L.append(f"| {t+C.TR:%d.%m %H} | {f(d.o.iloc[0])} | {f(d.h.max())} | {f(d.c.iloc[-1])} | %{100*(d.c.iloc[-1]/d.o.iloc[0]-1):+.1f} | {d.qv.sum():,.0f} | {z.o.max():.2f} | {z.o.idxmax()+C.TR:%H:%M} |")
        t = (uu.c / uu.c.shift(15) - 1).idxmax(); L += ["", f"## En sert 15 dakikanın çevresi", "", "| Dakika | Fiyat | Hacim $ | İşlem | İz |", "|---|---|---|---|---|"]
        for k in uu.index[(uu.index >= t - pd.Timedelta(minutes=35)) & (uu.index <= t + pd.Timedelta(minutes=5))]: L.append(f"| {k+C.TR:%H:%M} | {f(uu.c[k])} | {uu.qv[k]:,.0f} | {int(uu.n[k])} | {Z.o[k]:.2f} |")
        L.append("")
    print("\n".join(L)); open(f"{HT.OUT}/hacim_sor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
