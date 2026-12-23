
import { useEffect, useState } from "react";

import {
  Users,
  BusFront,
  Route,
  CalendarDays,
  TrendingUp,
  ArrowUpRight,
  Clock3,
  Activity,
  AlertTriangle,
} from "lucide-react";

import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";

import {
  getDemandForecast,
  getFleetOptimization,
  getHistoricalAnalytics,
  getNetworkData,
  getDemandTrend,
} from "../services/api";

// ---------------------------------------------
// REUSABLE STAT CARD
// ---------------------------------------------

function StatCard({ item }) {
  const Icon = item.icon;

  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{item.title}</span>

        <div className={`stat-icon ${item.color}`}>
          <Icon size={20} />
        </div>
      </div>

      <h2>{item.value}</h2>
      <p>{item.subtitle}</p>
    </div>
  );
}

// ---------------------------------------------
// DASHBOARD
// ---------------------------------------------

function Dashboard() {
  const [forecast, setForecast] = useState(null);
  const [fleet, setFleet] = useState(null);
  const [historical, setHistorical] = useState(null);
  const [network, setNetwork] = useState(null);
  const [demandTrend, setDemandTrend] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // -------------------------------------------
  // FETCH ALL DASHBOARD DATA
  // -------------------------------------------

  async function fetchDashboardData() {
    setLoading(true);
    setError("");

    try {
      const results = await Promise.allSettled([
        getDemandForecast(),
        getFleetOptimization(),
        getHistoricalAnalytics(),
        getNetworkData(),
        getDemandTrend(),
      ]);

      if (results[0].status === "fulfilled") {
        setForecast(results[0].value);
      }

      if (results[1].status === "fulfilled") {
        setFleet(results[1].value);
      }

      if (results[2].status === "fulfilled") {
        setHistorical(results[2].value);
      }

      if (results[3].status === "fulfilled") {
        setNetwork(results[3].value);
      }

      if (results[4].status === "fulfilled") {
        setDemandTrend(results[4].value);
      }

      if (results.every((result) => result.status === "rejected")) {
        setError("Unable to connect to the TransitIQ backend.");
      } else if (results.some((result) => result.status === "rejected")) {
        setError("Some dashboard information could not be loaded.");
      }
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    fetchDashboardData();
  }, []);

  // -------------------------------------------
  // HISTORICAL ANALYTICS
  // -------------------------------------------

  const routeData = historical?.route_statistics || [];

  const totalHistoricalPassengers =
    historical?.total_historical_passengers || 0;

  const totalHistoricalDays =
    routeData.length > 0
      ? Math.max(...routeData.map((route) => route.days_covered))
      : 0;

  const averageDailyPassengers =
    totalHistoricalDays > 0
      ? Math.round(totalHistoricalPassengers / totalHistoricalDays)
      : 0;

  // -------------------------------------------
  // NETWORK CONFIGURATION
  // -------------------------------------------

  const configuration = network?.configuration;

  // -------------------------------------------
  // DASHBOARD STATISTICS
  // -------------------------------------------

  const stats = [
    {
      title: "Average Daily Passengers",
      value: historical
        ? averageDailyPassengers.toLocaleString("en-IN")
        : "—",
      subtitle: "Across all routes · Historical",
      icon: Users,
      color: "blue",
    },
    {
      title: "Total Fleet",
      value: configuration
        ? configuration.total_buses
        : "—",
      subtitle: "Available fleet size",
      icon: BusFront,
      color: "green",
    },
    {
      title: "Active Routes",
      value: configuration
        ? String(configuration.total_routes).padStart(2, "0")
        : "—",
      subtitle: "Connected transport routes",
      icon: Route,
      color: "orange",
    },
    {
      title: "Historical Data",
      value: historical
        ? `${totalHistoricalDays} Days`
        : "—",
      subtitle: "Training dataset duration",
      icon: CalendarDays,
      color: "purple",
    },
  ];

  // -------------------------------------------
  // RENDER
  // -------------------------------------------

  return (
    <div className="dashboard">

      {/* WELCOME SECTION */}

      <div className="welcome-section">
        <div>
          <h2>Network Overview</h2>

          <p>
            Monitor passenger demand and transport network performance.
          </p>
        </div>

        <div className="live-indicator">
          <span></span>

          {loading
            ? "Connecting..."
            : error
              ? "Connection Issue"
              : "Backend Connected"}
        </div>
      </div>

      {/* ERROR MESSAGE */}

      {error && (
        <div className="fleet-warning">
          <AlertTriangle size={17} />
          <span>{error}</span>

          <button onClick={fetchDashboardData}>
            Retry
          </button>
        </div>
      )}

      {/* STATISTICS CARDS */}

      <div className="stats-grid">
        {stats.map((item) => (
          <StatCard
            key={item.title}
            item={item}
          />
        ))}
      </div>

      {/* CHART AND NETWORK INFORMATION */}

      <div className="dashboard-grid">

        {/* HISTORICAL PASSENGER CHART */}

        <section className="panel demand-panel">

          <div className="panel-header">
            <div>
              <h3>Passenger Demand by Route</h3>

              <p>
                Total passengers over {totalHistoricalDays || "—"} historical days
              </p>
            </div>

            <div className="panel-icon">
              <TrendingUp size={19} />
            </div>
          </div>

          <div className="chart-container">

            {historical ? (
              <ResponsiveContainer width="100%" height="100%">

                <BarChart
                  data={routeData}
                  margin={{
                    top: 15,
                    right: 10,
                    left: 0,
                    bottom: 5,
                  }}
                >

                  <CartesianGrid
                    strokeDasharray="3 3"
                    vertical={false}
                    stroke="#edf0f5"
                  />

                  <XAxis
                    dataKey="route_id"
                    axisLine={false}
                    tickLine={false}
                  />

                  <YAxis
                    axisLine={false}
                    tickLine={false}
                    tickFormatter={(value) =>
                      `${(value / 1000).toFixed(0)}k`
                    }
                  />

                  <Tooltip
                    formatter={(value) => [
                      Number(value).toLocaleString("en-IN"),
                      "Passengers",
                    ]}
                    labelFormatter={(label) =>
                      `Route ${label}`
                    }
                  />

                  <Bar
                    dataKey="total_passengers"
                    fill="#2563eb"
                    radius={[6, 6, 0, 0]}
                    maxBarSize={55}
                  />

                </BarChart>

              </ResponsiveContainer>
            ) : (
              <p>
                {loading
                  ? "Loading historical analytics..."
                  : "Historical analytics unavailable."}
              </p>
            )}

          </div>
        </section>

        {/* NETWORK INFORMATION */}

        <section className="panel network-panel">

          <div className="panel-header">
            <div>
              <h3>Network Information</h3>
              <p>Transport infrastructure summary</p>
            </div>

            <Activity size={20} color="#2563eb" />
          </div>

          <div className="network-list">

            <div>
              <span>Operating hours</span>
              <strong>06:00 – 21:00</strong>
            </div>

            <div>
              <span>Total stops</span>
              <strong>
                {configuration
                  ? configuration.total_stops
                  : "Loading..."}
              </strong>
            </div>

            <div>
              <span>Bus capacity</span>
              <strong>
                {configuration
                  ? `${configuration.bus_capacity} passengers`
                  : "Loading..."}
              </strong>
            </div>

            <div>
              <span>Forecast horizon</span>
              <strong>Next 1 hour</strong>
            </div>

            <div>
              <span>Prediction model</span>
              <strong>LightGBM</strong>
            </div>

            <div>
              <span>Buses currently allocated</span>
              <strong>
                {fleet
                  ? `${fleet.buses_allocated} / ${fleet.total_buses}`
                  : "Loading..."}
              </strong>
            </div>

            <div>
              <span>Total routes</span>
              <strong>
                {configuration
                  ? configuration.total_routes
                  : "Loading..."}
              </strong>
            </div>

            <div>
              <span>Network graph edges</span>
              <strong>
                {network
                  ? network.graph.total_edges
                  : "Loading..."}
              </strong>
            </div>

            <div>
              <span>Network graph nodes</span>
              <strong>
                {network
                  ? network.graph.total_nodes
                  : "Loading..."}
              </strong>
            </div>

          </div>

          <div className="network-footer">
            <Activity size={17} />
            <span>
              {network
                ? "Network configuration loaded"
                : "Loading network configuration..."}
            </span>
          </div>

        </section>

      </div>

      {/* 90-DAY DAILY DEMAND TREND */}

      <section className="panel routes-panel">

        <div className="panel-header">
          <div>
            <h3>90-Day Passenger Demand Trend</h3>

            <p>
              Daily passenger demand across all five routes
            </p>
          </div>

          <div className="panel-icon">
            <TrendingUp size={19} />
          </div>
        </div>

        {/* DEMAND SUMMARY */}

        {demandTrend && (
          <div className="stats-grid">

            <div className="stat-card">
              <div className="stat-top">
                <span>Average Daily Demand</span>
                <TrendingUp size={19} />
              </div>

              <h2>
                {demandTrend.average_daily_demand.toLocaleString("en-IN")}
              </h2>

              <p>Passengers per day</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Peak Daily Demand</span>
                <Users size={19} />
              </div>

              <h2>
                {demandTrend.peak_daily_demand.toLocaleString("en-IN")}
              </h2>

              <p>Highest recorded demand</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Lowest Daily Demand</span>
                <Activity size={19} />
              </div>

              <h2>
                {demandTrend.lowest_daily_demand.toLocaleString("en-IN")}
              </h2>

              <p>Lowest recorded demand</p>
            </div>

          </div>
        )}

        {/* LINE CHART */}

        <div
          className="chart-container"
          style={{ height: "320px" }}
        >

          {demandTrend ? (

            <ResponsiveContainer width="100%" height="100%">

              <LineChart
                data={demandTrend.daily_demand}
                margin={{
                  top: 15,
                  right: 20,
                  left: 10,
                  bottom: 5,
                }}
              >

                <CartesianGrid
                  strokeDasharray="3 3"
                  vertical={false}
                  stroke="#edf0f5"
                />

                <XAxis
                  dataKey="date"
                  axisLine={false}
                  tickLine={false}
                  interval={14}
                  tickFormatter={(date) => date.slice(5)}
                />

                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(value) =>
                    `${(value / 1000).toFixed(0)}k`
                  }
                />

                <Tooltip
                  labelFormatter={(date) => `Date: ${date}`}
                  formatter={(value) => [
                    Number(value).toLocaleString("en-IN"),
                    "Passengers",
                  ]}
                />

                <Line
                  type="monotone"
                  dataKey="total_demand"
                  stroke="#2563eb"
                  strokeWidth={2.5}
                  dot={false}
                  activeDot={{ r: 5 }}
                />

              </LineChart>

            </ResponsiveContainer>

          ) : (

            <p>
              {loading
                ? "Loading daily demand trend..."
                : "Daily demand trend unavailable."}
            </p>

          )}

        </div>

        {demandTrend && (
          <div className="dashboard-note">
            <CalendarDays size={16} />

            <span>
              Showing {demandTrend.total_days} days of historical demand,
              from {demandTrend.daily_demand[0]?.date} to{" "}
              {demandTrend.daily_demand[
                demandTrend.daily_demand.length - 1
              ]?.date}.
            </span>
          </div>
        )}

      </section>

      {/* NEXT-HOUR DEMAND FORECAST */}

      {forecast && (
        <section className="panel routes-panel">

          <div className="panel-header">
            <div>
              <h3>Next-Hour Demand Forecast</h3>

              <p>
                LightGBM predictions for {forecast.forecast_date} at{" "}
                {String(forecast.forecast_hour).padStart(2, "0")}:00
              </p>
            </div>

            <span className="route-count">
              {forecast.total_predicted_demand} Passengers
            </span>
          </div>

          <div className="route-table-wrapper">

            <table className="route-table">

              <thead>
                <tr>
                  <th>Route ID</th>
                  <th>Predicted Passengers</th>
                  <th>Demand Share</th>
                </tr>
              </thead>

              <tbody>

                {forecast.predictions.map((route) => (

                  <tr key={route.route_id}>

                    <td>
                      <strong>{route.route_id}</strong>
                    </td>

                    <td>{route.predicted_demand}</td>

                    <td>
                      {forecast.total_predicted_demand > 0
                        ? (
                            (route.predicted_demand /
                              forecast.total_predicted_demand) *
                            100
                          ).toFixed(1)
                        : "0.0"}%
                    </td>

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

        </section>
      )}

      {/* HISTORICAL ROUTE PERFORMANCE */}

      <section className="panel routes-panel">

        <div className="panel-header">
          <div>
            <h3>Historical Route Performance</h3>

            <p>
              Passenger distribution across the {totalHistoricalDays || "—"}-day dataset
            </p>
          </div>

          <span className="route-count">
            {historical
              ? `${historical.total_routes} Routes`
              : "Loading..."}
          </span>
        </div>

        <div className="route-table-wrapper">

          <table className="route-table">

            <thead>
              <tr>
                <th>Route ID</th>
                <th>Route Name</th>
                <th>Total Passengers</th>
                <th>Daily Average</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {routeData.map((route) => (

                <tr key={route.route_id}>

                  <td>
                    <strong>{route.route_id}</strong>
                  </td>

                  <td>{route.route_name}</td>

                  <td>
                    {route.total_passengers.toLocaleString("en-IN")}
                  </td>

                  <td>
                    {route.average_daily_passengers.toLocaleString("en-IN")}
                  </td>

                  <td>
                    <span className="route-status">
                      <span></span>
                      Configured
                    </span>
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      </section>

      {/* DASHBOARD FOOTER */}

      <div className="dashboard-note">
        <Clock3 size={16} />

        <span>
          Historical statistics and demand trends are retrieved from SQLite.
          Forecast, fleet and network information are retrieved from TransitIQ APIs.
        </span>

        <ArrowUpRight size={16} />
      </div>

    </div>
  );
}

export default Dashboard;
