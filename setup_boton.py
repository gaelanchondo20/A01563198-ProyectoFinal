# Crea la base de datos boton.db con la tabla eventos.
# Correr una sola vez antes de iniciar api_boton.py:  python3 setup_boton.py
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "boton.db")

conn = sqlite3.connect(DB_PATH)
conn.execute("""
    CREATE TABLE IF NOT EXISTS eventos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT NOT NULL DEFAULT 'boton',
        dispositivo TEXT NOT NULL,
        codigo INTEGER NOT NULL,
        notificado INTEGER NOT NULL,
        timestamp TEXT NOT NULL,
        atendido INTEGER NOT NULL DEFAULT 0,
        atendido_en TEXT,
        nota TEXT
    )
""")
conn.commit()
conn.close()

print("Base de datos boton.db lista")
