import pandas as pd

from sqlalchemy import select, func

from backend.app.database import engine
from backend.app import db_models
from backend.app.db_models import (
    Route,
    Stop,
    TicketRecord,
    DemandHistory,
    route_stops,
)

from backend.app.network_generator import STOPS, ROUTES


RAW_DATA = "data/raw/historical_tickets.csv"
PROCESSED_DATA = "data/processed/route_hour_demand.csv"

BATCH_SIZE = 5000


def migrate_network(connection):
    print("Importing routes and stops...")

    connection.execute(
        Route.__table__.insert(),
        [
            {
                "route_id": route_id,
                "route_name": route_data["route_name"],
            }
            for route_id, route_data in ROUTES.items()
        ],
    )

    connection.execute(
        Stop.__table__.insert(),
        [
            {
                "stop_id": stop["stop_id"],
                "stop_name": stop["name"],
                "x": stop["x"],
                "y": stop["y"],
            }
            for stop in STOPS
        ],
    )

    relationships = []

    for route_id, route_data in ROUTES.items():
        for index, stop_id in enumerate(route_data["stops"]):
            travel_time = (
                route_data["travel_times"][index]
                if index < len(route_data["travel_times"])
                else None
            )

            relationships.append({
                "route_id": route_id,
                "stop_id": stop_id,
                "stop_order": index + 1,
                "travel_time_to_next": travel_time,
            })

    connection.execute(route_stops.insert(), relationships)

    print(f"Imported {len(ROUTES)} routes.")
    print(f"Imported {len(STOPS)} stops.")
    print(f"Imported {len(relationships)} route-stop relationships.")


def migrate_tickets(connection):
    print("\nImporting historical ticket records...")

    total = 0

    for chunk in pd.read_csv(RAW_DATA, chunksize=BATCH_SIZE):
        chunk["date"] = pd.to_datetime(chunk["date"]).dt.date

        chunk["departure_time"] = pd.to_datetime(
            chunk["departure_time"]
        )

        records = chunk.to_dict("records")

        for record in records:
            record["departure_time"] = (
                record["departure_time"].to_pydatetime()
            )

            for column in [
                "is_weekend",
                "is_holiday",
                "is_festival",
                "is_rainy",
            ]:
                record[column] = bool(record[column])

        connection.execute(
            TicketRecord.__table__.insert(),
            records,
        )

        total += len(records)
        print(f"Imported {total} ticket records...", end="\r")

    print(f"\nSuccessfully imported {total} ticket records.")


def migrate_demand(connection):
    print("\nImporting hourly demand records...")

    total = 0

    for chunk in pd.read_csv(PROCESSED_DATA, chunksize=BATCH_SIZE):
        chunk["date"] = pd.to_datetime(chunk["date"]).dt.date

        records = chunk.astype(object).where(
            pd.notna(chunk), None
        ).to_dict("records")

        for record in records:
            for column in [
                "is_weekend",
                "is_holiday",
                "is_festival",
                "is_rainy",
            ]:
                record[column] = bool(record[column])

        connection.execute(
            DemandHistory.__table__.insert(),
            records,
        )

        total += len(records)
        print(f"Imported {total} demand records...", end="\r")

    print(f"\nSuccessfully imported {total} demand records.")


def migrate_data():
    print("Starting TransitIQ data migration...")

    with engine.begin() as connection:

        # Prevent accidental duplicate imports.
        tables_to_check = [
            Route,
            Stop,
            TicketRecord,
            DemandHistory,
        ]

        for model in tables_to_check:
            count = connection.execute(
                select(func.count()).select_from(model.__table__)
            ).scalar_one()

            if count > 0:
                raise RuntimeError(
                    f"Table '{model.__tablename__}' already contains "
                    f"{count} records. Migration cancelled to prevent duplicates."
                )

        migrate_network(connection)
        migrate_tickets(connection)
        migrate_demand(connection)

    print("\n====================================")
    print("TRANSITIQ MIGRATION COMPLETED")
    print("====================================")


if __name__ == "__main__":
    migrate_data()
