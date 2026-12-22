from datetime import datetime
from io import BytesIO
from fpdf import FPDF
from fpdf.fonts import FontFace

def formatar_moeda(valor):
    moeda = f"{valor:,.2f}"

    moeda = moeda.replace(".", "x").replace(",", ".").replace("x", ",")

    return f"R$ {moeda}"

def gerar_pdf_busca(resultados, termo):
    quantidade = len(resultados)
    total = sum(item["valor"]for item in resultados)
    data_hora = datetime.now().strftime("%d/%m/%Y %H:%M")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    #TITULO
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.set_text_color(30, 58, 138)
    pdf.cell(0, 10, f"Extrato de busca: {termo}", new_x="LMARGIN", new_y="NEXT")

    #SUBTITULO
    pdf.set_font("Helvetica", "", size=10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 10, f"Gerado em: {data_hora} | {quantidade} lançamentos | Total: {formatar_moeda(total)}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)
    pdf.set_text_color(30, 30, 30)

    pdf.set_font("Helvetica", "", size=9)
    estilo_cabecalho = FontFace(emphasis="BOLD", color=(255, 255, 255), fill_color=(30, 58, 138))
    with pdf.table(
        col_widths=(14, 24, 58, 36, 20, 38),
        text_align=("CENTER", "CENTER", "LEFT", "LEFT", "CENTER", "RIGHT"),
        headings_style=estilo_cabecalho,
        cell_fill_color=(243, 246, 252),
        cell_fill_mode="ROWS",
        borders_layout="HORIZONTAL_LINES",
    ) as tabela:
        cabecalho = tabela.row()
        for titulo in ["ID", "Data", "Descrição", "Categoria", "Tipo", "Valor"]:
            cabecalho.cell(titulo)

        for item in resultados:
            data_str = item['dia'].strftime('%d/%m/%Y') if item['dia'] else "S/D"
            linha = tabela.row()
            linha.cell(str(item["id"]))
            linha.cell(data_str)
            linha.cell(item["descricao"])
            linha.cell(item["categoria"])
            linha.cell(item["tipo"])
            linha.cell(formatar_moeda(item["valor"]))

    pdf.ln(6)
    pdf.set_font("Helvetica", style="B", size=12)
    pdf.cell(0, 10, f"Total: {formatar_moeda(total)}", align="R")
    arquivo = BytesIO(bytes(pdf.output()))
    termo_limpo = termo.lower().replace(" ", "_")
    arquivo.name = f"extrato_{termo_limpo}.pdf"
    return arquivo, total, quantidade