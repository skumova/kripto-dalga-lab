# "X'i yakalamış mıydı?": coin için son ~21 saatin dakikalık iz puanı. tetik/sor.txt: "REQ BTC"
import json, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
def main():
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
