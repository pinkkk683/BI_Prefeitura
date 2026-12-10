import streamlit as st
from core import connect, extract_sql, run_query
from llm import novo_cliente, pergunta_para_sql, explicar

st.set_page_config(page_title="Chat do Orçamento de SP", page_icon="💬", layout="wide")


@st.cache_resource
def _con():
    return connect()


@st.cache_resource
def _cliente():
    return novo_cliente()


EXEMPLOS = [
    "Quanto foi pago em 2024?",
    "Quais órgãos menos executam o orçamento?",
    "Como evoluiu o gasto com Educação desde 2003?",
    "Qual a execução de Investimentos por ano?",
]

st.title("💬 Chat do Orçamento da Prefeitura de SP")
st.caption("Pergunte em português sobre a execução orçamentária (SEPLAN, 2003 a 2026). "
           "Valores nominais; 2026 é parcial. A IA escreve a consulta SQL, o banco calcula o número.")

if "msgs" not in st.session_state:
    st.session_state.msgs = []

with st.sidebar:
    st.subheader("Exemplos")
    for ex in EXEMPLOS:
        if st.button(ex, width="stretch"):
            st.session_state.pendente = ex
    if st.button("Limpar conversa", width="stretch"):
        st.session_state.msgs = []
        st.rerun()

for m in st.session_state.msgs:
    with st.chat_message(m["role"]):
        st.markdown(m["texto"])
        if m.get("sql"):
            with st.expander("Ver SQL e tabela"):
                st.code(m["sql"], language="sql")
                st.dataframe(m["df"], width="stretch")

pergunta = st.chat_input("Ex.: qual órgão tem a menor execução do orçamento?") or st.session_state.pop("pendente", None)

if pergunta:
    with st.chat_message("user"):
        st.markdown(pergunta)
    st.session_state.msgs.append({"role": "user", "texto": pergunta})
    with st.chat_message("assistant"):
        try:
            hist = [{"role": "user" if m["role"] == "user" else "assistant", "content": m.get("sql") and f"```sql\n{m['sql']}\n```" or m["texto"]}
                    for m in st.session_state.msgs[:-1][-6:]]
            bruto = pergunta_para_sql(_cliente(), hist, pergunta)
            sql, motivo = extract_sql(bruto)
            if sql is None:
                texto, df = f"Não consigo responder com estes dados: {motivo}", None
            else:
                df = run_query(_con(), sql)
                texto = explicar(_cliente(), pergunta, sql, df.head(30).to_markdown(index=False))
        except Exception as e:  # SQL inválido, bloqueado ou erro da API
            texto, sql, df = f"Não consegui responder essa. Tente reformular. ({type(e).__name__}: {e})", None, None
        st.markdown(texto)
        if sql is not None and df is not None:
            with st.expander("Ver SQL e tabela"):
                st.code(sql, language="sql")
                st.dataframe(df, width="stretch")
    st.session_state.msgs.append({"role": "assistant", "texto": texto, "sql": sql, "df": df})
