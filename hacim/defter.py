# İz defteri: her günün kazanan ve kaybeden izlerini karşılaştırır, tutarlı farkları not eder. python -m hacim.defter
# Betimsel: hiçbir kuralı kendiliğinden değiştirmez. Aday olan fark ayrıca ön-kayıtla sınanır.
import json, os, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.iz_ogren as O
CSV = f"{HT.OUT}/iz_defter.csv"; ADI = {**K.AD, **O.YENI}; F = [f for f in O.F2 if f != "bos12"]; MINGUN, MINN = 5, 100
def auc(x, y):
    k = np.isfinite(x); x, y = x[k], y[k]; n1, n0 = int(y.sum()), int((~y).sum())
    return (pd.Series(x).rank().values[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 >= 3 and n0 >= 3 else np.nan
def main():
    t0 = time.time(); KL = json.load(open(C.KART)); KL = KL if isinstance(KL, list) else list(KL.values()); D = pd.read_csv(CSV) if os.path.exists(CSV) else pd.DataFrame(columns=["coin", "t"]); var = set(zip(D.coin, D.t))
    for s in A.alpha_liste(1e5, 1e5) or []: C.AMAP.setdefault(A.ALPHA_AD.get(s, s) + "USDT", s)
    hep = {x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING"}; ex = ThreadPoolExecutor(8); yk = [k for k in KL if (k["coin"], k["t"]) not in var]; S = C.sessizler(ex, sorted({k["coin"] for k in yk}))
    def f(k):
        c, t = k["coin"], pd.Timestamp(k["t"]); son = int(t.timestamp() * 1000) + 59999; B = {}
        if c not in S or ("·α" in c and c + "USDT" not in C.AMAP): return None
        for s in [c + "USDT", "BTCUSDT"] + [c + q for q in ("TRY", "USDC") if c + q in hep]:
            d = C.kl(s, "1m", 1000, endTime=son)
            if d is not None and len(d): B[s] = d
        if c + "USDT" not in B or "BTCUSDT" not in B: return None
        ix = pd.date_range(t - pd.Timedelta(minutes=780), t, freq="min"); X, _ = C.puanla(None, B, c, [q for q in K.Q if c + q in B], ix, B["BTCUSDT"].c.asfreq("min").ffill(), S); return dict(coin=c, t=k["t"], **X.iloc[-1][F].to_dict())
    Y = [x for x in ex.map(f, yk) if x]; D = pd.concat([D, pd.DataFrame(Y)], ignore_index=True) if Y else D; son = {(k["coin"], k["t"]): k for k in KL}
    for a, b in (("grup", "grup"), ("tepe", "tepe"), ("sonuc", "sonuc")): D[a] = [son[z].get(b) if z in son else e for z, e in zip(zip(D.coin, D.t), D[a] if a in D else [None] * len(D))]
    D["tepe"], D["sonuc"] = D.tepe.astype(float), D.sonuc.astype(float); D["gun"] = (pd.to_datetime(D.t) + C.TR).dt.strftime("%Y-%m-%d"); D["et"] = np.where(D.tepe >= .10, "kazanan", np.where(D.sonuc < 0, "kaybeden", "")); D.to_csv(CSV, index=False)
    E = D[D.et != ""]; L = ["# 📒 İz defteri: kazananları kaybedenlerden ne ayırıyor?", "", f"{pd.Timestamp.now('UTC').tz_localize(None)+C.TR:%d.%m.%Y %H:%M} (TR) · {D.gun.nunique()} gün · {len(D)} ilk sinyal incelendi", "", "Kazanan = +%10 gördü · kaybeden = +%10 görmeden zararla kapandı. 0,50 = fark yok; 0,60 üstü kazananda yüksek, 0,40 altı kazananda düşük. **Not amaçlıdır; kural ancak ayrı sınavı geçerse değişir.**", "", "| Gün | Sinyal | Kazanan | Kaybeden |", "|---|---|---|---|"]
    for g, x in D.groupby("gun"): L.append(f"| {g} | {len(x)} | {(x.et=='kazanan').sum()} | {(x.et=='kaybeden').sum()} |")
    N = []
    for gr in ("hareketli", "alpha"):
        G = E[E.grup == gr]; y = (G.et == "kazanan").values; R = []
        for k in F:
            v = pd.to_numeric(G[k], errors="coerce").values; a = auc(v, y); gn = [auc(v[(G.gun == g).values], y[(G.gun == g).values]) for g in sorted(G.gun.unique())]; gn = [z for z in gn if z == z]
            if a == a: R.append((k, a, gn, np.nanmedian(v[y]), np.nanmedian(v[~y])))
        R.sort(key=lambda r: -abs(r[1] - .5)); L += ["", f"## {gr.capitalize()} coinler ({y.sum()} kazanan, {(~y).sum()} kaybeden)", "", "| İz | Ayırma gücü | Gün gün | Kazanan ortanca | Kaybeden ortanca |", "|---|---|---|---|---|"]
        for k, a, gn, p, q in R[:8]: L.append(f"| {ADI[k]} | {a:.2f} | {' · '.join(f'{z:.2f}' for z in gn)} | {p:.4g} | {q:.4g} |")
        N += [f"{gr}: {ADI[k]} ({a:.2f})" for k, a, gn, _, _ in R if len(G) >= MINN and len(gn) >= MINGUN and abs(a - .5) >= .10 and np.mean([(z > .5) == (a > .5) for z in gn]) >= .8]
    L += ["", "## Sınava aday notlar", "", *([f"- {n}" for n in N] or [f"- Henüz yok. Şart: grupta en az {MINN} sonuçlanmış sinyal, en az {MINGUN} gün ve günlerin %80'inde aynı yön."]), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_defter_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
