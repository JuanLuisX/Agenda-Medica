from flask import Flask, request, jsonify
from database import get_connection, init_db

app = Flask(__name__)
init_db()


# --- PACIENTES ---
@app.route("/pacientes", methods=["GET"])
def listar_pacientes():
    conn = get_connection()
    pacientes = conn.execute("SELECT * FROM pacientes ORDER BY nombre").fetchall()
    conn.close()
    return jsonify([dict(p) for p in pacientes])


@app.route("/pacientes", methods=["POST"])
def crear_paciente():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    cedula = (data.get("cedula") or "").strip()
    telefono = (data.get("telefono") or "").strip()

    if not nombre or not cedula:
        return jsonify({"error": "Nombre y cédula son obligatorios"}), 400

    try:
        conn = get_connection()
        conn.execute(
            "INSERT INTO pacientes (nombre, cedula, telefono) VALUES (?, ?, ?)",
            (nombre, cedula, telefono),
        )
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Paciente registrado con éxito"}), 201
    except Exception:
        return jsonify({"error": "Esa cédula ya está registrada o hubo un error"}), 400

 
# --- MÉDICOS ---
@app.route("/medicos", methods=["GET"])
def listar_medicos():
    conn = get_connection()
    medicos = conn.execute("SELECT * FROM medicos ORDER BY nombre").fetchall()
    conn.close()
    return jsonify([dict(m) for m in medicos])


@app.route("/medicos", methods=["POST"])
def crear_medico():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    especialidad = (data.get("especialidad") or "").strip()

    if not nombre or not especialidad:
        return jsonify({"error": "Nombre y especialidad son obligatorios"}), 400

    try:
        conn = get_connection()
        conn.execute(
            "INSERT INTO medicos (nombre, especialidad) VALUES (?, ?)",
            (nombre, especialidad),
        )
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Médico registrado con éxito"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


# --- CITAS ---
@app.route("/citas", methods=["GET"])
def listar_citas():
    conn = get_connection()
    query = """
        SELECT c.id, p.nombre AS paciente, m.nombre AS medico,
               m.especialidad, c.fecha, c.hora, c.motivo, c.estado
        FROM citas c
        JOIN pacientes p ON c.paciente_id = p.id
        JOIN medicos m ON c.medico_id = m.id
        ORDER BY c.fecha DESC, c.hora ASC
    """
    citas = conn.execute(query).fetchall()
    conn.close()
    return jsonify([dict(c) for c in citas])


@app.route("/citas", methods=["POST"])
def agendar_cita():
    data = request.get_json(silent=True) or {}
    conn = get_connection()

    choque = conn.execute(
        """
        SELECT id FROM citas
        WHERE medico_id = ? AND fecha = ? AND hora = ? AND estado = 'Programada'
        """,
        (data["medico_id"], data["fecha"], data["hora"]),
    ).fetchone()

    if choque:
        conn.close()
        return jsonify({"error": "El médico ya tiene una cita programada en ese horario."}), 409

    conn.execute(
        """
        INSERT INTO citas (paciente_id, medico_id, fecha, hora, motivo)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            data["paciente_id"],
            data["medico_id"],
            data["fecha"],
            data["hora"],
            data.get("motivo", ""),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify({"mensaje": "Cita agendada con éxito"}), 201


@app.route("/citas/<int:cita_id>/estado", methods=["PATCH"])
def cambiar_estado_cita(cita_id):
    data = request.get_json(silent=True) or {}
    nuevo_estado = data.get("estado", "Completada")
    conn = get_connection()
    conn.execute("UPDATE citas SET estado = ? WHERE id = ?", (nuevo_estado, cita_id))
    conn.commit()
    conn.close()
    return jsonify({"mensaje": f"Cita marcada como {nuevo_estado}"}), 200


@app.route("/citas/<int:cita_id>", methods=["DELETE"])
def eliminar_cita(cita_id):
    conn = get_connection()
    conn.execute("DELETE FROM citas WHERE id = ?", (cita_id,))
    conn.commit()
    conn.close()
    return jsonify({"mensaje": "Cita cancelada correctamente"}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)