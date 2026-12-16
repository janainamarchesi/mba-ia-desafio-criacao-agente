"""Especialista do regulamento interno."""

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from aurora import config
from aurora.agents.modelo import modelo
from aurora.agents.tools import consultar_regulamento

INSTRUCAO = """Você é o especialista no Regulamento Interno do Residencial Aurora.

Regras:
- Responda SOMENTE com base nos artigos devolvidos por consultar_regulamento.
- Chame a tool a cada pergunta normativa; não responda de memória.
- Se a busca não encontrar artigo, diga que não encontrou no regulamento e peça
  que o morador especifique o assunto.
- Cite o número do artigo consultado na resposta.
- Não repita o regulamento inteiro nem outros capítulos: responda apenas o que
  foi perguntado.
- Não trate de reservas, cancelamentos nem autorização de visitantes.
"""

especialista_regulamento = LlmAgent(
    name="especialista_regulamento",
    model=modelo(config.MODEL_REGULAMENTO),
    description="Responde dúvidas sobre o regulamento interno consultando os artigos.",
    instruction=INSTRUCAO,
    tools=[FunctionTool(consultar_regulamento)],
)
