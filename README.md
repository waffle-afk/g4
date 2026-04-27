# 🍽️ Restaurante G4 — Sistema Administrativo

Aplicación web local con Flask para gestión integral de restaurante.

## 🚀 Instalación y Arranque

```bash
# 1. Instalar dependencias
pip install flask

# 2. Entrar al directorio
cd g4restaurant

# 3. Ejecutar la app
python app.py
```

Luego abre tu navegador en: **http://localhost:5000**

## 🔐 Credenciales de Prueba

| Usuario | Contraseña |
|---------|------------|
| admin@g4.com | admin123 |

## 📦 Módulos

| Módulo | Descripción |
|--------|-------------|
| **Dashboard** | KPIs, ventas del día, pedidos activos, alertas de inventario, gráficas semanales y por hora |
| **Pedidos** | Registro de pedidos por mesa, cambio de estado, filtros, detalle completo |
| **Facturación** | Registro de pagos, totales por método (efectivo/tarjeta/transferencia), comprobantes, IVA 19% |
| **Inventario** | Control de stock, alertas automáticas (normal/bajo/crítico), gestión de productos |
| **Proveedores** | Directorio de proveedores, contactos, historial de compras |
| **Nómina** | Gestión de empleados, salarios, turnos, horas mensuales |

## 🗄️ Base de Datos

La aplicación usa **JSON** como base de datos local (`data/db.json`).

Para producción con MySQL, reemplaza las funciones `load_db()` y `save_db()` en `app.py` con queries de MySQL usando `flask-mysqldb` o `SQLAlchemy`.

## 📁 Estructura

```
g4restaurant/
├── app.py              ← Aplicación Flask principal
├── requirements.txt    ← Dependencias
├── data/
│   └── db.json         ← Base de datos JSON
├── static/
│   ├── css/main.css    ← Estilos
│   └── js/main.js      ← JavaScript
└── templates/
    ├── base.html        ← Layout base con sidebar
    ├── login.html       ← Autenticación
    ├── register.html    ← Registro
    ├── dashboard.html   ← Dashboard principal
    ├── pedidos.html     ← Módulo pedidos
    ├── facturacion.html ← Módulo facturación
    ├── inventario.html  ← Módulo inventario
    ├── proveedores.html ← Módulo proveedores
    └── nomina.html      ← Módulo nómina
```

## 🔧 Captcha

El login y registro incluyen un captcha matemático simple (suma de dos números aleatorios del 1 al 20).

## 🎨 Diseño

- Tema oscuro profesional (Navy + Ámbar)
- Responsive (mobile-friendly)
- Fuentes: Plus Jakarta Sans + Space Mono
- Gráficas con Chart.js
