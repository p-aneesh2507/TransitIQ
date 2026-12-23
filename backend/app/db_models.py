from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    Table,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from backend.app.database import Base


# =========================================
# ROUTE - STOP ASSOCIATION TABLE
# =========================================

route_stops = Table(
    "route_stops",
    Base.metadata,

    Column(
        "route_id",
        String,
        ForeignKey("routes.route_id"),
        primary_key=True
    ),

    Column(
        "stop_id",
        String,
        ForeignKey("stops.stop_id"),
        primary_key=True
    ),

    Column("stop_order", Integer, nullable=False),

    Column("travel_time_to_next", Integer, nullable=True),

    UniqueConstraint(
        "route_id",
        "stop_order",
        name="uq_route_stop_order"
    )
)


# =========================================
# 1. ROUTES TABLE
# =========================================

class Route(Base):
    __tablename__ = "routes"

    route_id = Column(String, primary_key=True, index=True)
    route_name = Column(String, nullable=False)

    stops = relationship(
        "Stop",
        secondary=route_stops,
        back_populates="routes",
        order_by=route_stops.c.stop_order
    )

    ticket_records = relationship(
        "TicketRecord",
        back_populates="route"
    )

    demand_history = relationship(
        "DemandHistory",
        back_populates="route"
    )

    forecasts = relationship(
        "Forecast",
        back_populates="route"
    )


# =========================================
# 2. STOPS TABLE
# =========================================

class Stop(Base):
    __tablename__ = "stops"

    stop_id = Column(String, primary_key=True, index=True)
    stop_name = Column(String, nullable=False)

    x = Column(Float, nullable=False)
    y = Column(Float, nullable=False)

    routes = relationship(
        "Route",
        secondary=route_stops,
        back_populates="stops"
    )


# =========================================
# 3. HISTORICAL TICKET RECORDS TABLE
# =========================================

class TicketRecord(Base):
    __tablename__ = "ticket_records"

    ticket_id = Column(String, primary_key=True)

    date = Column(Date, nullable=False)
    route_id = Column(
        String,
        ForeignKey("routes.route_id"),
        nullable=False
    )

    trip_id = Column(String, nullable=False)
    bus_id = Column(String, nullable=False)

    departure_time = Column(DateTime, nullable=False)
    hour = Column(Integer, nullable=False)

    boarding_stop = Column(
        String,
        ForeignKey("stops.stop_id"),
        nullable=False
    )

    alighting_stop = Column(
        String,
        ForeignKey("stops.stop_id"),
        nullable=False
    )

    passenger_count = Column(Integer, nullable=False)

    day_of_week = Column(Integer, nullable=False)
    is_weekend = Column(Boolean, nullable=False)
    is_holiday = Column(Boolean, nullable=False)
    is_festival = Column(Boolean, nullable=False)
    is_rainy = Column(Boolean, nullable=False)

    route = relationship(
        "Route",
        back_populates="ticket_records"
    )

    __table_args__ = (
        Index("idx_ticket_date_route", "date", "route_id"),
        Index("idx_ticket_trip", "trip_id"),
    )


# =========================================
# 4. HOURLY DEMAND HISTORY TABLE
# =========================================

class DemandHistory(Base):
    __tablename__ = "demand_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    date = Column(Date, nullable=False)

    route_id = Column(
        String,
        ForeignKey("routes.route_id"),
        nullable=False
    )

    hour = Column(Integer, nullable=False)

    passenger_demand = Column(Integer, nullable=False)

    is_weekend = Column(Boolean, nullable=False)
    is_holiday = Column(Boolean, nullable=False)
    is_festival = Column(Boolean, nullable=False)
    is_rainy = Column(Boolean, nullable=False)

    day_of_week = Column(Integer, nullable=False)

    lag_1 = Column(Float, nullable=True)
    lag_24 = Column(Float, nullable=True)
    lag_168 = Column(Float, nullable=True)

    rolling_mean_3 = Column(Float, nullable=True)
    rolling_mean_7 = Column(Float, nullable=True)

    route = relationship(
        "Route",
        back_populates="demand_history"
    )

    __table_args__ = (
        UniqueConstraint(
            "date",
            "route_id",
            "hour",
            name="uq_demand_date_route_hour"
        ),
        Index("idx_demand_date_route", "date", "route_id"),
    )


# =========================================
# 5. FORECASTS TABLE
# =========================================

class Forecast(Base):
    __tablename__ = "forecasts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    forecast_date = Column(Date, nullable=False)
    forecast_hour = Column(Integer, nullable=False)

    route_id = Column(
        String,
        ForeignKey("routes.route_id"),
        nullable=False
    )

    predicted_demand = Column(Integer, nullable=False)

    model_name = Column(
        String,
        nullable=False,
        default="LightGBM"
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    route = relationship(
        "Route",
        back_populates="forecasts"
    )

    fleet_allocation = relationship(
        "FleetAllocation",
        back_populates="forecast",
        uselist=False,
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_forecast_date_hour", "forecast_date", "forecast_hour"),
    )


# =========================================
# 6. FLEET ALLOCATIONS TABLE
# =========================================

class FleetAllocation(Base):
    __tablename__ = "fleet_allocations"

    id = Column(Integer, primary_key=True, autoincrement=True)

    forecast_id = Column(
        Integer,
        ForeignKey("forecasts.id"),
        nullable=False,
        unique=True
    )

    buses_allocated = Column(Integer, nullable=False)

    passenger_demand = Column(Integer, nullable=False)

    allocated_capacity = Column(Integer, nullable=False)

    passengers_served = Column(Integer, nullable=False)

    unmet_demand = Column(Integer, nullable=False)

    coverage_percentage = Column(Float, nullable=False)

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    forecast = relationship(
        "Forecast",
        back_populates="fleet_allocation"
    )
