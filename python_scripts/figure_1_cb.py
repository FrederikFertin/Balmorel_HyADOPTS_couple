import pandas as pd
import matplotlib.pyplot as plt

def plot_figure_1(model_results_dictionary = dict) -> None:
    scenarios = list(model_results_dictionary.keys())
    sector_hydrogen_demands = ['naphtha hydrogen demand', 'refinery hydrogen demand','fertilizer hydrogen demand','steel hydrogen demand','high temperature hydrogen demand','MeOH hydrogen demand',
                                'light duty hydrogen demand','heavy duty hydrogen demand','domestic shipping hydrogen demand','international shipping hydrogen demand','domestic aviation hydrogen demand','international aviation hydrogen demand',]
    
    dict_sector_results = {}
    dict_results = {}
    for scenario in scenarios:
        df = model_results_dictionary[scenario][sector_hydrogen_demands] / 1e6 # Convert from TWh to MtH2
        dict_results[(scenario)] = df[df.index.get_level_values("time").isin([2050])].sum(axis=1)
        df.columns = [col.replace(" hydrogen demand", "") for col in df.columns]
        df["Scenario"] = scenario
        df = df.reset_index()
        df = df.set_index(["time","Scenario"])
        dict_sector_results[(scenario)] = df[df.index.get_level_values("time").isin([2050])]


    dataframe = pd.concat([dict_sector_results[scenarios[0]],
                            dict_sector_results[scenarios[1]],
                            dict_sector_results[scenarios[2]],
                            dict_sector_results[scenarios[3]]
                            ])

    dict_names = {"naphtha": "HVC\n(Naphtha)", "refinery": "Refinery", "fertilizer": "Fertilizer", "steel": "Steel", "high temperature": "High\ntemperature\nheat", "MeOH": "Methanol",
                  "light duty": "Light-duty\nroad", "heavy duty": "Heavy-duty\nroad", "domestic shipping": "Domestic\nshipping", "international shipping": "International\nshipping",
                  "domestic aviation": "Domestic\naviation", "international aviation": "International\naviation"}
    dataframe = dataframe.rename(columns=dict_names)
    print(dataframe)
    dataframe.to_csv("vensim_results\\sectoral_hydrogen_demand_2050.csv")
    fig = plt.figure()
    fig.set_figheight(6)
    fig.set_figwidth(10)
    ax = plt.subplot2grid((1,1), (0,0), colspan=1)
    dataframe.T.plot(kind='bar', stacked=False, ax=ax, color=['black','teal', 'goldenrod','crimson'], width=0.9,zorder=2)
    for container in ax.containers:
        labels = [f"{bar.get_height():.1f}" if bar.get_height() != 0 else "0.0" for bar in container]
        ax.bar_label(container, labels=labels, padding=2, fontsize=7, rotation=0)
    ax.set_ylabel("")
    ax.set_xlabel("")
    plt.xticks(rotation=0, fontsize=8)
    ax.set_title("2050 sectoral H$_2$ demand (MtH$_2$/y)", fontsize=12)
    ax.legend(labels=["Baseline", "Premium", "Auction", "Mandate"],loc='upper left', fontsize=10,frameon=True)
    ax.grid(axis='y')
    fig.subplots_adjust(bottom=0.15, top=0.90, left=0.05, right=0.95)
    plt.show()

    return None

if __name__ == "__main__":
    baseline_results = pd.read_csv("vensim_results_main\\old\\baseline_results.csv", index_col=0)
    subsidy_results = pd.read_csv("vensim_results_main\\old\\subsidy_results.csv", index_col=0)
    hba_results = pd.read_csv("vensim_results_main\\old\\hba_results.csv", index_col=0)
    mandate_results = pd.read_csv("vensim_results_main\\old\\mandate_results.csv", index_col=0)
    
    result_dictionary = {
                        "baseline": baseline_results,
                        "subsidy": subsidy_results,
                        "hba": hba_results,
                        "mandate" : mandate_results
                        }

    plot_figure_1(result_dictionary)