# KESİŞME testi — 1 saat, 4 saat, günlük · tek hücre, çalıştır ve bekle (yaklaşık 15-30 dk)
import numpy as np, pandas as pd, requests, time, threading, os, sys
from concurrent.futures import ThreadPoolExecutor
KOK = os.environ.get("KESISME_API", "https://data-api.binance.vision") + "/api/v3/"
DILIM = {"1d": ("2020-01-01", 86400), "4h": ("2022-01-01", 14400), "1h": ("2024-01-01", 3600)}
AD = {"1d": "Günlük", "4h": "4 saatlik", "1h": "1 saatlik"}
HARIC = {("STRK","1d"),("STRAX","4h"),("WLFI","1d"),("TIA","1d"),("CYBER","1d"),("CYBER","4h"),("PUMP","1d"),("MAGIC","1d")}
STABIL = set("USDC FDUSD TUSD BUSD USDP DAI EUR GBP AUD TRY BRL USD1 USDE XUSD BFUSD USTC UST PAX SUSD EURI AEUR RLUSD PAXG XAUT WBTC WBETH BNSOL USDS U".split())
N, MAL, UFUK, BEKLE = 300, 0.0025, 90, 30
KILIT, SON = threading.Lock(), [0.0]; O = threading.local()
def al(yol, p):
    if not hasattr(O, "s"): O.s = requests.Session()
    for d in range(8):
        with KILIT:
            b = SON[0] + 0.024 - time.time()
            if b > 0: time.sleep(b)
            SON[0] = time.time()
        try: r = O.s.get(KOK + yol, params=p, timeout=30)
        except requests.RequestException: time.sleep(2 + 2 * d); continue
        if r.status_code in (418, 429): time.sleep(int(r.headers.get("Retry-After", 20)) + 1); continue
        if r.status_code == 400: return None
        if r.ok: return r.json()
        time.sleep(2 + 2 * d)
    raise RuntimeError("veri alınamadı: %s %s" % (yol, p))
def mumlar(c, tf):
    bas, sn = DILIM[tf]; t = int(pd.Timestamp(bas).timestamp() * 1000); L = []
    while True:
        k = al("klines", dict(symbol=c + "USDT", interval=tf, startTime=t, limit=1000))
        if not k: break
        L += [(x[0], x[1], x[2], x[3], x[4], x[7]) for x in k]
        if len(k) < 1000: break
        t = k[-1][0] + 1
    if len(L) < N + 60: return None
    a = np.array(L, float)
    if a[-1, 0] + sn * 1000 > time.time() * 1000: a = a[:-1]          # açık mum atılır
    return a if len(a) >= N + 60 else None
x = np.arange(N); W = 1 / N + (N - 1 - x.mean()) * (x - x.mean()) / ((x - x.mean()) ** 2).sum()   # linreg'in son nokta ağırlıkları
def hazirla(a):
    t, o, h, l, c, q = a.T; n = len(c); f = np.full(n, np.nan); f[N-1:] = np.correlate(h - l, W, "valid")
    ort = lambda v, k: pd.Series(v).rolling(k).mean().values
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return dict(t=t.astype("int64"), o=o, h=h, l=l, c=c, f=f, s20=ort(c, 20), s50=ort(c, 50), atr=ort(tr, 14), q=ort(q, 20))
def olaylar(d):
    f = d["f"]; tr = d["s20"] > d["s50"]; ev = []; y = 0
    for i in range(N, len(f)):
        if f[i] <= 0: y += 1; continue
        if f[i-1] <= 0:
            j = next((k for k in range(i, min(i + BEKLE, len(f) - 1) + 1) if tr[k] and (f[i:k+1] > 0).all()), None)
            ev.append((i, y, bool(tr[i]), j))
        y = 0
    return ev
def islem(d, i):
    """i. mum kapandıktan sonra, i+1 açılışında alım. Dönen: net getiri, R, 90 mum içindeki en yüksek artış."""
    n = len(d["c"])
    if i + 1 >= n or (i + 1 + UFUK > n and not d["bitti"]): return None   # sonucu henüz belli olmayan sayılmaz; borsadan çıkan coin son fiyattan kapatılır
    son = min(n, i + 1 + UFUK)
    E = d["o"][i+1]; A = d["atr"][i]
    if not (E > 0 and A > 0): return None
    m = min(max(3 * A / E, .05), .25); stop = E * (1 - m); tp = E * (1 + m); yari = False; gel = 0.0; zir = E; cik = None
    for k in range(i + 1, son):
        o, h, l, c = d["o"][k], d["h"][k], d["l"][k], d["c"][k]
        if l <= stop: cik = min(o, stop); break                       # aynı mumda stop ve hedef varsa stop sayılır
        if not yari and h >= tp: yari = True; gel = .5 * (max(tp, o) / E - 1); stop = max(stop, E)
        zir = max(zir, c)
        if yari: stop = max(stop, zir - 3 * A)
    else: cik = c
    r = gel + (.5 if yari else 1.) * (cik / E - 1) - 2 * MAL
    return r, r / m, d["h"][i+1:son].max() / E - 1
def ozet(E, bol):
    if len(E) == 0: return None
    D = E.net - E.kon; ha = E.t // (7 * 86400000); g = (D - 0).groupby(ha).sum(); se = np.sqrt((g ** 2).sum()); 
    s = dict(n=len(E), kaz=(E.net > 0).mean() * 100, net=E.net.mean() * 100, med=E.net.median() * 100, kon=E.kon.mean() * 100, fark=D.mean() * 100, t=D.sum() / se if se > 0 else 0,
             pat=(E.tepe >= .5).mean() * 100, kpat=E.kpat.mean() * 100)
    a, b = E[E.t < bol], E[E.t >= bol]
    s["d1"], s["d2"] = [(x.net.mean() * 100, (x.net - x.kon).mean() * 100) if len(x) else (np.nan, np.nan) for x in (a, b)]
    s["gecti"] = bool(s["n"] >= 100 and s["t"] >= 2.8 and np.isfinite([*s["d1"], *s["d2"]]).all() and min(*s["d1"], *s["d2"]) > 0)
    return s
def main():
    t0 = time.time(); Y = []
    def yaz(*a):
        z = " ".join(map(str, a)); print(z, flush=True); Y.append(z)
    S = al("exchangeInfo", {})["symbols"]
    C = sorted({s["baseAsset"] for s in S if s["quoteAsset"] == "USDT" and s["baseAsset"] not in STABIL and not (len(s["baseAsset"]) > 4 and s["baseAsset"].endswith(("UP", "DOWN", "BULL", "BEAR")) and s["baseAsset"] != "JUP")})
    if os.environ.get("KESISME_AZ"): C = C[:int(os.environ["KESISME_AZ"])]
    print(len(C), "coin (borsadan çıkmış olanlar dahil)"); rng = np.random.default_rng(24); CANLI = []; TUM = {}; GECEN = set(); TAB = []
    for tf in DILIM:
        V = {}
        def isle(c):
            a = mumlar(c, tf)
            if a is not None: V[c] = hazirla(a)
        with ThreadPoolExecutor(12) as ex:
            for k, _ in enumerate(ex.map(isle, C)):
                if k % 50 == 49: print(f"  {AD[tf]}: {k+1}/{len(C)} coin · {(time.time()-t0)/60:.0f} dk", flush=True)
        if tf == "1d" and "STRK" in V:
            g = {str(pd.Timestamp(V["STRK"]["t"][e[0]], unit="ms").date()) for e in olaylar(V["STRK"])}; print("  formül kontrolü STRK 17.09.2026:", "✅" if "2026-09-17" in g else "❌ " + str(sorted(g)))
        isim = sorted(V); R = {v: [] for v in ("T0", "T1", "T2")}; H4 = []; simdi = max(d["t"][-1] for d in V.values())
        for d in V.values(): d["bitti"] = d["t"][-1] < simdi - 3 * DILIM[tf][1] * 1000
        for c in isim:
            d = V[c]; ev = olaylar(d); n = len(d["c"]); onc = None
            for i, y, tr, j in ev:
                r0 = islem(d, i)
                if r0 and (c, tf) not in HARIC:
                    b = r0[2] >= .30
                    if onc is not None: H4.append((onc, b))
                    onc = b
                for v, k in (("T0", i), ("T1", i if tr else None), ("T2", j)):
                    if k is None: continue
                    r = r0 if k == i else islem(d, k)
                    if r is None or (c, tf) in HARIC: continue
                    kon = []; kp = []
                    for _ in range(40):
                        if len(kon) == 3: break
                        e = V[isim[rng.integers(len(isim))]]; p = np.searchsorted(e["t"], d["t"][k])
                        if e is d or p >= len(e["t"]) or e["t"][p] != d["t"][k] or p < 50 or (v != "T0" and not e["s20"][p] > e["s50"][p]): continue
                        q = islem(e, p)
                        if q: kon.append(q[0]); kp.append(q[2] >= .5)
                    if len(kon) == 3: R[v].append((c, d["t"][k], y, d["q"][k] * 86400 / DILIM[tf][1], r[0], r[1], r[2], np.mean(kon), np.mean(kp)))
            if n and d["t"][-1] == simdi and ev:
                i, y, tr, j = ev[-1]; yas = n - 1 - i
                if (d["f"][i:] > 0).all() and ((j is not None and n - 1 - j <= 2) or (j is None and yas < BEKLE)):
                    a = d["atr"][-1]; p = d["c"][-1]; m = min(max(3 * a / p, .05), .25)
                    CANLI.append(dict(coin=c, dilim=tf, durum="TETİK" if j is not None else "TREND BEKLİYOR", tur="T1" if tr else "T2", fiyat=p, stop=p * (1 - m), hedef=p * (1 + m), stop_yuzde=round(m * 100, 1), hacim_milyon=round(d["q"][-1] * 86400 / DILIM[tf][1] / 1e6, 2), yesil_mum=y))
        bas = min(d["t"][N] for d in V.values()); bol = bas + .6 * (simdi - bas)
        yaz(f"\n=== {AD[tf]} · {len(V)} coin · {pd.Timestamp(bas, unit='ms').date()} sonrası ===")
        for v, ac in (("T0", "turuncu, filtresiz"), ("T1", "turuncu + trend yukarı"), ("T2", "turuncu, trend yukarı dönünce")):
            E = pd.DataFrame(R[v], columns="coin t yesil hacim net R tepe kon kpat".split()); E["dilim"] = tf; E["v"] = v; TUM[tf, v] = E; s = ozet(E, bol)
            if not s: yaz(v, ac, ": olay yok"); continue
            if s["gecti"]: GECEN.add((tf, v))
            yaz(f"{v} {ac}: n={s['n']} · kazanan %{s['kaz']:.0f} · işlem başı net %{s['net']:+.2f} (ortanca %{s['med']:+.2f}) · rastgele %{s['kon']:+.2f} · FARK %{s['fark']:+.2f} (t={s['t']:.1f}) · +%50 yapan %{s['pat']:.0f} (rastgele %{s['kpat']:.0f})")
            yaz(f"     ilk dönem net/fark %{s['d1'][0]:+.2f}/%{s['d1'][1]:+.2f} · son dönem %{s['d2'][0]:+.2f}/%{s['d2'][1]:+.2f} · {'✅ GEÇTİ' if s['gecti'] else '❌ geçmedi'}")
            if v == "T1":
                for ad, m in (("hacim<2M$", E.hacim < 2e6), ("hacim≥2M$", E.hacim >= 2e6), ("yeşil<10 mum", E.yesil < 10), ("yeşil≥10 mum", E.yesil >= 10)):
                    z = E[m]; yaz(f"       {ad}: n={len(z)} net %{z.net.mean()*100:+.2f} fark %{(z.net-z.kon).mean()*100:+.2f}" if len(z) else f"       {ad}: yok")
        if H4:
            h = np.array(H4); a, b = h[h[:, 0], 1], h[~h[:, 0], 1]
            yaz(f"Aynı dilimde tekrar: önceki turuncu +%30 yaptıysa sonraki de yapıyor %{a.mean()*100 if len(a) else 0:.0f} (n={len(a)}) · yapmadıysa %{b.mean()*100 if len(b) else 0:.0f} (n={len(b)})")
        del V
    yaz("\n=== ŞU AN SİNYAL VERENLER ===")
    if CANLI:
        L = pd.DataFrame(CANLI); L["test"] = [("GEÇTİ" if (r.dilim, r.tur) in GECEN else "geçmedi: yalnız izle") for r in L.itertuples()]
        L = L.sort_values(["durum", "dilim", "hacim_milyon"], ascending=[True, True, False]); L.to_csv("kesisme_canli.csv", index=False)
        T = L[L.durum == "TETİK"]; yaz(T.head(30).to_string(index=False) if len(T) else "tetik yok"); yaz(f"trend bekleyen: {int((L.durum != 'TETİK').sum())} (kesisme_canli.csv)")
    else: yaz("yok")
    pd.concat([e for e in TUM.values() if len(e)] or [pd.DataFrame()]).to_csv("kesisme_olaylar.csv", index=False)
    yaz(f"\nSüre {(time.time()-t0)/60:.0f} dk · Bu metnin tamamını kopyalayıp Claude'a yapıştır."); open("kesisme_sonuc.txt", "w").write("\n".join(Y))
if __name__ == "__main__": main()
