import hashlib
import sqlite3
from typing import Optional, Tuple

DB_PATH = "usuarios.db"


def init_db():
    """Inicializa las tablas de usuarios e historial de skills si no existen."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS historial_generaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER NOT NULL,
            tema_solicitado TEXT NOT NULL,
            skill_usada TEXT NOT NULL,
            salida TEXT NOT NULL,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (usuario_id) REFERENCES usuarios (id)
        )
        """
    )
    conn.commit()
    conn.close()


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()


def registrar_usuario(username: str, password: str) -> Tuple[bool, str]:
    if not username or not password:
        return False, "Usuario y contraseña no pueden estar vacíos."

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (username, password_hash) VALUES (?, ?)",
            (username.strip().lower(), _hash_password(password)),
        )
        conn.commit()
        return True, "Registro exitoso. Ya puedes iniciar sesión."
    except sqlite3.IntegrityError:
        return False, "El nombre de usuario ya está registrado."
    finally:
        conn.close()


def autenticar_usuario(username: str, password: str) -> Optional[int]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, password_hash FROM usuarios WHERE username = ?",
        (username.strip().lower(),),
    )
    row = cursor.fetchone()
    conn.close()

    if row and row[1] == _hash_password(password):
        return row[0]
    return None


def registrar_resultado(usuario_id: int, tema: str, skill: str, salida: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO historial_generaciones (usuario_id, tema_solicitado, skill_usada, salida)
        VALUES (?, ?, ?, ?)
        """,
        (usuario_id, tema, skill, salida),
    )
    conn.commit()
    conn.close()

