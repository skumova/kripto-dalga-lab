# KDL veri katmanı: data.binance.vision aylık 1d arşivi — delist olmuş USDT pariteleri DAHİL (survivorship yok)
import os, io, re, time, zipfile, json, requests, numpy as np, pandas as pd
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(KOK, "spec.json"), encoding="utf-8"))
S3 = os.environ.get("KDL_S3", "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision")
ARSIV = os.environ.get("KDL_ARSIV", "https://data.binance.vision")
VERI = os.environ.get("KDL_VERI", os.path.join(KOK, "veri")); os.makedirs(f"{VERI}/ham", exist_ok=True)
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
OT = requests.Session()

def al(url, deneme=6, params=None):
    for i in range(deneme):
        try:
            r = OT.get(url, params=params, timeout=60)
            if r.status_code == 200: return r
            if r.status_code == 404: return None
        except Exception: pass
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"indirilemedi: {url} {params}")

def s3_liste(prefix):
    """S3 'klasör' listesi: (alt önekler, dosyalar)."""
    on, dos, marker = [], [], None
    while True:
        p = {"delimiter": "/", "prefix": prefix}
        if marker: p["marker"] = marker
        x = ET.fromstring(al(S3, params=p).content)
        on += [e.find(f"{NS}Prefix").text for e in x.findall(f"{NS}CommonPrefixes")]
        dos += [e.find(f"{NS}Key").text for e in x.findall(f"{NS}Contents")]
        if (x.findtext(f"{NS}IsTruncated") or "false") != "true": break
        marker = x.findtext(f"{NS}NextMarker") or (on[-1] if on else dos[-1])
    return on, dos

def uygun(sym):
    E = SPEC["evren"]
    if not sym.endswith(E["quote"]): return False
    b = sym[: -len(E["quote"])]
    if not b or b in E["haric_baz"]: return False
    if any(b.endswith(x) and len(b) > len(x) + 1 for x in E["haric_sonek"]): return False
    return re.fullmatch(r"[A-Z0-9]+", b) is not None

def zip_oku(icerik):
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(d.iat[0, 0]).strip().lstrip("-").isdigit(): d = d.iloc[1:]   # başlık satırı varsa at
    d = d.iloc[:, [0, 1, 2, 3, 4, 5, 7]].astype("float64"); d.columns = ["t", "o", "h", "l", "c", "v", "qv"]
    t = d["t"].astype("int64"); t = np.where(t > 10 ** 14, t // 1000, t)                         # 2025+ dosyalar mikro-saniye
    d["t"] = pd.to_datetime(t, unit="ms").normalize()
    return d

def sembol_indir(sym):
    yol = f"{VERI}/ham/{sym}.pkl"; eski = pd.read_pickle(yol) if os.path.exists(yol) else None
    _, dos = s3_liste(f"data/spot/monthly/klines/{sym}/1d/")
    zips = sorted(k for k in dos if k.endswith(".zip"))
    son_ay = eski["t"].max().strftime("%Y-%m") if eski is not None and len(eski) else ""
    parca = []
    for k in zips:
        ay = k[-11:-4]                                    # ...-1d-YYYY-MM.zip
        if son_ay and ay < son_ay: continue               # artımlı: son ay yeniden, öncekiler önbellekte
        r = al(f"{ARSIV}/{k}")
        if r is not None: parca.append(zip_oku(r.content))
    if not parca: return eski
    d = pd.concat(([eski] if eski is not None else []) + parca).drop_duplicates("t", keep="last").sort_values("t")
    d.to_pickle(yol + ".tmp"); os.replace(yol + ".tmp", yol)
    return d

def panel_kur(is_parcacigi=16):
    t0 = time.time(); on, _ = s3_liste("data/spot/monthly/klines/")
    semboller = sorted(p.split("/")[-2] for p in on); semboller = [s for s in semboller if uygun(s)]
    if os.environ.get("KDL_MAX_SEMBOL"): semboller = (["BTCUSDT"] + [s for s in semboller if s != "BTCUSDT"])[: int(os.environ["KDL_MAX_SEMBOL"])]
    print(f"arşivde {len(on)} spot parite klasörü; {len(semboller)} uygun USDT paritesi (delist dahil) indiriliyor…", flush=True)
    hata = []
    def f(s):
        try: return s, sembol_indir(s)
        except Exception as e: hata.append(f"{s}: {e}"); return s, None
    with ThreadPoolExecutor(is_parcacigi) as ex: sonuc = list(ex.map(f, semboller))
    P = {s: d for s, d in sonuc if d is not None and len(d)}
    print(f"veri tamam: {len(P)} parite, {sum(len(d) for d in P.values()):,} günlük bar, {time.time() - t0:.0f} sn; hata {len(hata)}", flush=True)
    if hata: print("  örnek hatalar:", hata[:5])
    bas = pd.Timestamp(SPEC["donemler"]["isinma_baslangic"])
    G = {}
    for k in ["o", "h", "l", "c", "v", "qv"]:
        G[k] = pd.DataFrame({s: d.set_index("t")[k] for s, d in P.items()}).sort_index()
        G[k] = G[k][G[k].index >= bas]
    return G
