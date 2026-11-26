import json
import os
import sys

# Asegurar resolución de módulos locales independientemente de dónde se ejecute
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from typing import Any, Dict, List
import database as db
from diagnostico import diagnosticar_falla_mecanica

# Definición de las Tools para el Function Calling de Groq
AGENT_TOOLS = [
    # =====================================================
    # 1. CLIENTES (CREAR, BUSCAR, MODIFICAR, ELIMINAR)
    # =====================================================
    {
        "type": "function",
        "function": {
            "name": "registrar_cliente",
            "description": "Registra un nuevo cliente del taller con su nombre, teléfono y opcionalmente correo. El ID se genera automáticamente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string", "description": "Nombre completo del cliente."},
                    "telefono": {"type": "string", "description": "Número de teléfono de contacto."},
                    "correo": {"type": "string", "description": "Correo electrónico opcional."},
                },
                "required": ["nombre"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_cliente",
            "description": "Busca clientes existentes por nombre, teléfono o ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "criterio": {"type": "string", "description": "Nombre, teléfono o ID a buscar."},
                },
                "required": ["criterio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modificar_cliente",
            "description": "Modifica los datos de un cliente existente (nombre, teléfono o correo).",
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente_id": {"type": "integer", "description": "ID del cliente a modificar."},
                    "nombre": {"type": "string", "description": "Nuevo nombre si se desea actualizar."},
                    "telefono": {"type": "string", "description": "Nuevo teléfono si se desea actualizar."},
                    "correo": {"type": "string", "description": "Nuevo correo si se desea actualizar."},
                },
                "required": ["cliente_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eliminar_cliente",
            "description": "Elimina un cliente y sus autos. IMPORTANTE: Si el usuario no ha dicho explícitamente 'Sí, confirmar' tras haberle advertido, pasa confirmado=False para solicitar confirmación.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente_id": {"type": "integer", "description": "ID del cliente a eliminar."},
                    "confirmado": {
                        "type": "boolean",
                        "description": "True únicamente si el usuario ya confirmó verbalmente o por escrito la eliminación tras la advertencia.",
                    },
                },
                "required": ["cliente_id"],
            },
        },
    },

    # =====================================================
    # 2. VEHÍCULOS (REGISTRAR, BUSCAR, MODIFICAR, ELIMINAR)
    # =====================================================
    {
        "type": "function",
        "function": {
            "name": "registrar_vehiculo",
            "description": "Registra un vehículo y lo vincula al ID de su propietario (cliente). El ID del vehículo es automático.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente_id": {"type": "integer", "description": "ID del cliente propietario."},
                    "marca": {"type": "string", "description": "Marca del auto (ej. Nissan, Ford, Toyota)."},
                    "modelo": {"type": "string", "description": "Modelo del auto (ej. Versa, Fiesta, Corolla)."},
                    "anio": {"type": "integer", "description": "Año del auto (ej. 2018)."},
                    "placas": {"type": "string", "description": "Placas del vehículo (ej. ABC-123-D)."},
                    "color": {"type": "string", "description": "Color del vehículo."},
                },
                "required": ["cliente_id", "marca", "modelo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_vehiculo",
            "description": "Busca vehículos por placas, marca, modelo o nombre del propietario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "criterio": {"type": "string", "description": "Placa, modelo o nombre del dueño."},
                },
                "required": ["criterio"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modificar_vehiculo",
            "description": "Modifica los datos de un vehículo registrado (marca, modelo, año, placas o color).",
            "parameters": {
                "type": "object",
                "properties": {
                    "vehiculo_id": {"type": "integer", "description": "ID del vehículo a modificar."},
                    "marca": {"type": "string", "description": "Nueva marca si aplica."},
                    "modelo": {"type": "string", "description": "Nuevo modelo si aplica."},
                    "anio": {"type": "integer", "description": "Nuevo año si aplica."},
                    "placas": {"type": "string", "description": "Nuevas placas si aplica."},
                    "color": {"type": "string", "description": "Nuevo color si aplica."},
                },
                "required": ["vehiculo_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eliminar_vehiculo",
            "description": "Elimina un vehículo de la base de datos. Requiere confirmación previa del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vehiculo_id": {"type": "integer", "description": "ID del vehículo a eliminar."},
                    "confirmado": {
                        "type": "boolean",
                        "description": "True únicamente si el usuario ya confirmó la eliminación tras la advertencia.",
                    },
                },
                "required": ["vehiculo_id"],
            },
        },
    },

    # =====================================================
    # 3. ÓRDENES Y DIAGNÓSTICO (CREAR, MODIFICAR, ELIMINAR, CONSULTAR)
    # =====================================================
    {
        "type": "function",
        "function": {
            "name": "diagnostico_preliminar_falla",
            "description": "Proporciona un diagnóstico mecánico preliminar e inmediato sobre un síntoma, ruido, humo, calentamiento o comportamiento anómalo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sintoma": {"type": "string", "description": "Descripción del síntoma o problema reportado."},
                    "vehiculo": {"type": "string", "description": "Datos del auto si se conocen (marca, modelo, año). Opcional."},
                },
                "required": ["sintoma"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crear_orden_servicio",
            "description": "Crea una nueva orden de servicio para un vehículo registrando la falla o servicio solicitado. El ID de la orden es automático.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vehiculo_id": {"type": "integer", "description": "ID del vehículo que ingresa al taller."},
                    "descripcion_falla": {"type": "string", "description": "Descripción del problema o servicio."},
                    "diagnostico_preliminar": {"type": "string", "description": "Diagnóstico preliminar sugerido."},
                    "kilometraje": {"type": "integer", "description": "Kilometraje del auto."},
                    "costo_estimado": {"type": "number", "description": "Presupuesto o costo estimado inicial."},
                },
                "required": ["vehiculo_id", "descripcion_falla"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modificar_orden_servicio",
            "description": "Modifica los datos de una orden de servicio (estado, falla, costo estimado, kilometraje o diagnóstico).",
            "parameters": {
                "type": "object",
                "properties": {
                    "orden_id": {"type": "integer", "description": "ID de la orden de servicio."},
                    "estado": {
                        "type": "string",
                        "enum": ["recibido", "en_proceso", "terminado", "entregado"],
                        "description": "Nuevo estado si aplica.",
                    },
                    "descripcion_falla": {"type": "string", "description": "Nueva descripción de falla si aplica."},
                    "costo_estimado": {"type": "number", "description": "Nuevo costo estimado si aplica."},
                    "kilometraje": {"type": "integer", "description": "Kilometraje actualizado si aplica."},
                    "diagnostico_preliminar": {"type": "string", "description": "Diagnóstico actualizado si aplica."},
                },
                "required": ["orden_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "actualizar_estado_orden",
            "description": "Actualiza el estado de una orden de servicio existente ('recibido', 'en_proceso', 'terminado', 'entregado').",
            "parameters": {
                "type": "object",
                "properties": {
                    "orden_id": {"type": "integer", "description": "ID de la orden de servicio."},
                    "nuevo_estado": {
                        "type": "string",
                        "enum": ["recibido", "en_proceso", "terminado", "entregado"],
                        "description": "Nuevo estado de la orden.",
                    },
                },
                "required": ["orden_id", "nuevo_estado"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eliminar_orden_servicio",
            "description": "Elimina una orden de servicio del sistema. Requiere confirmación previa del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "orden_id": {"type": "integer", "description": "ID de la orden a eliminar."},
                    "confirmado": {
                        "type": "boolean",
                        "description": "True únicamente si el usuario ya confirmó la eliminación tras la advertencia.",
                    },
                },
                "required": ["orden_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_ordenes",
            "description": "Consulta órdenes de servicio por estado (recibido, en_proceso, etc.) o por cliente/placas/ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "estado": {"type": "string", "description": "Filtrar por estado si aplica."},
                    "criterio": {"type": "string", "description": "Búsqueda por cliente, placas o ID."},
                },
            },
        },
    },

    # =====================================================
    # 4. INVENTARIO (AGREGAR NUEVA REFACCIÓN, CONSULTAR, MODIFICAR, ELIMINAR, MOVER)
    # =====================================================
    {
        "type": "function",
        "function": {
            "name": "agregar_refaccion",
            "description": "Agrega una NUEVA refacción o producto al almacén. ¡NO PIDE ID NI EXIGE CÓDIGO! El ID se genera automáticamente. Si no se indica código, el sistema lo genera solo.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre": {"type": "string", "description": "Nombre de la pieza (ej. Amortiguadores delanteros Boge, Aceite 5W-30, Balatas)."},
                    "stock": {"type": "integer", "description": "Cantidad inicial disponible (ej. 10). Por defecto 0."},
                    "precio_unitario": {"type": "number", "description": "Precio unitario de venta (ej. 450.0)."},
                    "categoria": {"type": "string", "description": "Categoría (Frenos, Suspensión, Lubricantes, Encendido, etc.)."},
                    "codigo": {"type": "string", "description": "Código opcional. Si no se provee, se genera automáticamente."},
                    "ubicacion": {"type": "string", "description": "Ubicación en taller (Estante A1, Pasillo 2, etc.)."},
                },
                "required": ["nombre"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "consultar_inventario",
            "description": "Consulta existencias, precios y ubicación de refacciones en el almacén.",
            "parameters": {
                "type": "object",
                "properties": {
                    "producto_o_pieza": {"type": "string", "description": "Nombre de la refacción o categoría a buscar."},
                },
                "required": ["producto_o_pieza"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "modificar_refaccion",
            "description": "Modifica datos de una refacción existente en inventario (nombre, stock, precio, categoría o ubicación).",
            "parameters": {
                "type": "object",
                "properties": {
                    "producto_id": {"type": "integer", "description": "ID de la refacción en inventario."},
                    "nombre": {"type": "string", "description": "Nuevo nombre si aplica."},
                    "stock": {"type": "integer", "description": "Nuevo stock si aplica."},
                    "precio_unitario": {"type": "number", "description": "Nuevo precio si aplica."},
                    "categoria": {"type": "string", "description": "Nueva categoría si aplica."},
                    "ubicacion": {"type": "string", "description": "Nueva ubicación si aplica."},
                },
                "required": ["producto_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "eliminar_refaccion",
            "description": "Elimina una refacción del almacén. Requiere confirmación previa del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "producto_id": {"type": "integer", "description": "ID de la refacción a eliminar."},
                    "confirmado": {
                        "type": "boolean",
                        "description": "True únicamente si el usuario ya confirmó la eliminación tras la advertencia.",
                    },
                },
                "required": ["producto_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registrar_movimiento_inventario",
            "description": "Registra una entrada (compra de más unidades) o salida (uso en reparación) para una refacción existente.",
            "parameters": {
                "type": "object",
                "properties": {
                    "producto_id": {"type": "integer", "description": "ID del producto en inventario."},
                    "tipo_movimiento": {"type": "string", "enum": ["entrada", "salida"], "description": "Tipo de movimiento."},
                    "cantidad": {"type": "integer", "description": "Cantidad de unidades."},
                    "motivo": {"type": "string", "description": "Motivo (ej. usada en orden #3, compra a proveedor)."},
                },
                "required": ["producto_id", "tipo_movimiento", "cantidad"],
            },
        },
    },
]


def ejecutar_skill(nombre_skill: str, argumentos: Dict[str, Any]) -> str:
    """Ejecuta la función en la base de datos correspondiente a la tool llamada por el LLM."""
    try:
        # Clientes
        if nombre_skill == "registrar_cliente":
            res = db.registrar_cliente(**argumentos)
        elif nombre_skill == "buscar_cliente":
            res = db.buscar_cliente(**argumentos)
        elif nombre_skill == "modificar_cliente":
            res = db.modificar_cliente(**argumentos)
        elif nombre_skill == "eliminar_cliente":
            res = db.eliminar_cliente(**argumentos)

        # Vehículos
        elif nombre_skill == "registrar_vehiculo":
            res = db.registrar_vehiculo(**argumentos)
        elif nombre_skill == "buscar_vehiculo":
            res = db.buscar_vehiculo(**argumentos)
        elif nombre_skill == "modificar_vehiculo":
            res = db.modificar_vehiculo(**argumentos)
        elif nombre_skill == "eliminar_vehiculo":
            res = db.eliminar_vehiculo(**argumentos)

        # Diagnóstico y Órdenes
        elif nombre_skill == "diagnostico_preliminar_falla":
            res = diagnosticar_falla_mecanica(**argumentos)
        elif nombre_skill == "crear_orden_servicio":
            res = db.crear_orden_servicio(**argumentos)
        elif nombre_skill == "modificar_orden_servicio":
            res = db.modificar_orden_servicio(**argumentos)
        elif nombre_skill == "actualizar_estado_orden":
            res = db.actualizar_estado_orden(**argumentos)
        elif nombre_skill == "eliminar_orden_servicio":
            res = db.eliminar_orden_servicio(**argumentos)
        elif nombre_skill == "consultar_ordenes":
            res = db.consultar_ordenes(**argumentos)

        # Inventario
        elif nombre_skill == "agregar_refaccion":
            res = db.agregar_refaccion(**argumentos)
        elif nombre_skill == "consultar_inventario":
            res = db.consultar_inventario(**argumentos)
        elif nombre_skill == "modificar_refaccion":
            res = db.modificar_refaccion(**argumentos)
        elif nombre_skill == "eliminar_refaccion":
            res = db.eliminar_refaccion(**argumentos)
        elif nombre_skill == "registrar_movimiento_inventario":
            res = db.registrar_movimiento_inventario(**argumentos)
        else:
            res = {"status": "error", "mensaje": f"Skill '{nombre_skill}' no reconocida."}
        return json.dumps(res, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)
