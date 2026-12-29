# Geliri token'a bağlı projeler (betimsel, DefiLlama + Binance): python -m hacim.deger
import time, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
J = lambda u: requests.get(u, timeout=60, headers={"User-Agent": "kdl-arastirma"}).json()
def main():
    t0 = time.time(); X = {}; L = ["# Geliri token sahibine giden projeler", "", f"{pd.Timestamp.now('UTC'):%d.%m.%Y %H:%M} UTC · kaynak DefiLlama ve Binance", ""]
    for k, u in (("pay", "dailyHoldersRevenue"), ("gelir", "dailyRevenue"), ("ucret", "dailyFees")):
        r = J(f"https://api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType={u}")
        for p in r["protocols"]:
            a = (p.get("parentProtocol") or "").replace("parent#", "") or p.get("slug") or p["name"].lower(); z = X.setdefault(a, dict(ad=a, kat=p.get("category")))
            for s, q in (("30", "total30d"), ("o30", "total60dto30d"), ("1y", "total1y")): z[k + s] = z.get(k + s, 0) + (p.get(q) or 0)
    P = J("https://api.llama.fi/lite/protocols2?b=2"); mc = {}; sy = {}
    for p in P.get("parentProtocols", []): i = p["id"].replace("parent#", ""); mc[i] = p.get("mcap"); sy[i] = (p.get("symbol") or p.get("gecko_id") or "")
    for p in J("https://api.llama.fi/protocols"):
        i = (p.get("parentProtocol") or "").replace("parent#", "") or p["slug"]; mc[i] = mc.get(i) or p.get("mcap"); s = p.get("symbol") or ""; sy[i] = s if s and s != "-" and not sy.get(i, "").isupper() else sy.get(i, "")
    D = pd.DataFrame(X.values()).fillna(0); D["mcap"] = D.ad.map(mc); D["sem"] = D.ad.map(sy); D = D[D.pay30 > 1e5].sort_values("pay30", ascending=False).head(70)
    L += ["| Proje | Sembol | Tür | Ücret 30g | Gelir 30g | Token'a giden 30g | önceki 30g | 1 yıl | Piyasa değeri | Yıllık pay / değer |", "|---|---|---|---|---|---|---|---|---|---|"]; m = lambda v: f"{v/1e6:,.1f}M" if v and v == v else "—"
    for r in D.itertuples(): L.append(f"| {r.ad} | {r.sem} | {r.kat} | {m(r.ucret30)} | {m(r.gelir30)} | {m(r.pay30)} | {m(r.payo30)} | {m(r.pay1y)} | {m(r.mcap)} | {'%'+format(100*r.pay30*12.17/r.mcap,'.0f') if r.mcap and r.mcap == r.mcap else '—'} |")
    ADAY = "HYPE AAVE UNI PUMP JUP SKY RAY PENDLE CAKE AERO LDO ETHFI GMX DYDX ENA TRX BNB LINK SYRUP CRV CVX JTO MORPHO COMP SNX ASTER LIT EUL FLUID ORCA GNS SUSHI 1INCH RUNE INJ MET VIRTUAL TIA ONDO ZRX BARD ETH SOL".split(); L += ["", "## Binance fiyatları", "", "| Coin | Midas | Fiyat | 24s hacim $ | 30g | 90g | En yüksek hafta (fiyat, ay) | Son 1 yıl tepe |", "|---|---|---|---|---|---|---|---|"]
    def f(c):
        w, d = C.kl(c + "USDT", "1w", 1000), C.kl(c + "USDT", "1d", 366)
        if w is None or d is None or len(d) < 5: return f"| {c} | {'✅' if c in HT.MIDAS else '—'} | Binance spot yok | | | | | |"
        g = d.c.iloc[-1]; q = lambda n: f"%{100*(g/d.c.iloc[-n-1]-1):+.0f}" if len(d) > n else "—"; return f"| {c} | {'✅' if c in HT.MIDAS else '—'} | {g:.5g} | {d.qv.iloc[-8:-1].mean():,.0f} | {q(30)} | {q(90)} | {w.h.max():.5g}, {w.h.idxmax():%m.%Y} | {d.h.max():.5g}, {d.h.idxmax():%d.%m.%y} |"
    with ThreadPoolExecutor(8) as ex: L += list(ex.map(f, ADAY))
    L += ["", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_deger_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
