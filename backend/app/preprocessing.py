
from pathlib import Path

import pandas as pd

from backend.app.network_generator import ROUTES


# -----------------------------------------
# 1. CONFIGURATION
# -----------------------------------------

RAW_FILE = Path("data/raw/historical_tickets.csv")

PROCESSED_DIR = Path("data/processed")
OUTPUT_FILE = PROCESSED_DIR / "route_hour_demand.csv"

OPERATING_HOURS = list(range(6, 22))


# -----------------------------------------
# 2. LOAD RAW DATA
# -----------------------------------------

def load_raw_data():

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Raw dataset not found: {RAW_FILE}"
        )

    df = pd.read_csv(RAW_FILE)

    df["date"] = pd.to_datetime(df["date"])

    print("Raw dataset loaded.")
    print("Records:", len(df))

    return df


# -----------------------------------------
# 3. AGGREGATE PASSENGER DEMAND
# -----------------------------------------

def aggregate_demand(df):

    grouped = (
        df.groupby(
            ["date", "route_id", "hour"],
            as_index=False,
        )
        .agg(
            passenger_demand=("passenger_count", "sum"),
            is_weekend=("is_weekend", "max"),
            is_holiday=("is_holiday", "max"),
            is_festival=("is_festival", "max"),
            is_rainy=("is_rainy", "max"),
        )
    )

    print("\nDemand aggregation completed.")
    print("Aggregated records:", len(grouped))

    return grouped


# -----------------------------------------
# 4. CREATE COMPLETE DATE-ROUTE-HOUR GRID
# -----------------------------------------

def create_complete_grid(df):

    dates = pd.date_range(
        df["date"].min(),
        df["date"].max(),
        freq="D",
    )

    routes = list(ROUTES.keys())

    grid = pd.MultiIndex.from_product(
        [dates, routes, OPERATING_HOURS],
        names=["date", "route_id", "hour"],
    ).to_frame(index=False)

    df = grid.merge(
        df,
        on=["date", "route_id", "hour"],
        how="left",
    )

    # Missing route-hour combinations mean zero
    # recorded passengers in that period.
    df["passenger_demand"] = (
        df["passenger_demand"].fillna(0)
    )

    # Fill missing calendar and weather flags.
    flag_columns = [
        "is_weekend",
        "is_holiday",
        "is_festival",
        "is_rainy",
    ]

    for column in flag_columns:
        df[column] = df[column].fillna(0).astype(int)

    df["day_of_week"] = df["date"].dt.dayofweek

    df = df.sort_values(
        ["route_id", "date", "hour"]
    ).reset_index(drop=True)

    print("\nComplete grid created.")
    print("Total rows:", len(df))

    return df


# -----------------------------------------
# 5. CREATE HISTORICAL FEATURES
# -----------------------------------------

def create_historical_features(df):

    df = df.copy()

    # Previous operating-hour demand.
    df["lag_1"] = (
        df.groupby("route_id")["passenger_demand"]
        .shift(1)
    )

    # Same operating hour on the previous day.
    # There are 16 operating-hour rows per day.
    df["lag_24"] = (
        df.groupby("route_id")["passenger_demand"]
        .shift(16)
    )

    # Same operating hour one week earlier.
    df["lag_168"] = (
        df.groupby("route_id")["passenger_demand"]
        .shift(112)
    )

    # Rolling average of the previous 3 operating periods.
    df["rolling_mean_3"] = (
        df.groupby("route_id")["passenger_demand"]
        .transform(
            lambda series: (
                series.shift(1)
                .rolling(window=3)
                .mean()
            )
        )
    )

    # Rolling average of the previous 7 operating periods.
    df["rolling_mean_7"] = (
        df.groupby("route_id")["passenger_demand"]
        .transform(
            lambda series: (
                series.shift(1)
                .rolling(window=7)
                .mean()
            )
        )
    )

    print("\nHistorical features created.")

    return df


# -----------------------------------------
# 6. SAVE PROCESSED DATA
# -----------------------------------------

def save_processed_data(df):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print("\nProcessed dataset saved.")
    print("Location:", OUTPUT_FILE)


# -----------------------------------------
# 7. MAIN PIPELINE
# -----------------------------------------

def main():

    print("Starting TransitIQ preprocessing...")

    df = load_raw_data()

    df = aggregate_demand(df)

    df = create_complete_grid(df)

    df = create_historical_features(df)

    save_processed_data(df)

    print("\nFinal dataset shape:", df.shape)

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nProcessed dataset preview:")
    print(df.head(10).to_string(index=False))

    print("\nPreprocessing completed successfully!")


if __name__ == "__main__":
    main()
