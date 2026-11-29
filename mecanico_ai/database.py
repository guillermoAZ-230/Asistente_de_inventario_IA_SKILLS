import os
import random
import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "taller_mecanico.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Inicializa la base de datos con el esquema y datos iniciales de inventario si está vacía."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)

        # Migración segura: agregar columna diagnostico_preliminar si no existe
        try:
            cursor.execute("ALTER TABLE ordenes_servicio ADD COLUMN diagnostico_preliminar TEXT")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # Ya existe la columna

        # Sembrar inventario inicial si no existe ninguno
        cursor.execute("SELECT COUNT(*) as total FROM inventario")
        if cursor.fetchone()["total"] == 0:
            datos_inventario = [
                ("BAL-001", "Balatas delanteras cerámicas", "Frenos", 12, 650.0, "Estante A1"),
                ("BAL-002", "Balatas traseras", "Frenos", 8, 480.0, "Estante A2"),
                ("ACE-5W30", "Aceite sintético 5W-30 (Litro)", "Lubricantes", 35, 180.0, "Pasillo Central"),
                ("ACE-10W40", "Aceite multigrado 10W-40 (Litro)", "Lubricantes", 24, 140.0, "Pasillo Central"),
                ("FIL-ACE", "Filtro de aceite universal", "Filtros", 15, 120.0, "Estante B1"),
                ("FIL-AIRE", "Filtro de aire de motor", "Filtros", 10, 210.0, "Estante B2"),
                ("BUJ-IRID", "Bujía Iridium Platino", "Encendido", 40, 165.0, "Gaveta C3"),
                ("LIQ-FREN", "Líquido de frenos DOT 4 (500ml)", "Fluidos", 18, 95.0, "Estante A3"),
                ("ANTICONG", "Anticongelante listo para usar (Galón)", "Fluidos", 14, 230.0, "Piso Bodega"),
                ("BATT-12V", "Batería 12V 600 Amp", "Eléctrico", 5, 2100.0, "Estante E1"),
            ]
            cursor.executemany(
                """
                INSERT INTO inventario (codigo, nombre, categoria, stock, precio_unitario, ubicacion)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                datos_inventario,
            )
        conn.commit()


# =====================================================
# 1. GESTIÓN DE CLIENTES
# =====================================================
def registrar_cliente(nombre: str, telefono: Optional[str] = None, correo: Optional[str] = None) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO clientes (nombre, telefono, correo) VALUES (?, ?, ?)",
            (nombre.strip(), telefono, correo),
        )
        cliente_id = cursor.lastrowid
        conn.commit()
    return {"status": "ok", "cliente_id": cliente_id, "nombre": nombre, "telefono": telefono}


def buscar_cliente(criterio: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        param = f"%{criterio.strip()}%"
        cursor.execute(
            "SELECT * FROM clientes WHERE nombre LIKE ? OR telefono LIKE ? OR id = ?",
            (param, param, criterio if criterio.isdigit() else -1),
        )
        return [dict(row) for row in cursor.fetchall()]


def listar_clientes(limit: int = 20) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM clientes ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(row) for row in cursor.fetchall()]


def modificar_cliente(
    cliente_id: int,
    nombre: Optional[str] = None,
    telefono: Optional[str] = None,
    correo: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,))
        cliente = cursor.fetchone()
        if not cliente:
            return {"status": "error", "mensaje": f"Cliente con ID #{cliente_id} no existe."}

        nuevo_nombre = nombre.strip() if nombre else cliente["nombre"]
        nuevo_telefono = telefono.strip() if telefono is not None else cliente["telefono"]
        nuevo_correo = correo.strip() if correo is not None else cliente["correo"]

        cursor.execute(
            "UPDATE clientes SET nombre = ?, telefono = ?, correo = ? WHERE id = ?",
            (nuevo_nombre, nuevo_telefono, nuevo_correo, cliente_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Cliente #{cliente_id} modificado exitosamente.",
        "nombre": nuevo_nombre,
        "telefono": nuevo_telefono,
        "correo": nuevo_correo,
    }


def eliminar_cliente(cliente_id: int, confirmado: bool = False) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT nombre FROM clientes WHERE id = ?", (cliente_id,))
        cliente = cursor.fetchone()
        if not cliente:
            return {"status": "error", "mensaje": f"No se encontró cliente con ID #{cliente_id}."}

        if not confirmado:
            return {
                "status": "requiere_confirmacion",
                "operacion": "eliminar_cliente",
                "cliente_id": cliente_id,
                "nombre": cliente["nombre"],
                "mensaje": f"ADVERTENCIA: ¿Confirmas eliminar permanentemente al cliente '{cliente['nombre']}' (ID #{cliente_id}) y sus vehículos? Responde 'Sí, confirmar' para proceder o 'Cancelar'.",
            }

        cursor.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))
        conn.commit()

    return {"status": "ok", "mensaje": f"Cliente '{cliente['nombre']}' (ID #{cliente_id}) eliminado correctamente."}


# =====================================================
# 2. GESTIÓN DE VEHÍCULOS
# =====================================================
def registrar_vehiculo(
    cliente_id: int,
    marca: str,
    modelo: str,
    anio: Optional[int] = None,
    placas: Optional[str] = None,
    color: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        # Verificar que el cliente exista
        cursor.execute("SELECT nombre FROM clientes WHERE id = ?", (cliente_id,))
        cliente = cursor.fetchone()
        if not cliente:
            return {"status": "error", "mensaje": f"No existe un cliente con el ID {cliente_id}"}

        placas_clean = placas.strip().upper() if placas else None
        cursor.execute(
            """
            INSERT INTO vehiculos (cliente_id, marca, modelo, anio, placas, color)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cliente_id, marca.strip(), modelo.strip(), anio, placas_clean, color),
        )
        vehiculo_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "vehiculo_id": vehiculo_id,
        "propietario": cliente["nombre"],
        "vehiculo": f"{marca} {modelo} ({anio or 'S/A'})",
        "placas": placas_clean,
    }


def buscar_vehiculo(criterio: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        param = f"%{criterio.strip()}%"
        cursor.execute(
            """
            SELECT v.*, c.nombre as propietario, c.telefono as telefono_propietario
            FROM vehiculos v
            JOIN clientes c ON v.cliente_id = c.id
            WHERE v.placas LIKE ? OR v.marca LIKE ? OR v.modelo LIKE ? OR c.nombre LIKE ?
            """,
            (param, param, param, param),
        )
        return [dict(row) for row in cursor.fetchall()]


def listar_vehiculos(limit: int = 20) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT v.*, c.nombre as propietario
            FROM vehiculos v
            JOIN clientes c ON v.cliente_id = c.id
            ORDER BY v.id DESC LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]


def modificar_vehiculo(
    vehiculo_id: int,
    marca: Optional[str] = None,
    modelo: Optional[str] = None,
    anio: Optional[int] = None,
    placas: Optional[str] = None,
    color: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM vehiculos WHERE id = ?", (vehiculo_id,))
        veh = cursor.fetchone()
        if not veh:
            return {"status": "error", "mensaje": f"Vehículo con ID #{vehiculo_id} no encontrado."}

        nueva_marca = marca.strip() if marca else veh["marca"]
        nuevo_modelo = modelo.strip() if modelo else veh["modelo"]
        nuevo_anio = anio if anio is not None else veh["anio"]
        nuevas_placas = placas.strip().upper() if placas else veh["placas"]
        nuevo_color = color.strip() if color else veh["color"]

        cursor.execute(
            """
            UPDATE vehiculos
            SET marca = ?, modelo = ?, anio = ?, placas = ?, color = ?
            WHERE id = ?
            """,
            (nueva_marca, nuevo_modelo, nuevo_anio, nuevas_placas, nuevo_color, vehiculo_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Vehículo #{vehiculo_id} modificado exitosamente.",
        "vehiculo": f"{nueva_marca} {nuevo_modelo} ({nuevas_placas})",
    }


def eliminar_vehiculo(vehiculo_id: int, confirmado: bool = False) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT marca, modelo, placas FROM vehiculos WHERE id = ?", (vehiculo_id,))
        veh = cursor.fetchone()
        if not veh:
            return {"status": "error", "mensaje": f"Vehículo con ID #{vehiculo_id} no encontrado."}

        if not confirmado:
            return {
                "status": "requiere_confirmacion",
                "operacion": "eliminar_vehiculo",
                "vehiculo_id": vehiculo_id,
                "mensaje": f"ADVERTENCIA: ¿Confirmas eliminar permanentemente el vehículo {veh['marca']} {veh['modelo']} ({veh['placas']}) y sus órdenes asociadas? Responde 'Sí, confirmar' para proceder o 'Cancelar'.",
            }

        cursor.execute("DELETE FROM vehiculos WHERE id = ?", (vehiculo_id,))
        conn.commit()

    return {"status": "ok", "mensaje": f"Vehículo {veh['marca']} {veh['modelo']} ({veh['placas']}) eliminado correctamente."}


# =====================================================
# 3. ÓRDENES DE SERVICIO
# =====================================================
def crear_orden_servicio(
    vehiculo_id: int,
    descripcion_falla: str,
    kilometraje: Optional[int] = None,
    costo_estimado: float = 0.0,
    diagnostico_preliminar: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT v.marca, v.modelo, v.placas, c.nombre as cliente
            FROM vehiculos v
            JOIN clientes c ON v.cliente_id = c.id
            WHERE v.id = ?
            """,
            (vehiculo_id,),
        )
        veh = cursor.fetchone()
        if not veh:
            return {"status": "error", "mensaje": f"No se encontró vehículo con ID {vehiculo_id}"}

        cursor.execute(
            """
            INSERT INTO ordenes_servicio (vehiculo_id, descripcion_falla, diagnostico_preliminar, kilometraje, costo_estimado, estado)
            VALUES (?, ?, ?, ?, ?, 'recibido')
            """,
            (vehiculo_id, descripcion_falla.strip(), diagnostico_preliminar, kilometraje, costo_estimado),
        )
        orden_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "orden_id": orden_id,
        "vehiculo": f"{veh['marca']} {veh['modelo']} ({veh['placas'] or 'Sin placas'})",
        "cliente": veh["cliente"],
        "falla": descripcion_falla,
        "diagnostico_preliminar": diagnostico_preliminar,
        "estado": "recibido",
    }


def actualizar_estado_orden(orden_id: int, nuevo_estado: str) -> Dict[str, Any]:
    estados_validos = ["recibido", "en_proceso", "terminado", "entregado"]
    estado_normalizado = nuevo_estado.strip().lower()
    if estado_normalizado not in estados_validos:
        return {"status": "error", "mensaje": f"Estado '{nuevo_estado}' no válido. Opciones: {estados_validos}"}

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE ordenes_servicio
            SET estado = ?, fecha_actualizacion = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (estado_normalizado, orden_id),
        )
        if cursor.rowcount == 0:
            return {"status": "error", "mensaje": f"Orden #{orden_id} no encontrada."}
        conn.commit()

    return {"status": "ok", "orden_id": orden_id, "nuevo_estado": estado_normalizado}


def modificar_orden_servicio(
    orden_id: int,
    estado: Optional[str] = None,
    descripcion_falla: Optional[str] = None,
    costo_estimado: Optional[float] = None,
    kilometraje: Optional[int] = None,
    diagnostico_preliminar: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ordenes_servicio WHERE id = ?", (orden_id,))
        orden = cursor.fetchone()
        if not orden:
            return {"status": "error", "mensaje": f"Orden #{orden_id} no encontrada."}

        nuevo_estado = estado.strip().lower() if estado else orden["estado"]
        nueva_falla = descripcion_falla.strip() if descripcion_falla else orden["descripcion_falla"]
        nuevo_costo = costo_estimado if costo_estimado is not None else orden["costo_estimado"]
        nuevo_km = kilometraje if kilometraje is not None else orden["kilometraje"]
        nuevo_diag = diagnostico_preliminar.strip() if diagnostico_preliminar else orden["diagnostico_preliminar"]

        cursor.execute(
            """
            UPDATE ordenes_servicio
            SET estado = ?, descripcion_falla = ?, costo_estimado = ?, kilometraje = ?, diagnostico_preliminar = ?, fecha_actualizacion = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (nuevo_estado, nueva_falla, nuevo_costo, nuevo_km, nuevo_diag, orden_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Orden #{orden_id} actualizada exitosamente.",
        "orden_id": orden_id,
        "estado": nuevo_estado,
        "descripcion_falla": nueva_falla,
    }


def eliminar_orden_servicio(orden_id: int, confirmado: bool = False) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, descripcion_falla FROM ordenes_servicio WHERE id = ?", (orden_id,))
        orden = cursor.fetchone()
        if not orden:
            return {"status": "error", "mensaje": f"Orden #{orden_id} no encontrada."}

        if not confirmado:
            return {
                "status": "requiere_confirmacion",
                "operacion": "eliminar_orden_servicio",
                "orden_id": orden_id,
                "mensaje": f"ADVERTENCIA: ¿Confirmas eliminar permanentemente la orden de servicio #{orden_id} ('{orden['descripcion_falla']}')? Responde 'Sí, confirmar' para proceder o 'Cancelar'.",
            }

        cursor.execute("DELETE FROM ordenes_servicio WHERE id = ?", (orden_id,))
        conn.commit()

    return {"status": "ok", "mensaje": f"Orden de servicio #{orden_id} eliminada correctamente."}


def consultar_ordenes(estado: Optional[str] = None, criterio: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT o.*, v.marca, v.modelo, v.placas, c.nombre as cliente, c.telefono
            FROM ordenes_servicio o
            JOIN vehiculos v ON o.vehiculo_id = v.id
            JOIN clientes c ON v.cliente_id = c.id
            WHERE 1=1
        """
        params = []
        if estado:
            query += " AND o.estado = ?"
            params.append(estado.lower())
        if criterio:
            query += " AND (c.nombre LIKE ? OR v.placas LIKE ? OR o.descripcion_falla LIKE ? OR o.id = ?)"
            p = f"%{criterio}%"
            params.extend([p, p, p, criterio if criterio.isdigit() else -1])

        query += " ORDER BY o.id DESC LIMIT 10"
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


# =====================================================
# 4. INVENTARIO
# =====================================================
def consultar_inventario(producto_o_pieza: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        param = f"%{producto_o_pieza.strip()}%"
        cursor.execute(
            """
            SELECT * FROM inventario
            WHERE nombre LIKE ? OR codigo LIKE ? OR categoria LIKE ?
            LIMIT 10
            """,
            (param, param, param),
        )
        return [dict(row) for row in cursor.fetchall()]


def agregar_refaccion(
    nombre: str,
    stock: int = 0,
    precio_unitario: float = 0.0,
    categoria: Optional[str] = "General",
    codigo: Optional[str] = None,
    ubicacion: Optional[str] = "Almacén",
) -> Dict[str, Any]:
    """
    Agrega una nueva refacción o producto al inventario.
    El ID se genera automáticamente (AUTOINCREMENT).
    Si no se proporciona un código, se genera uno único automáticamente.
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # Generar código automático si no se proporcionó
        cod_final = codigo.strip().upper() if codigo else f"REF-{random.randint(1000, 9999)}"
        
        # Verificar que el código no colisione
        cursor.execute("SELECT id FROM inventario WHERE codigo = ?", (cod_final,))
        if cursor.fetchone():
            cod_final = f"REF-{random.randint(10000, 99999)}"

        cat_final = categoria.strip() if categoria else "General"
        ubi_final = ubicacion.strip() if ubicacion else "Almacén"

        cursor.execute(
            """
            INSERT INTO inventario (codigo, nombre, categoria, stock, precio_unitario, ubicacion)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (cod_final, nombre.strip(), cat_final, max(0, stock), max(0.0, precio_unitario), ubi_final),
        )
        producto_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Refacción '{nombre}' agregada exitosamente al inventario con ID #{producto_id}.",
        "producto_id": producto_id,
        "codigo": cod_final,
        "nombre": nombre,
        "stock": stock,
        "precio_unitario": precio_unitario,
        "categoria": cat_final,
    }


def modificar_refaccion(
    producto_id: int,
    nombre: Optional[str] = None,
    stock: Optional[int] = None,
    precio_unitario: Optional[float] = None,
    categoria: Optional[str] = None,
    ubicacion: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM inventario WHERE id = ?", (producto_id,))
        item = cursor.fetchone()
        if not item:
            return {"status": "error", "mensaje": f"Producto con ID #{producto_id} no existe en inventario."}

        nuevo_nombre = nombre.strip() if nombre else item["nombre"]
        nuevo_stock = stock if stock is not None else item["stock"]
        nuevo_precio = precio_unitario if precio_unitario is not None else item["precio_unitario"]
        nueva_cat = categoria.strip() if categoria else item["categoria"]
        nueva_ubi = ubicacion.strip() if ubicacion else item["ubicacion"]

        cursor.execute(
            """
            UPDATE inventario
            SET nombre = ?, stock = ?, precio_unitario = ?, categoria = ?, ubicacion = ?
            WHERE id = ?
            """,
            (nuevo_nombre, nuevo_stock, nuevo_precio, nueva_cat, nueva_ubi, producto_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Refacción #{producto_id} '{nuevo_nombre}' actualizada.",
        "stock": nuevo_stock,
        "precio": nuevo_precio,
    }


def eliminar_refaccion(producto_id: int, confirmado: bool = False) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT codigo, nombre FROM inventario WHERE id = ?", (producto_id,))
        item = cursor.fetchone()
        if not item:
            return {"status": "error", "mensaje": f"Producto con ID #{producto_id} no existe."}

        if not confirmado:
            return {
                "status": "requiere_confirmacion",
                "operacion": "eliminar_refaccion",
                "producto_id": producto_id,
                "mensaje": f"ADVERTENCIA: ¿Confirmas eliminar la refacción '{item['nombre']}' ({item['codigo']}) del almacén? Responde 'Sí, confirmar' para proceder o 'Cancelar'.",
            }

        cursor.execute("DELETE FROM inventario WHERE id = ?", (producto_id,))
        conn.commit()

    return {"status": "ok", "mensaje": f"Refacción '{item['nombre']}' ({item['codigo']}) eliminada del inventario."}


def registrar_movimiento_inventario(
    producto_id: int,
    tipo_movimiento: str,
    cantidad: int,
    motivo: Optional[str] = None,
    orden_id: Optional[int] = None,
) -> Dict[str, Any]:
    tipo = tipo_movimiento.strip().lower()
    if tipo not in ["entrada", "salida", "ajuste"]:
        return {"status": "error", "mensaje": "Tipo de movimiento debe ser 'entrada' o 'salida'."}

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT stock, nombre FROM inventario WHERE id = ?", (producto_id,))
        item = cursor.fetchone()
        if not item:
            return {"status": "error", "mensaje": f"Producto con ID {producto_id} no encontrado."}

        stock_actual = item["stock"]
        if tipo == "salida" and stock_actual < cantidad:
            return {
                "status": "error",
                "mensaje": f"Stock insuficiente. Disponible: {stock_actual}, Solicitado: {cantidad}",
            }

        nuevo_stock = stock_actual + cantidad if tipo == "entrada" else stock_actual - cantidad

        cursor.execute("UPDATE inventario SET stock = ? WHERE id = ?", (nuevo_stock, producto_id))
        cursor.execute(
            """
            INSERT INTO movimientos_inventario (producto_id, orden_id, tipo_movimiento, cantidad, motivo)
            VALUES (?, ?, ?, ?, ?)
            """,
            (producto_id, orden_id, tipo, cantidad, motivo),
        )
        conn.commit()

    return {
        "status": "ok",
        "producto": item["nombre"],
        "movimiento": tipo,
        "cantidad": cantidad,
        "stock_restante": nuevo_stock,
    }


def listar_todo_inventario() -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM inventario ORDER BY categoria, nombre")
        return [dict(row) for row in cursor.fetchall()]
