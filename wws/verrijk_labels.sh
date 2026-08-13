#!/bin/bash
# Haalt de EP-Online-energielabels opnieuw op, met de gerepareerde parser.
# Gooit eerst de oude cache weg (die zat vol met foute 'Woningbouw'-waarden).
#
# Gebruik:
#   export EP_ONLINE_API_KEY="jouw_sleutel"
#   ./verrijk_labels.sh
set -e
cd "$(dirname "$0")"          # naar de wws-map

if [ -z "$EP_ONLINE_API_KEY" ]; then
  echo "Geen sleutel gevonden. Zet 'm eerst:"
  echo '   export EP_ONLINE_API_KEY="jouw_sleutel"'
  exit 1
fi

echo "==> Oude (foute) cache weggooien..."
rm -f ../data/energielabel_cache.csv

echo "==> Venv activeren..."
source ../.venv/bin/activate

echo "==> EP-Online-labels ophalen (~15 min, hervatbaar met Ctrl-C)..."
python verrijk_energielabel.py

echo
echo "==> Klaar. Volgende stappen:"
echo "    python bereken_alle_kamers.py     (vult kolom label_eponline)"
echo "    python vergelijk_labels.py        (geadverteerd vs. geregistreerd)"
