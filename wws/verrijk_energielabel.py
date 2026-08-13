"""Haalt per adres het OFFICIELE energielabel op uit EP-Online (RVO).

Waarom: het WWS gebruikt niet het geadverteerde label, maar het geregistreerde
label uit EP-Online. Daarmee kunnen we (1) de energie nauwkeurig waarderen, en
(2) controleren of een verhuurder een beter label claimt dan geregistreerd staat.

Werking (zelfde opzet als verrijk_bouwjaar.py):
- Leest ../data/master_kamers.csv, houdt alleen de kamers over.
- Ontdubbelt op postcode + huisnummer.
- Vraagt per adres het label op bij de EP-Online API.
- Schrijft weg naar ../data/energielabel_cache.csv en is hervatbaar.

Vooraf nodig:
- Een gratis EP-Online API-sleutel: https://apikey.ep-online.nl  (via RVO;
  na aanvraag ~5-10 min actief). Zet die daarna in je terminal:
      export EP_ONLINE_API_KEY="jouw_sleutel"
- pip install requests

LET OP: controleer bij de eerste run of de veldnamen kloppen met de actuele API
(zie de Swagger: https://public.ep-online.nl/swagger/index.html). Het script
zoekt de velden hoofdletter-ongevoelig, maar de API kan wijzigen.
"""

import csv
import os
import re
import sys
import time

import requests

BASE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(BASE, "..", "data", "master_kamers.csv")
CACHE = os.path.join(BASE, "..", "data", "energielabel_cache.csv")

API_KEY = os.environ.get("EP_ONLINE_API_KEY")
URL = "https://public.ep-online.nl/api/v5/PandEnergielabel/Adres"
PAUZE_SECONDEN = 0.3


def huisnummer_uit_adres(adres):
    treffer = re.search(r"\b(\d+)\b", str(adres))
    return treffer.group(1) if treffer else None


def zoek_veld(obj, *fragmenten):
    """Zoekt in een dict de eerste waarde waarvan de sleutel een fragment bevat."""
    for sleutel, waarde in obj.items():
        laag = sleutel.lower()
        if any(fr in laag for fr in fragmenten):
            return waarde
    return None


def lees_cache():
    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                cache[(r["postcode"], r["huisnummer"])] = r
    return cache


def schrijf_cache(cache):
    velden = ["postcode", "huisnummer", "energielabel", "bouwjaar",
              "registratiedatum", "geldig_tot"]
    with open(CACHE, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=velden, extrasaction="ignore")
        w.writeheader()
        for r in sorted(cache.values(), key=lambda x: (x["postcode"], x["huisnummer"])):
            w.writerow(r)


def label_ophalen(postcode, huisnummer):
    """Vraagt het energielabel op bij EP-Online. Geeft een dict met label + datums."""
    leeg = {"energielabel": "niet gevonden", "bouwjaar": "",
            "registratiedatum": "", "geldig_tot": ""}
    headers = {"Authorization": API_KEY, "Accept": "application/json"}
    params = {"postcode": postcode.replace(" ", ""), "huisnummer": huisnummer}
    try:
        resp = requests.get(URL, headers=headers, params=params, timeout=15)
    except requests.RequestException:
        return {"energielabel": "fout", "registratiedatum": "", "geldig_tot": ""}
    if resp.status_code != 200:
        return {"energielabel": "fout", "registratiedatum": "", "geldig_tot": ""}

    data = resp.json()
    # de API geeft meestal een lijst met (soms) meerdere labels terug
    records = data if isinstance(data, list) else data.get("results", data.get("value", []))
    if not records:
        return leeg

    # neem het meest recent geregistreerde label
    def datum(rec):
        return str(zoek_veld(rec, "registratie", "opnamedatum") or "")
    beste = sorted(records, key=datum, reverse=True)[0]

    return {
        "energielabel": str(zoek_veld(beste, "energieklasse") or "").strip(),
        "bouwjaar": str(zoek_veld(beste, "bouwjaar") or "").strip(),
        "registratiedatum": str(zoek_veld(beste, "registratie") or "")[:10],
        "geldig_tot": str(zoek_veld(beste, "geldig") or "")[:10],
    }


def main():
    if not API_KEY:
        print("Geen EP_ONLINE_API_KEY. Zet eerst:  export EP_ONLINE_API_KEY=\"jouw_sleutel\"")
        sys.exit(1)

    with open(INPUT, newline="", encoding="utf-8") as fh:
        rijen = [r for r in csv.DictReader(fh) if r.get("type") == "kamer"]

    adressen = set()
    for r in rijen:
        postcode = (r.get("postcode") or "").strip()
        huisnummer = huisnummer_uit_adres(r.get("adres"))
        if postcode and huisnummer:
            adressen.add((postcode, huisnummer))

    cache = lees_cache()
    # opnieuw ophalen als het nog niet gedaan is, of als de vorige poging een
    # fout gaf (bv. tijdelijke API-fout of rate limiting).
    def klaar(a):
        r = cache.get(a)
        return r is not None and r.get("energielabel") != "fout"
    nog_te_doen = [a for a in adressen if not klaar(a)]
    print(f"Unieke adressen: {len(adressen)}  |  al in cache: {len(cache)}  |  op te halen: {len(nog_te_doen)}")

    for i, (postcode, huisnummer) in enumerate(nog_te_doen, 1):
        info = label_ophalen(postcode, huisnummer)
        info["postcode"] = postcode
        info["huisnummer"] = huisnummer
        cache[(postcode, huisnummer)] = info
        if i % 50 == 0:
            schrijf_cache(cache)
            print(f"  {i}/{len(nog_te_doen)} opgehaald...")
        time.sleep(PAUZE_SECONDEN)

    schrijf_cache(cache)
    gevonden = sum(1 for r in cache.values()
                   if r["energielabel"] not in ("niet gevonden", "fout", ""))
    print(f"Klaar. Label gevonden voor {gevonden} van {len(cache)} adressen.")
    print(f"Cache: {CACHE}")


if __name__ == "__main__":
    main()
