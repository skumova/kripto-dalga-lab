# KESİŞME sinyali (ULUDAG LRC) — FORMÜL ÇÖZÜLDÜ (24.12.2026), performansı HENÜZ TEST EDİLMEDİ
- Mavi = linreg(high, 300, 0) · Kırmızı = linreg(low, 300, 0) (grafiğin kendi zaman dilimindeki 300 mum)
- Doğrulama: STRK 1G 24.12 16:23 → mavi 0,04547 / kırmızı 0,03830 (grafikle birebir). Turuncu 17.09.2026 formülle aynı gün.
- Doğrusal olduğu için: mavi − kırmızı = linreg(high − low, 300). Yani sinyal FİYAT YÖNÜ değil, MUM BOYU (oynaklık) trendi.
- 🟢 yeşil: fark < 0 → mum boyları 300 muma göre aşırı daralmış. 🟠 turuncu: fark yeniden > 0 → daralma bitti.
- Dikkat: turuncu iki sebeple gelir: (a) yeni büyük mum, (b) 300 mum önceki büyük mumların pencereden çıkması. STRK 17.09'da (b) baskın.
- CYBER 1G (24.12): mavi 0,190 > kırmızı 0,168 (grafikle aynı). DÜZELTME: 'yeşil evre hiç yok' yanlıştı, veri yalnız 20.12 sonrasını kapsıyordu; son turuncu 06.08.2026.
- Sertan'ın kuralı: 1S / 4S / 1G ayrı ayrı taranacak; etiket hangi zaman dilimindeyse işlem o dilimde. Düşük hacimli coinler DAHİL (2M$ filtresi uygulanmaz; boyut tahtaya göre).
- Teste girecek değişkenler: yeşil süresi, en derin fark/fiyat, turuncu (a)/(b) türü, turuncu mumunun yönü, hacim, giriş = kapanıştan sonra, çıkış kuralları.

## STRAX 4S doğrulaması (24.12.2026)
- Formül: yeşil 09.08 19:00 TR, turuncu 10.08 07:00 TR → grafikteki etiketlerle aynı mumlar (4S'te de formül doğru).
- Turuncunun sebebi: 21.06'daki dev pump mumunun (363 tik) 300 mum sonra pencereden çıkması. STRK 1G ile AYNI mekanizma. Yani STRK/STRAX turuncusu ≈ "eski büyük pump'tan tam 300 mum sonra, arada uykuya yatmış coin".
- Sonuç: giriş 0,00862 → dip 0,00806 (14.08, −%6,5) → tepe 0,0133 (13-14.09, +%54) → 24.12: 0,00576 (−%33). Günlük hacim ~110 bin $.
- Teste ek: tip A (yeni büyük mum) ve tip B (eski pump'ın çıkışı) AYRI raporlanacak; kontrol grubu: etiket yok ama aynı ölçüde sıkışmış coinler.

## WLFI 1G — kötü örnek (Sertan, 24.12.2026; etiket tarihleri grafikten okundu)
- Yeşil 28.10, turuncu 30.10 (kapanış 0,0502, mum KIRMIZI). En yüksek 0,0522 (03.11, +%4); 27.11'de haberden önce 0,0357 (−%29); 28.11 kredi/tasfiye haberiyle 0,0169; 24.12: 0,0069 (−%86).
- Dersler: turuncu mumu kırmızıydı (yön şartı elerdi); yeşil yalnız 2 gün sürdü; %8 stop 05.11'de çalışırdı. "Özel durum" diye testten ÇIKARILMAZ.

## TIA 1G — kötü örnek 2 (etiket tarihleri grafikten okundu)
- Yeşil 15.09.2025, turuncu 19.09.2025 (1,811 → 1,698, KIRMIZI mum, hacim 15,7M$). En yüksek 1,748 (+%3); 22.09 kapanış 1,501 (−%12); 10.10 kapanış 0,927 (−%45); bugün 0,2457 (−%86). %8 stop 22.09'da çalışırdı.

## Örnek tablosu (n=4, kanıt DEĞİL, hipotez)
| coin | turuncu günü hacim | turuncu mumu | sonuç |
|---|---|---|---|
| STRK 1G | ~2,0M$ | yeşil | iyi |
| STRAX 4S | ~0,11M$/gün | yatay | iyi (önce −%6,5) |
| WLFI 1G | 7,3M$ | kırmızı | kötü |
| TIA 1G | 15,7M$ | kırmızı | kötü |
- H1 (Sertan): düşük hacimli (≤2M$) coinlerde çalışır. H2: turuncu mumu kırmızıysa girme.

## CYBER 1G — iki turuncu, ikisi de düşük hacim + yeşil mum, sonuç KARIŞIK
- T1 14.06.2026: 0,356 (0,45M$). En yüksek 0,395 (23.06, +%11); 24.06 dip 0,325 → %8 stop çalışırdı.
- T2 06.08.2026: 0,314 (0,17M$). 16.08 dip 0,285 → %8 stop çalışırdı; 18.08 0,282 (−%10); 22.08 0,378 (+%20); 12.10 0,42 (+%34); 24.12 0,162.
- Ders: H1+H2'yi geçen sinyal de büyük kazanç garantisi değil; sabit %8 stop dipte atıyor → stop oynaklığa göre ayarlanmalı, boyut küçülmeli.
- Haber riski: 21.11.2026 köprü istismarı (5,21M CYBER basıldı), Upbit/Bithumb transferleri durdurdu.
