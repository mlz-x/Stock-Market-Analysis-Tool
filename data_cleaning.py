import pandas as pd
from pathlib import Path

# cleans the MNQ data
def clean_data():
    # gets the project folder
    project_folder = Path(__file__).resolve().parent

    # gets the raw CSV path
    input_file = project_folder / "data" / "raw" / "mnq_ohlcv_1m.csv"

    # reads the raw data
    df = pd.read_csv(input_file, index_col=0, parse_dates=True)

    # converts timestamps to UTC
    df.index = pd.to_datetime(df.index, utc=True)

    # counts the original records
    original_records = len(df)
    print("Original records:", original_records)

    # removes Sunday records
    df = df[df.index.day_of_week != 6].copy()

    # counts removed records
    removed_records = original_records - len(df)
    print("Sunday records removed:", removed_records)

    # removes unused columns
    df = df.drop(columns=[
        "rtype",
        "publisher_id",
        "instrument_id",
        "symbol"
    ])

    # checks for missing values
    print("\nMissing values:")
    print(df.isnull().sum())

    # checks for duplicate timestamps
    print("\nDuplicate timestamps:")
    print(df.index.duplicated().sum())

    # checks for invalid prices
    print("\nInvalid price records:")
    print((df["high"] < df["low"]).sum())

    # creates the output folder
    output_folder = project_folder / "data" / "processed"
    output_folder.mkdir(parents=True, exist_ok=True)

    # sets the output file path
    output_file = output_folder / "mnq_ohlcv_1m_cleaned.csv"

    # saves the cleaned data
    df.to_csv(output_file)

    # prints the cleaning results
    print("\nData cleaning successful!")
    print("Remaining records:", len(df))
    print("Remaining columns:", list(df.columns))
    print("Saved to:", output_file)

# runs the cleaning function
if __name__ == "__main__":
    clean_data()