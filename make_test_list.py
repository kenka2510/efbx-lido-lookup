import re
import pandas as pd

AIRPORTS_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
RUNWAYS_URL = "https://davidmegginson.github.io/ourairports-data/runways.csv"

# Minimum paved, lit runway length (in feet) for medium_airport entries.
# Increase to 4800 or 5000 to trim roughly 100–150 more regional airports.
MIN_MEDIUM_RUNWAY_FT = 4500

TRIAL_AIRPORTS = {
    "EGLL", "EDDF", "EHAM", "LFPG", "KJFK",
    "KATL", "KLAX", "OMDB", "WSSS", "RJTT", "YSSY"
}

UNPAVED_KEYWORDS = (
    "TURF", "GRS", "GRASS", "GRE", "GRAVEL",
    "DIRT", "SAND", "WATER", "SNOW", "ICE", "CLAY", "EARTH"
)


def is_paved(surface):
    s = str(surface or "").strip().upper()
    if not s or s == "UNK":
        return False
    return not any(word in s for word in UNPAVED_KEYWORDS)


def main():
    print("Downloading OurAirports airports and runways data...")
    airports = pd.read_csv(
        AIRPORTS_URL,
        usecols=["ident", "icao_code", "iata_code", "type", "scheduled_service"],
        keep_default_na=False,
    )
    runways = pd.read_csv(
        RUNWAYS_URL,
        usecols=["airport_ident", "length_ft", "surface", "lighted", "closed"],
        keep_default_na=False,
    )

    # Find the longest open, paved, lit runway for each airport
    best_runway = {}
    for _, rwy in runways.iterrows():
        if str(rwy["closed"]).strip() == "1":
            continue
        if str(rwy["lighted"]).strip() != "1":
            continue
        if not is_paved(rwy["surface"]):
            continue

        ident = str(rwy["airport_ident"]).strip().upper()
        if not ident:
            continue

        try:
            length = int(float(rwy["length_ft"])) if str(rwy["length_ft"]).strip() else 0
        except ValueError:
            length = 0

        if length > best_runway.get(ident, 0):
            best_runway[ident] = length

    selected_icaos = set(TRIAL_AIRPORTS)

    for _, row in airports.iterrows():
        icao = str(row["icao_code"]).strip().upper()
        iata = str(row["iata_code"]).strip().upper()
        ident = str(row["ident"]).strip().upper()
        apt_type = str(row["type"]).strip()
        scheduled = str(row["scheduled_service"]).strip().lower()

        if scheduled != "yes":
            continue
        if not re.fullmatch(r"[A-Z0-9]{4}", icao):
            continue
        if not re.fullmatch(r"[A-Z]{3}", iata):
            continue

        if apt_type == "large_airport":
            selected_icaos.add(icao)
        elif apt_type == "medium_airport":
            max_len = max(best_runway.get(ident, 0), best_runway.get(icao, 0))
            if max_len >= MIN_MEDIUM_RUNWAY_FT:
                selected_icaos.add(icao)

    out_df = pd.DataFrame({"icao": sorted(selected_icaos)})
    out_df.to_excel("airports.xlsx", index=False)
    print(f"Created airports.xlsx with {len(out_df)} airports (MIN_MEDIUM_RUNWAY_FT={MIN_MEDIUM_RUNWAY_FT}).")


if __name__ == "__main__":
    main()