# GİL veri katmanı: data.binance.vision aylık 1h spot arşivi (delist dahil) + order-flow (taker buy, işlem sayısı)
import os, io, re, json, time, zipfile, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from lab.veri import al, s3_liste, ARSIV
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(KOK, "spec_gil.json"), encoding="utf-8"))
VERI = os.path.join(KOK, "veri", "gil"); os.makedirs(VERI, exist_ok=True)
E = SPEC["evren"]; BAS, BIT = SPEC["veri"]["bas"], os.environ.get("GIL_BIT") or SPEC["veri"]["bit"]

def uygun(sym):
    if not sym.endswith("USDT"): return False
    b = sym[:-4]
    if not b or b in E["haric_baz"] or not re.fullmatch(r"[A-Z0-9]+", b): return False
    return not any(b.endswith(x) and len(b) > len(x) + 1 for x in E["haric_sonek"])

def zip_oku(icerik):
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(d.iat[0, 0]).strip().lstrip("-").isdigit(): d = d.iloc[1:]
    d = d.iloc[:, [0, 1, 2, 3, 4, 7, 8, 10]].astype("float64"); d.columns = ["t", "o", "h", "l", "c", "qv", "n", "tbq"]
    t = d["t"].astype("int64").values; t = np.where(t > 10 ** 14, t // 1000, t)
    d["t"] = pd.to_datetime(t, unit="ms")
    return d

def sembol(sym):
    yol = f"{VERI}/{sym}.pkl"
    eski = pd.read_pickle(yol) if os.path.exists(yol) else None
    _, dos = s3_liste(f"data/spot/monthly/klines/{sym}/1h/")
    zips = sorted(k for k in dos if k.endswith(".zip") and BAS <= k[-11:-4] <= BIT)
    var = set(eski["t"].dt.strftime("%Y-%m")) if eski is not None and len(eski) else set()
    parca = []
    for k in zips:
        ay = k[-11:-4]
        if ay in var and ay != max(var): continue
        r = al(f"{ARSIV}/{k}")
        if r is not None: parca.append(zip_oku(r.content))
    if not parca: return eski
    d = pd.concat(([eski] if eski is not None else []) + parca).drop_duplicates("t", keep="last").sort_values("t")
    for c in ["o", "h", "l", "c", "qv", "n", "tbq"]: d[c] = d[c].astype("float32")
    d.to_pickle(yol + ".tmp"); os.replace(yol + ".tmp", yol)
    return d

def panel(is_p=16):
    t0 = time.time(); on, _ = s3_liste("data/spot/monthly/klines/")
    ss = sorted(p.split("/")[-2] for p in on); ss = [s for s in ss if uygun(s)]
    if os.environ.get("GIL_MAX"): ss = (["BTCUSDT", "ETHUSDT"] + [s for s in ss if s not in ("BTCUSDT", "ETHUSDT")])[: int(os.environ["GIL_MAX"])]
    print(f"[veri] {len(ss)} USDT parite taranıyor…", flush=True); hata = []
    def f(s):
        try: return s, sembol(s)
        except Exception as e: hata.append(f"{s}: {e}"); return s, None
    with ThreadPoolExecutor(is_p) as ex: R = list(ex.map(f, ss))
    P = {s[:-4]: d.set_index("t") for s, d in R if d is not None and len(d) > 24 * 30}
    print(f"[veri] {len(P)} parite yüklendi ({time.time()-t0:.0f} sn), hata {len(hata)}", flush=True)
    return P
