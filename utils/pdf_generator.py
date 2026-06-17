import io
from datetime import date
from typing import List, Dict
from fpdf import FPDF
from core.models import SemanaEscala
from utils.excel_generator import formatar_intervalo_datas

class EscalaPDF(FPDF):
    def __init__(self, titulo: str, vigencia: str, orientacao: str = 'P'):
        super().__init__(orientation=orientacao, unit='mm', format='A4')
        self.titulo = titulo
        self.vigencia = vigencia
        self.set_margins(10, 15, 10)
        self.set_auto_page_break(auto=True, margin=15)
        
    def header(self):
        # Título principal
        self.set_font('helvetica', 'B', 16)
        self.set_text_color(31, 78, 120)  # Azul Escuro (#1F4E78)
        self.cell(0, 10, self.titulo, ln=1, align='C')
        
        # Período de vigência
        self.set_font('helvetica', 'I', 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 5, f"Período de Vigência: {self.vigencia}", ln=1, align='C')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.set_text_color(150, 150, 150)
        
        # Data de geração no canto esquerdo
        data_hoje = date.today().strftime("%d/%m/%Y")
        self.cell(100, 10, f"Gerado em: {data_hoje} | Escala de Rodízio de Porteiras", align='L')
        
        # Numeração de páginas no canto direito
        self.cell(0, 10, f"Página {self.page_no()}/{{nb}}", align='R')

def gerar_pdf_bytes(
    escala: List[SemanaEscala], 
    dias_periodo: List[Dict[str, str]],
    titulo: str = "Escala de Rodízio de Porteiras"
) -> bytes:
    """
    Gera o PDF da escala formatado para impressão A4 e retorna os bytes correspondentes.
    """
    # Lista de colunas
    colunas_cultos = [f"{dp['dia']} - {dp['periodo']}" for dp in dias_periodo]
    colunas = ["Semana", "Datas", "Dupla Escalada"] + colunas_cultos
    
    # Determina orientação e largura imprimível
    # Se tiver mais de 5 colunas no total, usa paisagem (Landscape) para caber melhor
    usar_paisagem = len(colunas) > 5
    orientacao = 'L' if usar_paisagem else 'P'
    largura_util = 277 if usar_paisagem else 190
    
    # Formata período de vigência
    if escala:
        vigencia = f"{escala[0].data_inicio.strftime('%d/%m/%Y')} a {escala[-1].data_fim.strftime('%d/%m/%Y')}"
    else:
        vigencia = "N/A"
        
    pdf = EscalaPDF(titulo, vigencia, orientacao)
    pdf.alias_nb_pages()
    pdf.add_page()
    
    # Calcula a largura das colunas dinamicamente
    # Coluna Semana e Datas têm tamanhos fixos menores
    w_semana = 22
    w_datas = 30
    w_restante = largura_util - w_semana - w_datas
    w_outras = w_restante / (len(colunas) - 2)
    
    col_widths = []
    for col in colunas:
        if col == "Semana":
            col_widths.append(w_semana)
        elif col == "Datas":
            col_widths.append(w_datas)
        else:
            col_widths.append(w_outras)
            
    # --- Desenha Cabeçalho da Tabela ---
    pdf.set_font('helvetica', 'B', 9)
    pdf.set_fill_color(31, 78, 120)  # Azul Escuro
    pdf.set_text_color(255, 255, 255)  # Branco
    
    for i, col in enumerate(colunas):
        pdf.cell(col_widths[i], 10, col, border=1, align='C', fill=True)
    pdf.ln()
    
    # --- Desenha Corpo da Tabela ---
    pdf.set_font('helvetica', '', 9)
    pdf.set_text_color(0, 0, 0)
    
    for row_idx, sem in enumerate(escala):
        # Efeito zebrado
        is_zebra = (row_idx % 2 == 1)
        if is_zebra:
            pdf.set_fill_color(240, 240, 240)  # Cinza claro
        else:
            pdf.set_fill_color(255, 255, 255)  # Branco
            
        # Valores da linha
        valores = [
            f"Semana {sem.numero}",
            formatar_intervalo_datas(sem),
            " e ".join(sem.dupla)
        ]
        for c in colunas_cultos:
            val = sem.escalacao.get(c, "")
            if isinstance(val, list):
                valores.append(" e ".join(val))
            else:
                valores.append(str(val))
                
        # Imprime as células da linha
        for i, val in enumerate(valores):
            # Semana e Datas centralizados, o resto alinhado à esquerda
            align = 'C' if i in (0, 1) else 'L'
            
            # Tratamento de texto muito longo para não quebrar a célula (corta com ...)
            texto = str(val)
            limite_caracteres = int(col_widths[i] * 1.8) # Aproximação baseada na largura da coluna
            if len(texto) > limite_caracteres:
                texto = texto[:limite_caracteres - 3] + "..."
                
            pdf.cell(col_widths[i], 8, texto, border=1, align=align, fill=True)
        pdf.ln()
        
    # Retorna os bytes do PDF em memória
    return bytes(pdf.output())
