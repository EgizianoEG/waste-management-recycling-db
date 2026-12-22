import { useEffect, useRef, useState } from 'react';
import { Menu, Recycle, X } from 'lucide-react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../features/auth/AuthProvider.jsx';
import { getNavItems, ROLE_HOME, ROLE_NAMES } from '../navigation.js';

export default function AppShell() {
  const { user, signOut } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButton = useRef(null);
  const menuWasOpen = useRef(false);
  const navigate = useNavigate();
  const navItems = getNavItems(user.role_code);

  useEffect(() => {
    if (menuWasOpen.current && !menuOpen) menuButton.current?.focus();
    menuWasOpen.current = menuOpen;
  }, [menuOpen]);

  function handleSignOut() {
    signOut();
    navigate('/login', { replace: true });
  }

  return (
    <div className="app-shell" onKeyDown={(event) => {
      if (event.key === 'Escape' && menuOpen) {
        setMenuOpen(false);
        menuButton.current?.focus();
      }
    }}>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="mobile-header">
        <button
          className="icon-button"
          type="button"
          ref={menuButton}
          aria-label={menuOpen ? 'Close navigation' : 'Open navigation'}
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          onClick={() => setMenuOpen((open) => !open)}
        >
          {menuOpen ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
        </button>
        <NavLink className="brand" to={ROLE_HOME[user.role_code]}>
          <Recycle aria-hidden="true" />
          <span>Waste Management</span>
        </NavLink>
        <span className="user-initials" aria-label={ROLE_NAMES[user.role_code]}>
          {(user.username || 'U').slice(0, 2).toUpperCase()}
        </span>
      </header>

      <aside className={`sidebar${menuOpen ? ' sidebar-open' : ''}`}>
        <NavLink className="brand brand-sidebar" to={ROLE_HOME[user.role_code]}>
          <Recycle aria-hidden="true" />
          <span>Waste<br />Management</span>
        </NavLink>
        <nav id="primary-navigation" aria-label="Primary navigation">
          <ul className="nav-list">
            {navItems.map(({ label, path, icon: Icon }) => (
              <li key={path}>
                <NavLink
                  className={({ isActive }) => `nav-link${isActive ? ' nav-link-active' : ''}`}
                  to={path}
                  onClick={() => setMenuOpen(false)}
                >
                  <Icon size={19} aria-hidden="true" />
                  <span>{label}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className="sidebar-account">
          <div className="account-summary">
            <span className="avatar" aria-hidden="true">{(user.username || 'U').slice(0, 1).toUpperCase()}</span>
            <span className="account-copy">
              <strong>{user.username}</strong>
              <small>{ROLE_NAMES[user.role_code] || user.role_code}</small>
            </span>
          </div>
          <button className="button button-quiet sign-out" type="button" onClick={handleSignOut}>
            Sign out
          </button>
        </div>
      </aside>

      {menuOpen && <button className="mobile-scrim" aria-label="Close navigation" type="button" onClick={() => setMenuOpen(false)} />}

      <div className="workspace">
        <div className="workspace-topbar">
          <span>{ROLE_NAMES[user.role_code] || user.role_code}</span>
          <span className="topbar-username">{user.username}</span>
        </div>
        <main className="main-content" id="main-content" tabIndex="-1">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
