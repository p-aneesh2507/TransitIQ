
from pathlib import Path
from datetime import timedelta

import joblib
import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MODEL_PATH = PROJECT_ROOT / "models" / "lightgbm_demand_model.joblib"

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "route_hour_demand.csv"
)


# --------------------------------------------------
# LOAD MODEL AND HISTORICAL DATA
# --------------------------------------------------

artifact = joblib.load(MODEL_PATH)

model = artifact["model"]

FEATURES = artifact["features"]

historical_data = pd.read_csv(DATA_PATH)

historical_data["date"] = pd.to_datetime(
    historical_data["date"]
)

historical_data = historical_data.sort_values(
    ["route_id", "date", "hour"]
).reset_index(drop=True)


# --------------------------------------------------
# FORECAST CONFIGURATION
# --------------------------------------------------

ROUTES = sorted(historical_data["route_id"].unique())

OPERATING_HOURS = list(range(6, 22))


# --------------------------------------------------
# FEATURE GENERATION
# --------------------------------------------------

def prepare_forecast_features():

    forecast_date = (
        historical_data["date"].max()
        + timedelta(days=1)
    )

    forecast_hour = 6

    day_of_week = forecast_date.day_of_week

    is_weekend = int(day_of_week >= 5)

    # Calendar flags are unknown for future dates.
    # These defaults can later be supplied by the API.
    is_holiday = 0
    is_festival = 0
    is_rainy = 0

    feature_rows = []

    for route in ROUTES:

        route_history = historical_data[
            historical_data["route_id"] == route
        ].sort_values(["date", "hour"])

        previous_values = route_history[
            "passenger_demand"
        ].tolist()

        # Previous operating period
        lag_1 = previous_values[-1]

        # Same hour on the previous day
        lag_24 = previous_values[-16]

        # Same hour on the previous week
        lag_168 = previous_values[-112]

        # Previous three operating periods
        rolling_mean_3 = sum(
            previous_values[-3:]
        ) / 3

        # Previous seven operating periods
        rolling_mean_7 = sum(
            previous_values[-7:]
        ) / 7

        feature_rows.append({
            "route_id": route,
            "hour": forecast_hour,
            "day_of_week": day_of_week,
            "is_weekend": is_weekend,
            "is_holiday": is_holiday,
            "is_festival": is_festival,
            "is_rainy": is_rainy,
            "lag_1": lag_1,
            "lag_24": lag_24,
            "lag_168": lag_168,
            "rolling_mean_3": rolling_mean_3,
            "rolling_mean_7": rolling_mean_7
        })

    forecast_features = pd.DataFrame(feature_rows)

    # Preserve the categorical route feature
    forecast_features["route_id"] = pd.Categorical(
        forecast_features["route_id"],
        categories=ROUTES
    )

    return forecast_date, forecast_hour, forecast_features


# --------------------------------------------------
# PREDICT DEMAND
# --------------------------------------------------

def predict_next_hour():

    forecast_date, forecast_hour, features = (
        prepare_forecast_features()
    )

    predictions = model.predict(
        features[FEATURES],
        num_iteration=artifact["best_iteration"]
    )

    results = []

    for route, prediction in zip(ROUTES, predictions):

        results.append({
            "route_id": route,
            "predicted_demand": max(
                0,
                round(float(prediction))
            )
        })

    return {
        "forecast_date": forecast_date.strftime("%Y-%m-%d"),
        "forecast_hour": forecast_hour,
        "total_predicted_demand": sum(
            item["predicted_demand"]
            for item in results
        ),
        "predictions": results
    }


# --------------------------------------------------
# TEST THE SERVICE
# --------------------------------------------------

if __name__ == "__main__":

    forecast = predict_next_hour()

    print("\nTRANSITIQ - NEXT HOUR DEMAND FORECAST")

    print(
        f"\nForecast date: {forecast['forecast_date']}"
    )

    print(
        f"Forecast hour: {forecast['forecast_hour']}:00"
    )

    print("\nRoute-wise predictions:")

    for item in forecast["predictions"]:

        print(
            f"{item['route_id']}: "
            f"{item['predicted_demand']} passengers"
        )

    print(
        "\nTotal predicted demand:",
        forecast["total_predicted_demand"]
    )
