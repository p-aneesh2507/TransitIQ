
import {
  LayoutDashboard,
  ChartLine,
  Map,
  BusFront,
  Activity,
  PanelLeftClose
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigation = [
  {
    name: "Overview",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    name: "Demand Forecast",
    path: "/forecast",
    icon: ChartLine,
  },
  {
    name: "Network Map",
    path: "/network",
    icon: Map,
  },
  {
    name: "Fleet Optimization",
    path: "/fleet",
    icon: BusFront,
  },
];

function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-icon">
          <Activity size={23} />
        </div>

        <div>
          <h2>TransitIQ</h2>
          <span>INTELLIGENT MOBILITY</span>
        </div>
      </div>

      <div className="sidebar-section">
        <p className="sidebar-label">WORKSPACE</p>

        <nav className="sidebar-nav">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  `nav-item ${isActive ? "active" : ""}`
                }
              >
                <Icon size={19} />
                <span>{item.name}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="sidebar-bottom">
        <div className="system-status">
          <span className="status-dot"></span>
          <div>
            <strong>System Operational</strong>
            <small>All services running</small>
          </div>
        </div>

        <p className="sidebar-version">TransitIQ · v1.0</p>
      </div>
    </aside>
  );
}

export default Sidebar;
