import sqlite3
import pytest

from db import init_db, DB_PATH
from validaciones import (
    validar_anulacion_cita,
    validar_cita,
    validar_modificacion_cita,
)


@pytest.fixture
def conn_bd(tmp_path, monkeypatch):
    ruta_test = tmp_path / "citacion_test.db"
    monkeypatch.setattr("db.DB_PATH", ruta_test)
    init_db()
    conn = sqlite3.connect(ruta_test)
    conn.row_factory = sqlite3.Row
    yield conn
    conn.close()


def _id_profesional(conn, nombre_medico):
    return conn.execute(
        "SELECT id FROM profesionales WHERE nombre_medico = ?",
        (nombre_medico,),
    ).fetchone()["id"]


def _id_paciente(conn, dni):
    return conn.execute("SELECT id FROM pacientes WHERE dni = ?", (dni,)).fetchone()["id"]


def test_rechaza_datos_obligatorios(conn_bd):
    molina_id = _id_profesional(conn_bd, "Dra. Molina")
    manuel_id = _id_paciente(conn_bd, "45154215D")

    res = validar_cita(
        conn=conn_bd,
        paciente_id=manuel_id,
        profesional_id=molina_id,
        servicio="",
        tipo_cita="sucesiva",
        fecha="2027-01-22",
        hora="10:00",
    )
    assert res["ok"] is False
    assert res["bloqueado"] is True


def test_rechaza_agenda_bloqueada_molina(conn_bd):
    molina_id = _id_profesional(conn_bd, "Dra. Molina")
    manuel_id = _id_paciente(conn_bd, "45154215D")

    res = validar_cita(
        conn=conn_bd,
        paciente_id=manuel_id,
        profesional_id=molina_id,
        servicio="Neurología",
        tipo_cita="sucesiva",
        fecha="2027-01-15",
        hora="10:00",
    )
    assert res["ok"] is False
    assert res["bloqueado"] is True
    assert "bloqueada" in res["motivo"].lower()


def test_rechaza_solapamiento_mismo_hueco(conn_bd):
    gil_id = _id_profesional(conn_bd, "Dra. Gil")
    manuel_2_id = _id_paciente(conn_bd, "77528410A")

    res = validar_cita(
        conn=conn_bd,
        paciente_id=manuel_2_id,
        profesional_id=gil_id,
        servicio="Respiratorio",
        tipo_cita="primera",
        fecha="2027-01-12",
        hora="12:00",
    )
    assert res["ok"] is False
    assert res["bloqueado"] is True


def test_avisa_duplicidad_y_permite_confirmar(conn_bd):
    gil_id = _id_profesional(conn_bd, "Dra. Gil")
    jose_id = _id_paciente(conn_bd, "44786548C")

    res_aviso = validar_cita(
        conn=conn_bd,
        paciente_id=jose_id,
        profesional_id=gil_id,
        servicio="Respiratorio",
        tipo_cita="sucesiva",
        fecha="2027-01-18",
        hora="09:00",
        confirmar_duplicidad=False,
    )
    assert res_aviso["ok"] is False
    assert res_aviso["aviso_duplicidad"] is True
    assert res_aviso["bloqueado"] is False

    res_ok = validar_cita(
        conn=conn_bd,
        paciente_id=jose_id,
        profesional_id=gil_id,
        servicio="Respiratorio",
        tipo_cita="sucesiva",
        fecha="2027-01-18",
        hora="09:00",
        confirmar_duplicidad=True,
    )
    assert res_ok["ok"] is True


def test_modificar_cita_excluye_propio_hueco(conn_bd):
    cita = conn_bd.execute(
        "SELECT id, profesional_id, servicio, tipo_cita, fecha, hora FROM citas LIMIT 1"
    ).fetchone()

    res = validar_modificacion_cita(
        conn=conn_bd,
        cita_id=cita["id"],
        profesional_id=cita["profesional_id"],
        servicio=cita["servicio"],
        tipo_cita=cita["tipo_cita"],
        fecha=cita["fecha"],
        hora=cita["hora"],
    )
    assert res["ok"] is True


def test_validar_anulacion_requiere_motivo_y_confirmacion(conn_bd):
    cita_id = conn_bd.execute("SELECT id FROM citas LIMIT 1").fetchone()["id"]

    assert validar_anulacion_cita(conn_bd, cita_id, "", True)["ok"] is False
    assert validar_anulacion_cita(conn_bd, cita_id, "Cambio de fecha", False)["ok"] is False
    assert validar_anulacion_cita(conn_bd, cita_id, "Cambio de fecha", True)["ok"] is True