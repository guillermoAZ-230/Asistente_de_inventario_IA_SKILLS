import os
import time
import streamlit as st
from agent import SoftwareAgent
from auth_db import (
    autenticar_usuario,
    init_db,
    registrar_resultado,
    registrar_usuario,
)
from skills import SKILL_CATALOG

st.set_page_config(
    page_title="Taller: Agente con Skills",
    page_icon="",
    layout="wide"
)

# Inicializar tablas en SQLite
init_db()

# Inicialización de variables en memoria de sesión
if "usuario_id" not in st.session_state:
    st.session_state.usuario_id = None

if "username" not in st.session_state:
    st.session_state.username = None


def limpiar_bloques_codigo(texto: str) -> str:
    """Elimina las etiquetas markdown ``` para guardar código puro en el archivo."""
    lineas = texto.strip().splitlines()
    if lineas and lineas[0].startswith("```"):
        lineas = lineas[1:]
    if lineas and lineas[-1].startswith("```"):
        lineas = lineas[:-1]
    return "\n".join(lineas)


# ----------------------------------------------------
# 1. AUTENTICACIÓN: LOGIN Y REGISTRO
# ----------------------------------------------------
if st.session_state.usuario_id is None:
    st.title(" Acceso al Laboratorio de Agentes")
    tab_login, tab_registro = st.tabs(["Iniciar Sesión", "Registrarse"])

    with tab_login:
        st.subheader("Ingreso de Alumno")
        user = st.text_input("Usuario", key="login_user")
        pwd = st.text_input("Contraseña", type="password", key="login_pwd")
        if st.button("Entrar", type="primary"):
            user_id = autenticar_usuario(user, pwd)
            if user_id:
                st.session_state.usuario_id = user_id
                st.session_state.username = user
                st.rerun()
            else:
                st.error("Credenciales incorrectas.")

    with tab_registro:
        st.subheader("Crear Cuenta de Práctica")
        new_user = st.text_input("Nuevo Usuario", key="reg_user")
        new_pwd = st.text_input("Nueva Contraseña", type="password", key="reg_pwd")
        if st.button("Registrar"):
            ok, msg = registrar_usuario(new_user, new_pwd)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    st.stop()


# ----------------------------------------------------
# 2. PANEL PRINCIPAL DEL AGENTE Y SKILLS
# ----------------------------------------------------
st.sidebar.title(f" Alumno: {st.session_state.username}")
if st.sidebar.button("Cerrar Sesión"):
    st.session_state.usuario_id = None
    st.session_state.username = None
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.subheader(" Configuración")

# Modelo activo y validado para tu entorno de Groq
modelo_seleccionado = st.sidebar.selectbox(
    "Modelo Groq Activo",
    ["qwen/qwen3.8-27b"],
    index=0
)

st.title("Agente de Software Modular por Skills")
st.caption("Práctica de arquitectura: Agente central con catálogo de destrezas declarativas.")

prompt_idea = st.text_area(
    "Describe la aplicación que quieres que el software genere:",
    value="Un sistema de inventario para una papelería pequeña con control de stock y alertas de reposición.",
    height=90
)

st.subheader("Catálogo de Skills Disponibles")
cols = st.columns(len(SKILL_CATALOG))
seleccionadas = []

for i, (key, meta) in enumerate(SKILL_CATALOG.items()):
    with cols[i]:
        checked = st.checkbox(meta["nombre"], value=True, key=f"chk_{key}")
        st.caption(meta["descripcion"])
        if checked:
            seleccionadas.append(key)

if st.button("Ejecutar Skills con el Agente", type="primary"):
    if not prompt_idea.strip():
        st.warning("Escribe una descripción del proyecto antes de ejecutar.")
    elif not seleccionadas:
        st.warning("Selecciona al menos una skill para procesar.")
    else:
        try:
            agente = SoftwareAgent(model_name=modelo_seleccionado)
            st.write("---")
            total_skills = len(seleccionadas)

            for idx, skill_id in enumerate(seleccionadas):
                info_skill = SKILL_CATALOG[skill_id]
                with st.spinner(f"Ejecutando {info_skill['nombre']}..."):
                    intentos = 0
                    exito = False
                    resultado = ""

                    # Bucle con tolerancia a fallos y reintentos ante error 429
                    while intentos < 3 and not exito:
                        try:
                            resultado = agente.ejecutar_skill(skill_id, prompt_idea)
                            exito = True
                        except Exception as err:
                            if "429" in str(err):
                                intentos += 1
                                st.info(
                                    f"Límite OTPM de Groq alcanzado. Esperando 25 segundos para reintentar "
                                    f"{info_skill['nombre']} (Intento {intentos}/3)..."
                                )
                                time.sleep(25)
                            else:
                                raise err

                    if not exito:
                        st.error(f"No fue posible completar {info_skill['nombre']} tras 3 intentos.")
                        continue

                    # Persistencia en SQLite
                    registrar_resultado(
                        usuario_id=st.session_state.usuario_id,
                        tema=prompt_idea,
                        skill=skill_id,
                        salida=resultado
                    )

                    # Guardado en disco
                    contenido_limpio = limpiar_bloques_codigo(resultado)
                    with open(info_skill["archivo_salida"], "w", encoding="utf-8") as f:
                        f.write(contenido_limpio)

                    st.success(f"{info_skill['nombre']} generada exitosamente en `{info_skill['archivo_salida']}`")
                    with st.expander(f"Ver salida de {info_skill['archivo_salida']}"):
                        st.code(contenido_limpio)

                    # Pausa preventiva entre ejecuciones para reponer la cuota por minuto
                    if idx < total_skills - 1:
                        time.sleep(12)

            st.balloons()
        except Exception as e:
            st.error(f"Error durante la ejecución del agente: {str(e)}")

