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
    # ------------------ 1. CLIENTES ------------------
    {
        "type": "function",
        "function": {
            "name": "registrar_cliente",
            "description": "Registra un nuevo cliente del taller con su nombre, teléfono y opcionalmente correo.",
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
    # ------------------ 2. VEHÍCULOS ------------------
    {
        "type": "function",
        "function": {
            "name": "registrar_vehiculo",
            "description": "Registra un vehículo y lo vincula al ID de su propietario (cliente).",
            "parameters": {
                "type": "object",
                "properties": {
                    "cliente_id": {"type": "integer", "description": "ID del cliente propietario del vehículo."},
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
    # ------------------ 3. ÓRDENES DE SERVICIO Y DIAGNÓSTICO ------------------
    {
        "type": "function",
        "function": {
            "name": "diagnostico_preliminar_falla",
            "description": "Proporciona un diagnóstico mecánico preliminar e inmediato sobre un síntoma, ruido, humo, calentamiento o comportamiento anómalo del vehículo, detallando posibles causas, urgencia, pruebas de taller y piezas a revisar en inventario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "sintoma": {
                        "type": "string",
                        "description": "Descripción del síntoma o problema (ej. rechinido al frenar, se calienta el motor, humo azul, pedal esponjoso, no arranca, tronido en baches).",
                    },
                    "vehiculo": {
                        "type": "string",
                        "description": "Datos del auto si se conocen (marca, modelo, año). Opcional.",
                    },
                },
                "required": ["sintoma"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "crear_orden_servicio",
            "description": "Crea una nueva orden de servicio para un vehículo registrando la falla o servicio solicitado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vehiculo_id": {"type": "integer", "description": "ID del vehículo que ingresa al taller."},
                    "descripcion_falla": {"type": "string", "description": "Descripción del problema reportado o servicio solicitado (ej. ruido en frenos, cambio de aceite)."},
                    "diagnostico_preliminar": {"type": "string", "description": "Diagnóstico técnico preliminar generado (opcional)."},
                    "kilometraje": {"type": "integer", "description": "Kilometraje actual del auto al ingresar."},
                    "costo_estimado": {"type": "number", "description": "Presupuesto o costo estimado inicial."},
                },
                "required": ["vehiculo_id", "descripcion_falla"],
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
            "name": "consultar_ordenes",
            "description": "Consulta órdenes de servicio por estado (recibido, en_proceso, etc.) o por cliente/placas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "estado": {"type": "string", "description": "Filtrar por estado si aplica."},
                    "criterio": {"type": "string", "description": "Búsqueda por nombre de cliente, placa o ID."},
                },
            },
        },
    },
    # ------------------ 4. INVENTARIO ------------------
    {
        "type": "function",
        "function": {
            "name": "consultar_inventario",
            "description": "Consulta existencias, precios y ubicación de refacciones o productos en el inventario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "producto_o_pieza": {"type": "string", "description": "Nombre de la refacción o categoría (ej. balatas, aceite, bujía)."},
                },
                "required": ["producto_o_pieza"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "registrar_movimiento_inventario",
            "description": "Registra una entrada (compra) o salida (uso en reparación) de refacciones en el inventario.",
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
        if nombre_skill == "registrar_cliente":
            res = db.registrar_cliente(**argumentos)
        elif nombre_skill == "buscar_cliente":
            res = db.buscar_cliente(**argumentos)
        elif nombre_skill == "registrar_vehiculo":
            res = db.registrar_vehiculo(**argumentos)
        elif nombre_skill == "buscar_vehiculo":
            res = db.buscar_vehiculo(**argumentos)
        elif nombre_skill == "diagnostico_preliminar_falla":
            res = diagnosticar_falla_mecanica(**argumentos)
        elif nombre_skill == "crear_orden_servicio":
            res = db.crear_orden_servicio(**argumentos)
        elif nombre_skill == "actualizar_estado_orden":
            res = db.actualizar_estado_orden(**argumentos)
        elif nombre_skill == "consultar_ordenes":
            res = db.consultar_ordenes(**argumentos)
        elif nombre_skill == "consultar_inventario":
            res = db.consultar_inventario(**argumentos)
        elif nombre_skill == "registrar_movimiento_inventario":
            res = db.registrar_movimiento_inventario(**argumentos)
        else:
            res = {"status": "error", "mensaje": f"Skill '{nombre_skill}' no reconocida."}
        return json.dumps(res, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)
