
import { Outlet, useLocation } from "react-router-dom";
import Sidebar from "./Sidebar";
import Header from "./Header";

const pageDetails = {
  "/": {
    title: "Overview Dashboard",
    description: "Monitor your public transport network performance.",
  },
  "/forecast": {
    title: "Demand Forecasting",
    description: "Analyze predicted passenger demand across routes.",
  },
  "/network": {
    title: "Transport Network",
    description: "Explore routes, stops and network connectivity.",
  },
  "/fleet": {
    title: "Fleet Optimization",
    description: "Manage fleet allocation using predicted demand.",
  },
};

function Layout() {
  const location = useLocation();

  const currentPage =
    pageDetails[location.pathname] || pageDetails["/"];

  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-area">
        <Header
          title={currentPage.title}
          description={currentPage.description}
        />

        <div className="page-content">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

export default Layout;
