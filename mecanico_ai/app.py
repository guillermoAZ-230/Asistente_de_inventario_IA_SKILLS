import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import streamlit as st
import database as db
from agent import MecanicoAgent
from voice import VoiceTranscriber

# Configuración de página
st.set_page_config(
    page_title="Mecánico AI - Asistente por Voz para Taller",
    page_icon="🔧",
    layout="wide",
)

# Inicializar Base de Datos SQLite
db.init_db()

# Inicializar estado de sesión
if "agent" not in st.session_state:
    st.session_state.agent = MecanicoAgent()

if "transcriber" not in st.session_state:
    st.session_state.transcriber = VoiceTranscriber()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "content": "¡Hola! Soy **Mecánico AI**, tu asistente por voz para el taller. Puedes dictarme por micrófono para registrar clientes, vehículos, órdenes de servicio, consultar inventario o pedirme un **diagnóstico mecánico preliminar** ante cualquier falla que reporte un cliente.",
        }
    ]

if "last_processed_audio_bytes" not in st.session_state:
    st.session_state.last_processed_audio_bytes = None

if "last_assistant_voice" not in st.session_state:
    st.session_state.last_assistant_voice = None

# ---------------------------------------------------------
# BARRA LATERAL (Acciones Rápidas y Configuración)
# ---------------------------------------------------------
with st.sidebar:
    st.title("🔧 Mecánico AI")
    st.caption("Asistente Inteligente por Voz")

    st.markdown("---")
    st.subheader("Acciones de Sesión")
    if st.button("🗑️ Reiniciar Conversación", use_container_width=True):
        st.session_state.agent.reset_chat()
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": "Conversación reiniciada. ¿En qué te ayudo hoy con el taller?",
            }
        ]
        st.session_state.last_assistant_voice = None
        st.rerun()

    st.markdown("---")
    st.subheader("💡 Ejemplos a probar por voz:")
    st.markdown(
        """
        **🔬 Diagnóstico de Fallas:**
        - *"Al frenar se escucha un chillido metálico, ¿qué puede ser?"*
        - *"El coche se calienta en el tráfico pero en carretera no"*
        - *"Saca humo azul por el escape al acelerar"*
        - *"Se siente un tronido clac-clac al dar vuelta acelerando"*

        **📝 Operaciones de Taller:**
        - *"Registra a Roberto Gómez con teléfono 55-1234-5678"*
        - *"Agrégale un Versa 2020 gris placas ABC-789"*
        - *"Crea una orden para el Versa por sobrecalentamiento"*
        - *"¿Tenemos balatas delanteras en el almacén?"*
        - *"¿Qué vehículo acabo de registrar?"*
        """
    )
    st.markdown("---")
    st.info(f"⚡ Modelo: **{st.session_state.agent.model_name}**\n\n🎙️ Audio: **Whisper Large v3**")


# ---------------------------------------------------------
# INTERFAZ PRINCIPAL: 2 COLUMNAS (Conversación / Tablero en vivo)
# ---------------------------------------------------------
col_chat, col_tablero = st.columns([1.1, 0.9], gap="medium")

# =========================================================
# COLUMNA IZQUIERDA: CONVERSACIÓN POR VOZ Y TEXTO
# =========================================================
with col_chat:
    st.subheader("🎙️ Interacción con el Asistente")

    # Reproducción por voz de la última respuesta del asistente (TTS en el navegador)
    if st.session_state.last_assistant_voice:
        texto_limpio = (
            st.session_state.last_assistant_voice.replace('"', '\\"')
            .replace("\n", " ")
            .strip()
        )
        st.components.v1.html(
            f"""
            <script>
            if ('speechSynthesis' in window) {{
                window.speechSynthesis.cancel();
                const utter = new SpeechSynthesisUtterance("{texto_limpio}");
                utter.lang = 'es-MX';
                utter.rate = 1.05;
                window.speechSynthesis.speak(utter);
            }}
            </script>
            """,
            height=0,
        )

    # Contenedor de mensajes de chat
    chat_container = st.container(height=420)
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                with st.chat_message("user", avatar="👤"):
                    st.write(msg["content"])
            else:
                with st.chat_message("assistant", avatar="🔧"):
                    st.write(msg["content"])

    # Captura por Micrófono (st.audio_input)
    st.write("##### 🎤 Habla por el micrófono:")
    audio_capturado = st.audio_input("Graba tu instrucción", label_visibility="collapsed")

    # Función auxiliar para enviar consulta
    def procesar_entrada_usuario(texto_usuario: str):
        if not texto_usuario.strip():
            return
        st.session_state.chat_history.append({"role": "user", "content": texto_usuario})
        with st.spinner("🤖 Mecánico AI analizando solicitud y ejecutando skills..."):
            try:
                respuesta = st.session_state.agent.procesar_mensaje(texto_usuario)
            except Exception as e:
                respuesta = f"Ocurrió un error al procesar la solicitud: {e}"

        st.session_state.chat_history.append({"role": "assistant", "content": respuesta})
        st.session_state.last_assistant_voice = respuesta
        st.rerun()

    # Procesar audio si es nuevo
    if audio_capturado is not None:
        audio_bytes = audio_capturado.getvalue()
        if audio_bytes != st.session_state.last_processed_audio_bytes:
            st.session_state.last_processed_audio_bytes = audio_bytes
            with st.spinner("🎙️ Transcribiendo tu voz con Whisper..."):
                try:
                    texto_transcrito = st.session_state.transcriber.transcribir_audio(
                        audio_capturado, filename="audio_grabado.wav"
                    )
                    if texto_transcrito:
                        procesar_entrada_usuario(texto_transcrito)
                    else:
                        st.warning("No se detectó voz en el audio grabado. Intenta nuevamente.")
                except Exception as e:
                    st.error(f"Error al transcribir audio: {e}")

    # Entrada de texto opcional
    texto_chat = st.chat_input("O escribe tu instrucción aquí...")
    if texto_chat:
        procesar_entrada_usuario(texto_chat)


# =========================================================
# COLUMNA DERECHA: TABLERO EN TIEMPO REAL DEL TALLER
# =========================================================
with col_tablero:
    st.subheader("📊 Datos del Taller en Vivo")
    tab_ordenes, tab_vehiculos, tab_clientes, tab_inventario = st.tabs(
        ["📋 Órdenes", "🚗 Vehículos", "👥 Clientes", "📦 Inventario"]
    )

    with tab_ordenes:
        st.write("##### Órdenes de Servicio")
        ordenes = db.consultar_ordenes()
        if ordenes:
            for o in ordenes:
                color_badge = {
                    "recibido": "orange",
                    "en_proceso": "blue",
                    "terminado": "green",
                    "entregado": "gray",
                }.get(o["estado"], "gray")

                with st.expander(
                    f"Orden #{o['id']} - {o['marca']} {o['modelo']} ({o['placas']}) [{o['estado'].upper()}]",
                    expanded=(o["id"] == ordenes[0]["id"]),
                ):
                    st.markdown(f"**Cliente:** {o['cliente']} (📞 {o['telefono'] or 'S/T'})")
                    st.markdown(f"**Falla / Servicio:** {o['descripcion_falla']}")
                    if o.get("diagnostico_preliminar"):
                        st.info(f"🔬 **Diagnóstico Preliminar:** {o['diagnostico_preliminar']}")
                    st.markdown(f"**Estado:** :{color_badge}[{o['estado'].upper()}]")
                    st.caption(f"Fecha ingreso: {o['fecha_ingreso']}")
        else:
            st.info("No hay órdenes de servicio activas. Puedes dictarle una al asistente.")

    with tab_vehiculos:
        st.write("##### Parque Vehicular Registrado")
        vehiculos = db.listar_vehiculos()
        if vehiculos:
            for v in vehiculos:
                st.markdown(
                    f"- 🚘 **{v['marca']} {v['modelo']} ({v['anio'] or 'N/A'})** | Placas: `{v['placas'] or 'S/P'}` | Dueño: *{v['propietario']}*"
                )
        else:
            st.info("No hay vehículos registrados aún.")

    with tab_clientes:
        st.write("##### Directorio de Clientes")
        clientes = db.listar_clientes()
        if clientes:
            for c in clientes:
                st.markdown(f"- 👤 **{c['nombre']}** — 📞 {c['telefono'] or 'Sin teléfono'} — ✉️ {c['correo'] or 'Sin correo'}")
        else:
            st.info("No hay clientes registrados aún.")

    with tab_inventario:
        st.write("##### Refacciones en Almacén")
        inventario = db.listar_todo_inventario()
        if inventario:
            # Mostrar tabla compacta
            datos_tabla = [
                {
                    "Código": item["codigo"],
                    "Producto": item["nombre"],
                    "Stock": f"{item['stock']} uds",
                    "Precio": f"${item['precio_unitario']:.2f}",
                    "Ubicación": item["ubicacion"],
                }
                for item in inventario
            ]
            st.dataframe(datos_tabla, use_container_width=True, height=350)
        else:
            st.info("Inventario vacío.")
