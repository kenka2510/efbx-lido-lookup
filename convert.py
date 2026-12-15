import json
import os
import re
from datetime import date
import pandas as pd

OURAIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
RUNWAYS_URL = "https://davidmegginson.github.io/ourairports-data/runways.csv"
COUNTRIES_URL = "https://davidmegginson.github.io/ourairports-data/countries.csv"

TRIAL_AIRPORTS = {
    "EGLL", "EDDF", "EHAM", "LFPG", "KJFK",
    "KATL", "KLAX", "OMDB", "WSSS", "RJTT", "YSSY"
}

CONTINENT_MAP = {
    "EU": "Europe",
    "NA": "North America",
    "SA": "South America",
    "AS": "Asia",
    "AF": "Africa",
    "OC": "Oceania",
    "AN": "Antarctica",
}

TYPE_SCORES = {
    "large_airport": 3000,
    "medium_airport": 2000,
    "small_airport": 1000,
}


def clean_location(raw_value):
    raw = str(raw_value or "").strip()
    extras = []

    # Extract bracketed text first so commas inside brackets do not split the string early
    for match in re.findall(r"\(([^)]*)\)", raw):
        part = match.strip()
        if part:
            extras.append(part)

    # Remove complete bracketed sections and any unclosed trailing bracket
    cleaned = re.sub(r"\s*\([^)]*\)", "", raw)
    cleaned = re.sub(r"\s*\(.*$", "", cleaned).strip()

    # Split on any remaining comma outside brackets
    if "," in cleaned:
        before_comma, after_comma = cleaned.split(",", 1)
        cleaned = before_comma.strip()
        after_clean = after_comma.strip()
        if after_clean:
            extras.append(after_clean)

    return cleaned, ", ".join(extras)


def compute_popularity(airport_type, scheduled_service, iata_code, is_trial, runway_stats):
    score = TYPE_SCORES.get(str(airport_type).strip(), 0)
    if str(scheduled_service).strip().lower() == "yes":
        score += 500
    if str(iata_code).strip():
        score += 250
    if is_trial:
        score += 100

    rwy_count, max_length_ft = runway_stats
    score += min(rwy_count, 6) * 40
    score += int(min(max_length_ft, 15000) / 100)
    return score


def load_input_data():
    if os.path.exists("airports.xlsx"):
        df = pd.read_excel("airports.xlsx")
        source_file = "airports.xlsx"
    elif os.path.exists("airports.csv"):
        df = pd.read_csv("airports.csv")
        source_file = "airports.csv"
    else:
        raise FileNotFoundError("Place either 'airports.xlsx' or 'airports.csv' in this folder.")

    df.columns = [str(col).strip().lower() for col in df.columns]
    if "icao" not in df.columns:
        raise ValueError(f"'{source_file}' must contain an 'icao' column. Found: {list(df.columns)}")

    df = df.dropna(subset=["icao"]).copy()
    df["icao"] = df["icao"].astype(str).str.strip().str.upper()
    df = df[df["icao"] != ""]

    alias_lookup = {}
    if "aliases" in df.columns:
        for _, row in df.iterrows():
            alias_val = "" if pd.isna(row["aliases"]) else str(row["aliases"]).strip()
            if alias_val:
                alias_lookup[row["icao"]] = alias_val

    all_icaos = sorted(set(df["icao"]).union(TRIAL_AIRPORTS))
    return all_icaos, alias_lookup


def main():
    # 1. Load ICAO codes, optional aliases, and merge trial airports
    all_icaos, alias_lookup = load_input_data()

    # 2. Download OurAirports reference data and runway dimensions
    print("Downloading OurAirports reference data...")
    oa = pd.read_csv(
        OURAIRPORTS_URL,
        usecols=[
            "ident", "icao_code", "gps_code", "type", "name",
            "iata_code", "municipality", "continent", "iso_country",
            "scheduled_service", "keywords"
        ],
        keep_default_na=False,
    )
    runways = pd.read_csv(
        RUNWAYS_URL,
        usecols=["airport_ident", "length_ft", "closed"],
        keep_default_na=False,
    )
    countries = pd.read_csv(COUNTRIES_URL, usecols=["code", "name"], keep_default_na=False)
    country_lookup = dict(zip(countries["code"], countries["name"]))

    # Aggregate open runway count and longest runway per airport ident
    runway_lookup = {}
    for _, rwy in runways.iterrows():
        if str(rwy["closed"]).strip() == "1":
            continue
        ident = str(rwy["airport_ident"]).strip().upper()
        if not ident:
            continue
        try:
            length = int(float(rwy["length_ft"])) if str(rwy["length_ft"]).strip() else 0
        except ValueError:
            length = 0
        prev_count, prev_max = runway_lookup.get(ident, (0, 0))
        runway_lookup[ident] = (prev_count + 1, max(prev_max, length))

    # Priority: icao_code overrides ident, which overrides gps_code
    oa_lookup = {}
    for col in ["gps_code", "ident", "icao_code"]:
        for _, r in oa.iterrows():
            code = str(r[col]).strip().upper()
            if code:
                oa_lookup[code] = r

    # Load optional manual overrides
    overrides = {}
    if os.path.exists("overrides.json"):
        with open("overrides.json", "r", encoding="utf-8") as f:
            overrides = {k.strip().upper(): v for k, v in json.load(f).items()}

    # 3. Build records and track major hub cities
    records = []
    unmatched = []
    invalid_format = []
    large_metro_cities = set()

    for icao in all_icaos:
        if not re.fullmatch(r"[A-Z0-9]{4}", icao):
            invalid_format.append(icao)

        is_trial = icao in TRIAL_AIRPORTS
        custom_aliases = alias_lookup.get(icao, "")

        if icao in overrides:
            ov = overrides[icao]
            clean_city, city_extra = clean_location(ov.get("city", ""))
            clean_country, country_extra = clean_location(ov.get("country", "Unknown"))
            ov_keywords = str(ov.get("keywords", "") or "").strip()
            combined_keywords = ", ".join(filter(None, [ov_keywords, city_extra, country_extra, custom_aliases]))
            pop_score = int(ov.get("popularity", 2500 if is_trial else 2000))
            if clean_city and pop_score >= 3000:
                large_metro_cities.add((clean_city.lower(), clean_country.lower()))
            records.append({
                "icao": icao,
                "iata": ov.get("iata", ""),
                "name": ov.get("name", "Unknown Airport"),
                "city": clean_city,
                "country": clean_country,
                "region": ov.get("region", "Other"),
                "keywords": combined_keywords,
                "popularity": pop_score,
                "trial": is_trial,
                "access": "Free Trial" if is_trial else "LIDO Subscription",
            })
        elif icao in oa_lookup:
            row = oa_lookup[icao]
            clean_city, city_extra = clean_location(row["municipality"])
            raw_country = country_lookup.get(str(row["iso_country"]).strip(), "Unknown")
            clean_country, country_extra = clean_location(raw_country)
            oa_keywords = str(row["keywords"]).strip()
            combined_keywords = ", ".join(filter(None, [oa_keywords, city_extra, country_extra, custom_aliases]))
            ident_key = str(row["ident"]).strip().upper()
            rwy_stats = runway_lookup.get(ident_key) or runway_lookup.get(icao, (0, 0))
            pop_score = compute_popularity(
                row["type"], row["scheduled_service"], row["iata_code"], is_trial, rwy_stats
            )
            if clean_city and str(row["type"]).strip() == "large_airport":
                large_metro_cities.add((clean_city.lower(), clean_country.lower()))
            records.append({
                "icao": icao,
                "iata": str(row["iata_code"]).strip(),
                "name": str(row["name"]).strip() or "Unknown Airport",
                "city": clean_city,
                "country": clean_country,
                "region": CONTINENT_MAP.get(str(row["continent"]).strip(), "Other"),
                "keywords": combined_keywords,
                "popularity": pop_score,
                "trial": is_trial,
                "access": "Free Trial" if is_trial else "LIDO Subscription",
            })
        else:
            unmatched.append(icao)
            records.append({
                "icao": icao,
                "iata": "",
                "name": "Unknown Airport",
                "city": "",
                "country": "Unknown",
                "region": "Other",
                "keywords": custom_aliases,
                "popularity": 100 if is_trial else 0,
                "trial": is_trial,
                "access": "Free Trial" if is_trial else "LIDO Subscription",
            })

    # Apply metro-hub bonus so secondary city airports group with major hubs
    for r in records:
        if r["city"] and (r["city"].lower(), r["country"].lower()) in large_metro_cities:
            r["popularity"] += 300

    # 4. Pre-flight validation before writing
    if not records:
        raise RuntimeError("Validation failed: 0 airports generated. Existing airports.json was not modified.")

    present_icaos = {r["icao"] for r in records}
    missing_trials = sorted(TRIAL_AIRPORTS - present_icaos)
    if missing_trials:
        raise RuntimeError(f"Validation failed: Missing trial airports {missing_trials}. Aborting write.")

    if invalid_format:
        print(f"Warning: {len(invalid_format)} code(s) are not standard 4-character ICAO codes: {', '.join(invalid_format)}")

    if unmatched:
        print(f"Warning: {len(unmatched)} ICAO code(s) not found in OurAirports: {', '.join(unmatched)}")

    # 5. Atomic write to airports.json
    output = {
        "last_updated": date.today().strftime("%d/%m/%Y"),
        "count": len(records),
        "airports": records,
    }

    temp_file = "airports.json.tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    os.replace(temp_file, "airports.json")
    print(f"Success: Wrote {len(records)} airports ({len(TRIAL_AIRPORTS)} free trial) to airports.json.")


if __name__ == "__main__":
    main()