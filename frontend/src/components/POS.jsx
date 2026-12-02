import React, { useEffect, useState } from 'react';
import { ShoppingCart, CheckCircle2, AlertTriangle, Trash2 } from 'lucide-react';
import { apiRequest, formatCOP } from '../api';

export default function POS({ onStockChanged }) {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('Todas');
  const [cart, setCart] = useState([]);
  const [customerName, setCustomerName] = useState('Cliente Mostrador');
  const [paymentMethod, setPaymentMethod] = useState('Efectivo');
  const [message, setMessage] = useState('');
  const [lowAlerts, setLowAlerts] = useState([]);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function loadProducts() {
    const data = await apiRequest('/api/products');
    setProducts(data.products);
    setCategories(data.categories);
  }

  useEffect(() => {
    loadProducts().catch((err) => setError(err.message));
  }, []);

  const filtered = products.filter((p) => {
    const matchesSearch =
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      p.sku.toLowerCase().includes(search.toLowerCase());
    const matchesCat = category === 'Todas' || p.category === category;
    return matchesSearch && matchesCat;
  });

  function addToCart(product) {
    if (product.stock <= 0) return;
    setError('');
    setCart((prev) => {
      const existing = prev.find((item) => item.product.id === product.id);
      if (existing) {
        if (existing.quantity >= product.stock) return prev;
        return prev.map((item) =>
          item.product.id === product.id ? { ...item, quantity: item.quantity + 1 } : item
        );
      }
      return [...prev, { product, quantity: 1 }];
    });
  }

  function updateQty(productId, delta) {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.product.id !== productId) return item;
          const next = item.quantity + delta;
          if (next <= 0) return null;
          if (next > item.product.stock) return item;
          return { ...item, quantity: next };
        })
        .filter(Boolean)
    );
  }

  const total = cart.reduce((acc, item) => acc + item.product.sale_price * item.quantity, 0);

  async function handleCheckout() {
    if (cart.length === 0) return;
    setSubmitting(true);
    setError('');
    setMessage('');
    setLowAlerts([]);
    try {
      const res = await apiRequest('/api/sales', {
        method: 'POST',
        body: JSON.stringify({
          customer_name: customerName,
          payment_method: paymentMethod,
          items: cart.map((i) => ({ product_id: i.product.id, quantity: i.quantity })),
        }),
      });
      setMessage(`Venta ${res.sale.invoice_number} registrada por ${formatCOP(res.sale.total_amount)}. Stock descontado automáticamente.`);
      setLowAlerts(res.low_stock_alerts || []);
      setCart([]);
      await loadProducts();
      onStockChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h2>Punto de Venta (POS)</h2>
          <p className="page-subtitle">Selecciona productos, cobra y descuenta stock automáticamente</p>
        </div>
      </div>

      {error && <div className="error-msg">{error}</div>}
      {message && (
        <div className="success-msg" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <CheckCircle2 size={18} /> {message}
        </div>
      )}
      {lowAlerts.length > 0 && (
        <div className="alert-banner">
          <div className="alert-banner-left">
            <AlertTriangle size={18} />
            <span>
              <strong>Stock bajo tras esta venta:</strong>{' '}
              {lowAlerts.map((a) => `${a.name} (quedan ${a.stock})`).join(', ')}
            </span>
          </div>
        </div>
      )}

      <div className="pos-grid">
        <div className="card">
          <div className="toolbar" style={{ marginBottom: 0 }}>
            <input
              type="text"
              placeholder="Buscar por nombre o SKU..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ flex: 1, minWidth: 180 }}
            />
            <select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="Todas">Todas las categorías</option>
              {categories.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="product-cards">
            {filtered.map((p) => (
              <div
                key={p.id}
                className={`product-tile ${p.stock <= 0 ? 'disabled' : ''}`}
                onClick={() => addToCart(p)}
              >
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span className="tile-sku">{p.sku}</span>
                    <span className={`badge badge-${p.stock_status}`}>
                      {p.stock <= 0 ? 'Agotado' : `${p.stock} ${p.unit}`}
                    </span>
                  </div>
                  <div className="tile-name" style={{ marginTop: 6 }}>{p.name}</div>
                </div>
                <div className="tile-price">{formatCOP(p.sale_price)}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14 }}>
            <ShoppingCart size={20} color="#1b365d" />
            <h3 style={{ fontSize: '1.05rem', color: '#1b365d' }}>Carrito de Venta</h3>
          </div>

          {cart.length === 0 ? (
            <p className="page-subtitle" style={{ padding: '20px 0' }}>
              Haz clic en los productos de la izquierda para agregarlos a la venta.
            </p>
          ) : (
            <div style={{ marginBottom: 14 }}>
              {cart.map(({ product, quantity }) => (
                <div className="cart-item" key={product.id}>
                  <div>
                    <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{product.name}</div>
                    <div className="tile-sku">{formatCOP(product.sale_price)} c/u</div>
                  </div>
                  <div className="qty-controls">
                    <button className="qty-btn" onClick={() => updateQty(product.id, -1)}>-</button>
                    <strong style={{ minWidth: 22, textAlign: 'center' }}>{quantity}</strong>
                    <button className="qty-btn" onClick={() => updateQty(product.id, 1)}>+</button>
                    <button
                      className="qty-btn"
                      onClick={() => updateQty(product.id, -quantity)}
                      title="Quitar"
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 12 }}>
            <div className="form-field">
              <label>Cliente</label>
              <input value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
            </div>
            <div className="form-field">
              <label>Método de pago</label>
              <select value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
                <option value="Efectivo">Efectivo</option>
                <option value="Transferencia">Transferencia</option>
                <option value="Tarjeta">Tarjeta</option>
                <option value="PSE">PSE</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', margin: '18px 0 14px', paddingTop: 12, borderTop: '1px solid #e2e8f0' }}>
            <span style={{ fontWeight: 700, color: '#64748b' }}>TOTAL A COBRAR</span>
            <span style={{ fontSize: '1.45rem', fontWeight: 800, color: '#1b365d' }}>{formatCOP(total)}</span>
          </div>

          <button
            className="btn btn-success"
            style={{ width: '100%', justifyContent: 'center', padding: '11px' }}
            disabled={cart.length === 0 || submitting}
            onClick={handleCheckout}
          >
            {submitting ? 'Procesando...' : 'Registrar Venta'}
          </button>
        </div>
      </div>
    </div>
  );
}
