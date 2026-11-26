import base64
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
# CONFIGURACIÓN DE PÁGINA (WIDE + TEMA NOCTURNO)
# ---------------------------------------------------------
st.set_page_config(
    page_title="Mecánico AI",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicializar Base de Datos SQLite
db.init_db()

# ---------------------------------------------------------
# CARGA DE ASSETS EN BASE64 (AVATARES DE KAZUICHI SODA)
# ---------------------------------------------------------
ASSETS_DIR = os.path.join(CURRENT_DIR, "assets")

def get_base64_image(filename: str) -> str:
    path = os.path.join(ASSETS_DIR, filename)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f"data:image/png;base64,{base64.b64encode(f.read()).decode()}"
    return ""

AVATAR_IMAGES = {
    "base": get_base64_image("Kazuichi_Soda_Base.png"),
    "base2": get_base64_image("Kazuichi_Soda_Base2.png"),
    "exito": get_base64_image("Kazuichi_Soda_Exito.png"),
    "preocupado": get_base64_image("Kazuichi_Soda_Preocupado.png"),
}

# ---------------------------------------------------------
# ESTADO DE SESIÓN
# ---------------------------------------------------------
if "agent" not in st.session_state:
    st.session_state.agent = MecanicoAgent()

if "transcriber" not in st.session_state:
    st.session_state.transcriber = VoiceTranscriber()

if "avatar_state" not in st.session_state:
    st.session_state.avatar_state = "base"

if "mostrar_avatar" not in st.session_state:
    st.session_state.mostrar_avatar = True

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "content": (
                "Hola. Soy **Mecánico AI**, tu asistente de taller. "
                "Puedes dictarme por voz o escribir para dar de alta clientes, registrar autos, "
                "crear órdenes de servicio, consultar refacciones o pedirme un diagnóstico preliminar ante cualquier falla reportada."
            ),
        }
    ]

if "last_processed_audio_bytes" not in st.session_state:
    st.session_state.last_processed_audio_bytes = None

if "last_assistant_voice" not in st.session_state:
    st.session_state.last_assistant_voice = None

# ---------------------------------------------------------
# ESTILOS VISUALES (PALETA MIDNIGHT BLUE + CUADRÍCULA SUTIL + LUCES SUAVES)
# ---------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

/* Fondo Midnight Blue con cuadrícula sutil inspirada en DanganGame */
.stApp {
    background-color: #080d1a !important;
    background-image: 
        linear-gradient(rgba(14, 165, 233, 0.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(14, 165, 233, 0.035) 1px, transparent 1px) !important;
    background-size: 26px 26px !important;
    color: #e2e8f0 !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

header, footer { visibility: hidden !important; height: 0 !important; }
.block-container {
    padding-top: 1.2rem !important;
    padding-bottom: 2rem !important;
    max-width: 98% !important;
}

/* Cabecera limpia y estilizada */
.main-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 12px 20px;
    margin-bottom: 18px;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4);
}

.main-header-title {
    font-size: 1.2rem;
    font-weight: 700;
    color: #f8fafc;
    display: flex;
    align-items: center;
    gap: 10px;
}

.main-header-subtitle {
    font-size: 0.8rem;
    color: #38bdf8;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 500;
}

.status-badge {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.35);
    color: #34d399;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}

/* Tarjeta del Avatar (Kazuichi Soda con zoom facial) */
.avatar-card {
    background: #0c1427;
    border: 1px solid rgba(56, 189, 248, 0.3);
    border-radius: 10px;
    padding: 14px 16px;
    text-align: center;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), inset 0 0 15px rgba(56, 189, 248, 0.05);
    margin-bottom: 12px;
}

.avatar-ring {
    width: 145px;
    height: 145px;
    margin: 0 auto 10px auto;
    border-radius: 50%;
    border: 3px solid #38bdf8;
    box-shadow: 0 0 18px rgba(56, 189, 248, 0.4), inset 0 0 10px rgba(56, 189, 248, 0.2);
    overflow: hidden;
    display: flex;
    align-items: center;
    justify-content: center;
    background: #080d1a;
}

.avatar-ring.preocupado {
    border-color: #f43f5e !important;
    box-shadow: 0 0 20px rgba(244, 63, 94, 0.5), inset 0 0 10px rgba(244, 63, 94, 0.3) !important;
}

.avatar-ring.exito {
    border-color: #10b981 !important;
    box-shadow: 0 0 20px rgba(16, 185, 129, 0.5), inset 0 0 10px rgba(16, 185, 129, 0.3) !important;
}

/* Zoom y centrado exacto en la cara de Kazuichi Soda */
.avatar-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 12%;
    transform: scale(1.55);
    transform-origin: center 18%;
}

.avatar-name {
    font-size: 1.05rem;
    font-weight: 700;
    color: #f1f5f9;
    letter-spacing: 0.5px;
    margin-bottom: 2px;
}

.avatar-role {
    font-size: 0.76rem;
    color: #38bdf8;
    font-family: 'JetBrains Mono', monospace;
    margin-bottom: 8px;
}

.avatar-status-pill {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 14px;
    font-size: 0.75rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
}

.avatar-status-pill.base {
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.4);
    color: #38bdf8;
}

.avatar-status-pill.exito {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #34d399;
}

.avatar-status-pill.preocupado {
    background: rgba(244, 63, 94, 0.12);
    border: 1px solid rgba(244, 63, 94, 0.4);
    color: #fb7185;
}

/* Burbujas de Chat estilizadas */
.chat-bubble-assistant {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-left: 3px solid #38bdf8;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 10px;
    color: #f1f5f9;
    font-size: 0.94rem;
    line-height: 1.5;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.chat-bubble-user {
    background: #131c31;
    border: 1px solid #1e293b;
    border-right: 3px solid #0284c7;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 10px;
    color: #e2e8f0;
    font-size: 0.94rem;
    line-height: 1.5;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.chat-sender-label {
    font-size: 0.72rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

/* Botones con luz trasera azul suave (Elegante y no chillona) */
div.stButton > button {
    background: #0f172a !important;
    color: #f8fafc !important;
    border: 1px solid #0284c7 !important;
    border-radius: 8px !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    padding: 8px 16px !important;
    box-shadow: 0 3px 12px rgba(2, 132, 199, 0.25) !important;
    transition: all 0.2s ease !important;
}

div.stButton > button:hover {
    background: #1e293b !important;
    border-color: #38bdf8 !important;
    color: #ffffff !important;
    box-shadow: 0 4px 18px rgba(56, 189, 248, 0.45) !important;
    transform: translateY(-1px);
}

/* Grabador de Audio e Inputs */
div[data-testid="stAudioInput"] {
    background: #0f172a !important;
    border: 1px solid rgba(56, 189, 248, 0.35) !important;
    border-radius: 8px !important;
    padding: 8px 12px !important;
    margin-bottom: 8px !important;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.3) !important;
}

div[data-testid="stChatInput"] textarea {
    background: #0f172a !important;
    color: #f8fafc !important;
    border: 1px solid #1e293b !important;
    border-radius: 8px !important;
    font-size: 0.92rem !important;
}

/* Pestañas estilizadas */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px !important;
    background: #0f172a !important;
    padding: 6px !important;
    border-radius: 8px !important;
    border: 1px solid #1e293b !important;
    margin-bottom: 12px !important;
}

.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    color: #94a3b8 !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    padding: 8px 16px !important;
    border-radius: 6px !important;
    transition: all 0.2s ease !important;
}

.stTabs [aria-selected="true"] {
    background: #1e293b !important;
    border: 1px solid rgba(56, 189, 248, 0.4) !important;
    color: #38bdf8 !important;
    box-shadow: 0 2px 10px rgba(56, 189, 248, 0.2) !important;
}

/* Expansores y Tarjetas del Panel Derecho */
div[data-testid="stExpander"] {
    background: #0f172a !important;
    border: 1px solid #1e293b !important;
    border-radius: 8px !important;
    margin-bottom: 8px !important;
}

.data-row {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 12px 14px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------
# DATOS EN VIVO DEL TALLER
# ---------------------------------------------------------
vehiculos_lista = db.listar_vehiculos()
clientes_lista = db.listar_clientes()
ordenes_lista = db.consultar_ordenes()
inventario_lista = db.listar_todo_inventario()

# ---------------------------------------------------------
# CABECERA LIMPIA (SIN BARRAS CONFUSAS)
# ---------------------------------------------------------
st.markdown(
    """
    <div class="main-header">
        <div>
            <div class="main-header-title">🔧 MECÁNICO AI <span class="main-header-subtitle">· ASISTENTE DE TALLER</span></div>
        </div>
        <div class="status-badge">
            ● SISTEMA CONECTADO
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# ESTRUCTURA DE 2 COLUMNAS SIMULTÁNEAS (CHAT + DATOS EN PARALELO)
# ---------------------------------------------------------
col_chat, col_tablero = st.columns([1.02, 0.98], gap="large")

# =========================================================
# COLUMNA IZQUIERDA: ASISTENTE Y CONSOLA DE CHAT / VOZ
# =========================================================
with col_chat:
    # Selector/desplegable para mostrar u ocultar el avatar según el gusto del usuario
    col_tgl_avatar, col_btn_reset = st.columns([0.6, 0.4])
    with col_tgl_avatar:
        mostrar_avatar = st.toggle("Mostrar Asistente Visual", value=st.session_state.mostrar_avatar)
        st.session_state.mostrar_avatar = mostrar_avatar
    with col_btn_reset:
        if st.button("🗑️ Limpiar Chat", use_container_width=True):
            st.session_state.agent.reset_chat()
            st.session_state.avatar_state = "base"
            st.session_state.chat_history = [
                {
                    "role": "assistant",
                    "content": "Conversación reiniciada. ¿En qué vehículo u orden trabajamos hoy?",
                }
            ]
            st.session_state.last_assistant_voice = None
            st.rerun()

    # Tarjeta del Avatar (solo si está activada la opción)
    if st.session_state.mostrar_avatar:
        estado_info = {
            "base": ("base", "● OPERATIVO"),
            "base2": ("base", "● COMUNICANDO..."),
            "exito": ("exito", "● TAREA COMPLETADA"),
            "preocupado": ("preocupado", "● ALERTA MECÁNICA"),
        }
        css_clase, texto_estado = estado_info.get(st.session_state.avatar_state, ("base", "● OPERATIVO"))
        img_src = AVATAR_IMAGES.get(st.session_state.avatar_state) or AVATAR_IMAGES.get("base")

        st.markdown(
            f"""
            <div class="avatar-card">
                <div class="avatar-ring {css_clase}">
                    <img class="avatar-img" src="{img_src}" alt="Kazuichi Soda" />
                </div>
                <div class="avatar-name">Kazuichi Soda</div>
                <div class="avatar-role">Asistente Técnico de Taller</div>
                <div class="avatar-status-pill {css_clase}">{texto_estado}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Reproducción de voz en el navegador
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

    # Ventana de mensajes
    chat_height = 360 if st.session_state.mostrar_avatar else 520
    chat_container = st.container(height=chat_height)
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(
                    f"""
                    <div class="chat-bubble-user">
                        <div class="chat-sender-label" style="color:#38bdf8;">👤 RECEPCIONISTA</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"""
                    <div class="chat-bubble-assistant">
                        <div class="chat-sender-label" style="color:#38bdf8;">🔧 ASISTENTE MECÁNICO</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Micrófono en vivo
    audio_capturado = st.audio_input("Hablar por micrófono", label_visibility="collapsed")

    # Función para procesar y alternar expresiones del avatar
    def procesar_entrada_usuario(texto: str):
        if not texto.strip():
            return
        st.session_state.chat_history.append({"role": "user", "content": texto})

        st.session_state.avatar_state = "base2"
        with st.spinner("Procesando y ejecutando solicitud..."):
            try:
                respuesta = st.session_state.agent.procesar_mensaje(texto)

                # Reacción de expresión del avatar
                resp_l = respuesta.lower()
                text_l = texto.lower()
                if any(w in resp_l or w in text_l for w in ["crítica", "peligro", "no debe circular", "desbielar", "grúa", "urgencia alta", "fuga de líquido", "rechinido agudo"]):
                    nuevo_estado = "preocupado"
                elif any(w in resp_l for w in ["éxito", "registrado", "creada", "encontré", "guardado", "actualizada"]):
                    nuevo_estado = "exito"
                else:
                    nuevo_estado = "base"

            except Exception as e:
                respuesta = f"Ocurrió un error al procesar: {e}"
                nuevo_estado = "preocupado"

        st.session_state.avatar_state = nuevo_estado
        st.session_state.chat_history.append({"role": "assistant", "content": respuesta})
        st.session_state.last_assistant_voice = respuesta
        st.rerun()

    # Procesar audio si es nuevo
    if audio_capturado is not None:
        audio_bytes = audio_capturado.getvalue()
        if audio_bytes != st.session_state.last_processed_audio_bytes:
            st.session_state.last_processed_audio_bytes = audio_bytes
            with st.spinner("Transcribiendo audio..."):
                try:
                    texto_transcrito = st.session_state.transcriber.transcribir_audio(
                        audio_capturado, filename="voz_recepcion.wav"
                    )
                    if texto_transcrito:
                        procesar_entrada_usuario(texto_transcrito)
                    else:
                        st.warning("No se detectó voz en el audio.")
                except Exception as e:
                    st.error(f"Error de transcripción: {e}")

    # Entrada de texto
    texto_chat = st.chat_input("Escribe una instrucción o describe la falla...")
    if texto_chat:
        procesar_entrada_usuario(texto_chat)


# =========================================================
# COLUMNA DERECHA: DATOS DEL TALLER EN PARALELO (SIEMPRE VISIBLE)
# =========================================================
with col_tablero:
    st.markdown(
        """
        <div style="font-size:0.95rem; font-weight:700; color:#f8fafc; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center;">
            <span>📊 MONITOR DEL TALLER EN VIVO</span>
            <span style="font-size:0.75rem; color:#94a3b8; font-family:'JetBrains Mono';">DATOS EN TIEMPO REAL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_ordenes, tab_vehiculos, tab_clientes, tab_inventario = st.tabs(
        [
            "📋 ÓRDENES",
            "🚗 VEHÍCULOS",
            "👥 CLIENTES",
            "📦 REFACCIONES",
        ]
    )

    # 1. ÓRDENES DE SERVICIO
    with tab_ordenes:
        if ordenes_lista:
            for o in ordenes_lista:
                color_estado = {
                    "recibido": "#f59e0b",
                    "en_proceso": "#38bdf8",
                    "terminado": "#10b981",
                    "entregado": "#94a3b8",
                }.get(o["estado"], "#94a3b8")

                with st.expander(
                    f"Orden #{o['id']} · {o['marca']} {o['modelo']} ({o['placas']}) — [{o['estado'].upper()}]",
                    expanded=(o["id"] == ordenes_lista[0]["id"]),
                ):
                    st.markdown(f"**Propietario:** {o['cliente']} &nbsp;·&nbsp; **Teléfono:** `{o['telefono'] or 'Sin registrar'}`")
                    st.markdown(f"**Falla Reportada:** {o['descripcion_falla']}")
                    if o.get("diagnostico_preliminar"):
                        st.markdown(
                            f"""
                            <div style="background:#0b1120; border-left:3px solid #38bdf8; border-radius:4px; padding:8px 12px; margin:8px 0; font-size:0.88rem;">
                                <span style="color:#38bdf8; font-weight:600;">🔬 DIAGNÓSTICO TÉCNICO PRELIMINAR:</span><br>
                                <span style="color:#cbd5e1;">{o['diagnostico_preliminar']}</span>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    st.markdown(
                        f"""
                        <div style="display:flex; justify-content:space-between; align-items:center; margin-top:8px;">
                            <span style="color:{color_estado}; font-weight:700; font-size:0.85rem; font-family:'JetBrains Mono';">● {o['estado'].upper()}</span>
                            <span style="font-size:0.75rem; color:#64748b;">Fecha ingreso: {o['fecha_ingreso']}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            st.info("No hay órdenes de servicio activas.")

    # 2. VEHÍCULOS
    with tab_vehiculos:
        if vehiculos_lista:
            for v in vehiculos_lista:
                st.markdown(
                    f"""
                    <div class="data-row">
                        <div>
                            <span style="font-weight:700; color:#f8fafc; font-size:0.95rem;">🚘 {v['marca']} {v['modelo']}</span>
                            <span style="color:#94a3b8; font-size:0.85rem;">({v['anio'] or 'S/A'})</span><br>
                            <span style="color:#64748b; font-size:0.8rem;">Dueño: <b>{v['propietario']}</b> &nbsp;·&nbsp; Color: {v['color'] or 'No especificado'}</span>
                        </div>
                        <div>
                            <span style="background:#080d1a; border:1px solid #1e293b; border-radius:6px; padding:4px 10px; font-family:'JetBrains Mono'; color:#38bdf8; font-weight:600; font-size:0.88rem;">
                                {v['placas'] or 'SIN PLACAS'}
                            </span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No hay vehículos registrados aún.")

    # 3. CLIENTES
    with tab_clientes:
        if clientes_lista:
            for c in clientes_lista:
                st.markdown(
                    f"""
                    <div class="data-row">
                        <div>
                            <span style="font-weight:700; color:#f8fafc; font-size:0.95rem;">👤 {c['nombre']}</span><br>
                            <span style="color:#64748b; font-size:0.8rem;">✉️ {c['correo'] or 'Sin correo registrado'}</span>
                        </div>
                        <div>
                            <span style="font-family:'JetBrains Mono'; color:#38bdf8; font-size:0.85rem;">
                                📞 {c['telefono'] or 'Sin teléfono'}
                            </span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No hay clientes en el directorio.")

    # 4. REFACCIONES EN ALMACÉN
    with tab_inventario:
        if inventario_lista:
            datos_tabla = [
                {
                    "Código": item["codigo"],
                    "Refacción / Pieza": item["nombre"],
                    "Categoría": item["categoria"],
                    "Stock": f"{item['stock']} uds",
                    "Precio": f"${item['precio_unitario']:.2f}",
                    "Ubicación": item["ubicacion"],
                }
                for item in inventario_lista
            ]
            st.dataframe(datos_tabla, use_container_width=True, height=420)
        else:
            st.info("Inventario vacío.")
