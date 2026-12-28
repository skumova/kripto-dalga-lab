# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,931 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `c139b1546ac5` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %2, +%5 sonrası tepeden %2 geri çekilince, en çok 24 saat**
- Sınav (234 sinyal, son 45 gün): öğrenilen %-0.65 · şu anki kural %-0.52 → şu anki kural kalır
- Seçim (401 sinyal): öğrenilen %-0.49 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.7 üstünü görüyor; tepe ortanca 6.4 saat sonra. +%5 gören %28, +%10 gören %7
- Seçimde en iyi 3: stop %2, +%5 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.49) · stop %2, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.57) · stop %2, +%5 sonrası tepeden %3 geri çekilince, en çok 24 saat (%-0.61)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat**
- Sınav (466 sinyal, son 45 gün): öğrenilen %-0.26 · şu anki kural %-0.84 → ✅ öğrenilen kurala geçilir
- Seçim (605 sinyal): öğrenilen %+0.02 · şu anki %-0.63
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+5.6 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %52, +%10 gören %30
- Seçimde en iyi 3: stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.02) · stop %2, +%5 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.00) · stop %6, +%8 sonrası tepeden %3 geri çekilince, en çok 24 saat (%-0.05)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, +%5 sonrası tepeden %2 geri çekilince, en çok 24 saat**
- Sınav (237 sinyal, son 45 gün): öğrenilen %-1.38 · şu anki kural %-1.17 → şu anki kural kalır
- Seçim (412 sinyal): öğrenilen %-0.13 · şu anki %-0.85
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+2.5 üstünü görüyor; tepe ortanca 3.8 saat sonra. +%5 gören %24, +%10 gören %9
- Seçimde en iyi 3: stop %3, +%5 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.13) · stop %3, +%5 sonrası tepeden %3 geri çekilince, en çok 24 saat (%-0.17) · stop %2, +%5 sonrası tepeden %3 geri çekilince, en çok 24 saat (%-0.26)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %4, +%2 sonrası tepeden %5 geri çekilince, en çok 24 saat**
- Sınav (698 sinyal, son 45 gün): öğrenilen %-0.26 · şu anki kural %-0.84 → ✅ öğrenilen kurala geçilir
- Seçim (878 sinyal): öğrenilen %-0.44 · şu anki %-0.79
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+7.7 üstünü görüyor; tepe ortanca 3.5 saat sonra. +%5 gören %64, +%10 gören %41
- Seçimde en iyi 3: stop %4, +%2 sonrası tepeden %5 geri çekilince, en çok 24 saat (%-0.44) · stop %2, +%5 sonrası tepeden %5 geri çekilince, en çok 24 saat (%-0.45) · stop %2, +%5 sonrası tepeden %3 geri çekilince, en çok 4 saat (%-0.45)

<sub>87 sn · alım önerisi değildir</sub>