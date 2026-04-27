from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
import json
import os
import random
import hashlib
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'g4restaurant_secret_2025'

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'db.json')

# ─── DB HELPERS ──────────────────────────────────────────────────────────────

def load_db():
    with open(DB_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_db(data):
    with open(DB_PATH, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# ─── AUTH DECORATOR ───────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ─── AUTH ROUTES ─────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        captcha_result = request.form.get('captcha_result', '').strip()
        captcha_answer = session.get('captcha_answer')

        # Validate captcha
        try:
            if int(captcha_result) != captcha_answer:
                flash('Captcha incorrecto. Intenta nuevamente.', 'error')
                return redirect(url_for('login'))
        except (ValueError, TypeError):
            flash('Captcha inválido.', 'error')
            return redirect(url_for('login'))

        db = load_db()
        hashed = hash_password(password)
        user = next((u for u in db['users'] if u['email'] == email and (
            u.get('password_hash') == hashed or u.get('raw_password') == password
        )), None)

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            session.pop('captcha_answer', None)
            return redirect(url_for('dashboard'))
        else:
            flash('Credenciales incorrectas.', 'error')
            return redirect(url_for('login'))

    # Generate captcha
    a = random.randint(1, 20)
    b = random.randint(1, 20)
    session['captcha_answer'] = a + b
    session['captcha_a'] = a
    session['captcha_b'] = b
    return render_template('login.html', captcha_a=a, captcha_b=b)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        captcha_result = request.form.get('captcha_result', '').strip()
        captcha_answer = session.get('captcha_answer')

        try:
            if int(captcha_result) != captcha_answer:
                flash('Captcha incorrecto.', 'error')
                return redirect(url_for('register'))
        except (ValueError, TypeError):
            flash('Captcha inválido.', 'error')
            return redirect(url_for('register'))

        db = load_db()
        if any(u['email'] == email for u in db['users']):
            flash('El correo ya está registrado.', 'error')
            return redirect(url_for('register'))

        new_user = {
            'id': max(u['id'] for u in db['users']) + 1,
            'name': name,
            'email': email,
            'password_hash': hash_password(password),
            'raw_password': password,
            'role': 'staff',
            'created_at': datetime.now().strftime('%Y-%m-%d')
        }
        db['users'].append(new_user)
        save_db(db)
        flash('Registro exitoso. Inicia sesión.', 'success')
        return redirect(url_for('login'))

    a = random.randint(1, 20)
    b = random.randint(1, 20)
    session['captcha_answer'] = a + b
    return render_template('register.html', captcha_a=a, captcha_b=b)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ─── DASHBOARD ───────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    db = load_db()
    hoy = datetime.now().strftime('%Y-%m-%d')

    pedidos_hoy = [p for p in db['pedidos'] if p.get('fecha') == hoy]
    ventas_dia = sum(p['total'] for p in db['pagos'] if p.get('fecha') == hoy)
    pedidos_count = len([p for p in db['pedidos'] if p.get('fecha') == hoy])
    tickets = [p['total'] for p in db['pagos'] if p.get('fecha') == hoy]
    promedio_ticket = (sum(tickets) / len(tickets)) if tickets else 0

    alertas = [i for i in db['inventario'] if i['estado'] in ['critico', 'bajo']]
    pedidos_activos = [p for p in db['pedidos'] if p['estado'] in ['pendiente', 'preparacion', 'listo']]

    return render_template('dashboard.html',
        ventas_dia=ventas_dia,
        pedidos_count=pedidos_count,
        promedio_ticket=promedio_ticket,
        alertas=alertas,
        pedidos_activos=pedidos_activos,
        ventas_semanales=db['ventas_semanales'],
        pedidos_hora=db['pedidos_hora'],
        user_name=session.get('user_name'),
        user_email=session.get('user_email')
    )

# ─── PEDIDOS ─────────────────────────────────────────────────────────────────

@app.route('/pedidos')
@login_required
def pedidos():
    db = load_db()
    estado = request.args.get('estado', 'todos')
    filtrados = db['pedidos'] if estado == 'todos' else [p for p in db['pedidos'] if p['estado'] == estado]
    return render_template('pedidos.html', pedidos=filtrados, estado_filtro=estado,
        user_name=session.get('user_name'), user_email=session.get('user_email'))

@app.route('/pedidos/nuevo', methods=['POST'])
@login_required
def nuevo_pedido():
    db = load_db()
    data = request.get_json()
    nuevo_id = max(p['id'] for p in db['pedidos']) + 1
    nuevo = {
        'id': nuevo_id,
        'mesa': data.get('mesa'),
        'items': len(data.get('productos', [])),
        'estado': 'pendiente',
        'total': sum(p['cantidad'] * p['precio'] for p in data.get('productos', [])),
        'cliente': f"Mesa {data.get('mesa'):02d}",
        'productos': data.get('productos', []),
        'hora': datetime.now().strftime('%H:%M'),
        'fecha': datetime.now().strftime('%Y-%m-%d'),
        'tiempo': 0
    }
    db['pedidos'].insert(0, nuevo)
    save_db(db)
    return jsonify({'success': True, 'id': nuevo_id})

@app.route('/pedidos/<int:pedido_id>/estado', methods=['POST'])
@login_required
def cambiar_estado(pedido_id):
    db = load_db()
    data = request.get_json()
    for p in db['pedidos']:
        if p['id'] == pedido_id:
            p['estado'] = data.get('estado')
            break
    save_db(db)
    return jsonify({'success': True})

@app.route('/pedidos/<int:pedido_id>/detalle')
@login_required
def detalle_pedido(pedido_id):
    db = load_db()
    pedido = next((p for p in db['pedidos'] if p['id'] == pedido_id), None)
    return jsonify(pedido)

# ─── PAGOS / FACTURACIÓN ─────────────────────────────────────────────────────

@app.route('/facturacion')
@login_required
def facturacion():
    db = load_db()
    pagos = db['pagos']
    total_ventas = sum(p['total'] for p in pagos)
    total_efectivo = sum(p['total'] for p in pagos if p['metodo'] == 'efectivo')
    total_tarjeta = sum(p['total'] for p in pagos if p['metodo'] == 'tarjeta')
    total_transferencia = sum(p['total'] for p in pagos if p['metodo'] == 'transferencia')
    return render_template('facturacion.html',
        pagos=pagos, total_ventas=total_ventas,
        total_efectivo=total_efectivo, total_tarjeta=total_tarjeta,
        total_transferencia=total_transferencia,
        user_name=session.get('user_name'), user_email=session.get('user_email'))

@app.route('/facturacion/registrar', methods=['POST'])
@login_required
def registrar_pago():
    db = load_db()
    data = request.get_json()
    nuevo_id = f"F-{1000 + len(db['pagos']) + 1}"
    subtotal = round(data.get('total', 0) / 1.19, 0)
    impuesto = data.get('total', 0) - subtotal
    nuevo = {
        'id': nuevo_id,
        'fecha': datetime.now().strftime('%Y-%m-%d'),
        'hora': datetime.now().strftime('%H:%M'),
        'cliente': data.get('cliente', ''),
        'items': data.get('items', 0),
        'subtotal': subtotal,
        'impuesto': impuesto,
        'total': data.get('total', 0),
        'metodo': data.get('metodo', 'efectivo'),
        'estado': 'pagado',
        'pedido_id': data.get('pedido_id')
    }
    db['pagos'].insert(0, nuevo)
    save_db(db)
    return jsonify({'success': True, 'factura_id': nuevo_id})

@app.route('/facturacion/<factura_id>/detalle')
@login_required
def detalle_factura(factura_id):
    db = load_db()
    pago = next((p for p in db['pagos'] if p['id'] == factura_id), None)
    return jsonify(pago)

# ─── INVENTARIO ───────────────────────────────────────────────────────────────

@app.route('/inventario')
@login_required
def inventario():
    db = load_db()
    items = db['inventario']
    for item in items:
        item['valor_total'] = item['cantidad'] * item['precio_unidad']
    return render_template('inventario.html', items=items,
        user_name=session.get('user_name'), user_email=session.get('user_email'))

@app.route('/inventario/agregar', methods=['POST'])
@login_required
def agregar_inventario():
    db = load_db()
    data = request.get_json()
    nuevo_id = max(i['id'] for i in db['inventario']) + 1
    cantidad = data.get('cantidad', 0)
    stock_min = data.get('stock_minimo', 0)
    estado = 'normal' if cantidad >= stock_min * 1.5 else ('bajo' if cantidad >= stock_min else 'critico')
    nuevo = {
        'id': nuevo_id,
        'producto': data.get('producto', ''),
        'categoria': data.get('categoria', ''),
        'cantidad': cantidad,
        'stock_minimo': stock_min,
        'precio_unidad': data.get('precio_unidad', 0),
        'proveedor': data.get('proveedor', ''),
        'unidad': data.get('unidad', 'kg'),
        'estado': estado
    }
    db['inventario'].append(nuevo)
    save_db(db)
    return jsonify({'success': True})

@app.route('/inventario/<int:item_id>/actualizar', methods=['POST'])
@login_required
def actualizar_inventario(item_id):
    db = load_db()
    data = request.get_json()
    for item in db['inventario']:
        if item['id'] == item_id:
            item.update(data)
            cantidad = item['cantidad']
            stock_min = item['stock_minimo']
            item['estado'] = 'normal' if cantidad >= stock_min * 1.5 else ('bajo' if cantidad >= stock_min else 'critico')
            break
    save_db(db)
    return jsonify({'success': True})

# ─── PROVEEDORES ─────────────────────────────────────────────────────────────

@app.route('/proveedores')
@login_required
def proveedores():
    db = load_db()
    return render_template('proveedores.html', proveedores=db['proveedores'],
        user_name=session.get('user_name'), user_email=session.get('user_email'))

@app.route('/proveedores/agregar', methods=['POST'])
@login_required
def agregar_proveedor():
    db = load_db()
    data = request.get_json()
    nuevo_id = max(p['id'] for p in db['proveedores']) + 1
    nuevo = {
        'id': nuevo_id,
        'nombre': data.get('nombre', ''),
        'contacto': data.get('contacto', ''),
        'telefono': data.get('telefono', ''),
        'email': data.get('email', ''),
        'categoria': data.get('categoria', ''),
        'ciudad': data.get('ciudad', ''),
        'ultima_compra': datetime.now().strftime('%Y-%m-%d'),
        'estado': 'activo',
        'total_compras': 0
    }
    db['proveedores'].append(nuevo)
    save_db(db)
    return jsonify({'success': True})

# ─── EMPLEADOS / NÓMINA ───────────────────────────────────────────────────────

@app.route('/nomina')
@login_required
def nomina():
    db = load_db()
    empleados = db['empleados']
    total_empleados = len([e for e in empleados if e['estado'] == 'activo'])
    nomina_mensual = sum(e['salario'] for e in empleados if e['estado'] == 'activo')
    horas_totales = sum(e['horas_mes'] for e in empleados if e['estado'] == 'activo')
    promedio_horas = round(horas_totales / total_empleados, 1) if total_empleados else 0
    return render_template('nomina.html', empleados=empleados,
        total_empleados=total_empleados, nomina_mensual=nomina_mensual,
        horas_totales=horas_totales, promedio_horas=promedio_horas,
        user_name=session.get('user_name'), user_email=session.get('user_email'))

@app.route('/nomina/agregar', methods=['POST'])
@login_required
def agregar_empleado():
    db = load_db()
    data = request.get_json()
    nuevo_id = max(e['id'] for e in db['empleados']) + 1
    nuevo = {
        'id': nuevo_id,
        'nombre': data.get('nombre', ''),
        'cargo': data.get('cargo', ''),
        'email': data.get('email', ''),
        'telefono': data.get('telefono', ''),
        'fecha_ingreso': data.get('fecha_ingreso', datetime.now().strftime('%Y-%m-%d')),
        'salario': data.get('salario', 0),
        'horas_mes': data.get('horas_mes', 176),
        'turno': data.get('turno', 'Diurno'),
        'estado': 'activo'
    }
    db['empleados'].append(nuevo)
    save_db(db)
    return jsonify({'success': True})

# ─── API PARA CHARTS ──────────────────────────────────────────────────────────

@app.route('/api/chart-data')
@login_required
def chart_data():
    db = load_db()
    return jsonify({
        'ventas_semanales': db['ventas_semanales'],
        'pedidos_hora': db['pedidos_hora']
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)
