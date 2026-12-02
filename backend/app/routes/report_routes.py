"""Dashboard analítico y exportación de reportes en Excel (.xlsx) y CSV."""

import csv
import io
from datetime import datetime, timedelta
from flask import Blueprint, Response, jsonify, send_file
from sqlalchemy import func
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

from app.auth import require_auth, require_role
from app.extensions import db
from app.models import Product, Sale, SaleItem

report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@report_bp.get("/dashboard")
@require_role("admin")
def dashboard_metrics():
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=6)

    total_sales_revenue = db.session.query(func.coalesce(func.sum(Sale.total_amount), 0.0)).scalar()
    today_revenue = (
        db.session.query(func.coalesce(func.sum(Sale.total_amount), 0.0))
        .filter(Sale.created_at >= today_start)
        .scalar()
    )
    total_sales_count = db.session.query(func.count(Sale.id)).scalar()

    active_products = Product.query.filter_by(active=True).all()
    low_stock_products = [p.to_dict() for p in active_products if p.stock <= p.min_stock]
    low_stock_products.sort(key=lambda x: (x["stock"], x["name"]))
    inventory_value = sum(p.stock * p.cost_price for p in active_products)

    # Top 6 productos más vendidos (por unidades y por ingresos)
    top_rows = (
        db.session.query(
            SaleItem.product_name,
            func.sum(SaleItem.quantity).label("units_sold"),
            func.sum(SaleItem.subtotal).label("revenue"),
        )
        .group_by(SaleItem.product_name)
        .order_by(func.sum(SaleItem.subtotal).desc())
        .limit(6)
        .all()
    )
    top_products = [
        {
            "product_name": r.product_name,
            "units_sold": int(r.units_sold),
            "revenue": round(float(r.revenue), 2),
        }
        for r in top_rows
    ]

    # Ingresos por categoría
    cat_rows = (
        db.session.query(
            Product.category,
            func.sum(SaleItem.subtotal).label("revenue"),
            func.sum(SaleItem.quantity).label("units_sold"),
        )
        .join(Product, SaleItem.product_id == Product.id)
        .group_by(Product.category)
        .order_by(func.sum(SaleItem.subtotal).desc())
        .all()
    )
    sales_by_category = [
        {
            "category": r.category,
            "revenue": round(float(r.revenue), 2),
            "units_sold": int(r.units_sold),
        }
        for r in cat_rows
    ]

    # Ventas últimos 7 días
    recent_sales_7d = Sale.query.filter(Sale.created_at >= week_start).all()
    daily_map = {}
    for offset in range(7):
        day = (week_start + timedelta(days=offset)).strftime("%Y-%m-%d")
        daily_map[day] = 0.0
    for s in recent_sales_7d:
        day_key = s.created_at.strftime("%Y-%m-%d")
        if day_key in daily_map:
            daily_map[day_key] += float(s.total_amount)
    daily_sales = [{"date": k, "revenue": round(v, 2)} for k, v in daily_map.items()]

    latest_sales = Sale.query.order_by(Sale.created_at.desc()).limit(5).all()

    return jsonify({
        "kpis": {
            "total_revenue": round(float(total_sales_revenue), 2),
            "today_revenue": round(float(today_revenue), 2),
            "total_sales_count": int(total_sales_count),
            "total_products": len(active_products),
            "low_stock_count": len(low_stock_products),
            "inventory_value": round(float(inventory_value), 2),
        },
        "top_products": top_products,
        "sales_by_category": sales_by_category,
        "daily_sales": daily_sales,
        "low_stock_alerts": low_stock_products,
        "recent_sales": [s.to_dict() for s in latest_sales],
    }), 200


@report_bp.get("/export/inventory.xlsx")
@require_role("admin")
def export_inventory_excel():
    """Exporta el inventario actual y el historial de ventas en un libro Excel estilizado."""
    wb = openpyxl.Workbook()
    header_fill = PatternFill("solid", fgColor="1B365D")
    header_font = Font(bold=True, color="FFFFFF")
    low_fill = PatternFill("solid", fgColor="FADBD8")

    # Pestaña 1: Inventario Actual
    ws = wb.active
    ws.title = "Inventario Actual"
    headers = ["SKU", "Producto", "Categoría", "Unidad", "Costo", "Precio Venta", "Stock Actual", "Stock Mínimo", "Estado"]
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    products = Product.query.filter_by(active=True).order_by(Product.category, Product.name).all()
    for row_idx, p in enumerate(products, start=2):
        ws.append([p.sku, p.name, p.category, p.unit, p.cost_price, p.sale_price, p.stock, p.min_stock, p.stock_status.upper()])
        ws.cell(row=row_idx, column=5).number_format = '"$"#,##0'
        ws.cell(row=row_idx, column=6).number_format = '"$"#,##0'
        if p.stock <= p.min_stock:
            for c in range(1, len(headers) + 1):
                ws.cell(row=row_idx, column=c).fill = low_fill

    # Pestaña 2: Historial de Ventas
    ws_sales = wb.create_sheet("Historial de Ventas")
    sale_headers = ["Factura", "Fecha", "Vendedor", "Cliente", "Método Pago", "Ítems", "Total"]
    ws_sales.append(sale_headers)
    for col_idx in range(1, len(sale_headers) + 1):
        cell = ws_sales.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    for r_idx, s in enumerate(sales, start=2):
        ws_sales.append([
            s.invoice_number,
            s.created_at.strftime("%Y-%m-%d %H:%M"),
            s.user.name if s.user else "",
            s.customer_name,
            s.payment_method,
            sum(i.quantity for i in s.items),
            s.total_amount,
        ])
        ws_sales.cell(row=r_idx, column=7).number_format = '"$"#,##0'

    for sheet in (ws, ws_sales):
        for col in sheet.columns:
            max_len = max(len(str(c.value or "")) for c in col)
            sheet.column_dimensions[col[0].column_letter].width = min(max_len + 4, 34)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"reporte_inventario_ventas_{datetime.now().strftime('%Y%m%d')}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@report_bp.get("/export/sales.csv")
@require_role("admin")
def export_sales_csv():
    """Exporta todas las ventas en formato CSV compatible con Excel."""
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Factura", "Fecha", "Vendedor", "Cliente", "Metodo_Pago", "Unidades", "Total_COP"])

    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    for s in sales:
        writer.writerow([
            s.invoice_number,
            s.created_at.strftime("%Y-%m-%d %H:%M"),
            s.user.name if s.user else "",
            s.customer_name,
            s.payment_method,
            sum(i.quantity for i in s.items),
            f"{s.total_amount:.2f}",
        ])

    return Response(
        output.getvalue().encode("utf-8-sig"),
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=ventas_{datetime.now().strftime('%Y%m%d')}.csv"
        },
    )
