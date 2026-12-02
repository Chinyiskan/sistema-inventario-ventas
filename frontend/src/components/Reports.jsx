import React, { useEffect, useState } from 'react';
import { Download, FileSpreadsheet } from 'lucide-react';
import { apiRequest, downloadReport, formatCOP } from '../api';

export default function Reports({ user }) {
  const isAdmin = user.role === 'admin';
  const [sales, setSales] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/api/sales')
      .then((d) => setSales(d.sales))
      .catch((err) => setError(err.message));
  }, []);

  async function handleExport(path, filename) {
    setError('');
    try {
      await downloadReport(path, filename);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Historial de Ventas y Reportes</h2>
          <p className="page-subtitle">Consulta de facturas y exportación en Excel (.xlsx) y CSV</p>
        </div>
        {isAdmin && (
          <div style={{ display: 'flex', gap: 10 }}>
            <button
              className="btn btn-primary"
              onClick={() => handleExport('/api/reports/export/inventory.xlsx', 'reporte_inventario_ventas.xlsx')}
            >
              <FileSpreadsheet size={16} /> Exportar Excel (.xlsx)
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => handleExport('/api/reports/export/sales.csv', 'ventas.csv')}
            >
              <Download size={16} /> Exportar Ventas (.csv)
            </button>
          </div>
        )}
      </div>

      {error && <div className="error-msg">{error}</div>}

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Factura</th>
              <th>Fecha</th>
              <th>Cliente</th>
              <th>Vendedor</th>
              <th>Pago</th>
              <th className="num">Unidades</th>
              <th className="num">Total</th>
            </tr>
          </thead>
          <tbody>
            {sales.map((s) => (
              <tr key={s.id}>
                <td><strong>{s.invoice_number}</strong></td>
                <td>{s.created_at.slice(0, 16).replace('T', ' ')}</td>
                <td>{s.customer_name}</td>
                <td>{s.seller_name}</td>
                <td>{s.payment_method}</td>
                <td className="num">{s.items_count}</td>
                <td className="num"><strong>{formatCOP(s.total_amount)}</strong></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
