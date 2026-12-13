# EFBˣ LIDO Airport Coverage Lookup

A self-contained, zero-dependency static lookup tool for checking whether an airport is covered by the EFBˣ free trial or the LIDO RouteManual library. It requires no backend, build step, or external packages.

## Repository Contents

* **`coverage.html`** – Single-file frontend (HTML, CSS, and JavaScript). Can be deployed as-is or split into separate `.css` and `.js` files to fit an existing site structure.
* **`airports.json`** – Pre-built airport coverage dataset consumed by `coverage.html`.
* **`convert.py`** – Python 3 script that builds and validates `airports.json` from OurAirports source data, applies manual overrides, and injects free-trial flags.
* **`overrides.json`** *(optional)* – Manual corrections for airport names, cities, countries, or regions that take precedence during conversion.

## Local Preview

Because `coverage.html` loads `airports.json` via `fetch()`, serve the folder over HTTP rather than opening the HTML file directly from disk:

```bash
python -m http.server 8000