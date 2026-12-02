import React, { useEffect, useState } from 'react';
import { apiRequest } from '../api';

export default function Movements() {
  const [movements, setMovements] = useState([]);
  const [filter, setFilter] = useState('');

  useEffect(() => {
    const q = filter ? `?type=${filter}` : '';
    apiRequest(`/api/inventory/movements${q}`).then((d) => setMovements(d.movements));
  }, [filter]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Historial de Entradas y Salidas</h2>
          <p className="page-subtitle">Trazabilidad completa de cada movimiento de inventario</p>
        </div>
        <select value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="">Todos los movimientos</option>
          <option value="entrada">Solo Entradas</option>
          <option value="salida">Solo Salidas</option>
        </select>
      </div>

      <div className="card table-wrap">
        <table>
          <thead>
            <tr>
              <th>Fecha</th>
              <th>Producto</th>
              <th>Tipo</th>
              <th className="num">Cantidad</th>
              <th className="num">Stock Anterior</th>
              <th className="num">Stock Nuevo</th>
              <th>Responsable</th>
              <th>Motivo</th>
            </tr>
          </thead>
          <tbody>
            {movements.map((m) => (
              <tr key={m.id}>
                <td>{m.created_at.slice(0, 16).replace('T', ' ')}</td>
                <td><strong>{m.product_name}</strong><div className="tile-sku">{m.product_sku}</div></td>
                <td><span className={`badge badge-${m.movement_type}`}>{m.movement_type}</span></td>
                <td className="num"><strong>{m.movement_type === 'entrada' ? `+${m.quantity}` : `-${m.quantity}`}</strong></td>
                <td className="num">{m.previous_stock}</td>
                <td className="num"><strong>{m.new_stock}</strong></td>
                <td>{m.user_name}</td>
                <td>{m.reason}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
