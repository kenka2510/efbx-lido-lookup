# EFBˣ LIDO RouteManual Airport Coverage Lookup

A static, zero-dependency web lookup tool for checking airport chart coverage in the **EFBˣ RouteManual** app, including the 11 major airports accessible during the 7-day Free Trial.

> **Data Notice:** `airports.json` currently uses a heuristic commercial-airport dataset generated from OurAirports (`make_test_list.py`) as a placeholder for UI, diacritic, and search-ranking testing. It will be replaced once the official LIDO RouteManual export is integrated.

---

## Features

* **Instant Multi-Field Search:** Filters across ICAO code, IATA code, airport name, city, country, and hidden keywords/aliases in real time.
* **Extended Latin Diacritic Folding:** Normalises accented and special Latin characters (e.g., `İ`/`ı`, `ğ`, `ş`, `ł`, `ø`, `ð`, `þ`, `č`, `ř`) so both local and ASCII queries return matching airports.
* **Multi-Airport Route Lookup:** Enter space-, comma-, or hyphen-separated ICAO codes (e.g., `EGLL KJFK OMDB`) to inspect full route coverage at once, with automatic warnings for codes absent from the dataset.
* **Relevance & Prominence Ranking:** Prioritises exact ICAO/IATA and city matches first, sorted by a calculated airport prominence score (facility classification, scheduled service, open runway count/length, and metro-hub grouping). Clicking any column header cycles through ascending alphabetical order, descending alphabetical order, and default prominence order.
* **Region, Country & Free Trial Filters:** Filter by continent, country, or **Free Trial Only** status, with live result counters and tailored empty-state guidance.
* **Shareable Filter URLs:** Active search queries and filter selections sync automatically to URL parameters (`?q=`, `?region=`, `?country=`, `?trial=1`).
* **Responsive Table & Pagination:** Fits all six columns cleanly on desktop and mobile screens without horizontal scrolling, paginating large result sets in batches of 200 rows via an inline `Load More` row.

---

## Repository Structure

| File | Purpose |
| :--- | :--- |
| `coverage.html` | Self-contained front-end (HTML, CSS, and vanilla JavaScript) with no runtime external dependencies. |
| `airports.json` | Generated static dataset read by `coverage.html` at runtime. |
| `convert.py` | Build script that enriches an input ICAO spreadsheet with OurAirports metadata and writes `airports.json`. |
| `make_test_list.py` | Temporary script used to generate a representative commercial-airport test spreadsheet (`airports.xlsx`) from OurAirports. |
| `overrides.json` | *(Optional)* Manual field overrides keyed by 4-character ICAO code. |

---

## Updating `airports.json`

### Prerequisites
Install Python 3.10+ along with `pandas` and `openpyxl`:

```powershell
py -m pip install pandas openpyxl

```bash
python -m http.server 8000