"""Rutas para registrar entradas/salidas de stock y consultar historial de movimientos."""

from flask import Blueprint, g, jsonify, request

from app.auth import require_auth, require_role
from app.extensions import db
from app.models import Product, StockMovement

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api/inventory")


@inventory_bp.get("/movements")
@require_role("admin")
def list_movements():
    try:
        limit = max(1, min(int(request.args.get("limit", 100)), 500))
    except (TypeError, ValueError):
        limit = 100
    movement_type = (request.args.get("type") or "").strip().lower()

    query = StockMovement.query
    if movement_type in {"entrada", "salida", "ajuste"}:
        query = query.filter(StockMovement.movement_type == movement_type)

    movements = query.order_by(StockMovement.created_at.desc(), StockMovement.id.desc()).limit(limit).all()
    return jsonify({"movements": [m.to_dict() for m in movements]}), 200


@inventory_bp.post("/movements")
@require_role("admin")
def register_movement():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    movement_type = (data.get("movement_type") or "").strip().lower()
    reason = (data.get("reason") or "").strip()

    try:
        quantity = int(data.get("quantity", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "La cantidad debe ser un número entero."}), 400

    if movement_type not in {"entrada", "salida"}:
        return jsonify({"error": "El tipo de movimiento debe ser 'entrada' o 'salida'."}), 400
    if quantity <= 0:
        return jsonify({"error": "La cantidad debe ser mayor a 0."}), 400

    product = db.session.get(Product, product_id, with_for_update=True)
    if not product or not product.active:
        return jsonify({"error": "Producto no encontrado."}), 404

    previous_stock = product.stock
    if movement_type == "salida":
        if product.stock < quantity:
            return jsonify({
                "error": f"Stock insuficiente para '{product.name}'. Disponible: {product.stock}."
            }), 400
        product.stock -= quantity
    else:
        product.stock += quantity

    movement = StockMovement(
        product_id=product.id,
        user_id=g.current_user.id,
        movement_type=movement_type,
        quantity=quantity,
        previous_stock=previous_stock,
        new_stock=product.stock,
        reason=reason or ("Reposición de proveedor" if movement_type == "entrada" else "Salida manual de inventario"),
    )
    db.session.add(movement)
    db.session.commit()

    return jsonify({
        "movement": movement.to_dict(),
        "product": product.to_dict(),
    }), 201
