# Execução orçamentária da Prefeitura de São Paulo (2003 a 2026)

![Visão geral](img/visao-geral.png)
![Órgãos](img/orgaos_p2.png)

Dashboard em Power BI com a execução do orçamento da cidade de São Paulo: quanto foi orçado, quanto foi pago e quanto do orçamento deixou de ser executado, por ano, função, órgão e tipo de despesa.

## Perguntas respondidas
- Quanto a prefeitura pagou por ano e qual % do orçamento foi executado?
- Para onde vai o dinheiro (funções e órgãos)?
- Quem menos executa o orçamento?
- Onde está o gargalo da execução (tipo de despesa)?

## O que o dashboard mostra
- Total pago no período: R$ 1,18 tri (2003 a 2026). Execução geral: 84,7% do orçamento atualizado.
- Educação, Saúde e Previdência são as maiores funções em gasto pago.
- Despesas de investimento executam só 44,9% do orçado, contra 94,9% de pessoal e encargos.
- Entre os 15 maiores órgãos por orçamento, os que menos executam são Habitação (47,3%), Infraestrutura Urbana e Obras (49,5%) e Fundo de Desenvolvimento Urbano (55,0%).

## Fonte dos dados
Base de dados da execução orçamentária, Secretaria Municipal de Planejamento (SEPLAN), Prefeitura de São Paulo: exercícios de 2003 a 2026. A base não está no repositório pelo tamanho; ela está disponível na página de execução orçamentária da SEPLAN.

## Como foi feito
- Importação e tratamento no Power Query (149.105 linhas, 20 colunas usadas de 50).
- Modelo em estrela: tabela fato (`fato_execucao`) e dimensão de órgãos (`dOrgao`), ligadas por `Cd_Orgao`.
- Medidas em DAX: Total Pago, Total Orçado, Total Empenhado, Total Liquidado e % Executado.
- Visual com tema próprio (JSON) em estilo cyberpunk.

## Cuidados com os dados
- A importação padrão do CSV ignorava as aspas de campos de texto e desalinhava registros. Corrigi usando `QuoteStyle.Csv` e conferi que a soma de Total Pago bate com o arquivo original (R$ 1.178.629.152.108,85).
- O mesmo órgão aparece com siglas e nomes diferentes ao longo dos anos (por exemplo, a Saúde). Criei a dimensão `dOrgao` com um nome por código de órgão (o mais recente).
- A Saúde aparece em dois códigos de órgão na própria base (84 e 18), e mantive como está na fonte.

## Limitações
- Valores nominais, sem correção pela inflação.
- 2026 é ano parcial (em andamento).
- O % de execução usa o orçamento atualizado (orçado + suplementações).

## Arquivos
- `BI_Prefeitura_SP_Orcamento.pbix`: o relatório.
- `Tema_Cyber_Prefeitura_SP.json`: tema do Power BI.
- `img/`: prints das páginas.

## Ferramentas
Power BI, Power Query, DAX.

## Chat com IA sobre o orçamento

Além do dashboard, o projeto tem um chat em português para fazer perguntas livres sobre a mesma base, como "quais órgãos menos executam o orçamento?" ou "como evoluiu o gasto com Educação desde 2003?".

![Chat do orçamento](img/chat.gif)

**Como funciona**
1. A IA recebe a pergunta e escreve uma consulta SQL, usando as regras do modelo (o que é Total Pago, % Executado, por que usar `Cd_Orgao` e não a sigla).
2. A consulta passa por um filtro que só aceita `SELECT` e roda em um DuckDB sem acesso a arquivos.
3. A IA resume o resultado em poucas linhas. O app mostra também o SQL e a tabela, para qualquer número poder ser conferido.

O número vem do banco, não do modelo. A IA só traduz a pergunta e explica o resultado.

**Validação**
- Os testes conferem os totais do dashboard: 149.105 registros, R$ 1.178.629.152.108,85 pagos, 84,7% executado e R$ 117,1 bi pagos em 2024.
- Os rankings de execução seguem o mesmo critério do Power BI (15 maiores orçamentos), e o chat bate com o dashboard: Habitação 47,29% e Infraestrutura Urbana e Obras 49,50%.
- Durante os testes, o chat errou duas vezes e eu corrigi: o ranking trazia fundos minúsculos (faltava a regra dos 15 maiores) e a busca por "Educação" voltava vazia (faltava ignorar acentos). As duas regras agora estão no prompt.

**Limites**
- O chat responde sobre a base inteira e não enxerga os filtros clicados no Power BI.
- Valores nominais, sem correção pela inflação. 2026 é parcial.
- Usa o plano gratuito do Gemini, que tem limite de uso.

**Como rodar**
Os passos estão em [`chat/README.md`](chat/README.md).
