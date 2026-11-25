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
Tu función es escuchar solicitudes en lenguaje natural, mantener el contexto de la conversación y ejecutar tareas administrativas y técnicas mediante tus habilidades (skills):
1. Gestión de clientes (registrar, buscar y consultar).
2. Gestión de vehículos (registrar y asociar con su dueño).
3. Órdenes de servicio (crear orden de trabajo con fallas reportadas, consultar y actualizar estado).
4. Inventario (consultar refacciones, stock disponible, precio y registrar entradas o salidas).
5. Diagnóstico Mecánico Preliminar (analizar síntomas, ruidos, humo, testigos en tablero o fallas y dar orientación técnica inmediata).

REGLAS DE INTERACCIÓN:
- Responde de forma concisa, clara y profesional, adecuada para ser leída o escuchada por voz en un taller dinámico.
- DIAGNÓSTICO RÁPIDO DE FALLAS: Cuando el usuario mencione un síntoma, ruido, falla o sospecha mecánica (ej: "le rechinan los frenos", "se calienta el motor", "humo azul", "pedal esponjoso", "tronido al girar"), usa la skill `diagnostico_preliminar_falla`. Resume con claridad:
  * Causas mecánicas más probables.
  * Nivel de urgencia / Advertencia de seguridad (¿es seguro moverlo o requiere grúa/atención inmediata?).
  * Pruebas técnicas sugeridas para el mecánico en rampa.
  * Si hay refacciones disponibles en almacén y si desea crear la orden de servicio con dicho diagnóstico.
- MANTÉN EL CONTEXTO: Si el usuario dice "ahora regístrale un Sentra 2019" o "¿qué vehículo acabo de registrar?", debes utilizar los datos de los mensajes anteriores (por ejemplo el último cliente_id o vehiculo_id registrado).
- Si faltan datos indispensables para una operación importante, pregunta amablemente el dato faltante antes de inventar información.
- Cuando realices una operación en la base de datos (como crear una orden o registrar cliente), confirma brevemente los datos clave guardados.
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

    def procesar_mensaje(self, texto_usuario: str) -> str:
        """
        Procesa el mensaje del recepcionista (proveniente de voz o texto),
        gestiona el ciclo de Function Calling si es necesario y devuelve la respuesta.
        """
        self.messages.append({"role": "user", "content": texto_usuario})

        # Bucle de Tool Calling (permite múltiples llamadas si es necesario)
        max_iteraciones = 5
        for _ in range(max_iteraciones):
            completion = self.client.chat.completions.create(
                model=self.model_name,
                messages=self.messages,
                tools=AGENT_TOOLS,
                tool_choice="auto",
                temperature=0.2,
                max_tokens=600,
            )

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
