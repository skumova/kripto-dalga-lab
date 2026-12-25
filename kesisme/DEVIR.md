# KESİŞME araştırması — devir notu (24.12.2026)
**Amaç:** "Yeşil → turuncu KESİŞME" sinyalini 1 saat / 4 saat / günlükte dürüstçe sınamak; geçerse taramaya eklemek.
**Mantık:** mavi = linreg(high,300), kırmızı = linreg(low,300). Turuncu = mavi kırmızının üstüne çıkar = mum boyu daralması bitti (yön söylemez). STRK 1G ve STRAX 4S'te birebir doğrulandı.
**Oku:** notlar/kesisme_lrc.md (8 örnek + dersler) · kesisme/spec_kesisme.json (ÖN-KAYIT, DEĞİŞMEZ) · sonuc/kesisme/ (kod silindi, git geçmişi: c03f833)
**Durum (24.12 17:00):** gerçek veriyle Colab'da koştu, 9 testin 9'u GEÇMEDİ → ELENENLER.md. Sinyal taramaya eklenmez. Actions arızası ödeme/harcama sınırıydı; depo herkese açık olunca 16:17'de düzeldi.
**Durum (25.12.2026):** harita (v3, 9 dilim, 727 coin: sonuc/kesisme/harita.txt) → 1-4 saatte turuncu para kazandırmıyor; en iyi dilim 12 saat + günlük hacim <2M$ + SMA20 üstü kapanış (269 işlem, %70, +%5,18 / benzer coin +%1,17, t 2,7; sonradan seçildi, şans payı ~%21). Bozan şart: turuncunun yeni bir büyük mumla gelmesi.
**Sıradaki:** kural kesisme/spec_kesisme_v4.json'da kilitli; canlı defter sonuc/kesisme/defter_12s.csv (03:07 ve 15:07 TR, kod kesisme/tara.py). 30 sonuç gelince karar; o zamana kadar İZLE. Pazar öğrenmesi (v2, ogren.py) sürüyor.
**Formüller:** KESİŞME açık kodla birebir (linreg high/low 300). TSI: çift EMA(9,3) momentum oranı + linreg 10 (INIT 0,2678 birebir).
**Kurallar:** Sertan'la sade Türkçe. Test geçmeden "al" denmez. Uzun GitHub koşusu sormadan başlatılmaz (dakika kotası). İşlem emri verilmez. Tarama görevleri ve açık pozisyon takibi ana sohbette kalır, burada yeniden kurulmaz.
