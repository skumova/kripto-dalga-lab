# CANLI-IZ-v1: dakikada bir canlı iz takibi. BITIS="2026-12-28T20:00" SURE=20400 python -m hacim.canli_iz
import os, json, time, subprocess, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K
CSV, MD, ESK = f"{HT.OUT}/canli_iz.csv", f"{HT.OUT}/canli_iz.md", f"{HT.OUT}/canli_iz_esik.json"; F = [k for k in K.AD if not k.startswith("btc")] + ["btc5", "btc60"]; M = .004; DK = pd.Timedelta(minutes=1); TR = pd.Timedelta(hours=3)
simdi = lambda: pd.Timestamp.now("UTC").tz_localize(None)
AMAP = {}
def alpha_al(q):
    import requests
    for i in range(3):
        try:
            r = requests.get(f"{A.ALPHA_API}/alpha-trade/klines", params=q, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200: return r.json().get("data")
        except Exception: pass
        time.sleep(1 + i)
    return None
def kl(s, iv, n, **q):
    k = alpha_al({"symbol": AMAP[s], "interval": iv, "limit": n, **q}) if s in AMAP else A.get("klines", {"symbol": s, "interval": iv, "limit": n, **q})
    if not k: return None
    d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7], x[8], x[10])), int(x[6])] for x in k], columns=["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]); d["kapali"] = d.ct <= time.time() * 1000; d.index = pd.to_datetime(d.t, unit="ms"); return d.drop(columns=["t", "ct"])
def ek(u):
    from hacim.iz_ogren import ek as e
    return e(u)
def temiz(d, ix):
    d = d.reindex(ix); d["c"] = d.c.ffill().bfill()
    for s in "ohl": d[s] = d[s].fillna(d.c)
    for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
    return d
def sessizler(ex, ac):
    S = {}
    for c, d in zip(ac, ex.map(lambda c: kl(c + "USDT", "1h", 1000), ac)):
        if d is None or len(d) < 50: continue
        sa = simdi().floor("h"); d = d.reindex(d.index.union([sa])) if sa not in d.index else d; rg = d.h / d.l - 1; q24 = d.qv.rolling(24).sum().shift(1); n_ = np.arange(len(d)); y_ = (d.h / d.o >= 1.08); S[c] = pd.DataFrame(dict(ses=(rg.rolling(24).max().shift(1) < .03) & (q24 >= 3e4), q24=q24, c=d.c, pat30=y_.astype(float).shift(1).rolling(720, min_periods=1).sum(), sonp=np.minimum(n_ - pd.Series(np.where(y_, n_, np.nan), d.index).shift(1).ffill().fillna(-2000), 2000), t3=d.h.shift(5).rolling(68, min_periods=50).max(), t10=d.h.shift(25).rolling(216, min_periods=150).max()))
    return S
def puanla(m, buf, c, pr, ix, b, S=None):
    D = {q: temiz(buf[c + q], ix) for q in pr if c + q in buf}; X = K.ozellik(D, ix); X = pd.concat([X, ek(D["USDT"])], axis=1); h_ = ix.floor("h")
    for a in ("pat30", "sonp"): X[a] = S[c][a].reindex(h_).values if S is not None else np.nan
    X["btc5"], X["btc60"] = b.pct_change(5).reindex(ix), b.pct_change(60).reindex(ix); return X.replace([np.inf, -np.inf], np.nan), D["USDT"]
def sonuc(E):
    for i, r in E[E.net60.isna()].iterrows():
        g0 = pd.Timestamp(r.t) + DK
        if simdi() < g0 + 61 * DK: continue
        d = kl(r.coin + "USDT", "1m", 60, startTime=int(g0.timestamp() * 1000))
        if d is None or not len(d): continue
        g = d.o.iloc[0]; e = d.c.iloc[-1] / g - 1
        for q in d.itertuples():
            if q.l <= .96 * g: e = min(.96, q.o / g) - 1; break
            if q.h >= 1.10 * g: e = .10; break
        E.loc[i, ["giris", "yuksek60", "dusuk60", "net60"]] = [g, d.h.max() / g - 1, d.l.min() / g - 1, e - 2 * M]
    return E
KART = f"{HT.OUT}/canli_iz_kart.json"; KUR = f"{HT.OUT}/iz_cikis_kural.json"; VARS = [.03, .03, .03, 1440]
SAMP = f"{HT.OUT}/iz_sampiyon.json"
def sampiyon():
    """Terfi etmiş model tanımı (baslangic saatinden sonra geçerli); yoksa ilk modeller."""
    k = json.load(open(SAMP)) if os.path.exists(SAMP) else {}
    return {g: v for g, v in k.items() if simdi() >= pd.Timestamp(v["baslangic"])}
class Skor:
    """Her grup için 0-1 arası puan. 'iki': p modeli ön eler, net modeli sıralar (p = sigmoid(60*(tahmin+0,03)))."""
    def __init__(s, m1, m2):
        s.k = sampiyon(); s.eski = {"sessiz": m1, "hareketli": m2}; s.m = {g: {t: lgb.Booster(model_file=f"{HT.OUT}/iz_sampiyon_{g}_{t}.txt") for t in ("p", "net")} for g in s.k}; s.surum = "+".join(f"{g}:{v['surum']}" for g, v in sorted(s.k.items())) or "ilk"
    def __call__(s, X, gr):
        if gr not in s.k: return s.eski[gr].predict(X[F])
        v = s.k[gr]; m = s.m[gr]; p1 = m["p"].predict(X[m["p"].feature_name()])
        if v["tip"] == "p": return p1
        n = m["net"].predict(X[m["net"].feature_name()]); ok = (X.h5 >= 3).values & (X.d5 >= .002).values & ((p1 >= v["on_esik"]) if v["tip"] == "iki" else True); return np.where(ok, 1 / (1 + np.exp(-60 * (n + .03))), .05)
def kural(gr):
    v = sampiyon().get(gr)
    if v and v.get("kural"): return v["kural"]
    k = json.load(open(KUR)) if os.path.exists(KUR) else {}
    return k.get(gr) or VARS
def seviye(g, tp, q): return max((1 - q[0]) * g, (1 - q[2]) * tp if tp >= (1 + q[1]) * g else 0)
FTY = f"{HT.OUT}/canli_iz_fitil.json"; GKJ = f"{HT.OUT}/iz_giris_kural.json"
def giris_kural():
    """Her gün giris_ogren'in sınadığı giriş kuralı: (eşik, bekleme dk); None = hemen gir. Dosya yoksa %6 / 5 dakika."""
    k = json.load(open(GKJ)) if os.path.exists(GKJ) else dict(esik=.06, bekle=5); return (k["esik"], int(k["bekle"])) if k.get("esik") else None
HIZ, BEK = giris_kural() or (99., 0)      # son 5 dakikada >= HIZ yükselmişse listeye hemen girmez, BEK dakika teyit beklenir
FT = json.load(open(FTY)) if os.path.exists(FTY) else {}
def hiz5(u, t):
    """Sinyal kapanışı / son 5 dakikanın en düşüğü - 1"""
    d = u[(u.index > t - 5 * DK) & (u.index <= t)]; d = d[d.c.notna()]; return float(d.c.iloc[-1] / d.l.min() - 1) if len(d) else 0.
def kartlar(E, buf, eski):
    """Coin başına tek kart: ilk sinyal esastır, sonrakiler 'tekrar' sayılır. Yeni kart ancak öncekinin üstünden 12 saat geçip kapanmışsa.
    Çıkış: ilk fiyatın %3 altı; tepe en az +%3 olduysa tepeden %3 geri çekilme; en çok 24 saat."""
    K_ = [dict(k) for k in eski]
    for x in E[E.guc >= 1].sort_values("t").itertuples():
        t = pd.Timestamp(x.t); on = [k for k in K_ if k["coin"] == x.coin]; k = on[-1] if on else None
        if k and pd.Timestamp(k["t"]) == t: continue
        if k and (k["durum"] == "açık" or t < pd.Timestamp(k["t"]) + pd.Timedelta(hours=12)):
            if str(t) not in k["tekrar"] and t > pd.Timestamp(k["t"]): k["tekrar"].append(str(t))
            continue
        hf = E[(E.coin == x.coin) & (E.guc == 0) & (pd.to_datetime(E.t) < t) & (pd.to_datetime(E.t) > t - pd.Timedelta(hours=3))].sort_values("t")
        an = f"{x.coin}|{t}"; hz = None; t_k, f_k = t, float(x.fiyat); u = buf.get(x.coin + "USDT")
        if an in FT: continue
        if t >= pd.Timestamp("2026-12-31 09:30") and u is not None and len(u) and u.index[0] < t - 5 * DK and (h5 := hiz5(u, t)) >= HIZ:
            if u.index[-1] < t + BEK * DK: continue      # teyit bekleniyor; sonraki turda yeniden bakılır
            f5 = float(u.c.asof(t + BEK * DK))
            if not f5 > f_k: FT[an] = dict(coin=x.coin, t=str(t), midas=bool(x.midas), f0=f_k, f5=f5, h5=h5); continue
            hz = dict(t0=str(t), f0=f_k, h5=h5); t_k, f_k = t + BEK * DK, f5
        K_.append(dict(kural=kural(x.grup), coin=x.coin, t=str(t_k), hizli=hz, grup=x.grup, guc=int(x.guc), midas=bool(x.midas), ilk=f_k, giris=None, tekrar=[], durum="açık", neden="", tepe=0., dip=0., simdi=0., cikis=None, sonuc=None, son=str(t), hafif=[str(hf.t.iloc[0]), float(hf.fiyat.iloc[0])] if len(hf) else None, bildirim=["yeni"] if eski is None else []))
    for k in K_:
        u = buf.get(k["coin"] + "USDT"); t = pd.Timestamp(k["t"])
        if u is None: continue
        d = u[(u.index > t) & (u.index <= t + pd.Timedelta(hours=24)) & (u.kapali if "kapali" in u else True)]; d = d[d.o.notna()]
        if not len(d) or (k["durum"] != "açık" and pd.Timestamp(k["son"]) >= d.index[-1]) or d.index[0] > t + 30 * DK: continue
        g = k["giris"] = k["giris"] or float(d.o.iloc[0]); k["tepe"], k["dip"], k["simdi"], k["son"] = float(d.h.max() / g - 1), float(d.l.min() / g - 1), float(d.c.iloc[-1] / g - 1), str(d.index[-1]); k["tepe_f"], k["tepe_t"], k["dip_f"], k["dip_t"], k["simdi_f"] = float(d.h.max()), str(d.h.idxmax()), float(d.l.min()), str(d.l.idxmin()), float(d.c.iloc[-1])
        if k["durum"] != "açık": continue
        tp = g; q_ = k.get("kural") or VARS
        for q in d[d.index <= t + pd.Timedelta(minutes=q_[3])].itertuples():
            sv = seviye(g, tp, q_)
            if q.l <= sv: k.update(durum="kapandı", neden="tepeden geri çekildi" if tp >= (1 + q_[1]) * g else "stop", cikis=[str(q.Index), float(min(sv, q.o))], sonuc=float(min(sv, q.o) / g - 1 - 2 * M)); break
            if len(q_) > 4 and q_[4] and q.h >= (1 + q_[4]) * g: k.update(durum="kapandı", neden=f"💰 hedef +%{100*q_[4]:.0f}", cikis=[str(q.Index), float((1 + q_[4]) * g)], sonuc=float(q_[4] - 2 * M)); break
            tp = max(tp, q.h)
        else:
            if len(d) and d.index[-1] >= t + pd.Timedelta(minutes=q_[3]) - DK: e_ = d[d.index <= t + pd.Timedelta(minutes=q_[3])]; k.update(durum="kapandı", neden="süre doldu", cikis=[str(e_.index[-1]), float(e_.c.iloc[-1])], sonuc=float(e_.c.iloc[-1] / g - 1 - 2 * M))
        k["seviye"] = float(seviye(g, tp, q_))
    return K_
GM = .002      # gösterim masrafı, yön başı: Midas komisyonu %0,12 + fiyat farkı payı. Sınavlar kendi yazılı masrafını (M) kullanır.
def oran(f, k): return f / k["ilk"] - 1      # ekranda ve mailde her yüzde AYNI fiyata, ilk sinyal fiyatına göre
def netg(k): return oran(k["cikis"][1], k) - 2 * GM
def dalga(OZ, son15):
    """Aynı anda çok coin iz verirse (piyasa dalgası) tek mailde tek tablo; yoksa None"""
    if len(OZ) < 6 and son15 < 15: return None
    O = sorted(OZ, key=lambda x: (-x["m"], -x["h"])); t = f"### 🌊 Piyasa dalgası — {len(OZ)} coin birden iz verdi (son 15 dakikada {son15})\n\nÇoğu coin birlikte hareket ediyor; bunlar coinin kendi izi değil, piyasa hareketi olabilir.\n\n| Coin | Kaçıncı iz | Midas | Fiyat | Son 60 dk | Hacim (15 dk) | Alıcı | İlk direnç |\n|:---|:---|:---|:---|:---|:---|:---|:---|\n"
    return t + "\n".join(f"| **{x['c']}** | {rk(x['no'])} | {'✅' if x['m'] else '—'} | {x['p']:.5g} $ | %{100*x['d']:+.1f} | {x['h']:.0f} kat | %{100*x['a']:.0f} | {x['y']} |" for x in O[:15]) + (f"\n\nve {len(O)-15} coin daha: sayfada" if len(O) > 15 else "")
SKY = f"{HT.OUT}/canli_iz_btc.json"
def btc_sok(b, son, KL):
    """BTC ani düşüşü: 15 dakikada <= -%0,8 ya da 5 dakikada <= -%0,6; saatte en çok bir, yeni dipte (-%0,8 daha) yeniden. Uyarıdır, çıkış kuralı değildir."""
    import hacim.etiket as ET
    p = float(b.asof(son)); d5, d15, d60 = (p / float(b.asof(son - w * DK)) - 1 for w in (5, 15, 60)); z = json.load(open(SKY)) if os.path.exists(SKY) else {}
    if not (d15 <= -.008 or d5 <= -.006) or (z and son - pd.Timestamp(z["t"]) < pd.Timedelta(hours=1) and p > z["f"] * .992): return None
    A_ = [k for k in KL if k["durum"] == "açık" and k.get("seviye")]; fy = lambda k: (k.get("canli") or {}).get("f") or k.get("simdi_f") or k["ilk"]; yk = sorted([(fy(k) / k["seviye"] - 1, k["coin"]) for k in A_ if k["midas"] and fy(k) <= 1.02 * k["seviye"]]); json.dump(dict(t=str(son), f=p, d15=d15), open(SKY, "w"))
    return ET.tablo("🌧️ **BTC ani düşüyor** — önce elindekini koru", [("BTC", f"{p:,.0f} $"), ("Son 5 / 15 / 60 dakika", f"%{100*d5:+.1f} / %{100*d15:+.1f} / %{100*d60:+.1f}"), ("Aktif iz", f"{len(A_)} coin"), ("Çıkış seviyesine %2'den yakın (Midas)", ", ".join(f"{c} (%{100*max(x, 0):.1f})" for x, c in yk[:12]) or "yok"), ("Ne yapmalı", "Yeni alım yapma. Elindeki coinin stopu girili mi, hemen kontrol et")])
def iz_say(E, c, t):
    """KACINCI-IZ: t dahil son 24 saatte bu coinin kaçıncı izi (hafifler sayılmaz) ve öncekilerin saatleri"""
    t = pd.Timestamp(t); z = sorted(pd.Timestamp(x) for x in E[(E.coin == c) & (E.guc >= 1)].t if pd.Timedelta(0) < t - pd.Timestamp(x) < pd.Timedelta(hours=24)); return len(z) + 1, z
rk = lambda n: f"{'🔴' if n >= 5 else '🟠' if n >= 3 else ''}{n}. iz"
def hacim_say(KL, c, t):
    """Son 24 saatte bu coine giden hacim uyarıları: [(zaman, hangi ize ait)]"""
    t = pd.Timestamp(t); z = []
    for k in KL:
        if k["coin"] != c: continue
        for u in k.get("uyari") or []: z.append((pd.Timestamp(u["s"]) if u.get("s") else pd.Timestamp(k["t"]) + u["dk"] * DK, u.get("iz") or k["t"]))
        for u in k.get("cu") or []: z.append((pd.Timestamp(u["s"]), u.get("iz") or k["t"]))
    return sorted(x for x in z if pd.Timedelta(0) <= t - x[0] < pd.Timedelta(hours=24))
def sira(E, KL, c, t, yeni=False):
    """Tek ortak sayaç: (etiket, tablo satırları). yeni = t anında yeni iz var"""
    t = pd.Timestamp(t); n, z = iz_say(E, c, t); n, z = (n, z + [t]) if yeni else (n - 1, z); h = hacim_say(KL, c, t); hs = sum(pd.Timestamp(x[1]) == z[-1] for x in h) if z and not yeni else 0
    et = f"{rk(max(n, 1))}" + (f" · {hs}. hacim uyarısı" if hs else ""); ak = sorted([(x, "iz") for x in z] + [(x[0], "🚀") for x in h])[-8:]; return et, [("Sıra", f"**{et}**"), ("24 saatteki akış", " → ".join(f"{x+TR:%H:%M} {a}" for x, a in ak) or "ilk bildirim")]
def yaz(E, O, say, es, bas):
    yakin = bas; import hacim.etiket as ET
    E.to_csv(CSV, index=False, float_format="%.6g"); T_ = E; E = E[pd.to_datetime(E.t) >= simdi() - pd.Timedelta(hours=16)] if len(E) else E; O = [o for o in O if o[1] >= simdi() - pd.Timedelta(hours=16)]; f = lambda x: f"{x:.5g}"; s = lambda t: f"{pd.Timestamp(t)+TR:%H:%M}"; B = T_.dropna(subset=["net60"])
    KL = json.load(open(KART)) if os.path.exists(KART) else []; yz = lambda x: f"%{100*x:+.1f}"; pn = lambda k, a: f"**{f(k[a+'_f'])}** ({yz(k[a])}, {s(k[a+'_t'])})" if k.get(a + "_t") else yz(k[a]); gn = lambda t: (pd.Timestamp(t) + TR).date(); bg = gn(simdi())
    BS = ["| İlk sinyal | Coin | Tür | Midas | Güç | İlk fiyat | Şimdi | En yüksek (fiyat, saat) | En düşük (fiyat, saat) | Çıkış seviyesi | Durum | Tepe - çıkış farkı | Uyum | Günlük direnç | 4s direnç | Magicma | Hacim 30 dk | 3+10 gün tepe | Tekrar |", "|" + "---|" * 19]; sat = lambda k: f"| {s(k['t'])} | **{k['coin']}** | {k['grup']} | {'✅' if k['midas'] else '—'} | {'🔥 güçlü' if k['guc'] == 2 else 'iz'} | {f(k['giris'] or k['ilk'])} | {f(k.get('simdi_f') or k['ilk'])} ({yz(k['simdi'])}) | {pn(k, 'tepe')} | {pn(k, 'dip')} | {f(k['seviye']) if k['durum'] == 'açık' and k.get('seviye') else '—'} | {'🟢 açık' if k['durum'] == 'açık' else '🚪 ' + k['neden'] + ' ' + s(k['cikis'][0]) + ' → ' + yz(k['cikis'][1] / k['giris'] - 1)} | {'%'+format(100*(k['tepe']-(k['cikis'][1]/k['giris']-1)), '.1f') if k['durum'] != 'açık' else '—'} {ET.hucre(k)}| { {None: '?', 0: 'yok', 1: '3 gün', 2: '✅ 3+10 gün'}[k.get('kir')]} | {len(k['tekrar'])} |"
    BU = [k for k in KL if gn(k["t"]) == bg]; DA = [k for k in KL if gn(k["t"]) < bg and k["durum"] == "açık"]; kap = lambda x: [k for k in x if k["durum"] != "açık" and k["sonuc"] is not None]
    kn = lambda x: f"{len(x)} kapandı · {sum(k['sonuc'] > 0 for k in x)} artıda · ortalama %{100*np.mean([k['sonuc'] for k in x]):+.2f} · +%10 gören {sum(k['tepe'] >= .10 for k in x)}"
    fy = lambda k: (k.get("canli") or {}).get("f") or k.get("simdi_f") or k["ilk"]; gs = lambda t: s(t) if gn(t) == bg else f"{pd.Timestamp(t)+TR:%d.%m %H:%M}"; sr = lambda k: (ET.durum(k)[0], (k.get("canli") or {}).get("x", 0)); alp = lambda k: "—" if not k.get("canli") or k["canli"]["al"] is None else f"%{100*k['canli']['al']:.0f}"
    kos = lambda k: k["durum"] != "açık" and k["cikis"] and k.get("canli") and k.get("tepe_t") and simdi() - pd.Timestamp(k["cikis"][0]) < pd.Timedelta(hours=12) and fy(k) >= 1.03 * k["cikis"][1] and (ET.durum(k)[0] >= 2 or simdi() - pd.Timestamp(k["tepe_t"]) < pd.Timedelta(hours=1)); SN = {k["coin"]: k["t"] for k in KL}      # kartı kapanmış ama hâlâ koşan coin (ENJ 30.12)
    izn = lambda k: iz_say(T_, k['coin'], simdi())[0] - 1
    AC = sorted([k for k in KL if SN[k["coin"]] == k["t"] and (k["durum"] == "açık" or kos(k))], key=sr, reverse=True); KP_ = sorted([k for k in KL if k["durum"] != "açık" and k["cikis"] and k["sonuc"] is not None and gn(k["cikis"][0]) == bg], key=lambda k: k["cikis"][0], reverse=True); kz = [k for k in KP_ if netg(k) > 0]; ky = [k for k in KP_ if netg(k) <= 0]; o_ = lambda x: f"%{100*np.mean([netg(k) for k in x]):+.1f}" if x else "—"; rn = sum(ET.durum(k)[0] >= 2 for k in AC)
    L = [f"# 👣 Canlı iz — {simdi()+TR:%d.%m.%Y %H:%M} (TR)", "", f"**🚀 Şu an hacmi artan: {rn}** · 🟢 aktif: {sum(k['durum'] == 'açık' for k in AC)} · 🏃 kapandı ama koşuyor: {sum(k['durum'] != 'açık' for k in AC)} · bugün kapanan: ✅ {len(kz)} kazanan, ❌ {len(ky)} kaybeden", "", "*İzleme listesidir, alım listesi değildir.*", "", "## 🟢 Aktif takip (hacmi en çok artan en üstte)", "", "| Coin | İz · hacim uyarısı (24 saat) | Midas | Şu anki hacim | Alıcı | İlk sinyal | Şimdi | En yüksek | Çıkış seviyesi | Önündeki ilk direnç | Magicma |", "|" + "---|" * 11]
    if os.path.exists(SKY) and simdi() - pd.Timestamp((z := json.load(open(SKY)))["t"]) < pd.Timedelta(hours=2): L[3:3] = [f"**🌧️ {pd.Timestamp(z['t'])+TR:%H:%M}'de BTC ani düştü** (15 dakikada %{100*z['d15']:+.1f}, {z['f']:,.0f} $). Yeni alım için acele etme, stopunu kontrol et.", ""]
    L += [f"| **{k['coin']}**{' ⚡' if k['grup'] == 'hareketli' else ''}{'' if k['durum'] == 'açık' else ' 🏃'}{' ⏳' if k.get('k30') and not k['k30']['ok'] else ''}{' 🔔' if izn(k) >= 3 else ''} | {'**'+rk(izn(k))+'**' if izn(k) >= 3 else izn(k)}{(' · 🚀'+str(len(hacim_say(KL, k['coin'], simdi())))) if hacim_say(KL, k['coin'], simdi()) else ''} | {'✅' if k['midas'] else '—'} | {'**'+ET.durum(k)[1]+'**' if ET.durum(k)[0] >= 2 else ET.durum(k)[1]} | {alp(k)} | {gs(k['t'])} · {f(k['ilk'])} | {f(fy(k))} ({yz(oran(fy(k), k))}) | {yz(oran(k.get('tepe_f') or k['ilk'], k))} | {'kart ' + yz(netg(k)) + ' ile kapandı' if k['durum'] != 'açık' else f(k['seviye']) if k.get('seviye') else '—'} | {ET.dirhucre(k.get('dbs'), fy(k)).split(' | ')[0]} | {ET.mghucre(k.get('dbs'), fy(k))} |" for k in AC] or ["| aktif iz yok |" + " |" * 10]
    L += ["", "⚡ = son 24 saatte hareketli coin (sınavda) · ⏳ = 30 dakikada +%1 bile görmedi, zayıf · 🔔 = son 24 saatte 3 ya da daha çok iz verdi (sınavda) · 🏃 = kartımız hedefte ya da stopta kapandı, ama coin çıkışın en az %3 üstünde yükselmeye devam ediyor · **Şu anki hacim:** son 5 dakika, önceki 1 saatin kaç katı. 🚀 = en az 3 kat ve fiyat yükseliyor · 🚀🚀 = en az 10 kat · 🔴 = hacim artıyor ama fiyat düşüyor (satış) · 🎯 = 4 saatlik ya da günlük direnç ile magicma yakın, fiyat dibinde · 🟡 = dirence %3'ten az kaldı", "", f"## 🚪 Bugün kapananlar: ✅ {len(kz)} kazanan ({o_(kz)}) · ❌ {len(ky)} kaybeden ({o_(ky)}) · hepsi {o_(KP_)}", "", "| | Coin | Midas | Sinyal | Çıkış | Fark | Masraf sonrası | En yüksek | Neden | Hacim yine artıyor mu |", "|" + "---|" * 10]
    L += [f"| {'✅' if netg(k) > 0 else '❌'} | **{k['coin']}** | {'✅' if k['midas'] else '—'} | {gs(k['t'])} · {f(k['ilk'])} | {s(k['cikis'][0])} · {f(k['cikis'][1])} | {yz(oran(k['cikis'][1], k))} | **{yz(netg(k))}** | {yz(oran(k.get('tepe_f') or k['ilk'], k))} | {k['neden']} | {ET.durum(k)[1] + ' · ' + f(fy(k)) if ET.durum(k)[0] >= 2 else '—'} |" for k in KP_] or ["| | henüz yok |" + " |" * 8]
    h30 = [(k["coin"], k["midas"], k["k30"]["f"] / k["giris"] - 1 - 2 * M if not k["k30"]["ok"] else k["sonuc"]) for k in KL if k.get("k30") and pd.Timestamp(k["t"]) >= pd.Timestamp("2026-12-30 21:00") and (not k["k30"]["ok"] or k["sonuc"] is not None)]; mh = [x[2] for x in h30 if x[1]]
    L += ["", f"**🧪 Sınav: ⚡ hareketli coin + 30 dakika kuralı** — {len(h30)}/100 kapandı" + (f", ortalama %{100*np.mean([x[2] for x in h30]):+.2f}" if h30 else "") + (f", Midas'takiler %{100*np.mean(mh):+.2f} ({len(mh)})" if mh else "")]
    fz = [z for z in FT.values() if gn(z["t"]) == bg]
    if fz: L += ["", f"**🕯️ Hızlı mum, teyit alamadı, listeye girmedi ({len(fz)}):** " + ", ".join(f"{z['coin']} {pd.Timestamp(z['t'])+TR:%H:%M} (5 dk %{100*z['h5']:+.0f}, sonra %{100*(z['f5']/z['f0']-1):+.1f})" for z in fz)]
    L += ["", "Bütün yüzdeler ilk sinyal fiyatına göre. Masraf sonrası: alış ve satış toplam %0,40 düşülür (Midas komisyonu %0,12 + %0,12 ve fiyat farkı payı).", "", "<sub>Bütün ayrıntılar: [canli_iz_gecmis.md](canli_iz_gecmis.md) · tek sayfa: [platform.md](platform.md)</sub>"]
    W = [f"# 👣 İz geçmişi — {simdi()+TR:%d.%m.%Y %H:%M} (TR)", "", "Sade liste: [canli_iz.md](canli_iz.md) · coin başına ilk sinyal, masraf dahil. Alım listesi değildir.", ""]
    for g in sorted({gn(k["t"]) for k in KL if gn(k["t"]) <= bg}, reverse=True): x = [k for k in KL if gn(k["t"]) == g]; W += [f"## {g:%d.%m.%Y} — {len(x)} iz · " + (kn(kap(x)) if kap(x) else "kapanan yok"), ""] + BS + [sat(k) for k in reversed(x)] + [""]
    KP = kap(KL)
    if KP: W += ["## Toplam karne", ""] + [f"- {ad}: {kn(x)}" for ad, x in [("Hepsi", KP)] + [(g, [k for k in KP if k["grup"] == g]) for g in ("sessiz", "hareketli", "alpha")] + [("3+10 günlük kırılım var", [k for k in KP if k.get("kir") == 2]), ("kırılım yok", [k for k in KP if k.get("kir") in (0, 1)])] if x]
    if len(B): W += ["", "## Karne (her sinyal ayrı, araştırma için)", ""] + [f"- {ad}: {len(x)} sonuçlandı · 60 dk'da +%5 gören {(x.yuksek60>=.05).sum()} · +%10 gören {(x.yuksek60>=.1).sum()} · işlem yapılsa ortalama %{100*x.net60.mean():+.2f}" for ad, x in (("Tüm izler", B[B.guc >= 1]), ("Hafif izler (mail gitmez)", B[B.guc == 0]), ("Alpha", B[(B.grup == "alpha") & (B.guc >= 1)]), ("Sessiz coinler", B[(B.grup == "sessiz") & (B.guc >= 1)]), ("Hareketli coinler", B[(B.grup == "hareketli") & (B.guc >= 1)]), ("🔥 güçlü", B[B.guc == 2])) if len(x)]
    open(MD.replace("canli_iz.md", "canli_iz_gecmis.md"), "w").write("\n".join(W) + "\n")
    open(MD, "w").write("\n".join(L) + "\n")
def bildir(satir, bitis):
    """Günün GitHub kaydına yorum yazar → sahibine e-posta/telefon bildirimi."""
    jt, repo = os.environ.get("GH_JETON"), os.environ.get("GITHUB_REPOSITORY")
    if HT.SAHTE or not jt or not repo: print("bildirim:", satir, flush=True); return
    import requests
    try:
        U, H_, sahip = f"https://api.github.com/repos/{repo}/issues", {"Authorization": f"Bearer {jt}", "Accept": "application/vnd.github+json"}, repo.split("/")[0]; ad = f"👣 Canlı izler — {pd.Timestamp(bitis)+TR - pd.Timedelta(minutes=1):%d.%m.%Y}"
        no = next((x["number"] for x in requests.get(U, headers=H_, params={"state": "open", "per_page": 50}, timeout=20).json() if x["title"] == ad), None)
        if no is None: no = requests.post(U, headers=H_, json={"title": ad, "assignees": [sahip], "body": f"@{sahip} tespit edilen coinler buraya anlık yazılır.\n\n**Alım listesi değildir: geçmişte 100 izden yalnız birkaçı patladı.** Tüm liste ve sonuçlar: https://github.com/{repo}/blob/main/sonuc/canli_iz.md"}, timeout=20).json()["number"]
        r = requests.post(f"{U}/{no}/comments", headers=H_, json={"body": f"{satir}\n\n<sub>@{sahip} · izleme amaçlıdır, alım önerisi değildir</sub>"}, timeout=20); print("bildirim", no, r.status_code, flush=True)
    except Exception as e: print("bildirim hatası", type(e).__name__, str(e)[:100], flush=True)
def gonder():
    if HT.SAHTE: return
    subprocess.run('git add sonuc/canli_iz*; git diff --cached --quiet || (git commit -qm "Canlı iz takibi"; for i in 1 2 3; do git pull --rebase -q origin main && git push -q && break; sleep 4; done)', shell=True)
def main(tur=None):
    import hacim.etiket as ET
    ET.C.AMAP = AMAP      # -m ile çalışınca etiket modülü ayrı kopya görür; Alpha adlarını paylaş
    t0 = time.time(); bitis = pd.Timestamp(os.environ["BITIS"]); sure = float(os.environ.get("SURE", 20400)); m1 = lgb.Booster(model_file=f"{HT.OUT}/hacim_dakika_model.txt"); y2 = f"{HT.OUT}/hacim_dakika2_model.txt"; m2 = lgb.Booster(model_file=y2) if os.path.exists(y2) else m1; SK = Skor(m1, m2); print("model:", SK.surum, flush=True); m = None; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; hep = {x["symbol"] for x in Y if x["status"] == "TRADING"}
    ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; ex = ThreadPoolExecutor(16)
    for sy_ in ([] if HT.SAHTE else (A.alpha_liste(5e5, 3e5) or [])):
        ad_ = A.ALPHA_AD.get(sy_, sy_)
        if ad_ + "USDT" in AMAP or not ad_.replace("·α", "").isascii(): continue
        AMAP[ad_ + "USDT"] = sy_; ac.append(ad_); hep.add(ad_ + "USDT")
    print(A.ALPHA_NOT, flush=True); s0_ = simdi().floor("h"); S = sessizler(ex, ac); ac = [c for c in S if not (c.endswith("B") and 4 <= len(c) <= 7 and S[c].c.ffill().iloc[-1] > 5 and "·α" not in c and c not in {"ARB", "ORB", "COMB"})]; par = {c: [q for q in K.Q if c + q in hep] for c in ac}
    def doldur(sy):
        a = kl(sy, "1m", 1000)
        if a is None: return sy, None
        b = kl(sy, "1m", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return sy, pd.concat([b, a]) if b is not None else a
    aday = ac; buf = {s: d for s, d in ex.map(doldur, ["BTCUSDT"] + [c + q for c in aday for q in par[c]]) if d is not None}; son = simdi().floor("min") - DK; btc = lambda: buf["BTCUSDT"].c.asfreq("min").ffill(); print(f"{len(aday)} aday · {len(buf)} parite · {time.time()-t0:.0f} sn", flush=True)
    E = pd.read_csv(CSV) if os.path.exists(CSV) else pd.DataFrame(columns=["t", "coin", "midas", "guc", "puan", "fiyat", "d60", "giris", "yuksek60", "dusuk60", "net60"]); E["grup"] = E["grup"].fillna("sessiz") if "grup" in E else "sessiz"; E["q24"] = E["q24"] if "q24" in E else np.nan; E = E.astype({k: float for k in ("giris", "yuksek60", "dusuk60", "net60", "q24")}); es = json.load(open(ESK)) if os.path.exists(ESK) else {}
    if es.get("gun") != str(bitis.date()) or "alpha" not in es or es.get("model", "ilk") != SK.surum:
        ix = pd.date_range(son - pd.Timedelta(minutes=1980), son, freq="min"); b = btc(); G = []; eski = es if es.get("gun") == str(bitis.date()) and es.get("model", "ilk") == SK.surum else {}
        for c in aday:
            if c + "USDT" not in buf or len(buf[c + "USDT"]) < 1500: continue
            X, u = puanla(m, buf, c, par[c], ix, b, S); X = X.iloc[720:]; h = X.index.floor("h"); se = S[c].ses.reindex(h).fillna(False).values.astype(bool)
            for gr, w in (("sessiz", se), ("hareketli", ~se)):
                if w.any(): p = pd.Series(SK(X[w], gr), X.index[w]); G.append(p.groupby(p.index.floor("h")).max().to_frame("p").assign(gr="alpha" if "·α" in c else gr))
        G = pd.concat(G); gun = (1980 - 720) / 1440; es = dict(gun=str(bitis.date()), model=SK.surum)
        for gr in ("sessiz", "hareketli", "alpha"): v = G[G.gr == gr].p.sort_values(ascending=False).values; es[gr] = [max(float(v[min(int(k * gun), len(v) - 1)]), .06) if len(v) else 2. for k in (100, 20)] + [len(v)]
        es = {**es, **eski}; json.dump(es, open(ESK, "w"))
    print(es, flush=True); alarm = {(r.coin, pd.Timestamp(r.t).floor("h")) for r in E.itertuples() if r.guc >= 1}; hafif = {(r.coin, pd.Timestamp(r.t).floor("h")) for r in E.itertuples()}; OY = ESK.replace("esik", "olay"); O = [[a, pd.Timestamp(b_), y, pd.Timestamp(z) if z else None] for a, b_, y, z in json.load(open(OY))] if os.path.exists(OY) else []; snpush = 0; yk = None; ilk_tur = not os.path.exists(KART); KL = json.load(open(KART)) if os.path.exists(KART) else []; snsaat = s0_; n = 0      # S hangi saatte hesaplandıysa o; başlangıç saat değişimine denk gelirse yeniden hesaplanır
    if simdi() < bitis: bildir(ET.tablo("▶️ Takip çalışıyor", [("Başlangıç", f"{simdi()+TR:%H:%M}"), ("Bitiş", f"{bitis+TR:%H:%M}"), ("İzlenen coin", len(aday))]), bitis)
    while time.time() - t0 < sure and simdi() < bitis and (tur is None or n < tur):
        n += 1; sa = simdi().floor("h")
        if sa != snsaat: S = {**S, **sessizler(ex, ac)}; snsaat = sa
        if sum(sa in S[c].index for c in S) < .5 * len(S): print("saat listesi eksik, yenileniyor", flush=True); S = {**S, **sessizler(ex, ac)}
        bak = [c for c in ac if c in S and sa in S[c].index]; yeni = [c + q for c in bak for q in par[c] if c + q not in buf]
        for s, d in ex.map(doldur, yeni):
            if d is not None: buf[s] = d
        sy = ["BTCUSDT"] + [c + q for c in bak for q in par[c] if c + q in buf]
        for s, d in zip(sy, ex.map(lambda s: kl(s, "1m", 20 if (simdi() - buf[s].index[-1]) < 15 * DK else 1000), sy)):
            if d is not None: z = pd.concat([buf[s], d]); buf[s] = z[~z.index.duplicated(keep="last")].iloc[-2100:]
        son = simdi().floor("min") - DK; ix = pd.date_range(son - pd.Timedelta(minutes=780), son, freq="min"); b = btc(); degis = False; L, U = [], {}
        for c in bak:
            if c + "USDT" not in buf: continue
            X, u = puanla(m, buf, c, par[c], ix, b, S); L.append(X.iloc[[-1]].assign(coin=c, se=bool(S[c].ses.loc[sa]), gr="alpha" if "·α" in c else "sessiz" if S[c].ses.loc[sa] else "hareketli", q24=S[c].q24.loc[sa])); U[c] = u; g = u.c.asof(sa - DK); y = u.h[u.index >= sa].max() / g - 1 if son >= sa else 0
            if y >= .08 and not any(o[0] == c and o[1] == sa for o in O): z = [pd.Timestamp(r.t) for r in E[(E.coin == c) & (E.guc >= 1)].itertuples() if sa - pd.Timedelta(hours=1) <= pd.Timestamp(r.t)]; O.append([c, u.h[u.index >= sa].idxmax(), y, None]); O[-1][1] = sa; k = u.index[(u.index >= sa) & (u.h.values >= 1.03 * g)][0]; O[-1][3] = min([t for t in z if t < k], default=None); degis = True
        if L:
            L = pd.concat(L); L["p"] = np.where(L.se, SK(L, "sessiz"), SK(L, "hareketli")); L["e1"], L["e2"] = L.gr.map(lambda g: es[g][0]), L.gr.map(lambda g: es[g][1])
            L["o"] = 0.; z = L.assign(o=np.log(L.p.clip(1e-9, 1 - 1e-9) / (1 - L.p.clip(1e-9, 1 - 1e-9))) / np.log(L.e1.clip(upper=1 - 1e-9) / (1 - L.e1.clip(upper=1 - 1e-9)))); HF = z[(z.o >= .8) & (z.o < 1)]; z = z.nlargest(5, "o"); yk = " · ".join(f"{r.coin} {r.o:.2f}" for r in z.itertuples()) + f" ({son+TR:%H:%M})"
            YENI = []; DB = {}
            OZ = []
            def satir(r, g_):
                p = U[r.coin].c.iloc[-1]
                try: DB[r.coin] = ET.dbs(r.coin)
                except Exception as e: DB[r.coin] = None; print("dbs", r.coin, type(e).__name__, flush=True)
                no_ = iz_say(E, r.coin, son)[0]; k_ = next((k for k in reversed(KL) if k["coin"] == r.coin and (k["durum"] == "açık" or pd.Timestamp(k["t"]) > son - pd.Timedelta(hours=24))), None); ilk_ = [("İlk iz", f"{pd.Timestamp(k_['t'])+TR:%d.%m %H:%M} · {k_['ilk']:.5g} $ (ondan beri %{100*(p/k_['ilk']-1):+.1f})")] if k_ else []
                OZ.append(dict(c=r.coin, m=r.coin in HT.MIDAS, p=p, d=r.d60, h=r.h15, a=r.a15, no=no_, y=ET.dirhucre(DB[r.coin], p).split(" | ")[0]))
                h5_ = hiz5(U[r.coin], son)
                return ET.tablo(f"⏳ **{r.coin}** — {rk(no_)}, hızlı mum: HEMEN GİRME" if h5_ >= HIZ else f"{'🔔' if no_ >= 3 else '👣'} **{r.coin}** — {rk(no_)}", [*([("Uyarı", f"son 5 dakikada %{100*h5_:+.0f} yükseldi; {BEK} dakika teyit bekleniyor, sonucu ayrıca gelecek")] if h5_ >= HIZ else []), *sira(E, KL, r.coin, son, True)[1], ("Saat", f"{son+TR:%H:%M}"), ("Güç", g_), ("Tür", {"hareketli": "⚡ hareketli coin", "sessiz": "sessiz coin"}.get(r.gr, r.gr)), *ilk_, ("Midas", ET.mid(r.coin in HT.MIDAS)), ("Fiyat", f"{p:.5g} $"), ("Fiyat değişimi, son 60 dk", f"%{100*r.d60:+.1f}"), ("Hacim, son 15 dk", f"normalin {r.h15:.0f} katı"), ("Alıcı payı, son 15 dk", f"%{100*r.a15:.0f}"), *ET.dbs_sat(DB[r.coin], p)])
            for t, r in HF.iterrows():
                if (r.coin, sa) in hafif: continue
                hafif.add((r.coin, sa)); degis = True; E = pd.concat([E, pd.DataFrame([dict(t=str(t), coin=r.coin, grup=r.gr, q24=r.q24, midas=r.coin in HT.MIDAS, guc=0, puan=r.p, fiyat=U[r.coin].c.iloc[-1], d60=r.d60)])], ignore_index=True)
            for t, r in L[L.p >= L.e1].sort_values("p", ascending=False).iterrows():
                if (r.coin, sa) in alarm: continue
                alarm.add((r.coin, sa)); hafif.add((r.coin, sa)); degis = True; E = pd.concat([E, pd.DataFrame([dict(t=str(t), coin=r.coin, grup=r.gr, q24=r.q24, midas=r.coin in HT.MIDAS, guc=2 if r.p >= r.e2 else 1, puan=r.p, fiyat=U[r.coin].c.iloc[-1], d60=r.d60)])], ignore_index=True); print(f"{t+TR:%H:%M} İZ {r.coin} p={r.p:.3f}", flush=True); YENI.insert(0, satir(r, "🔥 güçlü" if r.p >= r.e2 else "iz"))
            # tekrar izler de mail gelir: kaçıncı olduğu ve ilk izden beri değişim yazılır
            if YENI: bildir(dalga(OZ, len(E[(E.guc >= 1) & (pd.to_datetime(E.t) > son - 15 * DK)])) or "\n\n".join(YENI), bitis)
        KL = kartlar(E, buf, KL); mesaj = []
        try:
            if z := btc_sok(b, son, KL): mesaj.append(z); degis = True
        except Exception as e: print("btc", type(e).__name__, str(e)[:80], flush=True)
        for k in KL:
            if k.get("hizli") and "teyit" not in k["bildirim"]:
                z = k["hizli"]; k["bildirim"].append("teyit"); degis = True; mesaj.append(ET.tablo(f"✅ **{k['coin']}** — hızlı mum teyit aldı, listeye girdi", [*sira(E, KL, k["coin"], son)[1], ("Midas", ET.mid(k["midas"])), ("İz fiyatı", f"{pd.Timestamp(z['t0'])+TR:%H:%M} · {z['f0']:.5g} $ (5 dakikada %{100*z['h5']:+.0f} yükselmişti)"), ("Listeye giriş fiyatı", f"{pd.Timestamp(k['t'])+TR:%H:%M} · {k['ilk']:.5g} $"), ("Anlamı", f"{BEK} dakika sonra fiyat hâlâ yukarıda; yine de riskli, sert dönebilir")]))
        for z in FT.values():
            if not z.get("mail"):
                z["mail"] = True; degis = True; json.dump(FT, open(FTY, "w"), ensure_ascii=False, indent=0); mesaj.append(ET.tablo(f"🕯️ **{z['coin']}** — fitil kaldı, listeye alınmadı", [*sira(E, KL, z["coin"], son)[1], ("Midas", ET.mid(z["midas"])), ("İz fiyatı", f"{pd.Timestamp(z['t'])+TR:%H:%M} · {z['f0']:.5g} $ (5 dakikada %{100*z['h5']:+.0f} yükselmişti)"), (f"{BEK} dakika sonra", f"{z['f5']:.5g} $ (%{100*(z['f5']/z['f0']-1):+.1f})")]))
        for k in KL:
            if k.get("kir") is None and k["coin"] in S:
                z = S[k["coin"]]; h_ = pd.Timestamp(k["t"]).floor("h")
                if h_ in z.index and pd.notna(z.t3[h_]) and pd.notna(z.t10[h_]): k["kir"] = int(k["ilk"] > z.t3[h_]) + int(k["ilk"] > z.t10[h_] and k["ilk"] > z.t3[h_])
        for k in KL:
            f_ = lambda x: f"{x:.5g} $"; yz_ = lambda x: f"%{100*x:+.1f}"; ort = [*sira(E, KL, k["coin"], son)[1], ("Midas", ET.mid(k["midas"])), ("İlk sinyal", f"{pd.Timestamp(k['t'])+TR:%d.%m %H:%M} · {f_(k['ilk'])}")]
            if k["tepe"] >= .10 and k["durum"] == "açık" and "kar" not in k["bildirim"]: k["bildirim"].append("kar"); mesaj.append(ET.tablo(f"💰 **{k['coin']}** — +%10 hedefi görüldü", ort + [("Şimdi", f"{f_(k['simdi_f'])} ({yz_(oran(k['simdi_f'], k))})"), ("En yüksek", f"{f_(k['tepe_f'])} ({yz_(oran(k['tepe_f'], k))})"), ("Koruma seviyesi", f_(k["seviye"]))]))
            if k["durum"] != "açık" and "cikis" not in k["bildirim"]: k["bildirim"].append("cikis"); mesaj.append(ET.tablo(f"{'💰' if 'hedef' in k['neden'] else '🚪'} **{k['coin']}** — ÇIK ({k['neden']})", ort + [("Çıkış", f"{pd.Timestamp(k['cikis'][0])+TR:%H:%M} · {f_(k['cikis'][1])}"), ("Fark", f"**{yz_(oran(k['cikis'][1], k))}**"), ("Masraf sonrası", yz_(netg(k))), ("En yüksek", f"{f_(k['tepe_f'])} ({yz_(oran(k['tepe_f'], k))}, {pd.Timestamp(k['tepe_t'])+TR:%H:%M})"), ("En düşük", f"{f_(k['dip_f'])} ({yz_(oran(k['dip_f'], k))})"), ("Sen farklı fiyattan aldıysan", "kendi alış fiyatına göre hesapla")]))
        ys = [k for k in KL if (k["durum"] == "açık" or (k["cikis"] and son - pd.Timestamp(k["cikis"][0]) < pd.Timedelta(hours=6))) and k["coin"] in S and (k.get("dbs") or {}).get("t") != str(simdi().floor("h")) and time.time() - k.get("dene", 0) > 300][:60]      # DBS seviyeleri saatte bir yenilenir
        def dbs_(k):
            try: return ET.dbs(k["coin"])
            except Exception as e: print("dbs", k["coin"], type(e).__name__, flush=True); return {**(k.get("dbs") or dict(dir={}, mg=None)), "t": str(simdi().floor("h"))}
        for k, v in zip(ys, ex.map(dbs_, ys)):
            if not v["dir"] and "·α" in k["coin"]: v = {**(k.get("dbs") or v), "t": ""}; k["dene"] = time.time()      # Alpha kaynağı yoğunken boş dönebiliyor: 5 dk sonra yeniden
            k["dbs"] = v; degis = True
        for k in [k for k in KL if "yapi" not in k and pd.Timestamp(k["t"]) > son - pd.Timedelta(hours=1)][:6]:
            try:
                y_ = ET.yapi(k["coin"], k["t"], k["ilk"])
                if any(y_.values()) or pd.Timestamp(k["t"]) < son - pd.Timedelta(minutes=50): k["yapi"] = y_; degis = True
            except Exception as e: k["yapi"] = None; print("etiket", k["coin"], type(e).__name__, flush=True)
        for k in KL:
            if k.get("kal") is None and son - pd.Timedelta(hours=30) < pd.Timestamp(k["t"]) <= son - 31 * DK and k["coin"] + "USDT" in buf: k["kal"] = ET.kal(k, buf[k["coin"] + "USDT"]); degis |= k["kal"] is not None
        for k in KL:      # sinyalden sonra hacim ivmesi (IVME-v1): 3. ve 5. dakika
            v = k.get("ivme") or {}; t_ = pd.Timestamp(k["t"])
            if "5" in v or t_ < son - pd.Timedelta(hours=20) or k["coin"] + "USDT" not in buf: continue
            u_ = buf[k["coin"] + "USDT"]; u_ = u_[u_.index <= son]
            for D_ in (3, 5):
                if str(D_) not in v and son >= t_ + D_ * DK:
                    try: z_ = ET.ivme(k, u_.reindex(u_.index.union([son])).assign(c=lambda x: x.c.ffill(), qv=lambda x: x.qv.fillna(0)), D_)
                    except Exception as e: z_ = None; print("ivme", k["coin"], type(e).__name__, flush=True)
                    if z_: v[str(D_)] = z_; k["ivme"] = v; degis = True
        ez = E[(E.guc >= 1) & (pd.to_datetime(E.t) > son - 121 * DK)] if len(E) else E
        for k in {k["coin"]: k for k in KL}.values():      # hacim artmaya devam ettikçe uyarı: coinin EN SON izine bağlı, o izden sonraki 2 saat
            q_ = ez[ez.coin == k["coin"]] if len(ez) else ez
            if not len(q_) or k["coin"] + "USDT" not in buf: continue
            q_ = q_.iloc[-1]; t_ = pd.Timestamp(q_.t); iz_ = str(t_); u_ = buf[k["coin"] + "USDT"]; u_ = u_[u_.index <= son]; es_ = [u for u in k.get("uyari") or [] if (u.get("iz") or k["t"]) == iz_]; kk = dict(coin=k["coin"], t=iz_, ilk=float(q_.fiyat), uyari=es_, **(k.get("tb") or {}).get(iz_, {}))
            try: x_ = ET.tekrar_bak(kk, u_, son)
            except Exception as e: x_ = None; print("tekrar", k["coin"], type(e).__name__, flush=True)
            if "taban_al" in kk: k["tb"] = {iz_: dict(taban=kk["taban"], taban_al=kk["taban_al"])}
            if not x_: continue
            x_.update(iz=iz_, s=str(son), no=iz_say(E, k["coin"], son)[0] - 1); k["uyari"] = (k.get("uyari") or []) + [x_]; degis = True; et_, sr_ = sira(E, KL, k["coin"], son)
            mesaj.append(ET.tablo(f"{'🔔' if x_['no'] >= 3 else ''}{'🚀🚀' if x_['kat'] >= 100 else '🚀'} **{k['coin']}** — {et_}", [*sr_, ("Midas", ET.mid(k["midas"])), ("Şimdi", f"{x_['f']:.5g} $"), ("Son ize göre", f"%{100*x_['g']:+.1f} ({t_+TR:%H:%M} · {kk['ilk']:.5g} $, {x_['dk']} dk önce)")] + ([("İlk ize göre", f"%{100*oran(x_['f'], k):+.1f} ({pd.Timestamp(k['t'])+TR:%d.%m %H:%M} · {k['ilk']:.5g} $)")] if iz_ != k["t"] else []) + ([("Önceki hacim uyarısı", f"{es_[-1]['f']:.5g} $")] if es_ else []) + [("Hacim, son 5 dk", f"son iz anının {x_['r']:.1f} katı, normalin {x_['kat']:.0f} katı"), ("Alış hacmi", ET.alici(x_)), ("Alıcı payı", f"%{100*x_['al']:.0f}"), *ET.dbs_sat(k.get("dbs"), x_["f"]), ("Takip kartı", "açık" if k["durum"] == "açık" else "kapandı, hacim hâlâ geliyor")]))
        for k in KL:      # HAREKETLI-30DK-v1: ilk 30 dakikada +%1 görmeyen hareketli coin
            t_ = pd.Timestamp(k["t"])
            if k["grup"] != "hareketli" or "k30" in k or not k["giris"] or son < t_ + 31 * DK or t_ < son - pd.Timedelta(hours=30) or k["coin"] + "USDT" not in buf: continue
            u_ = buf[k["coin"] + "USDT"]; a_ = u_[(u_.index > t_) & (u_.index <= t_ + 30 * DK)]
            if not len(a_) or u_.index[0] > t_: continue
            sn_ = pd.Timestamp(k["cikis"][0]) if k["cikis"] else None; oy = bool(a_.h.max() >= 1.01 * k["giris"]) or bool(sn_ is not None and sn_ <= t_ + 30 * DK); k["k30"] = dict(ok=oy, f=float(u_.c.asof(t_ + 30 * DK))); degis = True
            if not oy and son <= t_ + 40 * DK and k["durum"] == "açık": mesaj.append(ET.tablo(f"⏳ **{k['coin']}** — 30 dakikada kıpırdamadı", [("Midas", ET.mid(k["midas"])), ("İlk sinyal", f"{t_+TR:%H:%M} · {k['ilk']:.5g} $"), ("Şimdi", f"{k['k30']['f']:.5g} $ (%{100*oran(k['k30']['f'], k):+.1f})"), ("Anlamı", "Sinyal çalışmadı; girdiysen çıkmayı düşün"), ("Not", "sınavdaki kural, takip kartı açık kalır")]))
        on_ = {k["coin"] for k in KL if ET.durum(k)[0] >= 2}
        for k in KL:      # şu anki hacim: her dakika; aktif listeyi sıralar, 🚀🚀 olunca haber verir
            if k["coin"] + "USDT" not in buf or (k["durum"] != "açık" and pd.Timestamp(k["t"]) < son - pd.Timedelta(hours=26)): k.pop("canli", None); continue
            u_ = buf[k["coin"] + "USDT"]
            try: k["canli"] = h_ = ET.canli_hacim(u_[u_.index <= son], son)
            except Exception as e: k.pop("canli", None); print("canli", k["coin"], type(e).__name__, flush=True); continue
            cu = k.get("cu") or []
            if (k["durum"] == "açık" or (k["cikis"] and h_["f"] >= 1.03 * k["cikis"][1])) and son > pd.Timestamp(k["t"]) + 120 * DK and h_["x"] >= 10 and h_["v"] >= 1500 and h_["d"] > 0 and h_["f"] > k["ilk"] and len(cu) < 4 and (not cu or (son - pd.Timestamp(cu[-1]["s"]) >= 20 * DK and h_["f"] > cu[-1]["f"])):
                h_["iz"] = str(max([pd.Timestamp(k["t"])] + iz_say(E, k["coin"], son)[1])); k["cu"] = cu + [h_]; mesaj.append(ET.tablo(f"🚀🚀 **{k['coin']}** — {sira(E, KL, k['coin'], son)[0]}, hacim patladı", [*sira(E, KL, k["coin"], son)[1], ("Midas", ET.mid(k["midas"])), ("İlk sinyal", f"{pd.Timestamp(k['t'])+TR:%d.%m %H:%M} · {k['ilk']:.5g} $"), ("Şimdi", f"{h_['f']:.5g} $ (%{100*(h_['f']/k['ilk']-1):+.1f})"), ("Fiyat, son 5 dk", f"%{100*h_['d']:+.1f}"), ("Hacim, son 5 dk", f"önceki 1 saatin {h_['x']:.0f} katı"), ("Alıcı payı", "veri yok" if h_["al"] is None else f"%{100*h_['al']:.0f}"), *ET.dbs_sat(k.get("dbs"), h_["f"]), ("Takip kartı", "açık" if k["durum"] == "açık" else f"kapandı (%{100*netg(k):+.1f}), coin hâlâ yükseliyor")]))
        if n % 3 == 0 or {k["coin"] for k in KL if ET.durum(k)[0] >= 2} - on_: degis = True      # sayfa en geç 3 dakikada bir, yeni 🚀 gelince hemen yenilenir
        json.dump(KL, open(KART, "w"), ensure_ascii=False, indent=0)
        if mesaj: degis = True
        if mesaj and not ilk_tur: bildir("\n\n".join(mesaj), bitis)
        ilk_tur = False
        if n % 10 == 1: E = sonuc(E); degis = True; print(f"{simdi()+TR:%H:%M:%S} tur {n} · {len(bak)} coin · alarm {len(E)}", flush=True)
        if degis: yaz(E, O, len(bak), es, yk); json.dump([[a, str(b_), float(y), str(z) if z is not None else None] for a, b_, y, z in O], open(OY, "w"))
        if degis and time.time() - snpush > 60 or n == 1: gonder(); snpush = time.time()
        if tur is None: time.sleep(max(1, 64 - simdi().second - simdi().microsecond / 1e6 if simdi().second > 4 else 1))
    E = sonuc(E); yaz(E, O, 0 if not n else len(bak), es, None); gonder()
if __name__ == "__main__": main()
