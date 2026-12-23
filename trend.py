# KTS — Kripto Trend Sistemi: python trend.py gelistirme | sakli_sinav | canli
# Coin seçmez. BTC ve ETH'de trend (4 vadeli oylama) + oynaklık hedefleme + VIX global risk filtresi ile
# "ne kadar piyasada kalınacağına" karar verir; kalan USDT'de bekler. Kaldıraç yok, short yok.
import os, sys, io, json, time, hashlib, requests, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

KOK = os.path.dirname(os.path.abspath(__file__)); SONUC = os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")); os.makedirs(SONUC, exist_ok=True)
SP_YOL = os.path.join(KOK, os.environ.get("KTS_SPEC", "spec_trend_v2.json")); SP = json.load(open(SP_YOL, encoding="utf-8"))
ON = "trend" if SP["surum"] == "KTS-v1" else "trend" + SP["surum"].split("-v")[-1]      # dosya öneki: trend (v1), trend2 (v2)
SP_HASH = hashlib.sha256(open(SP_YOL, "rb").read()).hexdigest()[:12]
VAR = list(SP["varyantlar"]); VARL = SP["varliklar"]; MAL = 0.0015; BANT = 0.05

# ---------------------------------------------------------------- veri
def fiyatlar(bit=None, canli=False):
    if os.environ.get("KDL_SAHTE"):
        rng = np.random.default_rng(3); idx = pd.date_range("2017-09-01", "2026-12-13", freq="D"); P = {}
        for i, s in enumerate(VARL):
            r = rng.normal(0.0008, 0.04, len(idx)); c = 4000 * np.exp(np.cumsum(r)); o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.002, len(idx)))
            P[s] = pd.DataFrame({"o": o, "c": c}, index=idx)
    else:
        from lab.veri import sembol_indir
        P = {}
        for s in VARL:
            d = sembol_indir(s).set_index("t")[["o", "c"]]
            if canli:                                                     # arşivde olmayan son günler: canlı API (yalnız kapanmış günler)
                k = requests.get("https://data-api.binance.vision/api/v3/klines", params={"symbol": s, "interval": "1d", "limit": 60}, timeout=30).json()
                n = pd.DataFrame(k).iloc[:, [0, 1, 4]].astype(float); n.columns = ["t", "o", "c"]
                n = n[n["t"] + 86_400_000 <= time.time() * 1000]; n["t"] = pd.to_datetime(n["t"].astype("int64"), unit="ms")
                d = pd.concat([d, n.set_index("t")]); d = d[~d.index.duplicated(keep="last")].sort_index()
            P[s] = d
    if bit is not None: P = {s: d[d.index <= pd.Timestamp(bit)] for s, d in P.items()}
    return P

def vix(idx, bit=None):
    if os.environ.get("KDL_SAHTE"):
        v = pd.Series(18 + 8 * np.abs(np.sin(np.arange(len(idx)) / 90)) + np.random.default_rng(9).normal(0, 3, len(idx)), idx)
    else:
        r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": "VIXCLS"}, timeout=60); r.raise_for_status()
        d = pd.read_csv(io.StringIO(r.text)); d.columns = ["t", "v"]; d["t"] = pd.to_datetime(d["t"]); d["v"] = pd.to_numeric(d["v"], errors="coerce")
        v = d.dropna().set_index("t")["v"]
    if bit is not None: v = v[v.index <= pd.Timestamp(bit)]
    return v.reindex(v.index.union(idx)).ffill().reindex(idx).shift(1)   # karar günü d için d−1 tarihli VIX (ABD kapanışı)

# ---------------------------------------------------------------- kurallar
def hedef(c, varyant, vx):
    oy = sum((c > c.rolling(n, min_periods=n).mean()).astype(float).where(c.rolling(n, min_periods=n).mean().notna(), np.nan)
             for n in SP["trend"]["pencereler"]) / len(SP["trend"]["pencereler"])
    w = oy.fillna(0.0)
    if varyant in ("T2_TREND_VOL", "T3_TREND_VOL_VIX"):
        V = SP["varyantlar"].get("T2_TREND_VOL", SP["varyantlar"].get(varyant)); vol = np.log(c).diff().rolling(V["vol_pencere"]).std() * np.sqrt(365)
        w = w * np.minimum(1.0, V["hedef_yillik_vol"] / vol).fillna(0.0)
    if varyant == "T3_TREND_VOL_VIX":
        X = SP["varyantlar"]["T3_TREND_VOL_VIX"]; m = pd.Series(1.0, index=c.index)
        m[vx > X["vix_yarim"]] = 0.5; m[vx > X["vix_sifir"]] = 0.0; m[vx.isna()] = 1.0
        w = w * m
    return w.clip(0, 1)

def bantla(T):
    a = np.zeros(len(T)); prev = 0.0
    for i, x in enumerate(T.values):
        if abs(x - prev) >= BANT or (x == 0 and prev != 0): prev = x
        a[i] = prev
    return pd.Series(a, T.index)

def simule(P, varyant, vx_fn):
    R = None; W = {}
    for s, pay in VARL.items():
        d = P[s]; c, o = d["c"], d["o"]; vx = vx_fn(d.index)
        a = bantla(hedef(c, varyant, vx)).shift(1).fillna(0.0)          # a_t: t açılışından itibaren tutulan ağırlık (t−1 kapanışı kararı)
        ap = a.shift(1).fillna(0.0)
        r = ap * (o / c.shift(1) - 1) + a * (c / o - 1) - (a - ap).abs() * MAL
        R = pay * r.fillna(0.0) if R is None else R.add(pay * r.fillna(0.0), fill_value=0.0); W[s] = a
    return R, pd.DataFrame(W)

def al_tut(P):
    R = None
    for s, pay in VARL.items():
        r = P[s]["c"].pct_change().fillna(0.0); R = pay * r if R is None else R.add(pay * r, fill_value=0.0)
    return R

def metrik(r, W=None):
    r = r.dropna(); eq = (1 + r).cumprod(); yil = len(r) / 365
    cagr = float(eq.iloc[-1] ** (1 / yil) - 1) if yil > 0 else np.nan; dd = float((eq / eq.cummax() - 1).min())
    sh = float(r.mean() / r.std() * np.sqrt(365)) if r.std() > 0 else np.nan
    yillik = (1 + r).groupby(r.index.year).prod() - 1; ay = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    if W is not None:
        wm = W.sum(axis=1).reindex(r.index).groupby(r.index.to_period("M")).mean(); aktif = ay[wm.reindex(ay.index).fillna(0) > 0]
    else: aktif = ay
    return dict(cagr=cagr, dd=dd, sharpe=sh, en_kotu_yil=float(yillik.min()), yillik={str(k): float(v) for k, v in yillik.items()},
                poz_ay=float((aktif > 0).mean()) if len(aktif) else np.nan, aktif_ay=int(len(aktif)),
                piyasada=float(W.mul(pd.Series(VARL)).sum(axis=1).reindex(r.index).mean()) if W is not None else 1.0, son=float(eq.iloc[-1]),
                calmar=float(cagr / abs(dd)) if dd < 0 else np.nan)

def donem(r, bas, bit): return r[(r.index >= pd.Timestamp(bas)) & (r.index <= pd.Timestamp(bit))]

def tablo(M):
    L = ["| | Yıllık bileşik | Maks. düşüş | Calmar | Sharpe | En kötü yıl | Pozitif ay | Ort. piyasada | Toplam |", "|---|---|---|---|---|---|---|---|---|"]
    for k, m in M.items():
        L.append(f"| {k} | %{100 * m['cagr']:+.1f} | %{100 * m['dd']:.1f} | {m['calmar']:.2f} | {m['sharpe']:.2f} | %{100 * m['en_kotu_yil']:+.1f} | %{100 * m['poz_ay']:.0f} ({m['aktif_ay']} ay) | %{100 * m['piyasada']:.0f} | {m['son']:.2f}× |")
    yl = sorted({y for m in M.values() for y in m["yillik"]})
    L += ["", "| Yıl | " + " | ".join(M) + " |", "|---|" + "---|" * len(M)] + [f"| {y} | " + " | ".join(f"%{100 * M[k]['yillik'].get(y, np.nan):+.0f}" for k in M) + " |" for y in yl]
    return L

# ---------------------------------------------------------------- fazlar
def degerlendir(bas, bit, kapi):
    P = fiyatlar(bit=bit); vx_fn = lambda idx: vix(idx, bit=bit)
    bh = donem(al_tut(P), bas, bit); M = {"AL-TUT 50/50": metrik(bh)}; K = {}
    for v in VAR:
        r, W = simule(P, v, vx_fn); r = donem(r, bas, bit); W = W.loc[r.index]; m = metrik(r, W); M[v] = m
        k = {"Yıllık bileşik > 0": m["cagr"] > 0, f"Maks. düşüş > %{100 * kapi['maks_dd_min']:.0f}": m["dd"] > kapi["maks_dd_min"],
             f"En kötü takvim yılı > %{100 * kapi['en_kotu_takvim_yili_min']:.0f}": m["en_kotu_yil"] > kapi["en_kotu_takvim_yili_min"]}
        if "calmar_al_tuttan_buyuk" in kapi:
            k[f"Calmar (getiri/maks. düşüş) {m['calmar']:.2f} > al-tut {M['AL-TUT 50/50']['calmar']:.2f}"] = m["calmar"] > M["AL-TUT 50/50"]["calmar"]
            y1 = metrik(donem(r, "2018-01-01", "2020-12-31"), W); y2 = metrik(donem(r, "2021-01-01", "2023-12-31"), W)
            k[f"İki yarı pozitif (2018-20 %{100 * y1['cagr']:+.0f}/yıl, 2021-23 %{100 * y2['cagr']:+.0f}/yıl)"] = y1["cagr"] > 0 and y2["cagr"] > 0
            if "pozitif_ay_orani_min" in kapi: k[f"Pozitif ay oranı ≥ %{100 * kapi['pozitif_ay_orani_min']:.0f}"] = m["poz_ay"] >= kapi["pozitif_ay_orani_min"]
        K[v] = k
    return M, K

def gelistirme():
    bas, bit = SP["donemler"]["gelistirme"]; M, K = degerlendir(bas, bit, SP["kapilar_gelistirme"])
    gecen = [v for v in VAR if all(K[v].values())]
    L = [f"# {SP['surum']} geliştirme ({bas} → {bit}) — {'✅ ' + ', '.join(gecen) + ' saklı sınava' if gecen else '❌ hiçbir varyant geçmedi'}", "",
         f"Spec `{SP_HASH}` · BTC+ETH 50/50 kollar · giriş ertesi gün açılışı · maliyet taraf başı %0,15 · saklı dönem (2024+) yüklenmedi", "", *tablo(M), ""]
    for v in VAR: L += [f"### {v} — {SP['varyantlar'][v]['aciklama']}: {'✅' if all(K[v].values()) else '❌'}", *[f"- {'✅' if x else '❌'} {k}" for k, x in K[v].items()], ""]
    md = "\n".join(L); open(f"{SONUC}/{ON}_gelistirme_rapor.md", "w").write(md)
    json.dump({"spec_hash": SP_HASH, "gecen": gecen, "metrik": M}, open(f"{SONUC}/{ON}_gelistirme.json", "w"), ensure_ascii=False, indent=2, default=float)
    open("baslik.txt", "w").write(f"{SP['surum']} geliştirme — {'GEÇEN: ' + ', '.join(gecen) if gecen else 'hiçbiri geçmedi'}"); print(md)

def sakli_sinav():
    yol = f"{SONUC}/{ON}_sakli_sinav.json"
    if os.path.exists(yol): sys.exit("⛔ KTS saklı sınavı daha önce açıldı — ikinci kez açılmaz.")
    g = json.load(open(f"{SONUC}/{ON}_gelistirme.json", encoding="utf-8"))
    if g["spec_hash"] != SP_HASH: sys.exit("⛔ spec değişmiş — saklı sınav açılmaz.")
    if not g["gecen"]:
        json.dump({"acildi": False}, open(yol, "w")); open("baslik.txt", "w").write("KTS saklı sınav — açılmadı (aday yok)"); return
    bas, bit = SP["donemler"]["sakli_sinav"]; M, K = degerlendir(bas, bit, SP["kapilar_sakli_sinav"])
    M = {k: v for k, v in M.items() if k == "AL-TUT 50/50" or k in g["gecen"]}
    gecen = [v for v in g["gecen"] if all(K[v].values())]; canli = gecen[0] if gecen else None
    L = [f"# {SP['surum']} SAKLI SINAV ({bas} → {bit}) — {'✅ KANITLANDI: ' + ', '.join(gecen) + f' · canlıya: {canli}' if gecen else '❌ tutmadı'}", "", f"Spec `{SP_HASH}` · tek seferlik", "", *tablo(M), ""]
    for v in g["gecen"]: L += [f"### {v}: {'✅' if all(K[v].values()) else '❌'}", *[f"- {'✅' if x else '❌'} {k}" for k, x in K[v].items()], ""]
    md = "\n".join(L); open(f"{SONUC}/{ON}_sakli_sinav_rapor.md", "w").write(md)
    json.dump({"spec_hash": SP_HASH, "acildi": True, "gecen": gecen, "canli": canli, "metrik": M}, open(yol, "w"), ensure_ascii=False, indent=2, default=float)
    open("baslik.txt", "w").write(f"{SP['surum']} SAKLI SINAV — {'KANITLANDI: ' + ', '.join(gecen) if gecen else 'tutmadı'}"); print(md)

def kod_parmak():
    """Kararı belirleyen kodun parmak izi (hedef + bantla + simule + maliyet/bant sabitleri)."""
    import inspect
    src = "".join(inspect.getsource(f) for f in (hedef, bantla, simule)) + f"|{MAL}|{BANT}"
    return hashlib.sha256(src.encode()).hexdigest()[:12]

KILIT = os.path.join(KOK, "kilit", f"{ON}_kilit.json")   # stabil sürüm kilidi: spec + kod parmak izi

def kilit_kontrol():
    """(tamam, mesaj). Kilit yoksa tamam; varsa spec hash'i ve kod parmak izi birebir tutmalı."""
    if not os.path.exists(KILIT): return True, ""
    k = json.load(open(KILIT, encoding="utf-8")); sorun = []
    if k.get("spec_hash") != SP_HASH: sorun.append(f"spec {SP_HASH} ≠ kilit {k.get('spec_hash')}")
    if k.get("kod_parmak") != kod_parmak(): sorun.append(f"kod {kod_parmak()} ≠ kilit {k.get('kod_parmak')}")
    return (not sorun), "; ".join(sorun)

def canli_karne(P, D):
    """Canlı defterden gerçekleşen getiri. Defterdeki ağırlıklar kasanın payıdır (BTC+ETH+USDT=1).
    d kapanışı kararı d+1 günü boyunca tutulur (kapanıştan kapanışa yaklaşık), ağırlık değişimine maliyet düşülür."""
    D = D[D["mod"] == "AKTİF"].copy()
    if len(D) < 2: return None
    D["tarih"] = pd.to_datetime(D["tarih"]); D = D.set_index("tarih").sort_index()
    c0 = P["BTCUSDT"]["c"]; idx = c0.index[c0.index > D.index[0]]
    if not len(idx): return None
    port = pd.Series(0.0, idx); kiyas = pd.Series(0.0, idx)
    for s_, pay in VARL.items():
        c = P[s_]["c"]; r = c.pct_change().reindex(idx).fillna(0.0)
        w = D[s_[:-4]].astype(float).reindex(c.index.union(D.index)).ffill().reindex(c.index).shift(1).reindex(idx).fillna(0.0)
        dw = w.diff().abs(); dw.iloc[0] = abs(w.iloc[0] - float(D[s_[:-4]].iloc[0]))
        port += w * r - dw * MAL; kiyas += pay * r
    return {"bas": D.index[0], "getiri": float((1 + port).prod() - 1), "al_tut": float((1 + kiyas).prod() - 1)}

def canli():
    yol = f"{SONUC}/{ON}_sakli_sinav.json"; s = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else {}
    v = s.get("canli") if s.get("spec_hash") == SP_HASH else None
    kilit_ok, kilit_msg = kilit_kontrol()
    if not kilit_ok: v = None
    mod = "AKTİF" if v else "KAĞIT"; v = v or "T3_TREND_VOL_VIX"
    P = fiyatlar(canli=True); son = min(d.index[-1] for d in P.values())
    vx_son = vix(P["BTCUSDT"].index).iloc[-1:]
    L = [f"## 📈 {SP['surum']} — {(son + pd.Timedelta(days=1)):%d.%m.%Y} günlük hedef ({mod}{'' if mod == 'AKTİF' else (': kilit ihlali, gerçek işlem için değil' if not kilit_ok else ': saklı sınav geçilmedi, gerçek işlem için değil')})", "",
         f"Varyant **{v}** · karar {son:%d.%m.%Y} kapanışı · VIX (önceki ABD kapanışı) **{float(vx_son.iloc[0]):.1f}**", "",
         "| Varlık | Fiyat | Trend oyu | Bugünkü hedef | Dünkü hedef | Yapılacak |", "|---|---|---|---|---|---|"]
    kayit = {"tarih": str(son.date()), "mod": mod, "varyant": v}; top = 0.0
    for s_, pay in VARL.items():
        d = P[s_]; c = d["c"]; vx = vix(d.index); w = hedef(c, v, vx); b = bantla(w)
        oy = sum(float(c.iloc[-1] > c.rolling(n).mean().iloc[-1]) for n in SP["trend"]["pencereler"])
        h, h0 = pay * b.iloc[-1], pay * b.iloc[-2]; top += h
        is_ = "değişiklik yok" if abs(h - h0) < 1e-9 else (f"⬆️ %{100 * h0:.0f} → %{100 * h:.0f} (al)" if h > h0 else f"⬇️ %{100 * h0:.0f} → %{100 * h:.0f} (sat)")
        L.append(f"| {s_[:-4]} | {c.iloc[-1]:,.2f} | {int(oy)}/4 | **%{100 * h:.0f}** | %{100 * h0:.0f} | {is_} |"); kayit[s_[:-4]] = round(h, 4)
    sermaye = float(os.environ.get("KTS_SERMAYE", "1000"))
    L += [f"| USDT | | | **%{100 * (1 - top):.0f}** | | |", "", f"**Örnek {sermaye:,.0f} USDT kasa için:** " + " · ".join(f"{k} ≈ {sermaye * kayit[k]:,.0f} USDT" for k in ("BTC", "ETH")) + f" · USDT ≈ {sermaye * (1 - top):,.0f}", "",
          "### Seviyeler (stop/hedef yerine geçen eşikler)", "Pozisyon tek bir stopla değil, 4 trend eşiğiyle kademeli değişir. **Günlük kapanış** (03:00 TR) bir eşiğin altına inerse o varlığın payı ¼ azalır, üstüne çıkarsa ¼ artar. Tüm eşiklerin altında = o varlıkta %0 (tamamen USDT).", "",
          "| Varlık | Fiyat | SMA20 | SMA50 | SMA100 | SMA200 |", "|---|---|---|---|---|---|"]
    for s_ in VARL:
        c = P[s_]["c"]; sm = {n: c.rolling(n).mean().iloc[-1] for n in SP["trend"]["pencereler"]}
        L.append(f"| {s_[:-4]} | {c.iloc[-1]:,.2f} | " + " | ".join(f"{'🟢' if c.iloc[-1] > sm[n] else '🔴'} {sm[n]:,.2f}" for n in SP["trend"]["pencereler"]) + " |")
    L += ["", "🟢 fiyat eşiğin üstünde (o oy pozitif) · 🔴 altında. Ek olarak: oynaklık yükselirse pay küçülür; VIX > 25 olursa yarıya, > 35 olursa sıfıra iner.", "", "<sub>Emirler ertesi gün açılışta (03:00 TR sonrası) uygulanır. Kaldıraç yok. Yatırım tavsiyesi değildir; kurallı bir sistem çıktısıdır.</sub>"]
    dy = f"{SONUC}/{ON}_canli_defter.csv"; Dd = pd.read_csv(dy) if os.path.exists(dy) else pd.DataFrame()
    if not len(Dd) or str(Dd["tarih"].iloc[-1]) != kayit["tarih"]: Dd = pd.concat([Dd, pd.DataFrame([kayit])]); Dd.to_csv(dy, index=False)
    ek = []
    if not kilit_ok: ek += [f"> ⛔ **KİLİT İHLALİ:** kurallar kilitli stabil sürümden farklı ({kilit_msg}). Sistem KAĞIT moda geçti; gerçek işlem için kullanma.", ""]
    else: ek += [f"🔒 Stabil sürüm kilitli · spec `{SP_HASH}` · kod `{kod_parmak()}`", ""]
    try:
        kr = canli_karne(P, Dd)
        if kr: ek += [f"**Canlı karne** (başlangıç {kr['bas']:%d.%m.%Y}): KTS **%{100 * kr['getiri']:+.1f}** · aynı dönem BTC/ETH 50/50 al-tut %{100 * kr['al_tut']:+.1f}", ""]
    except Exception as e:
        print("karne hesaplanamadı:", e)
    L = L[:2] + ek + L[2:]
    md = "\n".join(L); open(f"{SONUC}/{ON}_canli_son.md", "w").write(md)
    open("baslik.txt", "w").write(f"📈 {SP['surum']} {(son + pd.Timedelta(days=1)):%d.%m} — BTC %{100 * kayit['BTC']:.0f} · ETH %{100 * kayit['ETH']:.0f} · USDT %{100 * (1 - top):.0f} ({mod})"); print(md)

if __name__ == "__main__":
    if (sys.argv[1] if len(sys.argv) > 1 else "gelistirme") != "canli":
        from elenen_kontrol import kontrol; kontrol(SP_HASH, SP["surum"])
    {"gelistirme": gelistirme, "sakli_sinav": sakli_sinav, "canli": canli}[sys.argv[1] if len(sys.argv) > 1 else "gelistirme"]()
