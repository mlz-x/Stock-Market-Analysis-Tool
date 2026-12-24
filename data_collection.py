import os
from pathlib import Path
import databento as db

# collects MNQ market data
def collect_data():
    # gets the API key
    api_key = os.getenv("DATABENTO_API_KEY")

    # checks the API key exists
    if not api_key:
        raise ValueError("Databento API key was not found.")

    # connects to Databento
    client = db.Historical(api_key)

    # starts data collection
    print("Requesting MNQ data from Databento...")

    data = client.timeseries.get_range(
        dataset="GLBX.MDP3",
        symbols="MNQ.v.0",
        schema="ohlcv-1m",
        stype_in="continuous",
        start="2026-10-19",
        end="2026-11-19"
    )

    # converts the data to a DataFrame
    df = data.to_df()

    # checks if data was returned
    if df.empty:
        print("No data was returned.")
        return

    # gets the project folder
    project_folder = Path(__file__).resolve().parent

    # creates the raw data folder
    output_folder = project_folder / "data" / "raw"
    output_folder.mkdir(parents=True, exist_ok=True)

    # sets the CSV file path
    output_file = output_folder / "mnq_ohlcv_1m.csv"

    # saves the data to CSV
    df.to_csv(output_file)

    # prints the collection results
    print("\nData collection successful!")
    print(f"Records collected: {len(df):,}")
    print(f"Saved to: {output_file}")

    # displays the first five records
    print("\nFirst five records:")
    print(df.head())

    # displays DataFrame information
    print("\nData information:")
    df.info()

# runs the collection function
if __name__ == "__main__":
    collect_data()