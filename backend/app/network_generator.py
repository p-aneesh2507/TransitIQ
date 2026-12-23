
import networkx as nx

# -----------------------------------------
# 1. TRANSPORT NETWORK CONFIGURATION
# -----------------------------------------

BUS_CAPACITY = 55
TOTAL_BUSES = 20

DEPOT_ID = "DEPOT_01"

# -----------------------------------------
# 2. DEFINE TRANSPORT STOPS
# -----------------------------------------

STOPS = [
    {"stop_id": "S01", "name": "Central Station", "x": 0, "y": 0},
    {"stop_id": "S02", "name": "Market Circle", "x": 1, "y": 1},
    {"stop_id": "S03", "name": "City Hospital", "x": 2, "y": 0},
    {"stop_id": "S04", "name": "College Road", "x": 3, "y": 0},
    {"stop_id": "S05", "name": "Tech Park", "x": 4, "y": 1},
    {"stop_id": "S06", "name": "Industrial Area", "x": 5, "y": 0},
    {"stop_id": "S07", "name": "North Terminal", "x": 6, "y": 0},
    {"stop_id": "S08", "name": "City Mall", "x": 2, "y": 2},
    {"stop_id": "S09", "name": "University", "x": 3, "y": 2},
    {"stop_id": "S10", "name": "Sports Complex", "x": 4, "y": 2},
    {"stop_id": "S11", "name": "Airport Road", "x": 5, "y": 2},
    {"stop_id": "S12", "name": "East Terminal", "x": 6, "y": 2},
    {"stop_id": "S13", "name": "Railway Colony", "x": 4, "y": 3},
    {"stop_id": "S14", "name": "Bus Stand", "x": 5, "y": 3},
    {"stop_id": "S15", "name": "River Bridge", "x": 6, "y": 3},
    {"stop_id": "S16", "name": "South Terminal", "x": 7, "y": 3},
    {"stop_id": "S17", "name": "Old Town", "x": 3, "y": 4},
    {"stop_id": "S18", "name": "Museum Road", "x": 4, "y": 4},
    {"stop_id": "S19", "name": "West Terminal", "x": 2, "y": 4},
    {"stop_id": "S20", "name": "Lake View", "x": 7, "y": 4},
]

# -----------------------------------------
# 3. DEFINE BUS ROUTES
# -----------------------------------------

ROUTES = {
    "R1": {
        "route_name": "Central - North",
        "stops": ["S01", "S02", "S03", "S04", "S05", "S06", "S07"],
        "travel_times": [5, 6, 7, 5, 8, 6],
    },

    "R2": {
        "route_name": "Hospital - East",
        "stops": ["S03", "S08", "S09", "S10", "S11", "S12"],
        "travel_times": [6, 5, 7, 6, 8],
    },

    "R3": {
        "route_name": "Tech Park - South",
        "stops": ["S05", "S13", "S14", "S15", "S16"],
        "travel_times": [5, 7, 6, 8],
    },

    "R4": {
        "route_name": "Market - West",
        "stops": ["S02", "S08", "S14", "S17", "S18", "S19"],
        "travel_times": [6, 8, 7, 5, 6],
    },

    "R5": {
        "route_name": "Industrial - Lake",
        "stops": ["S06", "S10", "S15", "S18", "S20"],
        "travel_times": [7, 6, 8, 7],
    },
}

# -----------------------------------------
# 4. BUILD THE TRANSPORT NETWORK
# -----------------------------------------

def build_transport_network():

    graph = nx.MultiDiGraph()

    # Add all stops as graph nodes
    for stop in STOPS:
        graph.add_node(
            stop["stop_id"],
            name=stop["name"],
            x=stop["x"],
            y=stop["y"],
            node_type="stop",
        )

    # Add the depot
    graph.add_node(
        DEPOT_ID,
        name="Main Bus Depot",
        node_type="depot",
    )

    # Add route connections
    for route_id, route_data in ROUTES.items():

        stops = route_data["stops"]
        travel_times = route_data["travel_times"]

        if len(travel_times) != len(stops) - 1:
            raise ValueError(
                f"Invalid travel times for route {route_id}"
            )

        # Outbound direction
        for index in range(len(stops) - 1):

            start = stops[index]
            end = stops[index + 1]
            time = travel_times[index]

            graph.add_edge(
                start,
                end,
                key=f"{route_id}_outbound",
                route_id=route_id,
                direction="outbound",
                travel_time_min=time,
                distance_km=round(time * 0.35, 2),
                is_depot_access=False,
            )

            # Return direction
            graph.add_edge(
                end,
                start,
                key=f"{route_id}_inbound",
                route_id=route_id,
                direction="inbound",
                travel_time_min=time,
                distance_km=round(time * 0.35, 2),
                is_depot_access=False,
            )

        # Connect depot to both route terminals
        for terminal in [stops[0], stops[-1]]:

            graph.add_edge(
                DEPOT_ID,
                terminal,
                key=f"{route_id}_depot_out",
                route_id=route_id,
                direction="depot_out",
                travel_time_min=10,
                distance_km=4.0,
                is_depot_access=True,
            )

            graph.add_edge(
                terminal,
                DEPOT_ID,
                key=f"{route_id}_depot_in",
                route_id=route_id,
                direction="depot_in",
                travel_time_min=10,
                distance_km=4.0,
                is_depot_access=True,
            )

    return graph

# -----------------------------------------
# 5. NETWORK SUMMARY
# -----------------------------------------

def display_network_summary(graph):

    print("\n========== TRANSITIQ NETWORK ==========")

    print(f"Total stops: {len(STOPS)}")
    print(f"Total routes: {len(ROUTES)}")
    print(f"Total buses: {TOTAL_BUSES}")
    print(f"Bus capacity: {BUS_CAPACITY}")
    print(f"Graph nodes: {graph.number_of_nodes()}")
    print(f"Graph edges: {graph.number_of_edges()}")

    print("\n---------- ROUTE DETAILS ----------")

    for route_id, route_data in ROUTES.items():

        print(f"\n{route_id}: {route_data['route_name']}")
        print("Stops:", " -> ".join(route_data["stops"]))
        print("Number of stops:", len(route_data["stops"]))

    print("\n======================================")

# -----------------------------------------
# 6. RUN MODULE DIRECTLY
# -----------------------------------------

if __name__ == "__main__":

    transport_graph = build_transport_network()

    display_network_summary(transport_graph)