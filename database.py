import pandas as pd
import sqlite3
from pathlib import Path

# stores the cleaned MNQ data in SQLite
def store_data():
    # gets the project folder
    project_folder = Path(__file__).resolve().parent

    # gets the cleaned CSV path
    input_file = project_folder / "data" / "processed" / "mnq_ohlcv_1m_cleaned.csv"

    # reads the cleaned data
    df = pd.read_csv(input_file, index_col=0, parse_dates=True)

    # converts the index to UTC datetime
    df.index = pd.to_datetime(df.index, utc=True)

    # creates the database folder and database if they dont exist
    database_file = project_folder / "data" / "mnq_trading.db"

    # connects to SQLite
    connection = sqlite3.connect(database_file)

    # stores the DataFrame in a database table
    df.to_sql(
        "mnq_ohlcv",
        connection,
        if_exists="replace",
        index=True,
        index_label="timestamp"
    )

    # counts the stored records
    result = connection.execute("SELECT COUNT(*) FROM mnq_ohlcv")
    record_count = result.fetchone()[0]

    # retrieves the first five records
    records = pd.read_sql_query(
        "SELECT * FROM mnq_ohlcv LIMIT 5",
        connection
    )

    # closes the database connection
    connection.close()

    # displays the storage results
    print("\nDatabase storage successful!")
    print("Records stored:", record_count)
    print("Database location:", database_file)

    # displays the first five records
    print("\nFirst five database records:")
    print(records)

# runs the storage function
if __name__ == "__main__":
    store_data()