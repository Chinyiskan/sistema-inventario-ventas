"""Datos iniciales realistas para demostración (Ferretería El Progreso)."""

from datetime import datetime, timedelta
from app.extensions import db
from app.models import Product, Sale, SaleItem, StockMovement, User


def seed_database() -> None:
    if User.query.first() is not None:
        return

    admin = User(name="Carlos Mendoza (Admin)", email="admin@ferreteria.com", role="admin")
    admin.set_password("admin123")

    seller = User(name="Laura Ramírez (Vendedora)", email="vendedor@ferreteria.com", role="vendedor")
    seller.set_password("vendedor123")

    db.session.add_all([admin, seller])
    db.session.flush()

    sample_products = [
        ("FER-001", "Taladro Percutor 650W", "Herramientas Eléctricas", "Unidad", 145000, 215000, 12, 4),
        ("FER-002", "Juego Destornilladores x6", "Herramientas Manuales", "Juego", 22000, 38000, 24, 8),
        ("FER-003", "Cemento Gris 50kg", "Construcción", "Bulto", 26500, 34000, 3, 10),         # STOCK BAJO
        ("FER-004", "Pintura Vinilo Blanco Galón", "Pinturas", "Galón", 38000, 56000, 18, 6),
        ("FER-005", "Disco de Corte Metal 4.5 pulg.", "Consumibles", "Unidad", 3200, 6500, 4, 15),   # STOCK BAJO
        ("FER-006", "Martillo Carpintero 16oz", "Herramientas Manuales", "Unidad", 18000, 32000, 16, 5),
        ("FER-007", "Tubo PVC Presión 1/2 pulg. 6m", "Plomería", "Tubo", 11500, 18500, 0, 10),       # AGOTADO
        ("FER-008", "Cinta Métrica 5m Profesional", "Herramientas Manuales", "Unidad", 9500, 17500, 20, 6),
        ("FER-009", "Cable Eléctrico #12 Rollo 100m", "Electricidad", "Rollo", 125000, 178000, 2, 5), # STOCK BAJO
        ("FER-010", "Brocha Cerda Natural 3 pulg.", "Pinturas", "Unidad", 5500, 11000, 35, 10),
        ("FER-011", "Llave Inglesa Ajustable 10 pulg.", "Herramientas Manuales", "Unidad", 24000, 42000, 11, 4),
        ("FER-012", "Silicona Selladora Transparente", "Consumibles", "Tubo", 8200, 15000, 5, 8),     # STOCK BAJO
        ("FER-013", "Guantes de Nitrilo Seguridad", "Seguridad Industrial", "Par", 6000, 12500, 42, 12),
        ("FER-014", "Candado Anticizalla 60mm", "Cerrajería", "Unidad", 28000, 48000, 14, 5),
    ]

    products_by_sku = {}
    for sku, name, cat, unit, cost, price, stock, min_s in sample_products:
        p = Product(
            sku=sku, name=name, category=cat, unit=unit,
            cost_price=cost, sale_price=price, stock=stock, min_stock=min_s,
        )
        db.session.add(p)
        products_by_sku[sku] = p
    db.session.flush()

    now = datetime.utcnow()

    for sku in ("FER-001", "FER-003", "FER-004", "FER-009"):
        p = products_by_sku[sku]
        db.session.add(StockMovement(
            product_id=p.id,
            user_id=admin.id,
            movement_type="entrada",
            quantity=p.stock + 6,
            previous_stock=0,
            new_stock=p.stock + 6,
            reason="Compra a proveedor principal",
            created_at=now - timedelta(days=7),
        ))

    demo_sales = [
        (6, seller, "Constructora Andina", "Transferencia", [("FER-003", 8), ("FER-001", 2)]),
        (5, admin, "Cliente Mostrador", "Efectivo", [("FER-004", 3), ("FER-010", 4)]),
        (4, seller, "Taller Mecánico Norte", "Tarjeta", [("FER-005", 12), ("FER-013", 6), ("FER-011", 2)]),
        (3, seller, "Pedro Castillo", "Efectivo", [("FER-009", 2), ("FER-002", 2)]),
        (2, admin, "Remodelaciones Ruiz", "Transferencia", [("FER-004", 5), ("FER-012", 4), ("FER-010", 5)]),
        (1, seller, "Cliente Mostrador", "Efectivo", [("FER-001", 1), ("FER-006", 2), ("FER-008", 2)]),
        (0, seller, "Eléctricos del Sur", "PSE", [("FER-009", 1), ("FER-014", 3), ("FER-013", 4)]),
        (0, admin, "Cliente Mostrador", "Efectivo", [("FER-003", 4), ("FER-005", 6)]),
    ]

    for idx, (days_ago, user_obj, customer, payment, items) in enumerate(demo_sales, start=1):
        sale_dt = now - timedelta(days=days_ago, hours=idx % 5)
        inv = f"VTA-{sale_dt.strftime('%Y%m')}-{idx:04d}"
        sale = Sale(
            invoice_number=inv,
            user_id=user_obj.id,
            customer_name=customer,
            payment_method=payment,
            total_amount=0.0,
            created_at=sale_dt,
        )
        db.session.add(sale)
        db.session.flush()

        total = 0.0
        for sku, qty in items:
            p = products_by_sku[sku]
            subtotal = p.sale_price * qty
            total += subtotal
            db.session.add(SaleItem(
                sale_id=sale.id,
                product_id=p.id,
                product_name=p.name,
                quantity=qty,
                unit_price=p.sale_price,
                subtotal=subtotal,
            ))
            db.session.add(StockMovement(
                product_id=p.id,
                user_id=user_obj.id,
                movement_type="salida",
                quantity=qty,
                previous_stock=p.stock + qty,
                new_stock=p.stock,
                reason=f"Venta {inv}",
                created_at=sale_dt,
            ))
        sale.total_amount = total

    db.session.commit()
