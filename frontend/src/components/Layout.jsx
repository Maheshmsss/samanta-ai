import { useEffect, useRef } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

const navItems = [
  { to: "/", label: "Home", end: true },
  { to: "/analyze", label: "Analyze" },
  { to: "/history", label: "Saved reports" },
  { to: "/about", label: "About" },
  { to: "/responsible-ai", label: "Responsible AI" },
];

export default function Layout({ children }) {
  const location = useLocation();
  const mainRef = useRef(null);
  const previousPathRef = useRef(location.pathname);

  // Move keyboard/screen-reader focus to the new page after client-side
  // navigation, but not on initial load so the skip link remains the first
  // element reached by Tab.
  useEffect(() => {
    if (previousPathRef.current !== location.pathname) {
      previousPathRef.current = location.pathname;
      if (mainRef.current) {
        mainRef.current.focus();
      }
    }
  }, [location.pathname]);

  return (
    <div className="min-h-screen flex flex-col">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:bg-white focus:px-4 focus:py-2 focus:rounded-lg focus:shadow-lg focus:ring-2 focus:ring-brand-600 z-50"
      >
        Skip to main content
      </a>
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white">
        <nav
          aria-label="Primary navigation"
          className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-4 gap-y-2 px-4 py-3 sm:px-6"
        >
          <Link to="/" className="flex items-center gap-2 rounded-lg group">
            <span
              aria-hidden="true"
              className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold text-white"
            >
              S
            </span>
            <span className="text-lg font-bold text-slate-900 group-hover:text-brand-700">
              Samanta AI
            </span>
          </Link>
          <ul className="flex flex-wrap items-center gap-1 sm:gap-2">
            {navItems.map((item) => (
              <li key={item.to}>
                <NavLink
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) =>
                    `block rounded-lg px-2.5 py-2 text-xs font-medium transition-colors sm:px-3 sm:text-sm ${
                      isActive
                        ? "bg-brand-50 text-brand-800"
                        : "text-slate-700 hover:bg-slate-50 hover:text-brand-800"
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </header>
      <main
        id="main-content"
        ref={mainRef}
        tabIndex={-1}
        className="flex-1 outline-none"
      >
        {children}
      </main>
      <footer className="mt-12 border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col justify-between gap-2 px-4 py-8 text-sm text-slate-600 sm:flex-row sm:px-6">
          <p>Samanta AI — an inclusive accessibility audit platform.</p>
          <p>Built for SDG 10: Reduced Inequalities.</p>
        </div>
      </footer>
    </div>
  );
}
