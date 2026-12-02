# StockPyME: inventario y ventas para negocios pequeños

[![Pruebas](https://github.com/Chinyiskan/sistema-inventario-ventas/actions/workflows/tests.yml/badge.svg)](https://github.com/Chinyiskan/sistema-inventario-ventas/actions/workflows/tests.yml)

Aplicación web para tiendas, ferreterías y otros comercios que llevan el inventario en un cuaderno o en un Excel. Tiene punto de venta, control de stock con alertas de reposición, historial de movimientos y un panel con los números del negocio.

> Proyecto de demostración. Los productos, ventas y usuarios son datos de ejemplo de una ferretería ficticia.

![Dashboard del administrador](docs/screenshots/02-dashboard-admin.png)

## Qué hace

- **Punto de venta:** búsqueda por nombre o SKU, carrito, método de pago y descuento automático del stock al confirmar la venta.
- **Alertas de stock bajo:** aviso en el menú, en el dashboard y justo después de una venta que deja un producto por debajo del mínimo.
- **Entradas y salidas de inventario:** cada movimiento guarda quién lo hizo, el stock anterior, el stock nuevo y el motivo.
- **Dashboard:** ingresos, ventas del día, valor del inventario, productos más vendidos y ventas de los últimos 7 días.
- **Reportes:** exportación del inventario y las ventas a Excel (`.xlsx`) y CSV.
- **Dos roles** con permisos distintos, validados en el servidor.

| Acción | Administrador | Vendedor |
|---|:---:|:---:|
| Vender en el punto de venta | Sí | Sí |
| Ver productos y stock | Sí, con precio de costo | Sí, sin precio de costo |
| Crear, editar y desactivar productos | Sí | No |
| Registrar entradas y salidas | Sí | No |
| Ver el historial de movimientos | Sí | No |
| Ver el historial de ventas | Todas | Solo las suyas |
| Dashboard y exportación de reportes | Sí | No |

## Capturas

| Punto de venta con alerta de stock | Inventario |
|---|---|
| ![Venta registrada](docs/screenshots/05-venta-registrada.png) | ![Inventario](docs/screenshots/03-inventario-alertas.png) |

| Vista del vendedor | Entradas y salidas |
|---|---|
| ![Vendedor](docs/screenshots/08-vista-vendedor.png) | ![Movimientos](docs/screenshots/06-movimientos.png) |

## Tecnologías

- **Frontend:** React 18, Vite, Lucide Icons.
- **Backend:** Python, Flask, SQLAlchemy, OpenPyXL.
- **Base de datos:** SQLite para desarrollo y PostgreSQL con Docker.
- **Pruebas y despliegue:** pytest, GitHub Actions, Docker Compose.

## Usuarios de demostración

Se crean solos la primera vez que arranca el backend.

| Rol | Correo | Contraseña |
|---|---|---|
| Administrador | `admin@ferreteria.com` | `admin123` |
| Vendedor | `vendedor@ferreteria.com` | `vendedor123` |

Son credenciales de ejemplo para la demo. Cámbialas antes de usar la aplicación con datos reales.

## Cómo ejecutarlo

### Sin Docker

Backend (Python 3.10 o superior):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Queda en `http://localhost:5000`. Por defecto solo escucha en `127.0.0.1` y no activa el modo debug. Se pueden usar las variables `HOST`, `PORT` y `FLASK_DEBUG=1`.

Frontend, en otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Se abre en `http://localhost:5173`.

### Con Docker

```bash
docker compose up --build
```

Levanta PostgreSQL, el backend y el frontend. La aplicación queda en `http://localhost:3000`.

## Pruebas

```bash
cd backend
pytest -v
```

Son 11 pruebas. Cubren el inicio de sesión y los permisos por rol, la creación de productos, las alertas de stock bajo, las entradas y salidas, el descuento de stock en una venta, el rechazo de ventas sin stock suficiente, el dashboard y la exportación, que el vendedor no reciba el precio de costo, que el token no se acepte en la URL y que los números de factura no se repitan. GitHub Actions las ejecuta en cada cambio, junto con la compilación del frontend.

## API

| Método y ruta | Quién puede usarla |
|---|---|
| `POST /api/auth/login` | Cualquiera |
| `GET /api/auth/me` | Usuario con sesión |
| `GET /api/products`, `GET /api/products/low-stock` | Usuario con sesión |
| `POST`, `PUT`, `DELETE /api/products` | Administrador |
| `GET`, `POST /api/inventory/movements` | Administrador |
| `GET`, `POST /api/sales` | Usuario con sesión (el vendedor solo ve las suyas) |
| `GET /api/reports/dashboard` | Administrador |
| `GET /api/reports/export/inventory.xlsx`, `sales.csv` | Administrador |
| `GET /api/health` | Cualquiera |

## Seguridad

Lo que ya incluye:

- Contraseñas guardadas con hash.
- Tokens firmados con expiración de 24 horas, enviados en la cabecera `Authorization` y nunca en la URL.
- Permisos por rol comprobados en el backend. El frontend solo oculta las opciones que no corresponden.
- El precio de costo no se envía a los vendedores.
- En PostgreSQL, las ventas y los movimientos bloquean la fila del producto mientras descuentan el stock, para que dos ventas al mismo tiempo no vendan más de lo que hay.

Pendiente antes de publicarlo con datos reales:

- Definir `SECRET_KEY` en el entorno. El valor de desarrollo genera una advertencia al arrancar.
- Limitar los intentos de inicio de sesión.
- Restringir CORS al dominio del frontend (hoy acepta cualquier origen) y servir todo por HTTPS.
- Guardar el token en una cookie `httpOnly` en vez de `localStorage`.
- Cambiar los usuarios, las contraseñas de demostración y las credenciales de la base de datos de `docker-compose.yml`.

## Estructura

```text
├── backend/
│   ├── app/             Modelos, rutas, autenticación y datos de ejemplo
│   ├── tests/           Pruebas con pytest
│   └── run.py
├── frontend/
│   └── src/components/  Login, Dashboard, POS, Inventario, Movimientos, Reportes
├── docs/screenshots/    Capturas de la aplicación
└── docker-compose.yml
```

## ¿Para quién es?

- **Dueños de tiendas, ferreterías y comercios pequeños:** si hoy controlas el inventario en un cuaderno o en Excel y te enteras tarde de que algo se agotó, esta aplicación te avisa antes y te muestra cuánto vendes.
- **Quien revisa mi trabajo técnico:** una aplicación completa con frontend, API, base de datos, roles y permisos validados en el servidor, pruebas automáticas y una revisión de seguridad documentada.

## Límites actuales

- Está pensada para un solo negocio. Para varias sedes habría que agregar un módulo de sucursales.
- La ruta con PostgreSQL y Docker Compose quedó configurada, pero la probé de forma completa solo con SQLite.
- Las credenciales de demostración son de ejemplo. Cámbialas antes de usar datos reales.

## ¿Lo quieres para tu negocio?

Puedo adaptarlo con tus productos, tus categorías, tu marca y los reportes que necesites (facturación, proveedores, varias sedes). Escríbeme por mi perfil de Workana o por [LinkedIn](https://www.linkedin.com/in/camilocharry).

## Autor

David Camilo Pardo Charry · [GitHub](https://github.com/Chinyiskan)
