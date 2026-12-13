# efbX LIDO Airport Coverage Lookup

Static, zero-backend airport lookup tool for LIDO RouteManual coverage.

## Deployment
Upload `index.html` (rename to `coverage.html` if preferred) and `airports.json` to the same directory on your web server. No build step, database, or server-side configuration is required.

## Updating the Airport List
1. Place the latest Lido export in this folder as `airports.xlsx` or `airports.csv` (must contain an `icao` column).
2. Run `py convert.py` (requires `pandas` and `openpyxl`).
3. Upload the regenerated `airports.json` to the server.