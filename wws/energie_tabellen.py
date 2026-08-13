"""Officiele energie-tabellen voor onzelfstandige woonruimte.

Bron: Beleidsboek Waarderingsstelsel onzelfstandige woonruimte, Huurcommissie,
versie januari 2026, rubriek 4 (Energieprestatie).

Rekenregel: energiepunten = (prive m2 + toegerekende gemeenschappelijke m2) x factor.
Waar geen geldig energielabel is, bepaalt het bouwjaar de factor.
Uitzondering: bij een monument worden geen minpunten toegekend (dan 0).
"""

# Energielabel (NTA 8800, afgegeven op of na 1-1-2021) -> punten per m2
LABEL_PER_M2 = {
    "A++++": 1.00,
    "A+++": 0.95,
    "A++": 0.85,
    "A+": 0.75,
    "A": 0.65,
    "B": 0.50,
    "C": 0.35,
    "D": 0.20,
    "E": -0.05,
    "F": -0.10,
    "G": -0.15,
}

# Bouwjaar -> punten per m2 (fallback als er geen geldig label is)
# (ondergrens_jaar, factor); gesorteerd van nieuw naar oud.
BOUWJAAR_PER_M2 = [
    (2002, 0.65),   # 2002 en later
    (2000, 0.50),   # 2000 t/m 2001
    (1992, 0.35),   # 1992 t/m 1999
    (1984, 0.20),   # 1984 t/m 1991
    (1979, -0.05),  # 1979 t/m 1983
    (1977, -0.10),  # 1977 t/m 1978
    (0,    -0.15),  # 1976 of ouder
]


def factor_voor_label(label):
    """Geeft de punten-per-m2 factor voor een energielabel, of None als onbekend."""
    if label is None:
        return None
    sleutel = str(label).strip().upper()
    return LABEL_PER_M2.get(sleutel)


def factor_voor_bouwjaar(bouwjaar):
    """Geeft de punten-per-m2 factor op basis van het bouwjaar, of None als onbekend."""
    try:
        jaar = int(str(bouwjaar).strip())
    except (ValueError, AttributeError, TypeError):
        return None
    for ondergrens, factor in BOUWJAAR_PER_M2:
        if jaar >= ondergrens:
            return factor
    return -0.15
