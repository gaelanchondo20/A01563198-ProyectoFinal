# pip install flask
from flask import Flask, jsonify, request, send_from_directory
import sqlite3
import os
from datetime import datetime, timedelta, timezone

app = Flask(__name__)

DB_PATH = os.path.join(os.path.dirname(__file__), "boton.db")
MEXICO = timezone(timedelta(hours=-6))


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hora_actual():
    return datetime.now(MEXICO).isoformat(timespec="seconds")


@app.route("/")
def inicio():
    return jsonify({"mensaje": "API del boton Steren funcionando"}), 200


@app.route("/panel")
def panel():
    return send_from_directory(os.path.dirname(__file__), "panel.html")


@app.route("/eventos", methods=["GET"])
def obtener_eventos():
    conn = get_db_connection()
    filas = conn.execute("SELECT * FROM eventos ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(fila) for fila in filas]), 200


@app.route("/eventos/tipo/<tipo>", methods=["GET"])
def obtener_por_tipo(tipo):
    conn = get_db_connection()
    filas = conn.execute("SELECT * FROM eventos WHERE tipo = ? ORDER BY id DESC", (tipo,)).fetchall()
    conn.close()
    return jsonify([dict(fila) for fila in filas]), 200


@app.route("/eventos/indicadores", methods=["GET"])
def obtener_indicadores():
    hace_una_hora = (datetime.now(MEXICO) - timedelta(hours=1)).isoformat(timespec="seconds")
    hoy = datetime.now(MEXICO).date().isoformat()

    conn = get_db_connection()
    pendientes = conn.execute("SELECT COUNT(*) FROM eventos WHERE atendido = 0").fetchone()[0]
    ultima_hora = conn.execute("SELECT COUNT(*) FROM eventos WHERE timestamp >= ?", (hace_una_hora,)).fetchone()[0]
    total = conn.execute("SELECT COUNT(*) FROM eventos").fetchone()[0]
    enviadas = conn.execute("SELECT COUNT(*) FROM eventos WHERE notificado = 1").fetchone()[0]
    eventos_hoy = conn.execute("SELECT tipo, timestamp FROM eventos WHERE timestamp LIKE ?", (hoy + "%",)).fetchall()
    conn.close()

    por_hora = [{"hora": h, "boton": 0, "vibracion": 0} for h in range(24)]
    for evento in eventos_hoy:
        hora = int(evento["timestamp"][11:13])
        por_hora[hora][evento["tipo"]] += 1

    if total > 0:
        porcentaje = round(enviadas * 100 / total, 1)
    else:
        porcentaje = 0

    return jsonify({
        "alertas_pendientes": pendientes,
        "eventos_ultima_hora": ultima_hora,
        "notificaciones_entregadas": porcentaje,
        "eventos_por_hora": por_hora
    }), 200


@app.route("/eventos/<int:id>", methods=["GET"])
def obtener_evento(id):
    conn = get_db_connection()
    fila = conn.execute("SELECT * FROM eventos WHERE id = ?", (id,)).fetchone()
    conn.close()

    if fila is None:
        return jsonify({"mensaje": "Evento no encontrado"}), 404
    return jsonify(dict(fila)), 200


@app.route("/eventos", methods=["POST"])
def crear_evento():
    data = request.get_json()
    tipo = data.get("tipo", "boton")
    dispositivo = data.get("dispositivo", "esp32")
    codigo = data.get("codigo", 0)
    notificado = data.get("notificado", False)

    if tipo != "boton" and tipo != "vibracion":
        return jsonify({"mensaje": "El tipo debe ser boton o vibracion"}), 400

    conn = get_db_connection()
    cursor = conn.execute(
        "INSERT INTO eventos (tipo, dispositivo, codigo, notificado, timestamp) VALUES (?, ?, ?, ?, ?)",
        (tipo, dispositivo, codigo, notificado, hora_actual())
    )
    conn.commit()
    nuevo_id = cursor.lastrowid
    conn.close()

    return jsonify({"mensaje": "Evento creado con exito", "id": nuevo_id}), 201


@app.route("/eventos/<int:id>", methods=["PUT"])
def actualizar_evento(id):
    data = request.get_json()
    atendido = data.get("atendido")
    nota = data.get("nota", "")

    if atendido is None:
        return jsonify({"mensaje": "Falta el campo atendido"}), 400

    conn = get_db_connection()
    fila = conn.execute("SELECT * FROM eventos WHERE id = ?", (id,)).fetchone()
    if fila is None:
        conn.close()
        return jsonify({"mensaje": "Evento no encontrado"}), 404

    if atendido:
        atendido_en = hora_actual()
    else:
        atendido_en = None

    conn.execute(
        "UPDATE eventos SET atendido = ?, atendido_en = ?, nota = ? WHERE id = ?",
        (atendido, atendido_en, nota, id)
    )
    conn.commit()
    conn.close()

    return jsonify({"mensaje": "Evento actualizado con exito"}), 200


@app.route("/eventos/<int:id>", methods=["DELETE"])
def eliminar_evento(id):
    conn = get_db_connection()
    cursor = conn.execute("DELETE FROM eventos WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    if cursor.rowcount == 0:
        return jsonify({"mensaje": "Evento no encontrado"}), 404
    return jsonify({"mensaje": "Evento eliminado con exito"}), 200


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5004)
