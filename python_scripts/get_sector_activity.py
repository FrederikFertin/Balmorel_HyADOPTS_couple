import pandas as pd
import os
import statsmodels.api as sm
from python_scripts.eurostat_api_functions import fetch_eurostat, eurostat_json_to_df

"""
Sources:
    [1] https://www.easa.europa.eu/en/domains/environment/eaer/overview-aviation-sector

    [2] EMSA. Potential of Hydrogen as Fuel for Shipping. Tech. rep. Lisbon: European Maritime Safety Agency, 2023.

    [3] IEA (2025), Energy demand in road transport, by mode and vehicle type, in advanced and emerging economies, 2023, IEA, Paris
        https://www.iea.org/data-and-statistics/charts/energy-demand-in-road-transport-by-mode-and-vehicle-type-in-advanced-and-emerging-economies-2023,
        Licence: CC BY 4.0

    [4] https://www.petrochemistry.eu/wp-content/uploads/2021/03/Petrochemicals_Paper_hydrogen-1.pdf (February, 2021)

    [5] IEA. Oil 2024: Analysis and forecast to 2030. 2024. url: https://iea.blob.core.windows.net/assets/493a4f1b-c0a8-4bfc-be7b-b9c0761a3e5e/Oil2024.pdf.

    [6] EHB. Analysing future demand, supply, and transport of hydrogen. Accessed: 2024-08-07. 2021.
        url: https://ehb.eu/files/downloads/EHB-Analysing-the-future-demand-supply-and-transport-of-hydrogen-June-2021-v3.pdf.

    [7] Stijn Vercammen et al. Study on hydrogen in ports and industrial coastal areas.
        Tech. rep. Clean Hydrogen Partnership, Jan. 2023. doi: 10.2843/929504.
"""

END_YEAR = 2050
OUT_DIR = os.getcwd() + "/data"

def aggregate_by_category(df: pd.DataFrame, groupers: list) -> pd.DataFrame:
    """
    Collapse individual fuel codes into the three category totals
    (fossil / electric / biofuel) per sector, year, and geo.
    """
    agg = (
        df.groupby(groupers,
                as_index=False)["value"]
        .sum()
    )
    agg = agg.sort_values(groupers)
    agg["geo"] = "Europe"
    return agg

# ---------------------- TRANSPORT SECTORS ----------------------

def AviationInitializer(end_year:int = END_YEAR):
    # SECTORS = ("International Aviation",
    #         "Domestic Aviation",
    # )

    df = pd.read_csv(OUT_DIR + "/transport_energy_EU_wide.csv")
    df["total_GWH"] = df[["fossil_GWH", "electric_GWH", "biofuel_GWH"]].sum(axis=1)

    df_dom = df.loc[df["sector"] == "Domestic Aviation"]
    df_int = df.loc[df["sector"] == "International Aviation"]

    # 2050 low, medium, high projection (number of flights annually):
    # 9.4, 11.8 and 13.8 million flights [1]
    # 2023 level: 8.35 million flights
    # Increases of 12.6, 41.3, and 65.3 percent.

    flights_2023 = 8.35
    flights_2050_scenarios = (9.4, 11.8, 13.8)
    scenarios = ("LOW", "MEDIUM", "HIGH")
    timeframe = end_year - 2023
    CAGR_scenarios = [(future_level/flights_2023)**(1/timeframe)-1 for future_level in flights_2050_scenarios]
    print(f"Growth scenarios (CAGR): Low - {round(CAGR_scenarios[0]*100,3)}%, Medium - {round(CAGR_scenarios[1]*100,3)}%, High - {round(CAGR_scenarios[2]*100,3)}%")

    def get_forecasts_and_initial_shares(df_historical):
        last_ix = df_historical.index[-1]
        FIRST_YEAR = int(df_historical.loc[last_ix, "time"])
        latest_demand = df_historical.loc[last_ix, "total_GWH"]
        forecast_horizon = range(FIRST_YEAR, END_YEAR+1)
        forecast = pd.DataFrame(data= {"time": list(df_historical["time"]) + list(forecast_horizon[1:]),
                                        **{f"{scenarios[ix]}_GWH": list(df_historical["total_GWH"]) + 
                                                                    [latest_demand * (1+CAGR_scenarios[ix])**(yr-FIRST_YEAR) for yr in forecast_horizon[1:]]
                                        for ix in range(len(scenarios))},
                                        })
        initial_shares = {"Jetfuel": df_historical.loc[last_ix, "fossil_GWH"] / latest_demand,
                    "BioKero": df_historical.loc[last_ix, "biofuel_GWH"] / latest_demand,
                    "SynKero": 0,
                    }
        forecast["value"] = forecast["MEDIUM_GWH"] # Set the default forecast to the medium scenario, but keep the low and high scenarios in the dataframe for sensitivity analysis.
        return forecast, initial_shares

    fc_dom, inits_dom = get_forecasts_and_initial_shares(df_dom)
    fc_int, inits_int = get_forecasts_and_initial_shares(df_int)
    inits_dom = {k + " DA": v for k,v in inits_dom.items()}
    inits_int = {k + " IA": v for k,v in inits_int.items()}

    return {"international aviation": {"IA projected demand": fc_int, "Initial Shares": inits_int, "Initial Year": df_int["time"].iloc[-1]},
            "domestic aviation": {"DA projected demand": fc_dom, "Initial Shares": inits_dom, "Initial Year": df_dom["time"].iloc[-1]},
            }

def _shipping_initializer(end_year:int, 
                          sector:str,
                          CAGR,
                          ):
    df = pd.read_csv(OUT_DIR + "/transport_energy_EU_wide.csv")
    df["total_GWH"] = df[["fossil_GWH", "electric_GWH", "biofuel_GWH"]].sum(axis=1)

    df_historical = df.loc[df["sector"] == sector]

    effiency_gain = 0.20 # Total expected efficiency increase over period [2].
    
    last_ix = df_historical.index[-1]
    FIRST_YEAR = int(df_historical.loc[last_ix, "time"])
    timeframe = end_year - FIRST_YEAR
    kappa = (1-effiency_gain)**(1/timeframe)-1 # annual efficiency gain
    
    latest_demand = df_historical.loc[last_ix, "total_GWH"]
    forecast_horizon = range(FIRST_YEAR, END_YEAR+1)
    forecast = pd.DataFrame(data= {"time": list(df_historical["time"]) + list(forecast_horizon[1:]),
                                   "value": list(df_historical["total_GWH"]) + 
                                                [latest_demand * (1+CAGR+kappa)**(yr-FIRST_YEAR) for yr in forecast_horizon[1:]],
                                    })
    sector_initials = "".join([s[0] for s in sector.split(" ")])
    initial_shares = {"HFO " + sector_initials: df_historical.loc[last_ix, "fossil_GWH"] / latest_demand,
                "MeOH " + sector_initials: df_historical.loc[last_ix, "biofuel_GWH"] / latest_demand}
    if sector_initials == "IS":
        initial_shares.update({"NH3 IS": 0})
    else:
        initial_shares.update({"Electric DS": df_historical.loc[last_ix, "electric_GWH"] / latest_demand,
                               "H2FC DS": 0})

    return {sector.lower(): {sector_initials + " projected demand": forecast, "Initial Shares": initial_shares, "Initial Year": df_historical["time"].iloc[-1]}}

def InternationalShippingInitializer(end_year:int = END_YEAR):
    sector = "International Shipping"
    CAGR = 0.018 # Sectoral growth year on year [2].
    return _shipping_initializer(end_year, sector, CAGR)

def DomesticShippingInitializer(end_year:int = END_YEAR):
    sector = "Domestic Shipping"
    CAGR = 0.020 # Sectoral growth year on year [2].
    return _shipping_initializer(end_year, sector, CAGR)

def get_road_transport_initials():
    """ 
        Vehicle types [vehicle]:
            - [LOR_GT3P5]   Lorries > 3.5 tonnes
            - [TRC]         Road tractors
            - [VG_LE3P5]    Goods road motor vehicles <= 3.5 tonnes
            - [BUS_MCO_TRO] Buses, motor coaches, and trolley buses
            - [CAR]         Passenger cars

        Motor energy [mot_nrg]:
            - [ELC]         Electricity
            - [HYD_FCELL]   Hydrogen and fuel cells
    """
    HD_VEHICLES = ["LOR_GT3P5", "TRC", "BUS_MCO_TRO"]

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
    DATASETS = [("road_eqs_carage", ["age", "time"]),
                ("road_eqs_lorroa",["age", "vehicle", "time"]),
                ("road_eqs_zev", ["mot_nrg", "vehicle", "unit", "time"]),
                ("road_eqs_busage",["age", "time"]),
                ]
                # ("road_eqr_zev",["mot_nrg", "vehicle", "unit", "time"])]
    SINCE_YEAR = 2013

    all_frames = []
    for data in DATASETS:
        dataset = data[0]
        filters={
            "sinceTimePeriod": str(SINCE_YEAR),
            "geo": GEO_CODES,
        }

        json = fetch_eurostat(
            dataset=dataset,
            filters=filters,
        )
        raw = eurostat_json_to_df(json)

        if raw is None or raw.empty:
            print("  → No data returned for this batch.")
            continue
        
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
        df = aggregate_by_category(raw, groupers=data[1])

        all_frames.append(df)

    df1 = all_frames[0]
    df2 = all_frames[1] # 
    df3 = all_frames[2] # Zero emissions vehicles data
    df4 = all_frames[3] # Bus dataframe

    initial_shares = {"Heavy Duty Road Transport" : {},
                    "Light Duty Road Transport" : {},}

    for e, lbl in zip(["ELC", "HYD_FCELL"], ["BEV", "FCEV"]):
        df_zev = df3.loc[(df3["unit"] == "NR") & (df3["time"] == "2024") & (df3["mot_nrg"] == e)]
        bev_ld = df_zev.loc[df3['vehicle'] == 'CAR',"value"].sum()
        n_ld = df1.loc[(df1["time"] == "2024") & (df1['age']=="TOTAL"),"value"].sum()
        bev_hd = df_zev.loc[pd.Series([x in HD_VEHICLES for x in df3['vehicle']]),"value"].sum()
        n_hd = df2.loc[pd.Series([x in HD_VEHICLES for x in df2['vehicle']]) & (df2["time"] == "2024") & (df2['age']=="TOTAL"),"value"].sum() + df4.loc[(df4["time"] == "2024") & (df4['age']=="TOTAL"),"value"].sum()
        initial_shares["Heavy Duty Road Transport"]["HD " + lbl] = bev_hd / n_hd
        initial_shares["Light Duty Road Transport"]["LD " + lbl] = bev_ld / n_ld
    for sector in initial_shares.keys():
        initial_shares[sector][sector[0] + "D Fossil"] = 1-sum(initial_shares[sector].values())
    
    return initial_shares

def RoadTransportInitializer(end_year:int = END_YEAR): # , CAGR:float = 0.0156 - old assumption.
    df = pd.read_csv(OUT_DIR + "/transport_energy_EU_wide.csv")
    df["total_GWH"] = df[["fossil_GWH", "electric_GWH", "biofuel_GWH"]].sum(axis=1)
    df_transport = df.loc[df["sector"] == "Road Transport"]

    X = df_transport[["time"]]
    X_ols = sm.add_constant(X)
    model = sm.OLS(df_transport["total_GWH"], X_ols)
    results = model.fit()
    fitted = model.predict(results.params)

    last_ix = df_transport.index[-1]
    FIRST_YEAR = int(df_transport.loc[last_ix, "time"])

    CAGR = (fitted[-1]/fitted[0])**(1/(len(fitted)-1))-1

    latest_demand = df_transport.loc[last_ix, "total_GWH"]
    forecast_horizon = range(FIRST_YEAR, END_YEAR+1)
    forecast = pd.DataFrame(data= {"time": list(df_transport["time"]) + list(forecast_horizon[1:]),
                                   "value": list(df_transport["total_GWH"]) + 
                                                                [latest_demand * (1+CAGR)**(yr-FIRST_YEAR) for yr in forecast_horizon[1:]],
                                    })
    initial_shares = {"fossil": df_transport.loc[last_ix, "fossil_GWH"] / latest_demand,
                "biofuel": df_transport.loc[last_ix, "biofuel_GWH"] / latest_demand,
                "electric": df_transport.loc[last_ix, "electric_GWH"] / latest_demand,
                }
    
    split = 0.32 # Based on energy demand split betweeen vehicle types [3].
    #split = 0.27 # Based on historical emissions, the split between heavy and light duty transport is 27% heavy duty and 73% light duty.
    df_heavy = forecast.copy()
    df_heavy["value"] *= split
    df_light = forecast.copy()
    df_light["value"] *= (1-split)

    initial_shares_sectors = get_road_transport_initials()

    return {"light duty": {"LD projected demand": df_light, "Initial Shares": initial_shares_sectors["Light Duty Road Transport"], "Initial Year": df_transport["time"].iloc[-1]},
            "heavy duty": {"HD projected demand": df_heavy, "Initial Shares": initial_shares_sectors["Heavy Duty Road Transport"], "Initial Year": df_transport["time"].iloc[-1]}
            }

def getTransportActivity(end_year:int = END_YEAR):
    avi = AviationInitializer(end_year)
    int_ship = InternationalShippingInitializer(end_year)
    dom_ship = DomesticShippingInitializer(end_year)
    rt = RoadTransportInitializer(end_year)
    return {**avi, **int_ship, **dom_ship, **rt}

# ---------------------- INDUSTRY SECTORS ----------------------

def getRefiningCAGR():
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
    DATASET = "nrg_bal_s"
    SINCE_YEAR = 2000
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
    filters={
        "sinceTimePeriod": str(SINCE_YEAR),
        "geo": GEO_CODES,
        "unit": "KTOE",
        "nrg_bal": "NRG_PR_E",
        "siec": list(SIEC_CODES.values()),
    }
    json = fetch_eurostat(
        dataset=DATASET,
        filters=filters,
    )
    raw = eurostat_json_to_df(json)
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
    df = aggregate_by_category(raw, groupers = ["time"])[["time","value"]].astype(float)

    X = df[["time"]].astype(int)
    X_ols = sm.add_constant(X)
    model = sm.OLS(df["value"].astype(float), X_ols)
    results = model.fit()
    fitted = model.predict(results.params)

    CAGR = (fitted[-1]/fitted[0])**(1/(len(fitted)-1)) - 1
    return CAGR, df

def getRefiningActivity(end_year:int = END_YEAR):
    initial_shares = {"Grey Refinery": 1, "Blue Refinery":0, "Green Refinery":0} # Based on [4]
    initial_activity = 2.4 # Based on [4] - 2.4 mio. tons of hydrogen consumption in 2020
    FIRST_YEAR = 2020

    CAGR, df = getRefiningCAGR() # Based on historical (de)growth of refinery energy consumption, as a proxy for hydrogen demand in refining.
    final_year_in_data = df["time"].iloc[-1]

    diffs = {year : (df.loc[df["time"] == year, "value"].iloc[0] - df.loc[df["time"] == year - 1, "value"].iloc[0]) / df.loc[df["time"] == year - 1, "value"].iloc[0] for year in range(FIRST_YEAR+1, int(final_year_in_data + 1))}

    forecast_horizon = range(int(final_year_in_data+1), END_YEAR+1)
    historical_horizon = range(FIRST_YEAR, int(final_year_in_data + 1))
    historical_data = []
    for year in historical_horizon:
        if year in diffs:
            initial_activity *= (1 + diffs[year])
        historical_data.append(initial_activity)
    forecast = pd.DataFrame(data= {"time": list(historical_horizon) + list(forecast_horizon),
                                   "value": historical_data + [historical_data[-1] * (1+CAGR)**(yr-final_year_in_data) for yr in forecast_horizon],
                                    })
    
    return {"refinery": {"refinery projected demand": forecast, "Initial Shares": initial_shares, "Initial Year": final_year_in_data}}

def getAmmoniaFertilizerActivity(end_year:int = END_YEAR):
    initial_level = 19.1 # Based on [6] - 19.1 million tons of ammonia used for fertilizer production in 2021.
    initial_shares = {"Grey NH3": 1, "Blue NH3":0, "Green NH3":0} # Based on [6]
    FIRST_YEAR = 2021
    forecast_horizon = range(FIRST_YEAR, END_YEAR+1)
    # Assume no growth in demand for ammonia in fertilizer production, as a simplifying assumption.
    forecast = pd.DataFrame(data= {"time": list(forecast_horizon),
                                   "value": [initial_level for _ in forecast_horizon],
                                    })
    return {"fertilizer": {"fertilizer projected demand": forecast, "Initial Shares": initial_shares, "Initial Year": FIRST_YEAR}}

def getSteelActivity(end_year:int = END_YEAR):
    return {"steel": None}

def getNaphthaActivity(end_year:int = END_YEAR):
    return {"naphtha": None}

def getHighTemperatureActivity(end_year:int = END_YEAR):
    return {"high temperature": None}

def getMethanolProductionActivity(end_year:int = END_YEAR):
    initial_level = 2.3 # Based on [7] - 2.3 million tons of methanol produced across Europe in 2020
    initial_shares = {"Grey MeOH": 1, "Blue MeOH":0, "BioMeOH":0, "eMeOH":0} # Based on [6]
    FIRST_YEAR = 2020
    forecast_horizon = range(FIRST_YEAR, END_YEAR+1)
    # Assume no growth in demand for ammonia in fertilizer production, as a simplifying assumption.
    forecast = pd.DataFrame(data= {"time": list(forecast_horizon),
                                   "value": [initial_level for _ in forecast_horizon],
                                    })
    return {"MeOH": {"methanol projected production": forecast, "Initial Shares": initial_shares, "Initial Year": FIRST_YEAR}}

def getIndustryActivity(end_year:int = END_YEAR):
    return {**getRefiningActivity(end_year),
            **getAmmoniaFertilizerActivity(end_year),
            **getMethanolProductionActivity(end_year),
            **getSteelActivity(end_year),
            **getNaphthaActivity(end_year),
            **getHighTemperatureActivity(end_year)}

def getSectorActivity(end_year:int = END_YEAR):
    allSectors = {**getIndustryActivity(end_year), **getTransportActivity(end_year)}
<<<<<<< HEAD
    activity_projections = {list(v.keys())[0]: 
=======
    activity_projections = {list(v.keys())[0]:
>>>>>>> 758d27b7a0f7591897bc562175b5ae5ef3d284d9
                            pd.Series(v[list(v.keys())[0]]["value"].values, index = v[list(v.keys())[0]]["time"])
                            for k,v in allSectors.items() if v is not None}
    initial_shares = {i + " initial share": j for k,v in allSectors.items() if v is not None for i,j in v["Initial Shares"].items()}
    return activity_projections, initial_shares

