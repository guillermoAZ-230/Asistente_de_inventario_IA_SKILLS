import io
import os
from typing import Any, Dict, Optional
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

import database as db

TICKETS_DIR = os.path.join(os.path.dirname(__file__), "tickets")
os.makedirs(TICKETS_DIR, exist_ok=True)


def _crear_estilos():
    base_styles = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "TicketTitle",
            parent=base_styles["Heading1"],
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#0f172a"),
            fontName="Helvetica-Bold",
        ),
        "subtitle": ParagraphStyle(
            "TicketSubtitle",
            parent=base_styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#64748b"),
            fontName="Helvetica-Bold",
        ),
        "badge": ParagraphStyle(
            "BadgeStyle",
            parent=base_styles["Normal"],
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#ffffff"),
            fontName="Helvetica-Bold",
            alignment=1,  # Centrado
        ),
        "section_heading": ParagraphStyle(
            "SectionHeading",
            parent=base_styles["Heading2"],
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0284c7"),
            fontName="Helvetica-Bold",
            spaceAfter=4,
        ),
        "cell_label": ParagraphStyle(
            "CellLabel",
            parent=base_styles["Normal"],
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#64748b"),
            fontName="Helvetica-Bold",
        ),
        "cell_value": ParagraphStyle(
            "CellValue",
            parent=base_styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1e293b"),
            fontName="Helvetica",
        ),
        "cell_value_bold": ParagraphStyle(
            "CellValueBold",
            parent=base_styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#0f172a"),
            fontName="Helvetica-Bold",
        ),
        "table_header": ParagraphStyle(
            "TableHeader",
            parent=base_styles["Normal"],
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#ffffff"),
            fontName="Helvetica-Bold",
        ),
        "table_body": ParagraphStyle(
            "TableBody",
            parent=base_styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#1e293b"),
            fontName="Helvetica",
        ),
        "table_body_right": ParagraphStyle(
            "TableBodyRight",
            parent=base_styles["Normal"],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#1e293b"),
            fontName="Helvetica",
            alignment=2,  # Derecha
        ),
        "footer_text": ParagraphStyle(
            "FooterText",
            parent=base_styles["Normal"],
            fontSize=7.5,
            leading=10,
            textColor=colors.HexColor("#94a3b8"),
            alignment=1,
        ),
    }
    return styles


def generar_ticket_pdf_bytes(orden_id: int) -> bytes:
    """Genera el contenido binario del PDF del ticket para la orden indicada."""
    detalle = db.obtener_detalle_completo_orden(orden_id)
    if not detalle:
        raise ValueError(f"No se encontró la orden de servicio #{orden_id}")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36,
    )

    styles = _crear_estilos()
    story = []

    # 1. ENCABEZADO PRINCIPAL
    folio_str = f"ORDEN #{detalle['id']:04d}"
    estado_str = str(detalle.get("estado", "recibido")).upper()
    fecha_ingreso = str(detalle.get("fecha_ingreso", ""))[:16]

    header_data = [
        [
            Paragraph("<b>TALLER MECÁNICO AUTOMOTRIZ</b>", styles["title"]),
            Table(
                [[Paragraph(f"<b>{folio_str}</b>", styles["badge"])]],
                colWidths=[130],
                style=[
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ],
            ),
        ],
        [
            Paragraph("SERVICIO Y DIAGNÓSTICO PROFESIONAL · KAZUICHI SODA", styles["subtitle"]),
            Paragraph(f"<font color='#0284c7'><b>ESTADO:</b></font> {estado_str}", styles["cell_value_bold"]),
        ],
    ]
    header_table = Table(header_data, colWidths=[410, 130])
    header_table.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
        ])
    )
    story.append(header_table)
    story.append(Spacer(1, 8))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=10))

    # 2. INFORMACIÓN DEL CLIENTE Y VEHÍCULO (2 Columnas)
    vehiculo_desc = f"{detalle.get('marca', '')} {detalle.get('modelo', '')} ({detalle.get('anio') or 'S/A'})"
    color_desc = detalle.get("color") or "No especificado"
    placas_desc = detalle.get("placas") or "S/P"
    km_desc = f"{detalle.get('kilometraje'):,} km" if detalle.get("kilometraje") else "No registrado"

    datos_cliente_vehiculo = [
        [
            Paragraph("<b>DATOS DEL CLIENTE</b>", styles["section_heading"]),
            Paragraph("<b>DATOS DEL VEHÍCULO</b>", styles["section_heading"]),
        ],
        [
            Paragraph(f"<b>Nombre:</b> {detalle.get('cliente_nombre') or 'N/A'}", styles["cell_value"]),
            Paragraph(f"<b>Vehículo:</b> {vehiculo_desc}", styles["cell_value"]),
        ],
        [
            Paragraph(f"<b>Teléfono:</b> {detalle.get('cliente_telefono') or 'No registrado'}", styles["cell_value"]),
            Paragraph(f"<b>Placas:</b> <b>{placas_desc}</b>", styles["cell_value"]),
        ],
        [
            Paragraph(f"<b>Correo:</b> {detalle.get('cliente_correo') or 'No registrado'}", styles["cell_value"]),
            Paragraph(f"<b>Color:</b> {color_desc}  |  <b>Km:</b> {km_desc}", styles["cell_value"]),
        ],
        [
            Paragraph(f"<b>Fecha Ingreso:</b> {fecha_ingreso}", styles["cell_value"]),
            Paragraph(f"<b>Técnico Resp:</b> Kazuichi Soda", styles["cell_value"]),
        ],
    ]
    info_table = Table(datos_cliente_vehiculo, colWidths=[270, 270])
    info_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#e2e8f0")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#f1f5f9")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(info_table)
    story.append(Spacer(1, 10))

    # 3. FALLA REPORTADA Y DIAGNÓSTICO
    story.append(Paragraph("<b>DESCRIPCIÓN DEL SERVICIO Y DIAGNÓSTICO</b>", styles["section_heading"]))
    falla_txt = detalle.get("descripcion_falla") or "Sin descripción registrada."
    diag_txt = detalle.get("diagnostico_preliminar") or "Inspección visual y escaneo de rutina en rampa."

    falla_data = [
        [Paragraph("<b>Falla o Motivo de Ingreso:</b>", styles["cell_label"])],
        [Paragraph(falla_txt, styles["cell_value"])],
        [Paragraph("<b>Diagnóstico Técnico Preliminar:</b>", styles["cell_label"])],
        [Paragraph(diag_txt, styles["cell_value"])],
    ]
    falla_table = Table(falla_data, colWidths=[540])
    falla_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(falla_table)
    story.append(Spacer(1, 12))

    # 4. DESGLOSE DE COSTOS Y REFACCIONES
    story.append(Paragraph("<b>DESGLOSE DE SERVICIO Y REFACCIONES UTILIZADAS</b>", styles["section_heading"]))

    c_inicial = float(detalle.get("costo_inicial") if detalle.get("costo_inicial") is not None else (detalle.get("costo_estimado") or 0.0))
    refacciones = detalle.get("refacciones", [])

    tabla_costos_data = [
        [
            Paragraph("<b>CONCEPTO / DESCRIPCIÓN</b>", styles["table_header"]),
            Paragraph("<b>CÓDIGO</b>", styles["table_header"]),
            Paragraph("<b>CANT.</b>", styles["table_header"]),
            Paragraph("<b>P. UNITARIO</b>", styles["table_header"]),
            Paragraph("<b>SUBTOTAL</b>", styles["table_header"]),
        ],
        [
            Paragraph("<b>Mano de Obra y Diagnóstico Inicial</b>", styles["table_body"]),
            Paragraph("MDO-01", styles["table_body"]),
            Paragraph("1", styles["table_body"]),
            Paragraph(f"${c_inicial:,.2f}", styles["table_body_right"]),
            Paragraph(f"<b>${c_inicial:,.2f}</b>", styles["table_body_right"]),
        ],
    ]

    for r in refacciones:
        tabla_costos_data.append([
            Paragraph(f"{r['nombre']} <font color='#64748b'>({r['categoria']})</font>", styles["table_body"]),
            Paragraph(r["codigo"], styles["table_body"]),
            Paragraph(str(r["cantidad"]), styles["table_body"]),
            Paragraph(f"${float(r['precio_unitario']):,.2f}", styles["table_body_right"]),
            Paragraph(f"<b>${float(r['subtotal']):,.2f}</b>", styles["table_body_right"]),
        ])

    costos_table = Table(tabla_costos_data, colWidths=[240, 75, 45, 90, 90])
    costos_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("ALIGN", (2, 0), (2, -1), "CENTER"),
            ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ])
    )
    story.append(costos_table)
    story.append(Spacer(1, 10))

    # 5. CAJA DE TOTALES
    tot_refacciones = sum(r["subtotal"] for r in refacciones)
    costo_total = round(c_inicial + tot_refacciones, 2)

    resumen_data = [
        [
            Paragraph("<b>NOTAS DE PAGO:</b><br/>• Precios expresados en Moneda Nacional (MXN).<br/>• Forma de pago: Efectivo, Transferencia o Tarjeta.", styles["cell_label"]),
            Table(
                [
                    [Paragraph("Mano de Obra:", styles["cell_value"]), Paragraph(f"${c_inicial:,.2f}", styles["table_body_right"])],
                    [Paragraph(f"Refacciones ({len(refacciones)} items):", styles["cell_value"]), Paragraph(f"${tot_refacciones:,.2f}", styles["table_body_right"])],
                    [
                        Paragraph("<b>TOTAL A PAGAR:</b>", ParagraphStyle("TotLbl", parent=styles["cell_value_bold"], fontSize=11, textColor=colors.HexColor("#0284c7"))),
                        Paragraph(f"<b>${costo_total:,.2f} MXN</b>", ParagraphStyle("TotVal", parent=styles["cell_value_bold"], fontSize=11, textColor=colors.HexColor("#0f172a"), alignment=2)),
                    ],
                ],
                colWidths=[130, 90],
                style=[
                    ("LINEABOVE", (0, 2), (-1, 2), 1.5, colors.HexColor("#0284c7")),
                    ("TOPPADDING", (0, 0), (-1, -1), 2),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ],
            ),
        ]
    ]
    resumen_table = Table(resumen_data, colWidths=[310, 230])
    resumen_table.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ])
    )
    story.append(resumen_table)
    story.append(Spacer(1, 25))

    # 6. FIRMAS Y TÉRMINOS
    firmas_data = [
        [
            Paragraph("___________________________________<br/><b>Firma del Cliente</b><br/>Aceptación de conformidad", styles["footer_text"]),
            Paragraph("___________________________________<br/><b>Kazuichi Soda</b><br/>Mecánico Responsable", styles["footer_text"]),
        ]
    ]
    firmas_table = Table(firmas_data, colWidths=[270, 270])
    firmas_table.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(firmas_table)
    story.append(Spacer(1, 15))

    # 7. PIE DE PÁGINA / GARANTÍA
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1"), spaceAfter=6))
    story.append(
        Paragraph(
            "<b>Póliza de Garantía:</b> 30 días o 1,000 km de garantía en mano de obra. Las partes eléctricas no tienen cambio.<br/>"
            "Comprobante oficial expedido por <b>Taller Mecánico Automotriz Soda</b>.",
            styles["footer_text"],
        )
    )

    doc.build(story)
    return buffer.getvalue()


def generar_ticket_pdf(orden_id: int, ruta_destino: Optional[str] = None) -> Dict[str, Any]:
    """Genera y guarda el archivo PDF del ticket en disco."""
    if not ruta_destino:
        ruta_destino = os.path.join(TICKETS_DIR, f"ticket_orden_{orden_id}.pdf")

    pdf_bytes = generar_ticket_pdf_bytes(orden_id)
    with open(ruta_destino, "wb") as f:
        f.write(pdf_bytes)

    detalle = db.obtener_detalle_completo_orden(orden_id)
    return {
        "status": "ok",
        "mensaje": f"Ticket PDF generado exitosamente para la Orden #{orden_id}.",
        "orden_id": orden_id,
        "ruta_pdf": os.path.abspath(ruta_destino),
        "archivo": os.path.basename(ruta_destino),
        "total": detalle.get("costo_total", 0.0) if detalle else 0.0,
    }
