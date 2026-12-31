"""Exportação integral do Livro de Gestão Digital para XLSX e PDF."""
from datetime import datetime
from io import BytesIO
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def _nome_aba(nome, usados):
    base = "".join(c if c not in '[]:*?/\\' else "_" for c in nome)[:31] or "Dados"
    candidato, i = base, 2
    while candidato in usados:
        sufixo = f"_{i}"; candidato = base[:31-len(sufixo)] + sufixo; i += 1
    usados.add(candidato)
    return candidato


def xlsx(paginas, secoes, dados):
    wb = Workbook()
    resumo = wb.active; resumo.title = "Leia-me"
    resumo.append(["Livro de Gestão Digital"])
    resumo.append(["Exportado em", datetime.now().strftime("%d/%m/%Y %H:%M")])
    resumo.append(["Conteúdo", "Todas as seções e registros cadastrados no momento da exportação."])
    resumo.append(["Observação", "Os valores calculados são exportados como valores; não são fórmulas editáveis."])
    resumo.column_dimensions["A"].width = 24; resumo.column_dimensions["B"].width = 90
    resumo["A1"].font = Font(bold=True, size=16, color="174A34")
    usados = {"Leia-me"}
    for pagina in paginas:
        for secao in pagina["sections"]:
            chave = secao["key"]; meta = secoes[chave]; linhas = dados.get(chave, [])
            ws = wb.create_sheet(_nome_aba(f"P{pagina['n']}_{meta['title']}", usados))
            cab = [f["label"] for f in meta["fields"]]
            calculados = list(dict.fromkeys(k for r in linhas for k in r.get("_calc", {})))
            ws.append(cab + calculados)
            for r in linhas:
                valores = []
                for f in meta["fields"]:
                    valor = r.get(f["key"], "")
                    if f["type"] in ("t", "l") and isinstance(valor, str) and valor[:1] in "=+-@":
                        valor = "'" + valor
                    valores.append(valor)
                ws.append(valores + [r.get("_calc", {}).get(k, "") for k in calculados])
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="174A34")
                cell.alignment = Alignment(wrap_text=True, vertical="center")
            ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
            ws.row_dimensions[1].height = 30
            for col in ws.columns:
                letra = get_column_letter(col[0].column)
                largura = min(38, max(12, max((len(str(c.value or "")) for c in col[:100]), default=10) + 2))
                ws.column_dimensions[letra].width = largura
    out = BytesIO(); wb.save(out); return out.getvalue()


def pdf(paginas, secoes, dados):
    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), rightMargin=12*mm, leftMargin=12*mm,
                            topMargin=12*mm, bottomMargin=12*mm, title="Livro de Gestão Digital")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BookTitle", parent=styles["Title"], textColor=colors.HexColor("#174A34"), alignment=TA_CENTER, fontSize=17, leading=21))
    styles.add(ParagraphStyle(name="SectionTitle", parent=styles["Heading2"], textColor=colors.HexColor("#174A34"), fontSize=10, leading=12, spaceBefore=8, spaceAfter=4))
    styles.add(ParagraphStyle(name="CellSmall", parent=styles["BodyText"], fontSize=6.2, leading=7.2, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="HeadSmall", parent=styles["BodyText"], fontSize=6.5, leading=7.5, textColor=colors.white, alignment=TA_CENTER))
    story = [Paragraph("Livro de Gestão Digital", styles["BookTitle"]),
             Paragraph("Relatório integral das 12 páginas e de todos os registros cadastrados", styles["Normal"]),
             Paragraph("Gerado em: " + datetime.now().strftime("%d/%m/%Y %H:%M"), styles["Normal"]), Spacer(1, 5*mm)]
    for idx, pagina in enumerate(paginas):
        story.append(Paragraph(f"{pagina['n']}. {escape(pagina['title'])}", styles["Heading1"]))
        for secao in pagina["sections"]:
            chave = secao["key"]; meta = secoes[chave]; linhas = dados.get(chave, [])
            story.append(Paragraph(escape(meta["title"]), styles["SectionTitle"]))
            calculados = list(dict.fromkeys(k for r in linhas for k in r.get("_calc", {})))
            cabecalhos = [f["label"] for f in meta["fields"]] + calculados
            tabela = [[Paragraph(escape(str(x)), styles["HeadSmall"]) for x in cabecalhos]]
            for r in linhas:
                valores = [r.get(f["key"], "") for f in meta["fields"]] + [r.get("_calc", {}).get(k, "") for k in calculados]
                tabela.append([Paragraph(escape(str(v or "")).replace("\n", "<br/>"), styles["CellSmall"]) for v in valores])
            if len(tabela) == 1:
                tabela.append([Paragraph("Nenhum registro cadastrado.", styles["CellSmall"])] + [""] * (len(cabecalhos)-1))
            largura = doc.width / max(1, len(cabecalhos))
            t = Table(tabela, colWidths=[largura]*len(cabecalhos), repeatRows=1, hAlign="LEFT")
            t.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#174A34")),
                ("GRID", (0,0), (-1,-1), 0.25, colors.HexColor("#A8BDAF")),
                ("VALIGN", (0,0), (-1,-1), "TOP"),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F3F7F3")]),
                ("LEFTPADDING", (0,0), (-1,-1), 2), ("RIGHTPADDING", (0,0), (-1,-1), 2),
                ("TOPPADDING", (0,0), (-1,-1), 2), ("BOTTOMPADDING", (0,0), (-1,-1), 2),
            ]))
            story.extend([t, Spacer(1, 2*mm)])
        if idx < len(paginas)-1: story.append(PageBreak())
    doc.build(story)
    return out.getvalue()
