#!/usr/bin/env python3
"""Voeg alle gedateerde scrape-snapshots samen tot EEN master-dataset.

- Leest alle CSV's in data/snapshots/.
- Eén rij per uniek listing_id (geen dubbelingen).
- first_seen / last_seen op basis van scrape_datum in de snapshots.
- Bij een herhaald listing_id worden de eigenschappen ververst naar de
  meest recente snapshot, BEHALVE de prijs: daarvoor wordt de HOOGSTE
  waarde gepakt die ooit voor die kamer is gezien (huurprijs en huurprijs_totaal).
- Markeert mogelijke herplaatsingen: dezelfde fysieke kamer (zelfde postcode +
  adres + verhuurder-id + oppervlakte) die onder een ander listing_id terugkomt.

Output: data/master_kamers.csv
"""
import csv
import glob
import os
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
SNAP_DIR = os.path.join(BASE, "data", "snapshots")
MASTER = os.path.join(BASE, "data", "master_kamers.csv")


def load_rows():
    files = sorted(glob.glob(os.path.join(SNAP_DIR, "*.csv")))
    rows = []
    for f in files:
        with open(f, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                rows.append(r)
    return rows, files


def main():
    rows, files = load_rows()
    if not rows:
        print(f"Geen snapshots gevonden in {SNAP_DIR}")
        return

    by_id = {}
    for r in rows:
        lid = (r.get("listing_id") or "").strip()
        if not lid:
            continue
        d = (r.get("scrape_datum") or "").strip()
        if lid not in by_id:
            r["first_seen"] = d
            r["last_seen"] = d
            by_id[lid] = r
        else:
            ex = by_id[lid]
            if d and (not ex.get("first_seen") or d < ex["first_seen"]):
                ex["first_seen"] = d
            if d and (not ex.get("last_seen") or d > ex["last_seen"]):
                ex["last_seen"] = d
                # ververs eigenschappen naar de meest recente snapshot
                for k, v in r.items():
                    if k not in ("first_seen", "last_seen"):
                        ex[k] = v

    # --- prijs: pak de HOOGSTE waarde over alle snapshots (niet overschrijven) ---
    def to_num(v):
        try:
            return float(str(v).strip().replace(",", "."))
        except (ValueError, AttributeError):
            return None

    def fmt(x):
        return int(x) if float(x).is_integer() else x

    max_price, max_total = {}, {}
    for r in rows:
        lid = (r.get("listing_id") or "").strip()
        if not lid:
            continue
        p = to_num(r.get("huurprijs"))
        t = to_num(r.get("huurprijs_totaal"))
        if p is not None and (lid not in max_price or p > max_price[lid]):
            max_price[lid] = p
        if t is not None and (lid not in max_total or t > max_total[lid]):
            max_total[lid] = t
    for lid, r in by_id.items():
        if lid in max_price:
            r["huurprijs"] = fmt(max_price[lid])
        if lid in max_total:
            r["huurprijs_totaal"] = fmt(max_total[lid])

    master = list(by_id.values())

    # --- mogelijke herplaatsingen markeren ---
    def norm(s):
        return (s or "").strip().lower()

    groups = defaultdict(list)
    for r in master:
        key = (norm(r.get("postcode")), norm(r.get("adres")),
               norm(r.get("verhuurder_id")), norm(r.get("oppervlakte")))
        if key[0] and key[1]:  # alleen groeperen bij voldoende complete sleutel
            groups[key].append(r)

    gid = 0
    for key, members in groups.items():
        if len(members) > 1:
            gid += 1
            for m in members:
                m["repost_groep"] = gid
                m["mogelijke_repost"] = "ja"
    for r in master:
        r.setdefault("repost_groep", "")
        r.setdefault("mogelijke_repost", "")

    # --- wegschrijven ---
    base_fields = list(rows[0].keys())
    extra = ["first_seen", "last_seen", "mogelijke_repost", "repost_groep"]
    fields = base_fields + [e for e in extra if e not in base_fields]
    os.makedirs(os.path.dirname(MASTER), exist_ok=True)
    with open(MASTER, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in master:
            w.writerow(r)

    reposts = sum(1 for r in master if r.get("mogelijke_repost") == "ja")
    print(f"Snapshots samengevoegd : {len(files)}")
    print(f"Rijen in alle snapshots: {len(rows)}")
    print(f"Unieke kamers (master) : {len(master)}")
    print(f"Mogelijke herplaatsingen: {reposts} (in {gid} groepen)")
    print(f"Master weggeschreven    : {MASTER}")


if __name__ == "__main__":
    main()
