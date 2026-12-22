import sqlite3
import unicodedata
from pathlib import Path

from flask import Flask, abort, render_template, request

app = Flask(__name__)
DB_PATH = Path(__file__).resolve().parent / "citacion.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _like_contiene(texto):
    """Prepara un texto para buscarlo dentro de otro, sin usar % ni _ como comodines."""
    seguro = texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{seguro}%"

#Para que al buscar no haga falta meter Letra de DNI
def _normalizar_dni(valor):
    """Quita espacios, guiones y puntos, y devuelve (dni_limpio, sin_letra_final)."""
    limpio = "".join(ch for ch in valor.upper() if ch.isalnum())
    if len(limpio) >= 2 and limpio[-1].isalpha():
        sin_letra = limpio[:-1]
    else:
        sin_letra = limpio
    return limpio, sin_letra

#Para que al buscar no diferencie entre: v/b, mayus/minus y tílde
def _normalizar_texto_busqueda(texto: str) -> str:
    if not texto:
        return ""
    texto = texto.strip().lower()
    texto_nfd = unicodedata.normalize("NFD", texto)
    sin_tildes = "".join(ch for ch in texto_nfd if unicodedata.category(ch) != "Mn")
    return sin_tildes.replace("v", "b")

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/resultados")
def resultados():
    conn = get_db()
    try:
        if "dni" in request.args:
            modo = "dni"
            consulta = request.args.get("dni", "").strip()
            dni, dni_sin_letra = _normalizar_dni(consulta)
            if dni:
                patron_sin_letra = (
                    dni_sin_letra.replace("\\", "\\\\")
                    .replace("%", "\\%")
                    .replace("_", "\\_")
                    + "_"
                )
                pacientes = conn.execute(
                    """
                    SELECT id, nombre, apellido_1, apellido_2, dni, fecha_nacimiento
                    FROM pacientes
                    WHERE
                        UPPER(REPLACE(REPLACE(REPLACE(dni, ' ', ''), '-', ''), '.', '')) = ?
                        OR (
                            ? != ''
                            AND UPPER(REPLACE(REPLACE(REPLACE(dni, ' ', ''), '-', ''), '.', '')) LIKE ? ESCAPE '\\'
                        )
                    ORDER BY apellido_1, apellido_2, nombre
                    """,
                    (dni, dni_sin_letra, patron_sin_letra),
                ).fetchall()
            else:
                pacientes = []
        elif "nombre" in request.args:
            modo = "nombre"
            consulta = request.args.get("nombre", "").strip()
            palabras = [_normalizar_texto_busqueda(p) for p in consulta.split()]
            palabras = [p for p in palabras if p]
            if palabras:
                filas = conn.execute(
                    """
                    SELECT id, nombre, apellido_1, apellido_2, dni, fecha_nacimiento
                    FROM pacientes
                    ORDER BY apellido_1, apellido_2, nombre, dni
                    """
                ).fetchall()
                pacientes = [
                    p
                    for p in filas
                    if all(
                        palabra
                        in _normalizar_texto_busqueda(
                            f"{p['nombre'] or ''} {p['apellido_1'] or ''} {p['apellido_2'] or ''}"
                        )
                        for palabra in palabras
                    )
                ]
            else:
                pacientes = []
        else:
            modo = ""
            consulta = ""
            pacientes = []
    finally:
        conn.close()

    return render_template(
        "resultados.html",
        modo=modo,
        consulta=consulta,
        pacientes=pacientes,
    )

@app.route("/paciente/<int:paciente_id>")
def paciente(paciente_id):
    conn = get_db()
    try:
        paciente_row = conn.execute(
            """
            SELECT id, nombre, apellido_1, apellido_2, fecha_nacimiento, dni,
                   telefono_1, telefono_2, direccion
            FROM pacientes
            WHERE id = ?
            """,
            (paciente_id,),
        ).fetchone()

        if paciente_row is None:
            abort(404)

        citas = conn.execute(
          """
            SELECT
                c.fecha,
                c.hora,
                c.servicio,
                COALESCE(pr.nombre_medico, CAST(c.profesional_id AS TEXT)) AS nombre_medico,
                c.tipo_cita
            FROM citas c
            LEFT JOIN profesionales pr ON pr.id = c.profesional_id
            WHERE c.paciente_id = ?
            ORDER BY c.fecha DESC, c.hora DESC
            """,
            (paciente_id,),
        ).fetchall()
    finally:
        conn.close()

    return render_template("paciente.html", paciente=paciente_row, citas=citas)


if __name__ == "__main__":
    app.run(debug=True)
