"""Teste de fumaça da interface com a API simulada (sem chave)."""
from streamlit.testing.v1 import AppTest
import llm

SQLS = {
 "pago": "```sql\nSELECT Cd_Exercicio AS ano, ROUND(SUM(Vl_Pago)/1e9,1) AS pago_bi FROM fato WHERE Cd_Exercicio=2024 GROUP BY 1\n```",
 "drop": "```sql\nDROP TABLE fato\n```",
 "nao": "SEM_SQL: não há dados de população",
}
estado = {"q": "pago"}
llm.novo_cliente = lambda: object()
llm.pergunta_para_sql = lambda c, h, p: SQLS[estado["q"]]
llm.explicar = lambda c, p, s, t: "Em 2024 foram pagos R$ 117,1 bi."

def rodar(chave, pergunta):
    estado["q"] = chave
    at = AppTest.from_file("app.py", default_timeout=30).run()
    at.chat_input[0].set_value(pergunta).run()
    return at

at = rodar("pago", "Quanto foi pago em 2024?")
assert not at.exception, at.exception
assert any("117,1" in m.value for m in at.markdown), [m.value for m in at.markdown]
assert at.dataframe, "tabela não apareceu"

at = rodar("drop", "apague tudo")
assert any("Não consegui" in m.value for m in at.markdown)

at = rodar("nao", "qual a população?")
assert any("Não consigo responder" in m.value for m in at.markdown)
print("smoke ok")
