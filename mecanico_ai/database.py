import os
import random
import re
import sqlite3
from typing import Any, Dict, List, Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "taller_mecanico.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


def normalizar_placas(placas: Optional[str]) -> Optional[str]:
    """
    Limpia y formatea las placas agrupando cada 3 caracteres alfanuméricos con guion alto.
    Ejemplo: 'ABC123D' -> 'ABC-123-D', 'abc 123' -> 'ABC-123', 'XYZ-998-A' -> 'XYZ-998-A'.
    """
    if not placas:
        return None
    limpia = re.sub(r"[^A-Za-z0-9]", "", str(placas)).upper()
    if not limpia:
        return None
    bloques = [limpia[i:i+3] for i in range(0, len(limpia), 3)]
    return "-".join(bloques)


def init_db() -> None:
    """Inicializa la base de datos con el esquema y datos iniciales de inventario si está vacía."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)

        # Migración segura: agregar columnas si no existen
        try:
            cursor.execute("ALTER TABLE ordenes_servicio ADD COLUMN diagnostico_preliminar TEXT")
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("ALTER TABLE ordenes_servicio ADD COLUMN costo_inicial REAL DEFAULT 0.0")
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("ALTER TABLE ordenes_servicio ADD COLUMN costo_total REAL DEFAULT 0.0")
        except sqlite3.OperationalError:
            pass

        # Crear tabla de refacciones asignadas a órdenes si no existe
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS orden_refacciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                orden_id INTEGER NOT NULL,
                refaccion_id INTEGER NOT NULL,
                cantidad INTEGER NOT NULL DEFAULT 1,
                precio_unitario REAL NOT NULL DEFAULT 0.0,
                subtotal REAL NOT NULL DEFAULT 0.0,
                fecha DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (orden_id) REFERENCES ordenes_servicio(id) ON DELETE CASCADE,
                FOREIGN KEY (refaccion_id) REFERENCES inventario(id)
            )
            """
        )

        # Inicializar costo_inicial y costo_total para órdenes previas
        cursor.execute("UPDATE ordenes_servicio SET costo_inicial = costo_estimado WHERE costo_inicial IS NULL OR costo_inicial = 0.0")
        cursor.execute("UPDATE ordenes_servicio SET costo_total = costo_inicial WHERE costo_total IS NULL OR costo_total = 0.0")
        conn.commit()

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
    if not nombre or not nombre.strip():
        return {"status": "error", "mensaje": "El nombre del cliente es obligatorio."}

    tel_clean = telefono.strip() if telefono and telefono.strip() else None
    correo_clean = correo.strip() if correo and correo.strip() else None

    # Regla: Nombre obligatorio, y teléfono o correo (cualquiera o ambos)
    if not tel_clean and not correo_clean:
        return {
            "status": "error",
            "mensaje": "El cliente debe contar con al menos un medio de contacto (teléfono o correo electrónico, o ambos).",
        }

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO clientes (nombre, telefono, correo) VALUES (?, ?, ?)",
            (nombre.strip(), tel_clean, correo_clean),
        )
        cliente_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Cliente '{nombre.strip()}' registrado exitosamente con ID #{cliente_id}.",
        "cliente_id": cliente_id,
        "nombre": nombre.strip(),
        "telefono": tel_clean,
        "correo": correo_clean,
    }


def buscar_cliente(criterio: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        param = f"%{criterio.strip()}%"
        cursor.execute(
            "SELECT * FROM clientes WHERE nombre LIKE ? OR telefono LIKE ? OR id = ?",
            (param, param, criterio if criterio.isdigit() else -1),
        )
        return [dict(row) for row in cursor.fetchall()]


def listar_clientes(limit: int = 50) -> List[Dict[str, Any]]:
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

        nuevo_nombre = nombre.strip() if nombre and nombre.strip() else cliente["nombre"]
        nuevo_telefono = telefono.strip() if telefono is not None and telefono.strip() else cliente["telefono"]
        nuevo_correo = correo.strip() if correo is not None and correo.strip() else cliente["correo"]

        if not nuevo_telefono and not nuevo_correo:
            return {
                "status": "error",
                "mensaje": "No se pueden eliminar ambos medios de contacto. Debe conservar al menos teléfono o correo.",
            }

        cursor.execute(
            "UPDATE clientes SET nombre = ?, telefono = ?, correo = ? WHERE id = ?",
            (nuevo_nombre, nuevo_telefono, nuevo_correo, cliente_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Cliente #{cliente_id} ('{nuevo_nombre}') actualizado exitosamente.",
        "cliente_id": cliente_id,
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
    cliente_id: Any,
    marca: str,
    modelo: str,
    placas: str,
    anio: Optional[int] = None,
    color: Optional[str] = None,
) -> Dict[str, Any]:
    # Validación de parámetros obligatorios
    if not marca or not str(marca).strip():
        return {"status": "error", "mensaje": "La marca del vehículo es obligatoria."}
    if not modelo or not str(modelo).strip():
        return {"status": "error", "mensaje": "El modelo del vehículo es obligatorio."}
    if not placas or not str(placas).strip():
        return {"status": "error", "mensaje": "Las placas del vehículo son obligatorias."}

    placas_formateadas = normalizar_placas(placas)
    if not placas_formateadas:
        return {"status": "error", "mensaje": "Formato de placas no válido. Ingresa caracteres alfanuméricos."}

    with get_connection() as conn:
        cursor = conn.cursor()

        # Resolver cliente_id si se pasó un nombre o string
        c_id = None
        if isinstance(cliente_id, int) or (isinstance(cliente_id, str) and cliente_id.isdigit()):
            c_id = int(cliente_id)
            cursor.execute("SELECT id, nombre FROM clientes WHERE id = ?", (c_id,))
            cliente = cursor.fetchone()
        else:
            # Buscar cliente por nombre
            cursor.execute("SELECT id, nombre FROM clientes WHERE nombre LIKE ? ORDER BY id DESC LIMIT 1", (f"%{str(cliente_id).strip()}%",))
            cliente = cursor.fetchone()
            if cliente:
                c_id = cliente["id"]

        if not cliente or not c_id:
            return {
                "status": "error",
                "mensaje": f"No se encontró un cliente válido ('{cliente_id}'). Un vehículo no puede existir sin dueño.",
            }

        # Validar que las placas no estén duplicadas
        cursor.execute("SELECT id, marca, modelo FROM vehiculos WHERE placas = ?", (placas_formateadas,))
        existente = cursor.fetchone()
        if existente:
            return {
                "status": "error",
                "mensaje": f"Ya existe un vehículo registrado con las placas {placas_formateadas} ({existente['marca']} {existente['modelo']}).",
            }

        color_clean = color.strip() if color and str(color).strip() else None

        cursor.execute(
            """
            INSERT INTO vehiculos (cliente_id, marca, modelo, anio, placas, color)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (c_id, marca.strip(), modelo.strip(), anio, placas_formateadas, color_clean),
        )
        vehiculo_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Vehículo {marca.strip()} {modelo.strip()} ({placas_formateadas}) registrado exitosamente con ID #{vehiculo_id}.",
        "vehiculo_id": vehiculo_id,
        "propietario": cliente["nombre"],
        "vehiculo": f"{marca.strip()} {modelo.strip()} ({anio or 'S/A'})",
        "placas": placas_formateadas,
        "color": color_clean,
    }


def buscar_vehiculo(criterio: str) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        criterio_placa = normalizar_placas(criterio) or criterio
        param = f"%{criterio.strip()}%"
        param_placa = f"%{criterio_placa.strip()}%"
        cursor.execute(
            """
            SELECT v.*, c.nombre as propietario, c.telefono as telefono_propietario
            FROM vehiculos v
            JOIN clientes c ON v.cliente_id = c.id
            WHERE v.placas LIKE ? OR v.placas LIKE ? OR v.marca LIKE ? OR v.modelo LIKE ? OR c.nombre LIKE ?
            """,
            (param, param_placa, param, param, param),
        )
        return [dict(row) for row in cursor.fetchall()]


def listar_vehiculos(limit: int = 50) -> List[Dict[str, Any]]:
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
    vehiculo_id: Optional[int] = None,
    placas_identificador: Optional[str] = None,
    marca: Optional[str] = None,
    modelo: Optional[str] = None,
    anio: Optional[int] = None,
    placas: Optional[str] = None,
    color: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()

        # Localizar el vehículo por ID o por placas
        veh = None
        if vehiculo_id:
            cursor.execute("SELECT * FROM vehiculos WHERE id = ?", (vehiculo_id,))
            veh = cursor.fetchone()

        if not veh and placas_identificador:
            placa_norm = normalizar_placas(placas_identificador)
            cursor.execute("SELECT * FROM vehiculos WHERE placas = ? OR placas LIKE ?", (placa_norm, f"%{placas_identificador.strip()}%"))
            veh = cursor.fetchone()

        if not veh:
            return {"status": "error", "mensaje": "Vehículo no encontrado por ID ni por placas."}

        v_id = veh["id"]
        nueva_marca = marca.strip() if marca and str(marca).strip() else veh["marca"]
        nuevo_modelo = modelo.strip() if modelo and str(modelo).strip() else veh["modelo"]
        nuevo_anio = anio if anio is not None else veh["anio"]
        nuevo_color = color.strip() if color and str(color).strip() else veh["color"]

        nuevas_placas = veh["placas"]
        if placas and str(placas).strip():
            nuevas_placas = normalizar_placas(placas)
            # Validar que no pertenezcan a otro auto
            cursor.execute("SELECT id FROM vehiculos WHERE placas = ? AND id != ?", (nuevas_placas, v_id))
            if cursor.fetchone():
                return {"status": "error", "mensaje": f"Las placas {nuevas_placas} ya están asignadas a otro vehículo."}

        cursor.execute(
            """
            UPDATE vehiculos
            SET marca = ?, modelo = ?, anio = ?, placas = ?, color = ?
            WHERE id = ?
            """,
            (nueva_marca, nuevo_modelo, nuevo_anio, nuevas_placas, nuevo_color, v_id),
        )
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Vehículo #{v_id} ({nueva_marca} {nuevo_modelo} - {nuevas_placas}) actualizado con éxito. Color: {nuevo_color}.",
        "vehiculo_id": v_id,
        "vehiculo": f"{nueva_marca} {nuevo_modelo} ({nuevas_placas})",
        "color": nuevo_color,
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
    vehiculo_id: Optional[int] = None,
    placas: Optional[str] = None,
    descripcion_falla: str = "",
    kilometraje: Optional[int] = None,
    costo_estimado: Optional[float] = None,
    costo_inicial: Optional[float] = None,
    diagnostico_preliminar: Optional[str] = None,
) -> Dict[str, Any]:
    if not descripcion_falla or not str(descripcion_falla).strip():
        return {"status": "error", "mensaje": "La descripción de la falla o servicio es obligatoria."}

    # Definir costo inicial / base
    c_ini = 0.0
    if costo_inicial is not None:
        c_ini = float(costo_inicial)
    elif costo_estimado is not None:
        c_ini = float(costo_estimado)

    with get_connection() as conn:
        cursor = conn.cursor()

        veh = None
        if vehiculo_id:
            cursor.execute(
                """
                SELECT v.id, v.marca, v.modelo, v.placas, c.nombre as cliente
                FROM vehiculos v
                JOIN clientes c ON v.cliente_id = c.id
                WHERE v.id = ?
                """,
                (vehiculo_id,),
            )
            veh = cursor.fetchone()

        if not veh and placas:
            placa_norm = normalizar_placas(placas)
            cursor.execute(
                """
                SELECT v.id, v.marca, v.modelo, v.placas, c.nombre as cliente
                FROM vehiculos v
                JOIN clientes c ON v.cliente_id = c.id
                WHERE v.placas = ? OR v.placas LIKE ?
                ORDER BY v.id DESC LIMIT 1
                """,
                (placa_norm, f"%{str(placas).strip()}%"),
            )
            veh = cursor.fetchone()

        if not veh:
            return {"status": "error", "mensaje": f"No se encontró vehículo con ID {vehiculo_id} ni con placas '{placas}'."}

        v_id = veh["id"]
        cursor.execute(
            """
            INSERT INTO ordenes_servicio (vehiculo_id, descripcion_falla, diagnostico_preliminar, kilometraje, costo_estimado, costo_inicial, costo_total, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'recibido')
            """,
            (v_id, descripcion_falla.strip(), diagnostico_preliminar, kilometraje, c_ini, c_ini, c_ini),
        )
        orden_id = cursor.lastrowid
        conn.commit()

    return {
        "status": "ok",
        "mensaje": f"Orden de servicio #{orden_id} creada exitosamente para {veh['marca']} {veh['modelo']} ({veh['placas']}). Costo inicial: ${c_ini:.2f} MXN.",
        "orden_id": orden_id,
        "vehiculo": f"{veh['marca']} {veh['modelo']} ({veh['placas']})",
        "cliente": veh["cliente"],
        "falla": descripcion_falla,
        "diagnostico_preliminar": diagnostico_preliminar,
        "costo_inicial": c_ini,
        "costo_total": c_ini,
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

    return {"status": "ok", "mensaje": f"Orden #{orden_id} actualizada a estado '{estado_normalizado}'.", "orden_id": orden_id, "nuevo_estado": estado_normalizado}


def modificar_orden_servicio(
    orden_id: Optional[int] = None,
    placas: Optional[str] = None,
    estado: Optional[str] = None,
    descripcion_falla: Optional[str] = None,
    costo_estimado: Optional[float] = None,
    costo_inicial: Optional[float] = None,
    kilometraje: Optional[int] = None,
    diagnostico_preliminar: Optional[str] = None,
) -> Dict[str, Any]:
    with get_connection() as conn:
        cursor = conn.cursor()

        orden = None
        if orden_id:
            cursor.execute("SELECT * FROM ordenes_servicio WHERE id = ?", (orden_id,))
            orden = cursor.fetchone()

        if not orden and placas:
            placa_norm = normalizar_placas(placas)
            cursor.execute(
                """
                SELECT o.* FROM ordenes_servicio o
                JOIN vehiculos v ON o.vehiculo_id = v.id
                WHERE v.placas = ? OR v.placas LIKE ?
                ORDER BY o.id DESC LIMIT 1
                """,
                (placa_norm, f"%{str(placas).strip()}%"),
            )
            orden = cursor.fetchone()

        if not orden:
            return {"status": "error", "mensaje": f"Orden no encontrada por ID ni por placas '{placas}'."}

        o_id = orden["id"]
        nuevo_estado = estado.strip().lower() if estado and str(estado).strip() else orden["estado"]
        nueva_falla = descripcion_falla.strip() if descripcion_falla and str(descripcion_falla).strip() else orden["descripcion_falla"]
        
        # Actualización de costo inicial si se proporciona
        costo_actual = orden["costo_inicial"] if "costo_inicial" in orden.keys() and orden["costo_inicial"] is not None else (orden["costo_estimado"] or 0.0)
        if costo_inicial is not None:
            nuevo_costo = float(costo_inicial)
        elif costo_estimado is not None:
            nuevo_costo = float(costo_estimado)
        else:
            nuevo_costo = costo_actual

        nuevo_km = kilometraje if kilometraje is not None else orden["kilometraje"]
        nuevo_diag = diagnostico_preliminar.strip() if diagnostico_preliminar and str(diagnostico_preliminar).strip() else orden["diagnostico_preliminar"]

        cursor.execute(
            """
            UPDATE ordenes_servicio
            SET estado = ?, descripcion_falla = ?, costo_estimado = ?, costo_inicial = ?, kilometraje = ?, diagnostico_preliminar = ?, fecha_actualizacion = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (nuevo_estado, nueva_falla, nuevo_costo, nuevo_costo, nuevo_km, nuevo_diag, o_id),
        )
        conn.commit()

        # Recalcular total sumando refacciones existentes
        nuevo_total = recalcular_costo_total_orden(o_id, conn)

    return {
        "status": "ok",
        "mensaje": f"Orden #{o_id} actualizada exitosamente. Estado: {nuevo_estado}, Costo inicial: ${nuevo_costo:.2f}, Costo total: ${nuevo_total:.2f}.",
        "orden_id": o_id,
        "estado": nuevo_estado,
        "costo_inicial": nuevo_costo,
        "costo_total": nuevo_total,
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

        # Al eliminar orden, reintegrar stock de las refacciones asignadas
        cursor.execute("SELECT refaccion_id, cantidad FROM orden_refacciones WHERE orden_id = ?", (orden_id,))
        refs = cursor.fetchall()
        for r in refs:
            cursor.execute("UPDATE inventario SET stock = stock + ? WHERE id = ?", (r["cantidad"], r["refaccion_id"]))

        cursor.execute("DELETE FROM ordenes_servicio WHERE id = ?", (orden_id,))
        conn.commit()

    return {"status": "ok", "mensaje": f"Orden de servicio #{orden_id} eliminada correctamente y refacciones reintegradas al almacén."}


def consultar_ordenes(
    estado: Optional[str] = None,
    criterio: Optional[str] = None,
    solo_activas: bool = False,
    solo_terminadas: bool = False,
) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT o.*, v.marca, v.modelo, v.placas, v.color, v.anio, c.nombre as cliente, c.telefono, c.correo,
                   (SELECT COUNT(*) FROM orden_refacciones WHERE orden_id = o.id) as num_refacciones,
                   (SELECT COALESCE(SUM(subtotal), 0.0) FROM orden_refacciones WHERE orden_id = o.id) as total_refacciones
            FROM ordenes_servicio o
            JOIN vehiculos v ON o.vehiculo_id = v.id
            JOIN clientes c ON v.cliente_id = c.id
            WHERE 1=1
        """
        params = []
        if estado:
            query += " AND o.estado = ?"
            params.append(estado.lower())
        if solo_activas:
            query += " AND o.estado IN ('recibido', 'en_proceso')"
        if solo_terminadas:
            query += " AND o.estado IN ('terminado', 'entregado')"
        if criterio:
            criterio_placa = normalizar_placas(criterio) or criterio
            query += " AND (c.nombre LIKE ? OR v.placas LIKE ? OR v.placas LIKE ? OR o.descripcion_falla LIKE ? OR o.id = ?)"
            p = f"%{criterio}%"
            p_placa = f"%{criterio_placa}%"
            params.extend([p, p, p_placa, p, criterio if criterio.isdigit() else -1])

        query += " ORDER BY o.id DESC LIMIT 40"
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


# =====================================================
# 3.1. REFACCIONES EN ÓRDENES Y CÁLCULO DE COSTO TOTAL
# =====================================================
def recalcular_costo_total_orden(orden_id: int, conn: Optional[sqlite3.Connection] = None) -> float:
    """Calcula costo_total = costo_inicial + suma de refacciones y actualiza la orden."""
    should_close = False
    if conn is None:
        conn = get_connection()
        should_close = True

    try:
        cursor = conn.cursor()
        cursor.execute("SELECT costo_inicial, costo_estimado FROM ordenes_servicio WHERE id = ?", (orden_id,))
        row = cursor.fetchone()
        if not row:
            return 0.0

        c_ini = float(row["costo_inicial"] if row["costo_inicial"] is not None else (row["costo_estimado"] or 0.0))
        cursor.execute("SELECT COALESCE(SUM(subtotal), 0.0) as total_ref FROM orden_refacciones WHERE orden_id = ?", (orden_id,))
        sum_row = cursor.fetchone()
        tot_ref = float(sum_row["total_ref"] if sum_row else 0.0)

        total_final = round(c_ini + tot_ref, 2)
        cursor.execute(
            "UPDATE ordenes_servicio SET costo_total = ?, fecha_actualizacion = CURRENT_TIMESTAMP WHERE id = ?",
            (total_final, orden_id),
        )
        conn.commit()
        return total_final
    finally:
        if should_close:
            conn.close()


def agregar_refaccion_a_orden(
    orden_id: Optional[int] = None,
    placas: Optional[str] = None,
    refaccion_id: Optional[int] = None,
    codigo_o_nombre: Optional[str] = None,
    cantidad: int = 1,
) -> Dict[str, Any]:
    """
    Agrega refacciones a una orden de servicio:
    - Descuenta del inventario en tiempo real.
    - Registra el movimiento de salida.
    - Recalcula el costo total de la orden sumándolo al costo inicial.
    """
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        return {"status": "error", "mensaje": "La cantidad de refacciones debe ser un número entero válido."}

    if cantidad <= 0:
        return {"status": "error", "mensaje": "La cantidad de refacciones debe ser al menos 1."}

    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Resolver orden
        orden = None
        if orden_id:
            cursor.execute("SELECT o.*, v.placas, v.marca, v.modelo FROM ordenes_servicio o JOIN vehiculos v ON o.vehiculo_id = v.id WHERE o.id = ?", (orden_id,))
            orden = cursor.fetchone()

        if not orden and placas:
            placa_norm = normalizar_placas(placas)
            cursor.execute(
                """
                SELECT o.*, v.placas, v.marca, v.modelo
                FROM ordenes_servicio o
                JOIN vehiculos v ON o.vehiculo_id = v.id
                WHERE v.placas = ? OR v.placas LIKE ?
                ORDER BY o.id DESC LIMIT 1
                """,
                (placa_norm, f"%{str(placas).strip()}%"),
            )
            orden = cursor.fetchone()

        if not orden:
            return {"status": "error", "mensaje": f"No se encontró una orden de servicio activa para ID {orden_id} o placas '{placas}'."}

        o_id = orden["id"]

        # Validar que la orden no esté finalizada
        if orden["estado"] in ["terminado", "entregado"]:
            return {
                "status": "error",
                "mensaje": f"La Orden #{o_id} está en estado '{orden['estado'].upper()}' (cerrada). En órdenes terminadas solo se permite consultar o descargar el ticket, no agregar más refacciones.",
            }

        # 2. Resolver refacción en inventario
        refaccion = None
        if refaccion_id:
            cursor.execute("SELECT * FROM inventario WHERE id = ?", (refaccion_id,))
            refaccion = cursor.fetchone()

        if not refaccion and codigo_o_nombre:
            criterio = str(codigo_o_nombre).strip()
            cursor.execute(
                "SELECT * FROM inventario WHERE codigo = ? OR nombre LIKE ? LIMIT 1",
                (criterio.upper(), f"%{criterio}%"),
            )
            refaccion = cursor.fetchone()

        if not refaccion:
            return {"status": "error", "mensaje": f"No se encontró la refacción '{codigo_o_nombre or refaccion_id}' en el inventario."}

        # 3. Validar stock disponible
        stock_actual = int(refaccion["stock"])
        if stock_actual < cantidad:
            return {
                "status": "error",
                "mensaje": f"Stock insuficiente para '{refaccion['nombre']}'. Disponible en taller: {stock_actual} unidad(es), solicitadas: {cantidad}.",
            }

        # 4. Descontar del inventario
        nuevo_stock = stock_actual - cantidad
        cursor.execute("UPDATE inventario SET stock = ? WHERE id = ?", (nuevo_stock, refaccion["id"]))

        # 5. Insertar en orden_refacciones
        p_unitario = float(refaccion["precio_unitario"])
        subtotal = round(p_unitario * cantidad, 2)
        cursor.execute(
            """
            INSERT INTO orden_refacciones (orden_id, refaccion_id, cantidad, precio_unitario, subtotal)
            VALUES (?, ?, ?, ?, ?)
            """,
            (o_id, refaccion["id"], cantidad, p_unitario, subtotal),
        )
        orden_ref_id = cursor.lastrowid

        # 6. Registrar movimiento de salida
        cursor.execute(
            """
            INSERT INTO movimientos_inventario (producto_id, orden_id, tipo_movimiento, cantidad, motivo)
            VALUES (?, ?, 'salida', ?, ?)
            """,
            (refaccion["id"], o_id, cantidad, f"Instalada en Orden #{o_id} ({orden['marca']} {orden['modelo']} - {orden['placas']})"),
        )
        conn.commit()

        # 7. Recalcular costo total
        nuevo_total = recalcular_costo_total_orden(o_id, conn)

    return {
        "status": "ok",
        "mensaje": f"Refacción '{refaccion['nombre']}' (x{cantidad}) aplicada a la Orden #{o_id}. Subtotal: ${subtotal:.2f}. Nuevo costo total de la orden: ${nuevo_total:.2f} MXN (Stock restante: {nuevo_stock}).",
        "orden_refaccion_id": orden_ref_id,
        "orden_id": o_id,
        "refaccion": refaccion["nombre"],
        "codigo": refaccion["codigo"],
        "cantidad": cantidad,
        "precio_unitario": p_unitario,
        "subtotal": subtotal,
        "nuevo_costo_total": nuevo_total,
        "stock_restante": nuevo_stock,
    }


def eliminar_refaccion_de_orden(orden_refaccion_id: int) -> Dict[str, Any]:
    """Retira una refacción de la orden y devuelve automáticamente las piezas al stock."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT orf.*, inv.nombre as refaccion_nombre
            FROM orden_refacciones orf
            JOIN inventario inv ON orf.refaccion_id = inv.id
            WHERE orf.id = ?
            """,
            (orden_refaccion_id,),
        )
        item = cursor.fetchone()
        if not item:
            return {"status": "error", "mensaje": f"Elemento #{orden_refaccion_id} de orden no encontrado."}

        o_id = item["orden_id"]
        ref_id = item["refaccion_id"]
        cant = item["cantidad"]
        nombre = item["refaccion_nombre"]

        # Validar estado de la orden
        cursor.execute("SELECT estado FROM ordenes_servicio WHERE id = ?", (o_id,))
        ord_parent = cursor.fetchone()
        if ord_parent and ord_parent["estado"] in ["terminado", "entregado"]:
            return {
                "status": "error",
                "mensaje": f"La Orden #{o_id} se encuentra en estado '{ord_parent['estado'].upper()}'. No se pueden modificar refacciones en órdenes terminadas.",
            }

        # Devolver stock
        cursor.execute("UPDATE inventario SET stock = stock + ? WHERE id = ?", (cant, ref_id))

        # Registrar movimiento de devolución
        cursor.execute(
            """
            INSERT INTO movimientos_inventario (producto_id, orden_id, tipo_movimiento, cantidad, motivo)
            VALUES (?, ?, 'entrada', ?, ?)
            """,
            (ref_id, o_id, cant, f"Devolución por retiro de Orden #{o_id}"),
        )

        # Eliminar de la orden
        cursor.execute("DELETE FROM orden_refacciones WHERE id = ?", (orden_refaccion_id,))
        conn.commit()

        # Recalcular total
        nuevo_total = recalcular_costo_total_orden(o_id, conn)

    return {
        "status": "ok",
        "mensaje": f"Refacción '{nombre}' retirada de la Orden #{o_id}. Se devolvieron {cant} unidad(es) al almacén. Nuevo total de la orden: ${nuevo_total:.2f} MXN.",
        "orden_id": o_id,
        "nuevo_costo_total": nuevo_total,
    }


def listar_refacciones_de_orden(orden_id: int) -> List[Dict[str, Any]]:
    """Devuelve la lista de refacciones instaladas en una orden."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT orf.id, orf.orden_id, orf.refaccion_id, orf.cantidad, orf.precio_unitario, orf.subtotal, orf.fecha,
                   inv.codigo, inv.nombre, inv.categoria
            FROM orden_refacciones orf
            JOIN inventario inv ON orf.refaccion_id = inv.id
            WHERE orf.orden_id = ?
            ORDER BY orf.id ASC
            """,
            (orden_id,),
        )
        return [dict(row) for row in cursor.fetchall()]


def obtener_detalle_completo_orden(orden_id: int) -> Optional[Dict[str, Any]]:
    """Retorna toda la información detallada de una orden para tickets o reportes."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT o.*, v.marca, v.modelo, v.anio, v.placas, v.color,
                   c.nombre as cliente_nombre, c.telefono as cliente_telefono, c.correo as cliente_correo
            FROM ordenes_servicio o
            JOIN vehiculos v ON o.vehiculo_id = v.id
            JOIN clientes c ON v.cliente_id = c.id
            WHERE o.id = ?
            """,
            (orden_id,),
        )
        orden_row = cursor.fetchone()
        if not orden_row:
            return None

        orden_dict = dict(orden_row)
        cursor.execute(
            """
            SELECT orf.id, orf.cantidad, orf.precio_unitario, orf.subtotal,
                   inv.codigo, inv.nombre, inv.categoria
            FROM orden_refacciones orf
            JOIN inventario inv ON orf.refaccion_id = inv.id
            WHERE orf.orden_id = ?
            ORDER BY orf.id ASC
            """,
            (orden_id,),
        )
        refacciones = [dict(r) for r in cursor.fetchall()]
        orden_dict["refacciones"] = refacciones
        orden_dict["total_refacciones"] = sum(r["subtotal"] for r in refacciones)
        return orden_dict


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
