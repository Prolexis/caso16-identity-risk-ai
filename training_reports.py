"""Generación de Reportes Ejecutivos y Académicos en PDF, Word (.docx) y Excel (.xlsx).

Exporta los resultados detallados del Motor de Entrenamiento de Inteligencia Artificial (CASO16)
con diseño corporativo unificado, trazabilidad SHA-256 y rigor metodológico.
"""
from __future__ import annotations

import base64
import io
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

NAVY_HEX = "0F2942"
TEAL_HEX = "0284C7"
EMERALD_HEX = "0F766E"
ICE_HEX = "EEF5FA"
ZEBRA_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"


def _docx_cell(cell, fill_hex: str | None = None, top=60, bottom=60, left=100, right=100):
    tcPr = cell._tc.get_or_add_tcPr()
    if fill_hex:
        tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def _docx_borders(table):
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
            f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{NAVY_HEX}"/>'
            f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
    )


def _docx_shaded_box(p, fill_hex: str, border_left_hex: str | None = None):
    pPr = p._p.get_or_add_pPr()
    pPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))
    if border_left_hex:
        pPr.append(
            parse_xml(
                f'<w:pBdr {nsdecls("w")}>'
                f'  <w:left w:val="single" w:sz="24" w:space="8" w:color="{border_left_hex}"/>'
                f'  <w:top w:val="single" w:sz="4" w:space="4" w:color="{BORDER_HEX}"/>'
                f'  <w:bottom w:val="single" w:sz="4" w:space="4" w:color="{BORDER_HEX}"/>'
                f'  <w:right w:val="single" w:sz="4" w:space="8" w:color="{BORDER_HEX}"/>'
                f'</w:pBdr>'
            )
        )


def _docx_styled_table(doc: Document, headers: list[str], rows: list[list[str]], hdr_hex: str = NAVY_HEX):
    tbl = doc.add_table(rows=1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _docx_borders(tbl)
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for cell, h in zip(tbl.rows[0].cells, headers):
        _docx_cell(cell, fill_hex=hdr_hex)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.name = "Calibri"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r_idx, row in enumerate(rows):
        tr = tbl.add_row()
        tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        fill = ZEBRA_HEX if r_idx % 2 == 1 else None
        for c_idx, (cell, val) in enumerate(zip(tr.cells, row)):
            _docx_cell(cell, fill_hex=fill)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            r = cell.paragraphs[0].add_run(str(val))
            r.font.name = "Calibri"
            r.font.size = Pt(9)
            if c_idx == 0:
                r.bold = True
    return tbl


def export_experiment_excel(experiment_data: dict[str, Any], actor: str = "auditor@demo.local") -> bytes:
    """Genera un archivo Excel (.xlsx) estilizado con hojas de Resumen, Comparativa, M1, M2, M3 y Metodología."""
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    output = io.BytesIO()
    header_fill = PatternFill("solid", fgColor=NAVY_HEX)
    zebra_fill = PatternFill("solid", fgColor=ZEBRA_HEX)
    win_fill = PatternFill("solid", fgColor="DCFCE7")
    header_font = Font(name="Calibri", size=10.5, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10, color="1E293B")
    thin = Side(style="thin", color=BORDER_HEX)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    sheets: dict[str, pd.DataFrame] = {}

    summary_rows = [
        {"Campo": "ID de Experimento", "Valor": experiment_data.get("experiment_id", "")},
        {"Campo": "Estado", "Valor": experiment_data.get("status", "")},
        {"Campo": "Inicio", "Valor": experiment_data.get("started_at", "")},
        {"Campo": "Finalización", "Valor": experiment_data.get("completed_at", "")},
        {"Campo": "Duración (segundos)", "Valor": experiment_data.get("elapsed_seconds", 0)},
        {"Campo": "Hash Dataset (SHA-256)", "Valor": experiment_data.get("dataset_hash", "")},
        {"Campo": "Total Registros", "Valor": experiment_data.get("total_records", 0)},
        {"Campo": "Actor / Auditor", "Valor": actor},
        {"Campo": "Partición Entrenamiento (70%)", "Valor": experiment_data.get("partition", {}).get("train_count", 0)},
        {"Campo": "Partición Validación (15%)", "Valor": experiment_data.get("partition", {}).get("val_count", 0)},
        {"Campo": "Partición Prueba Ciega (15%)", "Valor": experiment_data.get("partition", {}).get("test_count", 0)},
    ]
    sheets["Resumen"] = pd.DataFrame(summary_rows)

    comp_table = experiment_data.get("comparison_table", [])
    if comp_table:
        sheets["Comparativa_M1_vs_M2"] = pd.DataFrame(comp_table)

    for key, sheet_name in (("M1_RandomForest", "M1_RandomForest"), ("M2_XGBoost", "M2_XGBoost")):
        mdl = experiment_data.get("models", {}).get(key, {})
        if mdl:
            rows_m = []
            for split_name in ["validation_metrics", "test_metrics"]:
                met = mdl.get(split_name, {})
                for k in ["accuracy", "precision_macro", "recall_macro", "f1_macro", "f1_weighted", "roc_auc", "pr_auc", "mcc"]:
                    rows_m.append({"Partición": split_name.replace("_metrics", "").upper(), "Métrica": k, "Valor": met.get(k)})
            sheets[sheet_name] = pd.DataFrame(rows_m)

    m3 = experiment_data.get("models", {}).get("M3_IsolationForest", {})
    if m3 and m3.get("top_anomalies"):
        sheets["M3_Top_Anomalias"] = pd.DataFrame(m3["top_anomalies"])

    phases = experiment_data.get("methodology_diagram", {}).get("phases", [])
    if phases:
        sheets["Metodologia"] = pd.DataFrame(phases)

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        for s_name, df_sheet in sheets.items():
            df_sheet.to_excel(writer, sheet_name=s_name, index=False)
            ws = writer.sheets[s_name]
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            ws.row_dimensions[1].height = 24
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                cell.border = border
            for r_idx in range(2, ws.max_row + 1):
                ws.row_dimensions[r_idx].height = 19
                for c_idx in range(1, ws.max_column + 1):
                    c = ws.cell(row=r_idx, column=c_idx)
                    c.font = body_font
                    c.border = border
                    c.alignment = Alignment(vertical="center", wrap_text=True)
                    if s_name == "Comparativa_M1_vs_M2" and c_idx == ws.max_column:
                        c.fill = win_fill
                        c.font = Font(name="Calibri", size=10, bold=True, color="065F46")
                    elif r_idx % 2 == 1:
                        c.fill = zebra_fill
            for col_idx in range(1, ws.max_column + 1):
                col_letter = get_column_letter(col_idx)
                max_len = max((len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)), default=12)
                ws.column_dimensions[col_letter].width = min(max(max_len + 4, 14), 52)

    return output.getvalue()


def export_experiment_word(experiment_data: dict[str, Any], actor: str = "auditor@demo.local") -> bytes:
    """Genera un informe técnico ejecutivo en formato Word (.docx) con tablas y gráficos estilizados."""
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(1.8)
        sec.bottom_margin = Cm(2.0)
        sec.left_margin = Cm(1.8)
        sec.right_margin = Cm(1.8)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr = fp.add_run(f"CASO16 — AI Training Center | Exp: {experiment_data.get('experiment_id', '')} | Auditor: {actor}")
        fr.font.name = "Calibri"
        fr.font.size = Pt(8)
        fr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10)
    doc.styles["Normal"].font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    # Executive Banner
    banner = doc.add_paragraph()
    banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
    banner.paragraph_format.space_after = Pt(10)
    _docx_shaded_box(banner, NAVY_HEX)
    rt = banner.add_run("CASO16 — REPORTE TÉCNICO DE MODELOS DE IA\n")
    rt.bold = True
    rt.font.size = Pt(16.5)
    rt.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    rs = banner.add_run(f"Gobierno de Identidades AD · M1 (Random Forest), M2 (XGBoost) & M3 (Isolation Forest)\nGenerado por: {actor} | Fecha: {str(experiment_data.get('completed_at', ''))[:19]}")
    rs.font.size = Pt(9.5)
    rs.font.color.rgb = RGBColor(0xBA, 0xE6, 0xFD)

    def add_h1(text: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(13)
        r.font.color.rgb = RGBColor(0x0F, 0x29, 0x42)

    # 1. Ficha Técnica
    add_h1("1. Ficha Técnica y Trazabilidad Criptográfica")
    part = experiment_data.get("partition", {})
    _docx_styled_table(
        doc,
        ["Parámetro Experimental", "Valor Verificado"],
        [
            ["ID del Experimento", str(experiment_data.get("experiment_id", ""))],
            ["Hash Criptográfico Dataset (SHA-256)", str(experiment_data.get("dataset_hash", ""))],
            ["Tiempo de Ejecución Total", f"{experiment_data.get('elapsed_seconds', 0)} segundos"],
            ["Total de Cuentas Evaluadas", f"{experiment_data.get('total_records', 0)} identidades AD"],
            ["Partición Estratificada (70/15/15)", f"Train: {part.get('train_count', 0)} | Val: {part.get('val_count', 0)} | Test Ciego: {part.get('test_count', 0)}"],
        ],
        hdr_hex=NAVY_HEX,
    )

    # 2. Metodología
    add_h1("2. Metodología Experimental de 6 Fases")
    phases = experiment_data.get("methodology_diagram", {}).get("phases", [])
    if phases:
        _docx_styled_table(
            doc,
            ["Fase", "Nombre", "Alcance y Control Antifuga"],
            [[str(ph.get("step", "")), str(ph.get("name", "")), str(ph.get("detail", ""))] for ph in phases],
            hdr_hex=TEAL_HEX,
        )

    # 3. Modelos Supervisados
    add_h1("3. Evaluación de Modelos Supervisados en Prueba Ciega (M1 vs M2)")
    p_sup = doc.add_paragraph(
        "M1 (Random Forest) y M2 (XGBoost) fueron optimizados con Optuna TPE exclusivamente sobre Entrenamiento y Validación, "
        "manteniendo el 15 % de Prueba completamente ciego para evitar fuga de información."
    )
    p_sup.paragraph_format.space_after = Pt(6)
    comp_table = experiment_data.get("comparison_table", [])
    if comp_table:
        _docx_styled_table(
            doc,
            ["Métrica (Test Ciego)", "M1 (Random Forest)", "M2 (XGBoost)", "Modelo Superior"],
            [[str(r.get("metric", "")), str(r.get("m1_random_forest", "-")), str(r.get("m2_xgboost", "-")), str(r.get("best_model", "-"))] for r in comp_table],
            hdr_hex=EMERALD_HEX,
        )

    # 4. Anomalías M3
    add_h1("4. Detección de Anomalías No Supervisada (M3: Isolation Forest)")
    m3 = experiment_data.get("models", {}).get("M3_IsolationForest", {})
    if m3:
        p_m3 = doc.add_paragraph()
        _docx_shaded_box(p_m3, ICE_HEX, border_left_hex=TEAL_HEX)
        p_m3.add_run("Total Evaluado: ").bold = True
        p_m3.add_run(f"{m3.get('total_evaluated', 0)} cuentas  |  ")
        p_m3.add_run("Score Medio Anomalía: ").bold = True
        p_m3.add_run(f"{m3.get('anomaly_score_mean', 0)} (± {m3.get('anomaly_score_std', 0)})\n")
        p_m3.add_run("Nota Metodológica: ").bold = True
        p_m3.add_run(str(m3.get("methodological_note", "")))

        top_anom = m3.get("top_anomalies", [])[:8]
        if top_anom:
            p_t = doc.add_paragraph()
            p_t.paragraph_format.space_before = Pt(8)
            p_t.add_run("Top Cuentas con Mayor Desviación Anómala:").bold = True
            _docx_styled_table(
                doc,
                ["Rank", "Cuenta AD", "Dominio", "Score Anomalía", "Admin"],
                [[str(a.get("rank", "")), str(a.get("username", "")), str(a.get("source", "")), str(a.get("anomaly_score", "")), "Sí" if a.get("is_admin") else "No"] for a in top_anom],
                hdr_hex=NAVY_HEX,
            )

    # 5. Evidencias Gráficas
    charts = experiment_data.get("charts", {})
    if charts:
        add_h1("5. Evidencias Gráficas del Entrenamiento")
        for chart_name, b64_str in charts.items():
            if b64_str:
                try:
                    img_io = io.BytesIO(base64.b64decode(b64_str))
                    p_img = doc.add_paragraph()
                    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p_img.paragraph_format.space_before = Pt(6)
                    p_img.add_run().add_picture(img_io, width=Inches(5.8))
                    p_c = doc.add_paragraph(f"Figura: {chart_name.replace('_', ' ').title()}")
                    p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for r in p_c.runs:
                        r.italic = True
                        r.font.size = Pt(9)
                        r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                except Exception:
                    pass

    # 6. Conclusiones
    add_h1("6. Conclusiones y Gobernanza Human-in-the-Loop")
    p_conc = doc.add_paragraph(
        "1. Las reglas deterministas R01–R06 constituyen la autoridad normativa verificable en CASO16; M1 y M2 actúan como segunda opinión de priorización.\n"
        "2. M3 (Isolation Forest) descubre perfiles estructuralmente atípicos sin requerir etiquetas previas.\n"
        "3. Toda acción correctiva en Active Directory requiere aprobación humana explícita (modo solo lectura conforme a ISO/IEC 27001:2022 A.8.2)."
    )
    _docx_shaded_box(p_conc, ZEBRA_HEX, border_left_hex=NAVY_HEX)

    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def export_experiment_pdf(experiment_data: dict[str, Any], actor: str = "auditor@demo.local") -> bytes:
    """Genera un reporte PDF ejecutivo con ReportLab, banner corporativo, KPI cards, tablas y gráficos."""
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=42)

    navy = colors.HexColor(f"#{NAVY_HEX}")
    teal = colors.HexColor(f"#{TEAL_HEX}")
    emerald = colors.HexColor(f"#{EMERALD_HEX}")
    ice = colors.HexColor(f"#{ICE_HEX}")
    zebra = colors.HexColor(f"#{ZEBRA_HEX}")
    border = colors.HexColor(f"#{BORDER_HEX}")

    styles = getSampleStyleSheet()
    title_st = ParagraphStyle("AITitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=15.5, leading=20, textColor=colors.white, alignment=1, spaceAfter=2)
    sub_st = ParagraphStyle("AISub", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=12.5, textColor=colors.HexColor("#BAE6FD"), alignment=1)
    h1_st = ParagraphStyle("AIH1", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=navy, spaceBefore=12, spaceAfter=6)
    body_st = ParagraphStyle("AIBody", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#1E293B"))
    cell_st = ParagraphStyle("AICell", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=colors.HexColor("#1E293B"))
    hdr_st = ParagraphStyle("AIHdr", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white)

    story = []

    # Banner
    banner = Table(
        [[Paragraph("CASO16 — REPORTE DE ENTRENAMIENTO Y EVALUACIÓN DE IA", title_st)],
         [Paragraph(f"Auditor: {escape(str(actor))} · ID: {escape(str(experiment_data.get('experiment_id', '')))} · Fecha: {escape(str(experiment_data.get('completed_at', ''))[:19])}", sub_st)]],
        colWidths=[540],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("TOPPADDING", (0, 0), (-1, 0), 12),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.extend([banner, Spacer(1, 10)])

    # KPI Cards
    m1_test = experiment_data.get("models", {}).get("M1_RandomForest", {}).get("test_metrics", {})
    m2_test = experiment_data.get("models", {}).get("M2_XGBoost", {}).get("test_metrics", {})
    kpi_data = [[
        Paragraph(f"<b>{experiment_data.get('total_records', 0)}</b><br/><font size='7.5' color='#475569'>Cuentas Evaluadas</font>", ParagraphStyle("K1", parent=body_st, alignment=1, fontSize=13, textColor=navy)),
        Paragraph(f"<b>{m1_test.get('f1_macro', '-')}</b><br/><font size='7.5' color='#475569'>M1 F1-Macro (Test)</font>", ParagraphStyle("K2", parent=body_st, alignment=1, fontSize=13, textColor=emerald)),
        Paragraph(f"<b>{m2_test.get('f1_macro', '-')}</b><br/><font size='7.5' color='#475569'>M2 F1-Macro (Test)</font>", ParagraphStyle("K3", parent=body_st, alignment=1, fontSize=13, textColor=teal)),
        Paragraph(f"<b>{experiment_data.get('elapsed_seconds', 0)} s</b><br/><font size='7.5' color='#475569'>Tiempo Pipeline</font>", ParagraphStyle("K4", parent=body_st, alignment=1, fontSize=13, textColor=colors.HexColor("#EA580C"))),
    ]]
    t_kpi = Table(kpi_data, colWidths=[135, 135, 135, 135])
    t_kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ice),
        ("BOX", (0, 0), (-1, -1), 0.6, border),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.extend([t_kpi, Spacer(1, 10)])

    # 1. Trazabilidad
    story.append(Paragraph("1. Ficha Técnica y Trazabilidad Criptográfica", h1_st))
    part = experiment_data.get("partition", {})
    meta_rows = [
        [Paragraph("Parámetro", hdr_st), Paragraph("Valor", hdr_st)],
        [Paragraph("Hash SHA-256 Dataset", cell_st), Paragraph(escape(str(experiment_data.get("dataset_hash", ""))), cell_st)],
        [Paragraph("Duración de Ejecución", cell_st), Paragraph(f"{experiment_data.get('elapsed_seconds', 0)} segundos", cell_st)],
        [Paragraph("Partición Estratificada", cell_st), Paragraph(f"Train (70%): {part.get('train_count', 0)} · Val (15%): {part.get('val_count', 0)} · Test Ciego (15%): {part.get('test_count', 0)}", cell_st)],
    ]
    t_meta = Table(meta_rows, colWidths=[150, 390], repeatRows=1)
    t_meta.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, border),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([t_meta, Spacer(1, 10)])

    # 2. Comparativa M1 vs M2
    story.append(Paragraph("2. Comparativa Supervisada en Conjunto de Prueba Ciego (15%)", h1_st))
    comp_table = experiment_data.get("comparison_table", [])
    if comp_table:
        comp_rows = [[Paragraph(h, hdr_st) for h in ("Métrica", "M1 (Random Forest)", "M2 (XGBoost)", "Modelo Superior")]]
        for row in comp_table:
            comp_rows.append([
                Paragraph(escape(str(row.get("metric", ""))), cell_st),
                Paragraph(escape(str(row.get("m1_random_forest", "-"))), cell_st),
                Paragraph(escape(str(row.get("m2_xgboost", "-"))), cell_st),
                Paragraph(f"<b>{escape(str(row.get('best_model', '-')))}</b>", cell_st),
            ])
        t_comp = Table(comp_rows, colWidths=[140, 130, 130, 140], repeatRows=1)
        t_comp.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), emerald),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, border),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        story.extend([t_comp, Spacer(1, 10)])

    # 3. Anomalías M3
    m3 = experiment_data.get("models", {}).get("M3_IsolationForest", {})
    if m3:
        story.append(Paragraph("3. Detección No Supervisada de Anomalías (M3: Isolation Forest)", h1_st))
        story.append(Paragraph(escape(f"Evaluadas: {m3.get('total_evaluated', 0)} cuentas | Score medio: {m3.get('anomaly_score_mean', 0)} (± {m3.get('anomaly_score_std', 0)})"), body_st))
        story.append(Spacer(1, 4))
        top_anom = m3.get("top_anomalies", [])[:8]
        if top_anom:
            a_rows = [[Paragraph(h, hdr_st) for h in ("Rank", "Cuenta AD", "Dominio", "Score Anomalía", "Admin")]]
            for a in top_anom:
                a_rows.append([
                    Paragraph(escape(str(a.get("rank", ""))), cell_st),
                    Paragraph(escape(str(a.get("username", ""))), cell_st),
                    Paragraph(escape(str(a.get("source", ""))), cell_st),
                    Paragraph(escape(str(a.get("anomaly_score", ""))), cell_st),
                    Paragraph("Sí" if a.get("is_admin") else "No", cell_st),
                ])
            t_anom = Table(a_rows, colWidths=[40, 165, 165, 105, 65], repeatRows=1)
            t_anom.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), teal),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, border),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]))
            story.extend([t_anom, Spacer(1, 10)])

    # 4. Gráficos incrustados
    charts = experiment_data.get("charts", {})
    if charts:
        story.append(Paragraph("4. Evidencias Gráficas del Proceso de Entrenamiento", h1_st))
        for chart_name, b64_str in charts.items():
            if b64_str:
                try:
                    img_io = io.BytesIO(base64.b64decode(b64_str))
                    story.append(RLImage(img_io, width=430, height=265))
                    story.append(Paragraph(f"<i>Figura: {escape(chart_name.replace('_', ' ').title())}</i>", ParagraphStyle("C", parent=body_st, alignment=1, textColor=colors.HexColor("#475569"))))
                    story.append(Spacer(1, 8))
                except Exception:
                    pass

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(border)
        canvas.setLineWidth(0.5)
        canvas.line(36, 30, letter[0] - 36, 30)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(36, 18, f"CASO16 — AI Training Center | Exp: {experiment_data.get('experiment_id', '')}")
        canvas.drawRightString(letter[0] - 36, 18, f"Página {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
