# GİL canlı skor (gölge mod): canlı 1h verisinden eğitimdekiyle AYNI özellik kodu → model skoru
import os, json, time, numpy as np, pandas as pd, requests, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import gil.ozellik as GO
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://data-api.binance.vision/api/v3/klines"

def kl1h(sym, n=1000):
    for _ in range(3):
        try:
            r = requests.get(API, params=dict(symbol=sym, interval="1h", limit=n), timeout=30)
            if r.status_code == 200: break
        except Exception: time.sleep(1)
    else: return None
    k = r.json()
    if not k: return None
    d = pd.DataFrame(k).iloc[:, [0, 1, 2, 3, 4, 7, 8, 10, 6]].astype(float); d.columns = ["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]
    d = d[d.ct < time.time() * 1000].drop(columns="ct")              # yalnız kapanmış mumlar
    d["t"] = pd.to_datetime(d.t, unit="ms"); return d.set_index("t").astype("float32")

def skorla(coins, surum="gilv2"):
    yol = os.path.join(KOK, "model", f"{surum}.txt")
    if not os.path.exists(yol): return None, "model dosyası yok"
    dr = os.path.join(KOK, "model", "durum.json")
    if os.path.exists(dr) and json.load(open(dr)).get("aski"): return None, "ML askıda (canlı model üst üste 2 ay evreni geçemedi)"
    meta = json.load(open(os.path.join(KOK, "model", f"{surum}_meta.json"), encoding="utf-8")); GO.ETIKET.update(meta["etiket"])
    m = lgb.Booster(model_file=yol)
    cs = list(dict.fromkeys(["BTC"] + [c for c in coins if "·" not in c]))
    with ThreadPoolExecutor(8) as ex: V = dict(zip(cs, ex.map(lambda c: kl1h(c + "USDT"), cs)))
    rows = []
    for c, d in V.items():
        if d is None or len(d) < 300: continue
        d = d.reindex(pd.date_range(d.index.min(), d.index.max(), freq="h"))
        F = GO.tek(d); r = F.iloc[-1].copy(); r["coin"] = c; rows.append(r)
    T = pd.DataFrame(rows)
    if "BTC" not in set(T.coin): return None, "BTC verisi yok"
    b = T[T.coin == "BTC"].iloc[0]
    for k in ["r24", "r72", "r168"]: T[f"rs{k[1:]}"] = T[k] - b[k]
    for k in ["r4", "r24", "r72", "r168", "d4_e50", "atrp", "rsi4", "e4"]: T[f"btc_{k}"] = b[k]
    T["genislik_e50"] = (T.d_e50 > 0).mean(); T["piyasa_r24"] = T.r24.median(); T["evren_n"] = len(T)
    for k in ["r24", "r168", "rs168", "vz24", "tbr24", "d_e20", "adx4", "lq", "rsi1", "bbw_pct"]: T[f"k_{k}"] = T[k].rank(pct=True)
    now = pd.Timestamp.now("UTC"); T["saat_tr"] = (now.hour + 3) % 24; T["gun"] = now.dayofweek
    T["skor"] = m.predict(T[meta["ozellikler"]].astype("float32"))
    uyg = (T.qv24 >= 2e6) & (T.risk_pct >= meta["min_risk_pct"]) & (T.coin != "BTC")
    T["uygun"] = uyg; T.loc[uyg, "skor_pct"] = T.loc[uyg, "skor"].rank(pct=True)
    # modelin eğitildiği işlem: giriş = şimdiki fiyat (sonraki açılış), stop 1,5×ATR4, hedef 2R, 48 saat
    T["stop"] = T.c - meta["etiket"]["stop_atr"] * T.atr4; T["tp"] = T.c + meta["etiket"]["hedef_r"] * meta["etiket"]["stop_atr"] * T.atr4
    return T.set_index("coin")[["c", "skor", "skor_pct", "uygun", "stop", "tp", "risk_pct", "r720", "r168", "d_hi720", "e4", "adx4", "qv24", "vz4", "vz24", "tbr4", "tbr24", "tbr_fark", "nz4"]], meta
