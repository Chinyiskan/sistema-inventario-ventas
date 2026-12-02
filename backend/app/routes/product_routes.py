"""CRUD de productos y consulta de alertas de stock bajo."""

from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_

from app.auth import require_auth, require_role
from app.extensions import db
from app.models import Product, StockMovement

product_bp = Blueprint("products", __name__, url_prefix="/api/products")


def _is_admin() -> bool:
    return g.current_user.role == "admin"


@product_bp.get("")
@require_auth
def list_products():
    search = (request.args.get("search") or "").strip()
    category = (request.args.get("category") or "").strip()
    only_low = request.args.get("low_stock", "").lower() in {"1", "true", "yes"}

    query = Product.query.filter_by(active=True)

    if search:
        like_term = f"%{search}%"
        query = query.filter(or_(Product.name.ilike(like_term), Product.sku.ilike(like_term)))
    if category and category.lower() != "todas":
        query = query.filter(Product.category == category)
    if only_low:
        query = query.filter(Product.stock <= Product.min_stock)

    products = query.order_by(Product.name.asc()).all()
    categories = [
        row[0]
        for row in db.session.query(Product.category).filter_by(active=True).distinct().order_by(Product.category).all()
    ]
    return jsonify({
        "products": [p.to_dict(include_cost=_is_admin()) for p in products],
        "categories": categories,
    }), 200


@product_bp.get("/low-stock")
@require_auth
def low_stock_alerts():
    products = (
        Product.query.filter(Product.active.is_(True), Product.stock <= Product.min_stock)
        .order_by(Product.stock.asc(), Product.name.asc())
        .all()
    )
    return jsonify({
        "count": len(products),
        "alerts": [p.to_dict(include_cost=_is_admin()) for p in products],
    }), 200


@product_bp.post("")
@require_role("admin")
def create_product():
    data = request.get_json(silent=True) or {}
    sku = (data.get("sku") or "").strip().upper()
    name = (data.get("name") or "").strip()
    category = (data.get("category") or "General").strip()
    unit = (data.get("unit") or "Unidad").strip()

    try:
        cost_price = float(data.get("cost_price", 0))
        sale_price = float(data.get("sale_price", 0))
        stock = int(data.get("stock", 0))
        min_stock = int(data.get("min_stock", 5))
    except (TypeError, ValueError):
        return jsonify({"error": "Precios y cantidades deben ser valores numéricos válidos."}), 400

    if not sku or not name:
        return jsonify({"error": "SKU y nombre del producto son obligatorios."}), 400
    if sale_price <= 0 or cost_price < 0 or stock < 0 or min_stock < 0:
        return jsonify({"error": "Verifica que los precios y el stock no sean negativos."}), 400
    if Product.query.filter_by(sku=sku).first():
        return jsonify({"error": f"Ya existe un producto con el SKU '{sku}'."}), 409

    product = Product(
        sku=sku,
        name=name,
        category=category,
        unit=unit,
        cost_price=cost_price,
        sale_price=sale_price,
        stock=stock,
        min_stock=min_stock,
    )
    db.session.add(product)
    db.session.flush()

    if stock > 0:
        db.session.add(StockMovement(
            product_id=product.id,
            user_id=g.current_user.id,
            movement_type="entrada",
            quantity=stock,
            previous_stock=0,
            new_stock=stock,
            reason="Inventario inicial al crear producto",
        ))

    db.session.commit()
    return jsonify({"product": product.to_dict()}), 201


@product_bp.put("/<int:product_id>")
@require_role("admin")
def update_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product or not product.active:
        return jsonify({"error": "Producto no encontrado."}), 404

    data = request.get_json(silent=True) or {}
    if "sku" in data:
        new_sku = str(data["sku"]).strip().upper()
        existing = Product.query.filter(Product.sku == new_sku, Product.id != product.id).first()
        if existing:
            return jsonify({"error": f"El SKU '{new_sku}' ya está en uso."}), 409
        product.sku = new_sku

    for field in ("name", "category", "unit"):
        if field in data and str(data[field]).strip():
            setattr(product, field, str(data[field]).strip())

    try:
        if "cost_price" in data:
            product.cost_price = float(data["cost_price"])
        if "sale_price" in data:
            sale_price = float(data["sale_price"])
            if sale_price <= 0:
                return jsonify({"error": "El precio de venta debe ser mayor a 0."}), 400
            product.sale_price = sale_price
        if "min_stock" in data:
            min_stock = int(data["min_stock"])
            if min_stock < 0:
                return jsonify({"error": "El stock mínimo no puede ser negativo."}), 400
            product.min_stock = min_stock
    except (TypeError, ValueError):
        return jsonify({"error": "Valores numéricos inválidos."}), 400

    db.session.commit()
    return jsonify({"product": product.to_dict()}), 200


@product_bp.delete("/<int:product_id>")
@require_role("admin")
def delete_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product or not product.active:
        return jsonify({"error": "Producto no encontrado."}), 404

    product.active = False
    db.session.commit()
    return jsonify({"message": "Producto desactivado correctamente."}), 200
