#!/bin/bash
# Kullanım: ./canli_baslat.sh 2        → şimdi başlat, 2 saat sürsün (en çok 16)
#           ./canli_baslat.sh 18:00    → şimdi başlat, TR saatiyle 18:00'de bitsin
#           ./canli_baslat.sh dur      → durdur
set -e; cd "$(dirname "$0")"; git pull -q --rebase origin main
case "$1" in
  dur) B=$(date -u +%FT%H:%M);;
  *:*) B=$(TZ=UTC date -d "TZ=\"Europe/Istanbul\" $1" +%FT%H:%M); [[ "$B" < "$(date -u +%FT%H:%M)" ]] && B=$(TZ=UTC date -d "TZ=\"Europe/Istanbul\" tomorrow $1" +%FT%H:%M);;
  *) [ "$1" -le 16 ]; B=$(date -u -d "+$1 hours" +%FT%H:%M);;
esac
echo "$B" > tetik/canli_iz.txt; date -u +%FT%TZ > tetik/canli_iz_zaman.txt
git add tetik; git -c user.name=kdl-bot -c user.email=kdl-bot@users.noreply.github.com commit -qm "Canlı iz: ${1} (bitiş $B UTC)"; git push -q; echo "bitiş (TR): $(TZ=Europe/Istanbul date -d "${B}Z" '+%d.%m %H:%M')"
