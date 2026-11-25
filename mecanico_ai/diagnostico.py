"""
Módulo de Diagnóstico Mecánico Preliminar y Triage Automotriz.
Permite al asistente identificar posibles causas, nivel de urgencia,
pruebas físicas de taller y refacciones recomendadas a partir de los síntomas reportados.
"""

from typing import Any, Dict, List, Optional
import database as db

# Base de conocimiento de síntomas mecánicos comunes
PATRONES_FALLAS = [
    {
        "keywords": ["rechina", "rechinido", "chillido", "freno", "frenar", "balata", "disco"],
        "sistema": "Sistema de Frenos",
        "posibles_causas": [
            "Balatas desgastadas hasta el avisador acústico metálico.",
            "Discos de freno cristalizados, rayados o con ceja pronunciada.",
            "Polvo, suciedad o falta de lubricación en los pernos de la mordaza (caliper).",
        ],
        "urgencia": "Media-Alta",
        "seguridad_aviso": "Se puede circular distancias cortas con precaución, pero si el rechinido se convierte en raspado metálico continuo, dañará los discos y reducirá severamente el frenado.",
        "pruebas_taller": [
            "Medir espesor de pasta de balatas (mínimo seguro: 3mm).",
            "Inspeccionar superficie y espesor de discos de freno con micrómetro.",
            "Comprobar libre deslizamiento de pernos guía del caliper.",
        ],
        "refacciones_clave": ["balata", "disco", "liquido de freno"],
    },
    {
        "keywords": ["pedal esponjoso", "se va al fondo", "no frena", "fuga de liquido", "liquido de frenos"],
        "sistema": "Sistema Hidráulico de Frenos",
        "posibles_causas": [
            "Fuga de líquido de frenos en mangueras, bombines traseros o mordazas.",
            "Bomba maestra (cilindro maestro) dañada internamente (sellos rotos).",
            "Aire acumulado en las líneas del circuito hidráulico.",
        ],
        "urgencia": "Crítica - Inmediata",
        "seguridad_aviso": "PELIGRO: El vehículo NO debe circular bajo ninguna circunstancia. Riesgo total de pérdida de frenado. Requiere grúa.",
        "pruebas_taller": [
            "Inspección visual de fugas en las 4 ruedas y mangueras.",
            "Purga y prueba de presión del circuito de frenos.",
            "Revisar nivel y estado del líquido en el depósito.",
        ],
        "refacciones_clave": ["liquido de freno", "bomba", "balata"],
    },
    {
        "keywords": ["calienta", "calentamiento", "temperatura", "humo blanco", "hierve", "anticongelante", "radiador", "ventilador"],
        "sistema": "Sistema de Enfriamiento del Motor",
        "posibles_causas": [
            "Fuga o bajo nivel de anticongelante/refrigerante.",
            "Termostato atascado en posición cerrada.",
            "Motoventilador no activa por relevador, fusible o sensor de temperatura dañado.",
            "Bomba de agua con aspas desgastadas o fuga en el empaque.",
            "Empaque de culata (cabeza de motor) soplado o agrietado.",
        ],
        "urgencia": "Alta - Crítica",
        "seguridad_aviso": "Apagar el motor de inmediato. Seguir conduciendo con sobrecalentamiento causa deformación de cabeza, daño de empaque o desbielamiento total.",
        "pruebas_taller": [
            "Prueba de presión con bomba de vacío al radiador y tapón.",
            "Verificar activación del motoventilador a temperatura de operación.",
            "Checar presencia de gases de combustión en el depósito de anticongelante.",
        ],
        "refacciones_clave": ["anticongelante", "bomba", "termostato", "radiador"],
    },
    {
        "keywords": ["humo azul", "quema aceite", "consume aceite", "gasta aceite", "humo por escape"],
        "sistema": "Cámara de Combustión y Lubricación",
        "posibles_causas": [
            "Retenes o sellos de válvulas endurecidos o rotos.",
            "Anillos de pistón desgastados o pegados.",
            "Válvula PCV obstruida enviando vapores de aceite al múltiple de admisión.",
            "Desgaste en el turbo (en motores turboalimentados).",
        ],
        "urgencia": "Media",
        "seguridad_aviso": "El auto puede circular temporalmente vigilando estrictamente el nivel de aceite cada día, pero si se queda sin aceite el motor sufrirá desbielamiento catastrófico.",
        "pruebas_taller": [
            "Prueba de compresión y prueba de fugas de cilindros (leakdown test).",
            "Inspeccionar válvula PCV y ductos de admisión.",
            "Revisar estado de bujías (presencia de carbón húmedo y aceite).",
        ],
        "refacciones_clave": ["aceite", "bujia", "filtro"],
    },
    {
        "keywords": ["humo negro", "gasta gasolina", "tiembla", "jalonea", "cascabelea", "misfire", "check engine", "falla en baja"],
        "sistema": "Sistema de Inyección y Encendido",
        "posibles_causas": [
            "Bujías gastadas, carbonizadas o con calibración incorrecta.",
            "Bobinas de encendido o cables defectuosos provocando pérdida de chispa.",
            "Inyectores sucios o goteando exceso de gasolina.",
            "Sensor de oxígeno o sensor de masa de aire (MAF) sucio/dañado.",
            "Filtro de aire excesivamente sucio o saturado.",
        ],
        "urgencia": "Media",
        "seguridad_aviso": "Circular con falla de encendido contamina el catalizador y puede derretirlo, aumentando el costo de reparación.",
        "pruebas_taller": [
            "Escanear códigos OBD-II de falla (P0300 a P0304 u otros).",
            "Inspeccionar bujías y resistencia de bobinas.",
            "Verificar presión de la bomba de gasolina en riel de inyectores.",
        ],
        "refacciones_clave": ["bujia", "filtro", "aceite", "inyector"],
    },
    {
        "keywords": ["no arranca", "no prende", "da marcha", "pesado", "clic", "bateria", "marcha", "alternador"],
        "sistema": "Sistema Eléctrico de Arranque y Carga",
        "posibles_causas": [
            "Batería descargada, sin capacidad de CCA (amperaje de arranque) o con terminales sulfatadas.",
            "Motor de arranque (marcha) con carbones desgastados o bendix pegado.",
            "Alternador no cargando adecuadamente (falla de diodos o regulador de voltaje).",
        ],
        "urgencia": "Media-Alta",
        "seguridad_aviso": "El auto quedará varado si se apaga en ruta si el alternador no carga.",
        "pruebas_taller": [
            "Prueba de carga y estado de salud de batería con analizador digital.",
            "Medir voltaje de carga del alternador con motor encendido (debe rondar 13.8V a 14.5V).",
            "Medir caída de voltaje en terminales de arranque.",
        ],
        "refacciones_clave": ["bateria", "alternador", "marcha"],
    },
    {
        "keywords": ["tronido", "tronando", "bache", "golpeteo", "suspension", "volante vibra", "alineacion", "direccion dura", "rotula", "amortiguador"],
        "sistema": "Suspensión y Dirección",
        "posibles_causas": [
            "Amortiguadores vencidos, reventados o bases con juego.",
            "Rótulas, terminales de dirección o bieletas con holgura excesiva.",
            "Bujes de horquilla rotos o agrietados.",
            "Junta homocinética dañada (tronido característico tipo 'clac-clac' al dar vuelta acelerando).",
            "Bajo nivel de fluido de dirección hidráulica o banda floja.",
        ],
        "urgencia": "Media-Alta",
        "seguridad_aviso": "Riesgo de desprendimiento de rueda o pérdida de control si una rótula o terminal de dirección llega a romperse.",
        "pruebas_taller": [
            "Revisión en rampa con palanca para verificar holgura en rótulas y terminales.",
            "Inspección de cubrepolvos de flechas homocinéticas (fugas de grasa).",
            "Prueba de rebote y fuga de aceite en amortiguadores.",
        ],
        "refacciones_clave": ["amortiguador", "rotula", "buje"],
    },
    {
        "keywords": ["clutch", "embrague", "no entran las velocidades", "patina", "huele a quemado", "transmision"],
        "sistema": "Sistema de Transmisión y Embrague",
        "posibles_causas": [
            "Disco de clutch desgastado (patina al acelerar en pendientes).",
            "Collarín de empuje dañado (zumbido que desaparece al pisar pedal).",
            "Bomba o bombín esclavo de clutch con fuga hidráulica.",
            "Nivel bajo o aceite de transmisión degradado.",
        ],
        "urgencia": "Media-Alta",
        "seguridad_aviso": "Puede dejar de engranar velocidades en cualquier momento dejando el vehículo varado.",
        "pruebas_taller": [
            "Prueba de acople de embrague con freno de mano.",
            "Verificar purga y fuga en cilindro maestro/esclavo de embrague.",
            "Revisar nivel y viscosidad del aceite de transmisión.",
        ],
        "refacciones_clave": ["clutch", "aceite"],
    },
]


def diagnosticar_falla_mecanica(sintoma: str, vehiculo: Optional[str] = None) -> Dict[str, Any]:
    """
    Analiza la descripción del síntoma o falla reportada por el cliente,
    determina el sistema, posibles causas, urgencia, pruebas de taller
    y consulta disponibilidad de refacciones en el inventario del taller.
    """
    sintoma_lower = sintoma.lower()

    # Buscar coincidencia por palabras clave
    mejor_patron = None
    max_coincidencias = 0

    for patron in PATRONES_FALLAS:
        coincidencias = sum(1 for kw in patron["keywords"] if kw in sintoma_lower)
        if coincidencias > max_coincidencias:
            max_coincidencias = coincidencias
            mejor_patron = patron

    # Si no hubo coincidencia específica, generar orientación general
    if not mejor_patron:
        sistema = "Diagnóstico General de Motor / Chasis"
        posibles_causas = [
            f"Falla intermitente o específica relacionada con: '{sintoma}'.",
            "Requiere escaneo electrónico OBD-II e inspección física en rampa.",
            "Desgaste mecánico general o componentes flojos.",
        ]
        urgencia = "Media (Sujeta a inspección)"
        seguridad = "Se sugiere no forzar el vehículo y traerlo al taller para diagnóstico con escáner y revisión física en rampa."
        pruebas = [
            "Lectura de códigos de diagnóstico con escáner OBD-II multimarca.",
            "Inspección visual de fugas de fluidos (aceite, anticongelante, frenos).",
            "Prueba de manejo técnica con el recepcionista o maestro mecánico.",
        ]
        refacciones_buscar = ["filtro", "aceite"]
    else:
        sistema = mejor_patron["sistema"]
        posibles_causas = mejor_patron["posibles_causas"]
        urgencia = mejor_patron["urgencia"]
        seguridad = mejor_patron["seguridad_aviso"]
        pruebas = mejor_patron["pruebas_taller"]
        refacciones_buscar = mejor_patron["refacciones_clave"]

    # Consultar refacciones disponibles en la base de datos de inventario
    refacciones_encontradas = []
    try:
        for ref in refacciones_buscar:
            items = db.consultar_inventario(ref)
            for it in items[:2]:  # Máximo 2 por categoría
                refacciones_encontradas.append({
                    "codigo": it["codigo"],
                    "nombre": it["nombre"],
                    "stock": it["stock"],
                    "precio": it["precio_unitario"],
                    "disponible": it["stock"] > 0,
                })
    except Exception:
        pass

    return {
        "status": "ok",
        "sintoma_reportado": sintoma,
        "vehiculo": vehiculo or "No especificado",
        "sistema_afectado": sistema,
        "nivel_urgencia": urgencia,
        "advertencia_seguridad": seguridad,
        "posibles_causas": posibles_causas,
        "pruebas_recomendadas_taller": pruebas,
        "refacciones_sugeridas_almacen": refacciones_encontradas,
    }
