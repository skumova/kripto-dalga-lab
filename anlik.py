# Anlık piyasa taraması (KANIT İDDİASI YOK — izleme listesi). python anlik.py
# Tüm likit Binance spot USDT pariteleri: 1D/4H/1H yapı, BTC'ye göre göreli güç, aşırı uzama, hacim.
import os, time, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
API = "https://data-api.binance.vision/api/v3"; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sonuc")
HARIC = {"USDC","FDUSD","TUSD","BUSD","DAI","USDP","EUR","TRY","BRL","GBP","AUD","USD1","PAXG","XAUT","USDE","AEUR","RLUSD","BFUSD","EURI","U","USDS","PYUSD","WBTC","WBETH","BNSOL","XUSD","MUB","SPCXB","SNXXB","RWUSD","TSLAB","USD","SNDKB","INTCB","NBISB","SOXLB","NVDAB","AAPLB","MSTRB","COINB","HOODB","GOOGLB","AMZNB","METAB","QQQB","SPYB", "TQQQB", "CRCLB", "CRWVB", "BNCB", "SKHYB", "MUUB", "DRAMB", "MRNAB", "KORUB", "AMDB", "SOXSB"}
H1C = {}
ALPHA_API = "https://www.binance.com/bapi/defi/v1/public"; ALPHA_AD = {}; ALPHA_NOT = ""

def alpha_liste(min_hacim=2e6, min_likidite=5e5):
    """Binance Alpha (zincir üstü) tokenleri: spotta listeli olmayan, aktif, hacim/likidite eşiğini geçenler."""
    global ALPHA_NOT
    try:
        r = requests.get(f"{ALPHA_API}/wallet-direct/buw/wallet/cex/alpha/all/token/list", timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        d = r.json().get("data") or []
    except Exception as e:
        ALPHA_NOT = f"Alpha listesine erişilemedi ({type(e).__name__})"; return []
    out = []
    for t in d:
        try:
            if t.get("listingCex") or t.get("offline") or t.get("offsell") or (t.get("symbol") or "").upper() in HARIC: continue
            v, lq = float(t.get("volume24h") or 0), float(t.get("liquidity") or 0)
            if v >= min_hacim and lq >= min_likidite:
                sym = f"{t['alphaId']}USDT"; ALPHA_AD[sym] = f"{t['symbol']}·α"; out.append((sym, v))
        except Exception: continue
    out = [s_ for s_, _ in sorted(out, key=lambda x: -x[1])[:60]]
    ALPHA_NOT = f"Alpha: {len(d)} token listede, {len(out)} tanesi eşikleri geçti (24s hacim ≥ 2M $, likidite ≥ 0,5M $, spotta listeli değil)"
    return out

def get(p, q=None):
    for i in range(6):
        try:
            r = requests.get(f"{API}/{p}", params=q, timeout=30)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(1 + i)
    return None

def kl(s, iv, n):
    if s.startswith("ALPHA_"):
        k = None
        for i in range(4):
            try:
                r = requests.get(f"{ALPHA_API}/alpha-trade/klines", params={"symbol": s, "interval": iv, "limit": n}, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code == 200: k = r.json().get("data"); break
            except Exception: pass
            time.sleep(1 + i)
    else:
        k = get("klines", {"symbol": s, "interval": iv, "limit": n})
    if not k: return None
    d = pd.DataFrame(k).iloc[:, [0, 1, 2, 3, 4, 7, 6, 8, 10]].astype(float); d.columns = ["t", "o", "h", "l", "c", "qv", "ct", "n", "tbq"]
    return d[d["ct"] <= time.time() * 1000].reset_index(drop=True)          # yalnız kapanmış mumlar

def ema(x, n): return x.ewm(span=n, adjust=False).mean()
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + u / v.replace(0, np.nan))
def atr(d, n=14):
    pc = d["c"].shift(); tr = pd.concat([d["h"] - d["l"], (d["h"] - pc).abs(), (d["l"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def adx(d, n=14):
    up = d["h"].diff(); dn = -d["l"].diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0)); mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0))
    a = atr(d, n); pdi = 100 * pdm.ewm(alpha=1/n, adjust=False).mean() / a; mdi = 100 * mdm.ewm(alpha=1/n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1/n, adjust=False).mean(), pdi, mdi

def analiz(s):
    try:
        D, H4, H1 = kl(s, "1d", 120), kl(s, "4h", 260), kl(s, "1h", 260)
        if H1 is not None: H1C[s[:-4]] = H1
        M15 = kl(s, "15m", 100)
        if D is None or H4 is None or H1 is None or len(D) < 60 or len(H4) < 100: return None
        c = H1["c"].iloc[-1]; e4_20, e4_50 = ema(H4["c"], 20).iloc[-1], ema(H4["c"], 50).iloc[-1]
        d20, d50 = ema(D["c"], 20).iloc[-1], ema(D["c"], 50).iloc[-1]; a4 = atr(H4).iloc[-1]
        r1, r4, rd = rsi(H1["c"]).iloc[-1], rsi(H4["c"]).iloc[-1], rsi(D["c"]).iloc[-1]
        ret24 = c / H1["c"].iloc[-25] - 1; ret7 = c / D["c"].iloc[-8] - 1
        vol_k = H4["qv"].iloc[-6:].sum() / (H4["qv"].iloc[-60:-6].mean() * 6)        # son 24s hacmi / önceki 9 gün ort.
        yapi = int(c > e4_20) + int(e4_20 > e4_50) + int(c > d20) + int(d20 > d50)
        uzama = (c - e4_20) / a4
        dip = H4["l"].iloc[-12:].min()                                                  # son 2 gün dibi
        ax, pdi, mdi = adx(H4); ax, pdi, mdi = ax.iloc[-1], pdi.iloc[-1], mdi.iloc[-1]
        E20, E50 = ema(H4["c"], 20), ema(H4["c"], 50)
        kesisim = bool(E20.iloc[-1] > E50.iloc[-1] and (E20.iloc[-3] <= E50.iloc[-3] or E20.iloc[-2] <= E50.iloc[-2]))
        b = H4.iloc[-1]; rngb = max(b["h"] - b["l"], 1e-12)
        hacim4 = b["qv"] / max(H4["qv"].iloc[-31:-1].mean(), 1e-9); ust_kapanis = (b["c"] - b["l"]) / rngb; mum4 = b["c"] / b["o"] - 1
        e1_20, e1_50 = ema(H1["c"], 20).iloc[-1], ema(H1["c"], 50).iloc[-1]; a1 = atr(H1).iloc[-1]
        x1, p1, m1 = adx(H1); x1, p1, m1 = x1.iloc[-1], p1.iloc[-1], m1.iloc[-1]
        m15 = {}
        if M15 is not None and len(M15) >= 60:
            c15 = M15["c"]; e15_20, e15_50 = ema(c15, 20).iloc[-1], ema(c15, 50).iloc[-1]; a15 = atr(M15).iloc[-1]; lb = M15.iloc[-1]
            v15 = M15["qv"].iloc[-1] / max(M15["qv"].iloc[-41:-1].mean(), 1e-9); r15 = lb["h"] - lb["l"]
            cn = c15.iloc[-1]
            m15 = dict(fiyat15=cn, e15_20=e15_20, e15_50=e15_50, atr15=a15, rsi15=rsi(c15).iloc[-1], uzama15=(cn - e15_20) / a15 if a15 > 0 else np.nan,
                       v15=v15, mum15=lb["c"] / lb["o"] - 1, ust15=(lb["c"] - lb["l"]) / r15 if r15 > 0 else 0, ret1s=cn / c15.iloc[-5] - 1,
                       dip3s=M15["l"].iloc[-12:].min(), tepe3s=M15["h"].iloc[-12:].max(), t15=pd.to_datetime(lb["t"] + 900_000, unit="ms"))
        h1d = dict(**m15, e1_20=e1_20, e1_50=e1_50, atr1=a1, adx1=x1, pdi1=p1, mdi1=m1, uzama1=(c - e1_20) / a1,
                   kesisim4=kesisim, hacim4=hacim4, ust_kap4=ust_kapanis, mum4=mum4, t4=pd.to_datetime(H4["t"].iloc[-1] + 14_400_000, unit="ms"),
                   dip12=H1["l"].iloc[-12:].min(), tepe24=H1["h"].iloc[-24:].max(), t1=pd.to_datetime(H1["t"].iloc[-1] + 3_600_000, unit="ms"))
        # 21.12 turnuva adayları (geçmişte hem geliştirme hem saklı sınavda evrenin üstünde, ön-kayıt eşiğini geçemeyenler) — canlı ileri test
        tv = {}
        try:
            from turnuva.gosterge import sinyaller
            S4 = sinyaller(H4[["o", "h", "l", "c", "qv", "n", "tbq"]].astype("float64")).iloc[-1]; S1 = sinyaller(H1[["o", "h", "l", "c", "qv", "n", "tbq"]].astype("float64")).iloc[-1]
            dr = np.log(D["c"]).diff().iloc[-30:]
            tv = dict(tv_rsi2_4H=bool(S4.rsi2_connors), tv_bb_alt_4H=bool(S4.bb_alt_trendde), tv_zskor_dip_1H=bool(S1.zskor_dip_trendde), tv_bb_alt_1H=bool(S1.bb_alt_trendde),
                      tv_taker_1H=bool(S1.taker_alim_baskisi), tv_taker_4H=bool(S4.taker_alim_baskisi), vol30=float(dr.std()), r30=float(c / D["c"].iloc[-31] - 1) if len(D) > 31 else np.nan)
        except Exception: pass
        return dict(coin=s[:-4], fiyat=c, **tv, h24=ret24, g7=ret7, yapi=yapi, rsi1=r1, rsi4=r4, rsiD=rd, hacim_k=vol_k, uzama_atr=uzama,
                    e4_20=e4_20, e4_50=e4_50, d20=d20, atr4=a4 / c, dip2g=dip, tepe7=D["h"].iloc[-7:].max(), tepe30=D["h"].iloc[-30:].max(), qv24=H1["qv"].iloc[-24:].sum(),
                    adx4=ax, pdi4=pdi, mdi4=mdi, atr4_abs=a4, d_ust=int(c > d20), **h1d)
    except Exception: return None

def main():
    info = get("exchangeInfo", {"permissions": "SPOT"}); tk = {d["symbol"]: float(d["quoteVolume"]) for d in get("ticker/24hr", {"type": "MINI"})}
    sem = [x["symbol"] for x in info["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING" and x["baseAsset"] not in HARIC
           and not any(x["baseAsset"].endswith(z) and len(x["baseAsset"]) > len(z) + 1 for z in ("UP", "DOWN", "BULL", "BEAR")) and tk.get(x["symbol"], 0) >= float(os.environ.get("ANLIK_MIN_HACIM", "2e6"))]
    sem += alpha_liste()
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(analiz, sem) if r]
    T = pd.DataFrame(R); btc = T[T.coin == "BTC"].iloc[0]
    # tokenize hisse güvenlik ağı (19.12): HARIC'te olmayan yeni "…B" hisse tokenlarını ele (gerçek kriptolar beyaz listede)
    BEYAZ_B = {"BNB", "ARB", "ORB", "COMB", "SUB", "CRB", "WLFIB"}
    T = T[~(T.coin.str.fullmatch(r"[A-Z]{3,6}B") & ~T.coin.isin(BEYAZ_B) & (T.fiyat > 5))].reset_index(drop=True)
    T["coin"] = [ALPHA_AD.get(c + "USDT", c) for c in T["coin"]]
    for k_ in list(H1C):
        if k_ + "USDT" in ALPHA_AD: H1C[ALPHA_AD[k_ + "USDT"]] = H1C.pop(k_)
    T["rs24"] = T["h24"] - btc["h24"]; T["rs7"] = T["g7"] - btc["g7"]
    pozitif = (T["h24"] > 0).mean(); yapi_iyi = (T["yapi"] >= 3).mean()
    # aday: yapı ≥3/4, BTC'yi 7 günde geçmiş, aşırı uzamamış (4H EMA20'ye ≤1.5 ATR, 1H RSI<72), likit
    A = T[(T.yapi >= 3) & (T.rs7 > 0) & (T.uzama_atr <= 1.5) & (T.rsi1 < 72) & (T.qv24 >= 5e6)].copy()
    A["skor"] = A["rs7"].rank(pct=True) + A["hacim_k"].clip(upper=3).rank(pct=True) + (A["yapi"] == 4) * 0.5 - A["uzama_atr"].clip(lower=0).rank(pct=True) * 0.5
    A = A.sort_values("skor", ascending=False).head(12)
    f = lambda v: f"{v:,.2f}" if v >= 100 else f"{v:.4f}" if v >= 1 else f"{v:.6f}" if v >= 0.001 else f"{v:.8f}"
    L = [f"# Anlık tarama — {pd.Timestamp.now('Europe/Istanbul'):%d.%m.%Y %H:%M} TR", "",
         f"{len(T)} likit USDT paritesi (24s hacim ≥ {float(os.environ.get('ANLIK_MIN_HACIM', '2e6'))/1e6:.0f}M) · 24 saatte yükselen %{100*pozitif:.0f} · 4H+günlük yapısı sağlam (≥3/4) %{100*yapi_iyi:.0f}",
         (ALPHA_NOT or "Alpha: veri yok") + f" · Alpha'dan analiz edilen: {int(T.coin.str.endswith('·α').sum())}",
         f"BTC {f(btc['fiyat'])} · 24s %{100*btc['h24']:+.1f} · 7g %{100*btc['g7']:+.1f} · yapı {btc['yapi']}/4 · 1H RSI {btc['rsi1']:.0f}", "",
         "## Adaylar (yapı ≥3/4, 7 günde BTC'yi geçmiş, aşırı uzamamış)", "",
         "| Coin | Fiyat | 24s | 7g | BTC'ye göre 7g | Yapı | RSI 1H/4H/G | Hacim (24s/ort) | 4H EMA20 | 4H EMA50 | 2g dibi | 7g tepe | 30g tepe | 4H ATR |", "|" + "---|" * 14]
    for _, r in A.iterrows():
        L.append(f"| {r.coin} | {f(r.fiyat)} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | %{100*r.rs7:+.1f} | {r.yapi}/4 | {r.rsi1:.0f}/{r.rsi4:.0f}/{r.rsiD:.0f} | {r.hacim_k:.1f}× | {f(r.e4_20)} | {f(r.e4_50)} | {f(r.dip2g)} | {f(r.tepe7)} | {f(r.tepe30)} | %{100*r.atr4:.1f} |")
    # ---- 19.12 revizyonu: "uzamış" listesi ikiye ayrıldı. Blow-off (1H RSI>80 ya da 4H hacim ≥5×) → 3 günlük ileri veride evrene göre −%3,7 → GİRME.
    #      Momentum lideri (blow-off değil) → sağa çarpık getiri (büyük kazanan da kaybeden de çok) → sadece 1H EMA20 geri çekilmesinde ÇEYREK boyut, takipli stop.
    BO = T[(T.coin != "BTC") & ((T.rsi1 > 80) | ((T.hacim4 >= 5) & (T.mum4 > 0))) & ((T.uzama_atr > 1.5) | (T.h24 > 0.1))].sort_values("h24", ascending=False).head(10)
    ML = T[(T.coin != "BTC") & (T.yapi >= 3) & (T.rs7 >= 0.15) & (T.adx4 >= 30) & (T.pdi4 - T.mdi4 >= 20) & (T.rsi1 <= 78) & (T.hacim4 < 5) & (T.qv24 >= 5e6) & ~T.coin.isin(BO.coin)].copy()
    MLP = []
    for _, r in ML.iterrows():
        a = r.atr1; ust = r.e1_20 + 0.2 * a; alt = r.e1_20 - 0.3 * a; g = (alt + ust) / 2
        stop = min(r.e1_50, r.dip12) - 0.5 * a; rk = g - stop
        if rk <= 0 or rk / g > 0.10: continue
        MLP.append(dict(coin=r.coin, fiyat=r.fiyat, alt=alt, ust=min(ust, r.fiyat), stop=stop, tp1=g + 2 * rk, risk=rk / g, uz=(r.fiyat - min(ust, r.fiyat)) / r.fiyat, rs7=r.rs7, adx=r.adx4, di=r.pdi4 - r.mdi4, rsi1=r.rsi1, qv=r.qv24))
    MLP = pd.DataFrame(MLP)
    if len(MLP): MLP = MLP.sort_values("rs7", ascending=False).head(10)
    L += ["", "## 🏃 Momentum liderleri (deneysel — yalnızca 1H EMA20 geri çekilmesinde, ÇEYREK boyut, kalan için 1H EMA20 takipli stop)", "",
          "Kural: yapı ≥3/4, 7g BTC'ye göre ≥ +%15, 4H ADX ≥30, +DI−−DI ≥20, 1H RSI ≤78, 4H hacim <5×, 24s hacim ≥5M, blow-off değil.", "",
          "| Coin | Fiyat | Alım bandı (1H EMA20) | Banda uzaklık | Stop | TP1 (2R) | Risk | 7g BTC'ye göre | 4H ADX / DI farkı | 1H RSI | 24s hacim |", "|" + "---|" * 11]
    L += [f"| **{r.coin}** | {f(r.fiyat)} | {f(r.alt)} – {f(r.ust)} | %{100*r.uz:+.1f} | {f(r.stop)} | {f(r.tp1)} | %{100*r.risk:.1f} | %{100*r.rs7:+.1f} | {r.adx:.0f} / {r.di:.0f} | {r.rsi1:.0f} | {r.qv/1e6:.1f}M |" for _, r in MLP.iterrows()] or ["| — | | | | | | | | | | |"]
    L += ["", "## 🚫 Blow-off — GİRME (1H RSI >80 ya da 4H hacim ≥5× ile dikey yükseliş; ilk 3 günlük veride evrene göre ort. −%3,7, evreni geçen %32)", "", "| Coin | Fiyat | 24s | 7g | RSI 1H | 4H hacim katı | 4H EMA20'den uzaklık (ATR) |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r.coin} | {f(r.fiyat)} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | {r.rsi1:.0f} | {r.hacim4:.1f}× | {r.uzama_atr:.1f} |" for _, r in BO.iterrows()] or ["| — | | | | | | |"]
    B = T.sort_values("h24", ascending=False).head(10)
    L += ["", "## 24 saatin en çok yükselenleri (bağlam)", "", "| Coin | 24s | 7g | Yapı | RSI 1H |", "|---|---|---|---|---|"] + [f"| {r.coin} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | {r.yapi}/4 | {r.rsi1:.0f} |" for _, r in B.iterrows()]
    # ---- KURAL (16.12 karnesinden): 4H trend + ADX>25 + EMA20/50 bandına GERİ ÇEKİLME girişi (kırılım değil)
    G = T[(T.e4_20 > T.e4_50) & (T.fiyat > T.e4_50) & (T.adx4 > 25) & (T.pdi4 > T.mdi4) & (T.uzama_atr <= 2.5) & (T.rsi1 < 75) & (T.coin != "BTC")].copy()
    P = []
    for _, r in G.iterrows():
        a = r.atr4_abs; ust = min(r.fiyat, r.e4_20 + 0.25 * a); alt = max(r.e4_50, r.e4_20 - 0.5 * a)
        if alt >= ust: alt = ust - 0.5 * a
        giris = (alt + ust) / 2; stop = min(r.e4_50 - 0.6 * a, r.dip2g - 0.2 * a) if r.dip2g < giris else r.e4_50 - 0.6 * a
        risk = giris - stop
        if risk <= 0 or risk / giris > 0.15: continue
        h = sorted([x for x in (r.tepe7, r.tepe30) if x > giris + 0.8 * risk]); tp1 = min(h[0], giris + 2 * risk) if h else giris + 1.5 * risk
        tp2 = min(h[1], giris + 4 * risk) if len(h) > 1 and h[1] > tp1 + 0.5 * risk else min(max(giris + 3 * risk, tp1 + risk), (h[0] if h and h[0] > tp1 + 0.5 * risk else giris + 3 * risk))
        P.append(dict(coin=r.coin, fiyat=r.fiyat, alt=alt, ust=ust, stop=stop, tp1=tp1, tp2=tp2, risk_pct=risk / giris, r1=(tp1 - giris) / risk, r2=(tp2 - giris) / risk,
                      uzaklik=(r.fiyat - ust) / r.fiyat, adx=r.adx4, rs7=r.rs7, d_ust=r.d_ust, atr=r.atr4, qv=r.qv24, rsi1=r.rsi1))
    P = pd.DataFrame(P)
    if len(P):
        P = P[(P.r1 >= 1.0) & (P.qv >= 2e6)]
        P["skor"] = P.rs7.rank(pct=True) + P.adx.clip(upper=50).rank(pct=True) + P.d_ust * 0.5 - P.atr.rank(pct=True) * 0.5 - (P.uzaklik.clip(lower=0) / 0.05).clip(upper=1) * 0.3
        P = P.sort_values("skor", ascending=False).head(15)
    K = ["## ⭐ Geri çekilme planları (kural: 4H EMA20>EMA50, fiyat üstünde, ADX>25, +DI>−DI; BEKLEYEN LİMİT alım)", "",
         "| # | Coin | Fiyat | Alım bandı | Banda uzaklık | Stop | TP1 | TP2 | Risk | R1/R2 | 4H ADX | 7g BTC'ye göre | Günlük EMA20 üstü | 4H ATR | 24s hacim |", "|" + "---|" * 15]
    for i, (_, r) in enumerate(P.iterrows(), 1):
        K.append(f"| {i} | **{r.coin}** | {f(r.fiyat)} | {f(r.alt)} – {f(r.ust)} | %{100*r.uzaklik:+.1f} | {f(r.stop)} | {f(r.tp1)} | {f(r.tp2)} | %{100*r.risk_pct:.1f} | {r.r1:.1f}/{r.r2:.1f} | {r.adx:.0f} | %{100*r.rs7:+.1f} | {'✅' if r.d_ust else '—'} | %{100*r.atr:.1f} | {r.qv/1e6:.1f}M |")
    K += ["", f"Kurala uyan {len(G)} parite; R1 ≥ 1 ve likidite şartıyla {len(P)} plan.", ""]
    # ---- 1H trend + geri çekilme (4H yapısı bozuk değil: fiyat 4H EMA50 üstü)
    S1 = T[(T.e1_20 > T.e1_50) & (T.fiyat > T.e1_50) & (T.adx1 > 25) & (T.pdi1 > T.mdi1) & (T.uzama1 <= 2.0) & (T.rsi1 < 72) & (T.fiyat > T.e4_50) & (T.coin != "BTC") & (T.qv24 >= 2e6)].copy()
    Q = []
    for _, r in S1.iterrows():
        a = r.atr1; ust = min(r.fiyat, r.e1_20 + 0.2 * a); alt = max(r.e1_50, r.e1_20 - 0.6 * a)
        if alt >= ust: alt = ust - 0.5 * a
        g = (alt + ust) / 2; stop = min(r.e1_50 - 0.6 * a, r.dip12 - 0.2 * a) if r.dip12 < g else r.e1_50 - 0.6 * a; rk = g - stop
        if rk <= 0 or rk / g > 0.08: continue
        tp1 = min(r.tepe24, g + 2 * rk) if r.tepe24 > g + 0.8 * rk else g + 1.5 * rk
        tp2 = min(r.tepe7, g + 3.5 * rk) if r.tepe7 > tp1 + 0.5 * rk else g + 3 * rk
        Q.append(dict(coin=r.coin, fiyat=r.fiyat, alt=alt, ust=ust, stop=stop, tp1=tp1, tp2=tp2, risk=rk / g, r1=(tp1 - g) / rk, r2=(tp2 - g) / rk,
                      uz=(r.fiyat - ust) / r.fiyat, adx=r.adx1, rs7=r.rs7, rsi1=r.rsi1, atr=r.atr1 / r.fiyat, qv=r.qv24, y4=int(r.e4_20 > r.e4_50)))
    Q = pd.DataFrame(Q)
    if len(Q):
        Q["skor"] = Q.rs7.rank(pct=True) + Q.adx.clip(upper=50).rank(pct=True) + Q.y4 * 0.5 - (Q.uz.clip(lower=0) / 0.03).clip(upper=1) * 0.5 + np.log10(Q.qv).rank(pct=True) * 0.5
        Q = Q.sort_values("skor", ascending=False).head(15)
    son1 = T["t1"].max()
    K1 = [f"## ⏱️ 1H trend + geri çekilme (son kapanan saat: {(son1 + pd.Timedelta(hours=3)):%H:%M} TR) — 1H EMA20>EMA50, ADX1H>25, fiyat 4H EMA50 üstü", "",
          "| # | Coin | Fiyat | Alım bandı (limit) | Banda uzaklık | Stop | TP1 | TP2 | Risk | R1/R2 | 1H ADX | 1H RSI | 4H trend | 7g BTC'ye göre | 24s hacim |", "|" + "---|" * 15]
    for i, (_, r) in enumerate(Q.iterrows(), 1):
        K1.append(f"| {i} | **{r.coin}** | {f(r.fiyat)} | {f(r.alt)} – {f(r.ust)} | %{100*r.uz:+.1f} | {f(r.stop)} | {f(r.tp1)} | {f(r.tp2)} | %{100*r.risk:.1f} | {r.r1:.1f}/{r.r2:.1f} | {r.adx:.0f} | {r.rsi1:.0f} | {'✅' if r.y4 else '—'} | %{100*r.rs7:+.1f} | {r.qv/1e6:.1f}M |")
    K1 += ["", f"1H kuralına uyan {len(S1)} parite, {len(Q)} plan.", ""]
    if len(Q):                                                     # 1H planlarını da karneye yaz (takip için)
        kn1 = f"{OUT}/plan_karnesi.csv"; Kd1 = pd.read_csv(kn1) if os.path.exists(kn1) else pd.DataFrame()
        Y1 = Q[["coin", "fiyat", "alt", "ust", "stop", "tp1", "tp2"]].copy(); Y1.insert(0, "zaman_utc", pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M"))
        Y1["kural"] = "1H_trend_geri_cekilme"; Y1["durum"] = "BEKLİYOR"; pd.concat([Kd1, Y1]).to_csv(kn1, index=False)
    # ---- önceki planların takibi (karnedeki BEKLİYOR satırları; plan saatinden sonraki kapanmış 1H mumlarıyla)
    kn = f"{OUT}/plan_karnesi.csv"; TK = []
    if os.path.exists(kn):
        KD = pd.read_csv(kn); KD = KD[KD.durum == "BEKLİYOR"]
        for _, p in KD.drop_duplicates("coin", keep="last").iterrows():
            H = H1C.get(p.coin)
            if H is None: continue
            H = H[pd.to_datetime(H["t"], unit="ms") >= pd.Timestamp(p.zaman_utc).floor("h")]
            if not len(H): continue
            dol = H.index[H["l"] <= p.ust]; dur = "banda gelmedi"; sonr = ""
            if len(dol):
                h2 = H.loc[dol[0]:]; dur = "DOLDU"
                st = h2.index[h2["l"] <= p.stop]; t1 = h2.index[h2["h"] >= p.tp1]
                if len(st) and (not len(t1) or st[0] <= t1[0]): dur = "DOLDU → STOP"
                elif len(t1): dur = "DOLDU → TP1 ✅" + (" → TP2 ✅" if (h2.loc[t1[0]:]["h"] >= p.tp2).any() else "")
            fy = H["c"].iloc[-1]
            TK.append(f"| {p.coin} | {f(p.alt)} – {f(p.ust)} | {f(p.stop)} | {f(p.tp1)} | {f(fy)} | {f(H['l'].min())} / {f(H['h'].max())} | {dur} |")
    try:                                                           # 23.12: plan sonuçlarını karneye GERİ YAZ (önceden hiç yazılmıyordu)
        from karne import karne_guncelle
        KS = karne_guncelle(kn, H1C)
    except Exception as e:
        print("karne güncellenemedi:", e); KS = []
    K2 = (["## 📋 Önceki planların durumu", "", "| Coin | Bant | Stop | TP1 | Şimdi | Plan sonrası dip / tepe | Durum |", "|---|---|---|---|---|---|---|"] + TK + [""]) if TK else []
    # ---- KEŞİF: yeni 4H trend dönüşleri + 4H hacim patlamaları (izleme; kırılım KOVALANMAZ, geri çekilme beklenir)
    t4 = T["t4"].max()
    X1 = T[(T.kesisim4) & (T.adx4 > 18) & (T.pdi4 > T.mdi4) & (T.coin != "BTC")].sort_values("rs7", ascending=False).head(10)
    X2 = T[(T.hacim4 >= 3) & (T.mum4 > 0) & (T.ust_kap4 >= 0.6) & (T.coin != "BTC")].sort_values("hacim4", ascending=False).head(10)
    KX = [f"## 🔭 Keşif (son kapanan 4H mum: {(t4 + pd.Timedelta(hours=3)):%H:%M} TR)", "", "**Yeni başlayan 4H trendler** (EMA20 son 1–2 mumda EMA50'yi yukarı kesti, +DI > −DI)", "",
          "| Coin | Fiyat | 4H EMA20 / EMA50 | 4H ADX | 1H RSI | 7g BTC'ye göre | Günlük EMA20 üstü | 24s hacim |", "|---|---|---|---|---|---|---|---|"]
    KX += [f"| **{r.coin}** | {f(r.fiyat)} | {f(r.e4_20)} / {f(r.e4_50)} | {r.adx4:.0f} | {r.rsi1:.0f} | %{100*r.rs7:+.1f} | {'✅' if r.d_ust else '—'} | {r.qv24/1e6:.1f}M |" for _, r in X1.iterrows()] or ["| — | | | | | | | |"]
    KX += ["", "**4H hacim patlamaları** (kapanan 4H mumda hacim ≥ 3× son 30 mum ort., yeşil, mumun üst %40'ında kapanış) — ⚠️ ileri testte 4 günün 4'ünde de evrenin gerisinde (8s ufuk); sadece izle, kırılımda alma", "",
           "| Coin | Fiyat | 4H mum | Hacim katı | 4H RSI | Yapı | 4H EMA20 | 24s hacim |", "|---|---|---|---|---|---|---|---|"]
    KX += [f"| **{r.coin}** | {f(r.fiyat)} | %{100*r.mum4:+.1f} | {r.hacim4:.1f}× | {r.rsi4:.0f} | {r.yapi}/4 | {f(r.e4_20)} | {r.qv24/1e6:.1f}M |" for _, r in X2.iterrows()] or ["| — | | | | | | | |"]
    KX += [""]
    # ---- 15 DAKİKA katmanı
    K15 = []; AL = []
    if "e15_20" in T.columns:
        b = T[T.coin == "BTC"].iloc[0]; t15 = T["t15"].max()
        K15 = [f"## ⚡ 15 dakika (son kapanan 15m: {(pd.Timestamp(t15) + pd.Timedelta(hours=3)):%H:%M} TR)", "",
               f"BTC 15m: fiyat {f(b.fiyat15)} · 15m EMA20 {f(b.e15_20)} / EMA50 {f(b.e15_50)} · 15m RSI {b.rsi15:.0f} · son 1 saat %{100*b.ret1s:+.2f} · son 3 saat dip {f(b.dip3s)} / tepe {f(b.tepe3s)}", ""]
        G15 = T[(T.e1_20 > T.e1_50) & (T.e15_20 > T.e15_50) & (T.fiyat15 > T.e15_50) & (T.uzama15.between(-0.5, 1.2)) & (T.rsi15.between(40, 66)) & (T.qv24 >= 2e6) & (T.coin != "BTC")].copy()
        G15["skor"] = G15.rs7.rank(pct=True) + G15.adx1.clip(upper=50).rank(pct=True) + (G15.e4_20 > G15.e4_50) * 0.5
        G15 = G15.sort_values("skor", ascending=False).head(12)
        K15 += ["**15m EMA20'ye geri çekilme** (1H trend yukarı, 15m EMA20>EMA50, fiyat 15m EMA20'ye yakın)", "",
                "| Coin | Fiyat | 15m EMA20 / EMA50 | 15m RSI | Son 1s | Alım (limit) | Stop | Hedef 1 | Hedef 2 | Risk | 4H trend |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for _, r in G15.iterrows():
            g = min(r.fiyat15, r.e15_20); st = min(r.e15_50, r.dip3s) - 0.3 * r.atr15; rk = g - st
            if rk <= 0 or rk / g > 0.05: continue
            h1_ = max(r.tepe3s, g + 1.5 * rk); h1_ = min(h1_, g + 2 * rk); h2_ = g + 3 * rk
            K15.append(f"| **{r.coin}** | {f(r.fiyat15)} | {f(r.e15_20)} / {f(r.e15_50)} | {r.rsi15:.0f} | %{100*r.ret1s:+.1f} | {f(g)} | {f(st)} | {f(h1_)} | {f(h2_)} | %{100*rk/g:.1f} | {'✅' if r.e4_20 > r.e4_50 else '—'} |")
            AL.append(dict(coin=r.coin, zd="15m vur-kaç", fiyat=r.fiyat15, alt=g, ust=g, stop=st, tp1=h1_, tp2=h2_, risk=rk / g, uz=max(0.0, (r.fiyat15 - g) / r.fiyat15), boyut="tam", sure="90 dk", qv=r.qv24, oncelik=3))
        X15 = T[(T.v15 >= 3) & (T.mum15 > 0) & (T.ust15 >= 0.6) & (T.qv24 >= 2e6) & (T.coin != "BTC")].sort_values("v15", ascending=False).head(10)
        K15 += ["", "**15m hacim patlamaları** (son 15m mum hacmi ≥ 3× son 40 mum ort., yeşil, üst %40'ta kapanış — kovalama, izle)", "",
                "| Coin | Fiyat | 15m mum | Hacim katı | 15m RSI | 1H trend | 4H trend | 24s hacim |", "|---|---|---|---|---|---|---|---|"]
        K15 += [f"| **{r.coin}** | {f(r.fiyat15)} | %{100*r.mum15:+.1f} | {r.v15:.1f}× | {r.rsi15:.0f} | {'✅' if r.e1_20 > r.e1_50 else '—'} | {'✅' if r.e4_20 > r.e4_50 else '—'} | {r.qv24/1e6:.1f}M |" for _, r in X15.iterrows()] or ["| — | | | | | | | |"]
        K15 += [""]
    # ---- ✅ ALIM LİSTESİ (19.12): tüm katmanlardan şu an bantta olan net alımlar + bekleyen limit emirler
    for _, r in Q.iterrows() if len(Q) else []:
        AL.append(dict(coin=r.coin, zd="1H gün içi", fiyat=r.fiyat, alt=r.alt, ust=r.ust, stop=r.stop, tp1=r.tp1, tp2=r.tp2, risk=r.risk, uz=r.uz, boyut="tam", sure="12 saat", qv=r.qv, oncelik=2))
    for _, r in P.iterrows() if len(P) else []:
        _sk = bool(T.set_index("coin").hacim4.get(r.coin, 9) < 1)   # 21.12: 4H plan + sakin hacim (ileri test 16s +1,6 puan, 5/5 gün pozitif)
        AL.append(dict(coin=r.coin, zd="4H swing ⭐" if _sk else "4H swing", fiyat=r.fiyat, alt=r.alt, ust=r.ust, stop=r.stop, tp1=r.tp1, tp2=r.tp2, risk=r.risk_pct, uz=r.uzaklik, boyut="tam" if r.risk_pct <= 0.06 else "yarım", sure="3 gün", qv=r.qv, oncelik=0 if _sk else 1))
    # 21.12 revizyon: momentum lideri ALIM LİSTESİ'nden çıkarıldı (ileri test 16s: evrene göre −1,1 puan, 5 günün 3'ünde negatif,
    # kötü sonuç oranı %21,5 vs evren %9). Bölüm bilgi amaçlı raporda kalır.
    for _, r in (MLP.iloc[0:0] if len(MLP) else MLP).iterrows() if len(MLP) else []:
        AL.append(dict(coin=r.coin, zd="Momentum lideri", fiyat=r.fiyat, alt=r.alt, ust=r.ust, stop=r.stop, tp1=r.tp1, tp2=np.nan, risk=r.risk, uz=r.uz, boyut="çeyrek", sure="takipli stop", qv=r.qv, oncelik=4))
    AL = pd.DataFrame(AL); SIMDI = BEK = DAR = pd.DataFrame()
    # ---- 🤖 GİL-v2 ML skoru (GÖLGE MOD, 20.12): gösterilir + ileri test için kaydedilir; kararı tek başına vermez
    ML = None; ML_NOT = ""
    try:
        from gil.canli import skorla
        ML, meta_ml = skorla(list(T.coin))
        if ML is None: ML_NOT = f"ML skoru yok: {meta_ml}"
        else: ML.to_csv(f"{OUT}/ml_skor.csv")
    except Exception as e:
        ML_NOT = f"ML skoru hesaplanamadı ({type(e).__name__}: {e})"
    mlp = lambda c: (f"%{100*ML.skor_pct[c]:.0f}" if ML is not None and c in ML.index and ML.skor_pct[c] == ML.skor_pct[c] else "—")
    BTCZ = (btc.get("fiyat15", btc["fiyat"]) < btc.get("e15_50", 0)) if "e15_50" in T.columns else False
    KA = ["## ✅ ALIM LİSTESİ", ""]
    if BTCZ:
        KA += [f"⛔ **BTC 15m EMA50'nin altında ({f(btc['e15_50'])}) — yeni alım YOK.** Aşağıdaki seviyeler yalnızca BTC 15m EMA50 üstünde kapanırsa geçerli.", ""]
    if len(AL):
        # 20.12 revizyonu: 24s hacim patlaması (hacim_k ≥3) da çıkarıldı — ileri testte 16s ufukta 4 günün 4'ünde evrenin gerisinde (ort. −%4,6)
        AL = AL[~AL.coin.isin(BO.coin) & ~AL.coin.isin(T[(T.hacim4 >= 3) & (T.mum4 > 0)].coin) & ~AL.coin.isin(T[T.hacim_k >= 3].coin) & (AL.qv >= 2e6)]
        # 21.12 15:00 revizyonu: alım listesi yalnız 4H plan (6 günlük ileri test: 4H ≈0 / sakin hacimli 4H +0,5 ve 6 günün 5'i pozitif;
        # 1H −0,3 ve 15m −0,3, ikisi de 6 günün 4'ünde negatif; 2,5 yıllık turnuvada 1H plan t −3,5). 1H/15m ayrıntı dosyasında kalır.
        AL = AL[AL.zd.str.startswith("4H")]
        AL["alpha"] = AL.coin.str.endswith("·α"); AL.loc[AL.alpha & (AL.boyut == "tam"), "boyut"] = "yarım"
        # 20.12 15:00 revizyonu: stop < %2 olan satırlar alım listesinden çıkarıldı (GİL-v1: dar stopta maliyet ≈ −0,2R/işlem; 15m listesi ileri testte 5 günde ≈ 0)
        DAR = AL[AL.risk < 0.02]; AL = AL[AL.risk >= 0.02]
        SIMDI = AL[AL.uz <= 0.005].sort_values(["oncelik", "risk"]).drop_duplicates("coin").head(10)
        BEK = AL[(AL.uz > 0.005) & (AL.uz <= 0.03) & ~AL.coin.isin(SIMDI.coin)].sort_values(["uz"]).drop_duplicates("coin").head(10)
        hd = "| # | Coin | Zaman dilimi | Alım (limit) | Stop | TP1 | TP2 | Risk | Boyut | Süre sınırı | ML skor |"
        KA += ["**1) ŞİMDİ AL — fiyat alım bölgesinde (limit emir)** · ⚠️ stop %2'den darsa maliyet kazancı yer (GİL testi)", "", hd, "|" + "---|" * 11]
        KA += [f"| {i} | **{r.coin}** | {r.zd} | {f(r.ust) if r.alt == r.ust else f(r.alt) + ' – ' + f(r.ust)} | {f(r.stop)} | {f(r.tp1)} | {f(r.tp2) if r.tp2 == r.tp2 else 'takipli'} | %{100*r.risk:.1f}{' ⚠️' if r.risk < 0.02 else ''} | {r.boyut} | {r.sure} | {mlp(r.coin)} |" for i, (_, r) in enumerate(SIMDI.iterrows(), 1)] or ["| — | Şu an bölgede alım yok | | | | | | | | | |"]
        KA += ["", "**2) BEKLEYEN LİMİT EMİRLER — fiyat bölgeye %0,5–3 uzaklıkta (emri koy, gelirse dolsun)**", "", "| # | Coin | Zaman dilimi | Alım bandı | Uzaklık | Stop | TP1 | TP2 | Risk | Boyut | ML skor |", "|" + "---|" * 11]
        KA += [f"| {i} | **{r.coin}** | {r.zd} | {f(r.alt)} – {f(r.ust)} | %{100*r.uz:.1f} | {f(r.stop)} | {f(r.tp1)} | {f(r.tp2) if r.tp2 == r.tp2 else 'takipli'} | %{100*r.risk:.1f}{' ⚠️' if r.risk < 0.02 else ''} | {r.boyut} | {mlp(r.coin)} |" for i, (_, r) in enumerate(BEK.iterrows(), 1)] or ["| — | | | | | | | | | | |"]
        if len(SIMDI):                                             # ALIM LİSTESİ'ndeki "şimdi al" satırlarını da karneye yaz (takip için)
            kn2 = f"{OUT}/plan_karnesi.csv"; Kd2 = pd.read_csv(kn2) if os.path.exists(kn2) else pd.DataFrame()
            Y2 = SIMDI[["coin", "fiyat", "alt", "ust", "stop", "tp1", "tp2"]].copy(); Y2.insert(0, "zaman_utc", pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M"))
            Y2["kural"] = "ALIM_LISTESI_" + SIMDI.zd.str.replace(" ", "_").values; Y2["durum"] = "BEKLİYOR"; pd.concat([Kd2, Y2]).to_csv(kn2, index=False)
    MLU = MLS = pd.DataFrame()
    if ML is not None:
        U2 = ML[ML.uygun & ~ML.index.isin(BO.coin) & ~ML.index.isin(T[(T.hacim4 >= 3) & (T.mum4 > 0)].coin)]
        MLU = U2.sort_values("skor", ascending=False).head(5); MLS = U2.sort_values("skor").head(5)
        KA += ["", "**3) 🤖 ML gölge listesi (GİL-v2 modeli, en yüksek skorlu 5 — deneysel; kararı tek başına vermez)**",
               "Modelin öğrendiği işlem: şimdiki fiyattan giriş · stop 1,5×ATR(4H) · hedef 2R · en fazla 48 saat. Geliştirme (25 ay): ilk-5 −0,025R, evreni ayların %84'ünde geçti · **Saklı sınav (Ağu–Kas 2026): ilk-5 +0,070R, 4/4 ay evrenin üstünde ✅**. Boyut: risk/stop mesafesine göre — geniş stoplu coinde küçük pozisyon.",
               f"BTC 4H rejimi şu an: **{'YUKARI ✅ (saklı sınavda ilk-5 +0,18R)' if btc['e4_20'] > btc['e4_50'] else 'AŞAĞI ⚠️ (saklı sınavda ilk-5 ≈ 0R — bekle ya da çeyrek boyut)'}**", "",
               "| # | Coin | Fiyat | Stop | Hedef (2R) | Risk | 30g getiri | 30g tepeye uzaklık | ML skor |", "|" + "---|" * 9]
        KA += [f"| {i} | **{c}** | {f(r.c)} | {f(r.stop)} | {f(r.tp)} | %{100*r.risk_pct:.1f} | %{100*(np.exp(r.r720)-1):+.0f} | %{100*(np.exp(r.d_hi720)-1):+.1f} | %{100*r.skor_pct:.0f} |" for i, (c, r) in enumerate(MLU.iterrows(), 1)]
    elif ML_NOT:
        KA += ["", f"<sub>{ML_NOT}</sub>"]
    if len(AL) and len(DAR):
        KA += ["", f"<sub>Stop %2'den dar olduğu için alım listesine alınmayanlar (maliyet kazancı yer): {', '.join(DAR.drop_duplicates('coin').coin.head(12))}</sub>"]
    KA += ["", "Kurallar: işlem başına risk kasanın %0,5–1'i · TP1'de yarısını sat, stopu girişe çek · aynı anda en fazla 3 işlem · Alpha yarım boyut · blow-off, 4H hacim patlaması ve 24s hacim patlaması (≥3×) yaşayanlar listeden otomatik çıkarıldı (ileri testte üçü de tutarlı biçimde evrenin gerisinde).", ""]
    # ---- 🧠 Piyasa psikolojisi (21.12): korku/açgözlülük, fonlama, açık pozisyon, tasfiyeler, kalabalık vs büyükler, genişlik → yorum + boyut çarpanı
    PS = []
    try:
        import psikoloji
        PM, PS, _carp = psikoloji.olc(T, btc)
        if KA: KA.insert(2, f"🧠 **Psikoloji boyut çarpanı ×{_carp:g}** ({PM.get('faz', '')}) — tablodaki boyutu bununla çarp."); KA.insert(3, "")
        pl = f"{OUT}/psikoloji_log.csv"; Y = pd.DataFrame([{"zaman_utc": pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M"), "btc": btc["fiyat"], **{k: v for k, v in PM.items() if isinstance(v, (int, float, bool, np.floating, np.integer, str))}}])
        (pd.concat([pd.read_csv(pl), Y]) if os.path.exists(pl) else Y).to_csv(pl, index=False)
    except Exception as e:
        PS = ["## 🧠 Piyasa psikolojisi", "", f"(veri alınamadı: {e})", ""]
    L = L[:4] + PS + KA + K15 + K1 + KX + K2 + KS + K + L[4:]
    if len(P):
        kn = f"{OUT}/plan_karnesi.csv"; Kd = pd.read_csv(kn) if os.path.exists(kn) else pd.DataFrame()
        Y = P[["coin", "fiyat", "alt", "ust", "stop", "tp1", "tp2"]].copy(); Y.insert(0, "zaman_utc", pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M")); Y["kural"] = "4H_trend_geri_cekilme"; Y["durum"] = "BEKLİYOR"
        pd.concat([Kd, Y]).to_csv(kn, index=False)
    # ---- 🔬 Alternatif taramalar (21.12): ana liste 4H plan; bunlar canlı ileri testte izlenir, kanıt birikirse terfi eder
    ALT = {}
    try:
        U = T[(T.qv24 >= 2e6) & (T.coin != "BTC")].copy()
        p4 = (U.e4_20 > U.e4_50) & (U.fiyat > U.e4_50) & (U.adx4 > 25) & (U.pdi4 > U.mdi4) & (U.uzama_atr <= 1.5) & (U.rsi1 < 72)
        evh = U.h24.median()
        M = {"alt_4H_sakin_hacim": (p4 & (U.hacim4 < 1), "4H plan + geri çekilme düşük hacimle (satış baskısı yok)"),
             "alt_4H_gunluk_trend": (p4 & (U.fiyat > U.d20) & U.rsiD.between(50, 68), "4H plan + günlük EMA20 üstü, günlük RSI 50–68"),
             "alt_4H_derin_geri": (p4 & (U.rsi1 < 45), "4H trend içinde derin geri çekilme (1H RSI < 45)"),
             "alt_dayanikli": ((U.h24 > evh + 0.03) & (evh < 0) & (U.yapi >= 2) & (U.hacim_k < 3), "piyasa düşerken 24s'te evrenden ≥3 puan iyi, yapı sağlam"),
             "alt_sikisma": ((U.adx4 < 18) & (U.fiyat > U.e4_50) & U.uzama_atr.between(-0.5, 0.5) & (U.hacim4 < 1), "4H sıkışma: trendsiz, EMA50 üstü, sakin hacim (kırılım adayı)"),
             "alt_guclu_kapanis": ((U.ust_kap4 >= 0.8) & (U.mum4 > 0) & U.hacim4.between(1.2, 3) & (U.rsi1 < 72), "4H mum tepeye yakın kapandı, ılımlı hacim artışı"),
             "alt_asiri_satim": ((U.rsi4 < 30) & (U.rsiD > 40), "4H aşırı satım, günlük yapı bozulmamış (tepki adayı)")}
        if "tv_rsi2_4H" in U.columns:   # 🏁 strateji turnuvası adayları (2,5 yıl geçmiş + saklı sınavda pozitif; canlıda doğrulanıyor)
            vr = U.vol30.rank(pct=True)
            M.update({"trn_rsi2_connors_4H": (U.tv_rsi2_4H == True, "🏁 4H RSI(2) < 10 + 4H SMA200 üstü (Connors; geçmiş +0,25, saklı +0,23, 3/4 ay)"),
                      "trn_zskor_dip_1H": (U.tv_zskor_dip_1H == True, "🏁 1H z-skor < −2 + 1H EMA200 üstü (geçmiş +0,22, saklı +0,28, 3/4 ay)"),
                      "trn_bb_alt_trendde_1H": (U.tv_bb_alt_1H == True, "🏁 1H alt Bollinger altı + SMA100 üstü (geçmiş +0,17, saklı +0,34, 4/4 ay)"),
                      "trn_taker_alim_1H": (U.tv_taker_1H == True, "🏁 1H alıcı baskısı (taker ≥%58, hacim ılımlı) (saklı +0,32, 4/4 ay)"),
                      "trn_dusuk_oynaklik": ((vr <= 0.1) & (U.r30 > 0), "🏁 en düşük oynaklık dilimi + 30g artıda (geçmiş t 3,1, %77 ay pozitif)"),
                      "trn_trend_dip_taker": (((U.tv_rsi2_4H == True) | (U.tv_zskor_dip_1H == True) | (U.tv_bb_alt_1H == True)) & (U.tv_taker_1H == True),
                                              "🏁⭐ trend içi aşırı satım + 1H alıcı baskısı (v2 işlem testi: geçmiş +0,20R 18/28 ay, saklı +0,31R 3/4 ay; nadir — ayda ~8)")})
        AK = ["## 🔬 Alternatif taramalar (ileri testte — alım listesi değil)", "",
              "Ana alım listesi **4H plan** (canlı testte en tutarlı liste; 2,5 yıllık geçmişte evrene göre ≈0). 🏁 = strateji turnuvası adayları (evrene göre pozitif; tek başına işlem sistemi olarak v2'de geçmedi — TREND_DIP net −0,04R). 🏁⭐ = v2'de iki dönemde de kârlı kalan tek varyant. Aşağıdakiler her taramada kaydedilip ileri testle ölçülüyor; birkaç gün tutarlı biçimde evreni geçen terfi eder. ⭐ = 4H plan + sakin hacim (alım listesinde öncelikli).", "",
              "| Tarama | Mantık | Adet | Coinler (24s hacme göre) |", "|---|---|---|---|"]
        for k, (m, ac) in M.items():
            c = U[m].sort_values("qv24", ascending=False).coin; ALT[k] = list(c)
            AK.append(f"| {k} | {ac} | {len(c)} | {', '.join(c.head(8)) or '—'} |")
        L += [""] + AK
    except Exception as e:
        L += ["", f"(alternatif tarama hatası: {e})"]
    # ---- 🧪 Liste ileri testi: her çalışmada listeleri kaydet, 12–36 saat önceki listelerin bugüne getirisini evren medyanına göre ölç
    try:
        now = pd.Timestamp.now("UTC"); lg = f"{OUT}/liste_log.csv"
        kay = [("evren", T.coin), ("momentum_lider", MLP.coin if len(MLP) else []), ("blowoff", BO.coin), ("plan_4H", P.coin if len(P) else []),
               ("plan_1H", Q.coin if len(Q) else []), ("15m_geri_cekilme", G15.coin if "e15_20" in T.columns else []), ("kesif_4H_kesisim", X1.coin), ("kesif_4H_hacim", X2.coin),
               ("ml_ilk5", MLU.index if len(MLU) else []), ("ml_son5", MLS.index if len(MLS) else [])] + list(ALT.items())
        fy = T.set_index("coin").fiyat
        Y = pd.DataFrame([dict(zaman_utc=now.strftime("%Y-%m-%d %H:%M"), liste=k, coin=c, fiyat=fy.get(c)) for k, cs in kay for c in cs])
        LG = pd.read_csv(lg) if os.path.exists(lg) else pd.DataFrame(columns=Y.columns)
        LG = pd.concat([LG, Y]); LG = LG[pd.to_datetime(LG.zaman_utc, utc=True) >= now - pd.Timedelta(days=14)]; LG.to_csv(lg, index=False)
        E = LG[pd.to_datetime(LG.zaman_utc, utc=True).between(now - pd.Timedelta(hours=36), now - pd.Timedelta(hours=12))].copy()
        if len(E):
            E["simdi"] = E.coin.map(fy); E = E.dropna(subset=["simdi", "fiyat"]); E["ret"] = E.simdi / E.fiyat - 1
            med = E[E.liste == "evren"].groupby("zaman_utc").ret.median(); E["ex"] = E.ret - E.zaman_utc.map(med)
            ozet = E.groupby("liste").agg(n=("ret", "size"), ort=("ret", "mean"), fark=("ex", "mean"), kaz=("ex", lambda x: (x > 0).mean()), buyuk=("ret", lambda x: (x > 0.05).mean()), kotu=("ret", lambda x: (x < -0.05).mean()))
            TT = ["## 🧪 Liste ileri testi (12–36 saat önce verilen listeler → şimdiki fiyat)", "",
                  "| Liste | Gözlem | Ort. getiri | Evren medyanına göre | Evreni geçen % | > +%5 | < −%5 |", "|---|---|---|---|---|---|---|"]
            TT += [f"| {k} | {int(r.n)} | %{100*r.ort:+.1f} | %{100*r.fark:+.1f} | %{100*r.kaz:.0f} | %{100*r.buyuk:.0f} | %{100*r.kotu:.0f} |" for k, r in ozet.iterrows()]
            L += [""] + TT
            # tarama saatine göre (TR): Ekonomikoçu saatleri (01/05/09/13/17/21) · Binance 4H kapanışları (03/07/11/15/19/23) · diğer
            E["saat"] = (pd.to_datetime(E.zaman_utc, utc=True) + pd.Timedelta(hours=3)).dt.hour
            E["grup"] = np.where(E.saat.isin([1, 5, 9, 13, 17, 21]), "01/05/09/13/17/21", np.where(E.saat.isin([3, 7, 11, 15, 19, 23]), "4H kapanış 03/07/11/15/19/23", "diğer saatler"))
            SG = E[E.liste != "evren"].groupby(["liste", "grup"]).agg(n=("ex", "size"), fark=("ex", "mean"), kaz=("ex", lambda x: (x > 0).mean()))
            EV = E[E.liste == "evren"].groupby("grup").ret.mean()
            if len(SG):
                L += ["", "**Tarama saatine göre** (liste getirisi evren medyanına göre; parantez: evrenin ortalama getirisi)", "", "| Liste | Saat grubu | Gözlem | Evrene göre | Evreni geçen % |", "|---|---|---|---|---|"]
                L += [f"| {k[0]} | {k[1]} (%{100*EV.get(k[1], np.nan):+.1f}) | {int(r.n)} | %{100*r.fark:+.1f} | %{100*r.kaz:.0f} |" for k, r in SG.iterrows()]
            L += ["", "<sub>Az gözlemde sonuçlar gürültülüdür; kural değişikliği için en az 1–2 haftalık veri beklenir.</sub>"]
    except Exception as e:
        L += ["", f"(ileri test hatası: {e})"]
    open(f"{OUT}/anlik_detay.md", "w").write("\n".join(L))   # tüm ayrıntı (geliştirme için) — e-postaya gitmez
    # ---- 📄 SADE RAPOR (21.12): sadece karar için gerekenler; elenen listeler/sistemler gösterilmez
    S = [f"# Kripto tarama — {pd.Timestamp.now('Europe/Istanbul'):%d.%m.%Y %H:%M} TR", ""]
    PMx = locals().get("PM", {}) or {}
    carp = PMx.get("boyut_carpani", 1.0); e50 = btc.get("e15_50", np.nan); dip = btc.get("dip3s", np.nan)
    S += ["## Özet", "",
          f"- **Piyasa:** {PMx.get('faz', '—')} · BTC {f(btc.get('fiyat15', btc['fiyat']))} · günlük trend **{'yukarı' if btc['fiyat'] > btc['d20'] else 'aşağı'}**",
          f"- **Alım kapısı:** " + (f"⛔ **KAPALI** — BTC 15 dakikalıkta {f(e50)} üstünde kapanırsa açılır" if BTCZ else "✅ **AÇIK**"),
          f"- **Pozisyon boyutu:** normalin **×{carp:g}**'i (işlem başı risk kasanın %0,5'i × {carp:g})",
          f"- **Acil çıkış:** BTC 15 dakikalık kapanış {f(dip)} altına inerse açık pozisyonları kapat", ""]
    if PS:
        yor = next((x[2:] for x in PS if x.startswith("> ")), "")
        S += ["## 🧠 Piyasa psikolojisi", "", yor, ""] + [x for x in PS if x.startswith("|")] + [""]
    S += ["## ✅ Alım listesi", ""]
    if BTCZ: S += ["*Kapı kapalı: aşağıdaki seviyeler ancak kapı açılınca geçerli.*", ""]
    rr = lambda r: f"{f(r.ust)}" if r.alt == r.ust else f"{f(r.alt)} – {f(r.ust)}"
    tur = lambda z: {"4H swing ⭐": "4 saatlik ⭐ (3 gün)", "4H swing": "4 saatlik (3 gün)", "1H gün içi": "1 saatlik (12 saat)", "15m vur-kaç": "15 dk (90 dk)"}.get(z, z)
    if len(AL) and len(SIMDI):
        S += ["**Şimdi alınabilir** (limit emir):", "", "| Coin | Tür (süre) | Alım | Stop | Hedef 1 | Hedef 2 | Boyut |", "|---|---|---|---|---|---|---|"]
        S += [f"| **{r.coin}** | {tur(r.zd)} | {rr(r)} | {f(r.stop)} (−%{100*r.risk:.1f}) | {f(r.tp1)} | {f(r.tp2) if r.tp2 == r.tp2 else 'takipli'} | {r.boyut} |" for _, r in SIMDI.head(6).iterrows()]
    else: S += ["Şu an alım bölgesinde coin yok."]
    if len(AL) and len(BEK):
        S += ["", "**Bekleyen emir** (fiyat %0,5–3 uzakta; gelirse dolsun):", "", "| Coin | Tür (süre) | Alım | Uzaklık | Stop | Hedef 1 | Boyut |", "|---|---|---|---|---|---|---|"]
        S += [f"| **{r.coin}** | {tur(r.zd)} | {rr(r)} | %{100*r.uz:.1f} | {f(r.stop)} (−%{100*r.risk:.1f}) | {f(r.tp1)} | {r.boyut} |" for _, r in BEK.head(5).iterrows()]
    S += ["", "<sub>⭐ = geri çekilme düşük hacimle (en tutarlı alt tür). Stop altına inerse çık · Hedef 1'de yarısını sat, stopu girişe çek · süre dolarsa çık.</sub>", ""]
    iz = []
    td = ALT.get("trn_trend_dip_taker", []) if "ALT" in locals() else []
    if len(td): iz.append(f"- **🏁⭐ Trend içi dip + alıcı baskısı:** {', '.join(td[:6])} — geçmişte iki dönemde de kârlı kalan tek varyant; nadir çıkar, küçük boyut")
    if MLU is not None and len(MLU): iz.append(f"- **🤖 ML ilk 5:** {', '.join(MLU.index[:5])} — saklı sınavı geçen model; BTC 4H trendi {'yukarı ✅ (geçmişte en iyi dönem)' if btc['e4_20'] > btc['e4_50'] else 'aşağı ⚠️ (bu rejimde avantajı ≈ 0)'}")
    if iz: S += ["## 👀 Test edilen sinyaller (bilgi — alım listesi değil)", ""] + iz + [""]
    S += ["<sub>Ayrıntılı tablolar: sonuc/anlik_detay.md · Yatırım tavsiyesi değildir.</sub>"]
    md = "\n".join(S); open(f"{OUT}/anlik_rapor.md", "w").write(md); T.to_csv(f"{OUT}/anlik_tum.csv", index=False)
    open("baslik.txt", "w").write(f"Kripto {pd.Timestamp.now('Europe/Istanbul'):%d.%m %H:%M} — {'⛔ alım kapalı' if BTCZ else '✅ alım açık'} · {len(SIMDI) if len(AL) else 0} alım · {len(BEK) if len(AL) else 0} bekleyen · boyut ×{carp:g}"); print(md)

if __name__ == "__main__": main()
