import subprocess
import sys
from pathlib import Path

# gets the project folder
project_folder = Path(__file__).resolve().parent

# gets the raw data file path
raw_data_file = project_folder / "data" / "raw" / "mnq_ohlcv_1m.csv"

# runs another Python script
def run_script(script_name):
    # gets the script path
    script_file = project_folder / script_name

    # displays the script being executed
    print("\n" + "=" * 50)
    print("Running:", script_name)
    print("=" * 50)

    # runs the script using the current Python environment
    subprocess.run(
        [sys.executable, str(script_file)],
        cwd=project_folder,
        check=True
    )

# runs the complete project
def main():
    print("\nMNQ FUTURES DATA ANALYSIS PROJECT")
    print("=" * 50)

    # checks if new data collection was requested
    refresh_data = "--refresh" in sys.argv

    # collects data if the raw file is missing or refresh is requested
    if not raw_data_file.exists() or refresh_data:
        print("\nCollecting market data...")
        run_script("data_collection.py")
    else:
        print("\nExisting market data found.")
        print("Skipping data collection.")

    # cleans the collected data
    run_script("data_cleaning.py")

    # stores the cleaned data in SQLite
    run_script("database.py")

    # performs the four analyses
    run_script("analysis.py")

    # creates and saves the visualisations
    run_script("visualisations.py")

    # displays the completion message
    print("\n" + "=" * 50)
    print("PROJECT COMPLETED SUCCESSFULLY!")
    print("=" * 50)

    print("\nCleaned data: data/processed/")
    print("Database: data/mnq_trading.db")
    print("Analysis results: data/processed/")
    print("Visualisations: visualisations/")

# runs the main function
if __name__ == "__main__":
    main()