"""Haalt per adres het bouwjaar op uit de BAG (Kadaster) en bewaart dat in een cache.

Waarom: het WWS bepaalt de energiewaardering op basis van het energielabel, en
waar dat ontbreekt op basis van het bouwjaar. Met het bouwjaar kunnen we (1) de
kamers zonder label alsnog waarderen, en (2) de geclaimde labels controleren
(label A op een pand uit 1930 = verdacht).

Werking:
- Leest ../data/master_kamers.csv, houdt alleen de kamers over.
- Haalt uit elk adres het huisnummer, en ontdubbelt op postcode + huisnummer
  (meerdere kamers in hetzelfde pand = één bevraging).
- Vraagt per uniek adres het bouwjaar op bij de BAG-API.
- Schrijft de resultaten weg in ../data/bouwjaar_cache.csv (postcode, huisnummer,
  bouwjaar). Het script is hervatbaar: al opgehaalde adressen worden overgeslagen.

Vooraf nodig:
- Een gratis BAG-API-sleutel van het Kadaster:
  https://www.kadaster.nl/zakelijk/producten/adressen-en-gebouwen/bag-api
  Zet die daarna in je terminal:   export BAG_API_KEY="jouw_sleutel"
- pip install requests
"""

import csv
import os
import re
import sys
import time

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(BASE, "..", "data", "master_kamers.csv")
CACHE = os.path.join(BASE, "..", "data", "bouwjaar_cache.csv")
EPONLINE_CACHE = os.path.join(BASE, "..", "data", "energielabel_cache.csv")

API_KEY = os.environ.get("BAG_API_KEY")
URL = "https://api.bag.kadaster.nl/lvbag/individuelebevragingen/v2/adressenuitgebreid"
PAUZE_SECONDEN = 0.3   # beleefd tempo richting de BAG


def huisnummer_uit_adres(adres):
    """Plukt het eerste losse getal (het huisnummer) uit een adres als 'Straat 76'."""
    treffer = re.search(r"\b(\d+)\b", str(adres))
    if treffer:
        return treffer.group(1)
    return None


def adressen_met_bouwjaar_uit_eponline():
    """Adressen waarvoor EP-Online al een bouwjaar gaf; die hoeven we niet bij de BAG te halen."""
    bekend = set()
    if os.path.exists(EPONLINE_CACHE):
        with open(EPONLINE_CACHE, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if str(r.get("bouwjaar", "")).strip().isdigit():
                    bekend.add((r["postcode"], r["huisnummer"]))
    return bekend


def lees_cache():
    """Leest de al opgehaalde bouwjaren in (postcode+huisnummer -> bouwjaar)."""
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                sleutel = (r["postcode"], r["huisnummer"])
                cache[sleutel] = r["bouwjaar"]
    return cache


def schrijf_cache(cache):
    with open(CACHE, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["postcode", "huisnummer", "bouwjaar"])
        for (postcode, huisnummer), bouwjaar in sorted(cache.items()):
            w.writerow([postcode, huisnummer, bouwjaar])


def bouwjaar_ophalen(postcode, huisnummer):
    """Vraagt het bouwjaar op bij de BAG. Geeft een jaartal, 'niet gevonden' of 'fout'."""
    headers = {
        "X-Api-Key": API_KEY,
        "Accept": "application/hal+json",
        "Accept-Crs": "epsg:28992",
    }
    params = {"postcode": postcode.replace(" ", ""), "huisnummer": huisnummer}
    try:
        resp = requests.get(URL, headers=headers, params=params, timeout=15)
    except requests.RequestException:
        return "fout"
    if resp.status_code != 200:
        return "fout"

    adressen = resp.json().get("_embedded", {}).get("adressen", [])
    if not adressen:
        return "niet gevonden"

    # oorspronkelijkBouwjaar is een lijst (een adres kan bij meerdere panden horen).
    # We nemen het oudste bouwjaar; dat is het meest conservatief voor de energie.
    jaren = adressen[0].get("oorspronkelijkBouwjaar")
    if isinstance(jaren, list) and jaren:
        return str(min(int(j) for j in jaren))
    if jaren:
        return str(jaren)
    return "niet gevonden"


def main():
    if not API_KEY:
        print("Geen BAG_API_KEY gevonden. Zet eerst:  export BAG_API_KEY=\"jouw_sleutel\"")
        sys.exit(1)

    with open(INPUT, newline="", encoding="utf-8") as fh:
        rijen = [r for r in csv.DictReader(fh) if r.get("type") == "kamer"]

    # unieke adressen verzamelen
    adressen = set()
    for r in rijen:
        postcode = (r.get("postcode") or "").strip()
        huisnummer = huisnummer_uit_adres(r.get("adres"))
        if postcode and huisnummer:
            adressen.add((postcode, huisnummer))

    cache = lees_cache()
    via_eponline = adressen_met_bouwjaar_uit_eponline() & adressen

    # opnieuw proberen als het nog niet gedaan is, of als de vorige poging een
    # fout gaf (bv. sleutel was nog niet actief, of tijdelijke API-fout).
    def klaar(a):
        return a in cache and cache[a] != "fout"

    nog_te_doen = [a for a in adressen if not klaar(a) and a not in via_eponline]
    print(f"Unieke adressen            : {len(adressen)}")
    print(f"  al bouwjaar via EP-Online: {len(via_eponline)}")
    print(f"  al in BAG-cache          : {len(cache)}")
    print(f"  nog op te halen bij BAG  : {len(nog_te_doen)}")

    for i, (postcode, huisnummer) in enumerate(nog_te_doen, 1):
        cache[(postcode, huisnummer)] = bouwjaar_ophalen(postcode, huisnummer)
        if i % 50 == 0:
            schrijf_cache(cache)
            print(f"  {i}/{len(nog_te_doen)} opgehaald...")
        time.sleep(PAUZE_SECONDEN)

    schrijf_cache(cache)
    gevonden = sum(1 for v in cache.values() if v.isdigit())
    print(f"Klaar. Bouwjaar gevonden voor {gevonden} van {len(cache)} adressen.")
    print(f"Cache: {CACHE}")


if __name__ == "__main__":
    main()
