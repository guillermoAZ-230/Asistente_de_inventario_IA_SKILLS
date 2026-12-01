# 🔧 Mecánico AI — Asistente de Taller Automotriz e Inventario con IA y Skills

Sistema inteligente de gestión para talleres mecánicos automotrices diseñado para operar mediante **voz, chat con IA (Function Calling / Skills) y gestión manual offline**, sobre una base de datos local **SQLite** con actualización en tiempo real y generación de comprobantes en **PDF**.

> **Estructura del repositorio:**
> - [`mecanico_ai/`](mecanico_ai/) — Aplicación principal del taller automotriz (Streamlit, Groq Whisper + LLM, SQLite y ReportLab).
> - [`proyecto_generador_software/`](proyecto_generador_software/) — Módulo legado previo del repositorio.
> - [`iniciar_mecanico_ai.bat`](iniciar_mecanico_ai.bat) — Lanzador rápido en Windows.

---

## 📋 Todo lo que el Sistema Hace

### 1. Interfaz Visual Reactiva y Avatar Dinámico (`mecanico_ai/app.py`)
- **Vista simultánea de 3 paneles:** Avatar de **Kazuichi Soda**, consola de **Chat/Voz** y **Monitor del Taller en Tiempo Real** (sin barras superiores confusas).
- **Avatar con expresiones reactivas:** Cambia dinámicamente entre `Base` (normal), `Base2` (respondiendo), `Exito` (operación completada) y `Preocupado` (alertas de seguridad o confirmaciones de borrado), con opción para ocultar/mostrar la tarjeta (`👁️ Ocultar Tarjeta` / `👁️ Ver Avatar`).
- **Reactividad inmediata:** Cualquier alta, cambio de color, actualización de estado o instalación de refacción se refleja al instante en el monitor sin recargar manualmente la página, acompañado de notificaciones flotantes (`st.toast`).

### 2. Entrada por Voz (STT) y Respuesta Hablada (TTS) (`mecanico_ai/voice.py`)
- **Dictado por micrófono:** Captura de audio desde el navegador (`st.audio_input`) transcrita con **Groq Whisper** (`whisper-large-v3-turbo`, con respaldo automático a `whisper-large-v3`), optimizada con vocabulario técnico automotriz en español (placas, balatas, bujías, aceite, afinación, etc.).
- **Lectura en voz alta:** Síntesis de voz automática (`speechSynthesis` en `es-MX`) para escuchar las respuestas del asistente sin despegar la vista del trabajo.

### 3. Diagnóstico Mecánico Preliminar (`mecanico_ai/diagnostico.py`)
- Analiza síntomas descritos en lenguaje natural (ruidos, chillidos, sobrecalentamiento, humo azul/negro, jaloneos, fallas de arranque, tronidos en suspensión, clutch) y entrega:
  - Sistema afectado y causas más probables.
  - Nivel de urgencia y advertencias de seguridad (por ejemplo, si el vehículo no debe circular).
  - Pruebas físicas recomendadas en rampa.
  - Consulta automática de refacciones sugeridas disponibles en el almacén.

### 4. Gestión Integral con Validaciones e Integridad Referencial (`mecanico_ai/database.py` + `schema.sql`)
- **Integridad estricta en SQLite (`PRAGMA foreign_keys = ON`):**
  - **Clientes:** Nombre obligatorio y al menos **teléfono o correo electrónico** (o ambos). ID autogenerado.
  - **Vehículos:** Todo auto debe pertenecer a un cliente existente (no hay autos sin dueño ni con múltiples dueños). Campos obligatorios: `cliente_id`, `marca`, `modelo` y `placas`; opcionales: `anio` y `color`.
  - **Normalización y unicidad de placas:** Las placas se limpian y formatean automáticamente cada 3 caracteres alfanuméricos con guion alto (ejemplo: `ABC123D` → `ABC-123-D`) y no se permiten placas duplicadas.
- **Órdenes de Servicio divididas:**
  - **⚡ En Rampa / Activas:** `recibido` y `en_proceso`.
  - **✅ Terminadas / Histórico:** `terminado` y `entregado`.

### 5. Cálculo Automático de Costos y Control de Stock
- Cada orden inicia con un **`costo_inicial`** (mano de obra / diagnóstico base).
- Al instalar refacciones del inventario en una orden activa:
  - Se valida el stock disponible.
  - Se **descuentan las unidades del inventario** en tiempo real y se registra el movimiento en `movimientos_inventario`.
  - Se calcula el subtotal (`cantidad × precio_unitario`) y se actualiza automáticamente el **`costo_total`** (`costo_inicial + suma de refacciones`).
- Si se retira una refacción de una orden activa, las piezas regresan automáticamente al almacén y se recalcula el total.
- **Bloqueo en órdenes cerradas:** En órdenes `terminado` o `entregado` no se pueden agregar ni quitar refacciones; únicamente se permite consultarlas y descargar su ticket PDF.

### 6. Generación de Tickets de Servicio en PDF (`mecanico_ai/ticket_generator.py`)
- Compilación automática de comprobantes en **PDF** mediante **ReportLab** (`ticket_orden_X.pdf`).
- Incluye encabezado del taller, folio de orden, estado, datos del cliente y del vehículo, falla y diagnóstico, tabla desglosada de mano de obra + refacciones, total en MXN, espacios para firmas de conformidad y póliza de garantía (30 días o 1,000 km).

### 7. Apartado de Gestión Manual (CRUD 100% Offline / 0 Tokens)
- La pestaña **`⚙️ GESTIÓN MANUAL`** permite dar de alta, editar, asignar/retirar refacciones, descargar tickets PDF y eliminar clientes, vehículos, órdenes y refacciones directamente en SQLite **sin consumir tokens de la API de Groq**.

### 8. Seguridad Esencial y Optimización de Tokens (`mecanico_ai/agent.py`)
- **Confirmación obligatoria (*Human-in-the-Loop*):** El asistente nunca elimina un registro de inmediato; primero solicita confirmación explícita y cambia el avatar a estado de alerta.
- **PIN Maestro:** Las eliminaciones desde la interfaz manual requieren ingresar el PIN del taller (`1234` por defecto, configurable con la variable `TALLER_PIN`).
- **Control de contexto para Groq:** Poda deslizante del historial (`_podar_historial`) y recuperación automática ante errores de límite de tokens por minuto (`413` / ITPM).

---

## 🤖 Todo lo que Puede Hacer el Asistente IA (Skills / Function Calling)

El agente (`MecanicoAgent` en `mecanico_ai/agent.py`, configurado por defecto con `qwen/qwen3.8-27b` o `GROQ_MODEL_NAME`) cuenta con **21 habilidades** definidas en `mecanico_ai/skills.py`:

| Categoría | Skill (Tool) | Función |
| :--- | :--- | :--- |
| **Clientes** | `registrar_cliente` | Da de alta un cliente validando nombre y al menos teléfono o correo. |
| | `buscar_cliente` | Busca clientes por nombre, teléfono o ID. |
| | `modificar_cliente` | Actualiza nombre, teléfono o correo conservando al menos un medio de contacto. |
| | `eliminar_cliente` | Elimina un cliente y sus vehículos previa confirmación explícita (`confirmado=True`). |
| **Vehículos** | `registrar_vehiculo` | Registra un auto ligado a un cliente con formato automático de placas (`XXX-XXX`). |
| | `buscar_vehiculo` | Busca autos por placas, marca, modelo o propietario. |
| | `modificar_vehiculo` | Modifica datos (marca, modelo, año, placas o color) buscando por ID o placas. |
| | `eliminar_vehiculo` | Elimina un vehículo previa confirmación explícita. |
| **Diagnóstico y Órdenes** | `diagnostico_preliminar_falla` | Evalúa síntomas mecánicos, urgencia, pruebas en rampa y refacciones en almacén. |
| | `crear_orden_servicio` | Crea una orden (por ID de auto o placas) con falla, diagnóstico, km y costo inicial. |
| | `modificar_orden_servicio` | Edita estado, falla, costo inicial, kilometraje o diagnóstico por ID o placas. |
| | `actualizar_estado_orden` | Cambia el estado (`recibido`, `en_proceso`, `terminado`, `entregado`). |
| | `consultar_ordenes` | Lista órdenes filtrando por estado, cliente, placas o ID. |
| | `eliminar_orden_servicio` | Elimina una orden previa confirmación (reintegra refacciones al stock). |
| **Costos y Ticket PDF** | `agregar_refaccion_a_orden` | Instala refacciones en una orden activa, descuenta stock y recalcula el costo total. |
| | `generar_ticket_pdf` | Genera el comprobante formal en PDF de una orden por ID o placas. |
| **Inventario** | `agregar_refaccion` | Agrega nuevas refacciones generando automáticamente ID y código (`REF-XXXX`). |
| | `consultar_inventario` | Consulta disponibilidad, precio y ubicación por nombre, código o categoría. |
| | `modificar_refaccion` | Actualiza nombre, stock, precio, categoría o ubicación de una pieza. |
| | `registrar_movimiento_inventario` | Registra entradas o salidas manuales de almacén con motivo. |
| | `eliminar_refaccion` | Elimina una refacción del inventario previa confirmación explícita. |

---

## 🚀 Instalación y Ejecución

### Requisitos
- Python 3.12+ (entorno virtual en `venv/`).
- Archivo `.env` con tu clave de Groq:
  ```env
  GROQ_API_KEY=tu_api_key_de_groq
  GROQ_MODEL_NAME=qwen/qwen3.8-27b
  TALLER_PIN=1234
  ```
- Dependencias principales: `streamlit`, `groq`, `python-dotenv`, `reportlab`.

### Iniciar la aplicación
En Windows, haz doble clic en el lanzador de la raíz:
```bash
iniciar_mecanico_ai.bat
```
O ejecuta desde la carpeta `mecanico_ai`:
```bash
run.bat
```

---

## 💡 Ejemplos de Uso por Voz o Chat

- **Diagnóstico:** *"Al frenar se escucha un chillido metálico muy agudo en un Versa, ¿qué puede ser?"*
- **Altas:** *"Registra al cliente Roberto Gómez con teléfono 55-1234-5678"* → *"Agrégale un Toyota Corolla 2021 azul placas XYZ998A"*
- **Órdenes y refacciones:** *"Crea una orden para el Corolla por cambio de balatas con costo inicial de 750 pesos"* → *"Agrégale 1 juego de balatas delanteras cerámicas a la orden del Corolla"*
- **Modificaciones en vivo:** *"Cambia el color del Corolla XYZ-998-A a negro"* → *"Pasa la orden del Corolla a terminado"*
- **Ticket PDF:** *"Genera el ticket PDF de la orden del Corolla"*
- **Inventario:** *"Agrega 10 amortiguadores delanteros a 850 pesos en categoría Suspensión"*
