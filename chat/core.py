"""Núcleo do chat: banco em memória, validação do SQL e prompts."""
import os
import re
import duckdb

PARQUET = os.path.join(os.path.dirname(__file__), "data", "execucao.parquet")

SCHEMA_PROMPT = """Você responde perguntas em português sobre a execução orçamentária da Prefeitura de São Paulo (dados públicos da SEPLAN, 2003 a 2026).
Você escreve UMA consulta SQL (dialeto DuckDB) e nada além dela.

TABELAS
fato(Cd_Exercicio INT, Administracao, Cd_Orgao, Sigla_Orgao, Ds_Orgao, Cd_Unidade, Ds_Unidade,
     Cd_Funcao, Ds_Funcao, Cd_SubFuncao, Ds_SubFuncao, Cd_Programa, Ds_Programa,
     Ds_Categoria, Ds_Grupo, Ds_Fonte,
     Vl_Orcado_Ano, Vl_Orcado_Atualizado, Vl_EmpenhadoLiquido, Vl_Liquidado, Vl_Pago)  -- valores em reais, DOUBLE
dorgao(Cd_Orgao, Sigla_Orgao, Ds_Orgao)  -- um nome por órgão (o mais recente), ligue por Cd_Orgao

REGRAS DO MODELO
- Cd_Exercicio é o ano. Os dados de 2026 são parciais (ano em andamento).
- Valores são nominais, sem correção pela inflação.
- Total Pago = SUM(Vl_Pago). Total Orçado = SUM(Vl_Orcado_Atualizado) (use Vl_Orcado_Ano só se pedirem o orçamento inicial).
- % Executado = SUM(Vl_Pago) / SUM(Vl_Orcado_Atualizado). Use NULLIF no denominador.
- O mesmo órgão muda de sigla e nome ao longo dos anos. Para ranquear ou nomear órgãos, agrupe por Cd_Orgao e pegue o nome em dorgao.
- Ranking de execução por órgão ("quais órgãos menos executam"): considere só os 15 órgãos de maior Total Orçado (SUM(Vl_Orcado_Atualizado) em todos os anos), como no dashboard, e ordene esses 15 por % Executado crescente. Fundos minúsculos distorcem o ranking. Só ranqueie todos os órgãos se o usuário pedir. Mostre % Executado já multiplicado por 100 e arredondado em 2 casas.
- Ds_Grupo é o tipo de despesa. Valores: OUTRAS DESPESAS CORRENTES, INVESTIMENTOS, PESSOAL E ENCARGOS SOCIAIS, INVERSOES FINANCEIRAS, JUROS E ENCARGOS DA DIVIDA, AMORTIZACAO DA DIVIDA, RESERVA DE CONTINGENCIA.
- Ds_Categoria: Despesas Correntes, Despesas de Capital, Reserva Contingencia. Administracao: Direta, Indireta, Legislativo.
- Ds_Grupo está em maiúsculas e sem acento. Os demais textos (Ds_Orgao, Ds_Funcao, Ds_Programa...) têm acento e caixa mista. Para filtrar por nome, aplique strip_accents() nos DOIS lados: strip_accents(Ds_Funcao) ILIKE '%' || strip_accents('educação') || '%'.
- Valores de Ds_Funcao: Urbanismo, Educação, Saúde, Cultura, Assistência Social, Administração, Direitos da Cidadania, Desporto e Lazer, Habitação, Saneamento, Transporte, Gestão Ambiental, Legislativa, Segurança Pública, Trabalho, Previdência Social, Judiciária, Comércio e Serviços, Encargos Especiais, Agricultura, Comunicações, Relações Exteriores, Defesa Nacional, Indústria, Ciência e Tecnologia, Essencial à Justiça, Reserva de Contingência, Energia.

FORMATO DA RESPOSTA
- Só um bloco ```sql ... ``` com um único SELECT (ou WITH ... SELECT). Sem comentários.
- Sempre dê apelidos claros às colunas e limite a 50 linhas (LIMIT) quando for lista.
- Se a pergunta não puder ser respondida com esses dados (ex.: dados fora de 2003-2026, população, metas, motivos), responda apenas: SEM_SQL: <motivo curto>.
"""

ANSWER_PROMPT = """Você explica o resultado de uma consulta sobre o orçamento da Prefeitura de São Paulo.
Responda em português do Brasil, direto e curto (até 5 linhas). Use somente os números do resultado, sem inventar.
Escreva valores em reais com separador brasileiro; para valores grandes use bilhões ou milhões (ex.: R$ 117,1 bi).
Só afirme tendência (cresceu, caiu, continuamente, sempre) se a tabela inteira confirmar; se houver ano fora do padrão, cite-o. Lembre, quando fizer sentido, que valores são nominais e que 2026 é parcial. Se o resultado vier vazio, diga isso."""

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|create|alter|attach|detach|copy|export|import|install|load|pragma|call|set|"
    r"read_\w+|glob|write_\w+|parquet_scan|sniff_csv|getenv|current_setting|duckdb_\w+|pg_\w+)\b",
    re.IGNORECASE,
)


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE TABLE fato AS SELECT * FROM read_parquet('{PARQUET}')")
    con.execute(
        """CREATE VIEW dorgao AS
           SELECT Cd_Orgao, Sigla_Orgao, Ds_Orgao FROM (
             SELECT Cd_Orgao, Sigla_Orgao, Ds_Orgao,
                    ROW_NUMBER() OVER (PARTITION BY Cd_Orgao ORDER BY Cd_Exercicio DESC, Ds_Orgao) AS rn
             FROM fato) WHERE rn = 1"""
    )
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")
    return con


def extract_sql(text: str):
    """Devolve (sql, motivo). Se o modelo recusou, sql é None."""
    if text.strip().upper().startswith("SEM_SQL"):
        return None, text.split(":", 1)[-1].strip()
    m = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    sql = (m.group(1) if m else text).strip().rstrip(";").strip()
    return sql, None


def validate_sql(sql: str) -> str:
    """Aceita só uma consulta de leitura. Levanta ValueError se não for."""
    s = re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.DOTALL).strip().rstrip(";").strip()
    if ";" in s:
        raise ValueError("Só uma consulta por vez.")
    if not re.match(r"^(select|with)\b", s, re.IGNORECASE):
        raise ValueError("Só consultas SELECT são permitidas.")
    bad = _FORBIDDEN.search(s)
    if bad:
        raise ValueError(f"Comando não permitido: {bad.group(0)}")
    return s


def run_query(con, sql: str, max_rows: int = 200):
    s = validate_sql(sql)
    df = con.execute(s).fetchdf()
    return df.head(max_rows)
