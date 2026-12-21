# Strateji turnuvası — gösterge ve sinyal kütüphanesi (tek coin, tek zaman dilimi; olay = o mumun kapanışında oluşan sinyal)
import numpy as np, pandas as pd

def ema(s, n): return s.ewm(span=n, adjust=False, min_periods=n).mean()
def sma(s, n): return s.rolling(n, min_periods=n).mean()

def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + u / v.replace(0, np.nan))

def atr(h, l, c, n=14):
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()

def adx(h, l, c, n=14):
    up, dn = h.diff(), -l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=c.index); mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=c.index)
    a = atr(h, l, c, n); pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a; mdi = 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False, min_periods=n).mean(), pdi, mdi

def supertrend_yon(h, l, c, n=10, k=3.0):
    a = atr(h, l, c, n).values; hl2 = ((h + l) / 2).values; ub = hl2 + k * a; lb = hl2 - k * a; cc = c.values
    yon = np.zeros(len(cc)); fu, fl = ub.copy(), lb.copy()
    for i in range(1, len(cc)):
        if np.isnan(a[i]): continue
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or cc[i - 1] > fu[i - 1] or np.isnan(fu[i - 1])) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or cc[i - 1] < fl[i - 1] or np.isnan(fl[i - 1])) else fl[i - 1]
        yon[i] = 1 if cc[i] > fu[i - 1] else (-1 if cc[i] < fl[i - 1] else (yon[i - 1] or 1))
    return pd.Series(yon, index=c.index)

def ilk(m):  # olay: koşul bu mumda başladı
    m = m.fillna(False).astype(bool); return m & ~m.shift(1, fill_value=False)

def sinyaller(d):
    """d: o,h,l,c,qv,n,tbq (tek zaman dilimi, index = mum kapanış zamanı). Dönen: bool sinyal kolonları."""
    o, h, l, c, qv, n, tbq = (d[k] for k in ["o", "h", "l", "c", "qv", "n", "tbq"])
    S = {}
    e8, e13, e20, e21, e34, e50, e55, e200 = (ema(c, k) for k in [8, 13, 20, 21, 34, 50, 55, 200])
    a14 = atr(h, l, c, 14); r14 = rsi(c, 14); ad, pdi, mdi = adx(h, l, c, 14)
    hz = (np.log(qv.replace(0, np.nan)) - np.log(qv.replace(0, np.nan)).rolling(50).mean()) / np.log(qv.replace(0, np.nan)).rolling(50).std()
    # — referans: mevcut 4H plan mantığı ve sakin hacim varyantı
    plan = (e20 > e50) & (c > e50) & (ad > 25) & (pdi > mdi) & ((c - e20) / a14 <= 1.5) & (r14 < 70)
    S["ref_plan"] = plan; S["ref_plan_sakin"] = plan & (qv < qv.rolling(20).mean())
    # — Bollinger
    m20, s20 = sma(c, 20), c.rolling(20).std(); ust, alt_ = m20 + 2 * s20, m20 - 2 * s20; gen = (ust - alt_) / m20
    S["bb_sikisma_kirilim"] = ilk(c > ust) & (gen.shift(1) <= gen.rolling(120).quantile(0.2).shift(1))
    S["bb_alt_trendde"] = ilk(c < alt_) & (c > sma(c, 100))
    # — MACD
    mc = ema(c, 12) - ema(c, 26); ms = mc.ewm(span=9, adjust=False).mean(); kes = (mc > ms) & (mc.shift() <= ms.shift())
    S["macd_kesisim_sifir_ustu"] = kes & (mc > 0); S["macd_kesisim_sifir_alti"] = kes & (mc < 0) & (c > e200)
    # — Supertrend, Donchian, Keltner
    st = supertrend_yon(h, l, c); S["supertrend_donus"] = (st == 1) & (st.shift() == -1)
    S["donchian20_kirilim"] = ilk(c > h.rolling(20).max().shift(1))
    S["keltner_kirilim"] = ilk(c > e20 + 2 * a14)
    # — Ichimoku
    tk = (h.rolling(9).max() + l.rolling(9).min()) / 2; kj = (h.rolling(26).max() + l.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((h.rolling(52).max() + l.rolling(52).min()) / 2).shift(26)
    S["ichimoku_tk_bulut_ustu"] = (tk > kj) & (tk.shift() <= kj.shift()) & (c > np.maximum(sa, sb))
    # — Stokastik RSI, RSI-2 (Connors), ADX yeni trend, EMA şeridi
    mn, mx = r14.rolling(14).min(), r14.rolling(14).max(); K = (100 * (r14 - mn) / (mx - mn).replace(0, np.nan)).rolling(3).mean(); D = K.rolling(3).mean()
    S["stochrsi_dip_donus"] = (K > D) & (K.shift() <= D.shift()) & (K.shift() < 20) & (c > e50)
    S["rsi2_connors"] = ilk(rsi(c, 2) < 10) & (c > sma(c, 200))
    S["adx_yeni_trend"] = (ad > 25) & (ad.shift() <= 25) & (pdi > mdi)
    S["ema_seridi_dizildi"] = ilk((e8 > e13) & (e13 > e21) & (e21 > e34) & (e34 > e55))
    # — Hacim / para akışı
    mfm = ((c - l) - (h - c)) / (h - l).replace(0, np.nan); cmf = (mfm * qv).rolling(20).sum() / qv.rolling(20).sum()
    obv = (np.sign(c.diff()).fillna(0) * qv).cumsum()
    S["cmf_obv_birikim"] = ilk((cmf > 0.1) & (obv >= obv.rolling(20).max()) & (c > e50))
    vw = (qv).rolling(20).sum() / (qv / c).rolling(20).sum(); S["vwap_geri_alma"] = (c > vw) & (c.shift() <= vw.shift()) & (e20 > e50)
    tbr = tbq.rolling(3).sum() / qv.rolling(3).sum()
    S["taker_alim_baskisi"] = ilk((tbr >= 0.58) & hz.between(0.5, 2.5)) & (c > e50)
    nz = (n - n.rolling(50).mean()) / n.rolling(50).std(); r1 = c.pct_change()
    S["islem_sayisi_sessiz_birikim"] = (nz > 2) & (r1 > 0) & (r1 * c < a14)
    S["hacim_kuruma_trendde"] = ilk(hz < -1) & plan
    # — Heikin-Ashi, Kaufman verimlilik, z-skor
    hac = (o + h + l + c) / 4; hao = hac.shift(1).ewm(alpha=0.5, adjust=False).mean(); yes = hac > hao
    S["heikin_ashi_donus"] = yes & ~yes.shift(1, fill_value=True) & ~yes.shift(2, fill_value=True) & ~yes.shift(3, fill_value=True) & (c > e50)
    er = (c - c.shift(20)).abs() / c.diff().abs().rolling(20).sum(); S["kaufman_verimli_trend"] = ilk((er > 0.5) & (c > c.shift(20)))
    z = (c - m20) / s20; S["zskor_dip_trendde"] = ilk(z < -2) & (c > e200)
    return pd.DataFrame(S).fillna(False).astype(bool)
