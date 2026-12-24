import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# sets the project folder locations
project_folder = Path(__file__).resolve().parent
data_folder = project_folder / "data" / "processed"
output_folder = project_folder / "visualisations"

# creates the visualisations folder if needed
output_folder.mkdir(parents=True, exist_ok=True)

# saves each chart as an image
def save_chart(title, filename, x_label, y_label):
    # adds the chart title and labels
    plt.title(title)
    plt.xlabel(x_label)
    plt.ylabel(y_label)

    # sets the session name rotation
    plt.xticks(rotation=0)

    # adds horizontal grid lines
    plt.grid(axis="y", linestyle="--", alpha=0.5)

    # adjusts the chart layout
    plt.tight_layout()

    # saves the chart as a PNG file
    plt.savefig(output_folder / filename, dpi=300)

    # closes the chart
    plt.close()

# creates the visualisations for all four insights
def create_visualisations():
    # insight 1 - market session comparison
    # loads the session comparison results
    df = pd.read_csv(
        data_folder / "session_comparison.csv",
        index_col=0
    )

    # defines the three metrics to visualise
    session_charts = [
        {
            "column": "average_volume",
            "title": "Average Trading Volume Across Market Sessions",
            "filename": "insight1_average_volume.png",
            "ylabel": "Average Contracts Per Minute"
        },
        {
            "column": "average_price_range_percent",
            "title": "Average Price Range Across Market Sessions",
            "filename": "insight1_average_price_range.png",
            "ylabel": "Average Price Range (%)"
        },
        {
            "column": "average_price_change_percent",
            "title": "Average Price Movement Across Market Sessions",
            "filename": "insight1_price_movement.png",
            "ylabel": "Average Price Movement (%)"
        }
    ]

    # creates a chart for each session metric
    for chart in session_charts:
        # gets the values for the selected metric
        values = df[chart["column"]]

        # creates a bar chart
        values.plot(kind="bar", figsize=(9, 5))

        # saves the chart
        save_chart(
            chart["title"],
            chart["filename"],
            "Market Session",
            chart["ylabel"]
        )

    # insight 2 - RSI analysis
    # defines the RSI result files
    rsi_files = {
        "70/30": "rsi_price_movement_70_30.csv",
        "80/20": "rsi_price_movement_80_20.csv",
        "90/10": "rsi_price_movement_90_10.csv"
    }

    # stores the RSI results
    rsi_results = []

    # loads the results for each RSI threshold
    for threshold, filename in rsi_files.items():
        # reads the RSI results
        rsi_df = pd.read_csv(data_folder / filename)

        # keeps the results for the 30-minute period
        rsi_df = rsi_df[rsi_df["minutes"] == 30].copy()

        # adds the RSI threshold
        rsi_df["threshold"] = threshold

        # stores the results
        rsi_results.append(rsi_df)

    # combines all RSI results
    rsi_data = pd.concat(rsi_results)

    # arranges the results for the chart
    rsi_chart = rsi_data.pivot(
        index="threshold",
        columns="signal",
        values="average_price_change_percent"
    )

    # sets the threshold order
    rsi_chart = rsi_chart.reindex(["70/30", "80/20", "90/10"])

    # creates the RSI comparison chart
    rsi_chart.plot(kind="bar", figsize=(9, 5))

    # saves the chart
    save_chart(
        "Average Price Change 30 Minutes After RSI Signals",
        "insight2_rsi_comparison.png",
        "RSI Threshold",
        "Average Price Change (%)"
    )

    # insight 3 - daily session price ranges
    # loads the daily session summary
    df = pd.read_csv(
        data_folder / "daily_session_summary.csv",
        index_col=0
    )

    # gets the average daily price range
    values = df["average_daily_range_percent"]

    # creates a bar chart
    values.plot(kind="bar", figsize=(9, 5))

    # saves the chart
    save_chart(
        "Average Daily Price Range Across Market Sessions",
        "insight3_daily_price_range.png",
        "Market Session",
        "Average Daily Price Range (%)"
    )

    # insight 4 - opening hour comparison
    # loads the opening hour comparison results
    df = pd.read_csv(
        data_folder / "opening_hour_comparison.csv",
        index_col=[0, 1]
    )

    # defines the three metrics to visualise
    opening_charts = [
        {
            "column": "average_volume",
            "title": "Trading Volume: First Hour vs Rest of Session",
            "filename": "insight4_opening_hour_volume.png",
            "ylabel": "Average Contracts Per Minute"
        },
        {
            "column": "average_price_change_percent",
            "title": "Price Movement: First Hour vs Rest of Session",
            "filename": "insight4_opening_hour_price_movement.png",
            "ylabel": "Average Price Movement (%)"
        },
        {
            "column": "average_price_range_percent",
            "title": "Price Range: First Hour vs Rest of Session",
            "filename": "insight4_opening_hour_price_range.png",
            "ylabel": "Average Price Range (%)"
        }
    ]

    # creates a chart for each opening hour metric
    for chart in opening_charts:
        # arranges the results by session and period
        chart_data = df[chart["column"]].unstack()

        # sets the order of the two periods
        chart_data = chart_data[
            ["First hour", "Rest of session"]
        ]

        # creates a grouped bar chart
        chart_data.plot(kind="bar", figsize=(9, 5))

        # saves the chart
        save_chart(
            chart["title"],
            chart["filename"],
            "Market Session",
            chart["ylabel"]
        )

# runs the visualisation function
if __name__ == "__main__":
    print("Creating project visualisations...")

    create_visualisations()

    print("\nAll visualisations created successfully!")
    print("Saved in:", output_folder)