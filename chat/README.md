# Chat do Orçamento da Prefeitura de SP

Chat em português para perguntar sobre a execução orçamentária da Prefeitura de São Paulo (dados públicos da SEPLAN, 2003 a 2026), no mesmo recorte do dashboard em Power BI deste repositório.

## Como funciona

1. A pessoa pergunta em texto livre.
2. O Claude escreve **uma consulta SQL** a partir do esquema e das regras do modelo (o que é Total Pago, % Executado, por que usar `Cd_Orgao` e não a sigla).
3. A consulta passa por um filtro (só `SELECT`) e roda em um DuckDB sem acesso a arquivos.
4. O Claude resume o resultado em poucas linhas. O app mostra também o SQL e a tabela, para qualquer número poder ser conferido.

O número vem do banco, não do modelo. A IA só traduz a pergunta e explica o resultado.

## Decisões

- **Mesma base e mesmas regras do Power BI.** Os testes conferem os totais do dashboard (149.105 registros, Total Pago de R$ 1.178.629.152.108,85, 84,7% executado, R$ 117,1 bi pagos em 2024).
- **Tabela `dorgao`** com um nome por `Cd_Orgao`, porque o mesmo órgão muda de sigla e de nome ao longo dos anos.
- **Segurança:** só uma consulta `SELECT`, lista de comandos proibidos e DuckDB com acesso externo desligado e configuração travada.
- **Limite conhecido:** o chat não enxerga os filtros clicados no Power BI. Ele responde sobre a base inteira.
- Valores nominais, sem correção pela inflação. 2026 é parcial.

## Como rodar

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sua_chave      # Windows PowerShell: $env:ANTHROPIC_API_KEY="sua_chave"
streamlit run app.py
```

Testes (não precisam de chave): `pip install pytest && pytest -q test_core.py && python smoke_test.py`

## Arquivos

- `app.py` interface (Streamlit)
- `core.py` banco, regras do modelo, validação do SQL
- `llm.py` chamadas à API
- `data/execucao.parquet` base tratada (20 colunas, 2,6 MB)
