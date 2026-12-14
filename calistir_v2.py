# KDL-v2 (vadeli fonlama verisi): python calistir_v2.py gelistirme | sakli_sinav
import os, sys, json, time, hashlib, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab.motor import SPEC, KOK, RNG, ozellikler, btc_rejim, islemler, islem, degerlendir, bh, ozet, portfoy
from calistir import veri, sat, BAS, f, SONUC

V2_YOL = os.path.join(KOK, "spec_v2.json"); V2 = json.load(open(V2_YOL, encoding="utf-8"))
V2_HASH = hashlib.sha256(open(V2_YOL, "rb").read() + open(os.path.join(KOK, "spec.json"), "rb").read()).hexdigest()[:12]
HIP = list(V2["hipotezler"]); D = SPEC["donemler"]

def fonlama(G):
    if os.environ.get("KDL_SAHTE"):
        rng = np.random.default_rng(5); c = G["c"]
        return pd.DataFrame(rng.normal(0.00003, 0.0004, c.shape), index=c.index, columns=c.columns).where(c.notna())
    from lab.vadeli import fonlama_paneli
    return fonlama_paneli(set(G["c"].columns)).reindex(G["c"].index)

def hazirla(G):
    F = ozellikler(G); FN = fonlama(G).reindex(columns=G["c"].columns)
    n = V2["fonlama_pencere_gun"]; fon = FN.rolling(n, min_periods=n).sum()
    ev = F["evren"]; m = ev & fon.notna(); c = G["c"]; S = {}
    H = V2["hipotezler"]["H4_FUNDING_NEGATIF"]
    S["H4_FUNDING_NEGATIF"] = m & (fon.where(m).rank(axis=1, pct=True) <= H["alt_dilim"]) & (fon < 0)
    H = V2["hipotezler"]["H5_SPOT_LIDERLI"]; r7 = c / c.shift(H["getiri_pencere"]) - 1
    med = fon.where(m).median(axis=1)
    S["H5_SPOT_LIDERLI"] = m & (r7.where(m).rank(axis=1, pct=True) >= H["ust_dilim"]) & (fon.lt(med, axis=0))
    S = {k: v.fillna(False).astype(bool) for k, v in S.items()}
    H = V2["hipotezler"]["H6_PIYASA_FUNDING"]
    pm = fon.where(m).median(axis=1); say = m.sum(axis=1)
    gun_sinyal = (pm < 0) & (say >= H["min_fonlamali_coin"])
    med30 = G["qv"].rolling(30, min_periods=20).median()
    sepet = med30.where(ev).rank(axis=1, ascending=False) <= H["sepet_n"]
    kapsam = {"fonlamali_coin_gun_ort": float(say.mean()), "H6_sinyal_gun": int(gun_sinyal.sum())}
    return F, S, gun_sinyal, sepet, kapsam

def sepet_R(G, F, sepet, d, X):
    O, Hh, L, C = (G[k].values for k in ("o", "h", "l", "c")); A = F["atr"].values; ks = np.where(sepet.values[d])[0]
    rr = [x for k in ks if (x := islem(O[:, k], Hh[:, k], L[:, k], C[:, k], d + 1, X["stop_atr"], A[d, k], X)) is not None]
    if len(rr) < 5: return None
    return float(np.mean([x[0] for x in rr])), max(x[2] for x in rr)

def h6_islemler(G, F, gun_sinyal, sepet, bas, bit):
    X = V2["hipotezler"]["H6_PIYASA_FUNDING"]["cikis"]; idx = G["c"].index
    bi = idx.searchsorted(pd.Timestamp(bas)); ei = idx.searchsorted(pd.Timestamp(bit), side="right") - 1
    tum = np.arange(bi, ei + 1); out = []; serbest = -1
    for d in np.where(gun_sinyal.values)[0]:
        if d < bi or d > ei or d < serbest: continue
        r = sepet_R(G, F, sepet, d, X)
        if r is None: continue
        serbest = d + X["max_gun"]
        sec = RNG.choice(tum, size=min(40, len(tum)), replace=False)          # tüm dönemden düzgün rastgele günler (merkezsiz)
        rr = [x[0] for u in sec if (x := sepet_R(G, F, sepet, u, X)) is not None][:20]
        out.append({"hipotez": "H6_PIYASA_FUNDING", "coin": "SEPET20", "t": idx[d], "R": r[0], "sonuc": "sepet",
                    "rastgele_R": float(np.mean(rr)) if len(rr) >= 5 else np.nan, "giris_t": idx[d + 1], "cikis_t": idx[r[1]] + pd.Timedelta(days=1)})
    return pd.DataFrame(out)

def kos(bas, bit):
    G = veri(pd.Timestamp(bit) + pd.Timedelta(days=20)); F, S, gs, sp, kap = hazirla(G); rej = btc_rejim(G); TT = {}
    for ad in HIP:
        T = h6_islemler(G, F, gs, sp, bas, bit) if ad == "H6_PIYASA_FUNDING" else islemler(ad, G, F, S, bas, bit, X=V2["hipotezler"][ad]["cikis"])
        if len(T): T["rejim"] = rej.reindex(T["t"]).values
        TT[ad] = T; print(f"{ad}: {len(T)} işlem", flush=True)
    return TT, kap

def bolum(ad, Rz, kap=None, q=None, etiket=None):
    S = Rz["ozet"]; P = Rz["portfoy"]; L = [f"### {ad} — {V2['hipotezler'][ad]['aciklama']}"]
    if kap is not None: L += [f"**Karar: {'✅ GEÇTİ' if all(kap.values()) else '❌ ELENDİ'}**" + (f" · etiket: **{etiket}**" if etiket else "") + (f" · kümülatif BH q = {q:.4f}" if q is not None else ""), ""] + [f"- {'✅' if v else '❌'} {k}" for k, v in kap.items()]
    L += ["", BAS, sat("Tümü", S), sat("1. yarı", Rz["h1"]), sat("2. yarı", Rz["h2"]), *[sat(f"BTC {k}", v) for k, v in Rz["rejim"].items()], *[sat(k, v) for k, v in Rz["yil"].items()], "",
          f"En iyi 10 gün hariç net R: **{f(Rz['R10'])}** · Portföy (5 pozisyon, %1 risk): son **{P['son']:.2f}×**, yıllık **%{100 * P['cagr']:.1f}**, maks. düşüş **%{100 * P['dd']:.1f}**, alınan {P['alinan']}"
          + ("" if not P["yillik"] else " · yıllar: " + ", ".join(f"{k} %{100 * v:+.0f}" for k, v in P["yillik"].items())), ""]
    return L

def gelistirme():
    bas, bit = D["gelistirme"]; TT, kap_ = kos(bas, bit); K = SPEC["kapilar_gelistirme"]
    Rz = {ad: degerlendir(TT[ad], K) for ad in HIP}
    v1 = json.load(open(f"{SONUC}/gelistirme.json", encoding="utf-8"))
    p1 = [v1["karar"][a]["ozet"]["p"] for a in v1["karar"]]; p2 = [Rz[a]["ozet"]["p"] for a in HIP]
    q = bh(p1 + p2)[len(p1):]; karar = {}; L = []
    for i, ad in enumerate(HIP):
        R_ = Rz[ad]; S_ = R_["ozet"]; P = R_["portfoy"]
        kap = {f"İşlem ≥ {K['min_islem']}": S_["n"] >= K["min_islem"],
               f"Excess > 0 ve kümülatif BH q ≤ {K['bh_fdr_q']} (v1+v2 = {len(p1) + len(p2)} test)": np.isfinite(S_["ex"]) and S_["ex"] > 0 and q[i] <= K["bh_fdr_q"],
               "Net R > 0 (maliyet sonrası)": np.isfinite(S_["R"]) and S_["R"] > 0,
               "İki yarıda excess > 0 ve net R > 0": all(np.isfinite(R_[h]["ex"]) and R_[h]["ex"] > 0 and R_[h]["R"] > 0 for h in ("h1", "h2")),
               "En iyi 10 gün hariç net R > 0": np.isfinite(R_["R10"]) and R_["R10"] > 0,
               f"Portföy son > 1 ve maks. düşüş > %{100 * K['portfoy']['maks_dd_min']:.0f}": P["son"] > K["portfoy"]["son_deger_min"] and P["dd"] > K["portfoy"]["maks_dd_min"]}
        d = R_["rejim"].get("DÜŞÜŞ"); etiket = "TÜM-REJİM" if d and d["n"] >= 20 and d["ex"] > 0 and d["R"] > 0 else "BOĞA-ODAKLI"
        karar[ad] = {"gecti": bool(all(kap.values())), "q": float(q[i]), "etiket": etiket, "ozet": S_, "portfoy": P}
        L += bolum(ad, R_, kap, float(q[i]), etiket)
    gecen = [a for a in HIP if karar[a]["gecti"]]
    md = "\n".join([f"# KDL-v2 (fonlama) geliştirme — {'✅ ' + ', '.join(gecen) + ' saklı sınava aday' if gecen else '❌ hiçbir hipotez geçmedi'}", "",
                    f"Spec v2 hash `{V2_HASH}` · {bas} → {bit} · fonlamalı coin/gün ort. {kap_['fonlamali_coin_gun_ort']:.0f} · H6 sinyal günü {kap_['H6_sinyal_gun']} (tüm veri)",
                    "Saklı sınav **açılmadı** (veri 2024-01-20'de kesildi).", ""] + L)
    open(f"{SONUC}/gelistirme_v2_rapor.md", "w").write(md)
    json.dump({"spec_hash": V2_HASH, "gecen": gecen, "karar": karar}, open(f"{SONUC}/gelistirme_v2.json", "w"), ensure_ascii=False, indent=2, default=float)
    pd.concat(TT.values()).to_csv(f"{SONUC}/gelistirme_v2_islemler.csv.gz", index=False)
    open("baslik.txt", "w").write(f"KDL-v2 geliştirme — {'GEÇEN: ' + ', '.join(gecen) if gecen else 'hiçbiri geçmedi'}"); print(md)

def sakli_sinav():
    yol = f"{SONUC}/sakli_sinav_v2.json"
    if os.path.exists(yol): sys.exit("⛔ v2 saklı sınavı daha önce açıldı — ikinci kez açılmaz.")
    g = json.load(open(f"{SONUC}/gelistirme_v2.json", encoding="utf-8"))
    if g["spec_hash"] != V2_HASH: sys.exit("⛔ spec değişmiş — saklı sınav açılmaz.")
    if not g["gecen"]:
        json.dump({"acildi": False, "not": "aday yok — saklı veri korunuyor"}, open(yol, "w")); open("baslik.txt", "w").write("KDL-v2 saklı sınav — açılmadı (aday yok)"); return
    bas, bit = D["saklı_sinav"]; TT, _ = kos(bas, bit); K = SPEC["kapilar_sakli_sinav"]; L = []; karar = {}
    for ad in g["gecen"]:
        R_ = degerlendir(TT[ad], {"portfoy": SPEC["kapilar_gelistirme"]["portfoy"]}); S_ = R_["ozet"]
        kap = {f"İşlem ≥ {K['min_islem']}": S_["n"] >= K["min_islem"], "Net R > 0": np.isfinite(S_["R"]) and S_["R"] > 0,
               f"Excess > 0 ve tek yönlü p ≤ {K['excess_p_tek_yon_max']}": np.isfinite(S_["ex"]) and S_["ex"] > 0 and S_["p"] <= K["excess_p_tek_yon_max"],
               "Portföy son > 1": R_["portfoy"]["son"] > K["portfoy_son_deger_min"]}
        karar[ad] = {"gecti": bool(all(kap.values())), "ozet": S_, "portfoy": R_["portfoy"]}; L += bolum(ad, R_, kap)
    gecen = [a for a in g["gecen"] if karar[a]["gecti"]]
    md = "\n".join([f"# KDL-v2 SAKLI SINAV — {'✅ KANITLANDI: ' + ', '.join(gecen) if gecen else '❌ tutmadı'}", "", f"{bas} → {bit} · tek seferlik", ""] + L)
    open(f"{SONUC}/sakli_sinav_v2_rapor.md", "w").write(md)
    json.dump({"acildi": True, "gecen": gecen, "karar": karar}, open(yol, "w"), ensure_ascii=False, indent=2, default=float)
    pd.concat(TT.values()).to_csv(f"{SONUC}/sakli_sinav_v2_islemler.csv.gz", index=False)
    open("baslik.txt", "w").write(f"KDL-v2 SAKLI SINAV — {'KANITLANDI: ' + ', '.join(gecen) if gecen else 'tutmadı'}"); print(md)

if __name__ == "__main__":
    {"gelistirme": gelistirme, "sakli_sinav": sakli_sinav}[sys.argv[1] if len(sys.argv) > 1 else "gelistirme"]()
