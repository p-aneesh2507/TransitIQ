
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime

from backend.app.database import get_db
from backend.app import db_models

from backend.app.services.prediction_service import predict_next_hour
from backend.app.services.fleet_optimizer import optimize_fleet

from backend.app.network_generator import (
    STOPS,
    ROUTES,
    DEPOT_ID,
    TOTAL_BUSES,
    BUS_CAPACITY,
    build_transport_network,
)

# --------------------------------------------------
# CREATE FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="TransitIQ API",
    description="Public Transport Demand Forecasting and Dynamic Fleet Allocation Optimizer",
    version="1.0.0"
)

# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://YOUR-VERCEL-DOMAIN.vercel.app",
],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# ROOT ENDPOINT
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Welcome to TransitIQ API",
        "status": "running",
        "version": "1.0.0"
    }

# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TransitIQ Backend"
    }

# --------------------------------------------------
# DATABASE STATISTICS ENDPOINT
# --------------------------------------------------

@app.get("/api/database/stats")
def get_database_stats(db: Session = Depends(get_db)):

    return {
        "database": "SQLite",
        "status": "connected",
        "statistics": {
            "routes": db.query(func.count(db_models.Route.route_id)).scalar(),
            "stops": db.query(func.count(db_models.Stop.stop_id)).scalar(),
            "route_stops": db.query(
                func.count()
            ).select_from(db_models.route_stops).scalar(),
            "ticket_records": db.query(
                func.count(db_models.TicketRecord.ticket_id)
            ).scalar(),
            "demand_history": db.query(
                func.count(db_models.DemandHistory.id)
            ).scalar(),
            "forecasts": db.query(
                func.count(db_models.Forecast.id)
            ).scalar(),
            "fleet_allocations": db.query(
                func.count(db_models.FleetAllocation.id)
            ).scalar()
        }
    }

# --------------------------------------------------
# HISTORICAL ANALYTICS ENDPOINT
# --------------------------------------------------

@app.get("/api/analytics/historical")
def get_historical_analytics(db: Session = Depends(get_db)):

    results = (
        db.query(
            db_models.Route.route_id,
            db_models.Route.route_name,
            func.sum(
                db_models.TicketRecord.passenger_count
            ).label("total_passengers"),
            func.count(
                func.distinct(db_models.TicketRecord.date)
            ).label("days_covered")
        )
        .join(
            db_models.TicketRecord,
            db_models.Route.route_id == db_models.TicketRecord.route_id
        )
        .group_by(
            db_models.Route.route_id,
            db_models.Route.route_name
        )
        .order_by(db_models.Route.route_id)
        .all()
    )

    route_statistics = []

    for row in results:

        total_passengers = int(row.total_passengers or 0)
        days_covered = int(row.days_covered or 0)

        average_daily_passengers = (
            round(total_passengers / days_covered)
            if days_covered > 0
            else 0
        )

        route_statistics.append({
            "route_id": row.route_id,
            "route_name": row.route_name,
            "total_passengers": total_passengers,
            "days_covered": days_covered,
            "average_daily_passengers": average_daily_passengers
        })

    return {
        "total_historical_passengers": sum(
            route["total_passengers"]
            for route in route_statistics
        ),
        "total_routes": len(route_statistics),
        "route_statistics": route_statistics
    }

# --------------------------------------------------
# HISTORICAL DAILY DEMAND TREND
# --------------------------------------------------

@app.get("/api/analytics/demand-trend")
def get_demand_trend(db: Session = Depends(get_db)):

    results = (
        db.query(
            db_models.DemandHistory.date,
            func.sum(
                db_models.DemandHistory.passenger_demand
            ).label("total_demand")
        )
        .group_by(db_models.DemandHistory.date)
        .order_by(db_models.DemandHistory.date)
        .all()
    )

    daily_demand = [
        {
            "date": row.date.isoformat(),
            "total_demand": int(row.total_demand or 0)
        }
        for row in results
    ]

    values = [
        item["total_demand"]
        for item in daily_demand
    ]

    return {
        "total_days": len(daily_demand),
        "average_daily_demand": (
            round(sum(values) / len(values))
            if values else 0
        ),
        "peak_daily_demand": max(values, default=0),
        "lowest_daily_demand": min(values, default=0),
        "daily_demand": daily_demand
    }


# --------------------------------------------------
# DEMAND FORECAST ENDPOINT
# --------------------------------------------------

@app.get("/api/forecast")
def get_demand_forecast(db: Session = Depends(get_db)):

    # Generate predictions
    forecast = predict_next_hour()

    forecast_date = datetime.strptime(
        forecast["forecast_date"],
        "%Y-%m-%d"
    ).date()

    forecast_hour = forecast["forecast_hour"]

    # Save or update each route's forecast
    for item in forecast["predictions"]:

        existing_forecast = db.query(
            db_models.Forecast
        ).filter(
            db_models.Forecast.forecast_date == forecast_date,
            db_models.Forecast.forecast_hour == forecast_hour,
            db_models.Forecast.route_id == item["route_id"]
        ).first()

        if existing_forecast:

            existing_forecast.predicted_demand = (
                item["predicted_demand"]
            )

            existing_forecast.model_name = "LightGBM"

        else:

            new_forecast = db_models.Forecast(
                forecast_date=forecast_date,
                forecast_hour=forecast_hour,
                route_id=item["route_id"],
                predicted_demand=item["predicted_demand"],
                model_name="LightGBM"
            )

            db.add(new_forecast)

    # Commit all route forecasts together
    db.commit()

    return {
        **forecast,
        "database_saved": True
    }


# --------------------------------------------------
# FLEET OPTIMIZATION ENDPOINT
# --------------------------------------------------


@app.get("/api/fleet/optimize")
def get_fleet_optimization(db: Session = Depends(get_db)):

    # Generate and save the latest demand forecasts
    prediction_data = predict_next_hour()

    forecast_date = datetime.strptime(
        prediction_data["forecast_date"],
        "%Y-%m-%d"
    ).date()

    forecast_hour = prediction_data["forecast_hour"]

    # Retrieve or create forecast records
    forecast_records = {}

    for item in prediction_data["predictions"]:

        forecast_record = db.query(
            db_models.Forecast
        ).filter(
            db_models.Forecast.forecast_date == forecast_date,
            db_models.Forecast.forecast_hour == forecast_hour,
            db_models.Forecast.route_id == item["route_id"]
        ).first()

        if forecast_record:

            forecast_record.predicted_demand = (
                item["predicted_demand"]
            )

        else:

            forecast_record = db_models.Forecast(
                forecast_date=forecast_date,
                forecast_hour=forecast_hour,
                route_id=item["route_id"],
                predicted_demand=item["predicted_demand"],
                model_name="LightGBM"
            )

            db.add(forecast_record)

        forecast_records[item["route_id"]] = forecast_record

    db.flush()

    # Run the existing fleet optimization algorithm
    optimization = optimize_fleet(prediction_data)

    # Save route-wise fleet allocations
    for item in optimization["route_allocations"]:

        forecast_record = forecast_records[item["route_id"]]

        allocation = db.query(
            db_models.FleetAllocation
        ).filter(
            db_models.FleetAllocation.forecast_id == forecast_record.id
        ).first()

        if allocation:

            allocation.buses_allocated = item["buses_allocated"]
            allocation.passenger_demand = item["predicted_demand"]
            allocation.allocated_capacity = item["capacity"]
            allocation.passengers_served = item["passengers_served"]
            allocation.unmet_demand = item["unmet_demand"]

        else:

            allocation = db_models.FleetAllocation(
                forecast_id=forecast_record.id,
                buses_allocated=item["buses_allocated"],
                passenger_demand=item["predicted_demand"],
                allocated_capacity=item["capacity"],
                passengers_served=item["passengers_served"],
                unmet_demand=item["unmet_demand"],
                coverage_percentage=(
                    item["passengers_served"] /
                    item["predicted_demand"] * 100
                    if item["predicted_demand"] > 0
                    else 100
                )
            )

            db.add(allocation)

    db.commit()

    return {
        **optimization,
        "database_saved": True
    }


# --------------------------------------------------
# TRANSPORT NETWORK ENDPOINT
# --------------------------------------------------

@app.get("/api/network")
def get_transport_network():

    graph = build_transport_network()

    return {
        "depot": {
            "depot_id": DEPOT_ID,
            "name": "Main Bus Depot"
        },
        "configuration": {
            "total_buses": TOTAL_BUSES,
            "bus_capacity": BUS_CAPACITY,
            "total_stops": len(STOPS),
            "total_routes": len(ROUTES)
        },
        "stops": STOPS,
        "routes": [
            {
                "route_id": route_id,
                "route_name": route_data["route_name"],
                "stops": route_data["stops"],
                "travel_times": route_data["travel_times"]
            }
            for route_id, route_data in ROUTES.items()
        ],
        "graph": {
            "total_nodes": graph.number_of_nodes(),
            "total_edges": graph.number_of_edges()
        }
    }
