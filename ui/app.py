import streamlit as st
import datetime
import yaml
import os
import sys
import random

# Adiciona o diretório raiz do projeto ao path para importar core e utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.scheduler import gerar_escala
from utils.excel_generator import gerar_excel_bytes, formatar_intervalo_datas
from utils.pdf_generator import gerar_pdf_bytes

# Configuração da página para aparência premium e responsiva
st.set_page_config(
    page_title="Escala de Rodízio de Porteiras",
    page_icon="⛪",
    layout="wide",
    initial_sidebar_state="expanded"
)

CONFIG_FILE = "escala.yaml"

def carregar_config() -> dict:
    """Carrega as configurações do arquivo YAML ou usa defaults padrão."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                if data:
                    # Garante conversão correta de strings de data para objetos datetime.date
                    if isinstance(data.get("data_inicio"), str):
                        data["data_inicio"] = datetime.date.fromisoformat(data["data_inicio"])
                    if isinstance(data.get("data_fim"), str):
                        data["data_fim"] = datetime.date.fromisoformat(data["data_fim"])
                    return data
        except Exception as e:
            st.error(f"Erro ao carregar arquivo de configuração: {e}")
            
    # Configurações padrão
    return {
        "lista_porteiras": ["Helena", "Margarete", "Marta", "Solange", "Terezinha", "Zildene"],
        "dias_periodo_funcionamento": [
            {"dia": "Domingo", "periodo": "Manhã"},
            {"dia": "Domingo", "periodo": "Noite"},
            {"dia": "Terça", "periodo": "Noite"}
        ],
        "data_inicio": datetime.date(2026, 6, 21),
        "data_fim": datetime.date(2026, 8, 31),
        "escala_primeira_dupla": ["Helena", "Zildene"]
    }

def salvar_config(config: dict):
    """Salva as configurações atuais de volta para o arquivo YAML."""
    # Converte datas para string ISO antes de salvar para manter o arquivo limpo
    config_para_salvar = config.copy()
    if isinstance(config_para_salvar.get("data_inicio"), datetime.date):
        config_para_salvar["data_inicio"] = config_para_salvar["data_inicio"].isoformat()
    if isinstance(config_para_salvar.get("data_fim"), datetime.date):
        config_para_salvar["data_fim"] = config_para_salvar["data_fim"].isoformat()
        
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            yaml.safe_dump(config_para_salvar, f, allow_unicode=True, sort_keys=False)
        st.toast("✅ Configuração salva no arquivo escala.yaml!", icon="💾")
    except Exception as e:
        st.error(f"Erro ao salvar configuração: {e}")

# --- PONTO DE PARTIDA ---
config = carregar_config()

# Inicializa estado para semente aleatória de sorteio
if "semente_sorteio" not in st.session_state:
    st.session_state.semente_sorteio = 42

# --- BARRA LATERAL (CONFIGURAÇÕES) ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/church.png", width=64)
    st.title("Parâmetros")
    
    st.markdown("---")
    
    # 1. Datas de Vigência
    st.subheader("🗓️ Vigência")
    data_inicio = st.date_input("Data de Início", config.get("data_inicio", datetime.date.today()))
    data_fim = st.date_input("Data de Fim", config.get("data_fim", datetime.date.today() + datetime.timedelta(days=60)))
    
    # 2. Lista de Porteiras
    st.subheader("👥 Porteiras Ativas")
    porteiras_str = st.text_area(
        "Nomes (um por linha)", 
        value="\n".join(config.get("lista_porteiras", [])),
        height=140
    )
    lista_porteiras = [p.strip() for p in porteiras_str.split("\n") if p.strip()]
    
    # 3. Primeira Dupla Obrigatória
    st.subheader("👥 Primeira Dupla")
    p_dupla_atual = config.get("escala_primeira_dupla", [])
    p_dupla_1 = p_dupla_atual[0] if len(p_dupla_atual) > 0 and p_dupla_atual[0] in lista_porteiras else (lista_porteiras[0] if lista_porteiras else "")
    p_dupla_2 = p_dupla_atual[1] if len(p_dupla_atual) > 1 and p_dupla_atual[1] in lista_porteiras else (lista_porteiras[1] if len(lista_porteiras) > 1 else "")
    
    col_p1, col_p2 = st.columns(2)
    with col_p1:
        primeira_p1 = st.selectbox("Membro 1", options=lista_porteiras, index=lista_porteiras.index(p_dupla_1) if p_dupla_1 in lista_porteiras else 0)
    with col_p2:
        primeira_p2 = st.selectbox("Membro 2", options=lista_porteiras, index=lista_porteiras.index(p_dupla_2) if p_dupla_2 in lista_porteiras else 0)
    
    # 4. Cultos Semanais
    st.subheader("⛪ Cultos Semanais")
    st.caption("Selecione os dias e períodos ativos da igreja:")
    
    # Inicializa cultos baseado na config
    cultos_config = config.get("dias_periodo_funcionamento", [])
    
    def tem_culto(dia: str, periodo: str) -> bool:
        return any(c["dia"].lower() == dia.lower() and c["periodo"].lower() == periodo.lower() for c in cultos_config)
    
    c_dom_m = st.checkbox("Domingo - Manhã (Individual)", value=tem_culto("Domingo", "Manhã"))
    c_dom_n = st.checkbox("Domingo - Noite (Dupla)", value=tem_culto("Domingo", "Noite"))
    c_ter_n = st.checkbox("Terça - Noite (Dupla)", value=tem_culto("Terça", "Noite"))
    
    # Suporte a culto personalizado
    st.markdown("##### Culto Personalizado Adicional")
    with st.expander("➕ Adicionar outro dia"):
        dia_custom = st.selectbox("Dia", ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"], index=2)
        periodo_custom = st.selectbox("Período", ["Manhã", "Tarde", "Noite"], index=2)
        adicionar_custom = st.button("Adicionar Culto")
        
        # Mantém histórico de cultos extras na session_state
        if "cultos_extras" not in st.session_state:
            st.session_state.cultos_extras = []
            for c in cultos_config:
                if c["dia"] not in ["Domingo", "Terça"] or (c["dia"] == "Terça" and c["periodo"] == "Manhã"):
                    st.session_state.cultos_extras.append(c)
                    
        if adicionar_custom:
            novo_culto = {"dia": dia_custom, "periodo": periodo_custom}
            if novo_culto not in st.session_state.cultos_extras:
                st.session_state.cultos_extras.append(novo_culto)
                st.toast(f"Culto de {dia_custom} - {periodo_custom} adicionado!", icon="➕")
                
        # Exibe os cultos extras para remoção
        if st.session_state.cultos_extras:
            st.write("Cultos adicionados:")
            for idx, c in enumerate(st.session_state.cultos_extras):
                col_c_text, col_c_btn = st.columns([4, 1])
                col_c_text.write(f"• {c['dia']} - {c['periodo']}")
                if col_c_btn.button("❌", key=f"del_c_{idx}"):
                    st.session_state.cultos_extras.pop(idx)
                    st.rerun()

    # Agrupa todos os cultos selecionados
    dias_periodo_funcionamento = []
    if c_dom_m: dias_periodo_funcionamento.append({"dia": "Domingo", "periodo": "Manhã"})
    if c_dom_n: dias_periodo_funcionamento.append({"dia": "Domingo", "periodo": "Noite"})
    if c_ter_n: dias_periodo_funcionamento.append({"dia": "Terça", "periodo": "Noite"})
    
    if "cultos_extras" in st.session_state:
        dias_periodo_funcionamento.extend(st.session_state.cultos_extras)
        
    st.markdown("---")
    
    # Botão para persistir dados no YAML
    if st.button("💾 Salvar Parâmetros no YAML", use_container_width=True):
        config_atualizada = {
            "lista_porteiras": lista_porteiras,
            "dias_periodo_funcionamento": dias_periodo_funcionamento,
            "data_inicio": data_inicio,
            "data_fim": data_fim,
            "escala_primeira_dupla": [primeira_p1, primeira_p2]
        }
        salvar_config(config_atualizada)

# --- PAINEL PRINCIPAL ---
st.title("⛪ Escala de Rodízio de Porteiras")
st.markdown(
    "Esta aplicação calcula escalas inteligentes de forma justa, "
    "garantindo que as voluntárias participem de forma equilibrada e respeitando os intervalos recomendados."
)

st.markdown("---")

# Seção de Ações Principais
col_titulo, col_acoes = st.columns([3, 1])
with col_titulo:
    st.subheader("🗓️ Visualização da Escala Gerada")
with col_acoes:
    # Semente de randomização acionada pelo botão regerar
    if st.button("🔄 Regerar Escala (Randomizar)", type="primary", use_container_width=True):
        st.session_state.semente_sorteio = random.randint(1, 99999)
        st.toast("🎲 Nova semente aleatória gerada!", icon="🎲")

# Executa geração de escala com a semente da sessão
random.seed(st.session_state.semente_sorteio)

if not lista_porteiras:
    st.error("Adicione pelo menos um voluntário (porteira) na barra lateral para iniciar.")
elif len(lista_porteiras) < 2:
    st.error("É necessário ter pelo menos 2 voluntários para formar uma dupla.")
elif not dias_periodo_funcionamento:
    st.error("Selecione pelo menos um dia e período de culto na barra lateral.")
elif data_inicio > data_fim:
    st.error("A data de início não pode ser posterior à data de término.")
else:
    # Tenta rodar o motor
    try:
        escala_gerada, warnings = gerar_escala(
            lista_porteiras=lista_porteiras,
            dias_periodo_funcionamento=dias_periodo_funcionamento,
            data_inicio=data_inicio,
            data_fim=data_fim,
            escala_primeira_dupla=[primeira_p1, primeira_p2]
        )
        
        # Se houve relaxamento automático de regras, exibe um alerta de aviso
        if warnings:
            st.warning(
                "⚠️ **Atenção:** Devido a limitações matemáticas ou quantidade de pessoas, a escala precisou flexibilizar algumas regras:\n\n" + 
                "\n".join([f"- {w}" for w in warnings])
            )
            
        if not escala_gerada:
            st.info("Nenhum culto foi identificado no período de datas selecionado para os dias informados.")
        else:
            # Formata os dados para exibição na tabela Streamlit
            colunas_cultos = [f"{dp['dia']} - {dp['periodo']}" for dp in dias_periodo_funcionamento]
            
            dados_tabela = []
            for sem in escala_gerada:
                linha = {
                    "Semana": f"Semana {sem.numero}",
                    "Datas": formatar_intervalo_datas(sem),
                    "Dupla Escalada": " e ".join(sem.dupla)
                }
                for col in colunas_cultos:
                    val = sem.escalacao.get(col, "")
                    if isinstance(val, list):
                        linha[col] = " e ".join(val)
                    else:
                        linha[col] = str(val)
                dados_tabela.append(linha)
                
            # Exibe tabela responsiva com largura total
            st.dataframe(
                dados_tabela,
                use_container_width=True,
                hide_index=True
            )
            
            # Estatísticas rápidas de distribuição de escalas por pessoa (Card de Equilíbrio)
            st.markdown("### 📊 Estatísticas do Sorteio (Transparência)")
            st.caption("Verifique quantas semanas cada voluntária foi escalada neste período:")
            
            # Calcula contagem de semanas
            from core.rules import obter_frequencia_atuacoes
            frequencias = obter_frequencia_atuacoes(escala_gerada, lista_porteiras)
            
            # Cria colunas de métricas
            cols_metrics = st.columns(min(len(lista_porteiras), 6))
            for idx, (nome, qtd) in enumerate(sorted(frequencias.items(), key=lambda x: (-x[1], x[0]))):
                col_idx = idx % len(cols_metrics)
                with cols_metrics[col_idx]:
                    st.metric(
                        label=nome,
                        value=f"{qtd} sem.",
                        delta=f"{(qtd / len(escala_gerada) * 100):.0f}% do tempo" if escala_gerada else None
                    )
            
            # --- SEÇÃO DE EXPORTAÇÃO ---
            st.markdown("---")
            st.subheader("📥 Exportação dos Relatórios")
            st.markdown("Baixe os arquivos finais formatados para compartilhamento ou impressão:")
            
            col_download_xls, col_download_pdf = st.columns(2)
            
            # Geração dos arquivos em cache/memória
            with st.spinner("Preparando downloads..."):
                excel_bytes = gerar_excel_bytes(escala_gerada, dias_periodo_funcionamento)
                pdf_bytes = gerar_pdf_bytes(escala_gerada, dias_periodo_funcionamento)
                
            with col_download_xls:
                st.download_button(
                    label="📥 Baixar Planilha Excel (.xlsx)",
                    data=excel_bytes,
                    file_name=f"escala_porteiras_{data_inicio}_a_{data_fim}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )
                
            with col_download_pdf:
                st.download_button(
                    label="📄 Baixar Relatório PDF (.pdf)",
                    data=pdf_bytes,
                    file_name=f"escala_porteiras_{data_inicio}_a_{data_fim}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                
    except Exception as e:
        st.error(f"Erro ao gerar a escala de rodízio: {e}")
        st.info("Dica: Tente adicionar mais porteiras ou aumentar o período da escala.")
