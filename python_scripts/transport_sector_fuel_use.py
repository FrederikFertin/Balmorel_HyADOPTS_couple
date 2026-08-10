"""
load_transport_energy.py
========================
Loads historical fuel consumption / energy use for European transport sectors
from Eurostat's energy balance dataset (nrg_bal_c).

Sectors covered
---------------
  - International maritime bunkering   (INTMARB)
  - Domestic navigation                (FC_TRA_DNAVI_E)
  - International aviation             (INTAVI)
  - Domestic aviation                  (FC_TRA_DAVI_E)
  - Road transport                     (FC_TRA_ROAD_E)

Fuel categories
---------------
  fossil  : motor gasoline, road diesel/gas oil, aviation kerosene (jet fuel),
            heavy fuel oil (residual), LPG, natural gas
  electric: electricity
  biofuel : biogasoline, biodiesel, bio jet kerosene, other liquid biofuels, biogas

Unit  : TJ (terajoules) by default — change UNIT below for KTOE or GWH
Output: transport_energy_EU.csv  (wide) + transport_energy_EU_long.csv (tidy/long)

Requirements
------------
  pip install requests pandas
"""
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), '..')))

import time
import pandas as pd
from python_scripts.eurostat_api_functions import fetch_eurostat, eurostat_json_to_df

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Eurostat dataset
DATASET = "nrg_bal_s"

# Energy unit: TJ | KTOE | GWH
UNIT = "GWH"

# Eurostat geo codes to fetch.  Use "EU27_2020" for the EU27 aggregate,
# or add individual country codes: "DE", "FR", "DK", …
GEO_CODES = [
    "EU27_2020",  # EU-27 total
    "UK", 
    # "DE", "FR", "NL", "DK",   # uncomment to add countries
]
GEO_CODES = [
    "EU27_2020",  # EU-27 aggregate
    "NO",         # Norway
    "UK",         # United Kingdom
    "BA",         # Bosnia and Herzegovina
    "ME",         # Montenegro
    "MK",         # North Macedonia
    "AL",         # Albania
    "RS",         # Serbia
    "XK",         # Kosovo
]

# ---------------------------------------------------------------------------
# Sector codes  (nrg_bal dimension)
# ---------------------------------------------------------------------------
SECTORS = {"International Shipping" : "INTMARB",
            "International Aviation" : "INTAVI",
            "Domestic Aviation" : "FC_TRA_DAVI_E",
            "Domestic Shipping" : "FC_TRA_DNAVI_E",
            "Road Transport" : "FC_TRA_ROAD_E",
            "Passenger Car Registrations" : ""
            }

# ---------------------------------------------------------------------------
# Fuel / product codes  (siec dimension)
# Format: siec_code -> (label, fuel_category)
# ---------------------------------------------------------------------------
if DATASET == "nrg_bal_c":
    SIEC_CODES = {
        "TOTAL":        ("Total",                               "total"),
        # ── Fossil fuels ─────────────────────────────────────────────────────
        "O4100_TOT":    ("Motor Gasoline (Petrol)",            "fossil"),
        "O4652XR5210B": ("Road Diesel / Gas Oil",              "fossil"),
        "O4671XR5220B": ("Aviation Kerosene (Jet Fuel)",       "fossil"),
        "O4661XR5230B": ("Residual Fuel Oil / HFO",            "fossil"),  # shipping
        "O4200":        ("LPG",                                "fossil"),
        "G3000":        ("Natural Gas",                        "fossil"),
        # ── Electricity ──────────────────────────────────────────────────────
        "E7000":        ("Electricity",                        "electric"),
        # ── Biofuels ─────────────────────────────────────────────────────────
        "R5210B":       ("Biogasoline",                        "biofuel"),
        "R5220":        ("Biodiesels",                         "biofuel"),
        "R5230B":       ("Bio Jet Kerosene",                   "biofuel"),
        "R5300":        ("Other Liquid Biofuels",              "biofuel"),
        "R5410-5415":   ("Biogas",                             "biofuel"),
    }
elif DATASET == "nrg_bal_s":
    SIEC_CODES = {
        "TOTAL":        ("Total",                               "total"),
        # ── Fossil fuels ─────────────────────────────────────────────────────
        "O4000XBIO":    ("Oil and petroleum products (excluding biofuel portion)", "fossil"),
        "G3000":        ("Natural Gas",                        "fossil"),
        # ── Electricity ──────────────────────────────────────────────────────
        "E7000":        ("Electricity",                        "electric"),
        # ── Biofuels ─────────────────────────────────────────────────────────
        "RA000":        ("Renewables and biofuels",            "biofuel"),
    }
else:
    raise ValueError("Unknown Dataset")

SINCE_YEAR = 2000

# ---------------------------------------------------------------------------
# Main loader
# ---------------------------------------------------------------------------

def load_transport_energy(
    sectors: dict = SECTORS,
    siec_codes: dict = SIEC_CODES,
    geo_codes: list = GEO_CODES,
    since_year: str = SINCE_YEAR,       # filter for years >= this
    unit: str = UNIT,
    batch_size: int = 5,          # number of sectors per API call
) -> pd.DataFrame:
    """
    Fetch and return a tidy DataFrame of transport energy consumption.

    Columns
    -------
    geo          : Eurostat geo code (e.g. EU27_2020)
    geo_label    : Human-readable country / aggregate name
    sector_code  : Eurostat nrg_bal code
    sector       : Human-readable sector name
    siec_code    : Eurostat product/fuel code
    fuel_label   : Human-readable fuel name
    fuel_category: fossil | electric | biofuel
    time         : Year (string, e.g. "2022")
    value        : Energy in the requested unit (default: TJ)
    unit         : Unit label
    """

    siec_list = list(siec_codes.keys())
    sector_list = list(sectors.values())

    all_frames = []

    since_year = str(since_year)  # ensure it's a string for the API filter

    # Batch by sector to keep URLs manageable
    for i in range(0, len(sector_list), batch_size):
        batch_sectors = sector_list[i: i + batch_size]

        print(f"Fetching sectors: {batch_sectors} …")
        filters={
            "sinceTimePeriod": since_year,
            "geo": geo_codes,
            "unit": unit,
            "nrg_bal": batch_sectors,
            "siec": siec_list,
        }
        json = fetch_eurostat(
            dataset=DATASET,
            filters=filters,
        )
        
        df = eurostat_json_to_df(json)

        if df is None or df.empty:
            print("  → No data returned for this batch.")
            continue

        all_frames.append(df)
        time.sleep(1.0)   # be polite to the API

    if not all_frames:
        print("No data retrieved. Check sector/fuel codes and geo selections.")
        sys.exit(1)

    raw = pd.concat(all_frames, ignore_index=True)

    # ── Rename / enrich columns ──────────────────────────────────────────
    raw["sector"]        = raw["nrg_bal"].map(dict(zip(sectors.values(), sectors.keys())))
    raw["fuel_label"]    = raw["siec"].map(lambda c: siec_codes.get(c, (c, "unknown"))[0])
    raw["fuel_category"] = raw["siec"].map(lambda c: siec_codes.get(c, (c, "unknown"))[1])

    # Duplicate UK data to make time series consistent and not artificially dropping after BREXIT.
    # Alternative: Remove UK (and Ireland) from model scope - not desired.
    uk_2019 = raw.loc[(raw['geo'] == 'UK') & (raw['time'] == '2019')]
    duplicates = [
        uk_2019.assign(time=year)
        for year in ['2020', '2021', '2022', '2023', '2024']
    ]
    raw = pd.concat([raw, *duplicates], ignore_index=True)

    # Drop rows with no value (sparse cells = genuinely missing data)
    raw = raw.dropna(subset=["value"])
    raw["value"] = pd.to_numeric(raw["value"], errors="coerce")

    # ── Tidy column order ────────────────────────────────────────────────
    cols = ["geo", "nrg_bal", "sector",
            "siec", "fuel_label", "fuel_category",
            "time", "value", "unit"]
    tidy = raw[[c for c in cols if c in raw.columns]].copy()
    tidy = tidy.sort_values(["geo", "sector", "fuel_category", "fuel_label", "time"])

    return tidy


# ---------------------------------------------------------------------------
# Convenience: category-level aggregates
# ---------------------------------------------------------------------------

def aggregate_by_category(df: pd.DataFrame) -> pd.DataFrame:
    """
    Collapse individual fuel codes into the three category totals
    (fossil / electric / biofuel) per sector, year, and geo.
    """
    agg = (
        df.groupby(["sector", "fuel_category", "time", "unit"],
                   as_index=False)["value"]
        .sum()
    )
    agg = agg.sort_values(["sector", "fuel_category", "time"])
    agg["geo"] = "Europe"
    return agg


def pivot_category_totals(df_agg: pd.DataFrame, geo: str = "Europe") -> pd.DataFrame:
    """
    Pivot the aggregated DataFrame into a wide table:
      rows = (sector, time)
      cols = fossil_TJ | electric_TJ | biofuel_TJ
    """
    sub = df_agg[df_agg["geo"] == geo].copy()
    unit = sub["unit"].iloc[0] if len(sub) > 0 else "TJ"
    wide = sub.pivot_table(
        index=["sector", "time"],
        columns="fuel_category",
        values="value",
        aggfunc="sum",
    ).reset_index()
    wide.columns.name = None
    for cat in ["fossil", "electric", "biofuel"]:
        col = f"{cat}_{unit}"
        wide[col] = wide.get(cat, 0).fillna(0)
    keep = ["sector", "time"] + [c for c in wide.columns if c.endswith(f"_{unit}")]
    return wide[keep].sort_values(["sector", "time"])


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 60)
    print("European Transport Energy Consumption Loader")
    print(f"Dataset : {DATASET}")
    print(f"Unit    : {UNIT}")
    print(f"Geo     : {GEO_CODES}")
    print(f"Initial Year: {SINCE_YEAR}")
    print("=" * 60)
    OUT_DIR = os.getcwd() + "/data/Eurostat/outputs"
    # 1. Fetch tidy data
    df_long = load_transport_energy()
    print(f"\n✓ Retrieved {len(df_long):,} data points.")

    # 2. Save long / tidy format
    long_path = "transport_energy_EU_long.csv"
    df_long.to_csv(OUT_DIR + "/" + long_path, index=False)
    print(f"✓ Tidy data saved  → {long_path}")

    # 3. Aggregate to fuel categories
    df_agg = aggregate_by_category(df_long)

    agg_path = "transport_energy_EU_category.csv"
    df_agg.to_csv(OUT_DIR + "/" + agg_path, index=False)
    print(f"✓ Category totals  → {agg_path}")

    # 4. Wide pivot for quick inspection
    df_wide = pivot_category_totals(df_agg, geo="Europe")
    wide_path = "transport_energy_EU_wide.csv"
    df_wide.to_csv(OUT_DIR + "/" + wide_path, index=False)
    print(f"✓ Wide pivot table → {wide_path}")

    # 5. Quick summary: latest year available per sector
    print("\n── Latest year summary (EU27, all fuel categories) ──────────")
    latest = (
        df_agg[df_agg["geo"] == "Europe"]
        .sort_values("time")
        .groupby(["sector", "fuel_category"])
        .last()
        .reset_index()[["sector", "fuel_category", "time", "value", "unit"]]
    )
    print(latest.to_string(index=False))
    print("\nDone.")