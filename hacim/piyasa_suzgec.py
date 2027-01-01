# PIYASA-SUZGEC-v1: iz anında piyasa uygun mu? python -m hacim.piyasa_suzgec
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.giris_ogren as GO
from hacim.hedef_uzat import ilkler
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_piyasa_suzgec.json", "rb").read()).hexdigest()[:12]
AD = {"b60>0": "BTC son 1 saat artıda", "b240>0": "BTC son 4 saat artıda", "b1440>0": "BTC son 24 saat artıda", "b60>0&b240>0": "BTC 1 ve 4 saat artıda", "b240>0&b1440>0": "BTC 4 ve 24 saat artıda", "ema15": "BTC 15 dk'lık ortalamasının üstünde", "ema4s": "BTC 4 saatlik ortalamasının üstünde", "ema15&ema4s": "BTC iki ortalamanın da üstünde", "b60<0": "BTC düşerken gelen iz", "sakin": "BTC sakin (±%0,3)", "yalniz": "Son 1 saatte en çok 3 başka iz", "saat": "TR 03:00-15:00 arası"}
def btc(bas):
    g = [str(x.date()) for x in pd.date_range(bas.normalize() - pd.Timedelta(days=25), C.simdi().normalize())]; d = [K.oku("BTCUSDT", g)]; son = d[0].index[-1]
    while son < C.simdi() - pd.Timedelta(minutes=5):
        x = C.kl("BTCUSDT", "1m", 1000, startTime=int((son + pd.Timedelta(minutes=1)).timestamp() * 1000))
        if x is None or not len(x): break
        d.append(x); son = x.index[-1]
    d = pd.concat(d); return d[~d.index.duplicated()].c.astype(float).asfreq("min").ffill()
def suz(s, B, T):
    """Her sinyal anı için yalnız o dakikanın kapanışı ve öncesi"""
    ix = pd.DatetimeIndex(s); b = {w: B.pct_change(w).reindex(ix).values for w in (60, 240, 1440)}; e1, e4 = (B / B.ewm(span=300, adjust=False).mean() > 1).reindex(ix).values, (B / B.ewm(span=4800, adjust=False).mean() > 1).reindex(ix).values; tum = np.sort(T.s.values); yal = np.array([np.searchsorted(tum, t) - np.searchsorted(tum, t - np.timedelta64(60, "m")) for t in s.values]) <= 3; sa = (ix + C.TR).hour
    return {"b60>0": b[60] > 0, "b240>0": b[240] > 0, "b1440>0": b[1440] > 0, "b60>0&b240>0": (b[60] > 0) & (b[240] > 0), "b240>0&b1440>0": (b[240] > 0) & (b[1440] > 0), "ema15": e1, "ema4s": e4, "ema15&ema4s": e1 & e4, "b60<0": b[60] < 0, "sakin": np.abs(b[60]) <= .003, "yalniz": yal, "saat": (sa >= 3) & (sa < 15)}
def main():
    kontrol(H, "PIYASA-SUZGEC-v1"); t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert HT.SAHTE or T.coin.nunique() > 100; T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(hours=24, minutes=20)) & ~E.coin.str.contains("·α")]; T = ilkler(pd.concat([T[["coin", "s", "w", "d", "gr"]], pd.DataFrame(dict(coin=E.coin, s=E.t, w=1., d="canli", gr=E.grup))], ignore_index=True)); T = T[T.gr.isin(["sessiz", "hareketli"])].reset_index(drop=True)
    gs = C.giris_kural(); qs = {g: (tuple(C.kural(g)) + (None,))[:5] for g in ("sessiz", "hareketli")}; gi = GO.GA.index(gs)
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(GO.is_, [(r.coin, str(r.s), "canli" if r.d == "canli" else "ars", qs[r.gr], gs, []) for r in T.itertuples()], chunksize=10))
    print("hata", [z for z in Z if isinstance(z, str)][:3], sum(z is None for z in Z), flush=True); ok = [isinstance(z, tuple) for z in Z]; T = T[ok].reset_index(drop=True); T["net"] = [z[1][gi] for z in Z if isinstance(z, tuple)]; T = T[T.net != 0].reset_index(drop=True); M = pd.DataFrame(suz(T.s, btc(T.s.min()), T)); DN = ("secim", "sinav", "canli"); f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; o_ = lambda k: np.average(T.net[k], weights=T.w[k]) if k.any() else np.nan; ay = {d: (T.d == d).values for d in DN}
    def sat(n, k): return f"| {n} | " + " / ".join(f"%{100*(k & ay[d]).sum()/ay[d].sum():.0f}" for d in DN) + " | " + " / ".join(f(o_(k & ay[d])) for d in DN) + " | " + " / ".join(f(o_(~k & ay[d])) for d in DN) + " |"
    sec = [k for k in AD if M[k][ay["secim"]].mean() >= .25]; W = sorted(AD, key=lambda k: -(o_(M[k].values & ay["secim"]))); b = max(sec, key=lambda k: o_(M[k].values & ay["secim"])); k = M[b].values
    s = T[ay["sinav"]].assign(k=k[ay["sinav"]]); g = s.assign(n=s.net * s.w).groupby([s.s.dt.date, "k"]).agg(n=("n", "sum"), w=("w", "sum")).unstack(fill_value=0).values; r = np.random.default_rng(3); J = g[r.integers(0, len(g), (2000, len(g)))].sum(1); pay = float((J[:, 1] / np.maximum(J[:, 3], 1e-9) > J[:, 0] / np.maximum(J[:, 2], 1e-9)).mean()); gec = all(o_(k & ay[d]) > 0 for d in DN) and pay >= .9 and o_(k & ay["canli"]) > o_(~k & ay["canli"]); ayni = [x for x in AD if len({np.sign(o_(M[x].values & ay[d]) - o_(~M[x].values & ay[d])) for d in DN}) == 1]
    L = ["# 🧭 İz anında piyasa uygun mu?", "", f"{' / '.join(str(int(ay[d].sum())) for d in DN)} sinyal (seçim 150 gün / sınav son 45 gün / canlı) · spec `{H}` · yön başı %0,20 masraf", "", "| Süzgeç | Tutulan pay | Tutulanların neti | Elenenlerin neti |", "|---|---|---|---|", "| **Süzgeç yok** | %100 | " + " / ".join(f(o_(ay[d])) for d in DN) + " | — |"] + [sat(AD[x], M[x].values) for x in W]
    L += ["", f"## Karar: {'GEÇTİ' if gec else 'geçmedi'} — {AD[b]}", "", f"Sınavda tutulanların elenenlerden iyi olma güveni %{100*pay:.0f} (gereken %90)", "", "Üç dönemde de aynı yönde olanlar: " + ("; ".join(AD[x] + (" (+)" if o_(M[x].values & ay['sinav']) > o_(~M[x].values & ay['sinav']) else " (−)") for x in ayni) or "yok"), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_piyasa_suzgec_rapor.md", "w").write("\n".join(L)); T.assign(**{x: M[x] for x in AD}).to_csv(f"{HT.KOK}/veri/gil/piyasa_suzgec.csv", index=False)
if __name__ == "__main__": main()
