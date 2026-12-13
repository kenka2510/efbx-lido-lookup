import json
import os
import re
from datetime import date
import pandas as pd

OURAIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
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


def load_input_icaos():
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

    df = df[["icao"]].dropna()
    df["icao"] = df["icao"].astype(str).str.strip().str.upper()
    df = df[df["icao"] != ""]

    all_icaos = sorted(set(df["icao"]).union(TRIAL_AIRPORTS))
    return all_icaos


def main():
    # 1. Load ICAO codes and merge trial airports
    all_icaos = load_input_icaos()

    # 2. Download OurAirports reference data and build multi-column lookup
    print("Downloading OurAirports reference data...")
    oa = pd.read_csv(
        OURAIRPORTS_URL,
        usecols=["ident", "icao_code", "gps_code", "name", "iata_code", "municipality", "continent", "iso_country"],
        keep_default_na=False,
    )
    countries = pd.read_csv(COUNTRIES_URL, usecols=["code", "name"], keep_default_na=False)
    country_lookup = dict(zip(countries["code"], countries["name"]))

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

    # 3. Build records
    records = []
    unmatched = []
    invalid_format = []

    for icao in all_icaos:
        if not re.fullmatch(r"[A-Z0-9]{4}", icao):
            invalid_format.append(icao)

        is_trial = icao in TRIAL_AIRPORTS

        if icao in overrides:
            ov = overrides[icao]
            records.append({
                "icao": icao,
                "iata": ov.get("iata", ""),
                "name": ov.get("name", "Unknown Airport"),
                "city": ov.get("city", ""),
                "country": ov.get("country", "Unknown"),
                "region": ov.get("region", "Other"),
                "trial": is_trial,
                "access": "Free Trial" if is_trial else "LIDO Subscription",
            })
        elif icao in oa_lookup:
            row = oa_lookup[icao]
            clean_city = re.sub(r"\s*\([^)]*\)", "", str(row["municipality"])).strip()
            records.append({
                "icao": icao,
                "iata": str(row["iata_code"]).strip(),
                "name": str(row["name"]).strip() or "Unknown Airport",
                "city": clean_city,
                "country": country_lookup.get(str(row["iso_country"]).strip(), "Unknown"),
                "region": CONTINENT_MAP.get(str(row["continent"]).strip(), "Other"),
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
                "trial": is_trial,
                "access": "Free Trial" if is_trial else "LIDO Subscription",
            })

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