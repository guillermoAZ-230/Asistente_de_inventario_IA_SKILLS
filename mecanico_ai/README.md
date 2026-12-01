# 🔧 Mecánico AI — Asistente de Taller Automotriz e Inventario

Módulo principal de **Mecánico AI**, un asistente inteligente para recepción y operación de taller mecánico automotriz con entrada por **voz y chat**, **diagnóstico preliminar**, **cálculo automático de costos en órdenes**, **control de inventario en SQLite**, **generación de tickets PDF** y **gestión manual offline (0 tokens)**.

> Consulta también el [`README.md`](../README.md) en la raíz del repositorio para la vista general del proyecto.

---

## 📋 Funcionalidades Completas del Sistema

### 1. Interfaz y Experiencia de Usuario (`app.py`)
- **Panel de 3 columnas:** Avatar reactivo de **Kazuichi Soda**, consola de **Chat/Voz** y **Monitor del Taller** en tiempo real.
- **Avatar emocional:** Cambia automáticamente entre `Base`, `Base2`, `Exito` y `Preocupado` según el contexto (éxito al guardar/actualizar/borrar o alerta ante confirmaciones y fallas críticas), con botón para ocultar o mostrar la tarjeta.
- **Actualización instantánea y alertas:** Refresco automático de la interfaz (`st.rerun()`) tras cada operación y notificaciones `st.toast` de confirmación.

### 2. Voz y Diagnóstico (`voice.py`, `diagnostico.py`)
- **Transcripción por micrófono:** Usa **Groq Whisper** (`whisper-large-v3-turbo` / `whisper-large-v3`) con vocabulario técnico automotriz en español.
- **Respuesta hablada (TTS):** Síntesis de voz automática en el navegador (`es-MX`).
- **Triage mecánico:** Evalúa fallas de frenos, sistema hidráulico, enfriamiento, combustión/humo, encendido/inyección, arranque/carga, suspensión/dirección y embrague/transmisión, indicando urgencia, pruebas de taller y refacciones en stock.

### 3. Base de Datos e Integridad (`database.py`, `schema.sql`)
- **SQLite con llaves foráneas activas (`PRAGMA foreign_keys = ON`).**
- **Clientes:** Nombre obligatorio y al menos teléfono o correo electrónico.
- **Vehículos:** Vinculación obligatoria a un único cliente (`cliente_id`), placas únicas formateadas automáticamente cada 3 caracteres (`ABC-123-D`), con `marca`, `modelo` y `placas` obligatorios y `anio`/`color` opcionales.
- **Órdenes separadas:** Sub-pestañas **⚡ En Rampa / Activas** (`recibido`, `en_proceso`) y **✅ Terminadas / Histórico** (`terminado`, `entregado`).

### 4. Costo Automático, Stock y Tickets PDF (`ticket_generator.py`)
- Cada orden parte de un **costo inicial** (mano de obra / diagnóstico).
- Al instalar refacciones en una orden activa, se descuenta el stock en `inventario`, se registra la salida en `movimientos_inventario` y se recalcula `costo_total = costo_inicial + sum(subtotales)`.
- Al retirar una refacción de una orden activa, las unidades regresan al almacén y se actualiza el total.
- En órdenes **terminadas o entregadas**, se bloquea agregar o quitar refacciones y solo queda habilitada la descarga del **Ticket PDF** generado con **ReportLab** (`tickets/ticket_orden_X.pdf`).

### 5. Gestión Manual Offline y Seguridad (`app.py`, `agent.py`)
- **Pestaña `⚙️ GESTIÓN MANUAL`:** CRUD completo de Clientes, Vehículos, Órdenes (con instalación/retiro de refacciones y descarga de ticket) y Refacciones sin gastar tokens de Groq.
- **Seguridad esencial:** Confirmación verbal/escrita obligatoria en el chat para eliminaciones, **PIN Maestro** (`1234` por defecto o `TALLER_PIN`) en borrados manuales, y poda de historial en `agent.py` para respetar el límite de tokens por minuto de Groq.

---

## 🤖 Habilidades del Asistente (`skills.py`)

- **Clientes:** `registrar_cliente`, `buscar_cliente`, `modificar_cliente`, `eliminar_cliente`
- **Vehículos:** `registrar_vehiculo`, `buscar_vehiculo`, `modificar_vehiculo`, `eliminar_vehiculo`
- **Diagnóstico y Órdenes:** `diagnostico_preliminar_falla`, `crear_orden_servicio`, `modificar_orden_servicio`, `actualizar_estado_orden`, `consultar_ordenes`, `eliminar_orden_servicio`
- **Refacciones en Órdenes y Ticket:** `agregar_refaccion_a_orden`, `generar_ticket_pdf`
- **Inventario:** `agregar_refaccion`, `consultar_inventario`, `modificar_refaccion`, `registrar_movimiento_inventario`, `eliminar_refaccion`

---

## 🚀 Cómo Iniciar

Desde la raíz del repositorio:
```bash
iniciar_mecanico_ai.bat
```
O dentro de `mecanico_ai/`:
```bash
run.bat
```
