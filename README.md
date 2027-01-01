# AusTender Monitor for Stardom Building Materials

Daily automated scraper for Australian government tenders and contract notices relevant to [Stardom](https://stardom.com) building material packages.

## What it monitors
- Open Approaches to Market (ATMs) via AusTender RSS (when the site is online)
- Recent Contract Notices via the official OCDS API
- Filters for keywords related to:
  - Light gauge / steel framing
  - Windows & doors
  - Kitchens, bathrooms, vanities
  - Flooring
  - Modular / prefabricated / building systems
  - Building materials packages

## Daily automation
This repository uses GitHub Actions to run the monitor every day and commit an updated report to `reports/`.

View the latest report: [reports/latest.md](reports/latest.md)

## Manual run
```bash
python monitor.py
```

Reports are written to `reports/YYYY-MM-DD.md` and `reports/latest.md`.

## Notes
- AusTender data is licensed under CC BY 3.0 AU. Attribute the Department of Finance / AusTender when reusing.
- During planned shutdowns the RSS feed may be unavailable; the OCDS API for contracts usually remains up.
- Registration on AusTender is still recommended for official email alerts by UNSPSC category.

## Setup
The workflow is already configured. Just enable GitHub Actions if needed.
