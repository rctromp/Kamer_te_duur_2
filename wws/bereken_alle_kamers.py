"""Doorrekening van alle berekenbare kamers, met TWEE energie-varianten.

1. CONSERVATIEF (ondergrens): energielabel = geadverteerd label, of C als het
   ontbreekt. Vult twijfel in het voordeel van de verhuurder.
2. DEFINITIEF (wettelijk): energielabel = officieel EP-Online-label; ontbreekt
   dat, dan het bouwjaar (EP-Online of BAG); ontbreekt ook dat, dan C.
   Dit volgt de methode van de Huurcommissie.

De WOZ staat op 14 (maximum, conservatief) en de keuken/badkamer-aannames zijn
luxe. Alleen de energiebron verschilt tussen de twee cijfers.

Output: ../data/kamers_berekend.csv  (met beide uitkomsten per kamer)
"""

import csv
import os
import re
from collections import defaultdict

from wws_puntenstelsel import bereken
from energie_tabellen import factor_voor_label, factor_voor_bouwjaar

BASE = os.path.dirname(os.path.abspath(__file__))
INPUT = os.path.join(BASE, "..", "data", "kamers_voor_wws.csv")
OUTPUT = os.path.join(BASE, "..", "data", "kamers_berekend.csv")
EPONLINE_CACHE = os.path.join(BASE, "..", "data", "energielabel_cache.csv")
BOUWJAAR_CACHE = os.path.join(BASE, "..", "data", "bouwjaar_cache.csv")


def _huisnummer(adres):
    m = re.search(r"\b(\d+)\b", str(adres))
    return m.group(1) if m else None


def _norm_pc(pc):
    return str(pc).replace(" ", "").upper()


def laad_eponline():
    """(postcode, huisnummer) -> {'label': geldig label of '', 'bouwjaar': str}."""
    d = {}
    if os.path.exists(EPONLINE_CACHE):
        with open(EPONLINE_CACHE, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                lab = (r.get("energielabel") or "").strip().upper()
                d[(_norm_pc(r.get("postcode", "")), str(r.get("huisnummer", "")).strip())] = {
                    "label": lab if factor_voor_label(lab) is not None else "",
                    "bouwjaar": str(r.get("bouwjaar", "")).strip(),
                }
    return d


def laad_bag_bouwjaar():
    """(postcode, huisnummer) -> bouwjaar (alleen echte jaartallen)."""
    d = {}
    if os.path.exists(BOUWJAAR_CACHE):
        with open(BOUWJAAR_CACHE, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                bj = str(r.get("bouwjaar", "")).strip()
                if bj.isdigit():
                    d[(_norm_pc(r.get("postcode", "")), str(r.get("huisnummer", "")).strip())] = bj
    return d


def factor_conservatief(adv_label):
    """Geadverteerd label, of C als het ontbreekt."""
    f = factor_voor_label(adv_label)
    if f is not None:
        return f, "geadverteerd"
    return factor_voor_label("C"), "aanname-C"


def factor_definitief(epo_label, bouwjaar, adv_label):
    """EP-Online-label -> bouwjaar -> geadverteerd label -> C."""
    f = factor_voor_label(epo_label)
    if f is not None:
        return f, "eponline-label"
    f = factor_voor_bouwjaar(bouwjaar)
    if f is not None:
        return f, "bouwjaar"
    f = factor_voor_label(adv_label)
    if f is not None:
        return f, "geadverteerd"
    return factor_voor_label("C"), "aanname-C"


def main():
    eponline = laad_eponline()
    bag = laad_bag_bouwjaar()

    with open(INPUT, newline="", encoding="utf-8") as fh:
        rijen = [r for r in csv.DictReader(fh) if r.get("berekenbaar") == "ja"]

    resultaten = []
    for r in rijen:
        sleutel = (_norm_pc(r.get("postcode", "")), _huisnummer(r.get("adres")))
        adv = (r.get("energielabel") or "").strip().upper()
        adv = adv if factor_voor_label(adv) is not None else ""

        epo_rec = eponline.get(sleutel, {})
        epo_label = epo_rec.get("label", "")
        bouwjaar = epo_rec.get("bouwjaar", "") or bag.get(sleutel, "")

        f_con, bron_con = factor_conservatief(adv)
        f_def, bron_def = factor_definitief(epo_label, bouwjaar, adv)

        gemeen = {
            "kamer_m2": r["oppervlakte"], "bewoners": r["bewoners"],
            "vraagprijs": r["huurprijs"], "keuken_gedeeld": r.get("keuken", ""),
            "badkamer_gedeeld": r.get("douche", ""), "toilet_gedeeld": r.get("toilet", ""),
        }
        try:
            res_con = bereken({**gemeen, "energie_factor": f_con})
            res_def = bereken({**gemeen, "energie_factor": f_def})
        except (ValueError, KeyError, ZeroDivisionError):
            continue

        inclusief = str(r.get("servicekosten_inbegrepen")).strip().lower() == "true"
        resultaten.append({
            "listing_id": r.get("listing_id", ""),
            "url": r.get("url", ""),
            "stad": r.get("stad", ""),
            "oppervlakte": r.get("oppervlakte", ""),
            "bewoners": r.get("bewoners", ""),
            "huurprijs": r.get("huurprijs", ""),
            "prijs_inclusief": "ja" if inclusief else "nee",
            "verhuurder_naam": r.get("verhuurder_naam", ""),
            "label_geadverteerd": adv,
            "label_eponline": epo_label,
            "bouwjaar": bouwjaar,
            "energiebron_definitief": bron_def,
            # conservatief
            "max_huur_conservatief": res_con["max_huur"],
            "te_duur_conservatief": "ja" if res_con.get("te_duur") else "nee",
            # definitief
            "max_huur_definitief": res_def["max_huur"],
            "verschil_euro_definitief": res_def.get("verschil_euro", ""),
            "verschil_pct_definitief": res_def.get("verschil_pct", ""),
            "te_duur_definitief": "ja" if res_def.get("te_duur") else "nee",
        })

    velden = list(resultaten[0].keys())
    with open(OUTPUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=velden, extrasaction="ignore")
        w.writeheader()
        for row in resultaten:
            w.writerow(row)

    # ---- samenvatting ----
    n = len(resultaten)
    con = sum(1 for r in resultaten if r["te_duur_conservatief"] == "ja")
    dfn = sum(1 for r in resultaten if r["te_duur_definitief"] == "ja")
    bronnen = defaultdict(int)
    for r in resultaten:
        bronnen[r["energiebron_definitief"]] += 1

    print(f"Doorgerekende kamers: {n}")
    print(f"Te duur CONSERVATIEF (geadverteerd/C): {con}  ({round(100*con/n)}%)")
    print(f"Te duur DEFINITIEF  (EP-Online>bouwjaar>C): {dfn}  ({round(100*dfn/n)}%)")
    print(f"\nEnergiebron in de definitieve berekening:")
    for k, v in sorted(bronnen.items(), key=lambda x: -x[1]):
        print(f"  {k:16}: {v}  ({round(100*v/n)}%)")
    print(f"\nWeggeschreven naar: {OUTPUT}")


if __name__ == "__main__":
    main()
