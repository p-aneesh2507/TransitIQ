
import { useCallback, useEffect, useMemo, useState } from "react";

import {
  MapContainer,
  Polyline,
  CircleMarker,
  Popup,
  Tooltip,
} from "react-leaflet";

import L from "leaflet";

import {
  Map as MapIcon,
  Bus,
  MapPin,
  Clock,
  Route as RouteIcon,
} from "lucide-react";

import {
  getNetworkData,
  getFleetOptimization,
} from "../services/api";

// -----------------------------------------
// 1. MAP CONFIGURATION
// -----------------------------------------

const ROUTE_COLORS = {
  R1: "#2563eb",
  R2: "#16a34a",
  R3: "#9333ea",
  R4: "#ea580c",
  R5: "#0891b2",
};

const MAP_SCALE = 100;

// -----------------------------------------
// 2. NETWORK MAP COMPONENT
// -----------------------------------------

function NetworkMap() {

  const [networkData, setNetworkData] = useState(null);
  const [fleetData, setFleetData] = useState(null);

  const [visibleRoutes, setVisibleRoutes] = useState([]);
  const [selectedStop, setSelectedStop] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retryCount, setRetryCount] = useState(0);

  // -----------------------------------------
  // 3. FETCH BACKEND DATA
  // -----------------------------------------

  const loadNetwork = useCallback(async () => {

    try {

      setLoading(true);
      setError("");

      const [data, fleet] = await Promise.all([
        getNetworkData(),
        getFleetOptimization(),
      ]);

      setNetworkData(data);
      setFleetData(fleet);

      setVisibleRoutes(
        data.routes.map((route) => route.route_id)
      );

      setSelectedStop(null);

    } catch (err) {

      console.error("Network API error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to load transport network. Please check the backend server."
      );

    } finally {

      setLoading(false);

    }

  }, []);

  useEffect(() => {

    loadNetwork();

  }, [loadNetwork, retryCount]);

  // -----------------------------------------
  // 4. EXTRACT BACKEND DATA
  // -----------------------------------------

  const stops = networkData?.stops || [];
  const routes = networkData?.routes || [];

  const configuration = networkData?.configuration;
  const depot = networkData?.depot;
  const graph = networkData?.graph;

  // -----------------------------------------
  // 5. ROUTE ALLOCATION LOOKUP
  // -----------------------------------------

  const allocationLookup = useMemo(
    () =>
      Object.fromEntries(
        (fleetData?.route_allocations || []).map((item) => [
          item.route_id,
          item,
        ])
      ),
    [fleetData]
  );

  // -----------------------------------------
  // 6. STOP LOOKUP
  // -----------------------------------------

  const stopLookup = useMemo(
    () =>
      Object.fromEntries(
        stops.map((stop) => [stop.stop_id, stop])
      ),
    [stops]
  );

  // -----------------------------------------
  // 7. ROUTE LOOKUP
  // -----------------------------------------

  const routeLookup = useMemo(
    () =>
      Object.fromEntries(
        routes.map((route) => [route.route_id, route])
      ),
    [routes]
  );

  // -----------------------------------------
  // 8. ACTIVE STOPS
  // -----------------------------------------

  const activeStopIds = useMemo(() => {

    const ids = new Set();

    visibleRoutes.forEach((routeId) => {

      const route = routeLookup[routeId];

      route?.stops.forEach((stopId) => {
        ids.add(stopId);
      });

    });

    return ids;

  }, [visibleRoutes, routeLookup]);

  // -----------------------------------------
  // 9. ROUTE CONTROLS
  // -----------------------------------------

  const toggleRoute = (routeId) => {

    setVisibleRoutes((current) =>
      current.includes(routeId)
        ? current.filter((id) => id !== routeId)
        : [...current, routeId]
    );

  };

  const showAllRoutes = () => {

    setVisibleRoutes(
      routes.map((route) => route.route_id)
    );

  };

  const hideAllRoutes = () => {

    setVisibleRoutes([]);

  };

  // -----------------------------------------
  // 10. ROUTE COORDINATES
  // -----------------------------------------

  const getRoutePositions = (route) =>

    route.stops
      .map((stopId) => stopLookup[stopId])
      .filter(Boolean)
      .map((stop) => [
        stop.y * MAP_SCALE,
        stop.x * MAP_SCALE,
      ]);

  // -----------------------------------------
  // 11. VISIBLE SEGMENTS
  // -----------------------------------------

  const totalVisibleSegments = visibleRoutes.reduce(
    (total, routeId) =>
      total +
      (routeLookup[routeId]?.travel_times.length || 0),
    0
  );

  // -----------------------------------------
  // 12. LOADING STATE
  // -----------------------------------------

  if (loading) {

    return (
      <div className="network-page">

        <div className="panel">
          <h3>Loading Transport Network...</h3>
          <p>Connecting to the TransitIQ backend.</p>
        </div>

      </div>
    );

  }

  // -----------------------------------------
  // 13. ERROR STATE
  // -----------------------------------------

  if (error) {

    return (
      <div className="network-page">

        <div className="panel">

          <h3>Network Connection Error</h3>

          <p>{error}</p>

          <button
            onClick={() => setRetryCount((count) => count + 1)}
          >
            Retry Connection
          </button>

        </div>

      </div>
    );

  }

  // -----------------------------------------
  // 14. MAIN NETWORK MAP
  // -----------------------------------------

  return (

    <div className="network-page">

      {/* PAGE HEADER */}

      <div className="network-intro">

        <div>
          <h2>Transport Network Map</h2>

          <p>
            Explore simulated stops, route connections and
            transport infrastructure.
          </p>
        </div>

        <span className="network-demo-badge">
          <span></span>
          Backend Connected
        </span>

      </div>

      {/* ---------------------------------- */}
      {/* NETWORK STATISTICS */}
      {/* ---------------------------------- */}

      <div className="network-stats">

        <div className="network-stat-card">

          <div className="network-stat-icon blue">
            <MapPin size={21} />
          </div>

          <span>Total Stops</span>

          <h2>{configuration.total_stops}</h2>

          <small>Network locations</small>

        </div>

        <div className="network-stat-card">

          <div className="network-stat-icon green">
            <RouteIcon size={21} />
          </div>

          <span>Total Routes</span>

          <h2>{configuration.total_routes}</h2>

          <small>Connected bus routes</small>

        </div>

        <div className="network-stat-card">

          <div className="network-stat-icon orange">
            <Bus size={21} />
          </div>

          <span>Total Fleet</span>

          <h2>{configuration.total_buses}</h2>

          <small>Configured buses</small>

        </div>

        <div className="network-stat-card">

          <div className="network-stat-icon purple">
            <Clock size={21} />
          </div>

          <span>Visible Segments</span>

          <h2>{totalVisibleSegments}</h2>

          <small>Selected route connections</small>

        </div>

      </div>

      {/* ---------------------------------- */}
      {/* MAP AND ROUTE CONTROLS */}
      {/* ---------------------------------- */}

      <div className="network-map-layout">

        {/* MAP */}

        <section className="panel network-map-panel">

          <div className="panel-header">

            <div>
              <h3>Route Network Visualization</h3>

              <p>
                Select a route to highlight its connected stops.
              </p>
            </div>

            <MapIcon size={22} color="#2563eb" />

          </div>

          <div className="network-map-container">

            <MapContainer
              crs={L.CRS.Simple}
              center={[200, 350]}
              zoom={0}
              minZoom={-1}
              maxZoom={2}
              scrollWheelZoom={true}
              zoomControl={true}
              style={{ height: "100%", width: "100%" }}
              maxBounds={[[-80, -80], [480, 780]]}
              maxBoundsViscosity={1}
            >

              {/* ROUTE CONNECTIONS */}

              {visibleRoutes.map((routeId) => {

                const route = routeLookup[routeId];

                if (!route) return null;

                return (

                  <Polyline
                    key={routeId}
                    positions={getRoutePositions(route)}
                    pathOptions={{
                      color: ROUTE_COLORS[routeId] || "#64748b",
                      weight: 5,
                      opacity: 0.85,
                    }}
                  >

                    <Tooltip sticky>
                      {routeId} — {route.route_name}
                    </Tooltip>

                  </Polyline>

                );

              })}

              {/* NETWORK STOPS */}

              {stops.map((stop) => {

                const isActive = activeStopIds.has(stop.stop_id);

                const isSelected =
                  selectedStop?.stop_id === stop.stop_id;

                return (

                  <CircleMarker
                    key={stop.stop_id}
                    center={[
                      stop.y * MAP_SCALE,
                      stop.x * MAP_SCALE,
                    ]}
                    radius={isSelected ? 10 : 7}
                    pathOptions={{
                      color: isSelected ? "#111827" : "#ffffff",
                      weight: isSelected ? 3 : 2,
                      fillColor: isActive ? "#2563eb" : "#94a3b8",
                      fillOpacity: isActive ? 1 : 0.5,
                    }}
                    eventHandlers={{
                      click: () => setSelectedStop(stop),
                    }}
                  >

                    <Tooltip direction="top">
                      {stop.stop_id} — {stop.name}
                    </Tooltip>

                    <Popup>
                      <strong>{stop.name}</strong>
                      <br />
                      Stop ID: {stop.stop_id}
                    </Popup>

                  </CircleMarker>

                );

              })}

            </MapContainer>

          </div>

          <div className="map-footnote">
            Schematic network coordinates — not real-world geography.
          </div>

        </section>

        {/* ---------------------------------- */}
        {/* ROUTE CONTROL SIDEBAR */}
        {/* ---------------------------------- */}

        <aside className="panel route-control-panel">

          <div className="panel-header">

            <div>
              <h3>Route Controls</h3>

              <p>Show or hide network routes.</p>
            </div>

          </div>

          <div className="route-control-actions">

            <button onClick={showAllRoutes}>
              Show all
            </button>

            <button onClick={hideAllRoutes}>
              Hide all
            </button>

          </div>

          {/* ROUTE LIST */}

          <div className="route-control-list">

            {routes.map((route) => {

              const routeId = route.route_id;

              const isVisible =
                visibleRoutes.includes(routeId);

              const allocation =
                allocationLookup[routeId];

              return (

                <button
                  key={routeId}
                  className={`route-control-item ${
                    isVisible ? "active" : ""
                  }`}
                  onClick={() => toggleRoute(routeId)}
                >

                  <span
                    className="route-color-dot"
                    style={{
                      background:
                        ROUTE_COLORS[routeId] || "#64748b",
                    }}
                  />

                  <span className="route-control-details">

                    <strong>{routeId}</strong>

                    <small>{route.route_name}</small>

                    <small>
                      {allocation?.buses_allocated ?? 0} buses allocated
                      {" · "}
                      {allocation?.predicted_demand ?? 0} passengers
                    </small>

                  </span>

                  <span className="route-stop-count">
                    {route.stops.length} stops
                  </span>

                  <span
                    className={`route-toggle ${
                      isVisible ? "on" : ""
                    }`}
                  >
                    <span></span>
                  </span>

                </button>

              );

            })}

          </div>

          {/* DEPOT INFORMATION */}

          <div className="depot-information">

            <div className="depot-icon">
              <Bus size={21} />
            </div>

            <div>

              <strong>{depot.name}</strong>

              <span>{depot.depot_id}</span>

              <small>
                {configuration.total_buses} buses · Capacity{" "}
                {configuration.bus_capacity} each
              </small>

            </div>

          </div>

          <p className="depot-note">
            The depot is connected to both terminals of each route
            in the backend graph. Its geographic coordinates have
            not yet been defined.
          </p>

          {/* NETWORK GRAPH */}

          <div className="depot-note">

            <strong>Network Graph</strong>

            <p>
              {graph.total_nodes} nodes · {graph.total_edges} edges
            </p>

          </div>

          {/* ---------------------------------- */}
          {/* FLEET OPTIMIZATION SUMMARY */}
          {/* ---------------------------------- */}

          <div className="depot-note">

            <strong>Fleet Optimization</strong>

            <p>
              Predicted demand: {fleetData.total_predicted_demand}
            </p>

            <p>
              Buses allocated: {fleetData.buses_allocated} /{" "}
              {fleetData.total_buses}
            </p>

            <p>
              Reserve buses: {fleetData.reserve_buses}
            </p>

            <p>
              Passenger coverage: {fleetData.coverage_percentage}%
            </p>

            <p>
              Unmet demand: {fleetData.unmet_demand}
            </p>

            <small>
              Forecast: {fleetData.forecast_date},{" "}
              {fleetData.forecast_hour}:00
            </small>

          </div>

        </aside>

      </div>

      {/* ---------------------------------- */}
      {/* SELECTED STOP INFORMATION */}
      {/* ---------------------------------- */}

      <section className="panel stop-information-panel">

        <div className="panel-header">

          <div>
            <h3>Stop Information</h3>

            <p>
              Click any stop marker on the map to inspect it.
            </p>
          </div>

        </div>

        {selectedStop ? (

          <div className="selected-stop-details">

            <div className="selected-stop-icon">
              <MapPin size={23} />
            </div>

            <div>

              <span>{selectedStop.stop_id}</span>

              <strong>{selectedStop.name}</strong>

              <small>
                Simulated coordinates: X {selectedStop.x},
                Y {selectedStop.y}
              </small>

            </div>

            <button onClick={() => setSelectedStop(null)}>
              Clear selection
            </button>

          </div>

        ) : (

          <div className="empty-stop-selection">

            <MapPin size={20} />

            Select a stop marker to view its details.

          </div>

        )}

      </section>

    </div>

  );

}

export default NetworkMap;
