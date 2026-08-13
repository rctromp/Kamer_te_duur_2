"""Voorlopige doorrekening: past de WWS-calculator toe op alle berekenbare kamers.

Leest kamers_voor_wws.csv, rekent elke kamer met berekenbaar == 'ja' door, en
schrijft de resultaten naar kamers_berekend.csv. Print daarna een samenvatting
(% te duur, totaal en per stad).

LET OP (voorlopig):
- Energie gebruikt nog de oude sheet-formule; de echte label-berekening volgt.
- De prijsvergelijking gebruikt de gevraagde huur. Waar servicekosten inbegrepen
  zijn, is 'te duur' een conservatieve ondergrens (inclusief-prijs vs. max kale huur):
  ligt de inclusieve prijs al boven het maximum, dan is de kamer sowieso te duur.
"""

import csv
import os
from collections import defaultdict

from wws_puntenstelsel import bereken

BASE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(BASE, "..", "data", "kamers_voor_wws.csv")
OUTPUT = os.path.join(BASE, "..", "data", "kamers_berekend.csv")


def main():
    with open(INPUT, newline="", encoding="utf-8") as fh:
        rijen = [r for r in csv.DictReader(fh) if r.get("berekenbaar") == "ja"]

    resultaten = []
    for r in rijen:
        invoer = {
            "kamer_m2": r["oppervlakte"],
            "bewoners": r["bewoners"],
            "vraagprijs": r["huurprijs"],
            "keuken_gedeeld": r.get("keuken", ""),
            "badkamer_gedeeld": r.get("douche", ""),   # scrape: 'douche' = badkamer
            "toilet_gedeeld": r.get("toilet", ""),
            "energielabel": r.get("energielabel", ""), # geadverteerd label
        }
        try:
            res = bereken(invoer)
        except (ValueError, KeyError, ZeroDivisionError):
            continue

        inclusief = str(r.get("servicekosten_inbegrepen")).strip().lower() == "true"
        uit = {
            "listing_id": r.get("listing_id", ""),
            "url": r.get("url", ""),
            "stad": r.get("stad", ""),
            "oppervlakte": r.get("oppervlakte", ""),
            "bewoners": r.get("bewoners", ""),
            "huurprijs": r.get("huurprijs", ""),
            "prijs_inclusief": "ja" if inclusief else "nee",
            "energielabel_advertentie": r.get("energielabel", ""),
            "puntentotaal": round(res["totaal"], 1),
            "max_huur": res["max_huur"],
            "verschil_euro": res.get("verschil_euro", ""),
            "verschil_pct": res.get("verschil_pct", ""),
            "te_duur": "ja" if res.get("te_duur") else "nee",
            "verhuurder_naam": r.get("verhuurder_naam", ""),
        }
        resultaten.append(uit)

    # wegschrijven
    velden = list(resultaten[0].keys())
    with open(OUTPUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=velden, extrasaction="ignore")
        w.writeheader()
        for r in resultaten:
            w.writerow(r)

    # ---- samenvatting ----
    n = len(resultaten)
    te_duur = sum(1 for r in resultaten if r["te_duur"] == "ja")

    # schoon deel: alleen kamers waar de prijs kaal is (servicekosten niet inbegrepen)
    kaal = [r for r in resultaten if r["prijs_inclusief"] == "nee"]
    kaal_te_duur = sum(1 for r in kaal if r["te_duur"] == "ja")

    print("=== DOORREKENING (energie op geadverteerd label, WOZ=14) ===")
    print(f"Doorgerekende kamers: {n}")
    print(f"Te duur (alle)      : {te_duur}  ({round(100*te_duur/n)}%)")
    if kaal:
        print(f"Te duur (alleen kale huur, n={len(kaal)}): {kaal_te_duur}  ({round(100*kaal_te_duur/len(kaal))}%)")
    print()
    print("Per stad (minimaal 20 kamers):")
    per_stad = defaultdict(lambda: [0, 0])
    for r in resultaten:
        per_stad[r["stad"]][0] += 1
        if r["te_duur"] == "ja":
            per_stad[r["stad"]][1] += 1
    for stad, (tot, duur) in sorted(per_stad.items(), key=lambda x: -x[1][0]):
        if tot >= 20:
            print(f"  {stad:16} {duur:>4}/{tot:<4}  te duur: {round(100*duur/tot)}%")

    print(f"\nWeggeschreven naar: {OUTPUT}")


if __name__ == "__main__":
    main()
