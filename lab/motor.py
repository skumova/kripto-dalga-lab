# KDL motoru: point-in-time evren, 3 hipotez, işlem simülasyonu, rastgele kıyas, BH-FDR, portföy, rejim
import os, json, math, hashlib, numpy as np, pandas as pd

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC_YOL = os.path.join(KOK, "spec.json")
SPEC = json.load(open(SPEC_YOL, encoding="utf-8"))
SPEC_HASH = hashlib.sha256(open(SPEC_YOL, "rb").read()).hexdigest()[:12]
CT = SPEC["maliyet_taraf"]; BTC = "BTCUSDT"
RNG = np.random.default_rng(20261214)

# ---------------------------------------------------------------- göstergeler (hepsi gün kapanışına kadar olan veriyle)
def wilder(x, n): return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()

def ozellikler(G):
    o, h, l, c, v, qv = (G[k] for k in ("o", "h", "l", "c", "v", "qv"))
    E = SPEC["evren"]; F = {}
    pc = c.shift(1)
    tr = np.maximum(np.maximum(h - l, (h - pc).abs()), (l - pc).abs())
    F["atr"] = wilder(tr / pc, SPEC["ortak"]["atr"])          # YÜZDE ATR: fiyat düzeyi gecikmesi yok (sert hareket sonrası stop bozulmaz)
    med30 = qv.rolling(30, min_periods=20).median()
    gecmis = c.notna().cumsum()
    uygun = (med30 >= E["min_medyan_hacim_30g_usdt"]) & (gecmis >= E["min_gecmis_gun"]) & c.notna()
    sira = med30.where(uygun).rank(axis=1, ascending=False)
    F["evren"] = uygun & (sira <= E["max_coin_gun"])
    # H1 BANKER-K
    H = SPEC["hipotezler"]["H1_BANKER_K"]
    rng_ = (h - l).replace(0, np.nan)
    mfm = (((c - l) - (h - c)) / rng_).fillna(0.0)
    F["cmf20"] = (mfm * v).rolling(20).sum() / v.rolling(20).sum().replace(0, np.nan)
    F["r20"] = c / c.shift(20) - 1
    mn = l.rolling(H["yil_pencere"], min_periods=H["yil_min_gun"]).min(); mx = h.rolling(H["yil_pencere"], min_periods=H["yil_min_gun"]).max()
    F["yil_poz"] = (c - mn) / (mx - mn).replace(0, np.nan)
    # H2 RS-BTC
    H = SPEC["hipotezler"]["H2_RS_BTC"]
    r = c / c.shift(H["pencere"]) - 1
    F["rel"] = r.sub(r[BTC], axis=0) if BTC in r.columns else r * np.nan
    F["ema20"] = c.ewm(span=H["ema"], adjust=False, min_periods=H["ema"]).mean()
    # H3 KAPİTÜLASYON
    H = SPEC["hipotezler"]["H3_KAPITULASYON"]
    F["r3"] = c / c.shift(H["pencere"]) - 1
    F["qv_med20"] = qv.shift(1).rolling(20, min_periods=15).median()
    return F

def sinyaller(G, F):
    c, qv, ev = G["c"], G["qv"], F["evren"]; S = {}
    H = SPEC["hipotezler"]["H1_BANKER_K"]
    S["H1_BANKER_K"] = ev & (F["cmf20"] > H["cmf20_min"]) & (F["r20"] < H["getiri20_max"]) & (F["yil_poz"] <= H["yil_pozisyon_max"])
    H = SPEC["hipotezler"]["H2_RS_BTC"]
    rk = F["rel"].where(ev).rank(axis=1, pct=True)
    s2 = ev & (rk >= H["ust_dilim"]) & (c > F["ema20"])
    if BTC in s2.columns: s2[BTC] = False
    S["H2_RS_BTC"] = s2
    H = SPEC["hipotezler"]["H3_KAPITULASYON"]
    rk3 = F["r3"].where(ev).rank(axis=1, pct=True)
    S["H3_KAPITULASYON"] = ev & (rk3 <= H["alt_dilim"]) & (F["r3"] <= H["getiri_max"]) & (qv >= H["hacim_kat"] * F["qv_med20"])
    return {k: v.fillna(False).astype(bool) for k, v in S.items()}

def btc_rejim(G):
    c = G["c"][BTC]; e50 = c.ewm(span=50, adjust=False, min_periods=50).mean(); e200 = c.ewm(span=200, adjust=False, min_periods=200).mean()
    r = pd.Series("NÖTR", index=c.index)
    r[(c > e200) & (e50 > e200)] = "YÜKSELİŞ"; r[(c < e200) & (e50 < e200)] = "DÜŞÜŞ"
    return r

# ---------------------------------------------------------------- simülasyon
def islem(o, h, l, c, j0, stop_atr, atr_d, X):
    """Giriş o[j0]. Çıkış: stop (bar içi önce), TP1 (pay) → stop girişe, TP2, ya da max_gun sonunda kapanış.
       Parite kesilirse (NaN) son kapanıştan çıkılır. Dönen (net R, sonuç, çıkış indeksi) ya da None."""
    n = len(o)
    if j0 >= n or not np.isfinite(o[j0]) or not np.isfinite(atr_d) or atr_d <= 0: return None
    e = o[j0]; st = e * (1 - stop_atr * atr_d)                   # atr_d: yüzde ATR
    if st <= 0: return None
    risk = e - st
    tp1 = e + X["tp1_R"] * risk if X.get("tp1_R") else np.inf
    tp2 = e + X["tp2_R"] * risk if X.get("tp2_R") else np.inf
    pay = X.get("tp1_pay", 0.0) if np.isfinite(tp1) else 0.0
    kal, pnl, al1, son = 1.0, 0.0, False, None
    cik = lambda px, q: q * (px * (1 - CT) - e * (1 + CT))
    son_j = min(n, j0 + X["max_gun"]) - 1
    for j in range(j0, son_j + 1):
        if not np.isfinite(c[j]):
            if j == j0: return None
            pnl += cik(c[j - 1], kal); return pnl / risk, "kesildi", j - 1
        if l[j] <= st:
            px = min(st, o[j]) if j > j0 else st                       # gap ile stop altında açılırsa açılıştan
            pnl += cik(px, kal); return pnl / risk, ("BE" if al1 else "stop"), j
        if not al1 and h[j] >= tp1:
            pnl += cik(tp1, pay); kal -= pay; al1 = True
            if h[j] >= tp2: pnl += cik(tp2, kal); return pnl / risk, "tp2", j
            st = e; continue
        if h[j] >= tp2: pnl += cik(tp2, kal); return pnl / risk, "tp2", j
    if son_j - j0 + 1 < X["max_gun"]: return None                      # dönem sonu: tamamlanmadı
    pnl += cik(c[son_j], kal); return pnl / risk, ("süre+tp1" if al1 else "süre"), son_j

def islemler(ad, G, F, S, bas, bit, kiyas=True, X=None):
    """Kıyas (excess): AYNI GÜN evrendeki rastgele başka coinler, aynı çıkış kuralı (kendi ATR%'leriyle).
       Zaman-merkezli pencere KULLANILMAZ: sinyal öncesi günler sinyali doğuran hareketi içerdiği için yanlılık yaratır."""
    X = X or SPEC["hipotezler"][ad]["cikis"]; K = SPEC["kiyas"]; idx = G["c"].index; kol = list(G["c"].columns)
    O, Hh, L, C = (G[k].values for k in ("o", "h", "l", "c")); A = F["atr"].values; EV = F["evren"].values; SG = S[ad].values
    bas_i = idx.searchsorted(pd.Timestamp(bas)); bit_i = idx.searchsorted(pd.Timestamp(bit), side="right") - 1
    out = []
    for k, s in enumerate(kol):
        gun = np.where(SG[:, k])[0]; gun = gun[(gun >= bas_i) & (gun <= bit_i)]
        if not len(gun): continue
        serbest = -1
        for d in gun:
            if d < serbest: continue
            r = islem(O[:, k], Hh[:, k], L[:, k], C[:, k], d + 1, X["stop_atr"], A[d, k], X)
            if r is None: continue
            serbest = d + X["max_gun"]; rk = np.nan
            if kiyas:
                ad_ = np.where(EV[d])[0]; ad_ = ad_[ad_ != k]
                if len(ad_) >= 5:
                    sec = RNG.choice(ad_, size=min(K["rastgele_n"], len(ad_)), replace=False)
                    rr = [x[0] for m in sec if (x := islem(O[:, m], Hh[:, m], L[:, m], C[:, m], d + 1, X["stop_atr"], A[d, m], X)) is not None]
                    if len(rr) >= 5: rk = float(np.mean(rr))
            out.append({"hipotez": ad, "coin": s[:-4], "t": idx[d], "R": r[0], "sonuc": r[1], "rastgele_R": rk,
                        "giris_t": idx[d + 1], "cikis_t": idx[r[2]] + pd.Timedelta(days=1)})
    return pd.DataFrame(out)

# ---------------------------------------------------------------- istatistik
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return np.nan
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))
def p_tek(t): return 0.5 * math.erfc(t / math.sqrt(2)) if np.isfinite(t) else 1.0
def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); q = np.empty(n)
    q[o] = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.minimum(q, 1.0)

def ozet(T):
    if T is None or len(T) == 0: return dict(n=0, R=np.nan, win=np.nan, ex=np.nan, rR=np.nan, t=np.nan, p=1.0)
    ex = (T["R"] - T["rastgele_R"]); gun = ex.groupby(T["t"]).mean()
    t = tstat(gun.values)
    return dict(n=int(len(T)), R=float(T["R"].mean()), win=float((T["R"] > 0).mean()), ex=float(ex.mean()),
                rR=float(T["rastgele_R"].mean()), t=t, p=p_tek(t))

def portfoy(T, P):
    if len(T) == 0: return dict(son=1.0, cagr=np.nan, dd=0.0, alinan=0, yillik={})
    T = T.sort_values("giris_t").reset_index(drop=True); eq = 1.0; acik = []; egri = [(T["giris_t"].min(), 1.0)]; alinan = 0
    for _, r in T.iterrows():
        for p in sorted([p for p in acik if p[0] <= r["giris_t"]], key=lambda p: p[0]):
            eq += p[1]; egri.append((p[0], eq)); acik.remove(p)
        if len(acik) < P["max_pozisyon"]: acik.append((r["cikis_t"], r["R"] * P["risk_islem"] * eq)); alinan += 1
    for p in sorted(acik, key=lambda p: p[0]): eq += p[1]; egri.append((p[0], eq))
    s = pd.Series([v for _, v in egri], index=pd.to_datetime([t for t, _ in egri])).sort_index().groupby(level=0).last()
    dd = float((s / s.cummax() - 1).min()); yil = max((s.index[-1] - s.index[0]).days / 365.25, 1e-9)
    cagr = float(s.iloc[-1] ** (1 / yil) - 1) if s.iloc[-1] > 0 else -1.0
    ys = s.resample("YE").last(); yillik = (ys / ys.shift(1).fillna(1.0) - 1)
    return dict(son=float(s.iloc[-1]), cagr=cagr, dd=dd, alinan=alinan, yillik={str(k.year): float(v) for k, v in yillik.items()})

def degerlendir(T, kapi):
    if T is None or len(T) == 0:
        b = ozet(None); return dict(ozet=b, h1=b, h2=b, R10=np.nan, portfoy=portfoy(pd.DataFrame(), {}), rejim={}, yil={})
    T = T.sort_values("t"); S = ozet(T)
    yari = T["t"].iloc[len(T) // 2] if len(T) else None
    h1 = ozet(T[T["t"] < yari]) if yari is not None else ozet(None); h2 = ozet(T[T["t"] >= yari]) if yari is not None else ozet(None)
    top = T.groupby("t")["R"].sum().nlargest(10).index if len(T) else []
    R10 = float(T[~T["t"].isin(top)]["R"].mean()) if len(T) > 10 else np.nan
    P = portfoy(T, kapi["portfoy"]) if "portfoy" in kapi else portfoy(T, {"max_pozisyon": 5, "risk_islem": 0.01})
    rej = {k: ozet(g) for k, g in T.groupby("rejim")} if len(T) else {}
    yil = {str(k): ozet(g) for k, g in T.groupby(T["t"].dt.year)} if len(T) else {}
    return dict(ozet=S, h1=h1, h2=h2, R10=R10, portfoy=P, rejim=rej, yil=yil)
