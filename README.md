# Kamernet-scraper (ktd2)

Scrapet kamernet.nl en schrijft per kamer een rij naar `data/listings.csv`.
Onderdeel van het onderzoek naar te dure (studenten)kamers en gemeentelijke handhaving.

## Hoe het werkt

Een Scrapy-project (`scraper/kamernet`). De spider start op het landelijke
huuroverzicht, volgt elke advertentie, paginieert via `?pageNo=N`, en leest op
elke detailpagina het `__NEXT_DATA__`-JSON-blok uit (`listingDetails`). Daaruit
worden ~46 velden gehaald (zie `items.py`).

## Draaien

### Testrun (klein)
```bash
cd "/Users/R.Tromp/Claude/Projects/Kamers/ktd2"
source .venv/bin/activate
cd scraper
python -m scrapy crawl kamernet -a max_pages=2
```

### Volledige scrape (met pauzeren/hervatten)
```bash
cd "/Users/R.Tromp/Claude/Projects/Kamers/ktd2"
source .venv/bin/activate
cd scraper
python -m scrapy crawl kamernet -s JOBDIR=../data/job1
```
- `JOBDIR` slaat de voortgang op. Ctrl-C stopt netjes; draai exact hetzelfde
  commando opnieuw om te hervatten waar je was.
- Output: `ktd2/data/listings.csv` (pad berekent zichzelf, ongeacht waar de map staat).

> Werkt `python -m scrapy` niet (bv. "No module named scrapy" na het verplaatsen
> van de map)? Bouw de venv opnieuw:
> ```bash
> cd "/Users/R.Tromp/Claude/Projects/Kamers/ktd2"
> rm -rf .venv && python3 -m venv .venv && source .venv/bin/activate && pip install scrapy
> ```

## Snelheid

In `settings.py`: 3 verzoeken tegelijk, 1 sec basisvertraging, **AutoThrottle**
aan (versnelt bij vlotte server, remt af bij drukte/fouten) en retry bij
tijdelijke fouten. Sneller kan via `CONCURRENT_REQUESTS_PER_DOMAIN` en
`AUTOTHROTTLE_TARGET_CONCURRENCY`, maar dat vergroot de kans op blokkades.

## Bekende databeperkingen (belangrijk voor de analyse)

- **Kale huur**: `huurprijs` en `huurprijs_totaal` zijn vaak gelijk; bij
  `servicekosten_inbegrepen = True` zit er van alles in de prijs en is de kále
  huur (die het WWS gebruikt) onbekend.
- **Oppervlakte**: `oppervlakte` is soms de kamer, soms de hele woning. Voor
  onzelfstandige woonruimte telt de kameroppervlakte — kritisch controleren.
- **wws_punten**: zelden door verhuurder ingevuld.
- Voor onzelfstandige woonruimte is **géén WOZ-waarde** nodig (dat geldt alleen
  voor zelfstandige woningen).

## Juridisch / ethisch (lezen vóór de grote scrape)

Kamernet verbiedt scrapen in zijn Algemene Voorwaarden (v5.0, 24-5-2023):
- **Art. 8.2** — geen substantiële/systematische opvraging en hergebruik (Databankenwet).
- **Art. 8.7** — boete €1.000 per overtreding + €250/dag, max €2.500.
- **Art. 6.3** — niet overbelasten (blijf beleefd scrapen).
- **Art. 6.9** — Kamernet mag IP/identificerende gegevens afgeven en aangifte doen.

Deze voorwaarden binden accounthouders; zonder account staat het boetebeding op
wankeler grond, maar de Databankenwet en de AVG kunnen los van het contract
gelden. De journalistieke uitzondering (publiek belang) is je beste basis.
**Stem de scrape af met eindredactie/mediajurist en leg dat vast.** Verzamel niet
meer persoonsgegevens (verhuurdersnamen/-id's) dan nodig en bewaar veilig.

Bron: https://resources.kamernet.nl/content/pdf/KamernetAlgemeneVoorwaarden.pdf

### Versiehistorie artikel 8 (voor de methodologische verantwoording)

Artikel 8 (Intellectueel eigendom), inclusief het scrapingverbod (8.2) en het
boetebeding (8.7: €1.000 per overtreding + €250/dag, max €2.500), is **ongewijzigd
sinds ten minste 2021**. De tekst in versie 5.0 (24-5-2023) is woord voor woord
gelijk aan de versie die gold ten tijde van de eerdere scrape in 2022. Het verbod
is dus niet later toegevoegd; het bestond al toen. Relevant voor de verantwoording:
de scrape van nu valt onder exact dezelfde voorwaarden als de eerdere, op dezelfde
journalistieke grondslag (publiek belang). Onderliggend gelden bovendien de
Databankenwet (sinds 1999) en de AVG (sinds 2018), los van het contract.

Tip: bewaar een screenshot/PDF van de 2021/2022-versie uit de Wayback Machine als
bewijsstuk:
- https://web.archive.org/web/2022*/https://kamernet.nl/en/terms-conditions
- https://web.archive.org/web/2022*/https://kamernet.nl/algemene-voorwaarden
