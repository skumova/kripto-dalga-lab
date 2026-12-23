"""Sosyal medya toplayıcı (ileriye dönük). 2 saatte bir CoinGecko trend listesi ve Reddit anmalarını
sonuc/sosyal/*.csv'ye ekler. Değerlendirme kuralları spec_sosyal.json'da kilitli (karar 2027-02-28).
Bir kaynak erişilemezse o kaynak atlanır; diğerleri yazılır."""
import os, re, hashlib, requests, pandas as pd

KOK = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")), "sosyal"); os.makedirs(OUT, exist_ok=True)
SP_HASH = hashlib.sha256(open(os.path.join(KOK, "spec_sosyal.json"), "rb").read()).hexdigest()[:12]
UA = {"User-Agent": "kdl-sosyal/1.0 (research; github.com/skumova)"}
SIMDI = pd.Timestamp.now("UTC").strftime("%Y-%m-%d %H:%M")
SUBS = ["CryptoCurrency", "CryptoMarkets", "altcoin", "SatoshiStreetBets"]
YAYGIN = {"THE", "FOR", "AND", "ARE", "YOU", "ALL", "NOT", "NEW", "NOW", "ONE", "CAN", "GET", "BUY", "OUT", "HOT", "TOP",
          "BIG", "USD", "WHY", "HOW", "WHO", "ANY", "OWN", "DAY", "WIN", "PAY", "GAS", "LOW", "HIGH", "FREE", "JUST", "LIKE", "MOON", "HOLD", "SELL", "AI", "IT", "IS", "ON", "UP", "GO", "OR", "SO", "TA", "ME", "BE", "A", "I"}


def ekle(ad, satirlar):
    if not satirlar: return 0
    yol = f"{OUT}/{ad}.csv"; yeni = pd.DataFrame(satirlar)
    yeni.to_csv(yol, mode="a", header=not os.path.exists(yol), index=False); return len(yeni)


def binance_bazlar():
    try:
        r = requests.get("https://data-api.binance.vision/api/v3/exchangeInfo", params={"permissions": "SPOT"}, timeout=30).json()
        return {s["baseAsset"] for s in r["symbols"] if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"}
    except Exception as e:
        print("exchangeInfo alınamadı:", e); return set()


def coingecko(bazlar):
    try:
        r = requests.get("https://api.coingecko.com/api/v3/search/trending", headers=UA, timeout=30); r.raise_for_status()
        return [{"zaman_utc": SIMDI, "sira": i + 1, "sembol": c["item"]["symbol"].upper(), "ad": c["item"]["name"],
                 "mcap_sira": c["item"].get("market_cap_rank"), "binance_usdt": c["item"]["symbol"].upper() in bazlar, "spec": SP_HASH}
                for i, c in enumerate(r.json().get("coins", []))]
    except Exception as e:
        print("CoinGecko alınamadı:", e); return []


def reddit(bazlar):
    say, n_post, hata = {}, 0, []
    for sub in SUBS:
        try:
            r = requests.get(f"https://www.reddit.com/r/{sub}/hot.json", params={"limit": 100}, headers=UA, timeout=30); r.raise_for_status()
            for p in r.json()["data"]["children"]:
                metin = f"{p['data'].get('title', '')} {p['data'].get('selftext', '')[:500]}"
                kel = set(re.findall(r"\$?\b([A-Z][A-Z0-9]{1,9})\b", metin))
                for k in kel:
                    if k in bazlar and k not in YAYGIN: say[k] = say.get(k, 0) + 1
                n_post += 1
        except Exception as e:
            hata.append(f"{sub}: {e}")
    if hata: print("Reddit:", "; ".join(hata))
    return [{"zaman_utc": SIMDI, "sembol": k, "anma": v, "gonderi_sayisi": n_post, "spec": SP_HASH} for k, v in sorted(say.items())]


if __name__ == "__main__":
    b = binance_bazlar()
    print("coingecko:", ekle("coingecko_trend", coingecko(b)), "satır · reddit:", ekle("reddit_anma", reddit(b)), "satır")
