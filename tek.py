# Tek coin detay: python tek.py  (semboller tetik/tek.txt içinde, boşlukla). Spot yoksa Alpha'da arar.
import os, time, requests, pandas as pd
import anlik as A
OUT = A.OUT
sy = open("tetik/tek.txt").read().split()[1:]   # ilk kelime zaman damgası
sat = []
liste = None
for s in sy:
    s = s.upper(); sat.append(f"# {s}  ({time.strftime('%d.%m %H:%M', time.gmtime(time.time()+3*3600))} TR)\n")
    sym = s + "USDT"; t24 = A.get("ticker/24hr", {"symbol": sym}); kaynak = "spot"
    if not t24 or "lastPrice" not in t24:
        if liste is None:
            try: liste = requests.get(f"{A.ALPHA_API}/wallet-direct/buw/wallet/cex/alpha/all/token/list", timeout=30, headers={"User-Agent": "Mozilla/5.0"}).json().get("data") or []
            except Exception: liste = []
        m = [t for t in liste if (t.get("symbol") or "").upper() == s]
        if not m: sat.append("Bulunamadı (spot/Alpha)\n"); continue
        t = m[0]; sym = f"{t['alphaId']}USDT"; kaynak = "alpha"
        sat.append(f"Alpha: fiyat {t.get('price')} · 24s %{t.get('percentChange24h')} · hacim24 {t.get('volume24h')} · likidite {t.get('liquidity')} · mcap {t.get('marketCap')} · listingCex {t.get('listingCex')} · zincir {t.get('chainName')}\n")
    else:
        sat.append(f"Spot: fiyat {t24['lastPrice']} · 24s %{t24['priceChangePercent']} · tepe {t24['highPrice']} · dip {t24['lowPrice']} · hacim {float(t24['quoteVolume']):,.0f}$\n")
    for iv, n in [("4h", 60), ("1h", 72), ("15m", 64)]:
        d = A.kl(sym, iv, n + 1)
        if d is None or len(d) < 20: sat.append(f"{iv}: veri yok\n"); continue
        d["e20"], d["e50"], d["rsi"], d["atr"] = A.ema(d.c, 20), A.ema(d.c, 50), A.rsi(d.c), A.atr(d)
        r = d.iloc[-1]
        sat.append(f"\n## {iv} — son kapanış {pd.to_datetime(r.t+3*3600e3, unit='ms'):%d.%m %H:%M} TR · c {r.c:.8g} · EMA20 {r.e20:.8g} · EMA50 {r.e50:.8g} · RSI {r.rsi:.0f} · ATR {r.atr:.6g} · dip/tepe(son {len(d)}) {d.l.min():.8g}/{d.h.max():.8g} · ort hacim {d.qv.mean():,.0f}\n")
        sat.append("zaman | o | h | l | c | hacim\n")
        for _, x in d.tail(16).iterrows():
            sat.append(f"{pd.to_datetime(x.t+3*3600e3, unit='ms'):%d.%m %H:%M} | {x.o:.8g} | {x.h:.8g} | {x.l:.8g} | {x.c:.8g} | {x.qv:,.0f}\n")
    sat.append("\n")
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, "tek_rapor.md"), "w").write("".join(sat)); print("".join(sat))
