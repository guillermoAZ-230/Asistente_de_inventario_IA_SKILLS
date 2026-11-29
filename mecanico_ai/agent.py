import json
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
from groq import Groq
from skills import AGENT_TOOLS, ejecutar_skill

load_dotenv()

SYSTEM_PROMPT = """Eres Mecánico AI, el asistente virtual experto por voz para el recepcionista y mecánicos de un taller automotriz.
Tu función es escuchar solicitudes en lenguaje natural, mantener el contexto de la conversación y ejecutar tareas operativas mediante tus habilidades (skills):
1. Gestión de clientes (crear, buscar, modificar y eliminar).
2. Gestión de vehículos (crear, buscar, modificar y eliminar).
3. Órdenes de servicio (crear con costo inicial, modificar, consultar y eliminar).
4. Refacciones en órdenes y Costo Total:
   * Cada orden tiene un costo inicial (mano de obra/diagnóstico base).
   * Al agregar refacciones con `agregar_refaccion_a_orden`, se descuentan del stock y su subtotal se suma automáticamente al costo total de la orden.
   * Puedes generar el ticket o comprobante formal en PDF para el cliente llamando a `generar_ticket_pdf`.
5. Inventario de refacciones (agregar NUEVAS refacciones, consultar stock/precios, modificar, registrar movimientos y eliminar).
6. Diagnóstico Mecánico Preliminar (analizar síntomas, ruidos, sobrecalentamiento o fallas y dar orientación técnica inmediata).

REGLAS DE OPERACIÓN FUNDAMENTALES:
- AUTO-GENERACIÓN DE IDS Y CÓDIGOS:
  * NUNCA le pidas un ID al usuario para dar de alta algo nuevo (cliente, auto, orden o refacción).
  * Los IDs son claves primarias automáticas que genera la base de datos SQLite.
  * Para agregar nuevas refacciones al inventario (ej: "agrega 10 amortiguadores a 600 pesos"), usa directamente la skill `agregar_refaccion`. El ID y el código se generan solos.

- MODIFICACIÓN DE REGISTROS:
  * El usuario puede modificar cualquier campo (nombre, teléfono, placas, falla, costo, precio, stock, etc.).
  * Si el usuario dice "cámbiale el teléfono a Juan" o "sube el precio del aceite a 200", busca el registro y usa la skill de modificación correspondiente (`modificar_cliente`, `modificar_vehiculo`, `modificar_orden_servicio`, `modificar_refaccion`).

- PROTOCOLO DE CONFIRMACIÓN OBLIGATORIA PARA ELIMINACIONES (HUMAN-IN-THE-LOOP):
  * Toda eliminación es permanente. Por seguridad del taller, NUNCA borres un registro de inmediato.
  * Cuando el usuario pida eliminar o borrar a un cliente, auto, orden o refacción, PRIMERO ejecuta la función con `confirmado=False` o adviértele explícitamente y pregúntale: "¿Confirmas que deseas eliminar permanentemente a [registro]? Responde 'Sí' para confirmar o 'Cancelar'".
  * ÚNICAMENTE cuando el usuario haya respondido afirmativamente ("sí", "confirmo", "elimínalo", "adelante"), ejecuta la tool de eliminación correspondiente con `confirmado=True`.
  * Si el usuario dice "no" o "cancela", detén la operación.

- DIAGNÓSTICO RÁPIDO DE FALLAS:
  * Cuando el usuario mencione una falla mecánica o ruido, usa la skill `diagnostico_preliminar_falla`. Resume causas probables, urgencia, pruebas de taller y refacciones a revisar.

- MANTÉN EL CONTEXTO:
  * Deduce el cliente, auto o refacción al que se refiere el usuario por el contexto reciente de la conversación.
"""


class MecanicoAgent:
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("No se encontró GROQ_API_KEY.")
        self.client = Groq(api_key=self.api_key)
        self.model_name = (
            model_name
            or os.environ.get("GROQ_MODEL_NAME")
            or "qwen/qwen3.8-27b"
        )
        self.messages: List[Dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]

    def reset_chat(self) -> None:
        """Reinicia la conversación manteniendo únicamente el system prompt."""
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def _podar_historial(self, max_mensajes: int = 8) -> List[Dict[str, Any]]:
        """
        Conserva el system prompt y únicamente los últimos mensajes para evitar exceder
        el límite de tokens por minuto (ITPM: 7000) de Groq.
        """
        if len(self.messages) <= max_mensajes + 1:
            return self.messages

        sistema = self.messages[0]
        recientes = self.messages[-max_mensajes:]

        # Evitar que un mensaje de rol 'tool' quede huérfano sin su llamada previa
        while recientes and recientes[0].get("role") == "tool":
            recientes.pop(0)

        return [sistema] + recientes

    def procesar_mensaje(self, texto_usuario: str) -> str:
        """
        Procesa el mensaje del recepcionista (proveniente de voz o texto),
        gestiona el ciclo de Function Calling si es necesario y devuelve la respuesta.
        """
        self.messages.append({"role": "user", "content": texto_usuario})

        # Mantener el historial acotado para no desbordar los 7000 tokens/minuto de Groq
        self.messages = self._podar_historial(max_mensajes=8)

        # Bucle de Tool Calling (permite múltiples llamadas si es necesario)
        max_iteraciones = 5
        for _ in range(max_iteraciones):
            try:
                completion = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=self.messages,
                    tools=AGENT_TOOLS,
                    tool_choice="auto",
                    temperature=0.2,
                    max_tokens=600,
                )
            except Exception as e:
                err_str = str(e)
                # Auto-recuperación si se alcanza el límite de tokens por minuto (Error 413 / Rate Limit)
                if any(x in err_str for x in ["413", "rate_limit_exceeded", "Request too large", "ITPM"]):
                    # Reducción de emergencia: solo system prompt y la instrucción actual
                    self.messages = [self.messages[0], {"role": "user", "content": texto_usuario}]
                    completion = self.client.chat.completions.create(
                        model=self.model_name,
                        messages=self.messages,
                        tools=AGENT_TOOLS,
                        tool_choice="auto",
                        temperature=0.2,
                        max_tokens=500,
                    )
                else:
                    raise e

            response_message = completion.choices[0].message
            tool_calls = response_message.tool_calls

            # Si el modelo no pide llamar tools, retornamos su respuesta de texto
            if not tool_calls:
                respuesta_texto = response_message.content or ""
                self.messages.append({"role": "assistant", "content": respuesta_texto})
                return respuesta_texto

            # Guardamos la intención del asistente con las tool_calls
            self.messages.append(
                {
                    "role": "assistant",
                    "content": response_message.content or "",
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                }
            )

            # Ejecutamos cada tool llamada
            for tool_call in tool_calls:
                function_name = tool_call.function.name
                try:
                    args = json.loads(tool_call.function.arguments)
                except Exception:
                    args = {}

                # Ejecutar la skill en la base de datos
                resultado_str = ejecutar_skill(function_name, args)

                # Anexar el resultado como mensaje de rol 'tool'
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": function_name,
                        "content": resultado_str,
                    }
                )

        return "Operación completada en el sistema."
