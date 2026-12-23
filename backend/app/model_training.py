
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd


# =========================================
# 1. CONFIGURATION
# =========================================

DATA_FILE = Path("data/processed/route_hour_demand.csv")

MODEL_DIR = Path("models")
MODEL_FILE = MODEL_DIR / "lightgbm_demand_model.joblib"

TARGET = "passenger_demand"

CATEGORICAL_FEATURES = ["route_id"]

NUMERICAL_FEATURES = [
    "hour",
    "day_of_week",
    "is_weekend",
    "is_holiday",
    "is_festival",
    "is_rainy",
    "lag_1",
    "lag_24",
    "lag_168",
    "rolling_mean_3",
    "rolling_mean_7",
]

FEATURES = CATEGORICAL_FEATURES + NUMERICAL_FEATURES


# =========================================
# 2. LOAD DATA
# =========================================

def load_data():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Processed dataset not found: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    df["date"] = pd.to_datetime(df["date"])

    print("Processed dataset loaded.")
    print("Original shape:", df.shape)

    return df


# =========================================
# 3. PREPARE DATA
# =========================================

def prepare_data(df):

    df = df[["date"] + FEATURES + [TARGET]].copy()

    df = df.dropna(subset=FEATURES + [TARGET])

    df["route_id"] = df["route_id"].astype("category")

    df = df.sort_values(
        ["date", "hour", "route_id"]
    ).reset_index(drop=True)

    print("\nData preparation completed.")
    print("Usable records:", len(df))

    return df


# =========================================
# 4. CHRONOLOGICAL TRAIN-VALIDATION-TEST SPLIT
# =========================================

def split_data(df):

    unique_dates = sorted(df["date"].unique())

    total_dates = len(unique_dates)

    train_index = int(total_dates * 0.70)
    validation_index = int(total_dates * 0.85)

    train_end_date = unique_dates[train_index]
    validation_end_date = unique_dates[validation_index]

    train_df = df[
        df["date"] < train_end_date
    ].copy()

    validation_df = df[
        (df["date"] >= train_end_date) &
        (df["date"] < validation_end_date)
    ].copy()

    test_df = df[
        df["date"] >= validation_end_date
    ].copy()

    X_train = train_df[FEATURES]
    y_train = train_df[TARGET]

    X_validation = validation_df[FEATURES]
    y_validation = validation_df[TARGET]

    X_test = test_df[FEATURES]
    y_test = test_df[TARGET]

    print("\nChronological split completed.")

    print("\nTraining records:", len(X_train))
    print("Validation records:", len(X_validation))
    print("Testing records:", len(X_test))

    print(
        "\nTraining period:",
        train_df["date"].min().date(),
        "to",
        train_df["date"].max().date()
    )

    print(
        "Validation period:",
        validation_df["date"].min().date(),
        "to",
        validation_df["date"].max().date()
    )

    print(
        "Testing period:",
        test_df["date"].min().date(),
        "to",
        test_df["date"].max().date()
    )

    return (
        X_train,
        y_train,
        X_validation,
        y_validation,
        X_test,
        y_test,
        test_df
    )


# =========================================
# 5. BUILD LIGHTGBM DATASETS
# =========================================

def build_datasets(
    X_train,
    y_train,
    X_validation,
    y_validation
):

    train_dataset = lgb.Dataset(
        X_train,
        label=y_train,
        categorical_feature=CATEGORICAL_FEATURES,
        free_raw_data=False
    )

    validation_dataset = lgb.Dataset(
        X_validation,
        label=y_validation,
        categorical_feature=CATEGORICAL_FEATURES,
        reference=train_dataset,
        free_raw_data=False
    )

    return train_dataset, validation_dataset


# =========================================
# 6. TRAIN LIGHTGBM MODEL
# =========================================

def train_model(train_dataset, validation_dataset):

    parameters = {
        "objective": "regression",
        "metric": "mae",
        "learning_rate": 0.04,
        "num_leaves": 15,
        "max_depth": -1,
        "feature_fraction": 0.9,
        "verbosity": -1,
        "seed": 42,
        "num_threads": -1,
    }

    print("\nTraining LightGBM model...")

    model = lgb.train(
        params=parameters,
        train_set=train_dataset,
        num_boost_round=400,
        valid_sets=[validation_dataset],
        valid_names=["validation"],
        callbacks=[
            lgb.early_stopping(
                stopping_rounds=50,
                verbose=True
            ),
            lgb.log_evaluation(period=50)
        ]
    )

    print("\nModel training completed.")

    print(
        "Best iteration:",
        model.best_iteration
    )

    return model


# =========================================
# 7. CALCULATE EVALUATION METRICS
# =========================================

def calculate_metrics(actual, predicted):

    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    errors = actual - predicted

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(
        np.mean(errors ** 2)
    )

    total_variance = np.sum(
        (actual - np.mean(actual)) ** 2
    )

    residual_variance = np.sum(
        errors ** 2
    )

    r2 = (
        1 - residual_variance / total_variance
        if total_variance != 0
        else 0.0
    )

    return mae, rmse, r2


# =========================================
# 8. EVALUATE MODEL
# =========================================

def evaluate_model(model, X_test, y_test, test_df):

    predictions = model.predict(
        X_test,
        num_iteration=model.best_iteration
    )

    # Passenger demand cannot be negative.
    predictions = np.maximum(predictions, 0)

    mae, rmse, r2 = calculate_metrics(
        y_test,
        predictions
    )

    # Previous-day same-hour baseline.
    baseline_predictions = test_df["lag_24"].to_numpy()

    baseline_mae, baseline_rmse, baseline_r2 = calculate_metrics(
        y_test,
        baseline_predictions
    )

    print("\n=========================================")
    print("FINAL MODEL EVALUATION")
    print("=========================================")

    print(f"LightGBM MAE:  {mae:.2f}")
    print(f"LightGBM RMSE: {rmse:.2f}")
    print(f"LightGBM R2:   {r2:.4f}")

    print("\n=========================================")
    print("PREVIOUS-DAY BASELINE")
    print("=========================================")

    print(f"Baseline MAE:  {baseline_mae:.2f}")
    print(f"Baseline RMSE: {baseline_rmse:.2f}")
    print(f"Baseline R2:   {baseline_r2:.4f}")

    if mae < baseline_mae:
        print("\nLightGBM outperforms the baseline.")
    else:
        print("\nLightGBM does not outperform the baseline yet.")

    comparison = pd.DataFrame({
        "date": test_df["date"].dt.date.values,
        "route_id": test_df["route_id"].astype(str).values,
        "hour": test_df["hour"].values,
        "actual_demand": y_test.values,
        "predicted_demand": np.round(predictions, 2)
    })

    print("\nSAMPLE PREDICTIONS")
    print(comparison.head(20).to_string(index=False))

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "r2": float(r2),
        "baseline_mae": float(baseline_mae),
        "baseline_rmse": float(baseline_rmse),
        "baseline_r2": float(baseline_r2)
    }


# =========================================
# 9. SAVE TRAINED MODEL
# =========================================

def save_model(model, metrics):

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    model_artifact = {
        "model": model,
        "features": FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "numerical_features": NUMERICAL_FEATURES,
        "target": TARGET,
        "best_iteration": model.best_iteration,
        "metrics": metrics
    }

    joblib.dump(
        model_artifact,
        MODEL_FILE
    )

    print("\nModel saved successfully!")

    print("Location:", MODEL_FILE)


# =========================================
# 10. MAIN PIPELINE
# =========================================

def main():

    print("\n=========================================")
    print("TRANSITIQ - DEMAND FORECASTING MODEL")
    print("=========================================")

    # Load dataset.
    df = load_data()

    # Prepare dataset.
    df = prepare_data(df)

    # Chronological split.
    (
        X_train,
        y_train,
        X_validation,
        y_validation,
        X_test,
        y_test,
        test_df
    ) = split_data(df)

    # Build LightGBM datasets.
    train_dataset, validation_dataset = build_datasets(
        X_train,
        y_train,
        X_validation,
        y_validation
    )

    # Train model.
    model = train_model(
        train_dataset,
        validation_dataset
    )

    # Evaluate using untouched test data.
    metrics = evaluate_model(
        model,
        X_test,
        y_test,
        test_df
    )

    # Save model.
    save_model(
        model,
        metrics
    )

    print("\n=========================================")
    print("TRANSITIQ MODEL TRAINING COMPLETED")
    print("=========================================")

    print("\nFinal metrics:")
    print(metrics)


if __name__ == "__main__":
    main()
