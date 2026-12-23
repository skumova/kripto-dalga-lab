# ML canlı sınavı: kaydedilmiş listeler gerçek işlem kurallarıyla, Binance mumlarından ölçülür (listeden düşen coin de takip edilir). Kural: spec_ogrenme.json
import os, json, time, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
from gil.ozellik import atr
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = json.load(open(f"{KOK}/spec_ogrenme.json", encoding="utf-8"))["canli_sinav"]; I, G = S["islem"], S["gecme"]
API = "https://data-api.binance.vision/api/v3/klines"; LIS = ["evren", "ml_ilk5", "ml_son5", "plan_4H", "alt_4H_sakin_hacim"]; KY = f"{KOK}/sonuc/ml_sinav_kayit.csv"; SURE = pd.Timedelta(hours=I["sure_saat"])

def mum(sym, iv, bas):
    out, st = [], int(bas.timestamp() * 1000)
    while True:
        for k in range(4):
            try:
                x = requests.get(API, params=dict(symbol=sym, interval=iv, startTime=st, limit=1000), timeout=30)
                if x.status_code == 200: break
                if x.status_code == 400: return None
            except Exception: pass
            time.sleep(1 + 2 * k)
        else: return None
        j = x.json(); out += j
        if len(j) < 1000: break
        st = j[-1][0] + 1
    if not out: return None
    d = pd.DataFrame(out).iloc[:, :7].astype(float); d.columns = ["t", "o", "h", "l", "c", "v", "ct"]; d = d[d.ct < time.time() * 1000]
    d.index = pd.to_datetime(d.t.astype("int64"), unit="ms"); return d

def olc(g, m15, m4):
    a4 = atr(m4.h, m4.l, m4.c); a4.index = pd.to_datetime(m4.ct.astype("int64") + 1, unit="ms"); R = []
    for r in g.itertuples():
        a = a4[a4.index <= r.t]; w = m15[(m15.index >= r.t) & (m15.index < r.t + SURE)]
        if not len(a) or pd.isna(a.iloc[-1]) or len(w) < 4 * I["sure_saat"] * 0.95: R.append((np.nan, np.nan, np.nan)); continue
        e = r.fiyat; k = I["stop_atr4"] * a.iloc[-1]; rp = k / e; s, h = (w.l.values <= e - k), (w.h.values >= e + I["hedef_r"] * k)
        si, hi = (s.argmax() if s.any() else 9999), (h.argmax() if h.any() else 9999)
        x = -1.0 if si < 9999 and si <= hi else I["hedef_r"] if hi < 9999 else (w.c.iloc[-1] - e) / k
        R.append((x - I["maliyet"] / rp, rp, w.c.iloc[: 4 * 24].iloc[-1] / e - 1))
    return pd.DataFrame(R, columns=["R", "risk", "g24"], index=g.index)

def main():
    L = pd.read_csv(f"{KOK}/sonuc/liste_log.csv"); L["t"] = pd.to_datetime(L.zaman_utc); L = L[L.liste.isin(LIS) & (L.t >= S["bas"]) & ~L.coin.str.contains("·") & (L.coin != "BTC")]
    ml = L[L.liste == "ml_ilk5"].t.unique(); L = L[L.t.isin(ml)]                               # yalnız ML'in de çalıştığı taramalar
    ilk = L.drop_duplicates("t").assign(d=lambda x: x.t.dt.floor("4h")).sort_values("t").drop_duplicates("d").t; L = L[L.t.isin(ilk)]
    L = L[L.t + SURE + pd.Timedelta(minutes=20) < pd.Timestamp.now("UTC").tz_localize(None)]
    eski = pd.read_csv(KY, parse_dates=["t"]) if os.path.exists(KY) else pd.DataFrame(columns=["t", "coin", "fiyat", "R", "risk", "g24", "listeler"])
    A = L.groupby(["t", "coin"]).agg(fiyat=("fiyat", "first"), listeler=("liste", lambda x: "|".join(sorted(set(x))))).reset_index()
    y = A.merge(eski[["t", "coin"]], on=["t", "coin"], how="left", indicator=True); y = y[y._merge == "left_only"].drop(columns="_merge")
    def f(c):
        g = y[y.coin == c]; m = mum(c + "USDT", "15m", g.t.min()); q = mum(c + "USDT", "4h", g.t.min() - pd.Timedelta(days=25))
        return g.assign(R=np.nan, risk=np.nan, g24=np.nan) if m is None or q is None else pd.concat([g, olc(g, m, q)], axis=1)
    with ThreadPoolExecutor(8) as ex: yeni = list(ex.map(f, y.coin.unique()))
    D = pd.concat([x for x in [eski, *yeni] if len(x)]) if len(eski) or yeni else eski
    if not len(D): print("henüz 48 saati dolan tarama yok"); return
    D = D.sort_values(["t", "coin"]); D.to_csv(KY, index=False); D["gun"] = D.t.dt.date
    ic = lambda l: D[D.listeler.str.split("|").map(lambda v: l in v)]
    kap = ic("ml_ilk5").R.notna().mean(); V = {l: ic(l).query("risk >= @I['min_risk_pct']") for l in LIS}
    ev = V["evren"].groupby("t").R.mean(); fk = {l: (v.groupby("t").R.mean() - ev).dropna() for l, v in V.items()}; gn = fk["ml_ilk5"].groupby(fk["ml_ilk5"].index.date).mean()
    net = V["ml_ilk5"].groupby("t").R.mean().mean(); fark = fk["ml_ilk5"].mean(); gec = dict(gun=len(gn) >= G["min_gun"], kapsama=kap >= G["min_kapsama"], fark=fark > G["fark_R"], poz=(gn > 0).mean() >= G["poz_gun"], net=net > G["net_R"], kural=fark > fk["plan_4H"].mean())
    bitti = pd.Timestamp.now("UTC").tz_localize(None) >= pd.Timestamp(S["karar_gunu"]) and gec["gun"]
    kr = ("✅ GEÇTİ" if all(gec.values()) else "🟡 Sadece sıralama yardımcısı" if gec["fark"] and gec["poz"] else "❌ GEÇEMEDİ") if bitti else f"⏳ Sınav sürüyor ({len(gn)}/{G['min_gun']} gün); karar {S['karar_gunu']}"
    f3 = lambda v: "—" if pd.isna(v) else f"{v:+.3f}R"; ad = dict(ml_ilk5="**ML ilk 5**", plan_4H="4 saatlik plan", alt_4H_sakin_hacim="4 saatlik plan ⭐", evren="Tüm coinler", ml_son5="ML son 5 (kötü çıkması beklenir)")
    M = ["# ML canlı sınavı", "", f"**{kr}**", "", f"Kayıtlı fiyattan alım, stop 1,5×ATR (4 saatlik), hedef 2R, en çok 48 saat, %0,3 maliyet. ML kapsaması %{100*kap:.0f}.", "", "| Liste | İşlem | Kazanan | İşlem başı net | Evrene göre fark |", "|---|---|---|---|---|"]
    M += [f"| {ad[l]} | {len(V[l].dropna(subset=['R']))} | %{100*(V[l].R.dropna() > 0).mean():.0f} | {f3(V[l].groupby('t').R.mean().mean())} | {'—' if l == 'evren' else f3(fk[l].mean())} |" for l in ad]
    M += ["", "Günlük ML farkı: " + " · ".join(f"{k:%d.%m} {v:+.2f}" for k, v in gn.items()), "", "<sub>Yatırım tavsiyesi değildir.</sub>"]
    open(f"{KOK}/sonuc/ml_sinav_rapor.md", "w").write("\n".join(M)); print("\n".join(M))

if __name__ == "__main__": main()
