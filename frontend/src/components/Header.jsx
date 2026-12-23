
import { Bell, Search, CalendarDays } from "lucide-react";

function Header({ title, description }) {
  return (
    <header className="header">
      <div className="header-heading">
        <h1>{title}</h1>
        <p>{description}</p>
      </div>

      <div className="header-actions">
        <div className="header-date">
          <CalendarDays size={17} />
          <span>Operations Center</span>
        </div>

        <button className="icon-button" aria-label="Search">
          <Search size={19} />
        </button>

        <button className="icon-button" aria-label="Notifications">
          <Bell size={19} />
        </button>

        <div className="profile-avatar">T</div>
      </div>
    </header>
  );
}

export default Header;
