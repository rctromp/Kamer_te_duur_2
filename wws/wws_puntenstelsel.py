"""WWS-puntencalculator voor onzelfstandige woonruimte (kamers).

Dit is een 1-op-1 vertaling van de formules in 'Puntenstelsel.xlsx' (tabblad
'Sheet 1', rij 2) naar Python. De rekenlogica is exact zoals in de Excel.

Bewust leesbaar/beginner-vriendelijk geschreven: overal tussenstappen met
duidelijke variabelen, en per functie één return aan het eind.

Bij elke functie staat tussen haakjes welke Excel-kolom hij nabouwt.
WOZ (kolom CB) is in de sheet een handmatig getal; hier een invoerveld met
standaard 0 (= 'zonder WOZ').
"""

import os
import sys

# zorg dat we huurprijstabel.py naast dit bestand kunnen importeren
huidige_map = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, huidige_map)
from huurprijstabel import HUURPRIJSTABEL_2024  # noqa: E402
from energie_tabellen import factor_voor_label  # noqa: E402


# ---------------------------------------------------------------------------
# Kleine hulpjes
# ---------------------------------------------------------------------------

def is_ja(waarde):
    """Geeft True als de cel 'ja' is (hoofdletters en spaties maken niet uit)."""
    tekst = str(waarde).strip().lower()
    if tekst == "ja":
        return True
    else:
        return False


def naar_getal(waarde):
    """Zet een cel om naar een getal. Lege of ongeldige cel wordt 0."""
    try:
        schoon = str(waarde).strip().replace(",", ".")
        return float(schoon)
    except (ValueError, AttributeError):
        return 0.0


def aanrecht_punten(label):
    """Tabblad 'Sheet1': aanrechtlengte-label -> punten."""
    label = str(label).strip().upper()
    if label == "A":
        return 0        # minder dan 1 meter
    elif label == "B":
        return 4        # 1 tot 2 meter
    elif label == "C":
        return 7        # 2 tot 3 meter
    elif label == "D":
        return 10       # 3 meter en meer
    else:
        return 0


def deler_voor(status, bewoners):
    """Bepaalt waardoor de punten van een voorziening gedeeld worden.

    De status komt uit de scrape (velden keuken/douche/toilet: Gedeeld/Prive/Geen):
    - 'geen'    -> None      (voorziening ontbreekt: 0 punten)
    - 'prive'   -> 1         (privé: de huurder krijgt de volledige punten)
    - 'gedeeld' -> bewoners  (gedeeld: punten delen door het aantal bewoners)

    Onbekend valt terug op 'gedeeld' (de gangbare situatie bij kamers).
    """
    tekst = str(status).strip().lower()
    if tekst == "geen":
        return None
    if tekst in ("prive", "privé", "prive "):
        return 1
    return bewoners


# ---------------------------------------------------------------------------
# Standaardaannames
# ---------------------------------------------------------------------------
# We hebben lang niet alle keuken-/badkamergegevens in de scrape. Daarom vullen
# we die aan met vaste aannames. De aannames zijn 'luxe maar realistisch': ze
# vallen steeds in het VOORDEEL van de verhuurder (meer punten -> hogere
# maximale huur), zodat een 'te duur'-oordeel extra streng en onaanvechtbaar is.
#
# Alleen 'kamer_m2' en 'bewoners' zijn verplicht; al het andere heeft een default.

STANDAARD_AANNAMES = {
    # -- aannames die punten opleveren in het totaal (in voordeel verhuurder) --
    "kamer_verwarmd": "ja",                 # kamer is verwarmd (+2 punten)
    "aanrecht_label": "C",                  # aanrecht 2-3 m -> 7 punten (keuken telt 14)
    "badkamer_bad_en_aparte_douche": "ja",  # duurste sanitair aangenomen
    "toilet_verwarmd": "ja",
    "toilet_wastafel": "ja",
    "woonkamer_m2": "onbekend",             # onbekend -> valt terug op 5 punten
    # -- kleine aannames voor ontbrekende maten --
    "toilet_m2": 1.5,
    # buitenruimte-aanname (staat niet in de scrape): privé-balkon van 3 m2 +
    # gedeelde fietsenberging van 6 m2. Levert 4,55 punten bij 3 bewoners.
    "balkon_m2": 3,
    "fietsenberging_m2": 6,
    "keuken_m2": 10,                        # nodig voor de energieformule
    # WOZ voor kamers is altijd 10, 12 of 14 punten; we nemen conservatief 14 (het
    # maximum, in het voordeel van de verhuurder -> strengste 'te duur'-lat).
    "woz_punten": 14,
    # -- gedeeld/prive/geen: komt straks uit de scrape (velden keuken, douche, toilet);
    #    default 'gedeeld', de gangbare situatie bij kamers --
    "keuken_gedeeld": "gedeeld",
    "badkamer_gedeeld": "gedeeld",
    "toilet_gedeeld": "gedeeld",
    # energielabel: wordt door de runner gezet (EP-Online of geadverteerd).
    # Leeg = geen geldig label = 0 energiepunten (geen aanname meer).
    "energielabel": "",
    # -- luxe keuken, realistisch uitgerust (details staan vaak niet in de
    #    advertentie): verwarmd, aanrecht 2-3 m, afzuigkap, inductie,
    #    eenhandsmengkraan, inbouwkoelkast, inbouwvrieskast, inbouwmagnetron,
    #    inbouwvaatwasmachine en extra kastruimte. De voorzieningen komen samen
    #    boven de 7, maar worden in het puntenstelsel gemaximeerd op de
    #    aanrechtpunten (7). Daarom telt in het totaal alleen de max-kolom mee
    #    (aanrecht x 2 = 14, gedeeld door bewoners). --
    "keuken_verwarmd": "ja", "afzuiginstallatie": "ja", "inductie": "ja",
    "eenhandsmengkraan": "ja", "inbouwkoelkast": "ja", "inbouw_vrieskast": "ja",
    "inbouwmagnetron": "ja", "inbouwoven_gas": "nee", "inbouwoven_elektrisch": "nee",
    "inbouwvaatwasser": "ja", "extra_kastruimte": "ja",
    # -- luxe badkamer, samen met een specialist ingevuld: 8 m2, bad met aparte
    #    douche, bubbelbad, afscheiding, verwarmd, radiator, wastafelkast, etc. --
    "badkamer_m2": 8, "badkamer_verwarmd": "ja", "badkamer_douche": "nee",
    "badkamer_bad_met_douche": "nee", "badkamer_toilet": "nee",
    "badkamer_hangend_toilet": "nee", "badkamer_afscheiding_douche": "ja",
    "badkamer_bubbelbad": "ja", "badkamer_stopcontact": "ja",
    "badkamer_wastafel": "ja", "badkamer_eenhandsmengkraan": "ja",
    "badkamer_thermomengkraan": "nee", "badkamer_meerpersoons_wastafel": "nee",
    "badkamer_wastafelkast": "ja", "badkamer_kastruimte": "ja",
    "badkamer_handdoekenradiator": "ja",
}


# ---------------------------------------------------------------------------
# De rubrieken (elke functie = één kolom uit de Excel)
# ---------------------------------------------------------------------------

def punten_kamer(kamer):
    """Kolom K:  kamer-m2 + 2 punten als de kamer verwarmd is."""
    punten = naar_getal(kamer["kamer_m2"])
    if is_ja(kamer["kamer_verwarmd"]):
        punten = punten + 2
    return punten


def punten_woonkamer(kamer, bewoners):
    """Kolom M: punten voor de gedeelde woonkamer.

    Drie situaties:
    - 'nee'      -> er is geen woonkamer: 0 punten.
    - een getal  -> oppervlakte bekend: m2 gedeeld door bewoners (1 punt per m2).
    - leeg/onbekend -> we weten de m2 niet: dan gebruiken we de aanname van
      5 punten. Dat komt overeen met ongeveer 5 m2 woonkamer per persoon
      (bv. 20 m2 / 4 bewoners = 5), een redelijk gemiddelde voor een studentenhuis.
    """
    aanname_bij_onbekend = 5

    waarde = kamer.get("woonkamer_m2", "")
    tekst = str(waarde).strip().lower()

    # geen woonkamer
    if tekst == "nee":
        return 0.0

    # oppervlakte niet ingevuld of expliciet onbekend -> aanname gebruiken
    if tekst == "" or tekst == "onbekend":
        return aanname_bij_onbekend

    # oppervlakte bekend -> echte berekening
    oppervlakte = naar_getal(kamer["woonkamer_m2"])
    if oppervlakte <= 0:
        return aanname_bij_onbekend
    punten = oppervlakte / bewoners
    return punten


def punten_keuken_detail(kamer, bewoners):
    """Kolom AI:  keuken-m2 plus alle voorzieningen.

    De punten worden gedeeld door de deler die bij de keuken hoort (gedeeld ->
    bewoners, prive -> 1, geen -> 0 punten). Dit is de detailkolom; het TOTAAL
    gebruikt de 'max'-kolom hieronder.
    """
    deler = deler_voor(kamer.get("keuken_gedeeld", "gedeeld"), bewoners)
    if deler is None:
        return 0.0

    punten = naar_getal(kamer["keuken_m2"]) / deler

    if is_ja(kamer["keuken_verwarmd"]):
        punten = punten + 2 / deler
    if is_ja(kamer["afzuiginstallatie"]):
        punten = punten + 0.75 / deler
    if is_ja(kamer["inductie"]):
        punten = punten + 1.75 / deler
    if is_ja(kamer["eenhandsmengkraan"]):
        punten = punten + 1 / deler
    if is_ja(kamer["inbouwkoelkast"]):
        punten = punten + 1 / deler
    if is_ja(kamer["inbouw_vrieskast"]):
        punten = punten + 0.75 / deler
    if is_ja(kamer["inbouwmagnetron"]):
        punten = punten + 1 / deler
    if is_ja(kamer["inbouwoven_gas"]):
        punten = punten + 1 / deler
    if is_ja(kamer["inbouwoven_elektrisch"]):
        punten = punten + 1 / deler
    if is_ja(kamer["inbouwvaatwasser"]):
        punten = punten + 1 / deler
    if is_ja(kamer["extra_kastruimte"]):
        punten = punten + 0.5 / deler

    return punten


def punten_keuken_max(kamer, bewoners):
    """Kolom AJ:  aanrechtpunten x 2, gedeeld door de deler van de keuken.

    Geen keuken -> 0 punten; prive -> volledige punten; gedeeld -> door bewoners.
    (In de sheet ving deze formule alleen label 'C' af; hier gebruiken we de
    opzoektabel zodat het voor elk label werkt. Deze kolom telt mee in het totaal.)
    """
    deler = deler_voor(kamer.get("keuken_gedeeld", "gedeeld"), bewoners)
    if deler is None:
        return 0.0
    aanrecht = aanrecht_punten(kamer["aanrecht_label"])
    punten = aanrecht * 2 / deler
    return punten


def punten_badkamer_detail(kamer, bewoners):
    """Kolom BD:  badkamer-m2 plus alle voorzieningen, gedeeld door bewoners.

    (Gedetailleerd; telt net als bij de keuken NIET mee in het totaal.)
    """
    deler = deler_voor(kamer.get("badkamer_gedeeld", "gedeeld"), bewoners)
    if deler is None:
        return 0.0

    punten = naar_getal(kamer["badkamer_m2"]) / deler

    if is_ja(kamer["badkamer_verwarmd"]):
        punten = punten + 2 / deler
    if is_ja(kamer["badkamer_douche"]):
        punten = punten + 3 / deler
    if is_ja(kamer["badkamer_bad_met_douche"]):
        punten = punten + 6 / deler
    if is_ja(kamer["badkamer_bad_en_aparte_douche"]):
        punten = punten + 8 / deler
    if is_ja(kamer["badkamer_toilet"]):
        punten = punten + 3 / deler
    if is_ja(kamer["badkamer_hangend_toilet"]):
        punten = punten + 0.75 / deler
    if is_ja(kamer["badkamer_afscheiding_douche"]):
        punten = punten + 1.25 / deler
    if is_ja(kamer["badkamer_bubbelbad"]):
        punten = punten + 1.5 / deler
    if is_ja(kamer["badkamer_stopcontact"]):
        punten = punten + 0.25 / deler
    if is_ja(kamer["badkamer_wastafel"]):
        punten = punten + 1 / deler
    if is_ja(kamer["badkamer_eenhandsmengkraan"]):
        punten = punten + 0.25 / deler
    if is_ja(kamer["badkamer_thermomengkraan"]):
        punten = punten + 0.5 / deler
    if is_ja(kamer["badkamer_meerpersoons_wastafel"]):
        punten = punten + 1.5 / deler
    if is_ja(kamer["badkamer_wastafelkast"]):
        punten = punten + 1 / deler
    if is_ja(kamer["badkamer_kastruimte"]):
        punten = punten + 0.75 / deler
    if is_ja(kamer["badkamer_handdoekenradiator"]):
        punten = punten + 0.75 / deler

    return punten


def punten_badkamer_max(kamer, bewoners):
    """Kolom BE:  6 punten als er een bad met aparte douche is, x 2, / deler.

    Geen badkamer -> 0 punten; prive -> volledige punten; gedeeld -> door bewoners.
    (Deze kolom telt mee in het totaal.)
    """
    deler = deler_voor(kamer.get("badkamer_gedeeld", "gedeeld"), bewoners)
    if deler is None:
        return 0.0
    if is_ja(kamer["badkamer_bad_en_aparte_douche"]):
        basis = 6
    else:
        basis = 0
    punten = basis * 2 / deler
    return punten


def punten_toilet(kamer, bewoners):
    """Kolom BK:  basis 3 + toilet-m2 + verwarmd + wastafel.

    De extra's worden gedeeld door de deler van het toilet (gedeeld -> bewoners,
    prive -> 1). Geen toilet -> 0 punten.
    """
    deler = deler_voor(kamer.get("toilet_gedeeld", "gedeeld"), bewoners)
    if deler is None:
        return 0.0
    punten = 3 + naar_getal(kamer["toilet_m2"]) / deler
    if is_ja(kamer["toilet_verwarmd"]):
        punten = punten + 2 / deler
    if is_ja(kamer["toilet_wastafel"]):
        punten = punten + 1.5 / deler
    return punten


def punten_buiten(kamer, bewoners):
    """Kolom BV:  privé-buitenruimte + gedeelde fietsenberging.

    (In de sheet stonden balkon-m2 en fietsenberging-m2 als vaste getallen 3 en 6;
    hier lezen we ze uit de invoervelden.)
    """
    balkon = naar_getal(kamer["balkon_m2"])
    fietsenberging = naar_getal(kamer["fietsenberging_m2"])

    prive_buitenruimte = 2 + 0.35 * balkon
    gedeelde_berging = 0.75 * fietsenberging / bewoners

    punten = prive_buitenruimte + gedeelde_berging
    return punten


def punten_energie(kamer, bewoners):
    """Rubriek 4 (energieprestatie):  kameroppervlakte x factor(energielabel).

    De factor per label komt uit energie_tabellen.py (officiele tabel). Er wordt
    GEEN label meer aangenomen: is er geen geldig label, dan levert energie 0
    punten op. Welk label gebruikt wordt (EP-Online of geadverteerd) bepaalt de
    runner; die zet het in het veld 'energielabel'.
    """
    factor = kamer.get("energie_factor")
    if factor in (None, ""):
        factor = factor_voor_label(kamer.get("energielabel"))
    if factor is None:
        return 0.0
    kamer_m2 = naar_getal(kamer["kamer_m2"])
    return kamer_m2 * float(factor)


# ---------------------------------------------------------------------------
# Punten omzetten naar maximale huur
# ---------------------------------------------------------------------------

def max_huur(punten):
    """Zet een puntentotaal om naar de maximale kale huur in euro's.

    De officiële tabel werkt op hele punten, dus we ronden eerst af.
    Boven de 250 punten geldt een aparte rekenregel (€4,97 per extra punt).
    """
    hele_punten = int(round(punten))

    if hele_punten < 1:
        return 0.0

    if hele_punten <= 250:
        return HUURPRIJSTABEL_2024[hele_punten]

    # meer dan 250 punten
    extra_punten = hele_punten - 250
    bedrag = 1521.50 + 4.97 * extra_punten
    return round(bedrag, 2)


# ---------------------------------------------------------------------------
# Alles bij elkaar: de totale berekening (kolom CC)
# ---------------------------------------------------------------------------

def bereken(invoer):
    """Rekent alle rubrieken uit en geeft een overzicht terug (een dict).

    Alleen 'kamer_m2' en 'bewoners' zijn verplicht. Ontbrekende velden worden
    aangevuld met STANDAARD_AANNAMES (de luxe-maar-realistische aannames).
    """
    # eerst de aannames, daarna de meegegeven waarden eroverheen
    kamer = dict(STANDAARD_AANNAMES)
    kamer.update(invoer)

    if "kamer_m2" not in invoer:
        raise ValueError("kamer_m2 (kameroppervlakte) is verplicht.")

    bewoners = naar_getal(kamer.get("bewoners", 0))
    if bewoners <= 0:
        raise ValueError("Aantal bewoners moet groter dan 0 zijn.")

    # elke rubriek apart uitrekenen
    p_kamer = punten_kamer(kamer)
    p_woonkamer = punten_woonkamer(kamer, bewoners)
    p_keuken = punten_keuken_max(kamer, bewoners)       # kolom AJ
    p_badkamer = punten_badkamer_max(kamer, bewoners)   # kolom BE
    p_toilet = punten_toilet(kamer, bewoners)
    p_buiten = punten_buiten(kamer, bewoners)
    p_energie = punten_energie(kamer, bewoners)
    p_woz = naar_getal(kamer.get("woz_punten", 0))

    # het totaal (kolom CC = K + M + AJ + BE + BK + BV + CA + WOZ)
    totaal = p_kamer + p_woonkamer + p_keuken + p_badkamer
    totaal = totaal + p_toilet + p_buiten + p_energie + p_woz

    maximale_huur = max_huur(totaal)

    # alles netjes in een overzicht zetten
    resultaat = {}
    resultaat["kamer"] = p_kamer
    resultaat["woonkamer"] = p_woonkamer
    resultaat["keuken_max"] = p_keuken
    resultaat["badkamer_max"] = p_badkamer
    resultaat["toilet"] = p_toilet
    resultaat["buiten"] = p_buiten
    resultaat["energie"] = p_energie
    resultaat["woz"] = p_woz
    resultaat["totaal"] = totaal
    resultaat["max_huur"] = maximale_huur

    # ter info ook de gedetailleerde keuken/badkamer (tellen niet mee)
    resultaat["keuken_detail"] = punten_keuken_detail(kamer, bewoners)
    resultaat["badkamer_detail"] = punten_badkamer_detail(kamer, bewoners)

    # vergelijking met de gevraagde prijs
    vraagprijs = naar_getal(kamer.get("vraagprijs", 0))
    if vraagprijs > 0 and maximale_huur > 0:
        resultaat["vraagprijs"] = vraagprijs
        resultaat["verschil_euro"] = round(vraagprijs - maximale_huur, 2)
        resultaat["verschil_pct"] = round((vraagprijs / maximale_huur - 1) * 100, 1)
        if vraagprijs > maximale_huur:
            resultaat["te_duur"] = True
        else:
            resultaat["te_duur"] = False

    return resultaat


# ---------------------------------------------------------------------------
# Demo: reproduceert rij 2 uit de Excel (Daniël Defoelaan, Amsterdam)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    kamer_rij2 = {
        "bewoners": 3,
        "vraagprijs": 1000,
        "incl_gwl": "ja",
        # kamer
        "kamer_m2": 11,
        "kamer_verwarmd": "ja",
        # woonkamer
        "woonkamer_m2": "nee",
        # keuken
        "keuken_m2": 10,
        "keuken_verwarmd": "ja",
        "aanrecht_label": "C",
        "afzuiginstallatie": "ja",
        "inductie": "ja",
        "eenhandsmengkraan": "ja",
        "inbouwkoelkast": "ja",
        "inbouw_vrieskast": "ja",
        "inbouwmagnetron": "ja",
        "inbouwoven_gas": "nee",
        "inbouwoven_elektrisch": "ja",
        "inbouwvaatwasser": "ja",
        "extra_kastruimte": "ja",
        # badkamer
        "badkamer_m2": 8,
        "badkamer_verwarmd": "ja",
        "badkamer_douche": "nee",
        "badkamer_bad_met_douche": "nee",
        "badkamer_bad_en_aparte_douche": "ja",
        "badkamer_toilet": "nee",
        "badkamer_hangend_toilet": "nee",
        "badkamer_afscheiding_douche": "ja",
        "badkamer_bubbelbad": "ja",
        "badkamer_stopcontact": "ja",
        "badkamer_wastafel": "ja",
        "badkamer_eenhandsmengkraan": "ja",
        "badkamer_thermomengkraan": "nee",
        "badkamer_meerpersoons_wastafel": "nee",
        "badkamer_wastafelkast": "ja",
        "badkamer_kastruimte": "ja",
        "badkamer_handdoekenradiator": "ja",
        # toilet
        "toilet_m2": 1.5,
        "toilet_verwarmd": "ja",
        "toilet_wastafel": "ja",
        # buiten
        "balkon_m2": 3,
        "fietsenberging_m2": 6,
        # WOZ (0 = zonder WOZ; zet op 14 om exact de sheet te reproduceren)
        "woz_punten": 0,
    }

    resultaat = bereken(kamer_rij2)

    print("=== Kamer rij 2 (Daniel Defoelaan, Amsterdam) - ZONDER WOZ ===")
    print("  kamer        :", resultaat["kamer"])
    print("  woonkamer    :", resultaat["woonkamer"])
    print("  keuken_max   :", resultaat["keuken_max"])
    print("  badkamer_max :", resultaat["badkamer_max"])
    print("  toilet       :", resultaat["toilet"])
    print("  buiten       :", resultaat["buiten"])
    print("  energie      :", resultaat["energie"])
    print("  woz          :", resultaat["woz"])
    print("  totaal punten:", round(resultaat["totaal"], 2))
    print("  max huur     : EUR", resultaat["max_huur"])
    print("  vraagprijs   : EUR", resultaat["vraagprijs"])
    print("  verschil     : EUR", resultaat["verschil_euro"], "=", resultaat["verschil_pct"], "%")
    print("  te duur?     :", resultaat["te_duur"])

    # controle: met WOZ = 14 moet de sheet exact terugkomen (48,03 punten, EUR 461,16)
    kamer_rij2["woz_punten"] = 14
    controle = bereken(kamer_rij2)
    print()
    print("=== Controle MET WOZ=14 (moet de sheet reproduceren) ===")
    print("  totaal punten:", round(controle["totaal"], 2), " (sheet CC2 = 48,03)")
    print("  max huur     : EUR", controle["max_huur"], " (sheet CD2 = 461,16)")
