# Psikoloji katmanının geçmiş doğrulaması: Korku&Açgözlülük ve fonlama bölgeleri sonrası BTC (2018+) ve altcoin sepeti (2024+) ne yaptı?
import io, zipfile, json, numpy as np, pandas as pd, requests
from lab.veri import al, s3_liste, ARSIV

def arsiv(prefix, kolon):
    _, dos = s3_liste(prefix); P = []
    for k in sorted(x for x in dos if x.endswith(".zip")):
        r = al(f"{ARSIV}/{k}")
        if r is None: continue
        with zipfile.ZipFile(io.BytesIO(r.content)) as z: d = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(d.iat[0, 0]).strip().lstrip("-").isdigit(): d = d.iloc[1:]
        P.append(d.iloc[:, kolon].astype(float))
    return pd.concat(P)

b = arsiv("data/spot/monthly/klines/BTCUSDT/1d/", [0, 4]); b.columns = ["t", "c"]
t = b.t.astype("int64"); b.index = pd.to_datetime(np.where(t > 10 ** 14, t // 1000, t), unit="ms").normalize(); btc = b.c.sort_index()
fr = arsiv("data/futures/um/monthly/fundingRate/BTCUSDT/", [0, 2]); fr.columns = ["t", "f"]
t = fr.t.astype("int64"); fr.index = pd.to_datetime(np.where(t > 10 ** 14, t // 1000, t), unit="ms"); fon = fr.f.sort_index().resample("1D").mean() * 100
j = requests.get("https://api.alternative.me/fng/", params={"limit": 0}, timeout=30).json()["data"]
fng = pd.Series({pd.to_datetime(int(x["timestamp"]), unit="s").normalize(): int(x["value"]) for x in j}).sort_index()
alt = None
try:
    from gil.veri import panel
    P = panel(); C = pd.DataFrame({k: d.c for k, d in P.items() if k not in ("BTC", "ETH")}).resample("1D").last()
    alt = (1 + C.pct_change(fill_method=None).clip(-0.5, 1).mean(axis=1)).cumprod()
except Exception as e: print("alt sepeti yok:", e)

D = pd.DataFrame({"btc": btc, "fng": fng, "fon": fon}).dropna(subset=["btc"])
D["trend"] = D.btc > D.btc.ewm(span=20, adjust=False).mean()
for h in (3, 7, 14): D[f"r{h}"] = D.btc.shift(-h) / D.btc - 1
if alt is not None:
    D["alt"] = alt.reindex(D.index)
    for h in (3, 7): D[f"a{h}"] = D.alt.shift(-h) / D.alt - 1
D["fng_b"] = pd.cut(D.fng, [-1, 20, 35, 64, 79, 101], labels=["≤20 aşırı korku", "21–35 korku", "36–64 nötr", "65–79 açgözlülük", "≥80 aşırı açgözlülük"])
D["fon_b"] = pd.cut(D.fon, [-9, 0, 0.01, 0.03, 9], labels=["negatif", "0–0,01%", "0,01–0,03%", ">0,03%"])
p = lambda v: "—" if pd.isna(v) else f"%{100*v:+.1f}"

def tablo(grup, baslik, kosul=None):
    X = D if kosul is None else D[kosul]; cols = [c for c in ["r3", "r7", "r14", "a3", "a7"] if c in X]
    L = [f"### {baslik}", "", "| Bölge | Gün | BTC 3g | BTC 7g | BTC 14g | 7g'de artıda % | Alt sepeti 3g | Alt sepeti 7g |", "|---|---|---|---|---|---|---|---|"]
    for k, g in X.groupby(grup, observed=True):
        if len(g) < 15: continue
        L.append(f"| {k} | {len(g)} | {p(g.r3.mean())} | {p(g.r7.mean())} | {p(g.r14.mean())} | %{100*(g.r7 > 0).mean():.0f} | {p(g.a3.mean()) if 'a3' in g else '—'} | {p(g.a7.mean()) if 'a7' in g else '—'} |")
    L.append(f"| *tüm günler* | {len(X)} | {p(X.r3.mean())} | {p(X.r7.mean())} | {p(X.r14.mean())} | %{100*(X.r7 > 0).mean():.0f} | {p(X.a3.mean()) if 'a3' in X else '—'} | {p(X.a7.mean()) if 'a7' in X else '—'} |")
    return L + [""]

L = ["# 🧠 Psikoloji katmanı — geçmiş doğrulama", "", f"BTC günlük {D.index.min():%Y-%m} → {D.index.max():%Y-%m} · Korku&Açgözlülük {fng.index.min():%Y-%m}+ · BTC fonlaması (Binance) {fon.dropna().index.min():%Y-%m}+ · alt sepeti (BTC/ETH hariç eşit ağırlık, delist dahil) 2024+", "",
     "Soru: kalabalık korkarken almak / coşkudayken satmak geçmişte işe yaradı mı? Tablo, o bölgedeki günlerden sonraki ortalama getiriyi gösterir. Örtüşen pencereler var; farkları kesin kanıt değil, yön göstergesi olarak oku.", ""]
L += tablo("fng_b", "Korku & Açgözlülük bölgesine göre")
L += tablo("fng_b", "Korku & Açgözlülük — sadece BTC günlük trendi YUKARI iken", D.trend)
L += tablo("fng_b", "Korku & Açgözlülük — sadece BTC günlük trendi AŞAĞI iken", ~D.trend)
L += tablo("fon_b", "BTC fonlama oranına göre (günlük ortalama, 8 saatlik oran)")
open("sonuc/psikoloji_test_rapor.md", "w").write("\n".join(L)); print("\n".join(L))
