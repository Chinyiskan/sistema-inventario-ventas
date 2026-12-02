"""Rutas de punto de venta (POS): registrar ventas con descuento automático de stock."""

import uuid
from datetime import datetime
from flask import Blueprint, g, jsonify, request

from app.auth import require_auth
from app.extensions import db
from app.models import Product, Sale, SaleItem, StockMovement

sale_bp = Blueprint("sales", __name__, url_prefix="/api/sales")


def _invoice_number(sale_id: int) -> str:
    return f"VTA-{datetime.now().strftime('%Y%m')}-{sale_id:04d}"


def _safe_limit(default: int = 100, maximum: int = 500) -> int:
    try:
        return max(1, min(int(request.args.get("limit", default)), maximum))
    except (TypeError, ValueError):
        return default


@sale_bp.get("")
@require_auth
def list_sales():
    limit = _safe_limit()
    query = Sale.query
    # Los vendedores ven sus propias ventas; el admin ve todas
    if g.current_user.role != "admin":
        query = query.filter(Sale.user_id == g.current_user.id)

    sales = query.order_by(Sale.created_at.desc(), Sale.id.desc()).limit(limit).all()
    return jsonify({"sales": [s.to_dict() for s in sales]}), 200


@sale_bp.post("")
@require_auth
def create_sale():
    data = request.get_json(silent=True) or {}
    items_payload = data.get("items") or []
    customer_name = (data.get("customer_name") or "Cliente Mostrador").strip()
    payment_method = (data.get("payment_method") or "Efectivo").strip()

    if not isinstance(items_payload, list) or len(items_payload) == 0:
        return jsonify({"error": "Debes agregar al menos un producto al carrito."}), 400

    # Agrupar cantidades si el mismo producto viene repetido
    qty_by_product: dict[int, int] = {}
    for entry in items_payload:
        try:
            pid = int(entry.get("product_id"))
            qty = int(entry.get("quantity", 0))
        except (TypeError, ValueError):
            return jsonify({"error": "Formato inválido en los ítems de la venta."}), 400
        if qty <= 0:
            return jsonify({"error": "La cantidad de cada producto debe ser mayor a 0."}), 400
        qty_by_product[pid] = qty_by_product.get(pid, 0) + qty

    sale = Sale(
        invoice_number=f"TMP-{uuid.uuid4().hex}",
        user_id=g.current_user.id,
        customer_name=customer_name or "Cliente Mostrador",
        payment_method=payment_method or "Efectivo",
        total_amount=0.0,
    )
    db.session.add(sale)
    db.session.flush()
    sale.invoice_number = _invoice_number(sale.id)

    total_amount = 0.0
    low_stock_triggered = []

    for pid, qty in qty_by_product.items():
        product = db.session.get(Product, pid, with_for_update=True)
        if not product or not product.active:
            db.session.rollback()
            return jsonify({"error": f"Producto con ID {pid} no encontrado."}), 404

        if product.stock < qty:
            db.session.rollback()
            return jsonify({
                "error": f"Stock insuficiente para '{product.name}'. Disponible: {product.stock}, solicitado: {qty}."
            }), 400

        previous_stock = product.stock
        product.stock -= qty
        subtotal = round(product.sale_price * qty, 2)
        total_amount += subtotal

        db.session.add(SaleItem(
            sale_id=sale.id,
            product_id=product.id,
            product_name=product.name,
            quantity=qty,
            unit_price=product.sale_price,
            subtotal=subtotal,
        ))
        db.session.add(StockMovement(
            product_id=product.id,
            user_id=g.current_user.id,
            movement_type="salida",
            quantity=qty,
            previous_stock=previous_stock,
            new_stock=product.stock,
            reason=f"Venta {sale.invoice_number}",
        ))

        if product.stock <= product.min_stock:
            low_stock_triggered.append(product.to_dict(include_cost=g.current_user.role == "admin"))

    sale.total_amount = round(total_amount, 2)
    db.session.commit()

    return jsonify({
        "sale": sale.to_dict(),
        "low_stock_alerts": low_stock_triggered,
    }), 201
