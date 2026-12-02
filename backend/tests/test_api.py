"""Pruebas automatizadas del sistema de inventario y ventas (pytest)."""


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_login_and_role_permissions(client, admin_headers, seller_headers):
    resp_forbidden = client.post(
        "/api/products",
        headers=seller_headers,
        json={"sku": "TEST-01", "name": "Llave 12mm", "sale_price": 15000, "stock": 10},
    )
    assert resp_forbidden.status_code == 403

    resp_created = client.post(
        "/api/products",
        headers=admin_headers,
        json={
            "sku": "TEST-01",
            "name": "Llave 12mm",
            "category": "Herramientas Manuales",
            "cost_price": 8000,
            "sale_price": 15000,
            "stock": 10,
            "min_stock": 3,
        },
    )
    assert resp_created.status_code == 201
    assert resp_created.get_json()["product"]["sku"] == "TEST-01"


def test_low_stock_alerts(client, seller_headers):
    resp = client.get("/api/products/low-stock", headers=seller_headers)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] >= 4
    assert all(item["stock"] <= item["min_stock"] for item in data["alerts"])


def test_stock_movement_entry_and_exit(client, admin_headers):
    products = client.get("/api/products", headers=admin_headers).get_json()["products"]
    target = products[0]
    initial_stock = target["stock"]

    resp_in = client.post(
        "/api/inventory/movements",
        headers=admin_headers,
        json={"product_id": target["id"], "movement_type": "entrada", "quantity": 5, "reason": "Compra prueba"},
    )
    assert resp_in.status_code == 201
    assert resp_in.get_json()["product"]["stock"] == initial_stock + 5

    resp_out = client.post(
        "/api/inventory/movements",
        headers=admin_headers,
        json={"product_id": target["id"], "movement_type": "salida", "quantity": 2, "reason": "Merma"},
    )
    assert resp_out.status_code == 201
    assert resp_out.get_json()["product"]["stock"] == initial_stock + 3


def test_sale_decrements_stock_and_triggers_alert(client, seller_headers):
    products = client.get("/api/products", headers=seller_headers).get_json()["products"]
    taladro = next(p for p in products if p["sku"] == "FER-001")
    initial_stock = taladro["stock"]

    resp = client.post(
        "/api/sales",
        headers=seller_headers,
        json={
            "customer_name": "Cliente Prueba",
            "payment_method": "Efectivo",
            "items": [{"product_id": taladro["id"], "quantity": 9}],
        },
    )
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["sale"]["total_amount"] == taladro["sale_price"] * 9
    assert len(body["low_stock_alerts"]) == 1
    assert body["low_stock_alerts"][0]["stock"] == initial_stock - 9


def test_sale_rejects_insufficient_stock(client, seller_headers):
    products = client.get("/api/products", headers=seller_headers).get_json()["products"]
    agotado = next(p for p in products if p["stock"] == 0)

    resp = client.post(
        "/api/sales",
        headers=seller_headers,
        json={"items": [{"product_id": agotado["id"], "quantity": 1}]},
    )
    assert resp.status_code == 400


def test_dashboard_and_exports(client, admin_headers):
    dash = client.get("/api/reports/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    payload = dash.get_json()
    assert payload["kpis"]["total_revenue"] > 0
    assert len(payload["top_products"]) > 0

    xlsx_resp = client.get("/api/reports/export/inventory.xlsx", headers=admin_headers)
    assert xlsx_resp.status_code == 200
    assert "spreadsheetml" in xlsx_resp.content_type

    csv_resp = client.get("/api/reports/export/sales.csv", headers=admin_headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type


def test_seller_cannot_see_dashboard_or_movements(client, seller_headers):
    assert client.get("/api/reports/dashboard", headers=seller_headers).status_code == 403
    assert client.get("/api/inventory/movements", headers=seller_headers).status_code == 403


def test_seller_does_not_receive_cost_price(client, admin_headers, seller_headers):
    seller_products = client.get("/api/products", headers=seller_headers).get_json()["products"]
    assert all("cost_price" not in p for p in seller_products)
    admin_products = client.get("/api/products", headers=admin_headers).get_json()["products"]
    assert all("cost_price" in p for p in admin_products)


def test_token_in_query_string_is_rejected(client, admin_headers):
    token = admin_headers["Authorization"].split(" ", 1)[1]
    assert client.get(f"/api/products?token={token}").status_code == 401


def test_invoice_numbers_are_unique(client, seller_headers):
    products = client.get("/api/products", headers=seller_headers).get_json()["products"]
    target = next(p for p in products if p["stock"] > 3)
    numbers = set()
    for _ in range(3):
        resp = client.post(
            "/api/sales",
            headers=seller_headers,
            json={"items": [{"product_id": target["id"], "quantity": 1}]},
        )
        assert resp.status_code == 201
        numbers.add(resp.get_json()["sale"]["invoice_number"])
    assert len(numbers) == 3
