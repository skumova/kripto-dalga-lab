# KESİŞME sinyali (ULUDAG LRC) — FORMÜL ÇÖZÜLDÜ (24.12.2026), test edildi: GEÇMEDİ (sonuç en altta)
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

## PUMP 1G (turuncu 29.07.2026) — H1 ve H2'yi BOZAN iyi örnek
- 0,001865, hacim 12,3M$, KIRMIZI mum (−%5). Sonraki en düşük 0,001859; 23.08 0,005447 (+%192); 04.10 tepe 0,006806 (+%265); 24.12 0,002974 (+%59).
- H1 (düşük hacim) ve H2 (kırmızı mum) tek başına geçerli değil → testte yalnız gruplama değişkeni.

## H3 (7 örnekten çıkarıldı, bağımsız veride sınanacak): turuncu günü SMA20 > SMA50
| örnek | SMA20/SMA50 | sonuç |
|---|---|---|
| PUMP 29.07 | +%11,3 | iyi |
| STRK 17.09 | +%7,5 | iyi |
| STRAX 10.08 (4S) | +%0,3 | iyi (sınırda) |
| TIA 19.09.25 | −%1,1 | kötü |
| WLFI 30.10 | −%2,2 | kötü |
| CYBER 06.08 | −%6,3 | karışık |
| CYBER 14.06 | −%16,1 | karışık |
- Bu 7 coin-tarih testte AYRI raporlanır; H3 kararı onlar hariç verilir.

## MAGIC 1G — H3'ün ilk örnek-dışı sınavı (kural önceden sabitti): 3 sinyalde 1 doğru, 2 yanlış/zayıf
- 04.05: SMA20/50 +%5,4 → AL dedi; +%14 (13.05) sonra −%34 (06.06). Zayıf.
- 04.06: −%7,0 → GİRME dedi; −%23 (01.07). Doğru.
- 09.08: −%1,8 → GİRME dedi; +%293 (10.10). KAÇIRDI. Trend ~26.08'de yukarı döndü → T2 varyantı (turuncu sonrası 30 mum içinde trend dönünce gir).
- Test: kesisme/spec_kesisme.json (sonuç görülmeden yazıldı), kod ve Colab defteri elendiği için silindi, git geçmişinde: c03f833

## SONUÇ — KESISME-v1 gerçek veri (Colab, 24.12.2026): GEÇMEDİ
Tam metin: sonuc/kesisme/kesisme_sonuc.txt. Hücreler: işlem başı net / rastgele coine fark / t (kapı: t ≥ 2,8 ve iki dönem de artı).
| | T0 filtresiz | T1 trend yukarı | T2 trend dönünce |
|---|---|---|---|
| 1G | +0,62 / +0,71 / 0,8 | +0,72 / −0,35 / −0,3 | +2,84 / +1,01 / 1,1 |
| 4S | −0,36 / −0,41 / −1,1 | −0,29 / −1,15 / −1,6 | −0,56 / −1,32 / −2,6 |
| 1S | −0,46 / +0,19 / 0,7 | −0,42 / +0,30 / 0,7 | −0,49 / +0,08 / 0,2 |
- H3 (SMA20>SMA50) bağımsız veride doğrulanmadı: T1'in farkı 1G ve 4S'te eksi, 1S'te anlamsız.
- H1 (düşük hacim): 1G T1 hacim<2M$ n=143, net +%11,29, fark +%6,49; hacim≥2M$ n=231, net −%5,82, fark −%4,59. 4S (fark −%0,18) ve 1S (+%0,19) desteklemiyor. KANIT DEĞİL: 12 alt gruptan biri, t'si basılmadı, kontrol coinleri hacme göre eşlenmedi (fark sinyalden değil küçük coin olmaktan gelebilir).
- H4 (tekrar): 1G %73/%51, 4S %44/%16, 1S %20/%6. Kanıt sayılmaz: içinde hiç kenar olmayan sahte veride de 4S'te %39/%10 çıktı; oynak coin +%30'a zaten daha sık ulaşır.

## Teşhis — 1G + trend yukarı + hacim<2M$ alt grubu (kesisme_olaylar.csv, 24.12.2026): KAPANDI
- n=143, 119 coin, net +%11,29, fark +%6,49, haftalık t 2,2 (kapı 2,8; ayrıca sonradan seçilmiş alt grup).
- Birkaç coine bağlı değil: en iyi 10 işlem çıkınca net +%7,18, fark +%3,52 (t 1,7).
- DÖNEME bağlı: 143 işlemin 88'i Oca-Şub 2023 ve Ağu-Eyl 2026'da; toplam kazancın tamamı oradan. Kalan 55 işlem (16 ay): net −%0,67, fark +%0,94 (t 0,3).
- Yükseliş olmayan ayda koruma yok: Mayıs 2026, 20 işlem, ortalama −%14,0 (rastgele −%10,7).
- Eksik: kontrol hacme göre eşlenmedi; küçük coin etkisi sinyalden ayrılamadı.

## Düzeltme ve ek okuma (24.12.2026, ana sohbetteki örnekler yeniden incelendi)
- Eksik: teste konacağı yazılan tip A (yeni büyük mum) / tip B (eski pump'ın pencereden çıkışı) ayrımı ve "aynı ölçüde sıkışmış ama etiketsiz coin" kontrolü spec'e ve koda GİRMEMİŞ. İkisi de sınanmadı.
- Eksik bildirim: kapanış teşhisi yalnız T1 <2M$ içindi. Daha geniş grup 1G T0 <2M$: n=502, 290 coin, net +%4,54, fark +%3,61, t 2,8; Oca-Şub 2023 ve Ağu-Eyl 2026 hariç n=323, net −%1,67, fark +%2,44, t 2,0. Rastgeleye göre iz var, o aylar dışında kâr yok. Sonradan bakılmış alt grup, kontrol hacme göre eşlenmemiş: KANIT DEĞİL.
- Yeniden sınama ancak yeni spec + Sertan onayıyla.
