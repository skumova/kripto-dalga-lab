# Tek sayfa: bütün parçaların şu anki hali + sınav durumları. Yalnız sonuc/ dosyalarını okur. python -m hacim.platform
import json, os, re, numpy as np, pandas as pd
import hacim.test as HT, hacim.canli_iz as C, hacim.etiket as ET
O = HT.OUT; oku = lambda f: open(f"{O}/{f}").read() if os.path.exists(f"{O}/{f}") else ""
def bolum(m, bas):
    i = m.find(bas); return "" if i < 0 else m[i + len(bas):].split("\n## ")[0].strip()
def satirlar(m, n=99): return [x for x in m.split("\n") if x.startswith("|") and not set(x) <= set("|- ")][1:n + 1]
def main():
    now = C.simdi() + C.TR; an, kp = oku("anlik_rapor.md"), oku("kapi.md"); KL = json.loads(oku("canli_iz_kart.json") or "[]"); ES = json.loads(oku("etiket_gecmis.json") or "{}"); KL = [{**k, **{q: v for q, v in ES.get(f"{k['coin']}|{k['t']}", {}).items() if k.get(q) is None}} for k in KL]
    zem = next((x for x in an.split("\n") if "**Zemin:**" in x), ""); kir = "🔴" in zem; al = bolum(an, "## ✅ Alım listesi"); sa = (re.search(r"— ([\d.]+ [\d:]+) TR", an) or [0, "?"])[1]
    L = [f"# 🧭 Tek platform — {now:%d.%m.%Y %H:%M} (TR)", "", "Bütün parçalar tek sayfada. **Karar verici olan yalnız 1. bölümdür;** ötekiler izleme ve sınavdır.", "", f"## 1. Karar (tarama {sa})", "", f"### {'🔴 ALIM YOK: zemin zayıf' if kir else '🟢 Zemin uygun: aşağıdaki planlara bakılabilir' if zem else '⚪ Zemin bilgisi yok'}", ""] + [x for x in an.split("\n") if x.startswith("- **")][:5]
    if al: L += ["", "<details><summary>Planlar" + (" (zemin düzelene kadar beklemede)" if kir else "") + "</summary>", "", al, "", "</details>"]
    f = lambda x: f"{x:.5g}"; y = lambda x: f"%{100*x:+.1f}"; AC = sorted([k for k in KL if k["durum"] == "açık"], key=lambda k: (-(ET.uyum(k) if ET.uyum(k) is not None else -1), -k["simdi"]))
    L += ["", f"## 2. Canlı izler: şu an açık {len(AC)}", "", "Uyum = günlük direnç kırık + 4 saatlik direnç kırık + magicma üstünde + 3 ve 10 günlük tepe kırık. Ayrıntı: [canli_iz.md](canli_iz.md)", "", "| Coin | Midas | İlk sinyal | İlk fiyat | Şimdi | En yüksek | Çıkış seviyesi | Uyum | Günlük direnç | 4s direnç | Magicma | Hacim 30 dk |", "|" + "---|" * 12] + ([f"| **{k['coin']}** | {'✅' if k['midas'] else '—'} | {pd.Timestamp(k['t'])+C.TR:%d.%m %H:%M} | {f(k['giris'] or k['ilk'])} | {y(k['simdi'])} | {y(k['tepe'])} | {f(k['seviye']) if k.get('seviye') else '—'} {ET.hucre(k)}|" for k in AC] or ["| açık iz yok |" + " |" * 11])
    R = satirlar(kp); Y = [r for r in R if "⭐" in r or "🔴" in r]; bas = [x for x in kp.split("\n") if x.startswith("|")][:2]; t = re.search(r"([\d.]+ [\d:]+) \(TR\)", kp)
    L += ["", f"## 3. Kesişim kapısı: direnç ve magicma ({t[1] if t else '?'})", "", "⭐ = direnç ile magicma yakın. 🟡 kapıda, 🟠 kırıyor, 🔴 kırdı. Tamamı: [kapi.md](kapi.md)", ""] + (bas + Y if Y else ["Şu an yok."])
    K = [k for k in KL if k["durum"] != "açık" and k["sonuc"] is not None]; IL = [k for k in K if pd.Timestamp(k["t"]) >= ET.BAS and k.get("yapi")]; D = pd.read_csv(f"{O}/dbs_ileri.csv") if os.path.exists(f"{O}/dbs_ileri.csv") else pd.DataFrame(columns=["coin", "durum"]); so = D.coin.astype(str).str[-1]; kd = lambda m: f"{int((D[m].durum == 'kapandı').sum())}/40 kapanan" + (f", {int(D[m].durum.isin(['açık', 'bekliyor']).sum())} sürüyor" if len(D) else "")
    def h3(X, n=3):
        b = {}
        for k in X: b[k['coin']] = b.get(k['coin'], 0) + k['sonuc']
        en = sorted(b, key=lambda c: -b[c])[:n]; d = [k['sonuc'] for k in X if k['coin'] not in en]; return f"{'%%%+.2f' % (100*np.mean(d))} ({len(d)})" if d else '—'
    ort = f"ortalama {'%%%+.2f' % (100*np.mean([k['sonuc'] for k in K]))}, artıda %{100*np.mean([k['sonuc'] > 0 for k in K]):.0f}" if K else "—"
    L += ["", "## 4. Hangi parça hangi aşamada?", "", "| Parça | Ne yapıyor | Durum | Karar |", "|---|---|---|---|",
      "| Zemin süzgeci | Zayıf piyasada alımı durdurur | ✅ **karar verici** | sürekli |",
      "| KTS-v2 | BTC/ETH/USDT oranı | ✅ **karar verici** (geçmiş sınavını geçti) | sürekli |",
      "| 4 saatlik planlar | Alım, stop, hedef üretir | 🧪 canlı sınavda | 10 Ocak'tan sonra, 60 işlem |",
      "| ML sıralama | Planlardan zayıfı eler | 🧪 canlı sınavda | 3 Ocak |",
      "| Milat | 6 saatte sert yükselecek coini arar | 🧪 canlı sınavda | 10 Ocak |",
      f"| Canlı iz | Dakikada bir hacim ve fiyat izi arar | 🧪 {len(K)} kapanan · {ort} · en iyi 3 coin hariç {h3(K)} · Midas'takiler {h3([k for k in K if k['midas']], 0)} | Midas'ta 100 kapanış, en iyi 3 coin hariç artıda |",
      f"| İz + direnç + magicma (uyum) | Canlı izi süzer | 🧪 uyum 3-4: {sum(ET.uyum(k) >= 3 for k in IL)}/60 · uyum 0-2: {sum(ET.uyum(k) < 3 for k in IL)}/60 | iki yanda 60 kapanış |",
      f"| Günlük direnç kırılışı | Hacmi en az 3 kat, magicma üstünde | 🧪 {kd(~so.isin(["*", "+"]))} | 40 kapanış |",
      f"| Direnç + magicma kesişimi | İkisi aynı yerde ve kırılmış | 🧪 {kd(so == "*")} | 40 kapanış |",
      f"| Kırılıştan sonra geri çekilme | Kırılış kapanışının %5 altına emir | 🧪 {kd(so == '+')} | 40 kapanış |",
      "| Kendi kendine öğrenme | Her gece rakip model eğitir | 🔁 geçerse eskisinin yerini alır | her gün |", "",
      "**Birleştirme kuralı:** bir parça kendi sınavını geçerse karar verici olur. Geçemezse bu sayfadan çıkar.", "", "Etiketlerin karşılaştırması: [etiket_rapor.md](etiket_rapor.md)", "", "<sub>Yatırım tavsiyesi değildir.</sub>"]
    open(f"{O}/platform.md", "w").write("\n".join(L) + "\n"); print(len(L), "satır")
if __name__ == "__main__": main()
