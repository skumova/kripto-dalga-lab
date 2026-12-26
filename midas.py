# Platform listesindeki tüm coinler, alım listesiyle AYNI 4H geri çekilme kuralıyla. python midas.py  (liste: midas_liste.txt, 16.10.2026 sayfa kopyası)
# Veri: Binance spot; orada yoksa Gate.io spot. anlik kayıtlarına ve sınavlara dokunmaz.
import os, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A
SABIT = A.HARIC | {"USDT", "EURT"}; KAYNAK = {}
_kl = A.kl
def gate(yol, q):
    for i in range(3):
        try:
            r = requests.get("https://api.gateio.ws/api/v4/spot/" + yol, params=q, timeout=30)
            if r.status_code == 200: return r.json()
            if r.status_code in (400, 404): return None
        except Exception: pass
        time.sleep(1 + i)
def kl(s, iv, n):
    if KAYNAK.get(s) != "Gate": return _kl(s, iv, n)
    k = gate("candlesticks", {"currency_pair": s[:-4] + "_USDT", "interval": iv, "limit": n})
    if not k: return None
    ms = {"1d": 86400000, "4h": 14400000, "1h": 3600000, "15m": 900000}[iv]
    d = pd.DataFrame([[float(x[0]) * 1000, float(x[5]), float(x[3]), float(x[4]), float(x[2]), float(x[1])] for x in k], columns=["t", "o", "h", "l", "c", "qv"])
    d["ct"] = d.t + ms - 1; d["n"] = 0.0; d["tbq"] = 0.0
    return d[d.ct <= time.time() * 1000].reset_index(drop=True)
A.kl = kl
def f(x): return f"{x:.6g}"
def main():
    L = open("midas_liste.txt").read().split()
    tk = {d["symbol"]: float(d["quoteVolume"]) for d in A.get("ticker/24hr", {"type": "MINI"})}
    ac = {x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING"}
    gt = {d["currency_pair"]: float(d.get("quote_volume") or 0) for d in (gate("tickers", {}) or [])}
    V = {}; yok = []
    for c in L:
        if c in SABIT: continue
        s = c + "USDT"
        if s in ac: KAYNAK[s] = "Binance"; V[s] = tk.get(s, 0)
        elif c + "_USDT" in gt: KAYNAK[s] = "Gate"; V[s] = gt[c + "_USDT"]
        else: yok.append(c)
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(A.analiz, V) if r]
    T = pd.DataFrame(R); T["kaynak"] = [KAYNAK[c + "USDT"] for c in T.coin]; T["qv"] = [V[c + "USDT"] for c in T.coin]; b = T[T.coin == "BTC"].iloc[0]
    G = T[(T.e4_20 > T.e4_50) & (T.fiyat > T.e4_50) & (T.adx4 > 25) & (T.pdi4 > T.mdi4) & (T.uzama_atr <= 2.5) & (T.rsi1 < 75) & (T.coin != "BTC")]
    P = []
    for _, r in G.iterrows():
        a = r.atr4_abs; ust = min(r.fiyat, r.e4_20 + 0.25 * a); alt = max(r.e4_50, r.e4_20 - 0.5 * a)
        if alt >= ust: alt = ust - 0.5 * a
        g = (alt + ust) / 2; stop = min(r.e4_50 - 0.6 * a, r.dip2g - 0.2 * a) if r.dip2g < g else r.e4_50 - 0.6 * a; risk = g - stop
        if risk <= 0 or risk / g > 0.15: continue
        h = sorted([x for x in (r.tepe7, r.tepe30) if x > g + 0.8 * risk]); tp1 = min(h[0], g + 2 * risk) if h else g + 1.5 * risk
        uz = (r.fiyat - ust) / r.fiyat; blow = (r.rsi1 > 80 or (r.hacim4 >= 5 and r.mum4 > 0)) and (r.uzama_atr > 1.5 or r.h24 > 0.1)
        if (tp1 - g) / risk < 1 or uz > 0.03 or blow or (r.hacim4 >= 3 and r.mum4 > 0) or r.hacim_k >= 3: continue
        P.append(dict(coin=r.coin, kaynak=r.kaynak, fiyat=r.fiyat, alt=alt, ust=ust, uzaklik=100 * uz, stop=stop, tp1=tp1, risk=100 * risk / g, r1=(tp1 - g) / risk, sakin=r.hacim4 < 1, qv=r.qv / 1e6, h24=100 * r.h24, g7=100 * r.g7, d_ust=r.d_ust))
    P = pd.DataFrame(P).sort_values("risk") if P else pd.DataFrame(columns=["qv"])
    O = [f"# Geniş liste taraması — {time.strftime('%d.%m %H:%M', time.gmtime(time.time() + 10800))} TR", "", f"Liste {len(L)} · incelenen {len(T)} (Binance {(T.kaynak == 'Binance').sum()}, Gate {(T.kaynak == 'Gate').sum()}) · hacmi 2M üstü {(T.qv >= 2e6).sum()} · verisi olmayan {len(yok)}: {' '.join(yok)}",
         f"BTC {b.fiyat:,.2f} · 15m kapanış {b.fiyat15:,.2f} · 15m EMA50 {b.e15_50:,.2f} · kapı {'AÇIK' if b.fiyat15 > b.e15_50 else 'KAPALI'}", ""]
    for ad, K in [("Hacmi yeterli (≥2M $)", P[P.qv >= 2]), ("Hacmi düşük (0,5–2M $) — kural bu grupta sınanmadı", P[(P.qv >= 0.5) & (P.qv < 2)])]:
        O += [f"## {ad}", "", "| Coin | Veri | Fiyat | Alım | Uzaklık % | Stop | Hedef 1 | Risk % | R1 | Sakin | Hacim M$ | 24s % | 7g % | Günlük üstü |", "|" + "---|" * 14]
        O += [f"| {r.coin} | {r.kaynak} | {f(r.fiyat)} | {f(r.alt)} – {f(r.ust)} | {r.uzaklik:.1f} | {f(r.stop)} | {f(r.tp1)} | {r.risk:.1f} | {r.r1:.1f} | {'⭐' if r.sakin else ''} | {r.qv:.1f} | {r.h24:+.1f} | {r.g7:+.1f} | {'evet' if r.d_ust else 'hayır'} |" for r in K.itertuples()] + [""]
    O += ["<sub>Yatırım tavsiyesi değildir.</sub>"]
    open(os.path.join(A.OUT, "midas_rapor.md"), "w").write("\n".join(O)); T.to_csv(os.path.join(A.OUT, "midas_tum.csv"), index=False); print("\n".join(O))
    open("baslik.txt", "w").write("Geniş liste taraması")
if __name__ == "__main__": main()
