# DIP-DONUS-v1: çok düşmüş coin + RSI dipte + hacimli dönüş mumu. python -m hacim.dip_donus
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K
from hacim.cikis_akilli import tek
from hacim.erken_iz import duz, BAS, BOL, SON, M2
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_dip_donus.json", "rb").read()).hexdigest()[:12]
GR = [(z, D, q, v) for z in (15, 60) for D in (.25, .40) for q in (25, 30) for v in (2, 4)]; CK = ("M2", "M1")
HARIC = ("BTC", "ETH", "USDC", "TUSD", "FDUSD", "USDP", "DAI", "EUR", "GBP", "AUD", "PAXG", "XAUT", "USD1", "RLUSD", "USDE", "XUSD", "BFUSD", "U", "KGST")
def rsi(c, n=14):
    f = c.diff(); a, b = (x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() for x in (f.clip(lower=0), -f.clip(upper=0))); return 100 - 100 / (1 + a / b.where(b > 0))
def olcu(d):
    """Aday başına karar dakikası maskesi (mumun son dakikası) + düşmüş maskesi; yalnız t ve öncesi kullanılır"""
    tp = d.h.rolling(10080, min_periods=10080).max(); lq = d.qv.rolling(1440, min_periods=1440).sum() >= 1e5; dus = {D: (d.c <= (1 - D) * tp) & lq for D in (.25, .40)}; M = {}
    for z in (15, 60):
        g = d.resample(f"{z}min"); r = g.agg({"o": "first", "h": "max", "l": "min", "c": "last", "qv": "sum", "tbq": "sum"}); tam = g.size() == z
        rd = rsi(r.c).rolling(4, min_periods=4).min(); hk = r.qv / r.qv.rolling(96, min_periods=96).mean().shift(1); dn = (r.c > r.o) & (r.c > r.h.shift(1)) & (r.tbq >= .52 * r.qv) & tam; son = r.index + pd.Timedelta(minutes=z - 1)
        for D in (.25, .40):
            for q in (25, 30):
                for v in (2, 4): M[(z, D, q, v)] = pd.Series((dn & (rd <= q) & (hk >= v)).values, index=son).reindex(d.index, fill_value=False) & dus[D]
    return M, dus[.25]
def is_(coin):
    s = coin + "USDT"; R, P = [], []
    try:
        for a in pd.period_range("2026-06", "2026-11", freq="M"):
            x = K.al(f"{K.ARSIV}/data/spot/monthly/klines/{s}/1m/{s}-1m-{a}.zip")
            if x is not None: P.append(K.zip_oku(x.content))
        e = K.oku(s, [str(x.date()) for x in pd.date_range("2026-12-01", SON)])
        if e is not None: P.append(e.reset_index())
        if not P: return []
        d = pd.concat(P).drop_duplicates("t").set_index("t").sort_index()[["o", "h", "l", "c", "qv", "tbq"]].astype(float); ix = pd.date_range(d.index[0], d.index[-1], freq="min"); d = duz(d, ix)
        if len(d) < 15000 or d.c.std() / d.c.mean() < .004: return []
        M, dus = olcu(d); o, h, l, c = (d[k].values for k in "ohlc"); n = len(d); i0 = max(ix.searchsorted(BAS), 10080); rg = np.random.default_rng(int(hashlib.md5(coin.encode()).hexdigest()[:8], 16))
        def ekle(i, q):
            i += 1
            if i + 1440 > n: return
            O, Y, D, C_ = (x[i:i + 1440].copy() for x in (o, h, l, c)); g = O[0]
            R.append((coin, ix[i - 1], q, tek(O, Y, D, C_, .06, .10) - M2, tek(O, Y, D, C_, .03, None, (.03, .03)) - M2, Y.max() / g - 1, D.min() / g - 1))
        for q, g in enumerate(GR):
            son = -10**9
            for i in np.flatnonzero(M[g].values[i0:]) + i0:
                if i >= son + 720: son = i; ekle(int(i), q)
        z = np.flatnonzero(dus.values[i0:]) + i0
        for i in (rg.choice(z, min(len(z), 60), replace=False) if len(z) else []): ekle(int(i), -1)
        return R
    except Exception as x: return [("hata", f"{coin} {type(x).__name__} {str(x)[:80]}")]
def ad(g): return f"{'15 dk' if g[0] == 15 else '1 saat'}, 7 günlük tepeden ≥%{100*g[1]:.0f} düşmüş, RSI ≤{g[2]}, hacim ≥{g[3]} kat"
def main():
    kontrol(H, "DIP-DONUS-v1"); t0 = time.time()
    if HT.SAHTE: L_ = [f"S{i}" for i in range(40)]
    else: L_ = sorted({p.split("/")[-2][:-4] for p in K.s3_liste("data/spot/monthly/klines/")[0] if p.split("/")[-2].endswith("USDT")}); L_ = [c for c in L_ if not c.endswith(("UP", "DOWN", "BULL", "BEAR")) and c not in HARIC]
    R = []
    with ProcessPoolExecutor(16) as ex:
        for i, z in enumerate(ex.map(is_, L_, chunksize=2)):
            R += z
            if i % 100 == 99: print(f"{i+1}/{len(L_)} · {len(R):,} · {time.time()-t0:.0f} sn", flush=True)
    ht = [z for z in R if z[0] == "hata"]; print("hata", len(ht), ht[:3], flush=True); T = pd.DataFrame([z for z in R if z[0] != "hata"], columns=["coin", "t", "q", "M2", "M1", "mfe", "mae"]); T = T[(T.t >= BAS) & (T.t < SON)]; T["d"] = np.where(T.t < BOL, "secim", "sinav")
    X = lambda q, d: T[(T.q == q) & (T.d == d)]; f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; y = lambda x: f"%{100*x:.0f}" if x == x else "—"
    L = ["# 🪂 Sert düşmüş coinde hacimli dönüş", "", f"{T.coin.nunique()} coin · seçim Temmuz-Ekim, sınav 1 Kasım-30 Aralık 2026 · spec `{H}` · 24 saat, yön başı %0,20 masraf", "", "| Kural | Sinyal (seçim / sınav) | +%10 gördü | +%20 gördü | −%5 gördü | Net: stop %6 hedef %10 | Net: stop %3, tepeden %3 |", "|---|---|---|---|---|---|---|"]
    def sat(n, q): w = lambda g, yy: " / ".join(yy(g(x)) for x in (X(q, "secim"), X(q, "sinav"))); return f"| {n} | {w(len, str)} | {w(lambda x: (x.mfe >= .1).mean(), y)} | {w(lambda x: (x.mfe >= .2).mean(), y)} | {w(lambda x: (x.mae <= -.05).mean(), y)} | {w(lambda x: x.M2.mean(), f)} | {w(lambda x: x.M1.mean(), f)} |"
    sk = lambda a: X(a[0], "secim")[a[1]].mean() if len(X(a[0], "secim")) >= 100 else -9; b, ck = max([(q, k) for q in range(len(GR)) for k in CK], key=sk); L += [sat(ad(GR[q]), q) for q in sorted(range(len(GR)), key=lambda q: -max(sk((q, k)) for k in CK))] + [sat("**Düşmüş coinde rastgele an**", -1)]
    T["net"] = T[ck]; s, rs = X(b, "sinav"), X(-1, "sinav"); gun = lambda z: z.groupby(z.t.dt.date).net.agg(["sum", "count"]); G, Gr = gun(s), gun(rs); ix = sorted(set(G.index) | set(Gr.index)); G, Gr = (a.reindex(ix).fillna(0).values for a in (G, Gr)); J = np.random.default_rng(5).integers(0, len(ix), (2000, len(ix))); A_, B_ = G[J].sum(1), Gr[J].sum(1); pay = float((A_[:, 0] / np.maximum(A_[:, 1], 1) > B_[:, 0] / np.maximum(B_[:, 1], 1)).mean())
    en = s.groupby("coin").net.sum().nlargest(3).index; x3 = s[~s.coin.isin(en)].net.mean(); gec = s.net.mean() > 0 and pay >= .9 and x3 > 0 and len(s) >= 60; B = T[T.q == b]
    L += ["", f"## Karar: {'GEÇTİ' if gec else 'geçmedi'} — {ad(GR[b])} · {'stop %6 hedef %10' if ck == 'M2' else 'stop %3, tepeden %3'}", "", f"Sınav: {len(s)} sinyal, net {f(s.net.mean())}, kazanan {y((s.net > 0).mean())}, rastgeleden iyi olma güveni %{100*pay:.0f}, en iyi 3 coin ({', '.join(en)}) hariç {f(x3)}", "", "Ay ay net: " + " · ".join(f"{a} {f(g.net.mean())} ({len(g)})" for a, g in B.groupby(B.t.dt.strftime("%Y-%m"))), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]
    print("\n".join(L)); open(f"{HT.OUT}/hacim_dip_donus_rapor.md", "w").write("\n".join(L)); T.to_csv(f"{HT.KOK}/veri/gil/dip_donus.csv", index=False)
if __name__ == "__main__": main()
