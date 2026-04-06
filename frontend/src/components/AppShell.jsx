import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAppState } from '../state';

const navItems = [
  { to: '/documents', label: 'Documents' },
  { to: '/compare', label: 'Compare' },
  { to: '/results', label: 'Results' },
];

export default function AppShell() {
  const { logout } = useAppState();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="app-layout">
      <aside className="side-nav">
        <h1 className="logo">DocDiff</h1>
        <p className="muted">TTCS Comparison Console</p>
        <nav>
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <button className="ghost-btn" onClick={handleLogout}>
          Logout
        </button>
      </aside>

      <main className="content-wrap">
        <header className="topbar">
          <h2>{titleByPath(location.pathname)}</h2>
        </header>
        <section className="page-wrap">
          <Outlet />
        </section>
      </main>
    </div>
  );
}

function titleByPath(pathname) {
  if (pathname.includes('/documents')) return 'Upload & Document Management';
  if (pathname.includes('/compare')) return 'Select 2 Documents To Compare';
  if (pathname.includes('/results')) return 'Comparison Result';
  return 'Dashboard';
}
