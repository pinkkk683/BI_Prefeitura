"""Camada de IA. Usa Gemini (plano gratuito) se GEMINI_API_KEY existir; senão, Claude (ANTHROPIC_API_KEY)."""
import os
from core import SCHEMA_PROMPT, ANSWER_PROMPT

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")


class _Gemini:
    def __init__(self):
        from google import genai
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def gerar(self, system: str, msgs: list, max_tokens: int) -> str:
        from google.genai import types
        contents = [
            types.Content(role="user" if m["role"] == "user" else "model", parts=[types.Part(text=m["content"])])
            for m in msgs
        ]
        resp = self.client.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=max_tokens, temperature=0),
        )
        return resp.text or ""


class _Claude:
    def __init__(self):
        import anthropic
        self.client = anthropic.Anthropic()

    def gerar(self, system: str, msgs: list, max_tokens: int) -> str:
        resp = self.client.messages.create(model=CLAUDE_MODEL, max_tokens=max_tokens, system=system, messages=msgs)
        return "".join(b.text for b in resp.content if b.type == "text")


def novo_cliente():
    if os.environ.get("GEMINI_API_KEY"):
        return _Gemini()
    if os.environ.get("ANTHROPIC_API_KEY"):
        return _Claude()
    raise RuntimeError("Defina GEMINI_API_KEY (gratuito) ou ANTHROPIC_API_KEY antes de rodar.")


def pergunta_para_sql(client, historico, pergunta: str) -> str:
    return client.gerar(SCHEMA_PROMPT, [*historico, {"role": "user", "content": pergunta}], 800)


def explicar(client, pergunta: str, sql: str, tabela_md: str) -> str:
    content = f"Pergunta: {pergunta}\n\nSQL:\n{sql}\n\nResultado:\n{tabela_md}"
    return client.gerar(ANSWER_PROMPT, [{"role": "user", "content": content}], 500)