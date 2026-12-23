"""Elenen stratejilerin tekrar tekrar denenmesini engeller. Araştırma betikleri başlarken çağırır:
    from elenen_kontrol import kontrol; kontrol(spec_hash, "GİL")
Spec hash'i elenenler.json'daysa koşu durur (exit 3) ve neden elendiği yazılır."""
import json, os, sys

KOK = os.path.dirname(os.path.abspath(__file__))


def liste():
    yol = os.path.join(KOK, "elenenler.json")
    return json.load(open(yol, encoding="utf-8"))["elenenler"] if os.path.exists(yol) else []


def kontrol(spec_hash: str, ad: str = "") -> None:
    for e in liste():
        if e["spec_hash"] == spec_hash:
            print(f"⛔ ELENMİŞ STRATEJİ: {e['ad']} (spec {spec_hash}, {e['tarih']}) — {e['neden']}\n"
                  "Bu ayarlarla yeniden denenemez. Yeni bir fikir için yeni ön-kayıt yazın (ELENENLER.md).")
            sys.exit(3)


if __name__ == "__main__":
    for e in liste():
        print(f"- {e['tarih']} · {e['ad']} · {e['spec_hash']} — {e['neden']}")
