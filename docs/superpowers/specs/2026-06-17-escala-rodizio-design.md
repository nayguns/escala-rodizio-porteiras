# Especificação de Design: Escala de Rodízio para Porteiras

Esta especificação detalha o design técnico, a arquitetura e as regras de negócio para o desenvolvimento do sistema de gerenciamento e sorteio da escala de rodízio de porteiras.

---

## 1. Objetivos do Sistema

- **Geração Automática de Escala:** Distribuir voluntários (porteiras) em duplas (noite) e individualmente (manhã) respeitando restrições específicas.
- **Interface Streamlit Interativa:** Permitir que o usuário altere parâmetros diretamente na tela e regere o sorteio em tempo real.
- **Responsividade Mobile:** Garantir que a interface do Streamlit se adapte perfeitamente a telas de celulares, permitindo que os coordenadores editem e visualizem a escala via dispositivos móveis.
- **Resolução de Conflitos:** Relaxar regras de negócio automaticamente se o número de pessoas disponíveis for insuficiente para atender a restrições estritas.
- **Exportação Multi-Formato:** Gerar relatórios limpos e profissionais em Excel (.xlsx) e PDF pronto para impressão.

---

## 2. Arquitetura do Sistema

A aplicação utilizará a **Abordagem Modular** para isolar a lógica matemática dos componentes de interface e infraestrutura.

```
escala-rodizio-porteiras/
├── escala.yaml                 # Arquivo de configuração padrão
├── requirements.txt            # Dependências da aplicação (streamlit, pyyaml, openpyxl, fpdf2)
├── main.py                     # Script de entrada alternativo/CLI
├── core/
│   ├── __init__.py
│   ├── scheduler.py            # Algoritmo de sorteio de escala e relaxamento
│   ├── rules.py                # Validadores de regras de negócio
│   └── models.py               # Estruturas de dados (Config, Escala, Voluntario)
├── ui/
│   ├── __init__.py
│   ├── app.py                  # Interface Web do Streamlit
│   └── components.py           # Elementos visuais reutilizáveis
└── utils/
    ├── __init__.py
    ├── pdf_generator.py        # Geração de PDF via fpdf2
    └── excel_generator.py      # Geração de planilha via pandas/openpyxl
```

### Divisão de Responsabilidades
- **`core/scheduler.py`**: Recebe os parâmetros de entrada e executa o sorteio de forma agnóstica de interface. Retorna a escala montada ou gera alertas se alguma regra foi relaxada.
- **`ui/app.py`**: Controla o estado da interface Streamlit. Exibe formulários, tabelas e botões. Repassa dados para o `core` e aciona os `utils` para exportação.
- **`utils/`**: Modulos utilitários que pegam a escala gerada (uma lista de dicionários ou objetos Python) e formatam em bytes ou arquivos para download.

---

## 3. Modelo de Dados e Configuração (`escala.yaml`)

O arquivo de configuração padrão utilizará o formato YAML e terá a seguinte estrutura:

```yaml
lista_porteiras:
  - "Helena"
  - "Margarete"
  - "Marta"
  - "Solange"
  - "Terezinha"
  - "Zildene"

dias_periodo_funcionamento:
  - dia: "Domingo"
    periodo: "Manhã" # Individual
  - dia: "Domingo"
    periodo: "Noite" # Dupla
  - dia: "Terça"
    periodo: "Noite" # Dupla

data_inicio: "2026-06-21"
data_fim: "2026-08-31"

escala_primeira_dupla:
  - "Helena"
  - "Zildene"
```

---

## 4. Algoritmo de Escala e Regras de Negócio

### 4.1 Definições Temporais
- A escala é gerada em base semanal.
- Uma "Semana" inicia no **Domingo** e vai até o **Sábado** seguinte.
- Todos os cultos ocorridos nesse intervalo pertencem à mesma semana de escala e compartilham a mesma dupla (noite) e o mesmo selecionado individual (manhã).

### 4.2 Condições de Escalação (Estritas)
1. **Período da Noite:** Exige sempre escalação em **duplas**.
2. **Período da Manhã:** Exige escalação **individual**.
3. **Vínculo da Manhã:** A pessoa escalada para a manhã de uma semana deve ser obrigatoriamente um dos membros da dupla escalada para a noite daquela mesma semana.
4. **Repetição da Dupla:** A mesma dupla (os dois juntos) não pode se repetir por um intervalo mínimo de **4 semanas** (28 dias).
5. **Equilíbrio (Distribuição Justa):** O algoritmo deve balancear a escala para que a quantidade de semanas em que cada voluntário é escalado no mês seja o mais uniforme possível.
6. **Limite de Manhãs Consecutivas:** A mesma pessoa não pode ser escalada para o culto da manhã por mais de **4 semanas consecutivas**.
7. **Primeira Dupla:** A primeira semana do sorteio deve utilizar obrigatoriamente os integrantes listados em `escala_primeira_dupla`.

### 4.3 Mecanismo de Sorteio e Backtracking
O gerador fará tentativas de preenchimento semana a semana:
1. Agrupa os cultos do período selecionado por semanas (Domingo a Sábado).
2. Para a primeira semana, define a dupla como `escala_primeira_dupla`. Escolhe um deles para a manhã, priorizando quem tem menor histórico ou aleatoriamente.
3. Para cada semana subsequente ($W_i$):
   - Determina as duplas candidatas elegíveis (qualquer combinação de duas pessoas da `lista_porteiras` que não repita uma dupla escalada nas últimas 4 semanas e minimize o desvio padrão de atuações mensais dos voluntários).
   - Para cada dupla candidata, seleciona um membro elegível para a manhã (que não viole o limite de 4 manhãs consecutivas).
   - Se encontrar uma combinação válida, segue para a próxima semana ($W_{i+1}$).
   - Se nenhuma combinação for válida, executa *backtracking* (retrocede e tenta outra opção na semana anterior).

### 4.4 Relaxamento Automático de Regras
Caso o algoritmo falhe após $N$ tentativas completas (impasse matemático), ele entrará em modo de relaxamento progressivo das regras, registrando avisos:
1. **Relaxamento 1:** Reduz o intervalo de não repetição de duplas de 4 semanas para 3 semanas.
2. **Relaxamento 2:** Reduz o intervalo de não repetição de duplas de 3 semanas para 2 semanas.
3. **Relaxamento 3:** Aumenta o limite de manhãs consecutivas de 4 semanas para 5 semanas.
4. **Relaxamento 4:** Permite qualquer dupla que não tenha trabalhado junta na semana imediatamente anterior (não repetição = 1 semana).

Cada relaxamento aplicado será retornado pelo `core/scheduler.py` em uma lista de strings de aviso (`warnings`) para ser apresentada na interface do usuário.

---

## 5. Interface de Usuário (Streamlit)

A UI será desenvolvida em `ui/app.py` seguindo os conceitos modernos e responsivos.

### 5.1 Responsividade para Celulares
Para garantir o uso eficiente em telas de smartphones:
- **Uso do Menu Lateral Nativo (`st.sidebar`):** O Streamlit recolhe automaticamente a barra lateral em telas menores, liberando espaço de tela e abrindo por meio de um menu sanduíche.
- **Tabelas Responsivas:** O preview da escala utilizará `st.dataframe` com largura total (`use_container_width=True`) ou renderização HTML customizada com rolagem horizontal automática para evitar quebra de layout.
- **Botões Grandes e Espaçamento:** Elementos de toque terão tamanho mínimo adequado para dedos (touch-friendly) e espaçamento limpo via CSS injetado de forma sutil.

### 5.2 Fluxo de Interação
1. Ao carregar, a aplicação lê `escala.yaml` e popula a barra lateral.
2. O usuário pode modificar as datas, incluir/remover porteiras na lista e definir a primeira dupla obrigatória.
3. Ao clicar em **"🔄 Regerar Escala"**, o backend é acionado e a tabela é exibida imediatamente.
4. Se o algoritmo precisou relaxar alguma regra, um `st.warning` explicativo aparece no topo da tabela.
5. Botões de download permitem baixar os arquivos gerados instantaneamente.
6. O botão **"Salvar Configuração no YAML"** grava as edições atuais do painel de volta ao arquivo `escala.yaml` para persistir os novos padrões.

---

## 6. Geração de Relatórios (Outputs)

### 6.1 Planilha Excel (.xlsx)
- Gerado via `openpyxl` e `pandas`.
- Tabela formatada com cabeçalho em azul escuro, texto branco e bordas finas.
- Linhas zebradas (alternando cinza claro e branco) para leitura confortável.
- Ajuste automático da largura das colunas.

### 6.2 Relatório PDF
- Gerado via `fpdf2` em tamanho A4 (Retrato).
- Layout limpo contendo cabeçalho institucional (Título, Período e data de geração).
- Tabela centralizada contendo as colunas de Semana, Datas, Dupla e Cultos específicos.
- Rodapé com numeração de páginas ("Página X de Y").
- Uso de fonte sans-serif clássica (Arial ou Helvetica) com contraste correto.

---

## 7. Plano de Verificação e Testes

### 7.1 Testes Unitários (`pytest`)
Serão criados testes para o `core/scheduler.py` e `core/rules.py`:
- Teste com dados padrão (garantir sucesso sem relaxamento).
- Teste com quantidade de pessoas reduzida (garantir acionamento do relaxamento e emissão de avisos).
- Teste de validade das restrições (varrer a escala gerada e checar se alguma regra estrita foi desrespeitada).

### 7.2 Verificação Visual e Funcional
- Execução local do Streamlit e teste do comportamento responsivo nas ferramentas de desenvolvedor do navegador (emulação de iPhone e Android).
- Validação visual dos arquivos Excel e PDF gerados para garantir que não haja cortes de texto ou formatação inadequada.
