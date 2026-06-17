import io
import pandas as pd
from typing import List, Dict
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from core.models import SemanaEscala

def formatar_intervalo_datas(semana: SemanaEscala) -> str:
    """Formata as datas de início e fim no estilo '05-07/Abr' ou '31/Mai-06/Jun'."""
    ini = semana.data_inicio
    fim = semana.data_fim
    
    # Lista de meses abreviados em português
    meses = {
        1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
        7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez"
    }
    
    mes_ini = meses[ini.month]
    mes_fim = meses[fim.month]
    
    if ini == fim:
        return f"{ini.day:02d}/{mes_ini}"
    elif ini.month == fim.month:
        return f"{ini.day:02d}-{fim.day:02d}/{mes_ini}"
    else:
        return f"{ini.day:02d}/{mes_ini}-{fim.day:02d}/{mes_fim}"

def gerar_excel_bytes(
    escala: List[SemanaEscala], 
    dias_periodo: List[Dict[str, str]]
) -> bytes:
    """
    Gera a escala formatada em uma planilha Excel e retorna o arquivo como bytes
    para download in-memory.
    """
    # Define as colunas dinamicamente com base nos cultos ativos
    colunas_cultos = [f"{dp['dia']} - {dp['periodo']}" for dp in dias_periodo]
    colunas = ["Semana", "Datas", "Dupla Escalada"] + colunas_cultos
    
    linhas = []
    for sem in escala:
        linha = {
            "Semana": f"Semana {sem.numero}",
            "Datas": formatar_intervalo_datas(sem),
            "Dupla Escalada": " e ".join(sem.dupla)
        }
        for col in colunas_cultos:
            valor = sem.escalacao.get(col, "")
            if isinstance(valor, list):
                linha[col] = " e ".join(valor)
            else:
                linha[col] = str(valor)
        linhas.append(linha)
        
    df = pd.DataFrame(linhas, columns=colunas)
    
    # Cria buffer em memória
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Escala de Rodízio')
        
        # Recupera a planilha para aplicar formatação
        workbook = writer.book
        worksheet = writer.sheets['Escala de Rodízio']
        
        # Estilos do cabeçalho (Azul Escuro com texto branco)
        font_cabecalho = Font(name='Arial', size=11, bold=True, color='FFFFFF')
        fill_cabecalho = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
        
        # Estilos das linhas
        font_corpo = Font(name='Arial', size=10)
        fill_zebra = PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
        fill_branco = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
        
        # Alinhamentos
        alinhamento_centro = Alignment(horizontal='center', vertical='center')
        alinhamento_esquerda = Alignment(horizontal='left', vertical='center')
        
        # Bordas
        borda_fina = Side(border_style='thin', color='D3D3D3')
        borda_linha = Border(left=borda_fina, right=borda_fina, top=borda_fina, bottom=borda_fina)
        
        # Formata cabeçalho
        for col_idx in range(1, len(colunas) + 1):
            cell = worksheet.cell(row=1, column=col_idx)
            cell.font = font_cabecalho
            cell.fill = fill_cabecalho
            cell.alignment = alinhamento_centro
            cell.border = borda_linha
            
        # Formata corpo
        for row_idx in range(2, len(linhas) + 2):
            is_zebra = (row_idx % 2 == 0)
            fill_linha = fill_zebra if is_zebra else fill_branco
            
            for col_idx in range(1, len(colunas) + 1):
                cell = worksheet.cell(row=row_idx, column=col_idx)
                cell.font = font_corpo
                cell.fill = fill_linha
                cell.border = borda_linha
                
                # Semana e data centralizadas, nomes à esquerda
                if col_idx in (1, 2):
                    cell.alignment = alinhamento_centro
                else:
                    cell.alignment = alinhamento_esquerda
                    
        # Define altura das linhas
        worksheet.row_dimensions[1].height = 28
        for r in range(2, len(linhas) + 2):
            worksheet.row_dimensions[r].height = 20
            
        # Autofit na largura das colunas
        for col in worksheet.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val = str(cell.value or '')
                if len(val) > max_len:
                    max_len = len(val)
            worksheet.column_dimensions[col_letter].width = max(max_len + 4, 12)
            
    return output.getvalue()
