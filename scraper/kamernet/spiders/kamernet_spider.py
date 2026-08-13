import json
import math
from datetime import date
import scrapy
from kamernet.items import RentalListingItem

ENERGIE = {1: "A", 2: "B", 3: "C", 4: "D", 5: "E", 6: "F", 7: "G", 8: "Onbekend"}
FACILITEIT = {1: "Gedeeld", 2: "Prive", 3: "Geen"}
STOFFERING = {1: "Kaal", 2: "Gestoffeerd", 4: "Gemeubileerd"}
WONINGTYPE = {1: "Kamer", 2: "Appartement", 3: "Studio", 4: "Anti-kraak", 8: "Woning"}


def huisgenoten(value):
    if value and value > 0:
        return int(math.log2(value))
    return None


class KamernetSpider(scrapy.Spider):
    name = "kamernet"
    allowed_domains = ["kamernet.nl"]

    # Start on page 1 of the national rentals overview
    start_urls = ["https://kamernet.nl/huren/huurwoningen-nederland"]

    def __init__(self, max_pages=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_pages = int(max_pages) if max_pages else None
        # Globale set van al geziene advertentielinks, om te bepalen wanneer
        # een nieuwe pagina niets nieuws meer oplevert (stopconditie).
        self.seen_listings = set()

    def parse(self, response):
        """Parse an overview/listing page: follow each listing and paginate."""

        # --- Collect listing URLs ---
        # Kamernet renders listing cards with an <a> whose href points to /huren/.../<id>
        listing_links = response.css("a[href*='/huren/']::attr(href)").getall()

        new_on_page = 0
        for href in listing_links:
            # Filter out overview/search links; listing detail URLs contain a numeric segment
            if not any(c.isdigit() for c in href):
                continue
            if href in self.seen_listings:
                continue
            self.seen_listings.add(href)
            new_on_page += 1
            yield response.follow(href, callback=self.parse_listing)

        # --- Pagination ---
        # Kamernet uses ?pageNo=N in the query string for pagination
        current_page = int(response.url.split("pageNo=")[-1]) if "pageNo=" in response.url else 1
        next_page = current_page + 1

        if self.max_pages and current_page >= self.max_pages:
            return

        # Stopconditie: als deze pagina geen NIEUWE advertenties opleverde, zijn we
        # aan het eind (of de site herhaalt zichzelf). Stop dan met pagineren.
        if new_on_page == 0:
            self.logger.info(
                "Geen nieuwe advertenties op %s — paginatie gestopt (%d kamers totaal).",
                response.url, len(self.seen_listings),
            )
            return

        # Volgende pagina ophalen
        if True:
            if "pageNo=" in response.url:
                next_url = response.url.replace(f"pageNo={current_page}", f"pageNo={next_page}")
            else:
                separator = "&" if "?" in response.url else "?"
                next_url = f"{response.url}{separator}pageNo={next_page}"
            yield scrapy.Request(next_url, callback=self.parse)

    def parse_listing(self, response):
        """Extract rental details from the __NEXT_DATA__ JSON embedded in the page."""
        raw = response.css("script#__NEXT_DATA__::text").get()
        if not raw:
            self.logger.warning("No __NEXT_DATA__ found on %s", response.url)
            return

        data = json.loads(raw)
        l = data["props"]["pageProps"]["targetPageProps"]["listingDetails"]

        street = " ".join(filter(None, [
            l.get("computedStreetName"),
            str(l["houseNumber"]) if l.get("houseNumber") else None,
            l.get("houseNumberAddition"),
        ]))

        # Room type is embedded in the URL slug, e.g. /huren/kamer-amsterdam/...
        slug = response.url.rstrip("/").split("/")
        room_type = slug[4].split("-")[0] if len(slug) > 4 else None

        item = RentalListingItem()
        # --- identificatie ---
        item["listing_id"] = l.get("listingId")
        item["url"] = response.url
        item["titel"] = (l.get("dutchTitle") or "").strip() or None
        # --- prijs ---
        item["huurprijs"] = l.get("rentalPrice")
        item["huurprijs_totaal"] = l.get("totalRentalPrice")
        item["servicekosten_inbegrepen"] = l.get("utilitiesIncluded")
        item["wws_punten"] = l.get("wws_points")
        item["borg"] = l.get("deposit")
        item["inschrijfkosten"] = l.get("registrationCost")
        item["bemiddelingskosten"] = l.get("agencyFee")
        item["internet_kosten"] = l.get("internetAdditionalCosts")
        # --- locatie ---
        item["adres"] = street or None
        item["stad"] = l.get("computedCityName")
        item["stad_slug"] = l.get("citySlug")
        item["postcode"] = l.get("postalCode")
        item["lat"] = l.get("postalCodeLat")
        item["lon"] = l.get("postalCodeLong")
        # --- woning ---
        item["oppervlakte"] = l.get("surfaceArea")
        item["type"] = room_type
        item["woningtype"] = WONINGTYPE.get(l.get("listingTypeId"))
        item["aantal_kamers"] = l.get("numOfRooms")
        item["aantal_slaapkamers"] = l.get("numOfBedrooms")
        item["energielabel"] = ENERGIE.get(l.get("energyId"))
        item["keuken"] = FACILITEIT.get(l.get("kitchenId"))
        item["douche"] = FACILITEIT.get(l.get("showerId"))
        item["toilet"] = FACILITEIT.get(l.get("toiletId"))
        item["woonkamer"] = FACILITEIT.get(l.get("livingRoomId"))
        item["stoffering"] = STOFFERING.get(l.get("furnishingId"))
        item["internet_beschikbaar"] = l.get("internetAvailableId")
        # --- bewoning ---
        item["geslacht_huisgenoten"] = l.get("housematesGenderId")
        item["aantal_huisgenoten"] = huisgenoten(l.get("housematesNumberId"))
        item["aantal_personen"] = l.get("suitableForNumberOfPersons")
        item["studentenwoning"] = l.get("isStudentHouseListing")
        # --- kandidaat-eisen ---
        item["kandidaat_geslacht_id"] = l.get("candidateGenderId")
        item["kandidaat_min_leeftijd"] = l.get("candidateMinAgeId")
        item["kandidaat_max_leeftijd"] = l.get("candidateMaxAgeId")
        item["huisdieren_toegestaan"] = l.get("candidatePetsAllowed")
        item["roken_toegestaan"] = l.get("candidateSmokingAllowed")
        # --- verhuurder ---
        item["verhuurder_naam"] = (l.get("landlordDisplayName") or "").strip() or None
        item["verhuurder_id"] = l.get("landlordUserId")
        item["verhuurder_type_id"] = l.get("landlordTypeId")
        item["verhuurder_id_geverifieerd"] = l.get("isLandlordOBPIDVerified")
        item["verhuurder_lid_sinds"] = l.get("landlordMemberSince")
        # --- datums / meta ---
        item["beschikbaarheidsdatum"] = (l.get("availabilityStartDate") or "")[:10] or None
        item["plaatsingsdatum"] = (l.get("publishDate") or "")[:10] or None
        item["beschrijving"] = (l.get("dutchDescription") or "").strip() or None
        item["scrape_datum"] = date.today().isoformat()

        yield item
