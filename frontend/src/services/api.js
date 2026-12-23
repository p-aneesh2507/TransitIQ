import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
  headers: {
    "Content-Type": "application/json",
  },
});

export const getDemandForecast = async () => {
  const response = await api.get("/api/forecast");
  return response.data;
};

export const getFleetOptimization = async () => {
  const response = await api.get("/api/fleet/optimize");
  return response.data;
};

export const getNetworkData = async () => {
  const response = await api.get("/api/network");
  return response.data;
};

export const getHistoricalAnalytics = async () => {
  const response = await api.get("/api/analytics/historical");
  return response.data;
};

export const getDemandTrend = async () => {
  const response = await api.get("/api/analytics/demand-trend");
  return response.data;
};

export default api;
