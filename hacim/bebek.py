# Bebek coin araştırması (küçük değer, az adet, gerçek gelir): python -m hacim.bebek
import time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
def J(u, **p):
    r = requests.get(u, params=p, timeout=60, headers={"User-Agent": "kdl-arastirma"}); r.raise_for_status(); return r.json()
def main():
    X = {}; AD = []
    for k, u in (("pay", "dailyHoldersRevenue"), ("gelir", "dailyRevenue")):
        for p in J("https://api.llama.fi/overview/fees", excludeTotalDataChart="true", excludeTotalDataChartBreakdown="true", dataType=u)["protocols"]:
            a = (p.get("parentProtocol") or "").replace("parent#", "") or p.get("slug") or p["name"].lower(); z = X.setdefault(a, dict(ad=a, kat=p.get("category")))
            for s, q in (("30", "total30d"), ("o30", "total60dto30d"), ("1y", "total1y")): z[k + s] = z.get(k + s, 0) + (p.get(q) or 0)
    mc, sy = {}, {}
    for p in J("https://api.llama.fi/lite/protocols2?b=2").get("parentProtocols", []): i = p["id"].replace("parent#", ""); mc[i] = p.get("mcap"); sy[i] = p.get("symbol") or ""
    for p in J("https://api.llama.fi/protocols"):
        i = (p.get("parentProtocol") or "").replace("parent#", "") or p["slug"]; mc[i] = mc.get(i) or p.get("mcap"); s = p.get("symbol") or ""; sy[i] = s if s and s != "-" and not (sy.get(i) or "").isupper() else sy.get(i, "")
    D = pd.DataFrame(X.values()); D[[c for c in D if c not in ("ad", "kat")]] = D[[c for c in D if c not in ("ad", "kat")]].fillna(0); D["sem"] = D.ad.map(sy); D["mcap"] = D.ad.map(mc)
    D = D[(D.gelir1y > 3e5) & (D.gelir30 > 2e4) & D["sem"].fillna("").str.fullmatch(r"[A-Z0-9]{2,10}")]
    try: alfa = {t["symbol"]: t for t in J("https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list")["data"]}
    except Exception as e: alfa = {}; print("alfa yok", str(e)[:80])
    try: PP = pd.DataFrame([dict(id=t["id"], sem=t["symbol"], ad=t["name"], arz=t.get("total_supply"), azami=t.get("max_supply"), pmc=t["quotes"]["USD"]["market_cap"], pf=t["quotes"]["USD"]["price"], ath=t["quotes"]["USD"].get("ath_price"), atht=t["quotes"]["USD"].get("ath_date")) for t in J("https://api.coinpaprika.com/v1/tickers")])
    except Exception as e: PP = None; print("paprika yok", str(e)[:120])
    def f(r):
        s = r["sem"]; w = C.kl(s + "USDT", "1w", 1000); a = alfa.get(s); spot = w is not None and len(w) > 0
        if spot:
            d = C.kl(s + "USDT", "1d", 91); g = w.c.iloc[-1]; o = dict(yer="spot", fiyat=g, tepe=w.h.max(), tepet=f"{w.h.idxmax():%m.%Y}", hac=d.qv.iloc[-8:-1].mean() / 1e6, d30=100 * (g / d.c.iloc[-31] - 1) if len(d) > 31 else None, d90=100 * (g / d.c.iloc[0] - 1))
            if time.time() - w.index[-1].tz_localize("UTC").timestamp() > 9 * 86400: return None
        elif a: o = dict(yer="alpha", fiyat=float(a["price"]), hac=float(a.get("volume24h") or 0) / 1e6, amc=float(a.get("marketCap") or 0) / 1e6)
        else: return None
        m = r["mcap"]
        if PP is not None:
            q = PP[PP["sem"] == s]; q = q[(q.pf / o["fiyat"] - 1).abs() < .1].sort_values("pmc", ascending=False)
            if len(q): q = q.iloc[0]; o.update(arz=q.arz / 1e6 if q.arz else None, azami=(q.azami or 0) / 1e6, pmc=q.pmc / 1e6, ath=q.ath, atht=str(q.atht)[:7], pid=q.id)
        m = m if m == m and m else o.get("pmc", 0) * 1e6 or None
        return {**{k: r[k] for k in ("sem", "ad", "kat")}, "midas": s in HT.MIDAS, "g30": r["gelir30"] / 1e6, "go30": r["geliro30"] / 1e6, "g1y": r["gelir1y"] / 1e6, "p30": r["pay30"] / 1e6, "p1y": r["pay1y"] / 1e6, "mcap": m / 1e6 if m else None, "dol": m / o["fiyat"] / 1e6 if m else None, **o}
    with ThreadPoolExecutor(8) as ex: R = [x for x in ex.map(f, D.to_dict("records")) if x]
    T = pd.DataFrame(R); T = T[(T.mcap.isna()) | (T.mcap < 250)].sort_values("g1y", ascending=False); T["fg"] = T.mcap / T.g1y
    pd.set_option("display.width", 400, "display.max_rows", 300); print(len(T)); T.round(4).to_csv(f"{HT.OUT}/hacim_bebek.csv", index=False); print(T.to_string())
    M = []
    for s in T["sem"].unique():
        try:
            d = pd.DataFrame(J("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics", assets=s.lower(), metrics="CapMrktEstUSD", frequency="1d", page_size=10000)["data"]); d["v"] = d.CapMrktEstUSD.astype(float) / 1e6; i = d.v.idxmax(); M.append(dict(sem=s, tepe_deger=d.v[i], tarih=d.time[i][:10], ilk=d.time.iloc[0][:10], son=d.v.iloc[-1]))
        except Exception: pass
        time.sleep(.7)
    M = pd.DataFrame(M); M.to_csv(f"{HT.OUT}/hacim_bebek_tepe.csv", index=False); print(M.to_string())
if __name__ == "__main__": main()
