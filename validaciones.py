from datetime import datetime


def _existe_paciente(conn, paciente_id):
    if not paciente_id:
        return False
    row = conn.execute("SELECT 1 FROM pacientes WHERE id = ?", (paciente_id,)).fetchone()
    return row is not None


def _existe_profesional_en_servicio(conn, profesional_id, servicio):
    if not profesional_id or not servicio:
        return False
    row = conn.execute(
        "SELECT 1 FROM profesionales WHERE id = ? AND servicio = ?",
        (profesional_id, servicio),
    ).fetchone()
    return row is not None


def _formato_fecha_valido(fecha):
    try:
        datetime.strptime(fecha, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def _formato_hora_valido(hora):
    try:
        datetime.strptime(hora, "%H:%M")
        return True
    except (TypeError, ValueError):
        return False


def validar_cita(
    conn,
    paciente_id,
    profesional_id,
    servicio,
    tipo_cita,
    fecha,
    hora,
    confirmar_duplicidad=False,
    excluir_cita_id=None,
):
    if not all([paciente_id, profesional_id, servicio, tipo_cita, fecha, hora]):
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "Faltan datos obligatorios para registrar la cita.",
        }

    if tipo_cita not in ("primera", "sucesiva"):
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "El tipo de cita debe ser 'primera' o 'sucesiva'.",
        }

    if not _formato_fecha_valido(fecha) or not _formato_hora_valido(hora):
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "Formato de fecha (YYYY-MM-DD) o hora (HH:MM) no válido.",
        }

    if not _existe_paciente(conn, paciente_id):
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "El paciente indicado no existe.",
        }

    if not _existe_profesional_en_servicio(conn, profesional_id, servicio):
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "El profesional no existe o no pertenece al servicio indicado.",
        }

    bloqueo = conn.execute(
        """
        SELECT motivo FROM agendas_bloqueadas
        WHERE profesional_id = ? AND fecha = ?
        """,
        (profesional_id, fecha),
    ).fetchone()
    if bloqueo is not None:
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": f"Agenda bloqueada ({bloqueo['motivo']}). Elija otra fecha.",
        }

    sql_solape = """
        SELECT id FROM citas
        WHERE profesional_id = ? AND fecha = ? AND hora = ? AND estado = 'vigente'
    """
    params_solape = [profesional_id, fecha, hora]
    if excluir_cita_id is not None:
        sql_solape += " AND id != ?"
        params_solape.append(excluir_cita_id)

    if conn.execute(sql_solape, params_solape).fetchone() is not None:
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "Ya existe una cita vigente en ese hueco para el profesional.",
        }

    sql_dup = """
        SELECT id, fecha, hora FROM citas
        WHERE paciente_id = ? AND servicio = ? AND estado = 'vigente'
    """
    params_dup = [paciente_id, servicio]
    if excluir_cita_id is not None:
        sql_dup += " AND id != ?"
        params_dup.append(excluir_cita_id)

    duplicada = conn.execute(sql_dup, params_dup).fetchone()
    if duplicada is not None and not confirmar_duplicidad:
        return {
            "ok": False,
            "bloqueado": False,
            "aviso_duplicidad": True,
            "motivo": (
                f"El paciente ya tiene una cita vigente en {servicio} "
                f"el {duplicada['fecha']} a las {duplicada['hora']}."
            ),
        }

    return {"ok": True, "bloqueado": False, "aviso_duplicidad": duplicada is not None, "motivo": "Cita válida."}


def validar_modificacion_cita(
    conn,
    cita_id,
    profesional_id,
    servicio,
    tipo_cita,
    fecha,
    hora,
    confirmar_duplicidad=False,
):
    cita = conn.execute(
        "SELECT id, paciente_id, estado FROM citas WHERE id = ?",
        (cita_id,),
    ).fetchone()
    if cita is None:
        return {"ok": False, "bloqueado": True, "aviso_duplicidad": False, "motivo": "La cita no existe."}
    if cita["estado"] != "vigente":
        return {
            "ok": False,
            "bloqueado": True,
            "aviso_duplicidad": False,
            "motivo": "Solo se pueden modificar citas vigentes.",
        }

    return validar_cita(
        conn=conn,
        paciente_id=cita["paciente_id"],
        profesional_id=profesional_id,
        servicio=servicio,
        tipo_cita=tipo_cita,
        fecha=fecha,
        hora=hora,
        confirmar_duplicidad=confirmar_duplicidad,
        excluir_cita_id=cita_id,
    )


def validar_anulacion_cita(conn, cita_id, motivo, confirmada):
    if not confirmada:
        return {"ok": False, "motivo": "Debe confirmar explícitamente la anulación."}
    if not motivo or not motivo.strip():
        return {"ok": False, "motivo": "Debe indicar un motivo de anulación."}

    cita = conn.execute("SELECT id, estado FROM citas WHERE id = ?", (cita_id,)).fetchone()
    if cita is None:
        return {"ok": False, "motivo": "La cita no existe."}
    if cita["estado"] != "vigente":
        return {"ok": False, "motivo": "La cita ya no está vigente."}

    return {"ok": True, "motivo": "Anulación válida."}