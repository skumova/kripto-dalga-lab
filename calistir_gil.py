# GİL çalıştırıcı: python calistir_gil.py gelistirme | sakli_sinav
import sys, os, json, hashlib, time, numpy as np, pandas as pd
import gil.veri as GV
from gil.veri import panel, KOK
import gil.ozellik as GO
from gil.ozellik import tablo, OZELLIKLER
from gil.model import walk_forward, degerlendir
faz = sys.argv[1] if len(sys.argv) > 1 else "gelistirme"
OUT = os.path.join(KOK, "sonuc"); os.makedirs(OUT, exist_ok=True)
SP = os.environ.get("GIL_SPEC", "spec_gil.json"); SPEC = json.load(open(os.path.join(KOK, SP), encoding="utf-8"))
h = hashlib.sha256(open(os.path.join(KOK, SP), "rb").read()).hexdigest()[:12]; SURUM = SPEC["surum"]
from elenen_kontrol import kontrol; kontrol(h, SURUM)
if "etiket_param" in SPEC: GO.ETIKET.update(SPEC["etiket_param"])
t0 = time.time(); P = panel(); T = tablo(P, SPEC["evren"].get("min_risk_pct", 0.0)); del P
print(f"[tablo] {len(T):,} karar satırı · {T.coin.nunique()} coin · {T.t.min()} – {T.t.max()} ({time.time()-t0:.0f} sn)", flush=True)
D = SPEC["donemler"]
bit = D["gelistirme_tahmin"][1] if faz == "gelistirme" else D["sakli_sinav"][1]
if faz == "gelistirme": T = T[T.ay <= D["gelistirme_tahmin"][1]]
R, imp = walk_forward(T, SPEC, bit)
if faz == "sakli_sinav": R = R[R.ay >= D["sakli_sinav"][0]]
s, oz, ay, dil, saat, rej = degerlendir(R)
f = lambda x: f"{x:+.3f}" if pd.notna(x) else "—"
L = [f"# {SURUM} — {faz} raporu", "", f"Spec hash `{h}` · {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} · karar satırı {len(R):,} · coin {R.coin.nunique()} · aylar {R.ay.min()} – {R.ay.max()}", "",
     "## Sonuç", "", f"- İlk-5 (model) ortalama net R: **{f(s['ilk5_R'])}** · evren: {f(s['evren_R'])} · fark: **{f(s['fark'])} R**",
     f"- Duyarlılık (ön-kayıtta kriter DEĞİL): maliyet %0,20 olsaydı ilk-5 {f(s['ilk5_R_m20'])} R · evren {f(s['evren_R_m20'])} R",
     f"- Fark pozitif ay oranı: **%{100*s['pozitif_ay']:.0f}** ({s['ay_sayisi']} ay) · aylık farkın t-istatistiği: **{s['t']:.2f}**", ""]
if faz == "gelistirme":
    gec = s["ilk5_R"] >= 0.05 and s["fark"] >= 0.05 and s["pozitif_ay"] >= 0.6 and s["t"] >= 2
    L += [f"**Geçme kriteri (ön-kayıt):** {SPEC['gecme_kriteri']['gelistirme']} → {'✅ GEÇTİ' if gec else '❌ GEÇMEDİ'}", ""]
else:
    pa = (ay.fark > 0).sum(); gec = s["ilk5_R"] > 0 and s["fark"] > 0 and pa >= 3
    L += [f"**Saklı sınav kriteri:** {SPEC['gecme_kriteri']['sakli_sinav']} → {'✅ GEÇTİ' if gec else '❌ GEÇMEDİ'}", ""]
L += ["## Liste karşılaştırması (işlem başı net R; komisyon+kayma dahil)", "", "| Liste | İşlem | Ort. R | Kazanma | 8s fazla getiri |", "|---|---|---|---|---|"]
L += [f"| {k} | {int(r.n):,} | {f(r.ort_R)} | %{100*r.kazanma:.0f} | %{100*r.ex8:+.2f} |" for k, r in oz.iterrows()]
L += ["", "## Skor ondalıkları (0 = en kötü, 9 = en iyi) — model sıralaması tutarlı mı?", "", "| Ondalık | İşlem | Ort. R | 8s fazla getiri |", "|---|---|---|---|"]
L += [f"| {k} | {int(r.n):,} | {f(r.ort_R)} | %{100*r.ex8:+.2f} |" for k, r in dil.iterrows()]
L += ["", "## Aylar", "", "| Ay | İlk-5 | Evren | Fark | Son-5 | Momentum lideri | Plan 1H |", "|---|---|---|---|---|---|---|"]
L += [f"| {k} | {f(r.ilk5)} | {f(r.evren)} | {f(r.fark)} | {f(r.son5)} | {f(r.momentum_lider)} | {f(r.plan_1H)} |" for k, r in ay.iterrows()]
L += ["", "## Karar saatine göre (TR, mum kapanışı)", "", "| Saat | Evren R | İlk-5 R |", "|---|---|---|"]
L += [f"| {int(k):02d}:00 | {f(r.evren)} | {f(r.ilk5)} |" for k, r in saat.iterrows()]
if rej is not None:
    L += ["", "## Piyasa rejimine göre (BTC 4H EMA20 > EMA50)", "", "| Rejim | Evren R | İlk-5 R | Karar payı |", "|---|---|---|---|"]
    L += [f"| {k} | {f(r.evren)} | {f(r.ilk5)} | %{100*r['işlem_payı']:.0f} |" for k, r in rej.iterrows()]
L += ["", "## En önemli 20 özellik (ortalama bölünme sayısı)", ""] + [f"- {k}: {v:.0f}" for k, v in imp.head(20).items()]
pre = "gil" if SURUM == "GIL-v1" else SURUM.lower().replace("-", "")
open(f"{OUT}/{pre}_{faz}_rapor.md", "w").write("\n".join(L)); print("\n".join(L))
R[["t", "coin", "skor", "R", "ex8", "ay"]].to_pickle(f"{OUT}/{pre}_{faz}_tahmin.pkl") if len(R) < 3_000_000 else None
