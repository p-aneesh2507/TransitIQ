
import math

from backend.app.services.prediction_service import predict_next_hour
from backend.app.network_generator import BUS_CAPACITY, TOTAL_BUSES

def optimize_fleet(prediction_data=None):

    # Get demand predictions
    if prediction_data is None:
        prediction_data = predict_next_hour()

    predictions = prediction_data["predictions"]

    # Start with zero buses assigned to each route
    allocations = {
        item["route_id"]: 0
        for item in predictions
    }

    demands = {
        item["route_id"]: item["predicted_demand"]
        for item in predictions
    }

    remaining_buses = TOTAL_BUSES

    # Allocate buses until all demand is covered
    # or the available fleet is exhausted.
    while remaining_buses > 0:

        best_route = None
        highest_priority = -1

        for route, demand in demands.items():

            assigned_buses = allocations[route]

            assigned_capacity = (
                assigned_buses * BUS_CAPACITY
            )

            # Skip routes whose demand is already covered
            if assigned_capacity >= demand:
                continue

            # Prioritize routes with the greatest
            # demand relative to their current allocation.
            priority = demand / (assigned_buses + 1)

            if priority > highest_priority:
                highest_priority = priority
                best_route = route

        # All route demand is already covered
        if best_route is None:
            break

        allocations[best_route] += 1
        remaining_buses -= 1

    # Calculate route-wise service capacity
    route_results = []

    total_demand = 0
    total_capacity = 0
    total_served = 0
    total_unmet = 0
    buses_allocated = 0

    for route, demand in demands.items():

        buses = allocations[route]

        capacity = buses * BUS_CAPACITY

        passengers_served = min(demand, capacity)

        unmet_demand = max(
            0,
            demand - capacity
        )

        total_demand += demand
        total_capacity += capacity
        total_served += passengers_served
        total_unmet += unmet_demand
        buses_allocated += buses

        route_results.append({
            "route_id": route,
            "predicted_demand": demand,
            "buses_allocated": buses,
            "capacity": capacity,
            "passengers_served": passengers_served,
            "unmet_demand": unmet_demand
        })

    reserve_buses = TOTAL_BUSES - buses_allocated

    coverage_percentage = (
        (total_served / total_demand) * 100
        if total_demand > 0
        else 100
    )

    return {
        "forecast_date": prediction_data["forecast_date"],
        "forecast_hour": prediction_data["forecast_hour"],
        "total_predicted_demand": total_demand,
        "total_buses": TOTAL_BUSES,
        "buses_allocated": buses_allocated,
        "reserve_buses": reserve_buses,
        "bus_capacity": BUS_CAPACITY,
        "total_capacity": total_capacity,
        "passengers_served": total_served,
        "unmet_demand": total_unmet,
        "coverage_percentage": round(
            coverage_percentage, 2
        ),
        "route_allocations": route_results
    }

if __name__ == "__main__":

    result = optimize_fleet()

    print("\nTRANSITIQ - FLEET ALLOCATION OPTIMIZER")

    print(
        f"\nForecast date: {result['forecast_date']}"
    )

    print(
        f"Forecast hour: {result['forecast_hour']}:00"
    )

    print("\nFLEET SUMMARY")

    print("Total buses:", result["total_buses"])
    print("Allocated buses:", result["buses_allocated"])
    print("Reserve buses:", result["reserve_buses"])

    print("\nROUTE-WISE ALLOCATION")

    for route in result["route_allocations"]:

        print(
            f"\n{route['route_id']}"
            f"\n  Predicted demand: {route['predicted_demand']}"
            f"\n  Buses allocated: {route['buses_allocated']}"
            f"\n  Available capacity: {route['capacity']}"
            f"\n  Passengers served: {route['passengers_served']}"
            f"\n  Unmet demand: {route['unmet_demand']}"
        )

    print("\nOVERALL PERFORMANCE")

    print("Total demand:", result["total_predicted_demand"])
    print("Total capacity:", result["total_capacity"])
    print("Passengers served:", result["passengers_served"])
    print("Unmet demand:", result["unmet_demand"])
    print("Coverage:", f"{result['coverage_percentage']}%")