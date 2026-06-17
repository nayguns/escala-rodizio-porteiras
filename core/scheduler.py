import datetime
import random
from typing import List, Dict, Tuple, Set, Optional
from itertools import combinations
from core.models import Culto, SemanaEscala
from core.rules import (
    dupla_repetida_recentemente,
    limite_manha_consecutivo_excedido,
    obter_frequencia_atuacoes
)

def obter_domingo_da_semana(data: datetime.date) -> datetime.date:
    """Retorna a data do Domingo da semana correspondente à data informada (Semana Dom-Sab)."""
    # weekday() retorna 0 para Segunda, 6 para Domingo.
    # Queremos que Domingo seja 0 dias atrás.
    dias_atras = (data.weekday() + 1) % 7
    return data - datetime.timedelta(days=dias_atras)

def agrupar_cultos_por_semana(
    dias_periodo: List[Dict[str, str]], 
    data_inicio: datetime.date, 
    data_fim: datetime.date
) -> List[Tuple[datetime.date, datetime.date, List[Culto]]]:
    """
    Identifica todos os cultos ocorridos no período de datas e os agrupa em semanas
    (de Domingo a Sábado).
    Retorna uma lista de tuplas contendo: (data_domingo, data_sabado, lista_de_cultos).
    """
    # Mapeamento de nomes de dias em português para o weekday do Python
    # 0 = Segunda, ..., 6 = Domingo
    dias_map = {
        "segunda": 0, "terça": 1, "quarta": 2, "quinta": 3, "sexta": 4, "sábado": 5, "domingo": 6
    }
    
    # Normaliza a entrada dos dias ativos
    dias_ativos = []
    for dp in dias_periodo:
        dia_nome = dp["dia"].strip().lower()
        if dia_nome in dias_map:
            dias_ativos.append((dias_map[dia_nome], dp["periodo"]))

    # Mapeamento reverso para obter o dia em português com a capitalização correta
    dias_pt = {
        0: "Segunda", 1: "Terça", 2: "Quarta", 3: "Quinta", 4: "Sexta", 5: "Sábado", 6: "Domingo"
    }

    # Gera todos os cultos no intervalo
    todos_cultos: List[Culto] = []
    data_atual = data_inicio
    while data_atual <= data_fim:
        for weekday_idx, periodo in dias_ativos:
            if data_atual.weekday() == weekday_idx:
                todos_cultos.append(Culto(
                    dia=dias_pt[data_atual.weekday()],
                    periodo=periodo,
                    data=data_atual
                ))
        data_atual += datetime.timedelta(days=1)
        
    # Agrupa por Domingo da semana
    semanas_agrupadas: Dict[datetime.date, List[Culto]] = {}
    for culto in todos_cultos:
        domingo = obter_domingo_da_semana(culto.data)
        if domingo not in semanas_agrupadas:
            semanas_agrupadas[domingo] = []
        semanas_agrupadas[domingo].append(culto)
        
    # Ordena as semanas
    resultado = []
    for domingo in sorted(semanas_agrupadas.keys()):
        sabado = domingo + datetime.timedelta(days=6)
        # Filtra os cultos e ordena por data e período
        cultos = sorted(semanas_agrupadas[domingo], key=lambda c: (c.data, c.periodo != "Manhã"))
        resultado.append((domingo, sabado, cultos))
        
    return resultado

def resolver_escala_backtracking(
    semanas_cultos: List[Tuple[datetime.date, datetime.date, List[Culto]]],
    lista_porteiras: List[str],
    escala_primeira_dupla: Optional[List[str]],
    limite_repeticao_dupla: int,
    limite_consecutivo_manha: int,
    limite_intervalo_individual: int,
    limite_intervalo_manha: int
) -> Optional[List[SemanaEscala]]:
    """
    Resolve o sorteio das duplas e pessoas da manhã semana a semana utilizando backtracking.
    Retorna a lista de SemanaEscala se houver sucesso, ou None se for impossível.
    """
    total_semanas = len(semanas_cultos)
    if total_semanas == 0:
        return []

    # Cache de todas as combinações de duplas possíveis
    todas_duplas = [tuple(sorted(c)) for c in combinations(lista_porteiras, 2)]

    # Estado atual da solução
    solucao: List[SemanaEscala] = []

    def backtracking(semana_idx: int) -> bool:
        if semana_idx == total_semanas:
            return True

        domingo, sabado, cultos = semanas_cultos[semana_idx]
        numero_semana = semana_idx + 1

        # Histórico até o momento
        historico_duplas = [semana.dupla for semana in solucao]
        
        # Histórico de pessoas da manhã
        historico_manha = []
        for semana in solucao:
            for c_id, pessoa in semana.escalacao.items():
                if "Manhã" in c_id and isinstance(pessoa, str):
                    historico_manha.append(pessoa)

        # Se for a primeira semana e tiver primeira dupla obrigatória definida
        if semana_idx == 0 and escala_primeira_dupla and len(escala_primeira_dupla) == 2:
            dupla_candidata = tuple(sorted(escala_primeira_dupla))
            if dupla_candidata not in todas_duplas:
                # Dupla de entrada inválida
                return False
            duplas_candidatas = [dupla_candidata]
        else:
            # Lista de duplas que não repetem recentemente e respeitam o intervalo de descanso individual
            duplas_validas = []
            for d in todas_duplas:
                # Restrição 1: Não repetir duplas recentemente
                if dupla_repetida_recentemente(historico_duplas, d, limite_repeticao_dupla):
                    continue
                # Restrição 2: Intervalo de descanso individual
                if limite_intervalo_individual > 0 and historico_duplas:
                    recente = historico_duplas[-limite_intervalo_individual:]
                    if any(d[0] in dup or d[1] in dup for dup in recente):
                        continue
                duplas_validas.append(d)

            if not duplas_validas:
                return False

            # Ordena as duplas candidatas para priorizar o balanceamento (frequência)
            # e maximizar o descanso individual (semanas desde a última atuação)
            frequencias = obter_frequencia_atuacoes(solucao, lista_porteiras)
            
            # Encontra o índice da última atuação de cada pessoa
            ultima_atuacao = {}
            for idx, sem in enumerate(solucao):
                for pessoa in sem.dupla:
                    ultima_atuacao[pessoa] = idx
                    
            def obter_descanso(pessoa: str) -> int:
                if pessoa not in ultima_atuacao:
                    return 999  # Nunca atuou, maior descanso possível
                return semana_idx - ultima_atuacao[pessoa]

            def calcular_prioridade_dupla(d: Tuple[str, str]) -> Tuple[int, int]:
                # 1. Menor soma de frequências de atuação (prioridade primária: equilíbrio)
                sum_freq = frequencias[d[0]] + frequencias[d[1]]
                # 2. Maior soma de descanso (prioridade secundária: espaçamento)
                # Usamos o negativo para ordenar de forma crescente no Python (maior descanso vem primeiro)
                sum_descanso = obter_descanso(d[0]) + obter_descanso(d[1])
                return (sum_freq, -sum_descanso)

            # Embaralha para dar aleatoriedade a duplas de mesma prioridade
            random.shuffle(duplas_validas)
            duplas_candidatas = sorted(duplas_validas, key=calcular_prioridade_dupla)

        # Tenta encaixar uma dupla e uma pessoa para o período da manhã
        for dupla in duplas_candidatas:
            # Pessoas da manhã devem fazer parte da dupla
            candidatos_manha = list(dupla)
            random.shuffle(candidatos_manha)

            # Verifica se algum dia da semana tem culto de manhã
            tem_manha = any("Manhã" in c.periodo for c in cultos)

            if tem_manha:
                # Encontra o índice da última vez em que a pessoa fez o período da manhã
                ultima_manha = {}
                for idx, sem in enumerate(solucao):
                    for c_id, pessoa in sem.escalacao.items():
                        if "Manhã" in c_id and isinstance(pessoa, str):
                            ultima_manha[pessoa] = idx
                            
                def obter_descanso_manha(pessoa: str) -> int:
                    if pessoa not in ultima_manha:
                        return 999
                    return semana_idx - ultima_manha[pessoa]

                candidatos_manha_filtrados = []
                for c in candidatos_manha:
                    # Evita o limite de manhãs consecutivas (regra de N semanas)
                    if limite_manha_consecutivo_excedido(historico_manha, c, limite_consecutivo_manha):
                        continue
                    # Evita repetir a manhã no período do intervalo de descanso da manhã
                    if limite_intervalo_manha > 0 and historico_manha:
                        recente_manha = historico_manha[-limite_intervalo_manha:]
                        if c in recente_manha:
                            continue
                    candidatos_manha_filtrados.append(c)

                # Ordena os candidatos para priorizar quem tem maior tempo de descanso do período da manhã
                candidatos_manha_filtrados = sorted(
                    candidatos_manha_filtrados,
                    key=obter_descanso_manha,
                    reverse=True
                )
            else:
                candidatos_manha_filtrados = candidatos_manha

            for pessoa_manha in candidatos_manha_filtrados:
                # Constrói a escalação dos cultos da semana
                escalacao_cultos: Dict[str, str | List[str]] = {}
                for culto in cultos:
                    nome_exibicao = f"{culto.dia} - {culto.periodo}"
                    if culto.periodo == "Manhã":
                        escalacao_cultos[nome_exibicao] = pessoa_manha
                    else:
                        escalacao_cultos[nome_exibicao] = list(dupla)

                # Cria o objeto da semana com as datas de funcionamento reais daquela semana (do primeiro ao último culto)
                data_ini_real = cultos[0].data if cultos else domingo
                data_fim_real = cultos[-1].data if cultos else sabado
                
                semana_escala = SemanaEscala(
                    numero=numero_semana,
                    data_inicio=data_ini_real,
                    data_fim=data_fim_real,
                    dupla=list(dupla),
                    escalacao=escalacao_cultos
                )

                # Avança recursivamente
                solucao.append(semana_escala)
                if backtracking(semana_idx + 1):
                    return True
                # Falhou adiante, desfaz (backtrack)
                solucao.pop()

        return False

    if backtracking(0):
        return solucao
    return None

def gerar_escala(
    lista_porteiras: List[str],
    dias_periodo_funcionamento: List[Dict[str, str]],
    data_inicio: datetime.date,
    data_fim: datetime.date,
    escala_primeira_dupla: Optional[List[str]] = None
) -> Tuple[List[SemanaEscala], List[str]]:
    """
    Função principal que coordena a geração da escala.
    Aplica o relaxamento automático das restrições caso necessário.
    Retorna a lista de SemanaEscala e uma lista de avisos (warnings).
    """
    semanas_cultos = agrupar_cultos_por_semana(dias_periodo_funcionamento, data_inicio, data_fim)
    
    # Calcula os limites máximos ideais baseados no número de voluntários
    n_porteiras = len(lista_porteiras)
    max_int_ind = max(0, (n_porteiras // 2) - 1)
    max_int_manha = max(0, n_porteiras - 1)

    # Níveis de relaxamento progressivos calculados dinamicamente
    # Cada nível relaxa ligeiramente os limites estritos caso necessário
    configuracoes_relaxamento = [
        # (limite_rep_dupla, limite_consec_manha, limite_intervalo_individual, limite_intervalo_manha, "mensagem")
        (4, 4, max_int_ind, max_int_manha, None),
        
        # Nível 1: Permite menor espaçamento para Domingo de Manhã (Ex: 6 pessoas, diminui de 5 para 4)
        (4, 4, max_int_ind, max(0, max_int_manha - 1), 
         f"Intervalo de rotação do Domingo de Manhã reduzido para {max(0, max_int_manha - 1)} semanas por necessidade de balanceamento."),
         
        # Nível 2: Reduz mais o intervalo da manhã (Ex: diminui de 4 para 3 semanas)
        (4, 4, max_int_ind, max(0, max_int_manha - 2), 
         f"Intervalo de rotação do Domingo de Manhã reduzido para {max(0, max_int_manha - 2)} semanas."),
         
        # Nível 3: Reduz intervalo individual de duplas para 1 semana de descanso
        (4, 4, max(0, max_int_ind - 1), max(0, max_int_manha - 2), 
         "Intervalo de descanso individual de duplas reduzido para 1 semana."),
         
        # Nível 4: Reduz mais o intervalo da manhã para 2 semanas
        (4, 4, max(0, max_int_ind - 1), max(0, max_int_manha - 3), 
         "Intervalo de rotação do Domingo de Manhã reduzido para 2 semanas."),
         
        # Nível 5: Permite voluntários em semanas consecutivas se necessário
        (4, 4, 0, max(0, max_int_manha - 3), 
         "Permitido voluntários em semanas consecutivas se necessário."),
         
        # Nível 6: Reduz intervalo da dupla para 3 semanas
        (3, 4, 0, max(0, max_int_manha - 3), 
         "Intervalo de não-repetição da mesma dupla reduzido para 3 semanas."),
         
        # Nível 7: Reduz intervalo da dupla para 2 semanas
        (2, 4, 0, 1, 
         "Intervalo de não-repetição de duplas reduzido para 2 semanas e da manhã para 1 semana."),
         
        # Nível 8: Flexibilidade máxima
        (1, 6, 0, 0, 
         "Regras de negócios flexibilizadas ao máximo devido ao limite de pessoas."),
         
        # Nível 9: Sem restrições
        (0, 10, 0, 0, 
         "Regras desativadas por completo.")
    ]

    warnings = []
    
    for limite_rep, limite_manha, int_ind, int_manha, msg_aviso in configuracoes_relaxamento:
        solucao = resolver_escala_backtracking(
            semanas_cultos=semanas_cultos,
            lista_porteiras=lista_porteiras,
            escala_primeira_dupla=escala_primeira_dupla,
            limite_repeticao_dupla=limite_rep,
            limite_consecutivo_manha=limite_manha,
            limite_intervalo_individual=int_ind,
            limite_intervalo_manha=int_manha
        )
        if solucao is not None:
            if msg_aviso:
                warnings.append(msg_aviso)
            return solucao, warnings

    # Se mesmo no nível máximo não resolver
    raise ValueError(
        "Não foi possível gerar a escala sob nenhuma condição de relaxamento. "
        "Verifique a lista de voluntários e as datas de vigência."
    )
