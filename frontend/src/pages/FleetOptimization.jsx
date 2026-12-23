
import { useEffect, useState } from "react";
import {
  BusFront,
  Users,
  Gauge,
  TrendingUp,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  ArrowUpRight,
} from "lucide-react";

import { getFleetOptimization } from "../services/api";

const ROUTE_NAMES = {
  R1: "Central - North",
  R2: "Hospital - East",
  R3: "Tech Park - South",
  R4: "Market - West",
  R5: "Industrial - Lake",
};

const ROUTE_COLORS = {
  R1: "#2563eb",
  R2: "#16a34a",
  R3: "#9333ea",
  R4: "#ea580c",
  R5: "#0891b2",
};

function StatCard({ icon: Icon, label, value, note, color }) {
  return (
    <div className="fleet-stat-card">
      <div className={`fleet-stat-icon ${color}`}>
        <Icon size={19} />
      </div>
      <span>{label}</span>
      <h2>{value}</h2>
      <small>{note}</small>
    </div>
  );
}

function FleetOptimization() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState("");

  async function fetchOptimization() {
    try {
      setLoading(true);
      setError("");

      const result = await getFleetOptimization();

      setData(result);
      setLastUpdated(
        new Date().toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        })
      );
    } catch (err) {
      console.error("Fleet optimization error:", err);
      setError(
        "Unable to fetch fleet optimization. Check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchOptimization();
  }, []);

  if (loading) {
    return (
      <div className="fleet-page">
        <h2>Fleet Optimization</h2>
        <p>Fetching real-time backend optimization results...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="fleet-page">
        <h2>Fleet Optimization</h2>
        <div className="fleet-warning">
          <AlertTriangle size={18} />
          <span>{error}</span>
        </div>
        <button
          className="fleet-recalculate-btn"
          onClick={fetchOptimization}
        >
          <RefreshCw size={15} />
          Retry
        </button>
      </div>
    );
  }

  const routes = data.route_allocations.map((route) => ({
    ...route,
    name: ROUTE_NAMES[route.route_id] || route.route_id,
    color: ROUTE_COLORS[route.route_id] || "#64748b",
  }));

  const fleetUtilization =
    data.total_buses > 0
      ? Math.round((data.buses_allocated / data.total_buses) * 100)
      : 0;

  return (
    <div className="fleet-page">
      <div className="fleet-page-heading">
        <div>
          <h2>Fleet Optimization</h2>
          <p>
            Allocate available buses intelligently based on LightGBM
            predicted passenger demand.
          </p>
        </div>

        <button
          className="fleet-recalculate-btn"
          onClick={fetchOptimization}
          disabled={loading}
        >
          <RefreshCw size={15} />
          Refresh Allocation
        </button>
      </div>

      <div className="fleet-simulation-banner">
        <div>
          <span className="fleet-status-dot" />
          <strong>Backend Connected</strong>
          <span>Showing actual API optimization results.</span>
        </div>
        <small>Last updated: {lastUpdated}</small>
      </div>

      <div className="fleet-stats-grid">
        <StatCard
          icon={BusFront}
          label="Total Fleet"
          value={data.total_buses}
          note="Available buses"
          color="blue"
        />

        <StatCard
          icon={Gauge}
          label="Buses Allocated"
          value={`${data.buses_allocated} / ${data.total_buses}`}
          note={`${data.reserve_buses} buses in reserve`}
          color="green"
        />

        <StatCard
          icon={Users}
          label="Forecasted Demand"
          value={data.total_predicted_demand.toLocaleString("en-IN")}
          note="Passengers in the forecast period"
          color="purple"
        />

        <StatCard
          icon={TrendingUp}
          label="Passenger Coverage"
          value={`${data.coverage_percentage}%`}
          note={`${data.passengers_served.toLocaleString("en-IN")} passengers served`}
          color="orange"
        />
      </div>

      <div className="fleet-overview-grid">
        <section className="fleet-panel">
          <div className="fleet-panel-heading">
            <div>
              <h3>Fleet Utilization</h3>
              <p>Distribution of the available bus fleet</p>
            </div>
            <BusFront size={20} color="#2563eb" />
          </div>

          <div className="fleet-utilization-number">
            <strong>{fleetUtilization}%</strong>
            <span>Fleet allocated</span>
          </div>

          <div className="fleet-progress-track">
            <div
              className="fleet-progress-fill"
              style={{ width: `${fleetUtilization}%` }}
            />
          </div>

          <div className="fleet-progress-labels">
            <span>{data.buses_allocated} allocated</span>
            <span>{data.reserve_buses} in reserve</span>
          </div>

          <div className="fleet-capacity-summary">
            <div>
              <span>Maximum fleet capacity</span>
              <strong>
                {(data.total_buses * data.bus_capacity).toLocaleString("en-IN")} passengers
              </strong>
            </div>

            <div>
              <span>Allocated bus capacity</span>
              <strong>
                {data.total_capacity.toLocaleString("en-IN")} passengers
              </strong>
            </div>
          </div>
        </section>

        <section className="fleet-panel">
          <div className="fleet-panel-heading">
            <div>
              <h3>Passenger Service Summary</h3>
              <p>Estimated demand coverage after allocation</p>
            </div>
            <Users size={20} color="#16a34a" />
          </div>

          <div className="fleet-service-number">
            <strong>
              {data.passengers_served.toLocaleString("en-IN")}
            </strong>
            <span>Passengers that can be accommodated</span>
          </div>

          <div className="fleet-service-row">
            <span>
              <i className="service-dot served" />
              Served demand
            </span>
            <strong>{data.passengers_served}</strong>
          </div>

          <div className="fleet-service-row">
            <span>
              <i className="service-dot unserved" />
              Unmet demand
            </span>
            <strong>{data.unmet_demand}</strong>
          </div>

          {data.unmet_demand > 0 ? (
            <div className="fleet-warning">
              <AlertTriangle size={16} />
              <span>
                Demand exceeds the capacity available on some routes.
              </span>
            </div>
          ) : (
            <div className="fleet-success">
              <CheckCircle2 size={16} />
              <span>All forecasted demand can be accommodated.</span>
            </div>
          )}
        </section>
      </div>

      <section className="fleet-panel fleet-allocation-panel">
        <div className="fleet-panel-heading">
          <div>
            <h3>Route-wise Fleet Allocation</h3>
            <p>Backend-generated recommendations across five routes</p>
          </div>
          <span className="fleet-table-tag">
            Forecast: {data.forecast_date}, {String(data.forecast_hour).padStart(2, "0")}:00
          </span>
        </div>

        <div className="fleet-table-wrapper">
          <table className="fleet-table">
            <thead>
              <tr>
                <th>Route</th>
                <th>Forecast Demand</th>
                <th>Buses Required*</th>
                <th>Allocated Buses</th>
                <th>Available Capacity</th>
                <th>Unmet Demand</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>
              {routes.map((route) => {
                const requiredBuses = Math.ceil(
                  route.predicted_demand / data.bus_capacity
                );

                return (
                  <tr key={route.route_id}>
                    <td>
                      <div className="fleet-route-name">
                        <span
                          className="fleet-route-dot"
                          style={{ background: route.color }}
                        />
                        <div>
                          <strong>{route.route_id}</strong>
                          <small>{route.name}</small>
                        </div>
                      </div>
                    </td>

                    <td>
                      <strong>{route.predicted_demand}</strong>
                    </td>

                    <td>{requiredBuses}</td>

                    <td>
                      <strong className="fleet-allocated-count">
                        {route.buses_allocated}
                      </strong>
                    </td>

                    <td>{route.capacity}</td>

                    <td>
                      <span
                        className={
                          route.unmet_demand > 0
                            ? "fleet-unmet-value"
                            : "fleet-covered-value"
                        }
                      >
                        {route.unmet_demand}
                      </span>
                    </td>

                    <td>
                      <span
                        className={
                          route.unmet_demand > 0
                            ? "fleet-status-warning"
                            : "fleet-status-success"
                        }
                      >
                        {route.unmet_demand > 0
                          ? "Capacity gap"
                          : "Covered"}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        <p className="fleet-table-note">
          *Buses required represents the number needed to cover the
          entire route demand at the configured capacity of each bus.
        </p>
      </section>

      <section className="fleet-panel">
        <div className="fleet-panel-heading">
          <div>
            <h3>Optimization Summary</h3>
            <p>Results returned by the backend fleet allocation algorithm</p>
          </div>
          <TrendingUp size={20} color="#2563eb" />
        </div>

        <div className="fleet-service-row">
          <span>Total predicted demand</span>
          <strong>{data.total_predicted_demand}</strong>
        </div>

        <div className="fleet-service-row">
          <span>Total buses allocated</span>
          <strong>{data.buses_allocated}</strong>
        </div>

        <div className="fleet-service-row">
          <span>Reserve buses</span>
          <strong>{data.reserve_buses}</strong>
        </div>

        <div className="fleet-service-row">
          <span>Unmet passenger demand</span>
          <strong>{data.unmet_demand}</strong>
        </div>

        <div className="fleet-service-row">
          <span>Forecast period</span>
          <strong>
            {data.forecast_date} — {data.forecast_hour}:00
          </strong>
        </div>
      </section>

      <div className="forecast-disclaimer">
        <ArrowUpRight size={16} />
        Results are generated by the current TransitIQ backend
        forecast and optimization services. Operational scheduling
        constraints are not yet modeled.
      </div>
    </div>
  );
}

export default FleetOptimization;