"""
Capa de acceso a datos — SQLite via sqlite3.
Gestiona lotes, mediciones de variables y registros de atributos.
"""
import sqlite3
import os
from pathlib import Path

DB_PATH = Path("agrospc_data.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    # Tabla de lotes
    cur.execute("""
        CREATE TABLE IF NOT EXISTS lotes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo      TEXT    NOT NULL UNIQUE,
            producto    TEXT    NOT NULL,
            tipo        TEXT    NOT NULL CHECK(tipo IN ('variable','atributo')),
            variable    TEXT    NOT NULL,
            unidad      TEXT,
            analista    TEXT,
            lec_inf     REAL,
            lec_sup     REAL,
            lec_nominal REAL,
            subgrupo    INTEGER DEFAULT 5,
            fecha       TEXT    NOT NULL,
            notas       TEXT
        )
    """)

    # Mediciones para variables continuas (una fila = un subgrupo)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS mediciones (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            lote_id     INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
            subgrupo_n  INTEGER NOT NULL,
            valores     TEXT    NOT NULL,  -- JSON list
            fecha       TEXT    NOT NULL
        )
    """)

    # Registros para atributos (una fila = un subgrupo)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS atributos (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            lote_id     INTEGER NOT NULL REFERENCES lotes(id) ON DELETE CASCADE,
            subgrupo_n  INTEGER NOT NULL,
            n_inspecc   INTEGER NOT NULL,
            n_defectos  INTEGER NOT NULL,
            tipos_def   TEXT,  -- JSON {tipo: count}
            fecha       TEXT   NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ─── Lotes ─────────────────────────────────────────────────────────────
def insertar_lote(data: dict) -> int:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO lotes
            (codigo,producto,tipo,variable,unidad,analista,
             lec_inf,lec_sup,lec_nominal,subgrupo,fecha,notas)
        VALUES
            (:codigo,:producto,:tipo,:variable,:unidad,:analista,
             :lec_inf,:lec_sup,:lec_nominal,:subgrupo,:fecha,:notas)
    """, data)
    conn.commit()
    lid = cur.lastrowid
    conn.close()
    return lid


def obtener_lotes(tipo: str = None):
    conn = get_conn()
    cur = conn.cursor()
    if tipo:
        cur.execute("SELECT * FROM lotes WHERE tipo=? ORDER BY id DESC", (tipo,))
    else:
        cur.execute("SELECT * FROM lotes ORDER BY id DESC")
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def obtener_lote(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM lotes WHERE id=?", (lote_id,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def eliminar_lote(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM lotes WHERE id=?", (lote_id,))
    conn.commit()
    conn.close()


# ─── Mediciones ────────────────────────────────────────────────────────
def insertar_medicion(data: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO mediciones (lote_id, subgrupo_n, valores, fecha)
        VALUES (:lote_id, :subgrupo_n, :valores, :fecha)
    """, data)
    conn.commit()
    conn.close()


def obtener_mediciones(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM mediciones WHERE lote_id=? ORDER BY subgrupo_n", (lote_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def eliminar_mediciones(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM mediciones WHERE lote_id=?", (lote_id,))
    conn.commit()
    conn.close()


# ─── Atributos ─────────────────────────────────────────────────────────
def insertar_atributo(data: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO atributos (lote_id, subgrupo_n, n_inspecc, n_defectos, tipos_def, fecha)
        VALUES (:lote_id, :subgrupo_n, :n_inspecc, :n_defectos, :tipos_def, :fecha)
    """, data)
    conn.commit()
    conn.close()


def obtener_atributos(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM atributos WHERE lote_id=? ORDER BY subgrupo_n", (lote_id,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def eliminar_atributos_lote(lote_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM atributos WHERE lote_id=?", (lote_id,))
    conn.commit()
    conn.close()
