import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard, ShoppingCart, Package, ArrowLeftRight, FileBarChart, LogOut
} from 'lucide-react';
import { apiRequest, getToken, setToken } from './api';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import POS from './components/POS';
import Inventory from './components/Inventory';
import Movements from './components/Movements';
import Reports from './components/Reports';

export default function App() {
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [tab, setTab] = useState('pos');
  const [lowStockCount, setLowStockCount] = useState(0);
  const [filterLowStock, setFilterLowStock] = useState(false);

  async function refreshAlerts() {
    try {
      const data = await apiRequest('/api/products/low-stock');
      setLowStockCount(data.count);
    } catch {
      // ignorar si no hay sesión
    }
  }

  useEffect(() => {
    if (!getToken()) {
      setChecking(false);
      return;
    }
    apiRequest('/api/auth/me')
      .then((res) => {
        setUser(res.user);
        setTab(res.user.role === 'admin' ? 'dashboard' : 'pos');
        refreshAlerts();
      })
      .catch(() => setToken(null))
      .finally(() => setChecking(false));
  }, []);

  function handleLogout() {
    setToken(null);
    setUser(null);
    setTab('pos');
  }

  if (checking) return null;
  if (!user) {
    return (
      <Login
        onLoginSuccess={(u) => {
          setUser(u);
          setTab(u.role === 'admin' ? 'dashboard' : 'pos');
          refreshAlerts();
        }}
      />
    );
  }

  const isAdmin = user.role === 'admin';
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, adminOnly: true },
    { id: 'pos', label: 'Punto de Venta', icon: ShoppingCart },
    { id: 'inventory', label: 'Inventario', icon: Package, badge: lowStockCount },
    { id: 'movements', label: 'Entradas / Salidas', icon: ArrowLeftRight, adminOnly: true },
    { id: 'reports', label: 'Ventas y Reportes', icon: FileBarChart },
  ].filter((item) => isAdmin || !item.adminOnly);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <Package size={26} />
          <div>
            <h1>StockPyME</h1>
            <span>Ferretería El Progreso</span>
          </div>
        </div>

        <nav className="nav-list">
          {navItems.map(({ id, label, icon: Icon, badge }) => (
            <button
              key={id}
              className={`nav-btn ${tab === id ? 'active' : ''}`}
              onClick={() => {
                setFilterLowStock(false);
                setTab(id);
              }}
            >
              <span className="nav-btn-left">
                <Icon size={18} />
                {label}
              </span>
              {badge > 0 && <span className="nav-badge">{badge}</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="user-pill">
            <strong>{user.name}</strong>
            <span className="role-tag">Rol: {user.role}</span>
          </div>
          <button className="nav-btn" onClick={handleLogout}>
            <span className="nav-btn-left">
              <LogOut size={17} /> Cerrar sesión
            </span>
          </button>
        </div>
      </aside>

      <main className="main-content">
        {isAdmin && tab === 'dashboard' && (
          <Dashboard
            onGoToLowStock={() => {
              setFilterLowStock(true);
              setTab('inventory');
            }}
          />
        )}
        {tab === 'pos' && <POS onStockChanged={refreshAlerts} />}
        {tab === 'inventory' && (
          <Inventory
            user={user}
            initialLowStockOnly={filterLowStock}
            onStockChanged={refreshAlerts}
          />
        )}
        {isAdmin && tab === 'movements' && <Movements />}
        {tab === 'reports' && <Reports user={user} />}
      </main>
    </div>
  );
}
