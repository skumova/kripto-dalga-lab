# KDL-v2: Binance USDT-M vadeli fonlama oranı arşivi (delist dahil) → günlük fonlama paneli (spot sembol adlarıyla)
import os, io, re, zipfile, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from lab.veri import s3_liste, al, ARSIV, VERI, uygun

def spot_adi(fsym):
    m = re.fullmatch(r"(1000000|1000|1M)?([A-Z0-9]+USDT)", fsym)
    return m.group(2) if m else None

def zip_fonlama(icerik):
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(d.iat[0, 0]).strip().lstrip("-").isdigit(): d = d.iloc[1:]
    t = d.iloc[:, 0].astype("int64").values; t = np.where(t > 10 ** 14, t // 1000, t)
    return pd.DataFrame({"t": pd.to_datetime(t, unit="ms"), "f": d.iloc[:, -1].astype(float).values})

def sembol_fonlama(fsym):
    yol = f"{VERI}/fonlama/{fsym}.pkl"; os.makedirs(os.path.dirname(yol), exist_ok=True)
    eski = pd.read_pickle(yol) if os.path.exists(yol) else None
    _, dos = s3_liste(f"data/futures/um/monthly/fundingRate/{fsym}/")
    zips = sorted(k for k in dos if k.endswith(".zip")); son_ay = eski["t"].max().strftime("%Y-%m") if eski is not None and len(eski) else ""
    parca = []
    for k in zips:
        ay = k[-11:-4]
        if son_ay and ay < son_ay: continue
        r = al(f"{ARSIV}/{k}")
        if r is not None: parca.append(zip_fonlama(r.content))
    if not parca: return eski
    d = pd.concat(([eski] if eski is not None else []) + parca).drop_duplicates("t", keep="last").sort_values("t")
    d.to_pickle(yol + ".tmp"); os.replace(yol + ".tmp", yol); return d

def fonlama_paneli(spot_kolonlar, is_parcacigi=16):
    t0 = time.time(); on, _ = s3_liste("data/futures/um/monthly/fundingRate/")
    fs = [p.split("/")[-2] for p in on]; es = {}
    for f in fs:
        s = spot_adi(f)
        if s and s in spot_kolonlar and uygun(s):
            if s not in es or len(f) < len(es[s]): es[s] = f            # aynı spot için öneksiz sözleşme öncelikli
    print(f"fonlama arşivi: {len(fs)} vadeli sembol; spot evreniyle eşleşen {len(es)}", flush=True)
    hata = []
    def g(item):
        s, f = item
        try: return s, sembol_fonlama(f)
        except Exception as e: hata.append(f"{f}: {e}"); return s, None
    with ThreadPoolExecutor(is_parcacigi) as ex: R = list(ex.map(g, es.items()))
    gun = {s: d.assign(g=d["t"].dt.normalize()).groupby("g")["f"].sum() for s, d in R if d is not None and len(d)}
    print(f"fonlama tamam: {len(gun)} coin, {time.time() - t0:.0f} sn, hata {len(hata)}", flush=True)
    return pd.DataFrame(gun)
