# KDL — Kripto Dalga Lab

Amaç: BTC ayıda da boğada da **yükselen / kısa dalga veren** Binance spot USDT coinlerini önceden tanıyan bir kural var mı — dürüst sınavla bulmak. Spot, kaldıraçsız, yalnız alım.

## Ön-kayıtlı 3 hipotez (`spec.json`, sonuca bakıp değiştirilmez)
| | Fikir | Çıkış |
|---|---|---|
| **H1 BANKER-K** | BIST'te sınavı geçen #1 sinyalin birebir uyarlaması: yıllık aralığın alt %30'unda, 20g getiri < −%2, CMF20 > 0,02 (dövülmüş + para girişi) | Stop 1×ATR%, TP1 +1,5R (yarısı), TP2 +3R, 10 gün |
| **H2 RS-BTC** | 14 günde BTC'yi en çok aşan ilk %10, fiyat EMA20 üstünde ("ayıda direnenler") | 5 gün, felaket stopu 2×ATR% |
| **H3 KAPİTÜLASYON** | 3 günde ≤ −%15 ve kesitin en kötü %10'u, hacim ≥ 2× (panik satış sonrası tepki) | 3 gün, felaket stopu 2×ATR% |

## Yöntem
- **Veri:** data.binance.vision aylık 1d arşivi — **delist olmuş pariteler dahil** (survivorship yok).
- **Evren (her gün, o güne kadarki veriyle):** 30g medyan hacim ≥ 5M USDT, ≥ 90 gün geçmiş, en likit 150.
- **Giriş:** sinyal gününden sonraki günün açılışı. **Maliyet:** taraf başı %0,2.
- **Kıyas (excess):** aynı gün evrendeki rastgele 20 başka coin, aynı çıkış kuralı. (Zaman-merkezli kıyas penceresi look-ahead yanlılığı yarattığı için kullanılmaz — sentetik veride doğrulandı.)
- **Kapılar (geliştirme 2021–2023):** ≥150 işlem · excess > 0 ve BH-FDR q ≤ 0,05 · net R > 0 · iki yarıda pozitif · en iyi 10 gün hariç pozitif · portföy (5 pozisyon, %1 risk) kârlı ve maks. düşüş > −%35. Etiket: BTC DÜŞÜŞ rejiminde de pozitifse **TÜM-REJİM**.
- **Saklı sınav (2024-01 → 2026-11):** yalnız geliştirmeyi geçenler, aynı spec hash'iyle, **tek sefer**.

## Çalıştırma
Actions → "KDL araştırma koşusu" → Run workflow (faz: `gelistirme` / `sakli_sinav`). Sonuçlar `sonuc/` klasörüne yazılır ve e-postayla gelir.

## 🧭 Kripto Pusulası (`kripto_pusula.py`, `.github/workflows/pusula.yml`)
Binance spot USDT için Mini-Aladdin. KTS ve KDL akışlarından bağımsızdır, onlara dokunmaz.
1. **BlackRock'ın izi:** IBIT (Bitcoin ETF) ve ETHA (Ethereum ETF) para akışı, USDT ve BTC dominansı, altcoin sezonu oranı.
2. **Rejim (−4…+4):** BTC trendi · IBIT akışı · USDT dominansı (stablecoin'e kaçış) · oynaklık stresi.
3. **Model portföy:** Çekirdek BTC+ETH (RİSK-ON %50, NÖTR %70, RİSK-OFF %100) + faktörle seçilen, yükselen trenddeki en fazla 8 altcoin (her biri ≤ %10, ağırlık ∝ 1/oynaklık).
4. **Risk & kriz provası:** Risk katkısı, 1 aylık VaR/CVaR, BTC betası. Senaryolar: BTC −%30 / −%50, ETH −%40, IBIT −%20, USDT.D +%20, en kötü 20 gün.
5. **Katkı:** `kripto_plani.json` → `aylik_katki_usdt` (yoksa 250 USDT varsayılır). Rejime göre %100 / %60 / %25'i piyasaya girer.

Günlük 03:47 (panel verisi), Pazar 10:17 (mail). Spot, kaldıraçsız; bilgi amaçlıdır.
