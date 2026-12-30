# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,432 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (237 sinyal, son 45 gün): öğrenilen %-1.11 · şu anki kural %-0.58 → şu anki kural kalır
- Seçim (393 sinyal): öğrenilen %+0.78 · şu anki %-1.02
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.3 üstünü görüyor; tepe ortanca 4.1 saat sonra. +%5 gören %24, +%10 gören %5
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.78) · stop %4, en çok 24 saat (%+0.54) · stop %6, en çok 24 saat (%+0.33)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%8, en çok 24 saat**
- Sınav (487 sinyal, son 45 gün): öğrenilen %-0.19 · şu anki kural %-0.57 → ✅ öğrenilen kurala geçilir
- Seçim (597 sinyal): öğrenilen %-0.21 · şu anki %-0.22
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+5.6 üstünü görüyor; tepe ortanca 4.6 saat sonra. +%5 gören %52, +%10 gören %29
- Seçimde en iyi 3: stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%8, en çok 24 saat (%-0.21) · stop %6, hedef +%8, en çok 24 saat (%-0.21) · stop %6, hedef +%10, en çok 24 saat (%-0.22)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (236 sinyal, son 45 gün): öğrenilen %-1.15 · şu anki kural %-0.54 → şu anki kural kalır
- Seçim (401 sinyal): öğrenilen %+0.67 · şu anki %-1.30
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.5 üstünü görüyor; tepe ortanca 5.6 saat sonra. +%5 gören %27, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.67) · stop %4, en çok 24 saat (%+0.45) · stop %6, en çok 24 saat (%+0.32)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (464 sinyal, son 45 gün): öğrenilen %-0.07 · şu anki kural %-0.07 → şu anki kural kalır
- Seçim (617 sinyal): öğrenilen %+0.04 · şu anki %+0.04
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.4 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %55, +%10 gören %32
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.04) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%-0.02) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.04)

<sub>60 sn · alım önerisi değildir</sub>