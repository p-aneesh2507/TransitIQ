
import { useEffect, useState } from "react";
import {
  TrendingUp,
  Users,
  Clock,
  Activity,
  BrainCircuit,
  RefreshCw,
  AlertTriangle,
} from "lucide-react";

import { getDemandForecast } from "../services/api";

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

function DemandForecast() {
  const [forecast, setForecast] = useState(null);
  const [selectedRoute, setSelectedRoute] = useState("R1");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function fetchForecast() {
    try {
      setLoading(true);
      setError("");

      const result = await getDemandForecast();
      setForecast(result);
    } catch (err) {
      console.error("Forecast API error:", err);
      setError(
        "Unable to retrieve demand predictions. Check whether the backend is running."
      );
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchForecast();
  }, []);

  if (loading) {
    return (
      <div className="forecast-page">
        <h2>Passenger Demand Analysis</h2>
        <p>Loading LightGBM predictions...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="forecast-page">
        <h2>Passenger Demand Analysis</h2>
        <div className="fleet-warning">
          <AlertTriangle size={18} />
          <span>{error}</span>
        </div>
        <button onClick={fetchForecast}>
          <RefreshCw size={15} /> Retry
        </button>
      </div>
    );
  }

  const currentRoute = forecast.predictions.find(
    (route) => route.route_id === selectedRoute
  );

  return (
    <div className="forecast-page">
      <div className="forecast-intro">
        <div>
          <h2>Passenger Demand Analysis</h2>
          <p>
            Explore LightGBM passenger demand predictions across
            TransitIQ's five transport routes.
          </p>
        </div>

        <button onClick={fetchForecast} className="fleet-recalculate-btn">
          <RefreshCw size={15} />
          Refresh Forecast
        </button>
      </div>

      <section className="panel route-selector-panel">
        <div className="panel-header">
          <div>
            <h3>Select Transport Route</h3>
            <p>Choose a route to inspect its predicted demand.</p>
          </div>
        </div>

        <div className="route-selector">
          {forecast.predictions.map((route) => (
            <button
              key={route.route_id}
              className={`route-option ${
                selectedRoute === route.route_id ? "selected" : ""
              }`}
              onClick={() => setSelectedRoute(route.route_id)}
            >
              {route.route_id}
            </button>
          ))}
        </div>

        <div className="selected-route-info">
          <div>
            <span>Selected Route</span>
            <strong>
              {selectedRoute} — {ROUTE_NAMES[selectedRoute]}
            </strong>
          </div>
          <Activity size={21} color="#2563eb" />
        </div>
      </section>

      <div className="forecast-stats">
        <div className="forecast-stat-card">
          <div className="forecast-stat-icon blue">
            <Users size={21} />
          </div>
          <span>Route Predicted Demand</span>
          <h2>{currentRoute?.predicted_demand ?? 0}</h2>
          <small>Passengers in next forecast period</small>
        </div>

        <div className="forecast-stat-card">
          <div className="forecast-stat-icon green">
            <TrendingUp size={21} />
          </div>
          <span>Network Demand</span>
          <h2>{forecast.total_predicted_demand}</h2>
          <small>All five routes combined</small>
        </div>

        <div className="forecast-stat-card">
          <div className="forecast-stat-icon orange">
            <Clock size={21} />
          </div>
          <span>Forecast Period</span>
          <h2>
            {String(forecast.forecast_hour).padStart(2, "0")}:00
          </h2>
          <small>{forecast.forecast_date}</small>
        </div>

        <div className="forecast-stat-card">
          <div className="forecast-stat-icon purple">
            <BrainCircuit size={21} />
          </div>
          <span>Prediction Model</span>
          <h2>LightGBM</h2>
          <small>Trained regression model</small>
        </div>
      </div>

      <section className="panel forecast-chart-panel">
        <div className="panel-header">
          <div>
            <h3>Route-wise Demand Predictions</h3>
            <p>
              Actual model predictions for the upcoming forecast period.
            </p>
          </div>
          <span className="chart-period">
            {forecast.forecast_date}
          </span>
        </div>

        <div className="fleet-table-wrapper">
          <table className="fleet-table">
            <thead>
              <tr>
                <th>Route</th>
                <th>Route Name</th>
                <th>Predicted Passengers</th>
                <th>Share of Network Demand</th>
              </tr>
            </thead>
            <tbody>
              {forecast.predictions.map((route) => (
                <tr key={route.route_id}>
                  <td>
                    <strong>{route.route_id}</strong>
                  </td>
                  <td>{ROUTE_NAMES[route.route_id]}</td>
                  <td>
                    <strong>{route.predicted_demand}</strong>
                  </td>
                  <td>
                    {forecast.total_predicted_demand > 0
                      ? (
                          (route.predicted_demand /
                            forecast.total_predicted_demand) *
                          100
                        ).toFixed(1)
                      : "0.0"}
                    %
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="forecast-info-panel">
        <div className="forecast-info-icon">
          <BrainCircuit size={23} />
        </div>

        <div>
          <h3>LightGBM Forecasting Engine</h3>
          <p>
            TransitIQ uses one shared LightGBM regression model
            trained across all five routes. It uses route identity,
            time features, historical demand lags and rolling
            demand statistics to predict passenger demand.
          </p>
        </div>

        <span className="model-status">
          <span></span>
          Connected
        </span>
      </section>

      <div className="forecast-disclaimer">
        <TrendingUp size={16} />
        Predictions are retrieved from the trained backend model.
        The current API provides one forecast period, not a complete
        hourly historical series.
      </div>
    </div>
  );
}

export default DemandForecast;