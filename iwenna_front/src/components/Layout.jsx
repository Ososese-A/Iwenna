import { NavLink, Outlet } from "react-router-dom";

import { logOut } from "../utils/api_action";

const LINKS = [
  ["/today", "Today"],
  ["/companies", "Companies"],
  ["/tenders", "Open jobs"],
  ["/how-it-works", "How it works"],
  ["/settings", "Settings"],
];

export default function Layout() {
  return (
    <div className="layout">
      <header className="top">
        <span className="brand">Iwenna</span>
        <nav aria-label="Main">
          {LINKS.map(([to, label]) => (
            <NavLink key={to} to={to}>
              {label}
            </NavLink>
          ))}
        </nav>
        <button type="button" className="quiet" onClick={logOut}>
          Log out
        </button>
      </header>
      <main>
        <Outlet />
      </main>
    </div>
  );
}
