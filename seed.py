"""Deja en citacion.db entre 3 y 4 citas por paciente, con horas distintas.

No crea otra base y no borra pacientes ni profesionales.
El campo estado se sigue guardando (pasada o vigente), aunque la web no lo muestra.

Uso, desde la carpeta del proyecto:
    .venv\\Scripts\\python.exe seed.py
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "citacion.db"

# Una lista por paciente, en el orden de su id.
# Cada fecha y cada hora son distintas: no hay un lote igual para todos.
# Las fechas de 2025 y las de 2026 anteriores al 22/12/2026 quedan como pasadas.
CITAS_POR_ORDEN = [
    [
        ("2025-02-03", "09:10", "primera", "pasada"),
        ("2025-08-19", "11:25", "sucesiva", "pasada"),
        ("2027-01-14", "10:05", "sucesiva", "vigente"),
        ("2027-05-27", "12:50", "sucesiva", "vigente"),
    ],
    [
        ("2025-04-16", "08:35", "primera", "pasada"),
        ("2026-01-22", "13:15", "sucesiva", "pasada"),
        ("2027-02-09", "09:45", "sucesiva", "vigente"),
    ],
    [
        ("2025-06-11", "10:20", "primera", "pasada"),
        ("2026-03-30", "16:05", "sucesiva", "pasada"),
        ("2026-10-14", "08:50", "sucesiva", "pasada"),
        ("2027-04-02", "11:10", "sucesiva", "vigente"),
    ],
    [
        ("2025-01-28", "12:40", "primera", "pasada"),
        ("2026-06-18", "09:55", "sucesiva", "pasada"),
        ("2027-08-23", "15:20", "sucesiva", "vigente"),
    ],
    [
        ("2025-09-09", "14:30", "primera", "pasada"),
        ("2026-02-17", "10:45", "sucesiva", "pasada"),
        ("2027-03-05", "08:15", "sucesiva", "vigente"),
        ("2027-11-16", "13:35", "sucesiva", "vigente"),
    ],
    [
        ("2025-11-25", "16:50", "primera", "pasada"),
        ("2026-07-07", "11:05", "sucesiva", "pasada"),
        ("2027-06-29", "09:25", "sucesiva", "vigente"),
    ],
]


def _slots_para(posicion, paciente_id):
    """3 o 4 citas. Los seis primeros pacientes usan la lista fija de arriba."""
    if posicion < len(CITAS_POR_ORDEN):
        return CITAS_POR_ORDEN[posicion]

    cantidad = 4 if paciente_id % 2 == 1 else 3
    slots = []
    for indice in range(cantidad):
        mes = ((paciente_id * 3 + indice * 4) % 12) + 1
        dia = ((paciente_id * 5 + indice * 7) % 27) + 1
        anio = 2025 + ((paciente_id + indice) % 3)
        hora = 8 + ((paciente_id + indice * 2) % 9)
        minuto = (paciente_id * 7 + indice * 13) % 60
        fecha = f"{anio:04d}-{mes:02d}-{dia:02d}"
        estado = "pasada" if fecha < "2026-12-22" else "vigente"
        tipo = "primera" if indice == 0 else "sucesiva"
        slots.append((fecha, f"{hora:02d}:{minuto:02d}", tipo, estado))
    return slots


def actualizar_citas():
    """Sustituye las citas repetidas por el calendario escalonado.

    Si se ejecuta otra vez y las citas ya son estas, no inserta duplicados.
    """
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"No encuentro la base de datos: {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")

    try:
        pacientes = conn.execute(
            "SELECT id, nombre, apellido_1, apellido_2 FROM pacientes ORDER BY id"
        ).fetchall()
        profesionales = conn.execute(
            "SELECT id, servicio, nombre_medico FROM profesionales ORDER BY id"
        ).fetchall()
        if not pacientes:
            raise RuntimeError("No hay pacientes en citacion.db.")
        if not profesionales:
            raise RuntimeError("No hay profesionales en citacion.db.")

        plan = []
        horas_usadas = set()
        for posicion, paciente in enumerate(pacientes):
            for indice, (fecha, hora, tipo_cita, estado) in enumerate(
                _slots_para(posicion, paciente["id"])
            ):
                marca = (fecha, hora)
                if marca in horas_usadas:
                    raise RuntimeError(f"Hora repetida en el calendario: {fecha} {hora}")
                horas_usadas.add(marca)
                profesional = profesionales[(paciente["id"] + indice) % len(profesionales)]
                plan.append(
                    {
                        "paciente_id": paciente["id"],
                        "profesional_id": profesional["id"],
                        "servicio": profesional["servicio"],
                        "tipo_cita": tipo_cita,
                        "fecha": fecha,
                        "hora": hora,
                        "estado": estado,
                    }
                )

        existentes = {
            (fila["paciente_id"], fila["fecha"], fila["hora"]): fila
            for fila in conn.execute("SELECT * FROM citas")
        }
        insertadas = 0
        actualizadas = 0
        for cita in plan:
            clave = (cita["paciente_id"], cita["fecha"], cita["hora"])
            fila = existentes.pop(clave, None)
            if fila is None:
                conn.execute(
                    """
                    INSERT INTO citas (
                        paciente_id, profesional_id, servicio, tipo_cita,
                        fecha, hora, estado
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        cita["paciente_id"],
                        cita["profesional_id"],
                        cita["servicio"],
                        cita["tipo_cita"],
                        cita["fecha"],
                        cita["hora"],
                        cita["estado"],
                    ),
                )
                insertadas += 1
                continue

            if (
                fila["profesional_id"] != cita["profesional_id"]
                or fila["servicio"] != cita["servicio"]
                or fila["tipo_cita"] != cita["tipo_cita"]
                or fila["estado"] != cita["estado"]
            ):
                conn.execute(
                    """
                    UPDATE citas
                    SET profesional_id = ?, servicio = ?, tipo_cita = ?, estado = ?
                    WHERE id = ?
                    """,
                    (
                        cita["profesional_id"],
                        cita["servicio"],
                        cita["tipo_cita"],
                        cita["estado"],
                        fila["id"],
                    ),
                )
                actualizadas += 1

        borradas = 0
        for fila in existentes.values():
            conn.execute("DELETE FROM citas WHERE id = ?", (fila["id"],))
            borradas += 1

        conn.commit()
        return insertadas, actualizadas, borradas, len(plan)
    finally:
        conn.close()


if __name__ == "__main__":
    insertadas, actualizadas, borradas, total = actualizar_citas()
    print(f"Base usada: {DB_PATH}")
    print(f"Citas nuevas: {insertadas}")
    print(f"Citas actualizadas: {actualizadas}")
    print(f"Citas antiguas retiradas: {borradas}")
    print(f"Citas que quedan en el calendario: {total}")
