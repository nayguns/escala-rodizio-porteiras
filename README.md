# ⛪ Gerador de Escala de Rodízio para Porteiras

Esta é uma aplicação modular desenvolvida em **Python** com interface web interativa em **Streamlit** projetada para automatizar, balancear e exportar a escala de rodízio de voluntários (porteiras) em atividades da igreja.

O sistema calcula os sorteios de forma inteligente com base em restrições de regras de negócio configuráveis, garantindo uma distribuição justa de tarefas e evitando repetições excessivas.

---

## 🚀 Funcionalidades

- **Gerenciador de Parâmetros Interativo:** Altere a lista de porteiras, o período de vigência e as datas da escala diretamente pela tela do aplicativo.
- **Persistência em YAML:** Salve as configurações definidas na tela de volta para o arquivo `escala.yaml` com um clique.
- **Responsividade Móvel:** Interface adaptada para celulares (ideal para coordenadores que gerenciam a escala pelo smartphone).
- **Algoritmo Inteligente de Sorteio (Backtracking):** Tenta resolver as escalas atendendo estritamente a todas as regras de negócios de não-repetição e balanceamento.
- **Relaxamento Automático de Restrições:** Caso o número de voluntários disponíveis seja muito pequeno e gere um impasse matemático, o motor afrouxa as restrições de forma inteligente para que a escala seja gerada, emitindo alertas visuais detalhados na tela.
- **Distribuição de Trabalho Justa (Balanceamento):** Garante estatisticamente que os voluntários trabalhem a menor e mais equilibrada quantidade de semanas no mês possível.
- **Exportação Multi-Formato:**
  - **Excel (.xlsx):** Tabela limpa, com formatação institucional de cores, larguras automáticas e linhas zebradas.
  - **PDF Pronto para Impressão:** Relatório formal em folha A4 (Retrato ou Paisagem automático), com cabeçalho, paginação dinâmica e design limpo.

---

## 🛠️ Regras de Negócio Implementadas

1. **Cultos à Noite:** Escalação obrigatória em **duplas**.
2. **Cultos de Manhã:** Escalação **individual**.
3. **Vínculo de Turno:** A pessoa que trabalha no domingo de manhã deve obrigatoriamente fazer parte da dupla escalada para a noite daquela mesma semana.
4. **Unidade Semanal:** O sorteio é semanal (iniciando no Domingo e terminando no Sábado). A mesma dupla e pessoa escalada cobrem os dias de funcionamento daquela semana de escala.
5. **Intervalo de Não Repetição:** A mesma dupla de pessoas não pode atuar junta novamente por pelo menos **4 semanas** (1 mês), a menos que o algoritmo precise relaxar essa regra devido a poucos voluntários.
6. **Limite de Manhãs Consecutivas:** A mesma pessoa não pode cobrir o período da manhã por mais de **4 semanas seguidas** para evitar desgaste.
7. **Equilíbrio Mensal:** O algoritmo busca priorizar no sorteio as pessoas que foram escaladas menos vezes no mês acumulado.
8. **Primeira Semana Forçada:** É possível definir nos parâmetros uma dupla fixa obrigatória para a primeira semana da escala.

---

## 📂 Estrutura de Diretórios

O projeto segue uma arquitetura modular limpa e desacoplada:

```
escala-rodizio-porteiras/
├── escala.yaml                 # Arquivo de configurações e parâmetros padrão (YAML)
├── requirements.txt            # Dependências em Python
├── main.py                     # Wrapper/Atalho para iniciar o servidor do app
├── README.md                   # Esta documentação completa do projeto
├── core/
│   ├── __init__.py             # Inicializador do pacote core
│   ├── models.py               # Definição das classes de dados (Culto, SemanaEscala)
│   ├── rules.py                # Validadores individuais das regras de negócio
│   └── scheduler.py            # Motor do algoritmo (sorteio, backtracking e relaxamento)
├── ui/
│   ├── __init__.py             # Inicializador do pacote ui
│   └── app.py                  # Interface gráfica interativa (Streamlit)
├── utils/
│   ├── __init__.py             # Inicializador do pacote utils
│   ├── excel_generator.py      # Formatador e exportador do arquivo Excel (.xlsx)
│   └── pdf_generator.py        # Formatador e exportador do arquivo PDF (.pdf)
└── tests/
    ├── __init__.py             # Inicializador do pacote de testes
    └── test_scheduler.py       # Testes unitários do motor e regras de negócio (pytest)
```

---

## 💻 Instalação e Configuração

### Pré-requisitos
- **Python 3.10 ou superior** instalado.

### 1. Clonar ou Acessar a Pasta do Repositório
Abra o terminal no diretório do projeto:
```bash
cd c:/git_repo/escala-rodizio-porteiras
```

### 2. Criar e Ativar Ambiente Virtual (Recomendado)
Isso evita conflito de dependências globais na sua máquina:

**No Windows (PowerShell):**
```powershell
py -m venv .venv
```

### 3. Instalar Dependências
Com o virtualenv criado, instale os pacotes necessários:

```powershell
.venv\Scripts\pip install -r requirements.txt
```

---

## 🎮 Como Executar a Aplicação

Para iniciar o servidor web local e abrir a interface gráfica no navegador:

```powershell
.venv\Scripts\python main.py
```
Isso iniciará automaticamente o Streamlit. Caso a página do navegador não abra sozinha, acesse a URL indicada no terminal (geralmente `http://localhost:8501`).

### Utilização em Dispositivos Móveis (Celulares)
Para acessar a aplicação pelo celular dentro da mesma rede Wi-Fi local:
1. Ao rodar `python main.py`, anote a **URL da rede local** mostrada no terminal (ex: `http://192.168.1.15:8501`).
2. Abra o navegador do seu celular e acesse esse endereço IP. A barra lateral com configurações poderá ser acessada e fechada tocando no menu hamburguer no topo esquerdo.

---

## 📝 Personalização via Arquivo (`escala.yaml`)

Caso prefira editar diretamente o arquivo de configuração em texto (em vez de usar a tela), abra o `escala.yaml` no seu editor e edite as chaves:

- `lista_porteiras`: Uma lista com o nome exato dos voluntários ativos.
- `dias_periodo_funcionamento`: Mapeamento de cultos semanais com chaves `dia` (Ex: "Domingo") e `periodo` (Ex: "Manhã" ou "Noite").
- `data_inicio`: Data inicial da escala no formato ISO (`AAAA-MM-DD`).
- `data_fim`: Data final da escala no formato ISO (`AAAA-MM-DD`).
- `escala_primeira_dupla`: Uma lista com 2 nomes de porteiras para atuar na primeira semana.

Ao iniciar o Streamlit, esses valores serão carregados automaticamente.

---

## 🧪 Executando os Testes Automatizados

O projeto contém testes de integridade das regras de sorteio matemáticos. Para executá-los com o `pytest`, rode:

```powershell
.venv\Scripts\python -m pytest tests/
```
Você deverá ver a confirmação de que todos os testes passaram (sucesso na validação de regras normais e na lógica de relaxamento automático de impasses).
