# Scrapy settings for kamernet project
#
# For simplicity, this file contains only settings considered important or
# commonly used. You can find more settings consulting the documentation:
#
#     https://docs.scrapy.org/en/latest/topics/settings.html
#     https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#     https://docs.scrapy.org/en/latest/topics/spider-middleware.html

import os

BOT_NAME = "kamernet"

# Absoluut pad naar de projectmap (ktd2), berekend t.o.v. dit settings-bestand,
# zodat de output altijd in ktd2/data/ belandt, waar je de map ook neerzet.
_PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
# Elke run schrijft een eigen gedateerd snapshot-bestand (geen overschrijven).
# %(time)s wordt door Scrapy ingevuld met datum+tijd, bv. listings_2026-06-26T15-30-00.csv
_OUTPUT_CSV = os.path.join(_PROJECT_DIR, "data", "snapshots", "listings_%(time)s.csv")

SPIDER_MODULES = ["kamernet.spiders"]
NEWSPIDER_MODULE = "kamernet.spiders"

ADDONS = {}

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# Obey robots.txt rules
ROBOTSTXT_OBEY = False

# Concurrency and throttling — iets sneller, maar met AutoThrottle als rem
CONCURRENT_REQUESTS = 16
CONCURRENT_REQUESTS_PER_DOMAIN = 5
DOWNLOAD_DELAY = 0.5
RANDOMIZE_DOWNLOAD_DELAY = True

# AutoThrottle: past de snelheid automatisch aan de serverdrukte aan.
# Gaat sneller als de server vlot reageert, remt af bij vertraging/foutmeldingen.
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 0.5
AUTOTHROTTLE_MAX_DELAY = 10
AUTOTHROTTLE_TARGET_CONCURRENCY = 5.0

# Opnieuw proberen bij tijdelijke fouten, en netjes stoppen bij blokkades
RETRY_ENABLED = True
RETRY_TIMES = 2
RETRY_HTTP_CODES = [429, 500, 502, 503, 504, 522, 524, 408]
DOWNLOAD_TIMEOUT = 30

# Keep cookies enabled so session state (e.g. cookie consent) is maintained
COOKIES_ENABLED = True

# Output — write all scraped items to ktd2/data/listings.csv
FEEDS = {
    _OUTPUT_CSV: {
        "format": "csv",
        "encoding": "utf-8",
        "overwrite": True,
        "fields": [
            # identificatie
            "scrape_datum", "listing_id", "url", "titel",
            # prijs
            "huurprijs", "huurprijs_totaal", "servicekosten_inbegrepen", "wws_punten",
            "borg", "inschrijfkosten", "bemiddelingskosten", "internet_kosten",
            # locatie
            "adres", "stad", "stad_slug", "postcode", "lat", "lon",
            # woning
            "oppervlakte", "type", "woningtype", "aantal_kamers", "aantal_slaapkamers",
            "energielabel", "keuken", "douche", "toilet", "woonkamer", "stoffering",
            "internet_beschikbaar",
            # bewoning
            "geslacht_huisgenoten", "aantal_huisgenoten", "aantal_personen", "studentenwoning",
            # kandidaat-eisen
            "kandidaat_geslacht_id", "kandidaat_min_leeftijd", "kandidaat_max_leeftijd",
            "huisdieren_toegestaan", "roken_toegestaan",
            # verhuurder
            "verhuurder_naam", "verhuurder_id", "verhuurder_type_id",
            "verhuurder_id_geverifieerd", "verhuurder_lid_sinds",
            # datums / meta
            "beschikbaarheidsdatum", "plaatsingsdatum", "beschrijving",
        ],
    }
}

# Disable cookies (enabled by default)
#COOKIES_ENABLED = False

# Disable Telnet Console (enabled by default)
#TELNETCONSOLE_ENABLED = False

# Override the default request headers:
#DEFAULT_REQUEST_HEADERS = {
#    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
#    "Accept-Language": "en",
#}

# Enable or disable spider middlewares
# See https://docs.scrapy.org/en/latest/topics/spider-middleware.html
#SPIDER_MIDDLEWARES = {
#    "kamernet.middlewares.KamernetSpiderMiddleware": 543,
#}

# Enable or disable downloader middlewares
# See https://docs.scrapy.org/en/latest/topics/downloader-middleware.html
#DOWNLOADER_MIDDLEWARES = {
#    "kamernet.middlewares.KamernetDownloaderMiddleware": 543,
#}

# Enable or disable extensions
# See https://docs.scrapy.org/en/latest/topics/extensions.html
#EXTENSIONS = {
#    "scrapy.extensions.telnet.TelnetConsole": None,
#}

# Configure item pipelines
# See https://docs.scrapy.org/en/latest/topics/item-pipeline.html
#ITEM_PIPELINES = {
#    "kamernet.pipelines.KamernetPipeline": 300,
#}

# Enable and configure the AutoThrottle extension (disabled by default)
# See https://docs.scrapy.org/en/latest/topics/autothrottle.html
#AUTOTHROTTLE_ENABLED = True
# The initial download delay
#AUTOTHROTTLE_START_DELAY = 5
# The maximum download delay to be set in case of high latencies
#AUTOTHROTTLE_MAX_DELAY = 60
# The average number of requests Scrapy should be sending in parallel to
# each remote server
#AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
# Enable showing throttling stats for every response received:
#AUTOTHROTTLE_DEBUG = False

# Enable and configure HTTP caching (disabled by default)
# See https://docs.scrapy.org/en/latest/topics/downloader-middleware.html#httpcache-middleware-settings
#HTTPCACHE_ENABLED = True
#HTTPCACHE_EXPIRATION_SECS = 0
#HTTPCACHE_DIR = "httpcache"
#HTTPCACHE_IGNORE_HTTP_CODES = []
#HTTPCACHE_STORAGE = "scrapy.extensions.httpcache.FilesystemCacheStorage"

# Set settings whose default value is deprecated to a future-proof value
FEED_EXPORT_ENCODING = "utf-8"
