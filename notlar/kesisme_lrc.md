# KESİŞME sinyali (ULUDAG LRC) — FORMÜL ÇÖZÜLDÜ (24.12.2026), performansı HENÜZ TEST EDİLMEDİ
- Mavi = linreg(high, 300, 0) · Kırmızı = linreg(low, 300, 0) (grafiğin kendi zaman dilimindeki 300 mum)
- Doğrulama: STRK 1G 24.12 16:23 → mavi 0,04547 / kırmızı 0,03830 (grafikle birebir). Turuncu 17.09.2026 formülle aynı gün.
- Doğrusal olduğu için: mavi − kırmızı = linreg(high − low, 300). Yani sinyal FİYAT YÖNÜ değil, MUM BOYU (oynaklık) trendi.
- 🟢 yeşil: fark < 0 → mum boyları 300 muma göre aşırı daralmış. 🟠 turuncu: fark yeniden > 0 → daralma bitti.
- Dikkat: turuncu iki sebeple gelir: (a) yeni büyük mum, (b) 300 mum önceki büyük mumların pencereden çıkması. STRK 17.09'da (b) baskın.
- CYBER 1G (24.12): mavi 0,1898 > kırmızı 0,1676, yeşil evre yok → günlük sinyal yok.
- Sertan'ın kuralı: 1S / 4S / 1G ayrı ayrı taranacak; etiket hangi zaman dilimindeyse işlem o dilimde. Düşük hacimli coinler DAHİL (2M$ filtresi uygulanmaz; boyut tahtaya göre).
- Teste girecek değişkenler: yeşil süresi, en derin fark/fiyat, turuncu (a)/(b) türü, turuncu mumunun yönü, hacim, giriş = kapanıştan sonra, çıkış kuralları.
