# BIST anlık fiyat (TradingView tarayıcı): python -m hacim.bistfiyat — tetik/bistfiyat.txt ilk satır: kodlar
import json, urllib.request, pandas as pd, hacim.test as HT
K = open(f"{HT.KOK}/tetik/bistfiyat.txt").read().split("\n")[0].split(); C = ["name", "description", "close", "change", "market_cap_basic", "price_earnings_ttm", "float_shares_percent_current", "average_volume_30d_calc", "High.All", "price_52_week_high", "price_52_week_low", "SMA50", "SMA200", "RSI", "Perf.1M", "Perf.Y", "earnings_release_next_date"]
g = {"markets": ["turkey"], "symbols": {"tickers": ["BIST:" + k for k in K], "query": {"types": []}}, "columns": C}
r = json.loads(urllib.request.urlopen(urllib.request.Request("https://scanner.tradingview.com/turkey/scan", data=json.dumps(g).encode(), headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}), timeout=30).read())
d = pd.DataFrame([x["d"] for x in r["data"]], columns=C); print(d.to_string()); open(f"{HT.OUT}/hacim_bistfiyat.txt", "w").write(f"{pd.Timestamp.now('UTC') + pd.Timedelta(hours=3):%d.%m %H:%M} TR\n" + d.to_csv(index=False))
