# MILAD-v1: canlı fırtına izi + ileri doğrulama. python -m hacim.milad
import os, time, zlib, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.ipucu as IP
GUN = f"{HT.OUT}/milad_gunluk.csv"; BAS = pd.Timestamp("2024-01-01"); M = .004
def saatlik(s, n=3):
    R = []; son = None
    for _ in range(n):
        q = {"symbol": s, "interval": "1h", "limit": 1000}
        if son: q["endTime"] = son
        k = A.get("klines", q)
        if not k: break
        R = k + R; son = int(k[0][0]) - 1
        if len(k) < 1000: break
    if not R: return None
    d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7], x[8], x[10])), int(x[6])] for x in R], columns=["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]); d = d[d.ct <= time.time() * 1000]; d.index = pd.to_datetime(d.t, unit="ms"); ilk = A.get("klines", {"symbol": s, "interval": "1d", "startTime": 0, "limit": 1}); return s[:-4], d.drop(columns=["t", "ct"]).astype(float), pd.to_datetime(int(ilk[0][0]), unit="ms") if ilk else d.index[0]
def canli():
    import lightgbm as lgb
    ac = [x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(6) as ex: Z = [r for r in ex.map(saatlik, ac) if r and len(r[1])]
    Z = [r for r in Z if not (r[0].endswith("B") and 4 <= len(r[0]) <= 7 and r[0] not in {"BNB", "ARB", "ORB", "COMB"} and r[1].c.iloc[-1] > 5)]; son = max(r[1].index[-1] for r in Z)
    while son.hour % 4 != 3: son -= pd.Timedelta(hours=1)
    P, ilk, G = {}, {}, {}
    for k, d, i in Z:
        G[k] = d; d = d[~d.index.duplicated()].asfreq("h"); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
        d = d[d.index <= son]
        if not len(d) or d.index[-1] != son: continue
        ek = pd.DataFrame({**{s: d.c.iloc[-1] for s in "ohlc"}, "qv": 0., "n": 0., "tbq": 0.}, index=pd.date_range(son + pd.Timedelta(hours=1), periods=10, freq="h")); P[k] = pd.concat([d, ek]).asfreq("h"); ilk[k] = i
    T = IP.tablo(P); T = T[T.t == son + pd.Timedelta(hours=1)].copy(); T["yas"] = [(son - max(ilk[c], BAS)).total_seconds() / 3600 for c in T.coin]; T["yas"] = T.yas.astype("float32"); T["puan"] = lgb.Booster(model_file=f"{HT.OUT}/hacim_ipucu_model.txt").predict(T[list(IP.AD)]); T["fiyat"] = [P[c].c.asof(son) for c in T.coin]; return T.sort_values("puan", ascending=False).reset_index(drop=True), G
def karne(E, G):
    simdi = pd.Timestamp.now("UTC").tz_localize(None).floor("h")
    for i, r in E[E.net6.isna() | E.enyuksek24.isna()].iterrows():
        t = pd.Timestamp(r.t); d = G.get(r.coin)
        if d is None: continue
        d = d[(d.index >= t) & (d.index < t + pd.Timedelta(hours=24))]
        if not len(d): continue
        g = d.o.iloc[0]
        if pd.isna(r.net6) and simdi >= t + pd.Timedelta(hours=6):
            x = d.iloc[:6]; E.loc[i, "enyuksek6"], E.loc[i, "endusuk6"] = x.h.max() / g - 1, x.l.min() / g - 1; net = x.c.iloc[-1] / g - 1
            for q in x.itertuples():
                if q.l <= .94 * g: net = min(.94, q.o / g) - 1; break
                if q.h >= 1.12 * g: net = .12; break
            E.loc[i, "net6"] = net - 2 * M
        if simdi >= t + pd.Timedelta(hours=24): E.loc[i, "enyuksek24"], E.loc[i, "son24"] = d.h.max() / g - 1, d.c.iloc[-1] / g - 1
    return E
def main():
    T, G = canli(); t = T.t.iloc[0]; K = ["t", "grup", "sira", "coin", "midas", "fiyat", "puan", "r24", "enyuksek6", "endusuk6", "net6", "enyuksek24", "son24"]; T["midas"] = T.coin.isin(HT.MIDAS); T["t"] = str(t)
    a = T.head(6).assign(grup="iz", sira=range(1, 7)); b = T.iloc[6:].sample(min(6, len(T) - 6), random_state=zlib.crc32(str(t).encode())).assign(grup="kontrol", sira=0); E = pd.read_csv(GUN) if os.path.exists(GUN) else pd.DataFrame(columns=K)
    if str(t) not in set(E.t.astype(str)): E = pd.concat([E, pd.concat([a, b]).reindex(columns=K)], ignore_index=True) if len(E) else pd.concat([a, b]).reindex(columns=K).reset_index(drop=True)
    for c in K[8:]: E[c] = pd.to_numeric(E[c], errors="coerce").astype(float)
    E = karne(E, G); E.to_csv(GUN, index=False, float_format="%.6g"); f = lambda x: f"{x:.5g}"; tr = t + pd.Timedelta(hours=3)
    L = [f"# 🌩️ Milat takibi — {tr:%d.%m.%Y %H:%M} (TR)", "", f"{len(T)} coinde arandı; ortanca puan %{100*T.puan.median():.2f}. Puan = önümüzdeki 6 saatte +%12 görme olasılığı. **Alım listesi değildir; aynı coinler sert de düşer.**", "", "| Sıra | Coin | Midas | Fiyat | Puan | Son 24s | 7g dipten | Son 3s hacim | 90 günde patlama | Son patlama |", "|" + "---|" * 10]
    L += [f"| {i+1} | {r.coin} | {'✅' if r.midas else '—'} | {f(r.fiyat)} | %{100*r.puan:.0f} | %{100*r.r24:+.1f} | %{100*r.dp:+.0f} | ×{r.v3:.1f} | {int(np.nan_to_num(r.pat))} | {r.son/24:.1f} gün |" for i, r in T.head(12).iterrows()]
    if "THE" in set(T.coin): r = T[T.coin == "THE"].iloc[0]; L += ["", f"THE: sıra {T.index[T.coin=='THE'][0]+1}/{len(T)}, puan %{100*r.puan:.1f}"]
    B = E.dropna(subset=["net6"]); L += ["", f"## Doğrulama karnesi (başlangıç 27.12.2026, karar 10.01.2027)", "", f"{E.t.nunique()} karar anı, {B.t.nunique()} tanesi sonuçlandı.", ""]
    if len(B): L += ["| Grup | Adet | 6s'te +%12 | 6s'te −%6 | İşlem yapılsa | 24s ort. |", "|---|---|---|---|---|---|"] + [f"| {ad} | {len(x)} | %{100*(x.enyuksek6>=.12).mean():.0f} | %{100*(x.endusuk6<=-.06).mean():.0f} | %{100*x.net6.mean():+.2f} | {'%'+format(100*x.son24.mean(),'+.2f') if x.son24.notna().any() else '—'} |" for ad, x in (("İz, ilk 3", B[(B.grup == "iz") & (B.sira <= 3)]), ("İz, ilk 6", B[B.grup == "iz"]), ("Rastgele", B[B.grup == "kontrol"])) if len(x)]
    print("\n".join(L)); open(f"{HT.OUT}/milad_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
