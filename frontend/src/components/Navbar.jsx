import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const publicNavItems = [
  { to: "/", label: "Home", end: true },
];

const authNavItems = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/upload", label: "Upload" },
  { to: "/chat", label: "Research" },
  { to: "/multi-doc", label: "Multi-Doc" },
  { to: "/agents", label: "Agents" },
  { to: "/export", label: "Outputs" },
  { to: "/analytics", label: "Analytics" },
  { to: "/profile", label: "Profile" },
];

function Navbar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <header className="sticky top-0 z-50 border-b border-slate-800 bg-slate-950/85 backdrop-blur-md">
      <nav className="mx-auto flex flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6 lg:px-8 max-w-7xl">
        <NavLink to="/" className="flex items-center gap-2 group">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 text-sm font-bold text-white">
            RM
          </span>
          <span className="text-lg font-semibold text-white group-hover:text-primary-300 transition">
            ResearchMind AI
          </span>
        </NavLink>

        <div className="flex items-center gap-2 flex-wrap">
          <ul className="flex items-center gap-1 sm:gap-2 flex-wrap">
            {publicNavItems.map(({ to, label, end }) => (
              <li key={to}>
                <NavLink
                  to={to}
                  end={end}
                  className={({ isActive }) =>
                    `rounded-lg px-2.5 py-1.5 text-xs sm:text-sm font-medium transition ${
                      isActive
                        ? "bg-primary-600/20 text-primary-300"
                        : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                    }`
                  }
                >
                  {label}
                </NavLink>
              </li>
            ))}

            {user &&
              authNavItems.map(({ to, label }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    className={({ isActive }) =>
                      `rounded-lg px-2.5 py-1.5 text-xs sm:text-sm font-medium transition ${
                        isActive
                          ? "bg-primary-600/20 text-primary-300"
                          : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                      }`
                    }
                  >
                    {label}
                  </NavLink>
                </li>
              ))}

            {!user ? (
              <>
                <li>
                  <NavLink
                    to="/login"
                    className={({ isActive }) =>
                      `rounded-lg px-2.5 py-1.5 text-xs sm:text-sm font-medium transition ${
                        isActive
                          ? "bg-primary-600/20 text-primary-300"
                          : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                      }`
                    }
                  >
                    Login
                  </NavLink>
                </li>
                <li>
                  <NavLink
                    to="/register"
                    className="rounded-lg bg-primary-600 px-3 py-1.5 text-xs sm:text-sm font-medium text-white transition hover:bg-primary-500"
                  >
                    Register
                  </NavLink>
                </li>
              </>
            ) : (
              <li>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="rounded-lg px-2.5 py-1.5 text-xs sm:text-sm font-medium text-red-400 transition hover:bg-red-500/10 hover:text-red-300"
                >
                  Logout
                </button>
              </li>
            )}
          </ul>
        </div>
      </nav>
    </header>
  );
}

export default Navbar;
