import React, { useEffect, useState } from 'react';
import { AlertTriangle, TrendingUp, ArrowRight } from 'lucide-react';
import { apiRequest, formatCOP } from '../api';

export default function Dashboard({ onGoToLowStock }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/api/reports/dashboard')
      .then(setData)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="error-msg">{error}</div>;
  if (!data) return <div className="card">Cargando métricas del negocio...</div>;

  const { kpis, top_products, daily_sales, low_stock_alerts, recent_sales } = data;
  const maxTopRev = Math.max(...top_products.map((p) => p.revenue), 1);
  const maxDaily = Math.max(...daily_sales.map((d) => d.revenue), 1);

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Dashboard Ejecutivo</h2>
          <p className="page-subtitle">Resumen en tiempo real de ventas, inventario y alertas de reposición</p>
        </div>
      </div>

      {kpis.low_stock_count > 0 && (
        <div className="alert-banner">
          <div className="alert-banner-left">
            <AlertTriangle size={20} />
            <span>
              <strong>Alerta de Stock Bajo:</strong> Hay <strong>{kpis.low_stock_count} productos</strong> por debajo del stock mínimo o agotados.
            </span>
          </div>
          <button className="btn btn-danger btn-sm" onClick={onGoToLowStock}>
            Ver productos <ArrowRight size={14} />
          </button>
        </div>
      )}

      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">Ingresos Totales</span>
          <span className="kpi-value">{formatCOP(kpis.total_revenue)}</span>
          <span className="page-subtitle">{kpis.total_sales_count} ventas registradas</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Ventas de Hoy</span>
          <span className="kpi-value">{formatCOP(kpis.today_revenue)}</span>
          <span className="page-subtitle">Actualizado al instante</span>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Valor en Inventario</span>
          <span className="kpi-value">{formatCOP(kpis.inventory_value)}</span>
          <span className="page-subtitle">{kpis.total_products} productos activos</span>
        </div>
        <div className="kpi-card alert-card">
          <span className="kpi-label">Alertas de Stock</span>
          <span className="kpi-value">{kpis.low_stock_count}</span>
          <span className="page-subtitle">Requieren reposición</span>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
            <TrendingUp size={18} color="#1b365d" />
            <h3 style={{ fontSize: '1rem', color: '#1b365d' }}>Productos Más Vendidos</h3>
          </div>
          <div className="bar-list">
            {top_products.map((item) => (
              <div key={item.product_name}>
                <div className="bar-row-top">
                  <span><strong>{item.product_name}</strong> ({item.units_sold} uds.)</span>
                  <span>{formatCOP(item.revenue)}</span>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill"
                    style={{ width: `${Math.max((item.revenue / maxTopRev) * 100, 4)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 style={{ fontSize: '1rem', color: '#1b365d', marginBottom: 4 }}>Ventas Últimos 7 Días</h3>
          <div className="daily-chart">
            {daily_sales.map((d) => (
              <div className="daily-col" key={d.date}>
                <span className="daily-val">{d.revenue > 0 ? `$${Math.round(d.revenue / 1000)}k` : '$0'}</span>
                <div
                  className="daily-bar"
                  style={{ height: `${Math.max((d.revenue / maxDaily) * 100, 3)}%` }}
                  title={`${d.date}: ${formatCOP(d.revenue)}`}
                />
                <span className="daily-label">{d.date.slice(5)}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <h3 style={{ fontSize: '1rem', color: '#991b1b', marginBottom: 12 }}>
            Productos con Stock Bajo / Agotados
          </h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Producto</th>
                  <th className="num">Stock</th>
                  <th className="num">Mínimo</th>
                  <th>Estado</th>
                </tr>
              </thead>
              <tbody>
                {low_stock_alerts.map((p) => (
                  <tr key={p.id}>
                    <td><strong>{p.name}</strong><div className="tile-sku">{p.sku}</div></td>
                    <td className="num"><strong>{p.stock}</strong></td>
                    <td className="num">{p.min_stock}</td>
                    <td><span className={`badge badge-${p.stock_status}`}>{p.stock_status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <h3 style={{ fontSize: '1rem', color: '#1b365d', marginBottom: 12 }}>Últimas Ventas</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Factura</th>
                  <th>Cliente</th>
                  <th>Pago</th>
                  <th className="num">Total</th>
                </tr>
              </thead>
              <tbody>
                {recent_sales.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.invoice_number}</strong></td>
                    <td>{s.customer_name}</td>
                    <td>{s.payment_method}</td>
                    <td className="num"><strong>{formatCOP(s.total_amount)}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
