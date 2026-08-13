"""Bereidt de kamer-dataset voor op de WWS-berekening.

Wat het doet:
1. Leest de master-dataset (../data/master_kamers.csv).
2. Houdt alleen de listings van het type 'kamer' over (onzelfstandige woonruimte).
3. Bepaalt of de opgegeven oppervlakte bruikbaar is als kameroppervlakte:
   - bruikbaar  : 0 < oppervlakte <= 30 m2 (plausibel een kamer)
   - onbruikbaar: oppervlakte > 30 m2 (waarschijnlijk de hele woning)
4. Zet een extra vlag als het aantal huisgenoten bevestigt dat het de woning is
   (grote oppervlakte + meerdere huisgenoten).

Schrijft het resultaat naar ../data/kamers_voor_wws.csv (nieuw bestand; raakt de
bestaande data niet aan). De WWS-berekening gebruikt straks alleen de rijen met
oppervlakte_bruikbaar == 'ja'.
"""

import csv
import os

BASE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(BASE, "..", "data", "master_kamers.csv")
OUTPUT = os.path.join(BASE, "..", "data", "kamers_voor_wws.csv")

# grenzen
MAX_KAMER_M2 = 30          # boven deze oppervlakte: waarschijnlijk de hele woning
HUISGENOTEN_BEVESTIGT = 3  # zoveel huisgenoten bij grote oppervlakte = vrijwel zeker woning


def naar_getal(waarde):
    try:
        return float(str(waarde).strip().replace(",", "."))
    except (ValueError, AttributeError):
        return None


def beoordeel(oppervlakte, huisgenoten):
    """Geeft (bruikbaar_ja_nee, oordeel-tekst) terug voor één kamer."""
    if oppervlakte is None or oppervlakte <= 0:
        return "nee", "geen oppervlakte ingevuld"

    if oppervlakte <= MAX_KAMER_M2:
        return "ja", f"plausibel een kamer ({oppervlakte:g} m2)"

    # oppervlakte is groot -> waarschijnlijk de hele woning
    if huisgenoten is not None and huisgenoten >= HUISGENOTEN_BEVESTIGT:
        return "nee", (f"vrijwel zeker woning: {oppervlakte:g} m2 bij "
                       f"{int(huisgenoten)} huisgenoten")
    return "nee", f"mogelijk woning: {oppervlakte:g} m2 (handmatig checken)"


def main():
    with open(INPUT, newline="", encoding="utf-8") as fh:
        rijen = list(csv.DictReader(fh))

    kamers = [r for r in rijen if r.get("type") == "kamer"]

    resultaat = []
    for r in kamers:
        oppervlakte = naar_getal(r.get("oppervlakte"))
        huisgenoten = naar_getal(r.get("aantal_huisgenoten"))
        bruikbaar, oordeel = beoordeel(oppervlakte, huisgenoten)
        r["oppervlakte_bruikbaar"] = bruikbaar
        r["oordeel_oppervlakte"] = oordeel

        # bewoners = aantal huisgenoten + 1 (huurder zelf). Onbekend -> leeg laten.
        if huisgenoten is not None:
            r["bewoners"] = int(huisgenoten) + 1
        else:
            r["bewoners"] = ""

        # een kamer is pas te berekenen als zowel de oppervlakte bruikbaar is
        # als het aantal bewoners bekend is.
        if bruikbaar == "ja" and r["bewoners"] != "":
            r["berekenbaar"] = "ja"
        else:
            r["berekenbaar"] = "nee"

        resultaat.append(r)

    # wegschrijven
    velden = list(resultaat[0].keys())
    with open(OUTPUT, "w", newline="", encoding="utf-8") as fh:
        schrijver = csv.DictWriter(fh, fieldnames=velden, extrasaction="ignore")
        schrijver.writeheader()
        for r in resultaat:
            schrijver.writerow(r)

    # samenvatting
    totaal = len(resultaat)
    bruikbaar = sum(1 for r in resultaat if r["oppervlakte_bruikbaar"] == "ja")
    zeker_woning = sum(1 for r in resultaat
                       if r["oordeel_oppervlakte"].startswith("vrijwel zeker"))
    mogelijk_woning = sum(1 for r in resultaat
                          if r["oordeel_oppervlakte"].startswith("mogelijk"))
    geen_opp = sum(1 for r in resultaat
                   if r["oordeel_oppervlakte"].startswith("geen"))

    bewoners_bekend = sum(1 for r in resultaat if r["bewoners"] != "")
    berekenbaar = sum(1 for r in resultaat if r["berekenbaar"] == "ja")

    print(f"Kamers in dataset      : {totaal}")
    print(f"Bruikbare oppervlakte  : {bruikbaar}  ({round(100*bruikbaar/totaal)}%)")
    print(f"Valt af (te groot e.d.): {totaal - bruikbaar}")
    print(f"  - vrijwel zeker woning (bevestigd door huisgenoten): {zeker_woning}")
    print(f"  - mogelijk woning (handmatig checken)              : {mogelijk_woning}")
    print(f"  - geen oppervlakte ingevuld                        : {geen_opp}")
    print(f"Aantal bewoners bekend : {bewoners_bekend}  ({round(100*bewoners_bekend/totaal)}%)")
    print(f"BEREKENBAAR (oppervlakte bruikbaar EN bewoners bekend): {berekenbaar}"
          f"  ({round(100*berekenbaar/totaal)}%)")
    print(f"\nWeggeschreven naar: {OUTPUT}")


if __name__ == "__main__":
    main()
