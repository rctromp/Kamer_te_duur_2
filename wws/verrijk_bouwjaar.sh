#!/bin/bash
# Haalt het bouwjaar op uit de BAG (Kadaster) voor de adressen die nog geen
# bouwjaar via EP-Online hebben. Hervatbaar: al opgehaalde adressen worden
# overgeslagen.
#
# Gebruik:
#   export BAG_API_KEY="jouw_sleutel"
#   ./verrijk_bouwjaar.sh
set -e
cd "$(dirname "$0")"          # naar de wws-map

if [ -z "$BAG_API_KEY" ]; then
  echo "Geen sleutel gevonden. Zet 'm eerst:"
  echo '   export BAG_API_KEY="jouw_sleutel"'
  exit 1
fi

echo "==> Venv activeren..."
source ../.venv/bin/activate

echo "==> Bouwjaren ophalen uit de BAG (hervatbaar met Ctrl-C)..."
python verrijk_bouwjaar.py

echo
echo "==> Klaar. Laat me weten wat de eindregel zegt, dan bouw ik de"
echo "    definitieve berekening (EP-Online-label -> bouwjaar -> C)."
