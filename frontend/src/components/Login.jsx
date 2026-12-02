import React, { useState } from 'react';
import { Package, Lock } from 'lucide-react';
import { apiRequest, setToken } from '../api';

export default function Login({ onLoginSuccess }) {
  const [email, setEmail] = useState('admin@ferreteria.com');
  const [password, setPassword] = useState('admin123');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  async function doLogin(e, customEmail, customPassword) {
    if (e) e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data = await apiRequest('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({
          email: customEmail ?? email,
          password: customPassword ?? password,
        }),
      });
      setToken(data.token);
      onLoginSuccess(data.user);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
          <Package size={28} color="#1b365d" />
          <h1 style={{ fontSize: '1.4rem', color: '#1b365d' }}>StockPyME</h1>
        </div>
        <p className="page-subtitle" style={{ marginBottom: 20 }}>
          Sistema de Inventario y Punto de Venta — Ferretería El Progreso
        </p>

        {error && <div className="error-msg">{error}</div>}

        <form onSubmit={doLogin} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="form-field">
            <label>Correo electrónico</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>
          <div className="form-field">
            <label>Contraseña</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <button className="btn btn-primary" type="submit" disabled={loading} style={{ justifyContent: 'center', marginTop: 4 }}>
            <Lock size={16} />
            {loading ? 'Ingresando...' : 'Iniciar sesión'}
          </button>
        </form>

        <div className="demo-box">
          <div style={{ fontSize: '0.78rem', color: '#64748b', fontWeight: 600 }}>
            Acceso rápido de demostración (2 roles):
          </div>
          <div className="demo-btns">
            <button
              className="btn btn-secondary btn-sm"
              type="button"
              style={{ justifyContent: 'center' }}
              onClick={() => doLogin(null, 'admin@ferreteria.com', 'admin123')}
            >
              Entrar como Admin
            </button>
            <button
              className="btn btn-secondary btn-sm"
              type="button"
              style={{ justifyContent: 'center' }}
              onClick={() => doLogin(null, 'vendedor@ferreteria.com', 'vendedor123')}
            >
              Entrar como Vendedor
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
