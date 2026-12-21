# Strateji turnuvası: ~60 alternatif (teknik gösterge × 1H/4H/1G, order-flow, kesitsel istatistik/finans faktörleri)
# aynı veri, aynı ölçü, ön-kayıtlı geçme kriteri. Ölçü: sinyal anındaki kapanıştan 8/24/72 saat sonrasına getiri − aynı andaki likit evrenin eşit ağırlıklı ortalaması.
import os, sys, json, time, hashlib, numpy as np, pandas as pd
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
from turnuva.gosterge import sinyaller, ema, atr, adx
SPEC_YOL = os.path.join(KOK, "spec_turnuva.json"); SPEC = json.load(open(SPEC_YOL)); HASH = hashlib.sha256(open(SPEC_YOL, "rb").read()).hexdigest()[:12]
OUT = os.path.join(KOK, "sonuc"); os.makedirs(OUT, exist_ok=True)
UF = SPEC["ufuklar_saat"]; ANA = SPEC["ana_ufuk_saat"]; AGG = dict(o="first", h="max", l="min", c="last", qv="sum", n="sum", tbq="sum")

def bar(d, kural):
    x = d.resample(kural, label="left", closed="left", origin="epoch").agg(AGG).dropna(subset=["c"])
    x.index = x.index + pd.Timedelta(kural); return x          # index = kapanış zamanı

def kos(P):
    t0 = time.time()
    # ---- saatlik panel (index = 1H mum kapanışı)
    C = pd.DataFrame({k: d.c for k, d in P.items()}); C.index = C.index + pd.Timedelta("1h"); C = C.sort_index().asfreq("1h").astype("float32")
    QV = pd.DataFrame({k: d.qv for k, d in P.items()}); QV.index = QV.index + pd.Timedelta("1h"); QV = QV.reindex(C.index).astype("float32")
    yas = C.notna().cumsum(); LIK = (QV.rolling(24, min_periods=20).sum() >= SPEC["evren"]["min_qv24"]) & (yas >= SPEC["evren"]["min_yas_saat"])
    coins = list(C.columns); ci = {k: i for i, k in enumerate(coins)}; ti = pd.Series(np.arange(len(C)), index=C.index)
    EX, FW = {}, {}
    for H in UF:
        f = (C.shift(-H) / C - 1).where(LIK); ort = f.mean(axis=1); EX[H] = f.sub(ort, axis=0).values.astype("float32"); FW[H] = f.values.astype("float32")   # eşit ağırlıklı likit evren ortalamasına göre (medyan sağa çarpıklıkta yanlı)
    btc = P["BTC"]; b4 = bar(btc, "4h"); rej = (ema(b4.c, 20) > ema(b4.c, 50)).reindex(C.index, method="ffill").values
    print(f"[panel] {C.shape} · {time.time()-t0:.0f} sn", flush=True)
    OLAY = {}   # sinyal adı → (zaman indeksleri, coin indeksleri)
    def ekle(ad, ts, cs):
        a, b = OLAY.get(ad, (np.array([], int), np.array([], int))); OLAY[ad] = (np.concatenate([a, ts]), np.concatenate([b, cs]))
    # ---- teknik göstergeler × zaman dilimi
    for k, d in P.items():
        if len(d) < 24 * 40: continue
        for tf, kural in SPEC["zaman_dilimleri"].items():
            x = d.copy(); x.index = x.index + pd.Timedelta("1h") if kural == "1h" else x.index
            x = x if kural == "1h" else bar(d, kural)
            if len(x) < 120: continue
            S = sinyaller(x.astype("float64"))
            for s in S.columns:
                t = S.index[S[s].values]; t = t[t.isin(ti.index)]
                if len(t): ekle(f"{s}·{tf}", ti[t].values, np.full(len(t), ci[k]))
    print(f"[teknik] {len(OLAY)} sinyal · {time.time()-t0:.0f} sn", flush=True)
    # ---- kesitsel (istatistik / finans faktörleri) — 4H kapanışlarında karar
    g = C.index[(C.index.hour % 4 == 0)]; Cg = C.loc[g]; Lg = LIK.loc[g]
    def kes(ad, M):
        M = (M & Lg).fillna(False).values; r, c_ = np.nonzero(M); ekle(ad, ti[g].values[r], c_)
    def rk(X): return X.where(Lg).rank(axis=1, pct=True)
    r24, r7, r30 = (Cg / C.shift(h).loc[g] - 1 for h in (24, 168, 720))
    lr = np.log(C).diff(); v30 = lr.rolling(720, min_periods=500).std().loc[g]
    kes("xs_momentum_7g_ust_dilim", rk(r7) >= 0.9)
    kes("xs_momentum_30g_oynaklik_ayarli", rk(r30 / v30) >= 0.9)
    kes("xs_momentum_30g_atla_7g", rk((1 + r30) / (1 + r7) - 1) >= 0.9)
    kes("xs_donus_24s_alt_dilim", rk(r24) <= 0.1)
    kes("xs_donus_24s_trendde", (rk(r24) <= 0.1) & (r30 > 0))
    kes("xs_dusuk_oynaklik", (rk(v30) <= 0.1) & (r30 > 0))
    kes("ts_momentum_30g_7g", (r30 > 0) & (r7 > 0) & (rk(r30) >= 0.7))
    bl = lr["BTC"]; cov = lr.mul(bl, axis=0).rolling(720, min_periods=500).mean() - lr.rolling(720, min_periods=500).mean().mul(bl.rolling(720, min_periods=500).mean(), axis=0)
    beta = (cov.div(bl.rolling(720, min_periods=500).var(), axis=0)).loc[g]; rb7 = np.log(1 + r7["BTC"])
    kes("xs_artik_momentum_7g", rk(np.log(1 + r7) - beta.mul(rb7, axis=0)) >= 0.9)
    kes("xs_dusuk_beta_trendde", (rk(beta) <= 0.1) & (r30 > 0))
    yuk = Cg / C.rolling(2160, min_periods=720).max().loc[g]; kes("zirveye_yakin_90g", (yuk >= 0.97) & (r30 > 0))
    q7, q30 = (QV.rolling(h, min_periods=int(h * 0.8)).sum().loc[g] for h in (168, 720))
    kes("hacim_ilgisi_artiyor", (q7 / (q30 / 30 * 7) >= 1.5) & (r7 > 0) & (r7 < 0.3))
    kes("btc_ye_gore_dayanikli_24s", (r24.sub(r24["BTC"], axis=0) > 0.03) & (r24["BTC"].values[:, None] < -0.02) & (r7 > 0))
    print(f"[kesitsel] toplam {len(OLAY)} sinyal · {time.time()-t0:.0f} sn", flush=True)
    return OLAY, EX, FW, rej, C.index, LIK.values

def degerlendir(OLAY, EX, FW, rej, idx, LIKv):
    ay = idx.strftime("%Y-%m").values; gun = idx.floor("D").values; D, S = SPEC["donemler"]["gelistirme"], SPEC["donemler"]["sakli_sinav"]
    R = []
    for ad, (t, c) in OLAY.items():
        ok = LIKv[t, c]; t, c = t[ok], c[ok]
        x = pd.DataFrame({"ay": ay[t], "gun": gun[t], "rej": rej[t], **{f"ex{H}": EX[H][t, c] for H in UF}, f"fw{ANA}": FW[ANA][t, c]}).dropna(subset=[f"ex{ANA}"])
        for faz, (a, b) in (("gel", D), ("sak", S)):
            y = x[(x.ay >= a) & (x.ay <= b)]
            if len(y) < 20: continue
            blok = pd.to_datetime(y.gun).dt.floor(f"{int(np.ceil(ANA / 24)) + 1}D")   # örtüşen ufuklar için blok kümeleme
            dg = y.groupby(blok.values)[f"ex{ANA}"].mean(); ma = y.groupby("ay")[f"ex{ANA}"].mean()
            R.append(dict(sinyal=ad, faz=faz, n=len(y), coin=None, **{f"ex{H}": 100 * y[f"ex{H}"].mean() for H in UF},
                          net=100 * (y[f"fw{ANA}"].mean() - SPEC["maliyet"]), kazanc=100 * (y[f"ex{ANA}"] > 0).mean(),
                          t=dg.mean() / dg.std() * np.sqrt(len(dg)) if len(dg) > 5 and dg.std() > 0 else np.nan, poz_ay=(ma > 0).mean(), ay_n=len(ma), poz_ay_n=int((ma > 0).sum()),
                          yukari=100 * y.loc[y.rej == True, f"ex{ANA}"].mean(), asagi=100 * y.loc[y.rej == False, f"ex{ANA}"].mean()))
    return pd.DataFrame(R)

def rapor(R):
    k = SPEC["gecme_kriteri"]; G = R[R.faz == "gel"].set_index("sinyal"); Sk = R[R.faz == "sak"].set_index("sinyal")
    G["gecti_gel"] = (G.n >= k["min_n"]) & (G[f"ex{ANA}"] >= k["min_ex_pct"]) & (G.t >= k["min_t"]) & (G.poz_ay >= k["min_poz_ay"])
    G = G.sort_values("t", ascending=False); f = lambda v, d=2: "—" if pd.isna(v) else f"{v:+.{d}f}"
    L = [f"# Strateji turnuvası — {SPEC['surum']}", "", f"Spec `{HASH}` · {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} · {len(G)} sinyal · geliştirme {SPEC['donemler']['gelistirme']} · saklı sınav {SPEC['donemler']['sakli_sinav']}", "",
         f"Ölçü: sinyal anındaki kapanıştan **{ANA} saat** sonrasına getiri − aynı andaki likit evrenin eşit ağırlıklı ortalaması (puan, %). t: örtüşmeyi önlemek için 2 günlük blok ortalamaları üzerinden. Net: maliyet (%{100*SPEC['maliyet']:.1f}) düşülmüş ham getiri.", "",
         f"**Geçme kriteri (ön-kayıt):** geliştirmede n ≥ {k['min_n']}, fark ≥ +{k['min_ex_pct']}, t ≥ {k['min_t']} (~{len(G)} test için çoklu test düzeltmesi), pozitif ay ≥ %{100*k['min_poz_ay']:.0f}; saklı sınavda fark > 0 ve ≥ {k['sak_min_poz_ay_n']}/4 ay pozitif.", ""]
    Y = G[G.gecti_gel]
    if len(Y):
        L += ["## 🏆 Geliştirmeyi geçenler → saklı sınav", "", "| Sinyal | Gel. fark | Gel. t | Saklı n | Saklı fark | Saklı pozitif ay | Saklı net | Sonuç |", "|---|---|---|---|---|---|---|---|"]
        for s, r in Y.iterrows():
            q = Sk.loc[s] if s in Sk.index else None
            ok = q is not None and q[f"ex{ANA}"] > 0 and q.poz_ay_n >= k["sak_min_poz_ay_n"]
            L.append(f"| **{s}** | {f(r[f'ex{ANA}'])} | {r.t:.1f} | {int(q.n) if q is not None else 0} | {f(q[f'ex{ANA}']) if q is not None else '—'} | {f'{q.poz_ay_n}/{q.ay_n}' if q is not None else '—'} | {f(q.net) if q is not None else '—'} | {'✅ TERFİ ADAYI' if ok else '❌'} |")
    else:
        L += ["## 🏆 Geliştirmeyi geçen sinyal yok", ""]
    G = G.join(Sk[[f"ex{ANA}", "poz_ay_n", "ay_n"]].add_suffix("_s"), how="left"); G = G[(G[f"ex{ANA}"] > 0) & (G[f"ex{ANA}_s"] > 0)]   # elenenler gösterilmez
    L += ["", "## Hem geçmişte hem saklı sınavda evrenin üstünde kalanlar (aday havuzu)", "", "| Sinyal | İşlem | Geçmiş fark (24s) | Geçmiş kârlı ay | Güç (t) | Saklı fark | Saklı kârlı ay |", "|---|---|---|---|---|---|---|"]
    L += [f"| {s} | {int(r.n):,} | {f(r[f'ex{ANA}'])} | %{100*r.poz_ay:.0f} | {f(r.t,1)} | {f(r[f'ex{ANA}_s'])} | {int(r.poz_ay_n_s)}/{int(r.ay_n_s)} |" for s, r in G.iterrows()]
    L += ["", f"<sub>Fark: puan (%), aynı andaki likit evren ortalamasına göre. Diğer {len(R[R.faz=='gel']) - len(G)} sinyal geçmişte ya da saklı sınavda evrenin gerisinde kaldığı için listelenmedi.</sub>"]
    return "\n".join(L), G, Sk
    L += ["", "## Tüm sinyaller (geliştirme dönemi, t'ye göre)", "", f"| Sinyal | n | fark 8s | fark {ANA}s | fark 72s | t | pozitif ay | evreni geçen % | net {ANA}s | BTC 4H yukarı | aşağı |", "|" + "---|" * 11]
    L += [f"| {'**'+s+'**' if r.gecti_gel else s} | {int(r.n):,} | {f(r.ex8)} | {f(r[f'ex{ANA}'])} | {f(r.ex72)} | {f(r.t,1)} | %{100*r.poz_ay:.0f} | %{r.kazanc:.0f} | {f(r.net)} | {f(r.yukari)} | {f(r.asagi)} |" for s, r in G.iterrows()]
    return "\n".join(L), G, Sk

if __name__ == "__main__":
    if os.environ.get("TURNUVA_SENTETIK"):
        rng = np.random.default_rng(1); t = pd.date_range("2024-01-01", "2026-11-30 23:00", freq="1h"); P = {}
        for k in ["BTC", "ETH"] + [f"C{i}" for i in range(int(os.environ["TURNUVA_SENTETIK"]))]:
            c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(t)))); P[k] = pd.DataFrame(dict(o=c, h=c * 1.004, l=c * 0.996, c=c, qv=rng.lognormal(14, 0.5, len(t)), n=rng.poisson(500, len(t)).astype(float), tbq=0.0), index=t).astype("float32"); P[k]["tbq"] = P[k].qv * rng.uniform(0.4, 0.6, len(t))
    else:
        from gil.veri import panel; P = panel()
        P = {k: d for k, d in P.items() if not (pd.Series([k]).str.fullmatch(r"[A-Z]{3,6}B").iat[0] and k not in ("BNB", "ARB", "ORB", "COMB", "SUB", "CRB") and float(d.c.iloc[-1]) > 5)}
    OLAY, EX, FW, rej, idx, LIKv = kos(P); del P
    R = degerlendir(OLAY, EX, FW, rej, idx, LIKv); R.to_csv(f"{OUT}/turnuva_sonuc.csv", index=False)
    md, G, Sk = rapor(R); open(f"{OUT}/turnuva_rapor.md", "w").write(md); print(md[:6000])
