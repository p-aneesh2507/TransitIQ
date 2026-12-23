
import { BrowserRouter, Routes, Route } from "react-router-dom";

import Layout from "./components/Layout";

import Dashboard from "./pages/Dashboard";
import DemandForecast from "./pages/DemandForecast";
import NetworkMap from "./pages/NetworkMap";
import FleetOptimization from "./pages/FleetOptimization";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="forecast" element={<DemandForecast />} />
          <Route path="network" element={<NetworkMap />} />
          <Route path="fleet" element={<FleetOptimization />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;