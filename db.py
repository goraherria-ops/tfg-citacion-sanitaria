import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "citacion.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS pacientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            apellido_1 TEXT NOT NULL,
            apellido_2 TEXT NOT NULL,
            dni TEXT NOT NULL UNIQUE,
            fecha_nacimiento TEXT NOT NULL,
            telefono_1 TEXT NOT NULL,
            telefono_2 TEXT,
            direccion TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS profesionales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            servicio TEXT NOT NULL,
            nombre_medico TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS agendas_bloqueadas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profesional_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            motivo TEXT NOT NULL,
            FOREIGN KEY (profesional_id) REFERENCES profesionales(id)
        );

        CREATE TABLE IF NOT EXISTS citas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paciente_id INTEGER NOT NULL,
            profesional_id INTEGER NOT NULL,
            servicio TEXT NOT NULL,
            tipo_cita TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'vigente',
            FOREIGN KEY (paciente_id) REFERENCES pacientes(id),
            FOREIGN KEY (profesional_id) REFERENCES profesionales(id)
        );

        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_hora TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            operacion TEXT NOT NULL,
            detalle TEXT NOT NULL
        );
        """
    )

    # Cargar profesionales solo si la tabla está vacía
    if cur.execute("SELECT COUNT(*) FROM profesionales").fetchone()[0] == 0:
        profesionales = [
            ("Dermatología", "Dra. López"),
            ("Dermatología", "Dra. Jimenez"),
            ("Dermatología", "Dr. Alonso"),
            ("Respiratorio", "Dr. Salgado"),
            ("Respiratorio", "Dra. Gil"),
            ("Respiratorio", "Dra. Lekunberri"),
            ("Neurología", "Dra. Molina"),
            ("Neurología", "Dr. Rodriguez"),
            ("Neurología", "Dra. Dominguez"),
            ("Traumatología", "Dra. Gonzalez"),
            ("Traumatología", "Dra. Ramírez"),
            ("Traumatología", "Dr. Torres"),
        ]
        cur.executemany(
            "INSERT INTO profesionales (servicio, nombre_medico) VALUES (?, ?)",
            profesionales,
        )

    # Cargar pacientes ficticios solo si está vacía (incluye homónimos)
    if cur.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0] == 0:
        pacientes = [
            ("Jose Luis", "López", "Gil", "44786548C", "1970-08-15", "678451345", "678451345", "C/ Garibai nº23, 2-A"),
            ("María Carmen", "García", "Martin", "34774548C", "1980-10-21", "688957345", "688957345", "C/ Zaramaga, nº12, 1-izda"),
            ("Manuel", "González", "Perez", "45154215D", "2000-12-25", "687520252", "698325875", "C/ Urbieta nº38, 8-izda"),
            ("Manuel", "González", "Perez", "77528410A", "1989-03-04", "655854159", "698554821", "C/ de Victor Hugo nº4, dcha"),
            ("Juan", "Ruiz", "Monero", "84654215R", "2001-04-15", "633981241", "698015022", "C/ Madalena, nº12, I"),
            ("Felisa", "Muñoz", "Alonso", "85612008R", "1995-11-07", "641204845", "602482087", "C/ Alza, nº22, 10-D"),
        ]
        cur.executemany(
            """
            INSERT INTO pacientes
            (nombre, apellido_1, apellido_2, dni, fecha_nacimiento, telefono_1, telefono_2, direccion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            pacientes,
        )

    # Cargar citas iniciales y un bloqueo de ejemplo si está vacío
    if cur.execute("SELECT COUNT(*) FROM citas").fetchone()[0] == 0:
        molina_id = cur.execute(
            "SELECT id FROM profesionales WHERE nombre_medico = 'Dra. Molina'"
        ).fetchone()["id"]
        gil_id = cur.execute(
            "SELECT id FROM profesionales WHERE nombre_medico = 'Dra. Gil'"
        ).fetchone()["id"]
        manuel_1 = cur.execute(
            "SELECT id FROM pacientes WHERE dni = '45154215D'"
        ).fetchone()["id"]
        jose_id = cur.execute(
            "SELECT id FROM pacientes WHERE dni = '44786548C'"
        ).fetchone()["id"]

        cur.executemany(
            """
            INSERT INTO citas (paciente_id, profesional_id, servicio, tipo_cita, fecha, hora, estado)
            VALUES (?, ?, ?, ?, ?, ?, 'vigente')
            """,
            [
                (manuel_1, molina_id, "Neurología", "sucesiva", "2027-01-21", "10:15"),
                (jose_id, gil_id, "Respiratorio", "primera", "2027-01-12", "12:00"),
            ],
        )

        cur.execute(
            """
            INSERT INTO agendas_bloqueadas (profesional_id, fecha, motivo)
            VALUES (?, '2027-01-15', 'Ausencia / congreso (datos ficticios)')
            """,
            (molina_id,),
        )

        cur.executemany(
            "INSERT INTO audit_log (operacion, detalle) VALUES (?, ?)",
            [
                ("SEED", "Carga inicial de pacientes, profesionales y citas ficticias"),
                ("BLOQUEO", "Agenda de Dra. Molina bloqueada el 2027-01-15"),
            ],
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Base de datos creada en: {DB_PATH.resolve()}")