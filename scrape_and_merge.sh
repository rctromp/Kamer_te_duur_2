#!/bin/bash
# Dagelijkse run: scrape Kamernet + voeg samen tot master-dataset.
# Gebruik:  ./scrape_and_merge.sh
set -e
cd "$(dirname "$0")"            # naar de ktd2-map

source .venv/bin/activate

echo "==> Scrapen ($(date '+%Y-%m-%d %H:%M'))..."
( cd scraper && caffeinate -i python -m scrapy crawl kamernet )

echo "==> Samenvoegen tot master..."
python build_master.py

echo "==> Klaar. Master staat in data/master_kamers.csv"
