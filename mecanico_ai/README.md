# 🔧 Mecánico AI - Asistente por Voz para Taller Mecánico

Asistente virtual inteligente diseñado específicamente para recepcionistas de talleres mecánicos. Escucha solicitudes por micrófono en lenguaje natural, mantiene el contexto de la conversación, **ofrece diagnóstico preliminar inmediato ante fallas** y ejecuta operaciones sobre base de datos SQLite mediante **Function Calling (Skills)**.

---

## 🎯 ¿Qué incluye este proyecto (`mecanico_ai`)?

1. **Captura por Micrófono y Reconocimiento de Voz (`voice.py`)**:
   - Integrado con **Groq Whisper** (`whisper-large-v3-turbo` / `whisper-large-v3`) con prompt especializado en jerga automotriz y de taller mecánico (balatas, afinación, bujías, placas, etc.).
2. **Diagnóstico Mecánico Preliminar y Triage Automotriz (`diagnostico.py`)**:
   - Analiza en lenguaje natural ruidos, sobrecalentamiento, fugas, humo, vibraciones o fallas de encendido.
   - Determina el sistema afectado, las 2-3 causas más probables, nivel de urgencia/seguridad, pruebas físicas en rampa y refacciones del almacén requeridas.
3. **Las 4 Skills Administrativas Principales (`skills.py` + `database.py`)**:
   - **Gestión de Clientes**: Registrar y buscar clientes (nombre, teléfono, correo).
   - **Gestión de Vehículos**: Registrar autos y vincularlos con su propietario.
   - **Órdenes de Servicio**: Crear órdenes con falla, diagnóstico preliminar, kilometraje y cambio de estado (`recibido`, `en_proceso`, `terminado`, `entregado`).
   - **Inventario**: Consulta de refacciones, stock, precio y registro de movimientos (entradas y salidas).
4. **Agente Inteligente con Memoria (`agent.py`)**:
   - Orquestador con **Qwen 2.5 / Llama** en Groq.
   - Capacidad de recordar el contexto de la sesión (ejemplo: *"¿qué vehículo acabo de registrar?"* o *"hazle una orden al coche de Carlos con el diagnóstico que me diste"*).
5. **Respuesta Hablada (TTS)**:
   - Síntesis de voz automática en español usando la API de voz del navegador.
6. **Tablero Gráfico en Vivo (`app.py`)**:
   - Desarrollado en **Streamlit** con widget de micrófono `st.audio_input` y visualización en tiempo real de las tablas de datos y diagnósticos.

---

## 🚀 Cómo Iniciar la Aplicación

Ejecuta el script en la raíz del repositorio:
```bash
iniciar_mecanico_ai.bat
```
O directamente dentro de `mecanico_ai`:
```bash
run.bat
```

---

## 💡 Pruebas Recomendadas por Voz o Texto

### 🔬 Diagnósticos Rápidos de Fallas
* *"Al frenar se escucha un chillido metálico muy agudo, ¿qué puede ser?"*
* *"El carro se calienta mucho cuando estoy en el tráfico pero en carretera normal, ¿por qué pasa?"*
* *"Saca humo azul por el escape al acelerar"*
* *"Se siente un tronido tipo clac-clac al dar vuelta acelerando"*

### 📋 Gestión de Taller
* *"Registra al cliente Roberto Gómez con teléfono 55-1234-5678"*
* *"Agrégale un Nissan Versa 2020 color gris placas ABC-789"*
* *"Crea una orden para el Versa con la falla de sobrecalentamiento que diagnosticamos"*
* *"¿Tenemos balatas delanteras en el almacén?"*
* *"Cambia la orden 1 a estado en_proceso"*
