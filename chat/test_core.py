import pytest
from core import connect, validate_sql, extract_sql, run_query

@pytest.fixture(scope="module")
def con():
    return connect()

def test_totais_batem_com_power_bi(con):
    df = run_query(con, "SELECT SUM(Vl_Pago) p, SUM(Vl_Orcado_Atualizado) o, COUNT(*) n FROM fato")
    assert df.n[0] == 149105
    assert round(df.p[0], 2) == 1178629152108.85
    assert round(df.p[0] / df.o[0], 3) == 0.847

def test_pago_2024(con):
    df = run_query(con, "SELECT SUM(Vl_Pago)/1e9 b FROM fato WHERE Cd_Exercicio=2024")
    assert round(df.b[0], 1) == 117.1

def test_dorgao_um_nome_por_orgao(con):
    df = run_query(con, "SELECT COUNT(*) n, COUNT(DISTINCT Cd_Orgao) d FROM dorgao")
    assert df.n[0] == df.d[0] == 99

@pytest.mark.parametrize("sql", [
    "DROP TABLE fato", "SELECT 1; DROP TABLE fato", "DELETE FROM fato",
    "SELECT * FROM read_csv('/etc/passwd')", "COPY fato TO '/tmp/x.csv'",
    "ATTACH 'x.db'", "SET enable_external_access=true", "PRAGMA version",
    "SELECT * FROM glob('/*')", "INSERT INTO fato VALUES (1)",
])
def test_bloqueia_comandos_perigosos(sql):
    with pytest.raises(ValueError):
        validate_sql(sql)

def test_banco_bloqueia_leitura_de_arquivo_mesmo_se_passar_no_filtro(con):
    with pytest.raises(Exception):
        con.execute("SELECT * FROM read_text('/etc/passwd')").fetchall()
    with pytest.raises(Exception):
        con.execute("SET enable_external_access=true")

def test_extract_sql():
    assert extract_sql("```sql\nSELECT 1;\n```")[0] == "SELECT 1"
    assert extract_sql("SEM_SQL: sem dados de população")[0] is None
