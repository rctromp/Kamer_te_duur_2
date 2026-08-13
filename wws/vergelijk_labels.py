"""Zet het geadverteerde energielabel naast het officiele EP-Online-label.

Per kamer twee kolommen:
- label_geadverteerd : het label uit de Kamernet-advertentie (scrape)
- label_eponline     : het geregistreerde label uit EP-Online (op postcode + huisnummer)

Plus een status om ze te vergelijken:
- gelijk
- geadverteerd beter   -> verdacht: verhuurder claimt een beter label dan geregistreerd
- geadverteerd slechter
- niet in EP-Online / geen geadverteerd label

Output: ../data/labels_vergelijking.csv
"""

import csv
import os
import re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
KAMERS = os.path.join(BASE, "..", "data", "master_kamers.csv")
CACHE = os.path.join(BASE, "..", "data", "energielabel_cache.csv")
OUT = os.path.join(BASE, "..", "data", "labels_vergelijking.csv")

LABEL_VOLGORDE = ["A++++", "A+++", "A++", "A+", "A", "B", "C", "D", "E", "F", "G"]


def rang(label):
    l = str(label).strip().upper()
    return LABEL_VOLGORDE.index(l) if l in LABEL_VOLGORDE else None


def huisnummer(adres):
    m = re.search(r"\b(\d+)\b", str(adres))
    return m.group(1) if m else None


def norm_pc(pc):
    return str(pc).replace(" ", "").upper()


def main():
    # EP-Online-cache inlezen: (postcode, huisnummer) -> record
    cache = {}
    with open(CACHE, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            cache[(norm_pc(r["postcode"]), str(r["huisnummer"]).strip())] = r

    with open(KAMERS, newline="", encoding="utf-8") as fh:
        kamers = [r for r in csv.DictReader(fh) if r.get("type") == "kamer"]

    rijen = []
    for k in kamers:
        pc = norm_pc(k.get("postcode", ""))
        hn = huisnummer(k.get("adres"))
        adv = (k.get("energielabel") or "").strip().upper()

        c = cache.get((pc, hn))
        epo = (c.get("energielabel") or "").strip().upper() if c else ""
        bouwjaar = c.get("bouwjaar", "") if c else ""

        ra, re_ = rang(adv), rang(epo)
        if epo in ("", "NIET GEVONDEN", "FOUT"):
            status = "niet in EP-Online"
        elif not adv or adv in ("LEEG", "ONBEKEND"):
            status = "geen geadverteerd label"
        elif ra is None or re_ is None:
            status = "onbekend label"
        elif ra == re_:
            status = "gelijk"
        elif ra < re_:                    # lager indexnummer = beter label
            status = "geadverteerd beter"  # verdacht (nep-A)
        else:
            status = "geadverteerd slechter"

        rijen.append({
            "listing_id": k.get("listing_id", ""),
            "stad": k.get("stad", ""),
            "adres": k.get("adres", ""),
            "postcode": k.get("postcode", ""),
            "verhuurder_naam": k.get("verhuurder_naam", ""),
            "label_geadverteerd": adv,
            "label_eponline": epo,
            "bouwjaar_eponline": bouwjaar,
            "label_status": status,
            "url": k.get("url", ""),
        })

    velden = list(rijen[0].keys())
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=velden)
        w.writeheader()
        for r in rijen:
            w.writerow(r)

    # samenvatting
    c = Counter(r["label_status"] for r in rijen)
    print(f"Kamers: {len(rijen)}")
    for k, v in c.most_common():
        print(f"  {k}: {v}")
    beide = [r for r in rijen if r["label_status"] in
             ("gelijk", "geadverteerd beter", "geadverteerd slechter")]
    if beide:
        beter = sum(1 for r in beide if r["label_status"] == "geadverteerd beter")
        print(f"\nKamers met BEIDE labels: {len(beide)}")
        print(f"  geadverteerd BETER dan geregistreerd (verdacht): {beter} "
              f"({round(100 * beter / len(beide))}%)")
    print(f"\nOutput: {OUT}")


if __name__ == "__main__":
    main()
