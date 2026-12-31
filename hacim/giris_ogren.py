# GIRIS-CIKIS-OGREN-v1: giriş ve çıkış kuralı arşiv + canlı sinyallerin sonucuyla her gün yeniden sınanır. python -m hacim.giris_ogren
import os, json, time, hashlib, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.cikis_ogren as CO
SP = open(f"{HT.KOK}/spec_giris_cikis_ogren.json", "rb").read(); H = hashlib.sha256(SP).hexdigest()[:12]; DK = pd.Timedelta(minutes=1); DUZ = 2 * CO.M - .004      # CO.cikis yön başı %0,40 düşer; burada %0,20
KJ, DJ = f"{HT.OUT}/iz_giris_kural.json", f"{HT.OUT}/iz_giris_durum.json"; GA = [None] + [(e, b) for e in (.04, .06, .08, .10) for b in (3, 5, 10)]
def is_(a):
    """Döner: giriş adayı başına net (şampiyon çıkışla), çıkış adayı başına net (şampiyon girişle)"""
    coin, t, tur, qs, gs, G = a; t = pd.Timestamp(t); ix = pd.date_range(t - 15 * DK, t + 1455 * DK, freq="min")
    try:
        if tur == "canli": d = [x for j in range(2) if (x := C.kl(coin + "USDT", "1m", 1000, startTime=int((ix[0] + j * 1000 * DK).timestamp() * 1000))) is not None]; d = pd.concat(d) if d else None
        else: d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], t, ix[-1])}))
        if d is None: return None
        d = d[~d.index.duplicated()]; ix = ix[ix <= d.index[-1]]; d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c = (d[s].values.astype(float) for s in "ohlc"); i = 16
        if len(d) < 1400 or np.isnan(o[8:]).any(): return None
        p = c[i - 1]; h5 = p / l[i - 5:i].min() - 1; cik = lambda e, q: CO.cikis(o[e:], h[e:], l[e:], c[e:], q) + DUZ
        def gir(g): return i if g is None or h5 < g[0] else i + g[1] if c[i + g[1] - 1] > p else None
        gi = [cik(e, qs) if (e := gir(g)) is not None else 0. for g in GA]; e = gir(gs); return h5, gi, [cik(e, q) if e is not None else 0. for q in G]
    except Exception as x: return f"{type(x).__name__} {str(x)[:80]}"
def pay(f, w, gun, n=2000):
    g = pd.DataFrame(dict(f=f * w, g=gun)).groupby("g").f.sum().values; r = np.random.default_rng(7); return float((g[r.integers(0, len(g), (n, len(g)))].sum(1) > 0).mean()) if len(g) else 0.
def sina(N, T, m, D, ad, bugun):
    """N: sinyal x aday; m: şampiyon sütunu; D: durum sözlüğü (seri sayacı). Döner: (aday sütunu, özet, terfi)"""
    k = {d: (T.d == d).values for d in ("secim", "sinav", "canli")}; w = T.w.values; o = lambda d, j: np.average(N[k[d], j], weights=w[k[d]]) if k[d].any() else np.nan
    b = int(np.argmax([o("secim", j) for j in range(N.shape[1])])); r = dict(aday={d: o(d, b) for d in k}, samp={d: o(d, m) for d in k}, n={d: int(k[d].sum()) for d in k})
    if b == m: D.pop(ad, None); return b, r, False
    r["pay"] = pay(N[k["sinav"], b] - N[k["sinav"], m], w[k["sinav"]], T.s[k["sinav"]].dt.date.values); gec = r["aday"]["secim"] > r["samp"]["secim"] and r["pay"] >= .90 and r["n"]["canli"] >= 100 and r["aday"]["canli"] >= r["samp"]["canli"]
    e = D.get(ad) or {}; gunler = [g for g in (e.get("gunler") or []) if e.get("b") == b and g != bugun]; dun = str((pd.Timestamp(bugun) - pd.Timedelta(days=1)).date()); gunler = gunler if gunler and gunler[-1] == dun else []; D[ad] = dict(b=b, gunler=gunler + [bugun]) if gec else {}; r["seri"] = len(D[ad].get("gunler", [])); ter = r["seri"] >= 3
    if ter: D.pop(ad)
    return b, r, ter
def main():
    t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert HT.SAHTE or T.coin.nunique() > 100; T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(hours=24, minutes=20)) & ~E.coin.str.contains("·α")]; T = pd.concat([T[["coin", "s", "w", "d", "gr"]], pd.DataFrame(dict(coin=E.coin, s=E.t, w=1., d="canli", gr=E.grup))], ignore_index=True); R = []
    for _, g in T.sort_values("s").groupby([T.d == "canli", "coin"]):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(r)
    T = pd.DataFrame(R)[["coin", "s", "w", "d", "gr"]]; T = T[T.gr.isin(["sessiz", "hareketli"])].reset_index(drop=True)
    gs = C.giris_kural(); qs = {g: (tuple(C.kural(g)) + (None,))[:5] for g in ("sessiz", "hareketli")}; GC = {g: list(dict.fromkeys([qs[g]] + CO.G)) for g in qs}
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(is_, [(r.coin, str(r.s), "canli" if r.d == "canli" else "ars", qs[r.gr], gs, GC[r.gr]) for r in T.itertuples()], chunksize=10))
    ht = [z for z in Z if isinstance(z, str)]; print("hata", len(ht), ht[:3], "boş", sum(z is None for z in Z), flush=True); ok = [isinstance(z, tuple) for z in Z]; T = T[ok].reset_index(drop=True); Z = [z for z in Z if isinstance(z, tuple)]
    D = json.load(open(DJ)) if os.path.exists(DJ) else {}; bugun = str((C.simdi() + C.TR).date()); f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; ga = lambda g: "hemen gir" if g is None else f"5 dakikada ≥%{100*g[0]:.0f} yükseldiyse {g[1]} dakika teyit bekle"; ca = lambda q: f"stop %{100*q[0]:.0f}" + (f", +%{100*q[1]:.0f} sonrası tepeden %{100*q[2]:.0f} geri çekilince" if q[1] < 1 else "") + (f", hedef +%{100*q[4]:.0f}" if q[4] else "") + f", en çok {q[3]//60} saat"
    def yaz(ba, s, a, r, ter):
        b = s == a; return [f"## {ba}", "", "| | Bugünkü kural | En iyi aday |", "|---|---|---|", f"| Kural | {s} | {'aynısı' if b else a} |"] + [f"| {n} ({r['n'][d]} sinyal) | {f(r['samp'][d])} | {f(r['aday'][d])} |" for d, n in (("secim", "Seçim, 150 gün"), ("sinav", "Sınav, son 45 gün"), ("canli", "Canlıda yakalananlar"))] + ["", "**Sonuç:** " + ("bugünkü kural zaten en iyisi" if b else "✅ YENİ KURALA GEÇİLDİ" if ter else f"aday kapıdan geçti, {r['seri']}/3 gün" if r["seri"] else f"bugünkü kural kaldı (adayın sınavda üstün olma güveni %{100*r['pay']:.0f}, gereken %90; canlıda en az 100 sinyal ve geri kalmamak şart)"), ""]
    L = ["# 🚪 Giriş ve çıkış: her gün kendini sınayan kurallar", "", f"{C.simdi()+C.TR:%d.%m.%Y %H:%M} (TR) · {len(T):,} sinyal · spec `{H}` · yön başı %0,20 masraf, sinyal başına net", ""]; N = np.array([z[1] for z in Z]); b, r, ter = sina(N, T, GA.index(gs), D, "giris", bugun); L += yaz("Giriş", ga(gs), ga(GA[b]), r, ter); deg = []
    if ter and not HT.SAHTE: json.dump(dict(esik=GA[b][0] if GA[b] else None, bekle=GA[b][1] if GA[b] else 0, gun=bugun), open(KJ, "w")); deg.append("giriş")
    SJ = f"{HT.OUT}/iz_sampiyon.json"; SM = json.load(open(SJ)) if os.path.exists(SJ) else {}
    for g in qs:
        k = (T.gr == g).values
        if (T.d[k] == "secim").sum() < 50 or (T.d[k] == "sinav").sum() < 50: continue
        N = np.array([z[2] for z, x in zip(Z, k) if x]); b, r, ter = sina(N, T[k].reset_index(drop=True), 0, D, "cikis_" + g, bugun); L += yaz(f"Çıkış — {g} coinler", ca(qs[g]), ca(GC[g][b]), r, ter)
        if ter and g in SM and not HT.SAHTE: SM[g]["kural"] = list(GC[g][b]); json.dump(SM, open(SJ, "w"), indent=1); deg.append("çıkış " + g)
    json.dump(D, open(DJ, "w"), indent=1); L += [f"Bugün değişen: {', '.join(deg) or 'yok'}", "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_giris_cikis_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
