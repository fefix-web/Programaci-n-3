import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "smilecare_swiftdev_clave_segura"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "smilecare.db")

ODONTOLOGOS = [
    "Dra. Sofía Méndez",
    "Dr. Ricardo Morales",
    "Dra. Valeria Rivas",
]

TRATAMIENTOS = [
    "Consulta General",
    "Limpieza Dental",
    "Ortodoncia",
    "Extracción",
    "Blanqueamiento",
    "Endodoncia",
]

ESTADOS_VALIDOS = ["Programada", "Atendida", "Cancelada"]


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Crea la tabla de citas si aún no existe en smilecare.db."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS citas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente TEXT NOT NULL,
            telefono TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            tratamiento TEXT NOT NULL,
            odontologo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'Programada',
            notas TEXT DEFAULT '',
            creado_en TEXT NOT NULL
        )
        """
    )

    # Inserta datos iniciales de ejemplo solo si la tabla está vacía
    cursor.execute("SELECT COUNT(*) AS total FROM citas")
    if cursor.fetchone()["total"] == 0:
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ejemplos = [
            ("Carlos Martínez", "7845-1234", "2026-12-02", "09:00", "Limpieza Dental", "Dra. Sofía Méndez", "Programada", "Control semestral", ahora),
            ("Elena Gómez", "7120-8890", "2026-12-02", "10:30", "Ortodoncia", "Dr. Ricardo Morales", "Atendida", "Ajuste de brackets", ahora),
        ]
        cursor.executemany(
            """
            INSERT INTO citas (paciente, telefono, fecha, hora, tratamiento, odontologo, estado, notas, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ejemplos,
        )
    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def index():
    init_db()

    if request.method == "POST":
        paciente = request.form.get("paciente", "").strip()
        telefono = request.form.get("telefono", "").strip()
        fecha = request.form.get("fecha", "").strip()
        hora = request.form.get("hora", "").strip()
        tratamiento = request.form.get("tratamiento", "").strip()
        odontologo = request.form.get("odontologo", "").strip()
        notas = request.form.get("notas", "").strip()

        if not all([paciente, telefono, fecha, hora, tratamiento, odontologo]):
            flash("Todos los campos obligatorios deben completarse.", "danger")
            return redirect(url_for("index"))

        if odontologo not in ODONTOLOGOS or tratamiento not in TRATAMIENTOS:
            flash("Selección de odontólogo o tratamiento no válida.", "danger")
            return redirect(url_for("index"))

        conn = get_db_connection()
        cursor = conn.cursor()

        # Evita choque de horario si ya existe una cita activa (no cancelada)
        cursor.execute(
            """
            SELECT id FROM citas
            WHERE fecha = ? AND hora = ? AND odontologo = ? AND estado != 'Cancelada'
            """,
            (fecha, hora, odontologo),
        )
        conflicto = cursor.fetchone()
        if conflicto:
            conn.close()
            flash(
                f"Conflicto de horario: {odontologo} ya tiene una cita activa el {fecha} a las {hora}.",
                "warning",
            )
            return redirect(url_for("index"))

        creado_en = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO citas (paciente, telefono, fecha, hora, tratamiento, odontologo, estado, notas, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, 'Programada', ?, ?)
            """,
            (paciente, telefono, fecha, hora, tratamiento, odontologo, notas, creado_en),
        )
        conn.commit()
        conn.close()

        flash(f"Cita registrada en base de datos para {paciente}.", "success")
        return redirect(url_for("index"))

    # Filtros y búsqueda (GET)
    estado_filtro = request.args.get("estado", "").strip()
    busqueda = request.args.get("q", "").strip()

    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM citas WHERE 1=1"
    params = []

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

    # Resumen de métricas desde SQLite
    cursor.execute("SELECT COUNT(*) AS total FROM citas")
    total_citas = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM citas WHERE estado = 'Programada'")
    total_programadas = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM citas WHERE estado = 'Atendida'")
    total_atendidas = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM citas WHERE estado = 'Cancelada'")
    total_canceladas = cursor.fetchone()["total"]

    conn.close()

    return render_template(
        "index.html",
        citas=citas,
        odontologos=ODONTOLOGOS,
        tratamientos=TRATAMIENTOS,
        estados=ESTADOS_VALIDOS,
        estado_filtro=estado_filtro,
        busqueda=busqueda,
        metricas={
            "total": total_citas,
            "programadas": total_programadas,
            "atendidas": total_atendidas,
            "canceladas": total_canceladas,
        },
    )


@app.route("/cita/<int:cita_id>/estado", methods=["POST"])
def actualizar_estado(cita_id):
    nuevo_estado = request.form.get("estado", "").strip()
    if nuevo_estado not in ESTADOS_VALIDOS:
        flash("Estado no válido.", "danger")
        return redirect(url_for("index"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE citas SET estado = ? WHERE id = ?", (nuevo_estado, cita_id))
    conn.commit()
    conn.close()

    flash(f"Estado de la cita #{cita_id} actualizado a '{nuevo_estado}'.", "info")
    return redirect(url_for("index"))


@app.route("/cita/<int:cita_id>/eliminar", methods=["POST"])
def eliminar_cita(cita_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM citas WHERE id = ?", (cita_id,))
    conn.commit()
    conn.close()

    flash(f"Cita #{cita_id} eliminada del registro.", "secondary")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)