"""Pure, reproducible audit exports with executive SOC styling; no database access or invented ML results."""
from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import pandas as pd

MODEL_VERSION = "deterministic-R01-R06"

# Corporate SOC Palette (OrphanHunter / CASO16)
NAVY_HEX = "0F2942"
TEAL_HEX = "0284C7"
ICE_HEX = "EEF5FA"
ZEBRA_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
SLATE_HEX = "475569"


def dataset_hash(accounts: pd.DataFrame) -> str:
    """Hash canonical records, independent of input row/column order."""
    records = accounts.reindex(sorted(accounts.columns), axis=1).to_json(orient="records", date_format="iso", default_handler=str)
    canonical = sorted(json.loads(records), key=lambda row: json.dumps(row, sort_keys=True))
    return hashlib.sha256(json.dumps(canonical, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def traceability(accounts, actor, generated_at=None):
    return {
        "dataset_sha256": dataset_hash(accounts),
        "model_version": MODEL_VERSION,
        "actor": actor,
        "generated_at": generated_at or datetime.now(timezone.utc).isoformat(),
        "methodology": "R01–R06; score determinista primario. ML no evaluado en este reporte.",
    }


def summary_table(accounts, findings):
    scores = pd.to_numeric(accounts.get("risk_score", pd.Series(dtype=float)), errors="coerce")
    high = int(scores.ge(60).sum())
    return pd.DataFrame([
        {"Métrica": "Cuentas", "Valor": len(accounts), "Interpretación": "Identidades presentes en la instantánea exportada."},
        {"Métrica": "Score >= 60", "Valor": high, "Interpretación": f"{high / len(accounts):.1%} requieren priorización." if len(accounts) else "Sin cuentas para evaluar."},
        {"Métrica": "Hallazgos", "Valor": len(findings), "Interpretación": "Una cuenta puede presentar varias reglas; no equivale a cuentas únicas."},
        {"Métrica": "Riesgo acumulado", "Valor": float(scores.sum()), "Interpretación": "Suma de scores; no es una probabilidad de ataque."},
    ])


def descriptive_tables(accounts, findings):
    if accounts.empty:
        return pd.DataFrame(), pd.DataFrame()
    domain = accounts.groupby("source", dropna=False).risk_score.agg(n="count", media="mean", mediana="median", desviacion="std", minimo="min", maximo="max").reset_index()
    domain["porcentaje"] = domain.n / len(accounts) * 100
    domain["Interpretación"] = domain.apply(lambda r: f"{r['source']}: {int(r['n'])} cuentas ({r['porcentaje']:.1f}%), score medio {r['media']:.1f}; dispersión descriptiva, no incertidumbre ML.", axis=1)
    if findings.empty:
        return domain, pd.DataFrame()
    rules = findings.groupby("rule_id").risk_score.agg(n="count", media="mean", mediana="median", desviacion="std", minimo="min", maximo="max").reset_index().sort_values("n", ascending=False)
    rules["porcentaje"] = rules.n / len(findings) * 100
    rules["acumulado_pct"] = rules.porcentaje.cumsum()
    rules["Interpretación"] = rules.apply(lambda r: f"{r['rule_id']}: {int(r['n'])} hallazgos, {r['porcentaje']:.1f}% del total; comprobar evidencia antes de remediar.", axis=1)
    return domain, rules


def figure_png(accounts, findings, kind="histogram") -> tuple[bytes, str]:
    """Render actual descriptive data at 600 DPI with modern executive styling."""
    from matplotlib.figure import Figure

    fig = Figure(figsize=(7, 4), layout="constrained", facecolor="white")
    ax = fig.subplots()
    ax.set_facecolor("#F8FAFC")
    ax.grid(axis="y", linestyle="--", alpha=0.45, color="#94A3B8", zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")
    ax.spines["bottom"].set_color("#CBD5E1")
    ax.tick_params(colors="#334155", labelsize=9)

    if kind == "histogram":
        scores = pd.to_numeric(accounts.get("risk_score", pd.Series(dtype=float)), errors="coerce").dropna()
        ax.hist(scores, bins=list(range(0, 101, 10)), color="#0284C7", edgecolor="white", linewidth=1.1, alpha=0.92, label="Cuentas", zorder=3)
        ax.axvline(60, color="#DC2626", linestyle="--", linewidth=1.6, label="Umbral prioritario >= 60", zorder=4)
        ax.set_title("Distribución de Score Determinista de Riesgo", fontsize=11.5, fontweight="bold", color="#0F2942", pad=10)
        ax.set_xlabel("Score Determinista (0–100)", fontsize=9.5, color="#334155")
        ax.set_ylabel("Número de Cuentas", fontsize=9.5, color="#334155")
        text = f"{int(scores.ge(60).sum())} de {len(scores)} cuentas tienen score >= 60. Este histograma es descriptivo y no mide precisión predictiva."
    elif kind == "pareto":
        counts = findings.get("rule_id", pd.Series(dtype=str)).value_counts()
        ax.bar(counts.index, counts.values, color="#0F2942", alpha=0.9, width=0.58, label="Hallazgos", zorder=3)
        for idx, val in enumerate(counts.values):
            ax.text(idx, val + max(counts.values) * 0.02, str(int(val)), ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#0F2942")
        ax.set_title("Diagrama de Pareto — Hallazgos por Regla (R01–R06)", fontsize=11.5, fontweight="bold", color="#0F2942", pad=10)
        ax.set_xlabel("Regla Determinista", fontsize=9.5, color="#334155")
        ax.set_ylabel("Cantidad de Hallazgos", fontsize=9.5, color="#334155")
        if len(counts):
            right = ax.twinx()
            right.spines["top"].set_visible(False)
            right.spines["right"].set_color("#CBD5E1")
            right.plot(counts.index, counts.cumsum() / counts.sum() * 100, color="#EA580C", marker="o", linewidth=2.0, markersize=5, label="Acumulado %", zorder=5)
            right.set_ylabel("Porcentaje Acumulado (%)", fontsize=9.5, color="#EA580C")
            right.set_ylim(0, 108)
            right.tick_params(axis="y", colors="#EA580C", labelsize=9)
            right.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.5)
        text = f"{counts.index[0]} concentra {counts.iloc[0]} de {counts.sum()} hallazgos; priorizar validación de su evidencia." if len(counts) else "No hay hallazgos para ordenar."
    else:
        raise ValueError("Unsupported descriptive figure")

    ax.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#CBD5E1", fontsize=8.5)
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=600)
    return buffer.getvalue(), text


def _style_docx_cell(cell, fill_hex: str | None = None, top=70, bottom=70, left=110, right=110):
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn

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


def _style_docx_table_borders(table):
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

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


def _shade_docx_paragraph(p, fill_hex: str, border_left_hex: str | None = None):
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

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


def build_report(format, accounts, findings, actor, evaluation=None, generated_at=None) -> bytes:
    """Build executive-styled bytes from a snapshot. Caller owns authorization and audit recording."""
    if format not in {"xlsx", "docx", "pdf"}:
        raise ValueError("Formato no soportado")
    trace = traceability(accounts, actor, generated_at)
    summary = summary_table(accounts, findings)
    acc = accounts.copy()
    acc["Interpretación"] = acc.get("risk_score", pd.Series(index=acc.index, dtype=float)).map(
        lambda s: f"Score determinista {s}; validar reglas y evidencia."
    )
    found = findings.copy()
    found["Interpretación"] = found.get("rationale", pd.Series("Revisar evidencia de la regla.", index=found.index))
    evaluation_table = (
        pd.DataFrame([{"Estado": "Sin evaluación ML incluida", "Interpretación": "No se presentan matrices, ROC/PR ni SHAP inexistentes."}])
        if evaluation is None
        else pd.DataFrame([{"Resultado registrado": json.dumps(evaluation, ensure_ascii=False, default=str), "Interpretación": "Evaluación proporcionada; consultar partición y métricas registradas."}])
    )

    # =========================================================================
    # 1. EXCEL (.xlsx) — Corporate Styled Workbook
    # =========================================================================
    if format == "xlsx":
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter

        out = io.BytesIO()
        header_fill = PatternFill("solid", fgColor=NAVY_HEX)
        zebra_fill = PatternFill("solid", fgColor=ZEBRA_HEX)
        crit_fill = PatternFill("solid", fgColor="FEE2E2")
        high_fill = PatternFill("solid", fgColor="FFEDD5")
        med_fill = PatternFill("solid", fgColor="FEF3C7")
        header_font = Font(name="Calibri", size=10.5, bold=True, color="FFFFFF")
        body_font = Font(name="Calibri", size=10, color="1E293B")
        thin_side = Side(style="thin", color=BORDER_HEX)
        cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            tables = {
                "Resumen": summary,
                "Cuentas": acc,
                "Hallazgos": found,
                "Evaluación": evaluation_table,
                "Explicabilidad": pd.DataFrame([{"Método": MODEL_VERSION, "Interpretación": "Reglas auditables; Grad-CAM no aplica a datos tabulares."}]),
                "Trazabilidad": pd.DataFrame(list(trace.items()), columns=["Campo", "Valor"]),
            }
            for name, frame in tables.items():
                safe = frame.copy()
                for col in safe:
                    safe[col] = safe[col].map(
                        lambda v: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else str(v) if isinstance(v, (dict, list)) else v
                    )
                    if isinstance(safe[col].dtype, pd.DatetimeTZDtype):
                        safe[col] = safe[col].astype(str)
                safe.to_excel(writer, sheet_name=name, index=False)
                ws = writer.sheets[name]
                ws.views.sheetView[0].showGridLines = True
                ws.freeze_panes = "A2"
                ws.auto_filter.ref = ws.dimensions
                ws.row_dimensions[1].height = 24

                for col_idx, cell in enumerate(ws[1], 1):
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                    cell.border = cell_border

                for r_idx in range(2, ws.max_row + 1):
                    ws.row_dimensions[r_idx].height = 19
                    for c_idx in range(1, ws.max_column + 1):
                        c = ws.cell(row=r_idx, column=c_idx)
                        c.font = body_font
                        c.border = cell_border
                        c.alignment = Alignment(vertical="center", wrap_text=True)
                        val_str = str(c.value or "")
                        if val_str in ("Crítico", "Crítica"):
                            c.fill = crit_fill
                            c.font = Font(name="Calibri", size=10, bold=True, color="991B1B")
                        elif val_str in ("Alto", "Alta"):
                            c.fill = high_fill
                            c.font = Font(name="Calibri", size=10, bold=True, color="9A3412")
                        elif val_str in ("Medio", "Media"):
                            c.fill = med_fill
                            c.font = Font(name="Calibri", size=10, bold=True, color="92400E")
                        elif r_idx % 2 == 1:
                            c.fill = zebra_fill

                for col_idx in range(1, ws.max_column + 1):
                    col_letter = get_column_letter(col_idx)
                    max_len = max(
                        (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, min(ws.max_row + 1, 80))),
                        default=12,
                    )
                    ws.column_dimensions[col_letter].width = min(max(max_len + 4, 13), 46)
        return out.getvalue()

    figures = [figure_png(accounts, findings, kind) for kind in ("histogram", "pareto")]

    # =========================================================================
    # 2. WORD (.docx) — Executive SOC Report
    # =========================================================================
    if format == "docx":
        from docx import Document
        from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml import OxmlElement
        from docx.shared import Cm, Inches, Pt, RGBColor

        doc = Document()
        for sec in doc.sections:
            sec.top_margin = Cm(1.8)
            sec.bottom_margin = Cm(2.0)
            sec.left_margin = Cm(1.8)
            sec.right_margin = Cm(1.8)
            fp = sec.footer.paragraphs[0]
            fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            fr = fp.add_run(f"CASO16 — OrphanHunter ITDR | Auditor: {actor} | SHA-256: {trace['dataset_sha256'][:16]}...")
            fr.font.name = "Calibri"
            fr.font.size = Pt(8)
            fr.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

        normal_style = doc.styles["Normal"]
        normal_style.font.name = "Calibri"
        normal_style.font.size = Pt(10)
        normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

        # Styled cover banner paragraph (not a table, so doc.tables[0] stays summary table)
        banner = doc.add_paragraph()
        banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
        banner.paragraph_format.space_before = Pt(0)
        banner.paragraph_format.space_after = Pt(10)
        _shade_docx_paragraph(banner, NAVY_HEX)
        r_title = banner.add_run("CASO16 · ORPHANHUNTER\n")
        r_title.font.name = "Calibri"
        r_title.font.size = Pt(18)
        r_title.font.bold = True
        r_title.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        r_sub = banner.add_run("Reporte Ejecutivo de Auditoría de Identidades y Riesgos Active Directory")
        r_sub.font.name = "Calibri"
        r_sub.font.size = Pt(10.5)
        r_sub.font.color.rgb = RGBColor(0xBA, 0xE6, 0xFD)

        def add_sec_heading(text: str):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(5)
            r = p.add_run(text)
            r.font.name = "Calibri"
            r.font.size = Pt(13)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x0F, 0x29, 0x42)

        add_sec_heading("1. Trazabilidad y Metodología")
        p_trace = doc.add_paragraph()
        p_trace.paragraph_format.space_after = Pt(8)
        _shade_docx_paragraph(p_trace, ICE_HEX, border_left_hex=TEAL_HEX)
        for idx_k, (key, value) in enumerate(trace.items()):
            rk = p_trace.add_run(f"{key}: ")
            rk.bold = True
            rk.font.size = Pt(9.2)
            rv = p_trace.add_run(f"{value}" + ("\n" if idx_k < len(trace) - 1 else ""))
            rv.font.size = Pt(9.2)

        add_sec_heading("2. Resumen Ejecutivo")
        table = doc.add_table(rows=1, cols=3)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        _style_docx_table_borders(table)
        hdr_tr = table.rows[0]._tr.get_or_add_trPr()
        hdr_tr.append(OxmlElement("w:tblHeader"))
        for cell, col in zip(table.rows[0].cells, summary.columns):
            _style_docx_cell(cell, fill_hex=NAVY_HEX)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(col))
            r.bold = True
            r.font.size = Pt(9.5)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for r_i, row in enumerate(summary.itertuples(index=False, name=None)):
            tr = table.add_row()
            tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            fill = ZEBRA_HEX if r_i % 2 == 1 else None
            for c_i, (cell, value) in enumerate(zip(tr.cells, row)):
                _style_docx_cell(cell, fill_hex=fill)
                p = cell.paragraphs[0]
                r = p.add_run(str(value))
                r.font.size = Pt(9.5)
                if c_i in (0, 1):
                    r.bold = True

        add_sec_heading("3. Resultados Descriptivos y Evidencia Gráfica")
        for image, text in figures:
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(2)
            p_img.add_run().add_picture(io.BytesIO(image), width=Inches(6.2))
            p_cap = doc.add_paragraph(text)
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_after = Pt(8)
            for r in p_cap.runs:
                r.italic = True
                r.font.size = Pt(9)
                r.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

        add_sec_heading("4. Evaluación y Limitaciones")
        p_eval = doc.add_paragraph(evaluation_table.to_string(index=False))
        p_eval.paragraph_format.space_after = Pt(8)
        _shade_docx_paragraph(p_eval, ZEBRA_HEX, border_left_hex=NAVY_HEX)

        add_sec_heading("5. Anexo · Hallazgos Detectados (Top 60 Prioritarios)")
        f_table = doc.add_table(rows=1, cols=4)
        f_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        _style_docx_table_borders(f_table)
        f_table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
        for cell, col in zip(f_table.rows[0].cells, ["ID", "Regla", "Cuenta AD", "Detalle / Evidencia"]):
            _style_docx_cell(cell, fill_hex=NAVY_HEX, top=55, bottom=55, left=80, right=80)
            r = cell.paragraphs[0].add_run(col)
            r.bold = True
            r.font.size = Pt(9)
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for idx_f, row in enumerate(found.head(60).to_dict("records")):
            tr = f_table.add_row()
            tr._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            fill = ZEBRA_HEX if idx_f % 2 == 1 else None
            vals = [f"#{row.get('id')}", str(row.get("rule_id", "")), str(row.get("username", "")), str(row.get("Interpretación", ""))]
            for c_i, (cell, v) in enumerate(zip(tr.cells, vals)):
                _style_docx_cell(cell, fill_hex=fill, top=45, bottom=45, left=80, right=80)
                r = cell.paragraphs[0].add_run(v)
                r.font.size = Pt(8.5)
                if c_i == 1:
                    r.bold = True
        out = io.BytesIO()
        doc.save(out)
        return out.getvalue()

    # =========================================================================
    # 3. PDF (ReportLab) — Executive SOC Report
    # =========================================================================
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    styles = getSampleStyleSheet()
    navy = colors.HexColor(f"#{NAVY_HEX}")
    teal = colors.HexColor(f"#{TEAL_HEX}")
    ice = colors.HexColor(f"#{ICE_HEX}")
    zebra = colors.HexColor(f"#{ZEBRA_HEX}")
    border = colors.HexColor(f"#{BORDER_HEX}")

    title_st = ParagraphStyle("ExecTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=colors.white, alignment=1, spaceAfter=2)
    sub_st = ParagraphStyle("ExecSub", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.HexColor("#BAE6FD"), alignment=1)
    h1_st = ParagraphStyle("ExecH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=navy, spaceBefore=12, spaceAfter=6)
    body_st = ParagraphStyle("ExecBody", parent=styles["Normal"], fontName="Helvetica", fontSize=8.5, leading=12, textColor=colors.HexColor("#1E293B"))
    cap_st = ParagraphStyle("ExecCap", parent=styles["Normal"], fontName="Helvetica-Oblique", fontSize=8, leading=11, textColor=colors.HexColor("#475569"), alignment=1, spaceAfter=10)
    cell_st = ParagraphStyle("ExecCell", parent=styles["Normal"], fontName="Helvetica", fontSize=8, leading=10.5, textColor=colors.HexColor("#1E293B"))
    cell_hdr_st = ParagraphStyle("ExecCellHdr", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white)

    out = io.BytesIO()
    elements = []

    # Corporate Banner
    banner_tbl = Table(
        [[Paragraph("CASO16 · ORPHANHUNTER — AUDITORÍA DE IDENTIDADES AD", title_st)],
         [Paragraph(f"Reporte Ejecutivo SOC · Actor: {escape(str(actor))} · Fecha UTC: {escape(str(trace['generated_at'])[:19])}", sub_st)]],
        colWidths=[515],
    )
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("TOPPADDING", (0, 0), (-1, 0), 12),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 12),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
    ]))
    elements.extend([banner_tbl, Spacer(1, 10)])

    # KPI Cards Strip
    scores_num = pd.to_numeric(accounts.get("risk_score", pd.Series(dtype=float)), errors="coerce")
    kpi_data = [[
        Paragraph(f"<b>{len(accounts)}</b><br/><font size='7.5' color='#475569'>Cuentas AD</font>", ParagraphStyle("K1", parent=body_st, alignment=1, fontSize=13, textColor=navy)),
        Paragraph(f"<b>{int(scores_num.ge(60).sum())}</b><br/><font size='7.5' color='#475569'>Riesgo &gt;= 60</font>", ParagraphStyle("K2", parent=body_st, alignment=1, fontSize=13, textColor=colors.HexColor("#DC2626"))),
        Paragraph(f"<b>{len(findings)}</b><br/><font size='7.5' color='#475569'>Hallazgos R01–R06</font>", ParagraphStyle("K3", parent=body_st, alignment=1, fontSize=13, textColor=teal)),
        Paragraph(f"<b>{int(scores_num.sum())}</b><br/><font size='7.5' color='#475569'>Riesgo Acumulado</font>", ParagraphStyle("K4", parent=body_st, alignment=1, fontSize=13, textColor=colors.HexColor("#EA580C"))),
    ]]
    kpi_tbl = Table(kpi_data, colWidths=[125, 125, 130, 135])
    kpi_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), ice),
        ("BOX", (0, 0), (-1, -1), 0.6, border),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.extend([kpi_tbl, Spacer(1, 10)])

    # Traceability block
    elements.append(Paragraph("1. Trazabilidad Criptográfica y Metodología", h1_st))
    trace_rows = [[Paragraph("<b>Campo</b>", cell_hdr_st), Paragraph("<b>Valor</b>", cell_hdr_st)]] + [
        [Paragraph(escape(str(k)), cell_st), Paragraph(escape(str(v)), cell_st)] for k, v in trace.items()
    ]
    t_trace = Table(trace_rows, colWidths=[120, 395], repeatRows=1)
    t_trace.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, border),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    elements.extend([t_trace, Spacer(1, 10)])

    # Summary Table
    elements.append(Paragraph("2. Resumen Ejecutivo de Indicadores", h1_st))
    sum_rows = [[Paragraph(escape(str(c)), cell_hdr_st) for c in summary.columns]] + [
        [Paragraph(escape(str(v)), cell_st) for v in row] for row in summary.values.tolist()
    ]
    t_sum = Table(sum_rows, colWidths=[115, 70, 330], repeatRows=1)
    t_sum.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), teal),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, border),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
    ]))
    elements.extend([t_sum, Spacer(1, 12)])

    # Figures
    elements.append(Paragraph("3. Análisis Visual Descriptivo", h1_st))
    for image, text in figures:
        elements.extend([Image(io.BytesIO(image), width=480, height=274), Paragraph(escape(text), cap_st)])

    # Evaluation
    elements.append(Paragraph("4. Evaluación y Limitaciones Metodológicas", h1_st))
    elements.append(Paragraph(escape(evaluation_table.to_string(index=False)), body_st))
    elements.append(Spacer(1, 8))

    # Findings table (Top 60)
    elements.append(Paragraph("5. Anexo · Hallazgos Detectados (Top 60 Prioritarios)", h1_st))
    f_rows = [[Paragraph(h, cell_hdr_st) for h in ("ID", "Regla", "Cuenta AD", "Detalle / Evidencia")]]
    for row in found.head(60).to_dict("records"):
        f_rows.append([
            Paragraph(escape(f"#{row.get('id')}"), cell_st),
            Paragraph(escape(str(row.get("rule_id", ""))), cell_st),
            Paragraph(escape(str(row.get("username", ""))), cell_st),
            Paragraph(escape(str(row.get("Interpretación", ""))), cell_st),
        ])
    t_f = Table(f_rows, colWidths=[42, 46, 130, 297], repeatRows=1)
    t_f.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, zebra]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, border),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    elements.append(t_f)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(border)
        canvas.setLineWidth(0.5)
        canvas.line(40, 32, A4[0] - 40, 32)
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(40, 20, f"CASO16 — OrphanHunter ITDR | {trace['generated_at'][:19]} UTC")
        canvas.drawRightString(A4[0] - 40, 20, f"Página {doc.page}")
        canvas.restoreState()

    SimpleDocTemplate(out, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=36, bottomMargin=42).build(
        elements, onFirstPage=footer, onLaterPages=footer
    )
    return out.getvalue()
