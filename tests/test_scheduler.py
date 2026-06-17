import datetime
from core.scheduler import agrupar_cultos_por_semana, gerar_escala
from core.rules import obter_frequencia_atuacoes

def test_agrupar_cultos():
    """Garante que a função agrupar_cultos_por_semana divide os cultos corretamente por Domingo."""
    dias_periodo = [
        {"dia": "Domingo", "periodo": "Manhã"},
        {"dia": "Domingo", "periodo": "Noite"},
        {"dia": "Terça", "periodo": "Noite"}
    ]
    data_inicio = datetime.date(2026, 6, 21)  # Domingo
    data_fim = datetime.date(2026, 6, 30)     # Terça seguinte
    
    semanas = agrupar_cultos_por_semana(dias_periodo, data_inicio, data_fim)
    
    # 21/Jun a 27/Jun (Semana 1) e 28/Jun a 04/Jul (Semana 2)
    assert len(semanas) == 2
    
    domingo1, sabado1, cultos1 = semanas[0]
    assert domingo1 == datetime.date(2026, 6, 21)
    assert sabado1 == datetime.date(2026, 6, 27)
    assert len(cultos1) == 3  # Domingo Manhã, Domingo Noite e Terça Noite
    
def test_gerar_escala_sucesso():
    """Valida a escala gerada com dados ideais para garantir que atenda todas as regras de negócio."""
    lista_porteiras = ["Helena", "Margarete", "Marta", "Solange", "Terezinha", "Zildene"]
    dias_periodo = [
        {"dia": "Domingo", "periodo": "Manhã"},
        {"dia": "Domingo", "periodo": "Noite"},
        {"dia": "Terça", "periodo": "Noite"}
    ]
    data_inicio = datetime.date(2026, 6, 21)
    data_fim = datetime.date(2026, 8, 31)
    escala_primeira_dupla = ["Helena", "Zildene"]
    
    escala, warnings = gerar_escala(
        lista_porteiras=lista_porteiras,
        dias_periodo_funcionamento=dias_periodo,
        data_inicio=data_inicio,
        data_fim=data_fim,
        escala_primeira_dupla=escala_primeira_dupla
    )
    
    assert len(escala) > 0
    # Com 6 pessoas, o sistema deve relaxar dinamicamente o descanso individual para 1 semana 
    # para evitar conflito com a regra de 4 semanas da dupla (já que descanso de 2 semanas força ciclo de 3 semanas).
    assert len(warnings) <= 1
    
    # Primeira semana deve respeitar a escala_primeira_dupla
    assert set(escala[0].dupla) == set(escala_primeira_dupla)
    
    # Validação de regras em todas as semanas
    historico_duplas = []
    historico_manha = []
    
    for sem in escala:
        # A pessoa da manhã precisa ser um dos membros da dupla
        manha_key = "Domingo - Manhã"
        if manha_key in sem.escalacao:
            pessoa_manha = sem.escalacao[manha_key]
            assert isinstance(pessoa_manha, str)
            assert pessoa_manha in sem.dupla
            historico_manha.append(pessoa_manha)
            
        historico_duplas.append(sem.dupla)
        
    # Nenhuma dupla pode se repetir em um intervalo de 4 semanas
    for i in range(len(historico_duplas)):
        for j in range(max(0, i - 4), i):
            assert set(historico_duplas[i]) != set(historico_duplas[j]), f"Dupla repetida muito rápido: {historico_duplas[i]} na semana {i+1} e {j+1}"
            
    # Garantia de não repetição de indivíduos em semanas consecutivas
    for i in range(1, len(historico_duplas)):
        p1 = set(historico_duplas[i])
        p0 = set(historico_duplas[i-1])
        # Nenhuma intersecção entre a dupla da semana atual e a dupla da semana anterior
        assert not p1.intersection(p0), f"Pessoa escalada em semanas consecutivas: {p1.intersection(p0)} nas semanas {i} e {i+1}"

    # Garantia de não repetição da mesma pessoa na manhã em semanas consecutivas
    for i in range(1, len(historico_manha)):
        assert historico_manha[i] != historico_manha[i-1], f"Pessoa {historico_manha[i]} na manhã em semanas consecutivas ({i} e {i+1})"

    # Limite de 4 semanas consecutivas no culto da manhã (ainda mantido por redundância)
    for i in range(len(historico_manha)):
        if i >= 4:
            ultimos_cinco = historico_manha[i-4:i+1]
            # Garante que não sejam todos iguais
            assert not all(x == ultimos_cinco[0] for x in ultimos_cinco), f"Pessoa {ultimos_cinco[0]} ficou de manhã por 5 semanas consecutivas."

def test_gerar_escala_relaxamento():
    """Garante que a lógica de relaxamento automático funcione se houver poucas pessoas."""
    # Apenas 3 pessoas disponíveis -> Apenas 3 combinações de duplas possíveis.
    # Regra de não repetição de 4 semanas é matematicamente impossível.
    lista_porteiras = ["Helena", "Margarete", "Marta"]
    dias_periodo = [
        {"dia": "Domingo", "periodo": "Manhã"},
        {"dia": "Domingo", "periodo": "Noite"},
        {"dia": "Terça", "periodo": "Noite"}
    ]
    data_inicio = datetime.date(2026, 6, 21)
    data_fim = datetime.date(2026, 8, 31)
    
    escala, warnings = gerar_escala(
        lista_porteiras=lista_porteiras,
        dias_periodo_funcionamento=dias_periodo,
        data_inicio=data_inicio,
        data_fim=data_fim
    )
    
    assert len(escala) > 0
    # Deve emitir alertas de relaxamento de regras
    assert len(warnings) > 0
    print("Warnings gerados:", warnings)
