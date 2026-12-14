# KDL — Kripto Dalga Lab: python calistir.py gelistirme | sakli_sinav
import os, sys, json, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab.motor import SPEC, SPEC_HASH, KOK, ozellikler, sinyaller, btc_rejim, islemler, degerlendir, bh

SONUC = os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")); os.makedirs(SONUC, exist_ok=True)
D = SPEC["donemler"]; HIP = list(SPEC["hipotezler"])

def veri(bit_kesim):
    if os.environ.get("KDL_SAHTE"):
        from lab.sahte import panel
        G = panel()
    else:
        from lab.veri import panel_kur
        G = panel_kur()
    kes = pd.Timestamp(bit_kesim)
    return {k: v[v.index <= kes] for k, v in G.items()}

f = lambda v, p=3: "—" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:+.{p}f}"
BAS = "| | İşlem | Net R ort. | Kazanma | Rastgele R | Excess | t |\n|---|---|---|---|---|---|---|"
def sat(ad, o):
    win = "—" if not np.isfinite(o["win"]) else f"{100 * o['win']:.0f}%"
    return f"| {ad} | {o['n']} | {f(o['R'])} | {win} | {f(o['rR'])} | {f(o['ex'])} | {f(o['t'], 2)} |"

def hipotez_bolumu(ad, Rz, kap=None, q=None, etiket=None):
    S = Rz["ozet"]; P = Rz["portfoy"]
    L = [f"### {ad} — {SPEC['hipotezler'][ad]['aciklama']}"]
    if kap is not None: L += [f"**Karar: {'✅ GEÇTİ' if all(kap.values()) else '❌ ELENDİ'}**" + (f" · etiket: **{etiket}**" if etiket else "") + (f" · BH q = {q:.4f}" if q is not None else ""), ""] + [f"- {'✅' if v else '❌'} {k}" for k, v in kap.items()]
    L += ["", BAS, sat("Tümü", S), sat("1. yarı", Rz["h1"]), sat("2. yarı", Rz["h2"]),
          *[sat(f"BTC {k}", v) for k, v in Rz["rejim"].items()], *[sat(k, v) for k, v in Rz["yil"].items()], "",
          f"En iyi 10 gün hariç net R: **{f(Rz['R10'])}** · Portföy (5 pozisyon, %1 risk): son **{P['son']:.2f}×**, yıllık **%{100 * P['cagr']:.1f}**, maks. düşüş **%{100 * P['dd']:.1f}**, alınan {P['alinan']}"
          + ("" if not P["yillik"] else " · yıllar: " + ", ".join(f"{k} %{100 * v:+.0f}" for k, v in P["yillik"].items())), ""]
    return L

def gelistirme():
    t0 = time.time(); bas, bit = D["gelistirme"]
    G = veri(pd.Timestamp(bit) + pd.Timedelta(days=20))          # saklı sınav verisi hiç yüklenmez (çıkışlar için 20 gün tampon)
    F = ozellikler(G); S = sinyaller(G, F); rej = btc_rejim(G)
    evr = F["evren"].loc[bas:bit].sum(axis=1)
    print(f"evren: günde ort. {evr.mean():.0f} coin (min {evr.min()}, maks {evr.max()}) · toplam {int((F['evren'].loc[bas:bit].any()).sum())} farklı parite · {time.time() - t0:.0f} sn", flush=True)
    K = SPEC["kapilar_gelistirme"]; Rz = {}; TT = []
    for ad in HIP:
        T = islemler(ad, G, F, S, bas, bit)
        if len(T): T["rejim"] = rej.reindex(T["t"]).values
        TT.append(T); Rz[ad] = degerlendir(T, K); o = Rz[ad]["ozet"]
        print(f"{ad}: {o['n']} işlem · net R {f(o['R'])} · excess {f(o['ex'])} · t {f(o['t'], 2)} · {time.time() - t0:.0f} sn", flush=True)
    q = bh([Rz[a]["ozet"]["p"] for a in HIP]); karar = {}; L = []
    for i, ad in enumerate(HIP):
        R_ = Rz[ad]; S_ = R_["ozet"]; P = R_["portfoy"]
        kap = {f"İşlem ≥ {K['min_islem']}": S_["n"] >= K["min_islem"],
               f"Excess > 0 ve BH q ≤ {K['bh_fdr_q']}": np.isfinite(S_["ex"]) and S_["ex"] > 0 and q[i] <= K["bh_fdr_q"],
               "Net R > 0 (maliyet sonrası)": np.isfinite(S_["R"]) and S_["R"] > 0,
               "İki yarıda excess > 0 ve net R > 0": all(np.isfinite(R_[h]["ex"]) and R_[h]["ex"] > 0 and R_[h]["R"] > 0 for h in ("h1", "h2")),
               "En iyi 10 gün hariç net R > 0": np.isfinite(R_["R10"]) and R_["R10"] > 0,
               f"Portföy son > 1 ve maks. düşüş > %{100 * K['portfoy']['maks_dd_min']:.0f}": P["son"] > K["portfoy"]["son_deger_min"] and P["dd"] > K["portfoy"]["maks_dd_min"]}
        d = R_["rejim"].get("DÜŞÜŞ"); etiket = "TÜM-REJİM" if d and d["n"] >= 20 and d["ex"] > 0 and d["R"] > 0 else "BOĞA-ODAKLI"
        karar[ad] = {"gecti": bool(all(kap.values())), "q": float(q[i]), "etiket": etiket, "ozet": S_, "portfoy": P}
        L += hipotez_bolumu(ad, R_, kap, float(q[i]), etiket)
    gecen = [a for a in HIP if karar[a]["gecti"]]
    bas_ = [f"# KDL geliştirme sonucu — {'✅ ' + ', '.join(gecen) + ' saklı sınava aday' if gecen else '❌ hiçbir hipotez geçmedi'}", "",
            f"Sürüm **{SPEC['surum']}** · spec hash `{SPEC_HASH}` · dönem {bas} → {bit} · delist dahil arşiv · giriş ertesi gün açılışı · maliyet taraf başı %{100 * SPEC['maliyet_taraf']:.1f}",
            f"Evren: günde ort. {evr.mean():.0f} coin (30g medyan hacim ≥ {SPEC['evren']['min_medyan_hacim_30g_usdt'] / 1e6:.0f}M USDT, ilk {SPEC['evren']['max_coin_gun']}), toplam {int((F['evren'].loc[bas:bit].any()).sum())} farklı parite", "",
            "Saklı sınav (2024-01 → 2026-11) bu koşuda **açılmadı**; veri 2024-01-20'de kesildi.", ""]
    md = "\n".join(bas_ + L)
    open(f"{SONUC}/gelistirme_rapor.md", "w").write(md)
    json.dump({"spec_hash": SPEC_HASH, "tarih": pd.Timestamp.now('UTC').isoformat(), "gecen": gecen, "karar": karar}, open(f"{SONUC}/gelistirme.json", "w"), ensure_ascii=False, indent=2, default=float)
    pd.concat(TT).to_csv(f"{SONUC}/gelistirme_islemler.csv.gz", index=False)
    open("baslik.txt", "w").write(f"KDL geliştirme — {'GEÇEN: ' + ', '.join(gecen) if gecen else 'hiçbiri geçmedi'}")
    print(md)

def sakli_sinav():
    yol = f"{SONUC}/sakli_sinav.json"
    if os.path.exists(yol): sys.exit("⛔ Saklı sınav daha önce açıldı — ikinci kez açılmaz (ön-kayıt kuralı).")
    gj = f"{SONUC}/gelistirme.json"
    if not os.path.exists(gj): sys.exit("⛔ Önce geliştirme koşusu yapılmalı.")
    g = json.load(open(gj, encoding="utf-8"))
    if g["spec_hash"] != SPEC_HASH: sys.exit(f"⛔ spec değişmiş (geliştirme {g['spec_hash']} ≠ şimdi {SPEC_HASH}) — saklı sınav açılmaz.")
    aday = g["gecen"]
    if not aday:
        json.dump({"spec_hash": SPEC_HASH, "acildi": False, "not": "geliştirmeyi geçen hipotez yok — saklı veri korunuyor"}, open(yol, "w"), ensure_ascii=False, indent=2)
        open("baslik.txt", "w").write("KDL saklı sınav — açılmadı (aday yok)"); print("Aday yok; saklı veri açılmadı."); return
    bas, bit = D["saklı_sinav"]
    G = veri(pd.Timestamp(bit) + pd.Timedelta(days=20)); F = ozellikler(G); S = sinyaller(G, F); rej = btc_rejim(G)
    K = SPEC["kapilar_sakli_sinav"]; L = []; karar = {}; TT = []
    for ad in aday:
        T = islemler(ad, G, F, S, bas, bit)
        if len(T): T["rejim"] = rej.reindex(T["t"]).values
        TT.append(T); R_ = degerlendir(T, {"portfoy": SPEC["kapilar_gelistirme"]["portfoy"]}); S_ = R_["ozet"]
        kap = {f"İşlem ≥ {K['min_islem']}": S_["n"] >= K["min_islem"], "Net R > 0": np.isfinite(S_["R"]) and S_["R"] > 0,
               f"Excess > 0 ve tek yönlü p ≤ {K['excess_p_tek_yon_max']}": np.isfinite(S_["ex"]) and S_["ex"] > 0 and S_["p"] <= K["excess_p_tek_yon_max"],
               "Portföy son > 1": R_["portfoy"]["son"] > K["portfoy_son_deger_min"]}
        karar[ad] = {"gecti": bool(all(kap.values())), "ozet": S_, "portfoy": R_["portfoy"], "etiket_gelistirme": g["karar"][ad]["etiket"]}
        L += hipotez_bolumu(ad, R_, kap)
    gecen = [a for a in aday if karar[a]["gecti"]]
    md = "\n".join([f"# KDL SAKLI SINAV — {'✅ KANITLANDI: ' + ', '.join(gecen) if gecen else '❌ saklı sınavda tutmadı'}", "",
                    f"Spec `{SPEC_HASH}` · dönem {bas} → {bit} · tek seferlik açılış · {pd.Timestamp.now('UTC'):%Y-%m-%d}", ""] + L)
    open(f"{SONUC}/sakli_sinav_rapor.md", "w").write(md)
    json.dump({"spec_hash": SPEC_HASH, "acildi": True, "gecen": gecen, "karar": karar}, open(yol, "w"), ensure_ascii=False, indent=2, default=float)
    pd.concat(TT).to_csv(f"{SONUC}/sakli_sinav_islemler.csv.gz", index=False)
    open("baslik.txt", "w").write(f"KDL SAKLI SINAV — {'KANITLANDI: ' + ', '.join(gecen) if gecen else 'tutmadı'}"); print(md)

if __name__ == "__main__":
    {"gelistirme": gelistirme, "sakli_sinav": sakli_sinav}[sys.argv[1] if len(sys.argv) > 1 else "gelistirme"]()
