import os
import sqlite3
from datetime import datetime, date
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify

app = Flask(__name__)
app.secret_key = "smilecare_swiftdev_clave_segura_v3"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "smilecare.db")

ODONTOLOGOS = [
    "Dra. Sofía Méndez",
    "Dr. Ricardo Morales",
    "Dra. Valeria Rivas",
]

# Catálogo de tratamientos con precios en USD ($)
TRATAMIENTOS_PRECIOS = {
    "Consulta General": 25.00,
    "Limpieza Dental": 40.00,
    "Ortodoncia": 85.00,
    "Extracción": 50.00,
    "Blanqueamiento": 120.00,
    "Endodoncia": 150.00,
}

ESTADOS_VALIDOS = ["Programada", "Atendida", "Cancelada"]


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Crea las tablas de usuarios y citas en smilecare.db e inserta datos iniciales."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            correo TEXT NOT NULL UNIQUE,
            telefono TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            rol TEXT NOT NULL DEFAULT 'usuario'
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS citas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            paciente TEXT NOT NULL,
            telefono TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            tratamiento TEXT NOT NULL,
            precio REAL NOT NULL DEFAULT 0.0,
            odontologo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Programada',
            notas TEXT DEFAULT '',
            creado_en TEXT NOT NULL,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        )
        """
    )

    # Crear usuarios por defecto si no existen
    cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
    if cursor.fetchone()["total"] == 0:
        usuarios_iniciales = [
            ("Administrador SmileCare", "admin@smilecare.com", "2200-0000", generate_password_hash("admin123"), "admin"),
            ("Carlos Martínez", "carlos@correo.com", "7845-1234", generate_password_hash("123456"), "usuario"),
        ]
        cursor.executemany(
            """
            INSERT INTO usuarios (nombre, correo, telefono, password_hash, rol)
            VALUES (?, ?, ?, ?, ?)
            """,
            usuarios_iniciales,
        )

    # Crear citas de ejemplo si la tabla está vacía
    cursor.execute("SELECT COUNT(*) AS total FROM citas")
    if cursor.fetchone()["total"] == 0:
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ejemplos = [
            (2, "Carlos Martínez", "7845-1234", "2026-12-15", "09:00", "Limpieza Dental", 40.00, "Dra. Sofía Méndez", "Programada", "Control semestral", ahora),
            (2, "Carlos Martínez", "7845-1234", "2026-12-16", "10:30", "Consulta General", 25.00, "Dr. Ricardo Morales", "Atendida", "Revisión inicial", ahora),
        ]
        cursor.executemany(
            """
            INSERT INTO citas (usuario_id, paciente, telefono, fecha, hora, tratamiento, precio, odontologo, estado, notas, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ejemplos,
        )

    conn.commit()
    conn.close()


# --- Decoradores de control de acceso ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Debes iniciar sesión para acceder a esta sección.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Debes iniciar sesión primero.", "warning")
            return redirect(url_for("login"))
        if session.get("rol") != "admin":
            flash("Acceso denegado: esta acción es exclusiva para administradores.", "danger")
            return redirect(url_for("panel"))
        return f(*args, **kwargs)
    return decorated_function


# --- Rutas Públicas y Autenticación ---
@app.route("/")
def home():
    init_db()
    return render_template(
        "home.html",
        tratamientos=TRATAMIENTOS_PRECIOS,
        odontologos=ODONTOLOGOS,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    init_db()
    if request.method == "POST":
        accion = request.form.get("accion")
        conn = get_db_connection()
        cursor = conn.cursor()

        if accion == "login":
            correo = request.form.get("correo", "").strip().lower()
            password = request.form.get("password", "")

            cursor.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,))
            user = cursor.fetchone()
            conn.close()

            if user and check_password_hash(user["password_hash"], password):
                session["usuario_id"] = user["id"]
                session["nombre"] = user["nombre"]
                session["correo"] = user["correo"]
                session["telefono"] = user["telefono"]
                session["rol"] = user["rol"]
                flash(f"¡Bienvenido, {user['nombre']}!", "success")
                return redirect(url_for("panel"))
            else:
                flash("Correo o contraseña incorrectos.", "danger")
                return redirect(url_for("login"))

        elif accion == "registro":
            nombre = request.form.get("nombre", "").strip()
            correo = request.form.get("correo", "").strip().lower()
            telefono = request.form.get("telefono", "").strip()
            password = request.form.get("password", "")

            if not all([nombre, correo, telefono, password]):
                conn.close()
                flash("Completa todos los campos para registrarte.", "danger")
                return redirect(url_for("login"))

            cursor.execute("SELECT id FROM usuarios WHERE correo = ?", (correo,))
            if cursor.fetchone():
                conn.close()
                flash("Ese correo electrónico ya está registrado.", "warning")
                return redirect(url_for("login"))

            cursor.execute(
                """
                INSERT INTO usuarios (nombre, correo, telefono, password_hash, rol)
                VALUES (?, ?, ?, ?, 'usuario')
                """,
                (nombre, correo, telefono, generate_password_hash(password)),
            )
            conn.commit()
            nuevo_id = cursor.lastrowid
            conn.close()

            session["usuario_id"] = nuevo_id
            session["nombre"] = nombre
            session["correo"] = correo
            session["telefono"] = telefono
            session["rol"] = "usuario"
            flash("Cuenta creada exitosamente. Ya puedes agendar tus citas.", "success")
            return redirect(url_for("panel"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente.", "info")
    return redirect(url_for("home"))


# --- Panel Principal (Admin y Usuario) ---
@app.route("/panel", methods=["GET", "POST"])
@login_required
def panel():
    init_db()
    es_admin = session.get("rol") == "admin"
    usuario_id = session.get("usuario_id")

    if request.method == "POST":
        paciente = request.form.get("paciente", "").strip()
        telefono = request.form.get("telefono", "").strip()
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        tratamiento = request.form.get("tratamiento", "").strip()
        odontologo = request.form.get("odontologo", "").strip()
        notas = request.form.get("notas", "").strip()
        slots_fecha = obtener_slots_fecha(fecha)
        if hora not in slots_fecha:
            flash("El horario seleccionado está fuera del horario de atención para ese día.", "danger")
            return redirect(url_for("panel"))

        if hora in obtener_horas_ocupadas(fecha, odontologo):
            flash(
                f"Horario ocupado: {odontologo} ya tiene una cita activa el {fecha} a las {hora}.",
                "warning",
            )
            return redirect(url_for("panel"))

        if not all([paciente, telefono, fecha, hora, tratamiento, odontologo]):
            flash("Todos los campos obligatorios deben completarse.", "danger")
            return redirect(url_for("panel"))

        if odontologo not in ODONTOLOGOS or tratamiento not in TRATAMIENTOS_PRECIOS:
            flash("Selección de odontólogo o tratamiento no válida.", "danger")
            return redirect(url_for("panel"))

        precio = TRATAMIENTOS_PRECIOS[tratamiento]

        conn = get_db_connection()
        cursor = conn.cursor()

        # Validar choque de horario
        cursor.execute(
            """
            SELECT id FROM citas
            WHERE fecha = ? AND hora = ? AND odontologo = ? AND estado != 'Cancelada'
            """,
            (fecha, hora, odontologo),
        )
        if cursor.fetchone():
            conn.close()
            flash(
                f"Conflicto de horario: {odontologo} ya tiene una cita el {fecha} a las {hora}.",
                "warning",
            )
            return redirect(url_for("panel"))

        creado_en = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO citas (usuario_id, paciente, telefono, fecha, hora, tratamiento, precio, odontologo, estado, notas, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Programada', ?, ?)
            """,
            (usuario_id, paciente, telefono, fecha, hora, tratamiento, precio, odontologo, notas, creado_en),
        )
        conn.commit()
        nueva_cita_id = cursor.lastrowid
        conn.close()

        flash(f"Cita agendada correctamente. Factura #{nueva_cita_id:04d} generada.", "success")
        return redirect(url_for("ver_factura", cita_id=nueva_cita_id))

    # Filtros y consulta según rol
    estado_filtro = request.args.get("estado", "").strip()
    busqueda = request.args.get("q", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM citas WHERE 1=1"
    params = []

    if not es_admin:
        query += " AND usuario_id = ?"
        params.append(usuario_id)

    if estado_filtro in ESTADOS_VALIDOS:
        query += " AND estado = ?"
        params.append(estado_filtro)

    if busqueda:
        query += " AND (LOWER(paciente) LIKE ? OR LOWER(odontologo) LIKE ? OR LOWER(tratamiento) LIKE ?)"
        patron = f"%{busqueda.lower()}%"
        params.extend([patron, patron, patron])

    query += " ORDER BY fecha ASC, hora ASC"
    cursor.execute(query, params)
    citas = cursor.fetchall()

    # Métricas (globales para admin, personales para usuario)
    base_metricas = "" if es_admin else " WHERE usuario_id = ?"
    param_metricas = () if es_admin else (usuario_id,)

    cursor.execute(f"SELECT COUNT(*) AS total FROM citas{base_metricas}", param_metricas)
    total_citas = cursor.fetchone()["total"]

    cond_and = "WHERE" if es_admin else "WHERE usuario_id = ? AND"
    cursor.execute(f"SELECT COUNT(*) AS total FROM citas {cond_and} estado = 'Programada'", param_metricas)
    total_programadas = cursor.fetchone()["total"]

    cursor.execute(f"SELECT COUNT(*) AS total FROM citas {cond_and} estado = 'Atendida'", param_metricas)
    total_atendidas = cursor.fetchone()["total"]

    cursor.execute(f"SELECT COALESCE(SUM(precio), 0) AS ingresos FROM citas {cond_and} estado != 'Cancelada'", param_metricas)
    total_facturado = cursor.fetchone()["ingresos"]

    conn.close()

    return render_template(
        "dashboard.html",
        citas=citas,
        odontologos=ODONTOLOGOS,
        tratamientos=TRATAMIENTOS_PRECIOS,
        estados=ESTADOS_VALIDOS,
        estado_filtro=estado_filtro,
        busqueda=busqueda,
        metricas={
            "total": total_citas,
            "programadas": total_programadas,
            "atendidas": total_atendidas,
            "facturado": total_facturado,
        },
    )


# --- Editar Cita (Solo Admin) ---
@app.route("/cita/<int:cita_id>/editar", methods=["GET", "POST"])
@admin_required
def editar_cita(cita_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM citas WHERE id = ?", (cita_id,))
    cita = cursor.fetchone()

    if not cita:
        conn.close()
        flash("La cita solicitada no existe.", "danger")
        return redirect(url_for("panel"))

    if request.method == "POST":
        paciente = request.form.get("paciente", "").strip()
        telefono = request.form.get("telefono", "").strip()
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        tratamiento = request.form.get("tratamiento", "").strip()
        odontologo = request.form.get("odontologo", "").strip()
        estado = request.form.get("estado", "").strip()
        notas = request.form.get("notas", "").strip()

        if not all([paciente, telefono, fecha, hora, tratamiento, odontologo, estado]):
            conn.close()
            flash("Todos los campos obligatorios deben completarse.", "danger")
            return redirect(url_for("editar_cita", cita_id=cita_id))

        if tratamiento not in TRATAMIENTOS_PRECIOS or odontologo not in ODONTOLOGOS or estado not in ESTADOS_VALIDOS:
            conn.close()
            flash("Datos de selección inválidos.", "danger")
            return redirect(url_for("editar_cita", cita_id=cita_id))
        if estado != "Cancelada":
            slots_fecha = obtener_slots_fecha(fecha)
            if hora not in slots_fecha:
                conn.close()
                flash("El horario seleccionado está fuera del horario de atención para ese día.", "danger")
                return redirect(url_for("editar_cita", cita_id=cita_id))

            if hora in obtener_horas_ocupadas(fecha, odontologo, excluir_cita_id=cita_id):
                conn.close()
                flash(
                    f"Horario ocupado: {odontologo} ya tiene otra cita activa el {fecha} a las {hora}.",
                    "warning",
                )
                return redirect(url_for("editar_cita", cita_id=cita_id))

        # Verificar conflicto de horario excluyendo la cita actual (id != cita_id)
        if estado != "Cancelada":
            cursor.execute(
                """
                SELECT id FROM citas
                WHERE fecha = ? AND hora = ? AND odontologo = ? AND estado != 'Cancelada' AND id != ?
                """,
                (fecha, hora, odontologo, cita_id),
            )
            if cursor.fetchone():
                conn.close()
                flash(
                    f"Conflicto de horario: {odontologo} ya tiene otra cita el {fecha} a las {hora}.",
                    "warning",
                )
                return redirect(url_for("editar_cita", cita_id=cita_id))

        precio = TRATAMIENTOS_PRECIOS[tratamiento]
        cursor.execute(
            """
            UPDATE citas
            SET paciente = ?, telefono = ?, fecha = ?, hora = ?, tratamiento = ?, precio = ?, odontologo = ?, estado = ?, notas = ?
            WHERE id = ?
            """,
            (paciente, telefono, fecha, hora, tratamiento, precio, odontologo, estado, notas, cita_id),
        )
        conn.commit()
        conn.close()

        flash(f"Cita #{cita_id} actualizada correctamente.", "success")
        return redirect(url_for("panel"))

    conn.close()
    return render_template(
        "editar_cita.html",
        cita=cita,
        odontologos=ODONTOLOGOS,
        tratamientos=TRATAMIENTOS_PRECIOS,
        estados=ESTADOS_VALIDOS,
    )


# --- Cambiar Estado Rápido (Solo Admin) ---
@app.route("/cita/<int:cita_id>/estado", methods=["POST"])
@admin_required
def actualizar_estado(cita_id):
    nuevo_estado = request.form.get("estado", "").strip()
    if nuevo_estado not in ESTADOS_VALIDOS:
        flash("Estado no válido.", "danger")
        return redirect(url_for("panel"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE citas SET estado = ? WHERE id = ?", (nuevo_estado, cita_id))
    conn.commit()
    conn.close()

    flash(f"Estado de la cita #{cita_id} actualizado a '{nuevo_estado}'.", "info")
    return redirect(url_for("panel"))

# Slots dentro del horario de atención (cada 30 min)
HORARIOS_L_V = [
    "08:00", "08:30", "09:00", "09:30", "10:00", "10:30",
    "11:00", "11:30", "13:00", "13:30", "14:00", "14:30",
    "15:00", "15:30", "16:00", "16:30",
]
HORARIOS_SABADO = [
    "08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:00", "11:30",
]
TODOS_LOS_HORARIOS = sorted(set(HORARIOS_L_V + HORARIOS_SABADO))


def obtener_slots_fecha(fecha_str):
    """Devuelve los horarios válidos según el día de la semana (0=Lun .. 6=Dom)."""
    try:
        dia = datetime.strptime(fecha_str, "%Y-%m-%d").weekday()
    except ValueError:
        return []
    if dia < 5:
        return HORARIOS_L_V
    elif dia == 5:
        return HORARIOS_SABADO
    return []  # Domingo cerrado


def obtener_horas_ocupadas(fecha_str, odontologo, excluir_cita_id=None):
    """Consulta en SQLite las horas activas (no canceladas) de un odontólogo en una fecha."""
    if not fecha_str or not odontologo:
        return set()
    conn = get_db_connection()
    cursor = conn.cursor()
    if excluir_cita_id is not None:
        cursor.execute(
            """
            SELECT hora FROM citas
            WHERE fecha = ? AND odontologo = ? AND estado != 'Cancelada' AND id != ?
            """,
            (fecha_str, odontologo, excluir_cita_id),
        )
    else:
        cursor.execute(
            """
            SELECT hora FROM citas
            WHERE fecha = ? AND odontologo = ? AND estado != 'Cancelada'
            """,
            (fecha_str, odontologo),
        )
    ocupadas = {fila["hora"] for fila in cursor.fetchall()}
    conn.close()
    return ocupadas

@app.route("/api/horarios-ocupados")
@login_required
def api_horarios_ocupados():
    fecha_str = request.args.get("fecha", "").strip()
    odontologo = request.args.get("odontologo", "").strip()
    excluir_id = request.args.get("excluir_id", type=int)

    slots_validos = obtener_slots_fecha(fecha_str)
    ocupadas = sorted(obtener_horas_ocupadas(fecha_str, odontologo, excluir_cita_id=excluir_id))

    return jsonify({
        "slots_validos": slots_validos,
        "todos_los_slots": TODOS_LOS_HORARIOS,
        "ocupadas": ocupadas,
    })

# --- Eliminar Cita (Solo Admin) ---
@app.route("/cita/<int:cita_id>/eliminar", methods=["POST"])
@admin_required
def eliminar_cita(cita_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM citas WHERE id = ?", (cita_id,))
    conn.commit()
    conn.close()

    flash(f"Cita #{cita_id} eliminada.", "secondary")
    return redirect(url_for("panel"))


# --- Ver / Imprimir Factura ---
@app.route("/cita/<int:cita_id>/factura")
@login_required
def ver_factura(cita_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM citas WHERE id = ?", (cita_id,))
    cita = cursor.fetchone()
    conn.close()

    if not cita:
        flash("La factura solicitada no existe.", "danger")
        return redirect(url_for("panel"))

    # Un usuario normal solo puede ver la factura de sus propias citas
    if session.get("rol") != "admin" and cita["usuario_id"] != session.get("usuario_id"):
        flash("No tienes permiso para ver esta factura.", "danger")
        return redirect(url_for("panel"))

    subtotal = float(cita["precio"])
    iva = round(subtotal * 0.13, 2)
    total = round(subtotal + iva, 2)

    return render_template(
        "factura.html",
        cita=cita,
        numero_factura=f"FAC-{cita['id']:05d}",
        subtotal=subtotal,
        iva=iva,
        total=total,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)