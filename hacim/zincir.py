# ZINCIR-AKIS-v1: python -m hacim.zincir
import os, json, time, hashlib, requests, threading, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_zincir.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; M = .004
CUZ = ["28c6c06298d514db089934071355e5743bf21d60", "21a31ee1afc51d94c2efccaa2092ad1028285549", "dfd5293d8e347dfe59e90efd55b2956a1343963d", "56eddb7aa87536c09ccc2793473599fd21a8b17f", "9696f59e4d72e237be84ffd425dcad154bf96976", "f977814e90da44bfa03b6295a0616a897441acec", "4976a4a02f38326660d17bf34b431dc6e2eb2327", "3f5ce5fbfe3e9af3971dd833d26ba9b5c936f0be", "5a52e96bacdabb82fd05763e25335261b270efcb", "47ac0fb4f2d84898e4d9e7b4dab3c24507a6d503"]
KON = ["0x" + c.rjust(64, "0") for c in CUZ]; KS = set(KON); T0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"; U = "https://rpc.mevblocker.io"
def rpc(m, p, d=6):
    for i in range(d):
        try:
            j = requests.post(U, json=dict(jsonrpc="2.0", id=1, method=m, params=p), timeout=60).json()
            if "result" in j and j["result"] is not None: return j["result"]
            e = str(j.get("error"))
        except Exception as x: e = type(x).__name__
        time.sleep(1.5 * (i + 1))
    return None
def akis(coinler, yol):
    if os.path.exists(yol): return pd.read_parquet(yol) if yol.endswith("parquet") else pd.read_pickle(yol)
    tl = requests.get("https://tokens.uniswap.org", timeout=30).json()["tokens"]; tk = {}
    for t in tl:
        if t["chainId"] == 1 and t["symbol"].upper() in coinler: tk.setdefault(t["symbol"].upper(), (t["address"].lower(), t["decimals"]))
    ters = {a: (k, 10. ** d) for k, (a, d) in tk.items()}; adr = list(ters); son = int(rpc("eth_blockNumber", []), 16); ts = lambda b: int(rpc("eth_getBlockByNumber", [hex(b), False])["timestamp"], 16)
    bas = son - int((time.time() - pd.Timestamp("2024-07-01").timestamp()) / 12.03); nk = np.unique(np.r_[np.arange(bas, son, 100000), son]); tz = [ts(int(b)) for b in nk]; print(f"{len(tk)} token · blok {bas}-{son} · ilk {pd.Timestamp(tz[0], unit='s')}", flush=True); eksik = []; kilit = threading.Lock(); say = [0, 0]
    def al(a, b, yon):
        r = rpc("eth_getLogs", [dict(fromBlock=hex(a), toBlock=hex(b), address=adr, topics=[T0, KON] if yon < 0 else [T0, None, KON])], 3)
        if r is None:
            if b - a < 300: eksik.append((a, b, yon)); return []
            o = (a + b) // 2; return al(a, o, yon) + al(o + 1, b, yon)
        c = []
        for x in r:
            f, t = x["topics"][1], x["topics"][2]
            if f in KS and t in KS: continue
            k, d = ters[x["address"].lower()]; h = x["data"]; v = int(h, 16) / d if h not in ("0x", "") else 0; c.append((int(x["blockNumber"], 16), k, yon * v, (t if yon > 0 else f)[-40:]))
        return c
    def is_(p):
        r = al(*p)
        with kilit:
            say[0] += 1; say[1] += len(r)
            if say[0] % 100 == 0: print(f"{say[0]} parça · {say[1]:,} transfer · {time.time()-t0:.0f} sn", flush=True)
        return r
    ara = yol + ".ara"; K0 = pd.read_pickle(ara) if os.path.exists(ara) else dict(bas=bas, son=son, biten={}); bas, son = K0["bas"], K0["son"]; biten = K0["biten"]
    parca = [(a, min(a + 9999, son), y) for a in range(bas, son, 10000) for y in (1, -1)]; kalan = [p for p in parca if p not in biten]; print(f"{len(kalan)}/{len(parca)} parça kaldı", flush=True)
    with ThreadPoolExecutor(4) as ex:
        for i in range(0, len(kalan), 40):
            if time.time() - t0 > 5700: break
            for p, r in zip(kalan[i:i + 40], ex.map(is_, kalan[i:i + 40])): biten[p] = r
            pd.to_pickle(K0, ara)
    if len(biten) < len(parca): print(f"süre doldu: {len(biten)}/{len(parca)} parça hazır; yeniden tetikle", flush=True); raise SystemExit(0)
    R = [z for p in parca for z in biten[p]]; nk = np.unique(np.r_[np.arange(bas, son, 100000), son]); tz = [ts(int(b)) for b in nk]
    D = pd.DataFrame(R, columns=["b", "coin", "v", "w"]); D["t"] = pd.to_datetime(np.interp(D.b, nk, tz), unit="s"); print(f"{len(D):,} transfer · eksik parça {len(eksik)}", flush=True); D.to_pickle(yol); return D
def islem(P, U_, N):
    R = []
    for r in U_.itertuples():
        d = P[r.coin]; j = d.index.get_indexer([r.t])[0]
        if j < 0 or j + N > len(d): R.append(np.nan); continue
        o, h, l, c = (d[s].values[j:j + N] for s in "ohlc"); g = o[0]; net = c[-1] / g - 1
        for i in range(N):
            if l[i] <= .94 * g: net = min(.94, o[i] / g if i else 1) - 1; break
            if h[i] >= 1.12 * g: net = .12; break
        R.append(net - 2 * M)
    return np.array(R)
def main():
    global t0
    kontrol(H, S["surum"]); t0 = time.time()
    if HT.SAHTE:
        P = HT.sahte(); r = np.random.default_rng(3)
        for v in P.values(): v["qv"] *= 30
        D = pd.concat([pd.DataFrame(dict(b=0, coin=k, v=r.normal(0, 1, 6000) * 2e4 / v.c.iloc[-1], w="x", t=v.index[r.integers(0, len(v), 6000)])) for k, v in P.items()])
    else:
        from gil.veri import panel
        P = panel(); D = akis({k for k in P if k not in ("USDC", "FDUSD", "TUSD", "DAI", "USDP", "EUR", "WBTC", "WBETH", "PAXG", "XAUT", "EURI", "AEUR", "USD1", "RLUSD", "USDE")}, f"{HT.KOK}/veri/gil/zincir_akis.pkl")
    P = {k: v[~v.index.duplicated()].asfreq("h").astype("float64") for k, v in P.items() if k in set(D.coin)}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        v["qv"] = v.qv.fillna(0)
    D["ay"] = D.t.dt.strftime("%Y-%m"); na = D.ay.nunique(); sc = D.groupby("coin").size() / na; iyi = [c for c in sc.index[sc >= 30] if c in P]; T = []
    for k in iyi:
        d = P[k]; x = D[D.coin == k]; s = x.t.dt.floor("h"); g = x.v.groupby(s).sum().reindex(d.index).fillna(0) * d.c; ad = x.v.abs().groupby(s).sum().reindex(d.index).fillna(0) * d.c
        q = d.qv.rolling(24).sum(); f = (g.rolling(24).sum() / q.replace(0, np.nan)).shift(1); z = (f - f.shift(24).rolling(720, min_periods=480).mean()) / f.shift(24).rolling(720, min_periods=480).std(); h = d.h.values; N = len(d); ma = lambda n: pd.Series(h).rolling(n).max().shift(-n).values / d.c.values - 1
        X = pd.DataFrame(dict(f=f, z=z, buyuk=(ad.rolling(24).sum() / q.replace(0, np.nan)).shift(1), r24=d.c.pct_change(24), q=q, y6=ma(6) >= .12, ile24=d.c.shift(-24) / d.c - 1, var=ad.rolling(720).sum() > 0)); X["coin"] = k; X = X[(X.index.hour % 4 == 3) & (X.q >= 1e5) & X["var"]]; T.append(X.reset_index(names="t"))
    T = pd.concat(T, ignore_index=True).dropna(subset=["f", "z"]); T["t"] += pd.Timedelta(hours=1); T = T[T.t.between("2024-08-01", "2026-11-28")]
    A = T[(T.z <= -3) & (T.f <= -.02)].sort_values("t"); tut = []; sg = {}
    for i, r in zip(A.index, A.itertuples()):
        if r.coin not in sg or r.t - sg[r.coin] >= pd.Timedelta(hours=24): sg[r.coin] = r.t; tut.append(i)
    A = A.loc[tut]; ayl = D.groupby("ay").size(); L = ["# Zincir izi: Binance'e giren ve çıkan coinler", "", f"Spec `{H}` · {len(D):,} transfer · {len(iyi)} coin · {len(T):,} an", "", "Aylık transfer sayısı: " + " · ".join(f"{a} {n:,}" for a, n in ayl.items()), "", "| Tutma | Dönem | İşlem | Kazanan | Net/işlem | Kontrol | Aylık t |", "|" + "---|" * 7]; gec = []
    for N in (24, 72):
        ok = []
        for ad, w in (("geliştirme", A.t < "2026-01-01"), ("saklı", A.t >= "2026-01-01")):
            U_ = A[w].copy(); U_["net"] = islem(P, U_, N); U_ = U_.dropna(subset=["net"]); K = T[T.t.isin(U_.t)]; K = K.drop(K.index.intersection(A.index)); K = K.sample(min(8000, len(K)), random_state=1); kn = np.nanmean(islem(P, K, N)); ay = U_.groupby(U_.t.dt.strftime("%Y-%m")).net.mean(); t = ay.mean() / (ay.std(ddof=1) / len(ay) ** .5); ok.append(U_.net.mean() > max(0, kn) and (ad == "saklı" or t >= 2.4)); L.append(f"| {N}s | {ad} | {len(U_)} | %{100*(U_.net>0).mean():.0f} | %{100*U_.net.mean():+.2f} | %{100*kn:+.2f} | {t:.1f} |")
        gec.append(all(ok))
    L += ["", "## Akışa göre sonraki hareket (z dilimleri; + = borsaya giriş)", "", "| Dilim | Dönem | An | 6s'te +%12 | 24s ort. getiri (evrene göre) |", "|---|---|---|---|---|"]; T["fz"] = T.ile24 - T.groupby("t").ile24.transform("mean")
    for ad, w in (("geliştirme", T.t < "2026-01-01"), ("saklı", T.t >= "2026-01-01")):
        for b, (x, y) in {"büyük çıkış z≤-3": (-1e9, -3), "çıkış -3..-1": (-3, -1), "normal": (-1, 1), "giriş 1..3": (1, 3), "büyük giriş z>3": (3, 1e9)}.items():
            E = T[w & (T.z > x) & (T.z <= y)]; L.append(f"| {b} | {ad} | {len(E):,} | %{100*E.y6.mean():.2f} | %{100*E.fz.mean():+.2f} |")
    pk = T[T.y6]; L += ["", f"Patlamadan önceki 24 saatte (n={len(pk):,}): ortanca z {pk.z.median():+.2f} (diğer anlar {T[~T.y6].z.median():+.2f}); büyük giriş payı %{100*(pk.z>3).mean():.1f} (diğer %{100*(T[~T.y6].z>3).mean():.1f}); büyük çıkış payı %{100*(pk.z<=-3).mean():.1f} (diğer %{100*(T[~T.y6].z<=-3).mean():.1f})", "", f"## Karar: {'GEÇTİ' if any(gec) else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_zincir_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
