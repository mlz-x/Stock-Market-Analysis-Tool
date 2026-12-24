import pandas as pd
import sqlite3
from pathlib import Path

# loads cleaned data from the database
def load_data():
    # gets the project folder
    project_folder = Path(__file__).resolve().parent

    # gets the database path
    database_file = project_folder / "data" / "mnq_trading.db"

    # connects to the database
    connection = sqlite3.connect(database_file)

    # loads the data
    df = pd.read_sql_query(
        "SELECT * FROM mnq_ohlcv",
        connection
    )

    # closes the connection
    connection.close()

    # converts timestamps to UTC
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)

    # sets timestamps as the index
    df = df.set_index("timestamp")

    # sorts by timestamp
    df = df.sort_index()

    return df

# groups records by market session
def assign_sessions(df):
    # sets the session times
    sessions = {
        "Asia": {
            "timezone": "Asia/Tokyo",
            "start": 9 * 60,
            "end": 15 * 60
        },
        "London": {
            "timezone": "Europe/London",
            "start": 8 * 60,
            "end": 16 * 60 + 30
        },
        "New York": {
            "timezone": "America/New_York",
            "start": 9 * 60 + 30,
            "end": 16 * 60
        }
    }

    # stores session records
    session_records = []

    # loops through each session
    for session_name, details in sessions.items():
        # converts timestamps to local time
        local_times = df.index.tz_convert(details["timezone"])

        # gets minutes since midnight
        minutes_of_day = local_times.hour * 60 + local_times.minute

        # finds records within session hours
        session_mask = (
            (minutes_of_day >= details["start"]) &
            (minutes_of_day < details["end"])
        )

        # selects the session records
        session_df = df.loc[session_mask].copy()

        # adds the session name
        session_df["session"] = session_name

        # gets the local session date
        session_df["session_date"] = local_times.date[session_mask]

        # gets minutes since session open
        session_df["minutes_from_open"] = (
            minutes_of_day[session_mask] - details["start"]
        )

        # saves the session records
        session_records.append(session_df)

    # combines the session data
    session_data = pd.concat(session_records)

    return session_data

# compares activity between sessions
def calculate_session_statistics(session_data):
    # stores the results
    results = []

    # loops through each session
    for session_name, group in session_data.groupby("session"):
        # sorts by timestamp
        group = group.sort_index()

        # calculates the high-low percentage
        group["price_range_percent"] = (
            (group["high"] - group["low"]) / group["open"]
        ) * 100

        # calculates the closing price change
        price_change = group["close"].pct_change().abs() * 100

        # checks the time between records
        time_difference = group.index.to_series().diff()

        # keeps one-minute price changes
        price_change = price_change.where(
            time_difference == pd.Timedelta(minutes=1)
        )

        # saves the session averages
        results.append({
            "session": session_name,
            "average_volume": group["volume"].mean(),
            "average_price_range_percent": group["price_range_percent"].mean(),
            "average_price_change_percent": price_change.mean()
        })

    # creates a results DataFrame
    statistics = pd.DataFrame(results)

    # sets session as the index
    statistics = statistics.set_index("session")

    return statistics

# calculates RSI
def calculate_rsi(df):
    # gets the closing price change
    price_change = df["close"].diff()

    # separates gains and losses
    gains = price_change.clip(lower=0)
    losses = -price_change.clip(upper=0)

    # gets the 14-period average gains
    average_gains = gains.rolling(window=14).mean()

    # gets the 14-period average losses
    average_losses = losses.rolling(window=14).mean()

    # calculates relative strength
    relative_strength = average_gains / average_losses

    # calculates RSI
    df["RSI"] = 100 - (100 / (1 + relative_strength))

    return df

# finds high and low RSI signals
def analyse_rsi_signals(df, overbought_level, oversold_level):
    # copies the data
    df = df.copy()

    # gets the previous RSI
    previous_rsi = df["RSI"].shift(1)

    # finds RSI moves above the upper level
    overbought = (
        (previous_rsi <= overbought_level) &
        (df["RSI"] > overbought_level)
    )

    # finds RSI moves below the lower level
    oversold = (
        (previous_rsi >= oversold_level) &
        (df["RSI"] < oversold_level)
    )

    # adds a signal column
    df["RSI_signal"] = ""

    # records high RSI signals
    df.loc[overbought, "RSI_signal"] = "High"

    # records low RSI signals
    df.loc[oversold, "RSI_signal"] = "Low"

    # counts the signals
    signal_counts = df["RSI_signal"].value_counts()

    # prints the thresholds and signal counts
    print(
        "\nRSI Thresholds:",
        overbought_level,
        "/",
        oversold_level
    )
    print("High RSI signals:", signal_counts.get("High", 0))
    print("Low RSI signals:", signal_counts.get("Low", 0))

    return df

# measures price changes after RSI signals
def analyse_rsi_price_movement(df):
    # sets the time periods
    periods = [5, 15, 30]

    # stores the results
    results = []

    # calculates changes for each time period
    for minutes in periods:
        # gets the future timestamps
        future_times = df.index + pd.Timedelta(minutes=minutes)

        # gets the future closing prices
        future_prices = df["close"].reindex(future_times).to_numpy()

        # calculates the percentage change
        price_changes = (
            (future_prices / df["close"].to_numpy()) - 1
        ) * 100

        # adds changes to the DataFrame
        df[f"change_{minutes}min"] = price_changes

    # selects RSI signal records
    signals = df[df["RSI_signal"] != ""].copy()

    # compares high and low signals
    for signal_type, group in signals.groupby("RSI_signal"):
        # gets the average change for each period
        for minutes in periods:
            # gets the average percentage change
            average_change = group[f"change_{minutes}min"].mean()

            # counts records with future prices
            valid_records = group[f"change_{minutes}min"].count()

            # saves the results
            results.append({
                "signal": signal_type,
                "minutes": minutes,
                "average_price_change_percent": average_change,
                "valid_records": valid_records
            })

    # creates a results DataFrame
    results_df = pd.DataFrame(results)

    # prints the results
    print("\nAverage Price Changes After RSI Signals")
    print(results_df.round(4))

    return results_df

# calculates daily session ranges
def analyse_daily_session_ranges(session_data):
    # stores daily session results
    daily_results = []

    # loops through each session and date
    for (session_name, session_date), group in session_data.groupby(
        ["session", "session_date"]
    ):
        # sorts by timestamp
        group = group.sort_index()

        # gets the first opening price
        opening_price = group["open"].iloc[0]

        # gets the session high
        highest_price = group["high"].max()

        # gets the session low
        lowest_price = group["low"].min()

        # calculates the high-low difference
        price_range = highest_price - lowest_price

        # calculates the session range percentage
        price_range_percent = (price_range / opening_price) * 100

        # saves the daily results
        daily_results.append({
            "session": session_name,
            "date": session_date,
            "opening_price": opening_price,
            "highest_price": highest_price,
            "lowest_price": lowest_price,
            "price_range": price_range,
            "price_range_percent": price_range_percent,
            "records": len(group)
        })

    # creates a daily results DataFrame
    daily_results_df = pd.DataFrame(daily_results)

    # stores session summaries
    summary_results = []

    # compares daily results by session
    for session_name, group in daily_results_df.groupby("session"):
        # saves the daily range statistics
        summary_results.append({
            "session": session_name,
            "average_daily_range_percent": group["price_range_percent"].mean(),
            "largest_daily_range_percent": group["price_range_percent"].max(),
            "smallest_daily_range_percent": group["price_range_percent"].min(),
            "number_of_days": len(group)
        })

    # creates a summary DataFrame
    summary_df = pd.DataFrame(summary_results)

    # sets session as the index
    summary_df = summary_df.set_index("session")

    # prints the daily session comparison
    print("\nInsight 3 - Price Changes Across Entire Sessions")
    print(summary_df.round(4))

    # prints the largest daily ranges
    print("\nLargest Daily Price Range for Each Session")

    largest_days = daily_results_df.loc[
        daily_results_df.groupby("session")["price_range_percent"].idxmax()
    ]

    print(
        largest_days[
            ["session", "date", "price_range_percent"]
        ].round(4)
    )

    return summary_df, daily_results_df

# compares the first hour with the rest
def analyse_opening_hour(session_data):
    # stores the results
    opening_results = []

    # loops through each session and date
    for (session_name, session_date), group in session_data.groupby(
        ["session", "session_date"]
    ):
        # sorts by timestamp
        group = group.sort_index().copy()

        # calculates the closing price change
        price_change = group["close"].pct_change().abs() * 100

        # checks the time between records
        time_difference = group.index.to_series().diff()

        # keeps one-minute price changes
        group["price_change_percent"] = price_change.where(
            time_difference == pd.Timedelta(minutes=1)
        )

        # calculates the high-low percentage
        group["price_range_percent"] = (
            (group["high"] - group["low"]) / group["open"]
        ) * 100

        # marks the first hour
        group["period"] = "Rest of session"

        group.loc[
            group["minutes_from_open"] < 60,
            "period"
        ] = "First hour"

        # calculates results for each period
        for period_name, period_group in group.groupby("period"):
            # saves the results
            opening_results.append({
                "session": session_name,
                "date": session_date,
                "period": period_name,
                "average_volume": period_group["volume"].mean(),
                "average_price_change_percent": period_group[
                    "price_change_percent"
                ].mean(),
                "average_price_range_percent": period_group[
                    "price_range_percent"
                ].mean(),
                "records": len(period_group)
            })

    # creates a results DataFrame
    opening_results_df = pd.DataFrame(opening_results)

    # compares opening-hour activity
    summary_df = opening_results_df.groupby(
        ["session", "period"]
    ).agg({
        "average_volume": "mean",
        "average_price_change_percent": "mean",
        "average_price_range_percent": "mean",
        "records": "sum"
    })

    # prints the opening-hour comparison
    print("\nInsight 4 - Opening Hour Compared With Rest of Session")
    print(summary_df.round(4))

    return summary_df, opening_results_df

# runs the analysis
if __name__ == "__main__":
    # loads the data
    df = load_data()

    # gets the project folder
    project_folder = Path(__file__).resolve().parent

    # creates the output folder if needed
    output_folder = project_folder / "data" / "processed"
    output_folder.mkdir(parents=True, exist_ok=True)

    # groups records by market session
    session_data = assign_sessions(df)

    # insight 1 - market session comparison
    # counts records in each session
    session_counts = session_data.groupby("session").size()

    # counts unique session timestamps
    unique_records = session_data.index.nunique()

    # counts overlapping timestamps
    overlapping_records = (
        session_data.index.duplicated(keep=False).sum()
    )

    # counts records outside session hours
    outside_records = len(df) - unique_records

    # calculates session statistics
    statistics = calculate_session_statistics(session_data)

    # prints the session comparison
    print("\nInsight 1 - Market Session Comparison")
    print(statistics.round(4))

    print("\nRecords in each market session:")
    print(session_counts)

    print("\nUnique timestamps assigned:", unique_records)
    print("Records in overlapping sessions:", overlapping_records)
    print("Records outside session hours:", outside_records)

    # insight 2 - RSI analysis
    # calculates RSI
    df = calculate_rsi(df)

    # checks the standard RSI levels
    df_70_30 = analyse_rsi_signals(df, 70, 30)

    # measures changes after standard signals
    results_70_30 = analyse_rsi_price_movement(df_70_30)

    # checks stricter RSI levels
    df_80_20 = analyse_rsi_signals(df, 80, 20)

    # measures changes after stricter signals
    results_80_20 = analyse_rsi_price_movement(df_80_20)

    # checks the extreme RSI levels
    df_90_10 = analyse_rsi_signals(df, 90, 10)

    # measures changes after extreme signals
    results_90_10 = analyse_rsi_price_movement(df_90_10)

    # prints the RSI results
    print("\nInsight 2 - RSI Analysis")
    print("RSI records calculated:", df["RSI"].count())
    print("Average RSI:", round(df["RSI"].mean(), 2))

    # insight 3 - daily session price ranges
    # calculates daily session ranges
    daily_summary, daily_ranges = analyse_daily_session_ranges(
        session_data
    )

    # insight 4 - opening hour comparison
    # compares opening-hour activity
    opening_summary, opening_results = analyse_opening_hour(
        session_data
    )

    # saves session comparison results
    statistics.to_csv(
        output_folder / "session_comparison.csv"
    )

    # saves the RSI 70/30 results
    results_70_30.to_csv(
        output_folder / "rsi_price_movement_70_30.csv",
        index=False
    )

    # saves the RSI 80/20 results
    results_80_20.to_csv(
        output_folder / "rsi_price_movement_80_20.csv",
        index=False
    )

    # saves the RSI 90/10 results
    results_90_10.to_csv(
        output_folder / "rsi_price_movement_90_10.csv",
        index=False
    )

    # saves the daily session summary
    daily_summary.to_csv(
        output_folder / "daily_session_summary.csv"
    )

    # saves daily session results
    daily_ranges.to_csv(
        output_folder / "daily_session_ranges.csv",
        index=False
    )

    # saves opening hour results
    opening_summary.to_csv(
        output_folder / "opening_hour_comparison.csv"
    )

    # saves daily opening hour results
    opening_results.to_csv(
        output_folder / "opening_hour_daily_results.csv",
        index=False
    )

    # confirms the analysis files were saved
    print("\nAnalysis files saved successfully.")
    print("Session comparison: session_comparison.csv")
    print("RSI 70/30: rsi_price_movement_70_30.csv")
    print("RSI 80/20: rsi_price_movement_80_20.csv")
    print("RSI 90/10: rsi_price_movement_90_10.csv")
    print("Daily session summary: daily_session_summary.csv")
    print("Daily session ranges: daily_session_ranges.csv")
    print("Opening hour comparison: opening_hour_comparison.csv")
    print("Opening hour daily results: opening_hour_daily_results.csv")