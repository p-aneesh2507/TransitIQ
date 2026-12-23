
import random
from collections import Counter
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd

from backend.app.network_generator import ROUTES


# -----------------------------------------
# 1. CONFIGURATION
# -----------------------------------------

NUM_DAYS = 90
START_DATE = date(2026, 9, 1)

BUS_CAPACITY = 55
BUSES_PER_ROUTE = 4

OUTPUT_DIR = Path("data/raw")
OUTPUT_FILE = OUTPUT_DIR / "historical_tickets.csv"

RANDOM_SEED = 42
random.seed(RANDOM_SEED)


# -----------------------------------------
# 2. HOURLY DEMAND PATTERN
# -----------------------------------------

HOURLY_DEMAND = {
    6: 0.5,
    7: 1.2,
    8: 1.8,
    9: 1.3,
    10: 0.8,
    11: 0.7,
    12: 0.9,
    13: 0.8,
    14: 0.7,
    15: 0.9,
    16: 1.2,
    17: 1.8,
    18: 2.0,
    19: 1.5,
    20: 1.0,
    21: 0.6,
}

# Base DAILY passenger demand per route.
ROUTE_BASE_DEMAND = {
    "R1": 1800,
    "R2": 1300,
    "R3": 1600,
    "R4": 1100,
    "R5": 1400,
}


# -----------------------------------------
# 3. SPECIAL DAYS
# -----------------------------------------

HOLIDAYS = {
    date(2026, 10, 2),
    date(2026, 11, 8),
}

FESTIVALS = {
    date(2026, 10, 20),
    date(2026, 10, 21),
}


# -----------------------------------------
# 4. DATE FEATURES
# -----------------------------------------

def get_day_features(journey_date):

    is_weekend = journey_date.weekday() >= 5
    is_holiday = journey_date in HOLIDAYS
    is_festival = journey_date in FESTIVALS

    return is_weekend, is_holiday, is_festival


# -----------------------------------------
# 5. CALCULATE HOURLY DEMAND
# -----------------------------------------

def calculate_demand(
    route_id,
    hour,
    is_weekend,
    is_holiday,
    is_festival,
    is_rainy,
):

    # Get the daily demand for this route.
    daily_demand = ROUTE_BASE_DEMAND[route_id]

    # Apply day-specific demand patterns.
    if is_weekend:
        daily_demand *= 0.85

    if is_holiday:
        daily_demand *= 0.70

    if is_festival:
        daily_demand *= 1.60

    if is_rainy:
        daily_demand *= 1.10

    # Calculate the total weight of all operating hours.
    total_hourly_weight = sum(HOURLY_DEMAND.values())

    # Distribute daily demand across the selected hour.
    hourly_share = HOURLY_DEMAND[hour] / total_hourly_weight

    hourly_demand = daily_demand * hourly_share

    # Add realistic random variation.
    hourly_demand = random.gauss(
        hourly_demand,
        max(hourly_demand * 0.12, 1),
    )

    return max(0, int(round(hourly_demand)))


# -----------------------------------------
# 6. GENERATE BUS TRIPS AND JOURNEYS
# -----------------------------------------

def generate_journeys(
    route_id,
    route_data,
    journey_date,
    hour,
    passenger_demand,
    hour_index,
):

    stops = route_data["stops"]

    journeys = []

    # Create four simulated buses for each route.
    route_bus_ids = [
        f"BUS_{route_id}_{number:02d}"
        for number in range(1, BUSES_PER_ROUTE + 1)
    ]

    # Split demand so that no bus carries over capacity.
    remaining_passengers = passenger_demand
    trip_number = 1

    while remaining_passengers > 0:

        trip_passengers = min(
            remaining_passengers,
            BUS_CAPACITY,
        )

        # Assign a bus to this trip.
        bus_index = (
            hour_index + trip_number - 1
        ) % BUSES_PER_ROUTE

        bus_id = route_bus_ids[bus_index]

        # Give every trip a unique ID.
        trip_id = (
            f"{route_id}_"
            f"{journey_date.strftime('%Y%m%d')}_"
            f"{hour:02d}_"
            f"{trip_number:02d}"
        )

        # Simulate a departure within the selected hour.
        departure_minute = random.randint(0, 59)

        departure_datetime = datetime.combine(
            journey_date,
            time(hour=hour, minute=departure_minute),
        )

        # Group passengers by their origin-destination pair.
        journey_groups = Counter()

        for _ in range(trip_passengers):

            boarding_index = random.randint(
                0,
                len(stops) - 2,
            )

            alighting_index = random.randint(
                boarding_index + 1,
                len(stops) - 1,
            )

            boarding_stop = stops[boarding_index]
            alighting_stop = stops[alighting_index]

            journey_groups[
                (boarding_stop, alighting_stop)
            ] += 1

        # Save aggregated passenger journey records.
        batch_number = 1

        for (boarding_stop, alighting_stop), count in journey_groups.items():

            journeys.append({
                "ticket_id": f"{trip_id}_{batch_number:03d}",
                "date": journey_date,
                "route_id": route_id,
                "trip_id": trip_id,
                "bus_id": bus_id,
                "departure_time": departure_datetime,
                "hour": hour,
                "boarding_stop": boarding_stop,
                "alighting_stop": alighting_stop,
                "passenger_count": count,
            })

            batch_number += 1

        remaining_passengers -= trip_passengers
        trip_number += 1

    return journeys


# -----------------------------------------
# 7. GENERATE COMPLETE DATASET
# -----------------------------------------

def generate_dataset():

    all_records = []

    for day_number in range(NUM_DAYS):

        journey_date = START_DATE + timedelta(
            days=day_number
        )

        (
            is_weekend,
            is_holiday,
            is_festival,
        ) = get_day_features(journey_date)

        # Simulated weather condition for the day.
        is_rainy = random.random() < 0.20

        for route_id, route_data in ROUTES.items():

            for hour_index, hour in enumerate(HOURLY_DEMAND):

                passenger_demand = calculate_demand(
                    route_id,
                    hour,
                    is_weekend,
                    is_holiday,
                    is_festival,
                    is_rainy,
                )

                journeys = generate_journeys(
                    route_id,
                    route_data,
                    journey_date,
                    hour,
                    passenger_demand,
                    hour_index,
                )

                # Add date and weather features.
                for journey in journeys:

                    journey["day_of_week"] = journey_date.weekday()
                    journey["is_weekend"] = is_weekend
                    journey["is_holiday"] = is_holiday
                    journey["is_festival"] = is_festival
                    journey["is_rainy"] = is_rainy

                all_records.extend(journeys)

    return pd.DataFrame(all_records)


# -----------------------------------------
# 8. VALIDATE DATASET
# -----------------------------------------

def validate_dataset(df):

    if df.empty:
        raise ValueError("Generated dataset is empty.")

    if df["ticket_id"].duplicated().any():
        raise ValueError("Duplicate ticket IDs found.")

    if df["trip_id"].isna().any():
        raise ValueError("Missing trip IDs found.")

    # Calculate total passengers carried by each trip.
    trip_loads = df.groupby("trip_id")["passenger_count"].sum()

    if (trip_loads > BUS_CAPACITY).any():
        raise ValueError("A trip exceeds bus capacity.")

    if (df["passenger_count"] <= 0).any():
        raise ValueError("Invalid passenger count found.")

    return trip_loads


# -----------------------------------------
# 9. SAVE DATASET
# -----------------------------------------

def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    print("Generating TransitIQ historical data...")

    df = generate_dataset()

    trip_loads = validate_dataset(df)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print("\nDataset generated successfully!")

    print("Total records:", len(df))
    print("Total routes:", df["route_id"].nunique())
    print("Total unique trips:", df["trip_id"].nunique())
    print("Total unique buses:", df["bus_id"].nunique())

    print(
        "Total passengers:",
        int(df["passenger_count"].sum()),
    )

    print(
        "Maximum trip load:",
        int(trip_loads.max()),
    )

    print(
        "Date range:",
        df["date"].min(),
        "to",
        df["date"].max(),
    )

    print("\nRecords per route:")
    print(df["route_id"].value_counts().sort_index())

    print("\nDataset preview:")
    print(df.head(10).to_string(index=False))

    print("\nDataset validation: PASSED")
    print("Saved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
