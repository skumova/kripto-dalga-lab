# ERKEN-IZ-v1: sessizlikte küçük alımlar (TLM) / sessizlikten patlama (AMP). python -m hacim.erken_iz
import os, hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from hacim.cikis_akilli import tek
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_erken_iz.json", "rb").read()).hexdigest()[:12]; M2 = .004
GR = [("A", k, a, p) for k in (5, 15, 30) for a in (.55, .65) for p in (0, 1)] + [("B", k, a, p) for k in (50, 150) for a in (.55, .65) for p in (0, 1)]
BAS, BOL, SON = pd.Timestamp("2026-07-01"), pd.Timestamp("2026-11-01"), pd.Timestamp("2026-12-31")
def olcu(d):
    """d: dakikalık tam indeks. Döner: aday başına bool maske + sessiz maskesi; yalnız t ve öncesi kullanılır"""
    v, tb, c = d.qv, d.tbq, d.c; r = lambda x, w: x.rolling(w, min_periods=w).sum(); T7 = r(v, 10080).shift(360) / 10080; T7 = T7.where(T7 > 0)
    se = r(v, 330).shift(30) / 330; gen = d.h.rolling(180, min_periods=180).max().shift(16) / d.l.rolling(180, min_periods=180).min().shift(16) - 1; ses = (se <= .5 * T7) & (gen <= .02) & (r(v, 1440) >= 5e4)
    v15, v3 = r(v, 15), r(v, 3); a15, a3 = r(tb, 15) / v15.where(v15 > 0), r(tb, 3) / v3.where(v3 > 0); d15, d5 = c / c.shift(15) - 1, c / c.shift(5) - 1; pat = v.rolling(15, min_periods=15).max() > 50 * T7; on = (v15 / 15 >= 10 * T7).astype(float).rolling(1380, min_periods=1).max().shift(180) > 0; M = {}
    for g in GR:
        m = (ses & ~pat & (v15 / 15 >= g[1] * se.clip(lower=1e-3)) & (v15 >= 1000) & (a15 >= g[2]) & d15.between(.008, .035)) if g[0] == "A" else (ses & (v3 / 3 >= g[1] * T7) & (a3 >= g[2]) & d5.between(.015, .05)); M[g] = (m & on) if g[3] else m
    return M, ses
def duz(d, ix):
    d = d[~d.index.duplicated()].reindex(ix); d["c"] = d.c.ffill()
    for s in "ohl": d[s] = d[s].fillna(d.c)
    for s in ("qv", "tbq"): d[s] = d[s].fillna(0).astype(float)
    return d
def is_(coin):
    s = coin + "USDT"; R = []
    try:
        P = []
        for a in pd.period_range("2026-06", "2026-11", freq="M"):
            x = K.al(f"{K.ARSIV}/data/spot/monthly/klines/{s}/1m/{s}-1m-{a}.zip")
            if x is not None and getattr(x, "status_code", 200) == 200: P.append(K.zip_oku(x.content))
        if P or True:
            e = K.oku(s, [str(x.date()) for x in pd.date_range("2026-12-01", SON)])
            if e is not None: P.append(e.reset_index())
        if not P: return []
        d = pd.concat(P).drop_duplicates("t").set_index("t").sort_index()[["o", "h", "l", "c", "qv", "tbq"]].astype(float); ix = pd.date_range(d.index[0], d.index[-1], freq="min"); d = duz(d, ix)
        if len(d) < 15000 or d.c.std() / d.c.mean() < .004: return []
        M, ses = olcu(d); o, h, l, c = (d[k].values for k in "ohlc"); n = len(d); i0 = max(ix.searchsorted(BAS), 10440); rg = np.random.default_rng(abs(hash(coin)) % 2**32 if False else int(hashlib.md5(coin.encode()).hexdigest()[:8], 16))
        def ekle(i, ad):
            i += 1
            if i + 1440 > n: return
            g = o[i]; mf = h[i:i + 1440].max() / g - 1; R.append((coin, ix[i - 1], ad, tek(o[i:i + 1440].copy(), h[i:i + 1440].copy(), l[i:i + 1440], c[i:i + 1440], .06, .10) - M2, mf, h[i:i + 60].max() / g - 1, l[i:i + 1440].min() / g - 1))
        for q, g in enumerate(GR):
            son = -10**9
            for i in np.flatnonzero(M[g].values[i0:]) + i0:
                if i >= son + 720: son = i; ekle(int(i), q)
        z = np.flatnonzero(ses.values[i0:]) + i0
        for i in (rg.choice(z, min(len(z), 60), replace=False) if len(z) else []): ekle(int(i), -1)
        return R
    except Exception as x: return [("hata", f"{coin} {type(x).__name__} {str(x)[:80]}")]
def canli(coin, bas, bit):
    d = [x for j in range(40) if (t := pd.Timestamp(bas) - pd.Timedelta(days=8.3) + pd.Timedelta(minutes=1000 * j)) < pd.Timestamp(bit) and (x := C.kl(coin + "USDT", "1m", 1000, startTime=int(t.timestamp() * 1000))) is not None and len(x)]; d = pd.concat(d).sort_index(); d = duz(d, pd.date_range(d.index[0], min(d.index[-1], pd.Timestamp(bit)), freq="min")); M, _ = olcu(d); return {g: [(t, d.c[t]) for t in m.index[m & (m.index >= bas)]][:1] for g, m in M.items()}
def ad(g): return (f"Sessiz alım ≥{g[1]} kat" if g[0] == "A" else f"Patlama ≥{g[1]} kat") + f", alıcı ≥%{100*g[2]:.0f}" + (", önce patlama" if g[3] else "")
def main():
    kontrol(H, "ERKEN-IZ-v1"); t0 = time.time()
    if HT.SAHTE: L_ = [f"S{i}" for i in range(40)]
    else: L_ = sorted({p.split("/")[-2][:-4] for p in K.s3_liste("data/spot/monthly/klines/")[0] if p.split("/")[-2].endswith("USDT")}); L_ = [c for c in L_ if not c.endswith(("UP", "DOWN", "BULL", "BEAR")) and c not in ("BTC", "ETH", "USDC", "TUSD", "FDUSD", "USDP", "DAI", "EUR", "GBP", "AUD", "PAXG", "XAUT", "USD1", "RLUSD", "USDE", "XUSD", "BFUSD", "U", "KGST")]
    R = []
    with ProcessPoolExecutor(16) as ex:
        for i, z in enumerate(ex.map(is_, L_, chunksize=2)):
            R += z
            if i % 100 == 99: print(f"{i+1}/{len(L_)} · {len(R):,} · {time.time()-t0:.0f} sn", flush=True)
    ht = [z for z in R if z[0] == "hata"]; print("hata", len(ht), ht[:3], flush=True); T = pd.DataFrame([z for z in R if z[0] != "hata"], columns=["coin", "t", "q", "net", "mfe", "h1", "mae"]); T["d"] = np.where(T.t < BOL, "secim", "sinav"); T = T[(T.t >= BAS) & (T.t < SON)]; X = lambda q, d: T[(T.q == q) & (T.d == d)]; f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; y = lambda x: f"%{100*x:.0f}" if x == x else "—"
    L = ["# 🌱 Erken iz: TLM ve AMP benzerlerini yükselmeden yakalama", "", f"{T.coin.nunique()} coin · seçim Temmuz-Ekim, sınav 1 Kasım-30 Aralık 2026 · spec `{H}` · stop %6, hedef %10, 24 saat, yön başı %0,20 masraf", "", "| İz | Sinyal (seçim / sınav) | +%10 gördü | +%20 gördü | 1 saatte +%5 | −%5 gördü | Net |", "|---|---|---|---|---|---|---|"]
    def sat(n, q): a, b = X(q, "secim"), X(q, "sinav"); w = lambda g, yy: " / ".join(yy(g(x)) for x in (a, b)); return f"| {n} | {len(a)} / {len(b)} | {w(lambda x: (x.mfe >= .1).mean(), y)} | {w(lambda x: (x.mfe >= .2).mean(), y)} | {w(lambda x: (x.h1 >= .05).mean(), y)} | {w(lambda x: (x.mae <= -.05).mean(), y)} | {w(lambda x: x.net.mean(), f)} |"
    sr = sorted(range(len(GR)), key=lambda q: -(X(q, "secim").net.mean() if len(X(q, "secim")) >= 100 else -9)); L += [sat(ad(GR[q]), q) for q in sr] + [sat("**Rastgele sessiz an**", -1)]; b = sr[0]; s, rs = X(b, "sinav"), X(-1, "sinav")
    gun = lambda z: z.groupby(z.t.dt.date).net.agg(["sum", "count"]); G, Gr = gun(s), gun(rs); ix = sorted(set(G.index) | set(Gr.index)); G, Gr = G.reindex(ix).fillna(0).values, Gr.reindex(ix).fillna(0).values; r = np.random.default_rng(5); J = r.integers(0, len(ix), (2000, len(ix))); A_, B_ = G[J].sum(1), Gr[J].sum(1); pay = float(np.nanmean((A_[:, 0] / np.maximum(A_[:, 1], 1)) > (B_[:, 0] / np.maximum(B_[:, 1], 1)))); en = s.groupby("coin").net.sum().nlargest(3).index; x3 = s[~s.coin.isin(en)].net.mean(); gec = s.net.mean() > 0 and pay >= .9 and x3 > 0 and len(s) >= 60; kat = (s.mfe >= .1).mean() / max((rs.mfe >= .1).mean(), 1e-9)
    L += ["", f"## Karar: {'GEÇTİ' if gec else 'geçmedi'} — {ad(GR[b])}", "", f"Sınav: {len(s)} sinyal, net {f(s.net.mean())}, rastgeleden iyi olma güveni %{100*pay:.0f}, en iyi 3 coin ({', '.join(en)}) hariç {f(x3)}; +%10 görme rastgelenin {kat:.1f} katı"]
    if not HT.SAHTE:
        L += ["", "## İlham veren iki örnek (sınava dahil değil)", ""]
        for c_, a_, z_ in (("TLM", "2027-01-01 12:00", "2027-01-01 15:30"), ("AMP", "2026-12-31 09:00", "2026-12-31 13:00")):
            try: Q = canli(c_, a_, z_); L.append(f"- **{c_}:** " + (" · ".join(f"{ad(g)}: {v[0][0]+C.TR:%H:%M} {v[0][1]:.6g} $" for g, v in Q.items() if v) or "hiçbir aday yakalamadı"))
            except Exception as x: L.append(f"- {c_}: {type(x).__name__} {x}")
    L += ["", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_erken_iz_rapor.md", "w").write("\n".join(L)); T.to_csv(f"{HT.KOK}/veri/gil/erken_iz.csv", index=False)
if __name__ == "__main__": main()
