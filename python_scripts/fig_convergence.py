from pybalmorel import MainResults
import pandas as pd
import matplotlib.pyplot as plt
import os
import balmorel_loading as bal_loading

def plot_convergence(files) -> None:
    """
    Plot convergence of the model results for different scenarios.
    Inputs:
     - dictionary_results: A dictionary containing the model results for different scenarios.
    Outputs:
     - A plot of the convergence of the model results for different scenarios.
    """

    map_iteration = {
        'base1': 1,
        'base2': 2,
        'base3': 3,
        'base4': 4,
        'base': 5,
        'subsidy1': 1,
        'subsidy2': 2,
        'subsidy3': 3,
        'subsidy4': 4,
        'subsidy': 5,
        'mandate1': 1,
        'mandate2': 2,
        'mandate3': 3,
        'mandate4': 4,
        'mandate': 5
    }
    scenario_identifier = {
        'base1': 'Baseline',
        'base2': 'Baseline',
        'base3': 'Baseline',
        'base4': 'Baseline',
        'base': 'Baseline',
        'subsidy1': 'Subsidy',
        'subsidy2': 'Subsidy',
        'subsidy3': 'Subsidy',
        'subsidy4': 'Subsidy',
        'subsidy': 'Subsidy',
        'mandate1': 'Mandate',
        'mandate2': 'Mandate',
        'mandate3': 'Mandate',
        'mandate4': 'Mandate',
        'mandate': 'Mandate'
    }
    x_displacement = {
        'base1': 0,
        'base2': 0,
        'base3': 0,
        'base4': 0,
        'base': 0,
        'subsidy1': 0.1,
        'subsidy2': 0.1,
        'subsidy3': 0.1,
        'subsidy4': 0.1,
        'subsidy': 0.1,
        'mandate1': -0.1,
        'mandate2': -0.1,
        'mandate3': -0.1,
        'mandate4': -0.1,
        'mandate': -0.1
    }

    directory = os.getcwd()
    path = os.path.join(directory, 'gdxfiles')

    df_capture_price = pd.DataFrame()
    df_electricity_price = pd.DataFrame()
    df_full_load_hours = pd.DataFrame()

    fig, ax = plt.subplots(3,1, figsize=(12, 6))
    for scenario in files:
        gdx_file = f'MainResults_{scenario}.gdx'
        scenario_name = scenario_identifier[scenario]
        capture_price, electricity_price = bal_loading.load_balmorel_electricity_prices(gdx_file=gdx_file, path=path)
        full_load_hours = bal_loading.load_balmorel_fullloadhours(gdx_file=gdx_file, path=path)
        capture_price_2050 = capture_price.loc[capture_price.index[-1]]
        electricity_price_2050 = electricity_price.loc[electricity_price.index[-1]]
        full_load_hours_2050 = full_load_hours.loc[full_load_hours.index[-1]]
        df_capture_price.loc[scenario_name, map_iteration[scenario]] = capture_price_2050
        df_electricity_price.loc[scenario_name, map_iteration[scenario]] = electricity_price_2050
        df_full_load_hours.loc[scenario_name, map_iteration[scenario]] = full_load_hours_2050
        print(f"Capture price for {scenario}: {capture_price_2050}")
        print(f"Electricity price for {scenario}: {electricity_price_2050}")
        print(f"Full load hours for {scenario}: {full_load_hours_2050}")

    ax[0].plot(df_capture_price.T, marker='o', color=['black', 'teal', 'crimson'], label=['Baseline', 'Subsidy', 'Mandate'])
    ax[1].plot(df_electricity_price.T, marker='o', color=['black', 'teal', 'crimson'], label=['Baseline', 'Subsidy', 'Mandate'])
    ax[2].plot(df_full_load_hours.T, marker='o', color=['black', 'teal', 'crimson'], label=['Baseline', 'Subsidy', 'Mandate'])

    ax[0].set_title('Capture Price Convergence')
    ax[0].set_xlabel('Iteration')
    ax[0].set_ylabel('Capture Price (EUR/MWh)')
    ax[1].set_title('Electricity Price Convergence')
    ax[1].set_xlabel('Iteration')
    ax[1].set_ylabel('Electricity Price (EUR/MWh)')
    ax[2].set_title('Full Load Hours Convergence')
    ax[2].set_xlabel('Iteration')
    ax[2].set_ylabel('Full Load Hours')
    ax[0].grid(True)
    ax[1].grid(True)
    ax[2].grid(True)
    ax[0].legend()
    ax[1].legend()
    ax[2].legend()
    ax[0].set_xticks(range(1, 6))
    ax[1].set_xticks(range(1, 6))
    ax[2].set_xticks(range(1, 6))
    ax[0].set_xticklabels(range(1, 6))
    ax[1].set_xticklabels(range(1, 6))
    ax[2].set_xticklabels(range(1, 6))
    fig.subplots_adjust(hspace=0.4, wspace=0.3, bottom=0.1, top=0.95, left=0.1, right=0.95)
    plt.show()

    return None

if __name__ == "__main__":
    files = ['base1', 'base2', 'base3', 'base4', 'base',
             'subsidy1', 'subsidy2', 'subsidy3', 'subsidy4', 'subsidy',
             'mandate1', 'mandate2', 'mandate3', 'mandate4', 'mandate',]
    # files = ['base1', 'base2',
    #          'subsidy1', 'subsidy2',
    #          'mandate1', 'mandate2']
    plot_convergence(files)