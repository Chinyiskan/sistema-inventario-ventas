import React, { useEffect, useState } from 'react';
import { Plus, ArrowUpDown, Edit2 } from 'lucide-react';
import { apiRequest, formatCOP } from '../api';

const EMPTY_FORM = {
  sku: '', name: '', category: 'Herramientas Manuales', unit: 'Unidad',
  cost_price: '', sale_price: '', stock: 0, min_stock: 5,
};

export default function Inventory({ user, initialLowStockOnly, onStockChanged }) {
  const isAdmin = user.role === 'admin';
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('Todas');
  const [onlyLow, setOnlyLow] = useState(Boolean(initialLowStockOnly));
  const [error, setError] = useState('');

  const [productModal, setProductModal] = useState(null); // null | { mode: 'create'|'edit', form }
  const [moveModal, setMoveModal] = useState(null);       // null | { product, movement_type, quantity, reason }

  async function loadProducts() {
    const params = new URLSearchParams();
    if (search) params.set('search', search);
    if (category !== 'Todas') params.set('category', category);
    if (onlyLow) params.set('low_stock', 'true');
    const data = await apiRequest(`/api/products?${params.toString()}`);
    setProducts(data.products);
    setCategories(data.categories);
  }

  useEffect(() => {
    setOnlyLow(Boolean(initialLowStockOnly));
  }, [initialLowStockOnly]);

  useEffect(() => {
    loadProducts().catch((err) => setError(err.message));
  }, [search, category, onlyLow]);

  async function saveProduct(e) {
    e.preventDefault();
    setError('');
    try {
      const { mode, form, id } = productModal;
      if (mode === 'create') {
        await apiRequest('/api/products', { method: 'POST', body: JSON.stringify(form) });
      } else {
        await apiRequest(`/api/products/${id}`, { method: 'PUT', body: JSON.stringify(form) });
      }
      setProductModal(null);
      await loadProducts();
      onStockChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  async function saveMovement(e) {
    e.preventDefault();
    setError('');
    try {
      await apiRequest('/api/inventory/movements', {
        method: 'POST',
        body: JSON.stringify({
          product_id: moveModal.product.id,
          movement_type: moveModal.movement_type,
          quantity: Number(moveModal.quantity),
          reason: moveModal.reason,
        }),
      });
      setMoveModal(null);
      await loadProducts();
      onStockChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Gestión de Inventario</h2>
          <p className="page-subtitle">Control de productos, precios, stock mínimo y reposiciones</p>
        </div>
        {isAdmin && (
          <button
            className="btn btn-primary"
            onClick={() => setProductModal({ mode: 'create', form: { ...EMPTY_FORM } })}
          >
            <Plus size={16} /> Nuevo Producto
          </button>
        )}
      </div>

      {error && <div className="error-msg">{error}</div>}

      <div className="card">
        <div className="toolbar">
          <input
            type="text"
            placeholder="Buscar producto o SKU..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ flex: 1, minWidth: 200 }}
          />
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="Todas">Todas las categorías</option>
            {categories.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <label style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.86rem', cursor: 'pointer' }}>
            <input type="checkbox" checked={onlyLow} onChange={(e) => setOnlyLow(e.target.checked)} />
            Solo stock bajo / agotado
          </label>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>SKU</th>
                <th>Producto</th>
                <th>Categoría</th>
                <th className="num">Precio Venta</th>
                <th className="num">Stock</th>
                <th className="num">Mínimo</th>
                <th>Estado</th>
                {isAdmin && <th>Acciones</th>}
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id}>
                  <td><strong>{p.sku}</strong></td>
                  <td>{p.name}</td>
                  <td>{p.category}</td>
                  <td className="num">{formatCOP(p.sale_price)}</td>
                  <td className="num"><strong>{p.stock}</strong> {p.unit}</td>
                  <td className="num">{p.min_stock}</td>
                  <td><span className={`badge badge-${p.stock_status}`}>{p.stock_status}</span></td>
                  {isAdmin && (
                    <td>
                      <div style={{ display: 'flex', gap: 6 }}>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => setMoveModal({ product: p, movement_type: 'entrada', quantity: 10, reason: 'Reposición de proveedor' })}
                        >
                          <ArrowUpDown size={13} /> Stock
                        </button>
                        <button
                          className="btn btn-secondary btn-sm"
                          onClick={() => setProductModal({ mode: 'edit', id: p.id, form: { ...p } })}
                        >
                          <Edit2 size={13} />
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {productModal && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <div className="modal-header">
              <h3>{productModal.mode === 'create' ? 'Nuevo Producto' : 'Editar Producto'}</h3>
            </div>
            <form onSubmit={saveProduct}>
              <div className="form-grid">
                <div className="form-field">
                  <label>SKU</label>
                  <input required value={productModal.form.sku} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, sku: e.target.value } })} />
                </div>
                <div className="form-field">
                  <label>Categoría</label>
                  <input required value={productModal.form.category} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, category: e.target.value } })} />
                </div>
                <div className="form-field full">
                  <label>Nombre del Producto</label>
                  <input required value={productModal.form.name} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, name: e.target.value } })} />
                </div>
                <div className="form-field">
                  <label>Precio Costo (COP)</label>
                  <input type="number" required value={productModal.form.cost_price} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, cost_price: e.target.value } })} />
                </div>
                <div className="form-field">
                  <label>Precio Venta (COP)</label>
                  <input type="number" required value={productModal.form.sale_price} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, sale_price: e.target.value } })} />
                </div>
                {productModal.mode === 'create' && (
                  <div className="form-field">
                    <label>Stock Inicial</label>
                    <input type="number" required value={productModal.form.stock} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, stock: e.target.value } })} />
                  </div>
                )}
                <div className="form-field">
                  <label>Stock Mínimo (Alerta)</label>
                  <input type="number" required value={productModal.form.min_stock} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, min_stock: e.target.value } })} />
                </div>
                <div className="form-field">
                  <label>Unidad</label>
                  <input required value={productModal.form.unit} onChange={(e) => setProductModal({ ...productModal, form: { ...productModal.form, unit: e.target.value } })} />
                </div>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setProductModal(null)}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Guardar</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {moveModal && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <div className="modal-header">
              <h3>Movimiento de Stock — {moveModal.product.name}</h3>
            </div>
            <p className="page-subtitle" style={{ marginBottom: 14 }}>
              Stock actual: <strong>{moveModal.product.stock} {moveModal.product.unit}</strong>
            </p>
            <form onSubmit={saveMovement}>
              <div className="form-grid">
                <div className="form-field">
                  <label>Tipo de Movimiento</label>
                  <select
                    value={moveModal.movement_type}
                    onChange={(e) => setMoveModal({ ...moveModal, movement_type: e.target.value })}
                  >
                    <option value="entrada">Entrada (Compra / Reposición)</option>
                    <option value="salida">Salida (Ajuste / Merma)</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>Cantidad</label>
                  <input
                    type="number"
                    min="1"
                    required
                    value={moveModal.quantity}
                    onChange={(e) => setMoveModal({ ...moveModal, quantity: e.target.value })}
                  />
                </div>
                <div className="form-field full">
                  <label>Motivo / Referencia</label>
                  <input
                    required
                    value={moveModal.reason}
                    onChange={(e) => setMoveModal({ ...moveModal, reason: e.target.value })}
                  />
                </div>
              </div>
              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={() => setMoveModal(null)}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Confirmar Movimiento</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
