import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import streamlit as st
import database as db
from agent import MecanicoAgent
from voice import VoiceTranscriber

# ---------------------------------------------------------
# CONFIGURACIÓN DE PÁGINA
# ---------------------------------------------------------
st.set_page_config(
    page_title="Mecánico AI · Taller Automotriz",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicializar Base de Datos SQLite
db.init_db()

# ---------------------------------------------------------
# ESTADO DE SESIÓN
# ---------------------------------------------------------
if "agent" not in st.session_state:
    st.session_state.agent = MecanicoAgent()

if "transcriber" not in st.session_state:
    st.session_state.transcriber = VoiceTranscriber()

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "content": (
                "Sistema de recepción y diagnóstico listo. Puede dictar por micrófono o escribir "
                "instrucciones para dar de alta clientes, registrar vehículos, crear órdenes de servicio, "
                "consultar existencias en almacén o solicitar un diagnóstico técnico preliminar ante fallas reportadas."
            ),
        }
    ]

if "last_processed_audio_bytes" not in st.session_state:
    st.session_state.last_processed_audio_bytes = None

if "last_assistant_voice" not in st.session_state:
    st.session_state.last_assistant_voice = None

# ---------------------------------------------------------
# ESTILOS DARK MODE MINIMALISTA (ESTILO LINEAR / VERCEL)
# ---------------------------------------------------------
MINIMAL_DARK_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Reset y paleta Zinc / Neutral */
html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}

.stApp {
    background-color: #09090b !important;
    color: #f4f4f5 !important;
}

/* Ocultar elementos predeterminados de Streamlit */
header, footer { visibility: hidden !important; height: 0 !important; }
.block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 2rem !important;
    max-width: 96% !important;
}

/* Barra superior minimalista */
.top-navbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #121215;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 12px 20px;
    margin-bottom: 20px;
}

.brand-section {
    display: flex;
    align-items: center;
    gap: 12px;
}

.brand-title {
    font-size: 1.05rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #fafafa;
}

.brand-badge {
    background: #18181b;
    border: 1px solid #27272a;
    border-radius: 4px;
    padding: 2px 8px;
    font-size: 0.72rem;
    font-family: 'JetBrains Mono', monospace;
    color: #a1a1aa;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.kpi-container {
    display: flex;
    align-items: center;
    gap: 12px;
}

.kpi-pill {
    background: #18181b;
    border: 1px solid #27272a;
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 0.8rem;
    color: #a1a1aa;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

.kpi-pill b {
    color: #f4f4f5;
    font-weight: 600;
}

.kpi-pill.active {
    border-color: #3b82f6;
    color: #93c5fd;
}

.kpi-pill.status {
    color: #10b981;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
}

/* Tarjetas y Paneles */
.panel-card {
    background: #121215;
    border: 1px solid #27272a;
    border-radius: 8px;
    padding: 16px;
}

.panel-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid #27272a;
    padding-bottom: 10px;
    margin-bottom: 14px;
}

.panel-header-title {
    font-size: 0.92rem;
    font-weight: 600;
    color: #e4e4e7;
    letter-spacing: -0.01em;
}

/* Mensajes de Chat */
.msg-container {
    margin-bottom: 10px;
    padding: 12px 14px;
    border-radius: 6px;
    font-size: 0.92rem;
    line-height: 1.5;
}

.msg-user {
    background: #18181b;
    border: 1px solid #27272a;
    color: #f4f4f5;
}

.msg-assistant {
    background: #121215;
    border: 1px solid #27272a;
    border-left: 2px solid #3b82f6;
    color: #f4f4f5;
}

.msg-sender {
    font-size: 0.72rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}

.msg-sender.user { color: #a1a1aa; }
.msg-sender.assistant { color: #60a5fa; }

/* Botones minimalistas */
div.stButton > button {
    background: #18181b !important;
    color: #f4f4f5 !important;
    border: 1px solid #27272a !important;
    border-radius: 6px !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    padding: 6px 14px !important;
    transition: background 0.15s ease, border-color 0.15s ease !important;
    box-shadow: none !important;
}

div.stButton > button:hover {
    background: #27272a !important;
    border-color: #3f3f46 !important;
    color: #ffffff !important;
}

/* Pestañas estilizadas */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px !important;
    background: #121215 !important;
    padding: 4px !important;
    border-radius: 8px !important;
    border: 1px solid #27272a !important;
    margin-bottom: 14px !important;
}

.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    color: #a1a1aa !important;
    font-size: 0.84rem !important;
    font-weight: 500 !important;
    padding: 6px 14px !important;
    border-radius: 6px !important;
    transition: color 0.15s ease, background 0.15s ease !important;
}

.stTabs [aria-selected="true"] {
    background: #27272a !important;
    color: #f4f4f5 !important;
    font-weight: 600 !important;
}

/* Componentes de audio e input */
div[data-testid="stAudioInput"] {
    background: #121215 !important;
    border: 1px solid #27272a !important;
    border-radius: 6px !important;
    padding: 10px !important;
    margin-bottom: 10px !important;
}

div[data-testid="stChatInput"] textarea {
    background: #121215 !important;
    color: #f4f4f5 !important;
    border: 1px solid #27272a !important;
    border-radius: 6px !important;
    font-size: 0.92rem !important;
}

/* Expansores y tablas */
div[data-testid="stExpander"] {
    background: #121215 !important;
    border: 1px solid #27272a !important;
    border-radius: 6px !important;
    margin-bottom: 8px !important;
}

.badge-status {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 0.72rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    text-transform: uppercase;
}

.badge-recibido { background: rgba(245, 158, 11, 0.12); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.3); }
.badge-proceso { background: rgba(59, 130, 246, 0.12); color: #60a5fa; border: 1px solid rgba(59, 130, 246, 0.3); }
.badge-terminado { background: rgba(16, 185, 129, 0.12); color: #34d399; border: 1px solid rgba(16, 185, 129, 0.3); }
.badge-entregado { background: rgba(113, 113, 122, 0.12); color: #a1a1aa; border: 1px solid rgba(113, 113, 122, 0.3); }

.item-row {
    background: #121215;
    border: 1px solid #27272a;
    border-radius: 6px;
    padding: 10px 14px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
</style>
"""
st.markdown(MINIMAL_DARK_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------
# OBTENCIÓN DE DATOS PARA TELEMETRÍA
# ---------------------------------------------------------
vehiculos_lista = db.listar_vehiculos()
clientes_lista = db.listar_clientes()
ordenes_lista = db.consultar_ordenes()
inventario_lista = db.listar_todo_inventario()

total_vehiculos = len(vehiculos_lista)
total_clientes = len(clientes_lista)
total_ordenes_activas = sum(1 for o in ordenes_lista if o["estado"] in ["recibido", "en_proceso"])
total_piezas_stock = sum(item["stock"] for item in inventario_lista)

# ---------------------------------------------------------
# 1. BARRA SUPERIOR SOBRIA
# ---------------------------------------------------------
st.markdown(
    f"""
    <div class="top-navbar">
        <div class="brand-section">
            <span class="brand-title">MECÁNICO AI</span>
            <span class="brand-badge">SISTEMA DE TALLER</span>
        </div>
        <div class="kpi-container">
            <div class="kpi-pill">VEHÍCULOS <b>{total_vehiculos}</b></div>
            <div class="kpi-pill">CLIENTES <b>{total_clientes}</b></div>
            <div class="kpi-pill active">ÓRDENES ACTIVAS <b>{total_ordenes_activas}</b></div>
            <div class="kpi-pill">REFACCIONES EN STOCK <b>{total_piezas_stock}</b></div>
            <div class="kpi-pill status">● EN LÍNEA</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# 2. ESTRUCTURA DE 2 COLUMNAS (RECEPCIÓN Y MONITOR OPERATIVO)
# ---------------------------------------------------------
col_chat, col_operaciones = st.columns([0.42, 0.58], gap="medium")

# =========================================================
# COLUMNA IZQUIERDA: TERMINAL DE VOZ Y ASISTENTE
# =========================================================
with col_chat:
    st.markdown(
        """
        <div class="panel-header">
            <span class="panel-header-title">Consola de Recepción y Diagnóstico</span>
            <span style="font-size:0.75rem; color:#71717a; font-family:'JetBrains Mono';">GROQ / WHISPER</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Reproducción TTS en el navegador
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

    # Contenedor de chat
    chat_container = st.container(height=420)
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(
                    f"""
                    <div class="msg-container msg-user">
                        <div class="msg-sender user">Recepcionista</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"""
                    <div class="msg-container msg-assistant">
                        <div class="msg-sender assistant">Asistente Mecánico</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Captura de voz
    st.write("###### Dictado por Micrófono:")
    audio_capturado = st.audio_input("Grabar comando de voz", label_visibility="collapsed")

    # Función para procesar entrada
    def procesar_entrada_usuario(texto: str):
        if not texto.strip():
            return
        st.session_state.chat_history.append({"role": "user", "content": texto})
        with st.spinner("Procesando solicitud..."):
            try:
                respuesta = st.session_state.agent.procesar_mensaje(texto)
            except Exception as e:
                respuesta = f"Error al procesar la solicitud: {e}"

        st.session_state.chat_history.append({"role": "assistant", "content": respuesta})
        st.session_state.last_assistant_voice = respuesta
        st.rerun()

    # Procesamiento de audio
    if audio_capturado is not None:
        audio_bytes = audio_capturado.getvalue()
        if audio_bytes != st.session_state.last_processed_audio_bytes:
            st.session_state.last_processed_audio_bytes = audio_bytes
            with st.spinner("Transcribiendo audio..."):
                try:
                    texto_transcrito = st.session_state.transcriber.transcribir_audio(
                        audio_capturado, filename="audio_recepcion.wav"
                    )
                    if texto_transcrito:
                        procesar_entrada_usuario(texto_transcrito)
                    else:
                        st.warning("No se detectó voz clara en la grabación.")
                except Exception as e:
                    st.error(f"Error en transcripción: {e}")

    # Entrada de texto alternativa
    texto_input = st.chat_input("Escriba una instrucción o describa la falla...")
    if texto_input:
        procesar_entrada_usuario(texto_input)

    # Botón de reinicio
    st.write("")
    if st.button("Reiniciar Sesión de Conversación", use_container_width=True):
        st.session_state.agent.reset_chat()
        st.session_state.chat_history = [
            {
                "role": "assistant",
                "content": "Sesión reiniciada. ¿En qué le puedo asistir con el taller?",
            }
        ]
        st.session_state.last_assistant_voice = None
        st.rerun()


# =========================================================
# COLUMNA DERECHA: MONITOR OPERATIVO DEL TALLER
# =========================================================
with col_operaciones:
    tabs = st.tabs(
        [
            "Órdenes de Servicio",
            "Parque Vehicular",
            "Clientes",
            "Inventario",
        ]
    )

    # -----------------------------------------------------
    # PESTAÑA 1: ÓRDENES DE SERVICIO
    # -----------------------------------------------------
    with tabs[0]:
        if ordenes_lista:
            for o in ordenes_lista:
                badge_class = {
                    "recibido": "badge-recibido",
                    "en_proceso": "badge-proceso",
                    "terminado": "badge-terminado",
                    "entregado": "badge-entregado",
                }.get(o["estado"], "badge-entregado")

                with st.expander(
                    f"Orden #{o['id']} · {o['marca']} {o['modelo']} ({o['placas']})",
                    expanded=(o["id"] == ordenes_lista[0]["id"]),
                ):
                    st.markdown(f"**Cliente:** {o['cliente']} &nbsp;·&nbsp; **Contacto:** `{o['telefono'] or 'Sin teléfono'}`")
                    st.markdown(f"**Falla Reportada:** {o['descripcion_falla']}")
                    if o.get("diagnostico_preliminar"):
                        st.markdown(
                            f"""
                            <div style="background:#18181b; border-left:2px solid #3b82f6; padding:8px 12px; margin:8px 0; border-radius:4px; font-size:0.88rem;">
                                <span style="color:#60a5fa; font-weight:600;">Diagnóstico Técnico Preliminar:</span><br>
                                <span style="color:#d4d4d8;">{o['diagnostico_preliminar']}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    st.markdown(
                        f"""
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:8px;">
                            <span class="badge-status {badge_class}">{o['estado']}</span>
                            <span style="font-size:0.75rem; color:#71717a;">Ingreso: {o['fecha_ingreso']}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No hay órdenes de servicio activas.")

    # -----------------------------------------------------
    # PESTAÑA 2: PARQUE VEHICULAR
    # -----------------------------------------------------
    with tabs[1]:
        if vehiculos_lista:
            for v in vehiculos_lista:
                st.markdown(
                    f"""
                    <div class="item-row">
                        <div>
                            <span style="font-weight:600; color:#f4f4f5; font-size:0.95rem;">{v['marca']} {v['modelo']}</span>
                            <span style="color:#a1a1aa; font-size:0.85rem;">({v['anio'] or 'S/A'})</span><br>
                            <span style="color:#71717a; font-size:0.82rem;">Propietario: {v['propietario']} &nbsp;·&nbsp; Color: {v['color'] or 'N/E'}</span>
                        </div>
                        <div>
                            <span style="background:#18181b; border:1px solid #27272a; border-radius:4px; padding:3px 8px; font-family:'JetBrains Mono'; font-size:0.85rem; color:#e4e4e7;">
                                {v['placas'] or 'SIN PLACAS'}
                            </span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No hay vehículos registrados.")

    # -----------------------------------------------------
    # PESTAÑA 3: CLIENTES
    # -----------------------------------------------------
    with tabs[2]:
        if clientes_lista:
            for c in clientes_lista:
                st.markdown(
                    f"""
                    <div class="item-row">
                        <div>
                            <span style="font-weight:600; color:#f4f4f5; font-size:0.95rem;">{c['nombre']}</span><br>
                            <span style="color:#71717a; font-size:0.82rem;">{c['correo'] or 'Sin correo registrado'}</span>
                        </div>
                        <div>
                            <span style="font-family:'JetBrains Mono'; font-size:0.85rem; color:#a1a1aa;">
                                {c['telefono'] or 'Sin teléfono'}
                            </span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No hay clientes registrados.")

    # -----------------------------------------------------
    # PESTAÑA 4: INVENTARIO
    # -----------------------------------------------------
    with tabs[3]:
        if inventario_lista:
            datos_tabla = [
                {
                    "Código": item["codigo"],
                    "Refacción": item["nombre"],
                    "Categoría": item["categoria"],
                    "Stock": f"{item['stock']} uds",
                    "Precio Unitario": f"${item['precio_unitario']:.2f}",
                    "Ubicación": item["ubicacion"],
                }
                for item in inventario_lista
            ]
            st.dataframe(datos_tabla, use_container_width=True, height=420)
        else:
            st.info("No hay refacciones en almacén.")
