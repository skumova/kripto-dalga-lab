# CANLI-IZ-v1: dakikada bir canlı iz takibi. BITIS="2026-12-28T20:00" SURE=20400 python -m hacim.canli_iz
import os, json, time, subprocess, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K
CSV, MD, ESK = f"{HT.OUT}/canli_iz.csv", f"{HT.OUT}/canli_iz.md", f"{HT.OUT}/canli_iz_esik.json"; F = [k for k in K.AD if not k.startswith("btc")] + ["btc5", "btc60"]; M = .004; DK = pd.Timedelta(minutes=1); TR = pd.Timedelta(hours=3)
simdi = lambda: pd.Timestamp.now("UTC").tz_localize(None)
AMAP = {}
def alpha_al(q):
    import requests
    for i in range(3):
        try:
            r = requests.get(f"{A.ALPHA_API}/alpha-trade/klines", params=q, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200: return r.json().get("data")
        except Exception: pass
        time.sleep(1 + i)
    return None
def kl(s, iv, n, **q):
    k = alpha_al({"symbol": AMAP[s], "interval": iv, "limit": n, **q}) if s in AMAP else A.get("klines", {"symbol": s, "interval": iv, "limit": n, **q})
    if not k: return None
    d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7], x[8], x[10])), int(x[6])] for x in k], columns=["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]); d["kapali"] = d.ct <= time.time() * 1000; d.index = pd.to_datetime(d.t, unit="ms"); return d.drop(columns=["t", "ct"])
def temiz(d, ix):
    d = d.reindex(ix); d["c"] = d.c.ffill().bfill()
    for s in "ohl": d[s] = d[s].fillna(d.c)
    for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
    return d
def sessizler(ex, ac):
    S = {}
    for c, d in zip(ac, ex.map(lambda c: kl(c + "USDT", "1h", 60), ac)):
        if d is None or len(d) < 50: continue
        sa = simdi().floor("h"); d = d.reindex(d.index.union([sa])) if sa not in d.index else d; rg = d.h / d.l - 1; q24 = d.qv.rolling(24).sum().shift(1); S[c] = pd.DataFrame(dict(ses=(rg.rolling(24).max().shift(1) < .03) & (q24 >= 3e4), q24=q24, c=d.c))
    return S
def puanla(m, buf, c, pr, ix, b):
    D = {q: temiz(buf[c + q], ix) for q in pr if c + q in buf}; X = K.ozellik(D, ix); X["btc5"], X["btc60"] = b.pct_change(5).reindex(ix), b.pct_change(60).reindex(ix); return X.replace([np.inf, -np.inf], np.nan), D["USDT"]
def sonuc(E):
    for i, r in E[E.net60.isna()].iterrows():
        g0 = pd.Timestamp(r.t) + DK
        if simdi() < g0 + 61 * DK: continue
        d = kl(r.coin + "USDT", "1m", 60, startTime=int(g0.timestamp() * 1000))
        if d is None or not len(d): continue
        g = d.o.iloc[0]; e = d.c.iloc[-1] / g - 1
        for q in d.itertuples():
            if q.l <= .96 * g: e = min(.96, q.o / g) - 1; break
            if q.h >= 1.10 * g: e = .10; break
        E.loc[i, ["giris", "yuksek60", "dusuk60", "net60"]] = [g, d.h.max() / g - 1, d.l.min() / g - 1, e - 2 * M]
    return E
def yaz(E, O, say, es, bas):
    yakin = bas
    E.to_csv(CSV, index=False, float_format="%.6g"); T_ = E; E = E[pd.to_datetime(E.t) >= simdi() - pd.Timedelta(hours=16)] if len(E) else E; O = [o for o in O if o[1] >= simdi() - pd.Timedelta(hours=16)]; f = lambda x: f"{x:.5g}"; s = lambda t: f"{pd.Timestamp(t)+TR:%H:%M}"; B = T_.dropna(subset=["net60"])
    L = [f"# 👣 Canlı iz takibi — {simdi()+TR:%d.%m.%Y %H:%M} (TR)", "", f"Dakikada bir {say} coin izleniyor (bütün Binance spot USDT + {len(AMAP)} Alpha). **Alım listesi değildir: geçmişte 100 izden yalnız birkaçı patladı.**", "", *([f"İze en yakın 5 (1,00 = eşik): {yakin}", ""] if yakin else []), "## Yakalanan izler", ""]
    L += ["| Saat | Coin | Tür | Midas | Güç | Fiyat | Son 60 dk | Sonraki 60 dk en çok | en az |", "|---|---|---|---|---|---|---|---|---|"] + [f"| {s(r.t)} | {r.coin} | {r.grup} | {'✅' if r.midas else '—'} | {'🔥 güçlü' if r.guc == 2 else 'iz' if r.guc == 1 else 'hafif'} | {f(r.fiyat)} | %{100*r.d60:+.1f} | {'%'+format(100*r.yuksek60,'+.1f') if pd.notna(r.yuksek60) else 'bekliyor'} | {'%'+format(100*r.dusuk60,'+.1f') if pd.notna(r.dusuk60) else ''} |" for r in E.sort_values("t", ascending=False).head(40).itertuples()] if len(E) else ["Henüz yok."]
    L += ["", "## Bugün patlayanlar (saatlik mumda +%8)", ""] + ([f"- {s(h)} {c}: %{100*y:+.0f} · {'önceden iz var ('+s(z)+')' if z else 'önceden iz yok'}" for c, h, y, z in O] or ["Henüz yok."])
    if len(B): L += ["", "## Karne (28.12'den beri)", ""] + [f"- {ad}: {len(x)} sonuçlandı · 60 dk'da +%5 gören {(x.yuksek60>=.05).sum()} · +%10 gören {(x.yuksek60>=.1).sum()} · işlem yapılsa ortalama %{100*x.net60.mean():+.2f}" for ad, x in (("Tüm izler", B[B.guc >= 1]), ("Hafif izler", B[B.guc == 0]), ("Alpha", B[(B.grup == "alpha") & (B.guc >= 1)]), ("Sessiz coinler", B[(B.grup == "sessiz") & (B.guc >= 1)]), ("Hareketli coinler", B[(B.grup == "hareketli") & (B.guc >= 1)]), ("🔥 güçlü", B[B.guc == 2])) if len(x)]
    open(MD, "w").write("\n".join(L) + "\n")
def bildir(satir, bitis):
    """Günün GitHub kaydına yorum yazar → sahibine e-posta/telefon bildirimi."""
    jt, repo = os.environ.get("GH_JETON"), os.environ.get("GITHUB_REPOSITORY")
    if HT.SAHTE or not jt or not repo: print("bildirim:", satir, flush=True); return
    import requests
    try:
        U, H_, sahip = f"https://api.github.com/repos/{repo}/issues", {"Authorization": f"Bearer {jt}", "Accept": "application/vnd.github+json"}, repo.split("/")[0]; ad = f"👣 Canlı izler — {pd.Timestamp(bitis)+TR - pd.Timedelta(minutes=1):%d.%m.%Y}"
        no = next((x["number"] for x in requests.get(U, headers=H_, params={"state": "open", "per_page": 50}, timeout=20).json() if x["title"] == ad), None)
        if no is None: no = requests.post(U, headers=H_, json={"title": ad, "assignees": [sahip], "body": f"@{sahip} tespit edilen coinler buraya anlık yazılır.\n\n**Alım listesi değildir: geçmişte 100 izden yalnız birkaçı patladı.** Tüm liste ve sonuçlar: https://github.com/{repo}/blob/main/sonuc/canli_iz.md"}, timeout=20).json()["number"]
        r = requests.post(f"{U}/{no}/comments", headers=H_, json={"body": f"{satir}\n\n<sub>@{sahip} · izleme amaçlıdır, alım önerisi değildir</sub>"}, timeout=20); print("bildirim", no, r.status_code, flush=True)
    except Exception as e: print("bildirim hatası", type(e).__name__, str(e)[:100], flush=True)
def gonder():
    if HT.SAHTE: return
    subprocess.run('git add sonuc/canli_iz*; git diff --cached --quiet || (git commit -qm "Canlı iz takibi"; for i in 1 2 3; do git pull --rebase -q origin main && git push -q && break; sleep 4; done)', shell=True)
def main(tur=None):
    t0 = time.time(); bitis = pd.Timestamp(os.environ["BITIS"]); sure = float(os.environ.get("SURE", 20400)); m1 = lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika_model.txt"); y2 = f"{HT.OUT}/hacim_dakika2_model.txt"; m2 = lgb.Booster(model_file=y2) if os.path.exists(y2) else m1; MD_ = {"sessiz": m1, "hareketli": m2}; m = None; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; hep = {x["symbol"] for x in Y if x["status"] == "TRADING"}
    ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; ex = ThreadPoolExecutor(16)
    for sy_ in ([] if HT.SAHTE else (A.alpha_liste(5e5, 3e5) or [])):
        ad_ = A.ALPHA_AD.get(sy_, sy_)
        if ad_ + "USDT" in AMAP or not ad_.replace("·α", "").isascii(): continue
        AMAP[ad_ + "USDT"] = sy_; ac.append(ad_); hep.add(ad_ + "USDT")
    print(A.ALPHA_NOT, flush=True); S = sessizler(ex, ac); ac = [c for c in S if not (c.endswith("B") and 4 <= len(c) <= 7 and S[c].c.ffill().iloc[-1] > 5 and "·α" not in c and c not in {"ARB", "ORB", "COMB"})]; par = {c: [q for q in K.Q if c + q in hep] for c in ac}
    def doldur(sy):
        a = kl(sy, "1m", 1000)
        if a is None: return sy, None
        b = kl(sy, "1m", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return sy, pd.concat([b, a]) if b is not None else a
    aday = ac; buf = {s: d for s, d in ex.map(doldur, ["BTCUSDT"] + [c + q for c in aday for q in par[c]]) if d is not None}; son = simdi().floor("min") - DK; btc = lambda: buf["BTCUSDT"].c.asfreq("min").ffill(); print(f"{len(aday)} aday · {len(buf)} parite · {time.time()-t0:.0f} sn", flush=True)
    E = pd.read_csv(CSV) if os.path.exists(CSV) else pd.DataFrame(columns=["t", "coin", "midas", "guc", "puan", "fiyat", "d60", "giris", "yuksek60", "dusuk60", "net60"]); E["grup"] = E["grup"].fillna("sessiz") if "grup" in E else "sessiz"; E["q24"] = E["q24"] if "q24" in E else np.nan; E = E.astype({k: float for k in ("giris", "yuksek60", "dusuk60", "net60", "q24")}); es = json.load(open(ESK)) if os.path.exists(ESK) else {}
    if es.get("gun") != str(bitis.date()) or "alpha" not in es:
        ix = pd.date_range(son - pd.Timedelta(minutes=1980), son, freq="min"); b = btc(); G = []; eski = es if es.get("gun") == str(bitis.date()) else {}
        for c in aday:
            if c + "USDT" not in buf or len(buf[c + "USDT"]) < 1500: continue
            X, u = puanla(m, buf, c, par[c], ix, b); X = X.iloc[720:]; h = X.index.floor("h"); se = S[c].ses.reindex(h).fillna(False).values.astype(bool)
            for gr, w in (("sessiz", se), ("hareketli", ~se)):
                if w.any(): p = pd.Series(MD_[gr].predict(X[F][w]), X.index[w]); G.append(p.groupby(p.index.floor("h")).max().to_frame("p").assign(gr="alpha" if "·α" in c else gr))
        G = pd.concat(G); gun = (1980 - 720) / 1440; es = dict(gun=str(bitis.date()))
        for gr in ("sessiz", "hareketli", "alpha"): v = G[G.gr == gr].p.sort_values(ascending=False).values; es[gr] = [float(v[min(int(k * gun), len(v) - 1)]) if len(v) else 2. for k in (100, 20)] + [len(v)]
        es = {**es, **eski}; json.dump(es, open(ESK, "w"))
    print(es, flush=True); alarm = {(r.coin, pd.Timestamp(r.t).floor("h")) for r in E.itertuples() if r.guc >= 1}; hafif = {(r.coin, pd.Timestamp(r.t).floor("h")) for r in E.itertuples()}; OY = ESK.replace("esik", "olay"); O = [[a, pd.Timestamp(b_), y, pd.Timestamp(z) if z else None] for a, b_, y, z in json.load(open(OY))] if os.path.exists(OY) else []; snpush = 0; yk = None; snsaat = son.floor("h"); n = 0
    if simdi() < bitis: bildir(f"▶️ {simdi()+TR:%H:%M} — takip çalışıyor, {len(aday)} coin adayı izleniyor. Bitiş {bitis+TR:%H:%M}.", bitis)
    while time.time() - t0 < sure and simdi() < bitis and (tur is None or n < tur):
        n += 1; sa = simdi().floor("h")
        if sa != snsaat: S = {**S, **sessizler(ex, ac)}; snsaat = sa
        bak = [c for c in ac if c in S and sa in S[c].index]; yeni = [c + q for c in bak for q in par[c] if c + q not in buf]
        for s, d in ex.map(doldur, yeni):
            if d is not None: buf[s] = d
        sy = ["BTCUSDT"] + [c + q for c in bak for q in par[c] if c + q in buf]
        for s, d in zip(sy, ex.map(lambda s: kl(s, "1m", 20 if (simdi() - buf[s].index[-1]) < 15 * DK else 1000), sy)):
            if d is not None: z = pd.concat([buf[s], d]); buf[s] = z[~z.index.duplicated(keep="last")].iloc[-2100:]
        son = simdi().floor("min") - DK; ix = pd.date_range(son - pd.Timedelta(minutes=780), son, freq="min"); b = btc(); degis = False; L, U = [], {}
        for c in bak:
            if c + "USDT" not in buf: continue
            X, u = puanla(m, buf, c, par[c], ix, b); L.append(X.iloc[[-1]].assign(coin=c, se=bool(S[c].ses.loc[sa]), gr="alpha" if "·α" in c else "sessiz" if S[c].ses.loc[sa] else "hareketli", q24=S[c].q24.loc[sa])); U[c] = u; g = u.c.asof(sa - DK); y = u.h[u.index >= sa].max() / g - 1 if son >= sa else 0
            if y >= .08 and not any(o[0] == c and o[1] == sa for o in O): z = [pd.Timestamp(r.t) for r in E[(E.coin == c) & (E.guc >= 1)].itertuples() if sa - pd.Timedelta(hours=1) <= pd.Timestamp(r.t)]; O.append([c, u.h[u.index >= sa].idxmax(), y, None]); O[-1][1] = sa; k = u.index[(u.index >= sa) & (u.h.values >= 1.03 * g)][0]; O[-1][3] = min([t for t in z if t < k], default=None); degis = True
        if L:
            L = pd.concat(L); L["p"] = np.where(L.se, m1.predict(L[F]), m2.predict(L[F])); L["e1"], L["e2"] = L.gr.map(lambda g: es[g][0]), L.gr.map(lambda g: es[g][1])
            L["o"] = 0.; z = L.assign(o=np.log(L.p.clip(1e-9, 1 - 1e-9) / (1 - L.p.clip(1e-9, 1 - 1e-9))) / np.log(L.e1.clip(upper=1 - 1e-9) / (1 - L.e1.clip(upper=1 - 1e-9)))); HF = z[(z.o >= .8) & (z.o < 1)]; z = z.nlargest(5, "o"); yk = " · ".join(f"{r.coin} {r.o:.2f}" for r in z.itertuples()) + f" ({son+TR:%H:%M})"
            YENI = []; satir = lambda r, g_: f"| **{r.coin}** | {g_} | {U[r.coin].c.iloc[-1]:.5g} | %{100*r.d15:+.1f} | %{100*r.d60:+.1f} | ×{r.h15:.0f} | {r.gr} | {r.q24/1e3:,.0f} bin | {'✅' if r.coin in HT.MIDAS else '—'} |"
            for t, r in HF.iterrows():
                if (r.coin, sa) in hafif: continue
                hafif.add((r.coin, sa)); degis = True; E = pd.concat([E, pd.DataFrame([dict(t=str(t), coin=r.coin, grup=r.gr, q24=r.q24, midas=r.coin in HT.MIDAS, guc=0, puan=r.p, fiyat=U[r.coin].c.iloc[-1], d60=r.d60)])], ignore_index=True); YENI.append(satir(r, "hafif"))
            for t, r in L[L.p >= L.e1].sort_values("p", ascending=False).iterrows():
                if (r.coin, sa) in alarm: continue
                alarm.add((r.coin, sa)); hafif.add((r.coin, sa)); degis = True; E = pd.concat([E, pd.DataFrame([dict(t=str(t), coin=r.coin, grup=r.gr, q24=r.q24, midas=r.coin in HT.MIDAS, guc=2 if r.p >= r.e2 else 1, puan=r.p, fiyat=U[r.coin].c.iloc[-1], d60=r.d60)])], ignore_index=True); print(f"{t+TR:%H:%M} İZ {r.coin} p={r.p:.3f}", flush=True); YENI.insert(0, satir(r, "🔥 güçlü" if r.p >= r.e2 else "iz"))
            if YENI: bildir(f"### {son+TR:%H:%M} — " + ", ".join(y.split("**")[1] for y in YENI) + "\n\n| Coin | Güç | Fiyat ($) | Son 15 dk | Son 60 dk | Hacim artışı | Tür | 24s hacim $ | Midas |\n|---|---|---|---|---|---|---|---|---|\n" + "\n".join(YENI), bitis)
        if n % 10 == 1: E = sonuc(E); degis = True; print(f"{simdi()+TR:%H:%M:%S} tur {n} · {len(bak)} coin · alarm {len(E)}", flush=True)
        if degis: yaz(E, O, len(bak), es, yk); json.dump([[a, str(b_), float(y), str(z) if z is not None else None] for a, b_, y, z in O], open(OY, "w"))
        if degis and time.time() - snpush > 60 or n == 1: gonder(); snpush = time.time()
        if tur is None: time.sleep(max(1, 64 - simdi().second - simdi().microsecond / 1e6 if simdi().second > 4 else 1))
    E = sonuc(E); yaz(E, O, 0 if not n else len(bak), es, None); gonder()
if __name__ == "__main__": main()
