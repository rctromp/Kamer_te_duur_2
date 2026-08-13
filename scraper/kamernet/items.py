# Define here the models for your scraped items
#
# See documentation in:
# https://docs.scrapy.org/en/latest/topics/items.html

import scrapy


class RentalListingItem(scrapy.Item):
    # --- identificatie ---
    listing_id = scrapy.Field()
    url = scrapy.Field()
    titel = scrapy.Field()
    # --- prijs ---
    huurprijs = scrapy.Field()              # rentalPrice
    huurprijs_totaal = scrapy.Field()       # totalRentalPrice
    servicekosten_inbegrepen = scrapy.Field()  # utilitiesIncluded (bool)
    wws_punten = scrapy.Field()             # wws_points (door verhuurder opgegeven)
    borg = scrapy.Field()                   # deposit
    inschrijfkosten = scrapy.Field()        # registrationCost
    bemiddelingskosten = scrapy.Field()     # agencyFee
    internet_kosten = scrapy.Field()        # internetAdditionalCosts
    # --- locatie ---
    adres = scrapy.Field()
    stad = scrapy.Field()
    stad_slug = scrapy.Field()              # citySlug
    postcode = scrapy.Field()
    lat = scrapy.Field()                    # postalCodeLat
    lon = scrapy.Field()                    # postalCodeLong
    # --- woning ---
    oppervlakte = scrapy.Field()
    type = scrapy.Field()
    woningtype = scrapy.Field()
    aantal_kamers = scrapy.Field()          # numOfRooms
    aantal_slaapkamers = scrapy.Field()     # numOfBedrooms
    energielabel = scrapy.Field()
    keuken = scrapy.Field()
    douche = scrapy.Field()
    toilet = scrapy.Field()
    woonkamer = scrapy.Field()
    stoffering = scrapy.Field()
    internet_beschikbaar = scrapy.Field()   # internetAvailableId
    # --- bewoning ---
    geslacht_huisgenoten = scrapy.Field()
    aantal_huisgenoten = scrapy.Field()
    aantal_personen = scrapy.Field()
    studentenwoning = scrapy.Field()
    # --- kandidaat-eisen (mogelijke discriminatie-hoek) ---
    kandidaat_geslacht_id = scrapy.Field()      # candidateGenderId
    kandidaat_min_leeftijd = scrapy.Field()     # candidateMinAgeId
    kandidaat_max_leeftijd = scrapy.Field()     # candidateMaxAgeId
    huisdieren_toegestaan = scrapy.Field()      # candidatePetsAllowed
    roken_toegestaan = scrapy.Field()           # candidateSmokingAllowed
    # --- verhuurder ---
    verhuurder_naam = scrapy.Field()
    verhuurder_id = scrapy.Field()              # landlordUserId
    verhuurder_type_id = scrapy.Field()         # landlordTypeId
    verhuurder_id_geverifieerd = scrapy.Field() # isLandlordOBPIDVerified
    verhuurder_lid_sinds = scrapy.Field()       # landlordMemberSince
    # --- datums / meta ---
    beschikbaarheidsdatum = scrapy.Field()
    plaatsingsdatum = scrapy.Field()            # publishDate
    beschrijving = scrapy.Field()               # dutchDescription
    scrape_datum = scrapy.Field()
