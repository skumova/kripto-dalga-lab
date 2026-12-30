# TEK-PLATFORM-v1 etiketleri: direnç / magicma / hacim sürüyor mu. python -m hacim.etiket → geçmiş kartları etiketler, karşılaştırır
import json, os, numpy as np, pandas as pd
import hacim.test as HT, hacim.canli_iz as C
from hacim.dbs import ref
BAS = pd.Timestamp("2026-12-30 08:00")
def direnc(g, p):
    """Son KAPANMIŞ mumlardan direnç; g'nin son mumu kapanmamış sayılır."""
    if g is None or len(g) < 37: return None
    rh = ref(g.iloc[:-1])[0].iloc[-1]; return None if not np.isfinite(rh) else [float(rh), float(rh / p - 1)]
def yapi(c, t, p):
    """Sinyal anında (UTC t, fiyat p) grafik yapısı; t sonrası veri kullanılmaz."""
    e = int(pd.Timestamp(t).timestamp() * 1000); g, f = C.kl(c + "USDT", "1d", 200, endTime=e), C.kl(c + "USDT", "4h", 300, endTime=e); r = dict(gd=direnc(g, p), fd=direnc(f, p), mg=None)
    if g is not None and len(g) >= 134: q = np.r_[g.c.values[:-1], p]; m = q[-121:].mean(), q[-134:].mean(); r["mg"] = [float(min(m)), float(max(m))]
    return r
def ivme(k, u, D):
    """Sinyalden sonraki D dakikada hacim ivmesi (IVME-v1 ölçüsü): r = sonraki / sinyal anı, kat = normale göre."""
    t = pd.Timestamp(k["t"]); b = u[(u.index >= t - 725 * C.DK) & (u.index <= t - 5 * C.DK)].qv
    if u.index[0] > t - 180 * C.DK or u.index[-1] < t + D * C.DK or not len(b): return None
    nb = min(720, (t - 5 * C.DK - max(u.index[0], t - 725 * C.DK)) / C.DK); a = u[(u.index > t) & (u.index <= t + D * C.DK)]; s0 = u[(u.index > t - 3 * C.DK) & (u.index <= t)].qv.sum() / 3; c0 = u.c.asof(t); f = u.c.asof(t + D * C.DK); v = a.qv.sum() / D
    return dict(r=float(v / max(s0, 1e-9)), kat=float(v / max(b.sum() / nb, 1e-9)), ust=bool(f > c0), f=float(f), g=float(f / k["ilk"] - 1))
def tablo(bas, sat):
    """Mail kartı: coin başına başlık + iki sütunlu tablo (telefonda da hücreler karışmaz)."""
    return f"### {bas}\n\n| Bilgi | Değer |\n|:---|:---|\n" + "\n".join(f"| {a} | {str(b).replace('|', '/')} |" for a, b in sat)
def dbs_sat(D, p):
    a, b = dirhucre(D, p).split(" | "); return [("Önündeki ilk direnç", a), ("Geçtiği dirençler", b), ("Magicma", mghucre(D, p))]
mid = lambda x: "✅ var" if x else "❌ yok"
def alici(x):
    """Alış hacmi: ALICI-v1'de en ayırt edici ölçü (alış hacmi >=4 kat)."""
    if x.get("ral") is None: return "veri yok"
    return f"{'🟢 güçlü' if x['ral'] >= 4 else '🟡 orta' if x['ral'] >= 2 else '🔴 zayıf'}: sinyal anının {x['ral']:.1f} katı"
def canli_hacim(u, son):
    """ŞU ANKİ hacim: son 5 dakikanın dakika ortalaması / ondan önceki 60 dakikanın ortalaması. Gösterim ve sıralama ölçüsüdür, alım kuralı değildir."""
    x = u[(u.index > son - 65 * C.DK) & (u.index <= son)]; y = x[x.index > son - 5 * C.DK]; z = x[x.index <= son - 5 * C.DK]; v = float(y.qv.sum() / 5); n = float(z.qv.sum() / 60); f0, f1 = u.c.asof(son - 5 * C.DK), u.c.asof(son)
    return dict(x=v / max(n, 50.), v=v, al=float(y.tbq.fillna(0).sum() / y.qv.sum()) if y.qv.sum() > 0 else None, d=float(f1 / f0 - 1) if f0 == f0 and f0 else 0., f=float(f1), s=str(son))
def durum(k):
    """(sıra, etiket): 3 = 🚀🚀, 2 = 🚀, 1 = 🔴 hacim satışla artıyor, 0 = diğer"""
    h = k.get("canli")
    if not h: return 0, "—"
    b = h["x"] >= 3 and h["v"] >= 300
    if b and h["d"] > 0: return (3, f"🚀🚀 ×{h['x']:.0f}") if h["x"] >= 10 else (2, f"🚀 ×{h['x']:.1f}")
    return (1, f"🔴 ×{h['x']:.1f} fiyat düşüyor") if b and h["d"] < 0 else (0, f"×{h['x']:.1f}")
def tekrar_bak(k, u, son):
    """Sinyalden sonraki 3-120 dakikada her dakika: son 5 dakikanın hacmi sinyal anının >=2 katı (ya da >=1 katı ve normalin >=100 katı) ve fiyat sinyalin üstündeyse kayıt döner.
    Aynı coinde yeni kayıt: son uyarıdan >=5 dk sonra, hacim en az son uyarıdaki kadar ve fiyat daha yüksekse. En çok 6."""
    t = pd.Timestamp(k["t"]); m = int((son - t) / C.DK); L = k.get("uyari") or []
    if m < 3 or m > 120 or len(L) >= 6: return None
    if "taban" not in k:
        b = u[(u.index >= t - 725 * C.DK) & (u.index <= t - 5 * C.DK)].qv
        if not len(b) or u.index[0] > t - 180 * C.DK: return None
        k["taban"] = [float(b.sum() / min(720, (t - 5 * C.DK - max(u.index[0], t - 725 * C.DK)) / C.DK)), float(u[(u.index > t - 3 * C.DK) & (u.index <= t)].qv.sum() / 3)]
    if "taban_al" not in k: k["taban_al"] = float(u[(u.index > t - 3 * C.DK) & (u.index <= t)].tbq.fillna(0).sum() / 3)
    w = min(5, m); v = float(u[(u.index > son - w * C.DK) & (u.index <= son)].qv.sum() / w); r_, kt = v / max(k["taban"][1], 1e-9), v / max(k["taban"][0], 1e-9); f = float(u.c.asof(son))
    if not (f > k["ilk"] and (r_ >= 2 or (r_ >= 1 and kt >= 100))): return None
    if L and not (m - L[-1]["dk"] >= 5 and v >= L[-1]["v"] and f > L[-1]["f"]): return None
    ta = float(u[(u.index > son - w * C.DK) & (u.index <= son)].tbq.fillna(0).sum() / w)
    return dict(dk=m, v=v, r=r_, kat=kt, f=f, g=f / k["ilk"] - 1, al=ta / max(v, 1e-9), ral=ta / k["taban_al"] if k["taban_al"] > 0 else None)
def roket(k):
    """2 = devasa, 1 = ivmeli, 0 = yok"""
    v = k.get("ivme") or {}; dv = lambda x: x and x["ust"] and x["r"] >= 1 and x["kat"] >= 100; b = v.get("5")
    return 2 if dv(v.get("3")) or dv(b) else 1 if b and b["ust"] and b["r"] >= 2 else 0
def ivh(k):
    v = k.get("ivme") or {}; x = v.get("5") or v.get("3")
    if not x: return "bekleniyor" if pd.Timestamp(k["t"]) > C.simdi() - 10 * C.DK else "—"
    q = roket(k); return ("🚀🚀 devasa" if q == 2 else "🚀 ivmeli" if q else "sürüyor" if x["r"] >= 1 else "azalıyor" if x["r"] >= .3 else "⚠️ sönüyor") + f" ×{x['r']:.1f}"
ZD = (("1 saatlik", "1h"), ("4 saatlik", "4h"), ("12 saatlik", "12h"), ("günlük", "1d"))
def dbs(c):
    """Şu anki DBS seviyeleri: dört zaman diliminin direnci (son kapanmış yukarı kesişim mumunun tepesi) ve magicma."""
    r = dict(t=str(C.simdi().floor("h")), dir={}, mg=None)
    for ad, iv in ZD:
        try: g = C.kl(c + "USDT", iv, 300)
        except Exception: g = None
        x = direnc(g, 1.0)
        if x: r["dir"][ad] = x[0]
        if iv == "1d" and g is not None and len(g) >= 134: m = g.c.iloc[-121:].mean(), g.c.iloc[-134:].mean(); r["mg"] = [float(min(m)), float(max(m))]
    return r
yz1 = lambda x: f"%{100*x:.1f}" if x < .1 else f"%{100*x:.0f}"
def dirhucre(D, p):
    """Önündeki ilk direnç (hangi zaman dilimi, fiyat, uzaklık) | geçtikleri"""
    if not D or not D["dir"]: return "veri kısa | —"
    u = sorted((v, k) for k, v in D["dir"].items() if v >= p); g = [k for k, v in D["dir"].items() if v < p]; ks = lambda k: k.replace(" saatlik", "s")
    if not u: return "✅ önü açık | " + ", ".join(ks(k) for k in g)
    v, k = u[0]; m = D["mg"]; hd = [(a, b) for a, b in u if b in ("4 saatlik", "günlük") and a / p - 1 <= .03]; ye = any(m and m[0] * .9 <= a <= m[1] * 1.1 for a, _ in hd)
    return ("🎯 " if ye else "🟡 " if v / p - 1 <= .03 else "") + f"**{k}** {v:.5g} ({yz1(v/p-1)} yukarıda)" + (f", sonra {u[1][1]} ({yz1(u[1][0]/p-1)})" if len(u) > 1 else "") + " | " + (", ".join(ks(x) for x in g) or "yok")
def mghucre(D, p):
    m = D and D["mg"]
    return "veri kısa" if not m else f"⬆️ üstünde, {yz1(1-m[1]/p)} altta destek" if p > m[1] else "tam içinde" if p >= m[0] else f"⬇️ altında, {yz1(m[0]/p-1)} yukarıda engel"
def uyum(k):
    y = k.get("yapi")
    if not y: return None
    p = k["ilk"]; return int(bool(y["gd"] and p > y["gd"][0])) + int(bool(y["fd"] and p > y["fd"][0])) + int(bool(y["mg"] and p > y["mg"][1])) + int(k.get("kir") == 2)
def kal(k, u):
    t = pd.Timestamp(k["t"]); a, b = u[(u.index > t - 15 * C.DK) & (u.index <= t)].qv, u[(u.index > t) & (u.index <= t + 30 * C.DK)].qv
    return None if len(a) < 5 or a.sum() <= 0 or u.index[-1] < t + 30 * C.DK else float(b.sum() / 30 / (a.sum() / 15))
yer = lambda d: "?" if not d else "✅ kırık" if d[1] < 0 else f"🟡 %{100*d[1]:.1f} üstte" if d[1] <= .03 else f"%{100*d[1]:.0f} üstte"
def mgy(k):
    m = (k.get("yapi") or {}).get("mg"); p = k["ilk"]
    return "veri kısa" if not m else "✅ üstünde" if p > m[1] else "içinde" if p >= m[0] else f"altında (%{100*(m[0]/p-1):.0f})"
hcm = lambda k: ("bekleniyor" if pd.Timestamp(k["t"]) > C.simdi() - 35 * C.DK else "—") if k.get("kal") is None else f"{'✅ sürüyor' if k['kal'] >= 1 else '⚠️ sönüyor' if k['kal'] < .5 else 'azaldı'} (×{k['kal']:.1f})"
def hucre(k):
    y = k.get("yapi"); return "| ? | ? | ? | ? | ? " if not y else f"| **{uyum(k)}/4** | {yer(y['gd'])} | {yer(y['fd'])} | {mgy(k)} | {hcm(k)} "
def ozet(x):
    n = [k["sonuc"] for k in x]; b = {}
    for k in x: b[k["coin"]] = b.get(k["coin"], 0) + k["sonuc"]
    en = sorted(b, key=lambda c: -b[c])[:3]; d = [k["sonuc"] for k in x if k["coin"] not in en]
    return f"{len(x)} | %{100*np.mean([v > 0 for v in n]):.0f} | %{100*np.mean([k['tepe'] >= .1 for k in x]):.0f} | %{100*np.mean(n):+.2f} | {'%%%+.2f' % (100*np.mean(d)) if d else '—'}" if x else "0 | — | — | — | —"
def karsilastir(KL):
    K = [k for k in KL if k["durum"] != "açık" and k["sonuc"] is not None and k.get("yapi")]; L = []
    for ad, X in (("Geriye dönük bakış (28.12'den beri, bilgi)", [k for k in K if pd.Timestamp(k["t"]) < BAS]), ("İLERİ SINAV (30.12 11:00 TR'den sonra; her iki yanda 60 kapanmış kart gerekir)", [k for k in K if pd.Timestamp(k["t"]) >= BAS])):
        L += [f"### {ad}", "", "| Etiket | Kapanan | Artıda | +%10 gören | Ortalama (masraf dahil) | En iyi 3 coin hariç |", "|---|---|---|---|---|---|"]; y = lambda k, a: bool(k["yapi"][a] and k["yapi"][a][1] < 0); U = lambda k: bool(k["yapi"]["mg"] and k["ilk"] > k["yapi"]["mg"][1])
        for s, f in (("**Uyum 3-4**", lambda k: uyum(k) >= 3), ("**Uyum 0-2**", lambda k: uyum(k) < 3), ("günlük direnç kırık", lambda k: y(k, "gd")), ("günlük direnç üstte", lambda k: k["yapi"]["gd"] and not y(k, "gd")), ("4 saatlik direnç kırık", lambda k: y(k, "fd")), ("4 saatlik direnç üstte", lambda k: k["yapi"]["fd"] and not y(k, "fd")), ("magicma üstünde", U), ("magicma altında", lambda k: k["yapi"]["mg"] and not U(k)), ("hacim sürüyor (≥1)", lambda k: k.get("kal") is not None and k["kal"] >= 1), ("hacim sönüyor (<0,5)", lambda k: k.get("kal") is not None and k["kal"] < .5)): L.append(f"| {s} | {ozet([k for k in X if f(k)])} |")
        L.append("")
    return L
def main():
    from concurrent.futures import ThreadPoolExecutor
    import anlik as A
    if os.environ.get("ETIKET_ALPHA", "1") == "1":
        for s in (A.alpha_liste(0, 0) or []): C.AMAP.setdefault(A.ALPHA_AD.get(s, s) + "USDT", s)
    KL = json.load(open(C.KART)); G = f"{HT.OUT}/etiket_gecmis.json"; ES = json.load(open(G)) if os.path.exists(G) else {}
    def f(k):
        a = f"{k['coin']}|{k['t']}"
        if a in ES or k.get("yapi"): return a, None
        if "·α" in k["coin"] and k["coin"] + "USDT" not in C.AMAP: return a, None
        try:
            t = pd.Timestamp(k["t"]); u = C.kl(k["coin"] + "USDT", "1m", 60, startTime=int((t - 15 * C.DK).timestamp() * 1000)); y = yapi(k["coin"], t, k["ilk"]); return a, dict(yapi=y, kal=kal(k, u) if u is not None and len(u) else None)
        except Exception as e: print(a, type(e).__name__, e); return a, None
    with ThreadPoolExecutor(8) as ex: ES.update({a: v for a, v in ex.map(f, KL) if v})
    json.dump(ES, open(G, "w"), ensure_ascii=False); KL = [{**k, **{q: v for q, v in ES.get(f"{k['coin']}|{k['t']}", {}).items() if k.get(q) is None}} for k in KL]
    L = ["# 🧪 Etiket sınavı: direnç, magicma, hacim canlı izde işe yarıyor mu?", "", f"{C.simdi()+C.TR:%d.%m.%Y %H:%M} (TR) · {sum(bool(k.get('yapi')) for k in KL)}/{len(KL)} kart etiketli", ""] + karsilastir(KL); print("\n".join(L)); open(f"{HT.OUT}/etiket_rapor.md", "w").write("\n".join(L) + "\n")
if __name__ == "__main__": main()
