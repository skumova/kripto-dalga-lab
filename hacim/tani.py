import time, json, collections, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.canli_iz as C, hacim.test as HT
def ist(q):
    t = time.time()
    try: r = requests.get(f"{A.ALPHA_API}/alpha-trade/klines", params=q, timeout=20, headers={"User-Agent": "Mozilla/5.0"}); d = r.json() if r.status_code == 200 else {}; k = d.get("data"); return r.status_code, d.get("code"), len(k) if k else 0, round((time.time()*1000 - int(k[-1][0]))/6e4, 1) if k else None, r.text[:120] if not k else "", round(time.time()-t, 1)
    except Exception as e: return type(e).__name__, None, 0, None, str(e)[:80], 0
L = []; sy = A.alpha_liste(5e5, 3e5) or []; ad = {A.ALPHA_AD.get(s, s): s for s in sy}; L.append(f"{len(sy)} token")
for tur in range(3):
    with ThreadPoolExecutor(16) as ex: R = list(ex.map(lambda s: ist({"symbol": s, "interval": "1m", "limit": 20}), sy))
    L.append(f"tur {tur}: {collections.Counter((r[0], r[1], r[2] > 0) for r in R)} · son mum yaşı dk: {sorted(r[3] for r in R if r[3] is not None)}"); L.append(str(next((r for r in R if not r[2]), "")))
    for iv, n in (("1h", 300), ("4h", 300), ("12h", 300), ("1d", 300), ("1d", 200), ("4h", 1000)):
        for a in ("RIVER·α", "B·α"):
            if a in ad: L.append(f"  {a} {iv} {n}: {ist({'symbol': ad[a], 'interval': iv, 'limit': n})} · endTime ile {ist({'symbol': ad[a], 'interval': iv, 'limit': n, 'endTime': int(time.time()*1000)})}")
    time.sleep(8)
open(f"{HT.OUT}/etiket_tani.txt", "w").write("\n".join(L)); print("\n".join(L))
