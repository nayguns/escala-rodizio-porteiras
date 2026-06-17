# Aplicação: Escala de Rodízio para Porteiras de Igreja

Objetivo desta aplicação é montar uma escala de rodizio de atividade de porteiras em ação voluntárias em Igrejas.
Deve ser feito com base em parâmetros configuráveis, como:

- Numero de porteiras
- Dias da semana que a igreja funciona
- Nome das pessoas que vão atuar como porteiras
- Janela de datas para realizar o rodízio

Neste momento, teremos os parâmetros "fixos" em um arquivo .conf, porém, deve ser agnóstico conforme os parâmetros informados neste arquivo, para que futuramente seja possível alterar os parâmetros sem a necessidade de alterar o código.

### Condições de escalação:
- Para cultos em horários no período da noite, será escalado duplas
- Para cultos em horários no período da manhã, será escalado individual
- Pessoa escalada para o culto do período da manhã, deve ser uma das pessoas escaladas na dupla da semana no período da noite.
- Sorteio será por semana, logo, a dupla escalada se repete nos dias da mesma semana
- Dupla não pode se repetir em pelo menos 4 semanas (1 mês)
- Na formação da dupla, deve-se sortear garantindo que uma mesma pessoa fique a menor quantidade de vezes escalada dentro do mesmo mês. Ou seja, deve buscar equilibrar a quantidade de vezes que cada pessoa é escalada.
- Para escalação da pessoa do período da manhã, deve-se garantir que a mesma não fique escalada no período da manhã por mais de 4 semanas consecutivos.

### Outputs
A aplicação deve ser capaz de:
- Gerar escala de rodízio prévia para validação e possibilidade de nova randomização para validar escalas antes de exportação efetiva.
- Exportar escala para arquivo excel
- Gerar arquivo .pdf para impressão

### Tecnologia
Linguagem utilizada deve ser Python.

### Amostra dos parâmetros
```
lista_porteiras: [
    "Helena", "Margarete", "Marta", "Solange", "Terezinha", "Zildene"
]

dias_periodo_funcionamento: [
    {"dia": "Domingo", "periodo": "Manhã"}, 
    {"dia": "Domingo", "periodo": "Noite"}, 
    {"dia": "Terça", "periodo": "Noite"}
]

data_inicio: 2026-06-21
data_fim: 2026-08-31

escala_primeira_dupla: ["Helena", "Zildene"]
```

### Amostra de output

| Semana | Datas | Dupla Escalada | Domingo - Manhã | Domingo - Noite | Terça - Noite |
| -------- | ----- | ----------- | -------- | ----- | ----------- |
| 1        | 05-07/Abr     | Helena e Marta     | Helena        | Helena e Marta     | Helena e Marta |
| 2        | 12-14/Abr     | Margarete e Solange      | Margarete        | Margarete e Solange     | Margarete e Solange |
| 3        | 19-21/Abr     | Terezinha e Helena     | Terezinha        | Terezinha e Helena     | Terezinha e Helena  |
| 4        | 26-28/Abr     | Marta e Margarete     | Marta        | Marta e Margarete     | Marta e Margarete |
| 5        | 03-05/Mai     | Solange e Terezinha     | Solange        | Solange e Terezinha     | Solange e Terezinha |
| 6        | 10-12/Mai     | Helena e Margarete      | Helena        | Helena e Margarete     | Helena e Margarete |
| 7        | 17-29/Mai     | Marta e Solange     | Solange        | Marta e Solange     | Marta e Solange  |
| 8        | 24-26/Mai     | Terezinha e Helena     | Terezinha        | Terezinha e Helena     | Terezinha e Helena |
| 9        | 31/Mai-02/Jun     | Marta e Margarete     | Margarete        | Marta e Margarete     | Marta e Margarete |
