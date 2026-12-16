# Anlık piyasa taraması (KANIT İDDİASI YOK — izleme listesi). python anlik.py
# Tüm likit Binance spot USDT pariteleri: 1D/4H/1H yapı, BTC'ye göre göreli güç, aşırı uzama, hacim.
import os, time, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
API = "https://data-api.binance.vision/api/v3"; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sonuc")
HARIC = {"USDC","FDUSD","TUSD","BUSD","DAI","USDP","EUR","TRY","BRL","GBP","AUD","USD1","PAXG","XAUT","USDE","AEUR","RLUSD","BFUSD","EURI","U","USDS","PYUSD","WBTC","WBETH","BNSOL"}

def get(p, q=None):
    for i in range(6):
        try:
            r = requests.get(f"{API}/{p}", params=q, timeout=30)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(1 + i)
    return None

def kl(s, iv, n):
    k = get("klines", {"symbol": s, "interval": iv, "limit": n})
    if not k: return None
    d = pd.DataFrame(k).iloc[:, [0, 1, 2, 3, 4, 7, 6]].astype(float); d.columns = ["t", "o", "h", "l", "c", "qv", "ct"]
    return d[d["ct"] <= time.time() * 1000].reset_index(drop=True)          # yalnız kapanmış mumlar

def ema(x, n): return x.ewm(span=n, adjust=False).mean()
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + u / v.replace(0, np.nan))
def atr(d, n=14):
    pc = d["c"].shift(); tr = pd.concat([d["h"] - d["l"], (d["h"] - pc).abs(), (d["l"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def analiz(s):
    try:
        D, H4, H1 = kl(s, "1d", 120), kl(s, "4h", 150), kl(s, "1h", 120)
        if D is None or H4 is None or H1 is None or len(D) < 60 or len(H4) < 100: return None
        c = H1["c"].iloc[-1]; e4_20, e4_50 = ema(H4["c"], 20).iloc[-1], ema(H4["c"], 50).iloc[-1]
        d20, d50 = ema(D["c"], 20).iloc[-1], ema(D["c"], 50).iloc[-1]; a4 = atr(H4).iloc[-1]
        r1, r4, rd = rsi(H1["c"]).iloc[-1], rsi(H4["c"]).iloc[-1], rsi(D["c"]).iloc[-1]
        ret24 = c / H1["c"].iloc[-25] - 1; ret7 = c / D["c"].iloc[-8] - 1
        vol_k = H4["qv"].iloc[-6:].sum() / (H4["qv"].iloc[-60:-6].mean() * 6)        # son 24s hacmi / önceki 9 gün ort.
        yapi = int(c > e4_20) + int(e4_20 > e4_50) + int(c > d20) + int(d20 > d50)
        uzama = (c - e4_20) / a4
        dip = H4["l"].iloc[-12:].min()                                                  # son 2 gün dibi
        return dict(coin=s[:-4], fiyat=c, h24=ret24, g7=ret7, yapi=yapi, rsi1=r1, rsi4=r4, rsiD=rd, hacim_k=vol_k, uzama_atr=uzama,
                    e4_20=e4_20, e4_50=e4_50, d20=d20, atr4=a4 / c, dip2g=dip, tepe7=D["h"].iloc[-7:].max(), tepe30=D["h"].iloc[-30:].max(), qv24=H1["qv"].iloc[-24:].sum())
    except Exception: return None

def main():
    info = get("exchangeInfo", {"permissions": "SPOT"}); tk = {d["symbol"]: float(d["quoteVolume"]) for d in get("ticker/24hr", {"type": "MINI"})}
    sem = [x["symbol"] for x in info["symbols"] if x["quoteAsset"] == "USDT" and x["status"] == "TRADING" and x["baseAsset"] not in HARIC
           and not any(x["baseAsset"].endswith(z) and len(x["baseAsset"]) > len(z) + 1 for z in ("UP", "DOWN", "BULL", "BEAR")) and tk.get(x["symbol"], 0) >= 3e6]
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(analiz, sem) if r]
    T = pd.DataFrame(R); btc = T[T.coin == "BTC"].iloc[0]
    T["rs24"] = T["h24"] - btc["h24"]; T["rs7"] = T["g7"] - btc["g7"]
    pozitif = (T["h24"] > 0).mean(); yapi_iyi = (T["yapi"] >= 3).mean()
    # aday: yapı ≥3/4, BTC'yi 7 günde geçmiş, aşırı uzamamış (4H EMA20'ye ≤1.5 ATR, 1H RSI<72), likit
    A = T[(T.yapi >= 3) & (T.rs7 > 0) & (T.uzama_atr <= 1.5) & (T.rsi1 < 72) & (T.qv24 >= 5e6)].copy()
    A["skor"] = A["rs7"].rank(pct=True) + A["hacim_k"].clip(upper=3).rank(pct=True) + (A["yapi"] == 4) * 0.5 - A["uzama_atr"].clip(lower=0).rank(pct=True) * 0.5
    A = A.sort_values("skor", ascending=False).head(12)
    f = lambda v: f"{v:,.2f}" if v >= 100 else f"{v:.4f}" if v >= 1 else f"{v:.6f}" if v >= 0.001 else f"{v:.8f}"
    L = [f"# Anlık tarama — {pd.Timestamp.now('Europe/Istanbul'):%d.%m.%Y %H:%M} TR", "",
         f"{len(T)} likit USDT paritesi (24s hacim ≥ 3M) · 24 saatte yükselen %{100*pozitif:.0f} · 4H+günlük yapısı sağlam (≥3/4) %{100*yapi_iyi:.0f}",
         f"BTC {f(btc['fiyat'])} · 24s %{100*btc['h24']:+.1f} · 7g %{100*btc['g7']:+.1f} · yapı {btc['yapi']}/4 · 1H RSI {btc['rsi1']:.0f}", "",
         "## Adaylar (yapı ≥3/4, 7 günde BTC'yi geçmiş, aşırı uzamamış)", "",
         "| Coin | Fiyat | 24s | 7g | BTC'ye göre 7g | Yapı | RSI 1H/4H/G | Hacim (24s/ort) | 4H EMA20 | 4H EMA50 | 2g dibi | 7g tepe | 30g tepe | 4H ATR |", "|" + "---|" * 14]
    for _, r in A.iterrows():
        L.append(f"| {r.coin} | {f(r.fiyat)} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | %{100*r.rs7:+.1f} | {r.yapi}/4 | {r.rsi1:.0f}/{r.rsi4:.0f}/{r.rsiD:.0f} | {r.hacim_k:.1f}× | {f(r.e4_20)} | {f(r.e4_50)} | {f(r.dip2g)} | {f(r.tepe7)} | {f(r.tepe30)} | %{100*r.atr4:.1f} |")
    U = T[(T.yapi >= 3) & ((T.uzama_atr > 1.5) | (T.rsi1 >= 72))].sort_values("g7", ascending=False).head(10)
    L += ["", "## Güçlü ama aşırı uzamış (kovalamaya değmez, geri çekilme beklenir)", "", "| Coin | Fiyat | 24s | 7g | RSI 1H | 4H EMA20'den uzaklık (ATR) |", "|---|---|---|---|---|---|"]
    L += [f"| {r.coin} | {f(r.fiyat)} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | {r.rsi1:.0f} | {r.uzama_atr:.1f} |" for _, r in U.iterrows()]
    B = T.sort_values("h24", ascending=False).head(10)
    L += ["", "## 24 saatin en çok yükselenleri (bağlam)", "", "| Coin | 24s | 7g | Yapı | RSI 1H |", "|---|---|---|---|---|"] + [f"| {r.coin} | %{100*r.h24:+.1f} | %{100*r.g7:+.1f} | {r.yapi}/4 | {r.rsi1:.0f} |" for _, r in B.iterrows()]
    md = "\n".join(L); open(f"{OUT}/anlik_rapor.md", "w").write(md); T.to_csv(f"{OUT}/anlik_tum.csv", index=False)
    open("baslik.txt", "w").write(f"Anlık tarama {pd.Timestamp.now('Europe/Istanbul'):%d.%m %H:%M} — {len(A)} aday"); print(md)

if __name__ == "__main__": main()
