from typing import List, Set, Dict, Tuple
from core.models import SemanaEscala

def dupla_repetida_recentemente(
    historico_duplas: List[Tuple[str, str]], 
    nova_dupla: Tuple[str, str], 
    limite_semanas: int
) -> bool:
    """
    Verifica se a dupla proposta (independente da ordem) já foi escalada
    dentro do limite de semanas anteriores.
    """
    if not historico_duplas or limite_semanas <= 0:
        return False
    
    nova_dupla_set = set(nova_dupla)
    # Pega os últimos 'limite_semanas' do histórico
    recente = historico_duplas[-limite_semanas:]
    for dupla in recente:
        if set(dupla) == nova_dupla_set:
            return True
    return False

def limite_manha_consecutivo_excedido(
    historico_manha: List[str], 
    candidato: str, 
    limite_consecutivo: int
) -> bool:
    """
    Verifica se o candidato excedeu o limite máximo permitido de semanas
    consecutivas atuando no período da manhã.
    """
    if len(historico_manha) < limite_consecutivo:
        return False
    
    # Pega as últimas N atribuições da manhã
    ultimos = historico_manha[-limite_consecutivo:]
    return all(pessoa == candidato for pessoa in ultimos)

def obter_frequencia_atuacoes(
    escala_atual: List[SemanaEscala], 
    lista_porteiras: List[str]
) -> Dict[str, int]:
    """
    Retorna a contagem de quantas semanas cada pessoa foi escalada
    (independente de ser manhã ou noite) na escala gerada até o momento.
    """
    frequencias = {porteira: 0 for porteira in lista_porteiras}
    for semana in escala_atual:
        # Se a pessoa estava na dupla da semana, ela atuou naquela semana
        for pessoa in semana.dupla:
            if pessoa in frequencias:
                frequencias[pessoa] += 1
    return frequencias
