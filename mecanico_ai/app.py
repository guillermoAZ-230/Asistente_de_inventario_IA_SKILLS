import base64
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

import streamlit as st
import database as db
import ticket_generator as tg
from agent import MecanicoAgent
from voice import VoiceTranscriber

# ---------------------------------------------------------
# CONFIGURACIÓN DE PÁGINA
# ---------------------------------------------------------
st.set_page_config(
    page_title="Mecánico AI",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Inicializar Base de Datos SQLite
db.init_db()

# PIN de seguridad esencial del taller (Modificable en .env o por defecto 1234)
MASTER_PIN = os.environ.get("TALLER_PIN", "1234")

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

if "avatar_visible" not in st.session_state:
    st.session_state.avatar_visible = True

if "toast_msg" not in st.session_state:
    st.session_state.toast_msg = None

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {
            "role": "assistant",
            "content": (
                "Hola. Soy **Kazuichi Soda**, tu asistente de taller automotriz. "
                "Puedes dictarme por micrófono o escribirme para registrar clientes, vehículos, "
                "crear órdenes de servicio, checar refacciones o diagnosticar cualquier falla que reporte un cliente."
            ),
        }
    ]

if "last_processed_audio_bytes" not in st.session_state:
    st.session_state.last_processed_audio_bytes = None

if "last_assistant_voice" not in st.session_state:
    st.session_state.last_assistant_voice = None

# Mostrar toast pendiente si existe
if st.session_state.toast_msg:
    st.toast(st.session_state.toast_msg)
    st.session_state.toast_msg = None

# ---------------------------------------------------------
# ESTILOS CSS ESTILO DANGANGAME (MIDNIGHT NAVY + CIAN / AZUL SUTIL)
# ---------------------------------------------------------
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Orbitron:wght@600;800&display=swap');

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
    padding-bottom: 1.5rem !important;
    max-width: 98% !important;
}

/* 1. Tarjeta del Avatar */
.char-card {
    background: #0c1322;
    border: 1px solid rgba(56, 189, 248, 0.35);
    border-top: 3px solid #38bdf8;
    border-radius: 10px;
    padding: 28px 16px;
    text-align: center;
    min-height: 515px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    gap: 6px;
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.5), inset 0 0 15px rgba(56, 189, 248, 0.04);
}

.char-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 1.15rem;
    font-weight: 800;
    color: #38bdf8;
    letter-spacing: 1px;
    margin-bottom: 2px;
}

.char-subtitle {
    font-size: 0.76rem;
    color: #94a3b8;
    font-family: 'JetBrains Mono', monospace;
    margin-bottom: 20px;
}

.avatar-ring {
    width: 165px;
    height: 165px;
    margin: 0 auto 20px auto;
    border-radius: 50%;
    border: 3px solid #38bdf8;
    box-shadow: 0 0 20px rgba(56, 189, 248, 0.4), inset 0 0 10px rgba(56, 189, 248, 0.2);
    overflow: hidden;
    background: #080d1a;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: all 0.3s ease;
}

.avatar-ring.preocupado {
    border-color: #f43f5e !important;
    box-shadow: 0 0 22px rgba(244, 63, 94, 0.6), inset 0 0 10px rgba(244, 63, 94, 0.3) !important;
}

.avatar-ring.exito {
    border-color: #10b981 !important;
    box-shadow: 0 0 22px rgba(16, 185, 129, 0.6), inset 0 0 10px rgba(16, 185, 129, 0.3) !important;
}

.avatar-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center 10%;
    transform: scale(1.6);
    transform-origin: center 15%;
}

.status-pill {
    display: inline-block;
    padding: 5px 16px;
    border-radius: 20px;
    font-size: 0.78rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    letter-spacing: 0.5px;
    margin-bottom: 12px;
}

.status-pill.base {
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.4);
    color: #38bdf8;
}

.status-pill.exito {
    background: rgba(16, 185, 129, 0.12);
    border: 1px solid rgba(16, 185, 129, 0.4);
    color: #34d399;
}

.status-pill.preocupado {
    background: rgba(244, 63, 94, 0.12);
    border: 1px solid rgba(244, 63, 94, 0.4);
    color: #fb7185;
}

/* 2. Cabeceras Locales y Cajas */
.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #0f172a;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 10px 16px;
    margin-bottom: 12px;
}

.section-header-title {
    font-family: 'Orbitron', sans-serif;
    font-size: 0.95rem;
    font-weight: 700;
    color: #38bdf8;
    display: flex;
    align-items: center;
    gap: 8px;
}

.status-online-dot {
    color: #34d399;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.75rem;
    font-weight: 600;
}

/* Mensajes de Chat */
.chat-msg-assistant {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-left: 4px solid #38bdf8;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 10px;
    color: #f1f5f9;
    font-size: 0.94rem;
    line-height: 1.5;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.chat-msg-user {
    background: #131c31;
    border: 1px solid #1e293b;
    border-right: 4px solid #0284c7;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 10px;
    color: #e2e8f0;
    font-size: 0.94rem;
    line-height: 1.5;
}

.msg-label {
    font-size: 0.72rem;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    margin-bottom: 4px;
    text-transform: uppercase;
}

/* Botones con luz trasera azul suave */
div.stButton > button {
    background: #0f172a !important;
    color: #f8fafc !important;
    border: 1px solid #0284c7 !important;
    border-radius: 8px !important;
    font-size: 0.86rem !important;
    font-weight: 600 !important;
    padding: 6px 14px !important;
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

/* Inputs de Audio y Chat */
div[data-testid="stAudioInput"] {
    background: #0f172a !important;
    border: 1px solid rgba(56, 189, 248, 0.35) !important;
    border-radius: 8px !important;
    padding: 8px 12px !important;
    margin-bottom: 8px !important;
}

div[data-testid="stChatInput"] textarea {
    background: #0f172a !important;
    color: #f8fafc !important;
    border: 1px solid #1e293b !important;
    border-radius: 8px !important;
    font-size: 0.92rem !important;
}

/* Estilos de Pestañas y Tablas */
.stTabs [data-baseweb="tab-list"] {
    gap: 4px !important;
    background: #0f172a !important;
    padding: 4px !important;
    border-radius: 8px !important;
    border: 1px solid #1e293b !important;
    margin-bottom: 12px !important;
}

.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    color: #94a3b8 !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    padding: 6px 12px !important;
    border-radius: 6px !important;
}

.stTabs [aria-selected="true"] {
    background: #1e293b !important;
    border: 1px solid rgba(56, 189, 248, 0.4) !important;
    color: #38bdf8 !important;
    box-shadow: 0 2px 10px rgba(56, 189, 248, 0.2) !important;
}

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
    padding: 10px 14px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

/* Formularios de gestión manual */
.crud-box {
    background: #0b1120;
    border: 1px solid #1e293b;
    border-radius: 8px;
    padding: 14px;
    margin-bottom: 14px;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------
# CONSULTA FRESCA DE DATOS (GARANTIZA REACTIVIDAD EN TIEMPO REAL)
# ---------------------------------------------------------
clientes_lista = db.listar_clientes()
vehiculos_lista = db.listar_vehiculos()
ordenes_activas = db.consultar_ordenes(solo_activas=True)
ordenes_terminadas = db.consultar_ordenes(solo_terminadas=True)
inventario_lista = db.listar_todo_inventario()

# ---------------------------------------------------------
# LAYOUT DINÁMICO (Avatar | Chat | Monitor del Taller)
# ---------------------------------------------------------
if st.session_state.avatar_visible:
    col_avatar, col_chat, col_tablero = st.columns([0.24, 0.39, 0.37], gap="medium")
else:
    col_chat, col_tablero = st.columns([0.53, 0.47], gap="large")

# =========================================================
# COLUMNA 1: TARJETA DE KAZUICHI SODA (A LA IZQUIERDA)
# =========================================================
if st.session_state.avatar_visible:
    with col_avatar:
        estado_info = {
            "base": ("base", "● ESTADO: NORMAL"),
            "base2": ("base", "● RESPONDIENDO..."),
            "exito": ("exito", "● TAREA COMPLETADA"),
            "preocupado": ("preocupado", "● ALERTA DE SEGURIDAD"),
        }
        css_clase, texto_estado = estado_info.get(st.session_state.avatar_state, ("base", "● ESTADO: NORMAL"))
        img_src = AVATAR_IMAGES.get(st.session_state.avatar_state) or AVATAR_IMAGES.get("base")

        st.markdown(
            f"""
            <div class="char-card">
                <div class="char-title">KAZUICHI SODA</div>
                <div class="char-subtitle">Mecánico Definitivo</div>
                <div class="avatar-ring {css_clase}">
                    <img class="avatar-img" src="{img_src}" alt="Kazuichi Soda" />
                </div>
                <div class="status-pill {css_clase}">{texto_estado}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.write("")
        if st.button("Ocultar Tarjeta", use_container_width=True):
            st.session_state.avatar_visible = False
            st.rerun()


# =========================================================
# COLUMNA 2: CONSOLA DE CHAT Y VOZ (AL CENTRO)
# =========================================================
with col_chat:
    col_h_title, col_h_toggle = st.columns([0.65, 0.35])
    with col_h_title:
        st.markdown(
            """
            <div class="section-header" style="margin-bottom:0px;">
                <span class="section-header-title">👾 ASISTENTE VIRTUAL</span>
                <span class="status-online-dot">● EN LÍNEA</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_h_toggle:
        if not st.session_state.avatar_visible:
            if st.button("Ver Avatar", use_container_width=True):
                st.session_state.avatar_visible = True
                st.rerun()
        else:
            if st.button("🗑️ Limpiar", use_container_width=True):
                st.session_state.agent.reset_chat()
                st.session_state.avatar_state = "base"
                st.session_state.chat_history = [
                    {
                        "role": "assistant",
                        "content": "Conversación reiniciada. ¿En qué vehículo trabajamos hoy?",
                    }
                ]
                st.session_state.last_assistant_voice = None
                st.rerun()

    st.write("")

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

    # Ventana de mensajes de chat
    chat_container = st.container(height=390)
    with chat_container:
        for msg in st.session_state.chat_history:
            if msg["role"] == "user":
                st.markdown(
                    f"""
                    <div class="chat-msg-user">
                        <div class="msg-label" style="color:#0284c7;">RECEPCIONISTA</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"""
                    <div class="chat-msg-assistant">
                        <div class="msg-label" style="color:#38bdf8;">KAZUICHI SODA</div>
                        {msg["content"]}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Micrófono
    audio_capturado = st.audio_input("Hablar por micrófono", label_visibility="collapsed")

    # Función unificada para procesar entrada con detección de éxito y alerta
    def procesar_entrada_usuario(texto: str):
        if not texto.strip():
            return
        st.session_state.chat_history.append({"role": "user", "content": texto})

        st.session_state.avatar_state = "base2"
        with st.spinner("Procesando y ejecutando solicitud..."):
            try:
                respuesta = st.session_state.agent.procesar_mensaje(texto)

                resp_l = respuesta.lower()
                text_l = texto.lower()

                # Detección de alerta o advertencia de seguridad
                if any(w in resp_l or w in text_l for w in ["¿confirmas", "advertencia", "requiere confirmación", "peligro", "crítica", "no debe circular", "desbielar", "grúa"]):
                    nuevo_estado = "preocupado"
                # Detección de éxito en crear, actualizar o eliminar
                elif any(w in resp_l for w in ["éxito", "exitosamente", "registrado", "creada", "actualizado", "actualizada", "modificado", "modificada", "eliminado", "eliminada", "agregada", "agregado"]):
                    nuevo_estado = "exito"
                    st.session_state.toast_msg = "✅ Operación completada con éxito."
                else:
                    nuevo_estado = "base"

            except Exception as e:
                respuesta = f"Ocurrió un error al procesar: {e}"
                nuevo_estado = "preocupado"

        st.session_state.avatar_state = nuevo_estado
        st.session_state.chat_history.append({"role": "assistant", "content": respuesta})
        st.session_state.last_assistant_voice = respuesta
        st.rerun()

    # Procesar audio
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
                        st.warning("No se detectó voz clara en el audio.")
                except Exception as e:
                    st.error(f"Error de transcripción: {e}")

    # Entrada de texto
    texto_chat = st.chat_input("Escribe una instrucción o describe la falla...")
    if texto_chat:
        procesar_entrada_usuario(texto_chat)


# =========================================================
# COLUMNA 3: MONITOR OPERATIVO DEL TALLER (A LA DERECHA)
# =========================================================
with col_tablero:
    st.markdown(
        """
        <div class="section-header">
            <span class="section-header-title" style="color:#f8fafc;">📊 MONITOR DEL TALLER</span>
            <span class="status-online-dot" style="color:#38bdf8;">TIEMPO REAL</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_ordenes, tab_vehiculos, tab_clientes, tab_inventario, tab_manual = st.tabs(
        [
            "📋 ÓRDENES",
            "🚗 VEHÍCULOS",
            "👥 CLIENTES",
            "📦 REFACCIONES",
            "⚙️ GESTIÓN MANUAL",
        ]
    )

    # =====================================================
    # 1. ÓRDENES DIVIDIDAS (ACTIVAS EN RAMPA vs TERMINADAS)
    # =====================================================
    def render_card_orden(o, inventario_lista, prefix="ord"):
        color_estado = "#f59e0b" if o["estado"] == "recibido" else ("#38bdf8" if o["estado"] == "en_proceso" else ("#10b981" if o["estado"] == "terminado" else "#94a3b8"))
        placa_fmt = db.normalizar_placas(o["placas"]) or o["placas"]

        c_ini = float(o.get("costo_inicial") if o.get("costo_inicial") is not None else (o.get("costo_estimado") or 0.0))
        c_tot = float(o.get("costo_total") if o.get("costo_total") is not None else c_ini)
        n_refs = int(o.get("num_refacciones") or 0)
        tot_refs = float(o.get("total_refacciones") or 0.0)

        with st.expander(
            f"Orden #{o['id']} · {o['marca']} {o['modelo']} ({placa_fmt}) — [{o['estado'].upper()}] · Total: ${c_tot:,.2f}",
            expanded=(prefix == "act" and ordenes_activas and o["id"] == ordenes_activas[0]["id"]),
        ):
            st.markdown(f"**Propietario:** {o['cliente']} &nbsp;·&nbsp; **Teléfono:** `{o['telefono'] or 'Sin registrar'}`")
            st.markdown(f"**Falla / Servicio:** {o['descripcion_falla']}")
            if o.get("diagnostico_preliminar"):
                st.markdown(
                    f"""
                    <div style="background:#0b1120; border-left:3px solid #38bdf8; border-radius:4px; padding:8px 12px; margin:8px 0; font-size:0.88rem;">
                        <span style="color:#38bdf8; font-weight:600;">🔬 DIAGNÓSTICO TÉCNICO:</span><br>
                        <span style="color:#cbd5e1;">{o['diagnostico_preliminar']}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            # Resumen Financiero Automático
            st.markdown(
                f"""
                <div style="background:#060a14; border:1px solid #1e293b; border-radius:6px; padding:10px 14px; margin:10px 0;">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                        <span style="color:#94a3b8; font-size:0.82rem;">🔧 Mano de Obra / Diagnóstico:</span>
                        <span style="font-family:'JetBrains Mono'; color:#f8fafc; font-weight:600; font-size:0.88rem;">${c_ini:,.2f} MXN</span>
                    </div>
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
                        <span style="color:#94a3b8; font-size:0.82rem;">📦 Refacciones ({n_refs} piezas instaladas):</span>
                        <span style="font-family:'JetBrains Mono'; color:#38bdf8; font-weight:600; font-size:0.88rem;">+${tot_refs:,.2f} MXN</span>
                    </div>
                    <div style="border-top:1px dashed #334155; padding-top:6px; display:flex; justify-content:space-between; align-items:center;">
                        <span style="color:#38bdf8; font-weight:700; font-size:0.9rem;">TOTAL A PAGAR:</span>
                        <span style="font-family:'JetBrains Mono'; color:#10b981; font-weight:800; font-size:1.05rem;">${c_tot:,.2f} MXN</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Refacciones instaladas en esta orden
            refs_instaladas = db.listar_refacciones_de_orden(o["id"])
            es_orden_cerrada = o["estado"] in ["terminado", "entregado"]

            if refs_instaladas:
                st.markdown("<span style='color:#94a3b8; font-size:0.82rem; font-weight:600;'>Piezas en esta orden:</span>", unsafe_allow_html=True)
                for r in refs_instaladas:
                    if not es_orden_cerrada:
                        c_r1, c_r2 = st.columns([4, 1])
                        with c_r1:
                            st.markdown(f"• **{r['nombre']}** (`{r['codigo']}`) — x{r['cantidad']} &nbsp;·&nbsp; `${r['subtotal']:,.2f}`")
                        with c_r2:
                            if st.button("🗑️", key=f"btn_del_r_{prefix}_{r['id']}", help=f"Retirar {r['nombre']} y devolver al stock"):
                                res_del_r = db.eliminar_refaccion_de_orden(r["id"])
                                st.session_state.toast_msg = "✅ " + res_del_r["mensaje"]
                                st.rerun()
                    else:
                        st.markdown(f"• **{r['nombre']}** (`{r['codigo']}`) — x{r['cantidad']} &nbsp;·&nbsp; `${r['subtotal']:,.2f}`")

            # Botones de Acción
            if es_orden_cerrada:
                # En órdenes terminadas: SOLO se puede descargar el ticket
                try:
                    pdf_bytes = tg.generar_ticket_pdf_bytes(o["id"])
                    st.download_button(
                        label="📄 Descargar Ticket PDF (Orden Finalizada)",
                        data=pdf_bytes,
                        file_name=f"ticket_orden_{o['id']}.pdf",
                        mime="application/pdf",
                        key=f"dl_tkt_{prefix}_{o['id']}",
                        use_container_width=True,
                    )
                except Exception as e:
                    st.caption(f"Error ticket: {e}")
            else:
                # En órdenes activas: Descargar Ticket y Agregar Refacción
                col_b1, col_b2 = st.columns(2)
                with col_b1:
                    try:
                        pdf_bytes = tg.generar_ticket_pdf_bytes(o["id"])
                        st.download_button(
                            label="📄 Descargar Ticket PDF",
                            data=pdf_bytes,
                            file_name=f"ticket_orden_{o['id']}.pdf",
                            mime="application/pdf",
                            key=f"dl_tkt_{prefix}_{o['id']}",
                            use_container_width=True,
                        )
                    except Exception as e:
                        st.caption(f"Error ticket: {e}")

                with col_b2:
                    with st.popover("➕ Agregar Refacción", use_container_width=True):
                        inv_disponibles = [p for p in inventario_lista if p["stock"] > 0]
                        if inv_disponibles:
                            opts = {f"{p['nombre']} (${p['precio_unitario']:.2f} | Stock: {p['stock']})": p["id"] for p in inv_disponibles}
                            sel_p = st.selectbox("Selecciona pieza a instalar:", list(opts.keys()), key=f"sel_p_{prefix}_{o['id']}")
                            p_obj = next(p for p in inv_disponibles if p["id"] == opts[sel_p])
                            cant_p = st.number_input(
                                "Cantidad a descontar del stock:",
                                min_value=1,
                                max_value=int(p_obj["stock"]),
                                value=1,
                                key=f"cant_p_{prefix}_{o['id']}",
                            )
                            if st.button("Instalar en Orden", key=f"btn_apply_p_{prefix}_{o['id']}"):
                                res_add = db.agregar_refaccion_a_orden(orden_id=o["id"], refaccion_id=opts[sel_p], cantidad=int(cant_p))
                                if res_add.get("status") == "ok":
                                    st.session_state.toast_msg = "✅ " + res_add["mensaje"]
                                    st.rerun()
                                else:
                                    st.error(res_add["mensaje"])
                        else:
                            st.warning("No hay refacciones con stock disponible en el almacén.")

            st.markdown(
                f"""
                <div style="display:flex; justify-content:space-between; align-items:center; margin-top:8px;">
                    <span style="color:{color_estado}; font-weight:700; font-size:0.85rem; font-family:'JetBrains Mono';">● {o['estado'].upper()}</span>
                    <span style="font-size:0.75rem; color:#64748b;">Ingreso: {o['fecha_ingreso']}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_ordenes:
        subtab_activas, subtab_terminadas = st.tabs(
            [
                f"⚡ EN RAMPA / ACTIVAS ({len(ordenes_activas)})",
                f"✅ TERMINADAS / HISTÓRICO ({len(ordenes_terminadas)})",
            ]
        )

        # Órdenes Activas
        with subtab_activas:
            if ordenes_activas:
                for o in ordenes_activas:
                    render_card_orden(o, inventario_lista, prefix="act")
            else:
                st.info("No hay órdenes de servicio activas en este momento.")

        # Órdenes Terminadas / Entregadas
        with subtab_terminadas:
            if ordenes_terminadas:
                for o in ordenes_terminadas:
                    render_card_orden(o, inventario_lista, prefix="term")
            else:
                st.info("No hay órdenes finalizadas en el historial.")

    # =====================================================
    # 2. VEHÍCULOS (PLACAS SEPARADAS CADA 3 DÍGITOS)
    # =====================================================
    with tab_vehiculos:
        if vehiculos_lista:
            for v in vehiculos_lista:
                placa_fmt = db.normalizar_placas(v["placas"]) or v["placas"] or "SIN PLACAS"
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
                                {placa_fmt}
                            </span>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No hay vehículos registrados aún.")

    # =====================================================
    # 3. CLIENTES (NOMBRE + AL MENOS UN MEDIO DE CONTACTO)
    # =====================================================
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

    # =====================================================
    # 4. REFACCIONES EN ALMACÉN
    # =====================================================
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
            st.dataframe(datos_tabla, use_container_width=True, height=420, hide_index=True)
        else:
            st.info("Inventario vacío.")

    # =====================================================
    # 5. GESTIÓN MANUAL (CRUD 100% OFFLINE / 0 TOKENS)
    # =====================================================
    with tab_manual:
        st.markdown(
            """
            <div style="font-size:0.82rem; color:#94a3b8; margin-bottom:10px;">
                Panel de control directo en SQLite. Funciona sin consumir tokens ni depender de la API.
            </div>
            """,
            unsafe_allow_html=True,
        )

        crud_tab_cli, crud_tab_veh, crud_tab_ord, crud_tab_inv = st.tabs(
            [
                "👥 Clientes",
                "🚗 Vehículos",
                "📋 Órdenes",
                "📦 Refacciones",
            ]
        )

        # CRUD MANUAL: CLIENTES
        with crud_tab_cli:
            st.write("##### Alta de Cliente (Manual)")
            c_nom = st.text_input("Nombre completo (*Obligatorio)", key="crud_c_nom")
            c_col1, c_col2 = st.columns(2)
            with c_col1:
                c_tel = st.text_input("Teléfono (*Obligatorio tel o correo)", key="crud_c_tel")
            with c_col2:
                c_cor = st.text_input("Correo electrónico (*Obligatorio tel o correo)", key="crud_c_cor")

            if st.button("Guardar Cliente", key="btn_crud_add_cli"):
                res = db.registrar_cliente(nombre=c_nom, telefono=c_tel, correo=c_cor)
                if res.get("status") == "ok":
                    st.session_state.toast_msg = "✅ " + res["mensaje"]
                    st.rerun()
                else:
                    st.error(res["mensaje"])

            st.write("---")
            st.write("##### Modificar o Eliminar Cliente")
            if clientes_lista:
                c_dict = {f"#{c['id']} - {c['nombre']}": c['id'] for c in clientes_lista}
                c_sel = st.selectbox("Selecciona cliente a editar/borrar:", list(c_dict.keys()), key="crud_c_sel")
                c_sel_id = c_dict[c_sel]
                c_actual = next((c for c in clientes_lista if c['id'] == c_sel_id), None)

                if c_actual:
                    c_edit_nom = st.text_input("Editar Nombre", value=c_actual['nombre'], key=f"c_edit_nom_{c_sel_id}_{c_actual['nombre']}")
                    c_edit_tel = st.text_input("Editar Teléfono", value=c_actual['telefono'] or "", key=f"c_edit_tel_{c_sel_id}_{c_actual['telefono'] or ''}")
                    c_edit_cor = st.text_input("Editar Correo", value=c_actual['correo'] or "", key=f"c_edit_cor_{c_sel_id}_{c_actual['correo'] or ''}")

                    btn_c1, btn_c2 = st.columns(2)
                    with btn_c1:
                        if st.button("Actualizar Cliente", key="btn_c_upd"):
                            res = db.modificar_cliente(c_sel_id, nombre=c_edit_nom, telefono=c_edit_tel, correo=c_edit_cor)
                            if res.get("status") == "ok":
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error(res["mensaje"])
                    with btn_c2:
                        c_pin_del = st.text_input("PIN de seguridad para eliminar:", type="password", key="c_pin_del", placeholder="1234")
                        if st.button("Eliminar Cliente", key="btn_c_del"):
                            if c_pin_del == MASTER_PIN:
                                res = db.eliminar_cliente(c_sel_id, confirmado=True)
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error("PIN incorrecto. Ingrese el PIN de seguridad (1234).")

        # CRUD MANUAL: VEHÍCULOS
        with crud_tab_veh:
            st.write("##### Alta de Vehículo (Manual)")
            if clientes_lista:
                v_cli_dict = {f"#{c['id']} - {c['nombre']}": c['id'] for c in clientes_lista}
                v_propietario = st.selectbox("Dueño del vehículo (*Obligatorio):", list(v_cli_dict.keys()), key="crud_v_owner")
                v_owner_id = v_cli_dict[v_propietario]

                v_col1, v_col2 = st.columns(2)
                with v_col1:
                    v_marca = st.text_input("Marca (*Obligatorio)", placeholder="Nissan", key="crud_v_marca")
                    v_placas = st.text_input("Placas (*Obligatorio)", placeholder="ABC123D", key="crud_v_placas")
                with v_col2:
                    v_modelo = st.text_input("Modelo (*Obligatorio)", placeholder="Versa", key="crud_v_modelo")
                    v_color = st.text_input("Color (Opcional)", placeholder="Gris", key="crud_v_color")

                v_anio = st.number_input("Año (Opcional)", min_value=1980, max_value=2030, value=2020, key="crud_v_anio")

                if st.button("Registrar Vehículo", key="btn_crud_add_veh"):
                    res = db.registrar_vehiculo(
                        cliente_id=v_owner_id,
                        marca=v_marca,
                        modelo=v_modelo,
                        placas=v_placas,
                        anio=int(v_anio) if v_anio else None,
                        color=v_color,
                    )
                    if res.get("status") == "ok":
                        st.session_state.toast_msg = "✅ " + res["mensaje"]
                        st.rerun()
                    else:
                        st.error(res["mensaje"])
            else:
                st.warning("Primero debes registrar al menos un cliente para poder asociar un vehículo.")

            st.write("---")
            st.write("##### Modificar o Eliminar Vehículo")
            if vehiculos_lista:
                v_dict = {f"#{v['id']} - {v['marca']} {v['modelo']} ({v['placas']})": v['id'] for v in vehiculos_lista}
                v_sel = st.selectbox("Selecciona vehículo a editar/borrar:", list(v_dict.keys()), key="crud_v_sel")
                v_sel_id = v_dict[v_sel]
                v_act = next((v for v in vehiculos_lista if v['id'] == v_sel_id), None)

                if v_act:
                    v_e_marca = st.text_input("Marca", value=v_act['marca'], key=f"v_e_marca_{v_sel_id}_{v_act['marca']}")
                    v_e_modelo = st.text_input("Modelo", value=v_act['modelo'], key=f"v_e_modelo_{v_sel_id}_{v_act['modelo']}")
                    v_e_placas = st.text_input("Placas", value=v_act['placas'] or "", key=f"v_e_placas_{v_sel_id}_{v_act['placas'] or ''}")
                    v_e_color = st.text_input("Color", value=v_act['color'] or "", key=f"v_e_color_{v_sel_id}_{v_act['color'] or ''}")

                    btn_v1, btn_v2 = st.columns(2)
                    with btn_v1:
                        if st.button("Actualizar Vehículo", key="btn_v_upd"):
                            res = db.modificar_vehiculo(
                                vehiculo_id=v_sel_id,
                                marca=v_e_marca,
                                modelo=v_e_modelo,
                                placas=v_e_placas,
                                color=v_e_color,
                            )
                            if res.get("status") == "ok":
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error(res["mensaje"])
                    with btn_v2:
                        v_pin_del = st.text_input("PIN para eliminar auto:", type="password", key="v_pin_del", placeholder="1234")
                        if st.button("Eliminar Vehículo", key="btn_v_del"):
                            if v_pin_del == MASTER_PIN:
                                res = db.eliminar_vehiculo(v_sel_id, confirmado=True)
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error("PIN de seguridad incorrecto.")

        # CRUD MANUAL: ÓRDENES DE SERVICIO
        with crud_tab_ord:
            st.write("##### Crear Orden de Servicio (Manual)")
            if vehiculos_lista:
                o_veh_dict = {f"#{v['id']} · {v['marca']} {v['modelo']} ({v['placas']}) [Dueño: {v['propietario']}]": v['id'] for v in vehiculos_lista}
                o_veh_sel = st.selectbox("Vehículo a ingresar (*Obligatorio):", list(o_veh_dict.keys()), key="crud_o_veh")
                o_veh_id = o_veh_dict[o_veh_sel]

                o_falla = st.text_area("Descripción de la falla reportada (*Obligatorio):", placeholder="Rechinido en frenos y afinación...", key="crud_o_falla")
                o_c1, o_c2 = st.columns(2)
                with o_c1:
                    o_km = st.number_input("Kilometraje:", min_value=0, value=50000, key="crud_o_km")
                with o_c2:
                    o_costo = st.number_input("Costo Inicial / Mano de obra base ($):", min_value=0.0, value=0.0, key="crud_o_costo")

                if st.button("Crear Orden de Servicio", key="btn_crud_add_ord"):
                    res = db.crear_orden_servicio(
                        vehiculo_id=o_veh_id,
                        descripcion_falla=o_falla,
                        kilometraje=int(o_km) if o_km else None,
                        costo_inicial=float(o_costo),
                    )
                    if res.get("status") == "ok":
                        st.session_state.toast_msg = "✅ " + res["mensaje"]
                        st.rerun()
                    else:
                        st.error(res["mensaje"])
            else:
                st.warning("Debes registrar al menos un auto para levantar órdenes de servicio.")

            st.write("---")
            st.write("##### Gestionar Orden, Refacciones y Ticket")
            todas_ordenes = db.consultar_ordenes()
            if todas_ordenes:
                o_dict = {f"Orden #{o['id']} · {o['marca']} {o['modelo']} ({o['placas']}) - [{o['estado'].upper()}] · Total: ${o.get('costo_total', 0.0):,.2f}": o['id'] for o in todas_ordenes}
                o_sel = st.selectbox("Selecciona orden a gestionar:", list(o_dict.keys()), key="crud_o_sel")
                o_sel_id = o_dict[o_sel]
                o_act = next((o for o in todas_ordenes if o['id'] == o_sel_id), None)

                if o_act:
                    c_ini_act = float(o_act.get('costo_inicial') if o_act.get('costo_inicial') is not None else (o_act.get('costo_estimado') or 0.0))
                    c_tot_act = float(o_act.get('costo_total') if o_act.get('costo_total') is not None else c_ini_act)

                    st.markdown(
                        f"""
                        <div style="background:#060a14; border:1px solid #1e293b; border-radius:6px; padding:10px 14px; margin:8px 0;">
                            <span style="color:#94a3b8; font-size:0.85rem;">Costo Mano de Obra: <b>${c_ini_act:,.2f}</b> &nbsp;·&nbsp; Refacciones: <b>${float(o_act.get('total_refacciones') or 0.0):,.2f}</b></span><br>
                            <span style="color:#38bdf8; font-weight:700; font-size:1.05rem;">TOTAL GENERAL: ${c_tot_act:,.2f} MXN</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    estados_opts = ["recibido", "en_proceso", "terminado", "entregado"]
                    idx_est = estados_opts.index(o_act['estado']) if o_act['estado'] in estados_opts else 0
                    o_e_est = st.selectbox("Cambiar Estado:", estados_opts, index=idx_est, key=f"o_e_est_{o_sel_id}_{o_act['estado']}")
                    o_e_falla = st.text_area("Falla / Notas:", value=o_act['descripcion_falla'], key=f"o_e_falla_{o_sel_id}_{o_act['descripcion_falla']}")
                    o_e_costo = st.number_input("Editar Costo Inicial / Mano de Obra ($):", value=c_ini_act, key=f"o_e_costo_{o_sel_id}_{c_ini_act}")

                    btn_o1, btn_o2 = st.columns(2)
                    with btn_o1:
                        if st.button("Actualizar Datos de Orden", key="btn_o_upd"):
                            res = db.modificar_orden_servicio(
                                orden_id=o_sel_id,
                                estado=o_e_est,
                                descripcion_falla=o_e_falla,
                                costo_inicial=o_e_costo,
                            )
                            if res.get("status") == "ok":
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error(res["mensaje"])
                    with btn_o2:
                        o_pin_del = st.text_input("PIN para eliminar orden:", type="password", key="o_pin_del", placeholder="1234")
                        if st.button("Eliminar Orden", key="btn_o_del"):
                            if o_pin_del == MASTER_PIN:
                                res = db.eliminar_orden_servicio(o_sel_id, confirmado=True)
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error("PIN incorrecto.")

                    # Gestión de refacciones de esta orden seleccionada
                    st.write("---")
                    st.write(f"###### 🛠️ Refacciones instaladas en Orden #{o_sel_id}")
                    crud_refs = db.listar_refacciones_de_orden(o_sel_id)
                    es_ord_cerrada = o_act["estado"] in ["terminado", "entregado"]

                    if es_ord_cerrada:
                        st.info("🔒 Esta orden se encuentra TERMINADA / ENTREGADA (Cerrada). El catálogo de refacciones está bloqueado y solo se permite descargar el comprobante/ticket. Para agregar piezas, primero reactívala a estado 'en proceso'.")

                    if crud_refs:
                        for cr in crud_refs:
                            if not es_ord_cerrada:
                                rc1, rc2 = st.columns([4, 1])
                                with rc1:
                                    st.markdown(f"• **{cr['nombre']}** (`{cr['codigo']}`) — x{cr['cantidad']} &nbsp;·&nbsp; `${cr['subtotal']:,.2f}`")
                                with rc2:
                                    if st.button("Quitar", key=f"crud_rm_ref_{cr['id']}", help="Reintegra piezas al almacén y resta del costo"):
                                        res_rm = db.eliminar_refaccion_de_orden(cr["id"])
                                        st.session_state.toast_msg = "✅ " + res_rm["mensaje"]
                                        st.rerun()
                            else:
                                st.markdown(f"• **{cr['nombre']}** (`{cr['codigo']}`) — x{cr['cantidad']} &nbsp;·&nbsp; `${cr['subtotal']:,.2f}`")
                    else:
                        st.info("Esta orden no tiene refacciones cargadas.")

                    # Solo permitir añadir refacciones si la orden NO está cerrada
                    if not es_ord_cerrada:
                        inv_disp_crud = [p for p in inventario_lista if p["stock"] > 0]
                        if inv_disp_crud:
                            crud_opts_ref = {f"{p['nombre']} (${p['precio_unitario']:.2f} | Stock: {p['stock']})": p["id"] for p in inv_disp_crud}
                            crud_sel_r = st.selectbox("Refacción a añadir:", list(crud_opts_ref.keys()), key="crud_sel_r_add")
                            crud_p_obj = next(p for p in inv_disp_crud if p["id"] == crud_opts_ref[crud_sel_r])
                            crud_cant_r = st.number_input(
                                "Cantidad a descontar de inventario:",
                                min_value=1,
                                max_value=int(crud_p_obj["stock"]),
                                value=1,
                                key="crud_cant_r_add",
                            )
                            if st.button("➕ Instalar Refacción en esta Orden", key="btn_crud_apply_ref"):
                                res_app = db.agregar_refaccion_a_orden(orden_id=o_sel_id, refaccion_id=crud_opts_ref[crud_sel_r], cantidad=int(crud_cant_r))
                                if res_app.get("status") == "ok":
                                    st.session_state.toast_msg = "✅ " + res_app["mensaje"]
                                    st.rerun()
                                else:
                                    st.error(res_app["mensaje"])

                    # Botón para descargar el comprobante en PDF
                    st.write("---")
                    st.write("###### 📄 Comprobante / Ticket de Servicio")
                    try:
                        crud_pdf_bytes = tg.generar_ticket_pdf_bytes(o_sel_id)
                        st.download_button(
                            label=f"📄 Descargar Ticket PDF (Orden #{o_sel_id})",
                            data=crud_pdf_bytes,
                            file_name=f"ticket_orden_{o_sel_id}.pdf",
                            mime="application/pdf",
                            key=f"crud_dl_tkt_btn_{o_sel_id}",
                            use_container_width=True,
                        )
                    except Exception as e:
                        st.caption(f"No se pudo compilar el ticket: {e}")

        # CRUD MANUAL: REFACCIONES EN ALMACÉN
        with crud_tab_inv:
            st.write("##### Alta de Nueva Refacción (Manual)")
            r_nom = st.text_input("Nombre de la refacción (*Obligatorio):", placeholder="Balatas cerámicas delanteras", key="crud_r_nom")
            r_c1, r_c2 = st.columns(2)
            with r_c1:
                r_stock = st.number_input("Cantidad inicial en stock:", min_value=0, value=10, key="crud_r_stock")
                r_cat = st.text_input("Categoría:", placeholder="Frenos / Suspensión / etc.", key="crud_r_cat")
            with r_c2:
                r_precio = st.number_input("Precio unitario ($):", min_value=0.0, value=500.0, key="crud_r_precio")
                r_ubi = st.text_input("Ubicación en taller:", placeholder="Estante A1", key="crud_r_ubi")

            if st.button("Guardar Refacción en Almacén", key="btn_crud_add_ref"):
                res = db.agregar_refaccion(
                    nombre=r_nom,
                    stock=int(r_stock),
                    precio_unitario=float(r_precio),
                    categoria=r_cat,
                    ubicacion=r_ubi,
                )
                if res.get("status") == "ok":
                    st.session_state.toast_msg = "✅ " + res["mensaje"]
                    st.rerun()
                else:
                    st.error(res["mensaje"])

            st.write("---")
            st.write("##### Ajustar Stock, Precio o Eliminar Refacción")
            if inventario_lista:
                r_dict = {f"#{i['id']} - {i['nombre']} ({i['codigo']}) [Stock: {i['stock']}]:": i['id'] for i in inventario_lista}
                r_sel = st.selectbox("Selecciona refacción:", list(r_dict.keys()), key="crud_r_sel")
                r_sel_id = r_dict[r_sel]
                r_act = next((i for i in inventario_lista if i['id'] == r_sel_id), None)

                if r_act:
                    r_e_nom = st.text_input("Nombre Pieza", value=r_act['nombre'], key=f"r_e_nom_{r_sel_id}_{r_act['nombre']}")
                    r_e_stk = st.number_input("Ajustar Stock", value=int(r_act['stock']), key=f"r_e_stk_{r_sel_id}_{r_act['stock']}")
                    r_e_prc = st.number_input("Ajustar Precio ($)", value=float(r_act['precio_unitario']), key=f"r_e_prc_{r_sel_id}_{r_act['precio_unitario']}")

                    btn_r1, btn_r2 = st.columns(2)
                    with btn_r1:
                        if st.button("Actualizar Pieza", key="btn_r_upd"):
                            res = db.modificar_refaccion(
                                producto_id=r_sel_id,
                                nombre=r_e_nom,
                                stock=int(r_e_stk),
                                precio_unitario=float(r_e_prc),
                            )
                            if res.get("status") == "ok":
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error(res["mensaje"])
                    with btn_r2:
                        r_pin_del = st.text_input("PIN para eliminar refacción:", type="password", key="r_pin_del", placeholder="1234")
                        if st.button("Eliminar Refacción", key="btn_r_del"):
                            if r_pin_del == MASTER_PIN:
                                res = db.eliminar_refaccion(r_sel_id, confirmado=True)
                                st.session_state.toast_msg = "✅ " + res["mensaje"]
                                st.rerun()
                            else:
                                st.error("PIN incorrecto.")
