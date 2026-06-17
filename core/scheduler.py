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
    evitar_consecutivo_individual: bool = True,
    evitar_consecutivo_manha: bool = True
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
            # Lista de duplas que não repetem recentemente e opcionalmente evitam pessoas consecutivas
            duplas_validas = []
            dupla_anterior = set(historico_duplas[-1]) if historico_duplas else set()
            
            for d in todas_duplas:
                # Restrição 1: Não repetir duplas recentemente
                if dupla_repetida_recentemente(historico_duplas, d, limite_repeticao_dupla):
                    continue
                # Restrição 2: Evitar que as mesmas pessoas trabalhem em semanas consecutivas
                if evitar_consecutivo_individual and dupla_anterior:
                    if d[0] in dupla_anterior or d[1] in dupla_anterior:
                        continue
                duplas_validas.append(d)

            if not duplas_validas:
                return False

            # Ordena as duplas candidatas para priorizar o balanceamento (menor frequência de atuação)
            frequencias = obter_frequencia_atuacoes(solucao, lista_porteiras)
            
            def calcular_prioridade_dupla(d: Tuple[str, str]) -> Tuple[int, int]:
                # Queremos duplas cujos membros tenham trabalhado menos no total.
                # Retorna (soma_trabalhos, max_trabalhos_individual)
                sum_w = frequencias[d[0]] + frequencias[d[1]]
                max_w = max(frequencias[d[0]], frequencias[d[1]])
                return (sum_w, max_w)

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
                manha_anterior = historico_manha[-1] if (historico_manha and evitar_consecutivo_manha) else None
                candidatos_manha_filtrados = []
                for c in candidatos_manha:
                    # Evita o limite de manhãs consecutivas (regra de N semanas)
                    if limite_manha_consecutivo_excedido(historico_manha, c, limite_consecutivo_manha):
                        continue
                    # Evita fazer manhã em semanas consecutivas se a regra estiver ativa
                    if manha_anterior and c == manha_anterior:
                        continue
                    candidatos_manha_filtrados.append(c)
            else:
                # Se não tem culto de manhã na semana, qualquer pessoa serve (valor fictício, não será usado na escala)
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
    
    # Níveis de relaxamento progressivos
    configuracoes_relaxamento = [
        # (limite_rep_dupla, limite_consec_manha, evitar_consec_individual, evitar_consec_manha, "mensagem")
        (4, 4, True, True, None),
        (4, 4, True, False, "Permitido repetir o período da manhã em semanas consecutivas para a mesma pessoa."),
        (4, 4, False, False, "Permitido que voluntários atuem em semanas consecutivas (individualmente ou na dupla)."),
        (3, 4, False, False, "Regra de repetição de duplas reduzida de 4 para 3 semanas e voluntários em semanas consecutivas permitido."),
        (2, 4, False, False, "Regra de repetição de duplas reduzida de 4 para 2 semanas."),
        (2, 5, False, False, "Regra de repetição de duplas reduzida para 2 semanas e limite de manhãs consecutivas aumentado para 5 semanas."),
        (1, 6, False, False, "Regras altamente flexibilizadas devido ao número reduzido de voluntários."),
        (0, 10, False, False, "Regras desativadas: gerado com base em preferência de escala aleatória pura por falta de voluntários.")
    ]

    warnings = []
    
    for limite_rep, limite_manha, evitar_ind, evitar_manh, msg_aviso in configuracoes_relaxamento:
        solucao = resolver_escala_backtracking(
            semanas_cultos=semanas_cultos,
            lista_porteiras=lista_porteiras,
            escala_primeira_dupla=escala_primeira_dupla,
            limite_repeticao_dupla=limite_rep,
            limite_consecutivo_manha=limite_manha,
            evitar_consecutivo_individual=evitar_ind,
            evitar_consecutivo_manha=evitar_manh
        )
        if solucao is not None:
            if msg_aviso:
                warnings.append(msg_aviso)
            return solucao, warnings

    # Se mesmo no nível máximo não resolver (cenário improvável de erro crítico de parâmetros)
    raise ValueError(
        "Não foi possível gerar a escala sob nenhuma condição de relaxamento. "
        "Verifique a lista de voluntários e as datas de vigência."
    )
