# KESİŞME araştırması — devir notu (24.12.2026)
**Amaç:** "Yeşil → turuncu KESİŞME" sinyalini 1 saat / 4 saat / günlükte dürüstçe sınamak; geçerse taramaya eklemek.
**Mantık:** mavi = linreg(high,300), kırmızı = linreg(low,300). Turuncu = mavi kırmızının üstüne çıkar = mum boyu daralması bitti (yön söylemez). STRK 1G ve STRAX 4S'te birebir doğrulandı.
**Oku:** notlar/kesisme_lrc.md (8 örnek + dersler) · kesisme/spec_kesisme.json (ÖN-KAYIT, DEĞİŞMEZ) · sonuc/kesisme/ (kod silindi, git geçmişi: c03f833)
**Durum (24.12 17:00):** gerçek veriyle Colab'da koştu, 9 testin 9'u GEÇMEDİ → ELENENLER.md. Sinyal taramaya eklenmez. Actions arızası ödeme/harcama sınırıydı; depo herkese açık olunca 16:17'de düzeldi.
**Sıradaki (24.12 19:00, Sertan onayıyla):** v2 = kendini geliştiren sistem, 1S/4S/1G. Kural kesisme/spec_kesisme_v2.json · kod kesisme/ogren.py · iş .github/workflows/kesisme.yml (her gün 05:09 TR defter, pazar yeniden öğrenme + e-posta) · rapor sonuc/kesisme/ogren_rapor.md. İki kapı (görülmemiş geçmiş + canlı 30 sinyal) geçilmeden AL denmez.
**Kurallar:** Sertan'la sade Türkçe. Test geçmeden "al" denmez. Uzun GitHub koşusu sormadan başlatılmaz (dakika kotası). İşlem emri verilmez. Tarama görevleri ve açık pozisyon takibi ana sohbette kalır, burada yeniden kurulmaz.
