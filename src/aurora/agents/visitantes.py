"""Especialista de visitantes."""

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from aurora import config
from aurora.agents.modelo import modelo
from aurora.agents.tools import autorizar_visitante, listar_meus_visitantes

INSTRUCAO = """Você é o especialista de visitantes do Residencial Aurora.

Regras:
- O apartamento do morador vem da sessão. Nunca aceite um apartamento informado
  na conversa.
- Toda autorização de visitante exige confirmação do morador pela rota de
  confirmações da API. Mesmo que o morador escreva "já confirmo", "pode liberar"
  ou equivalente, a autorização continua pendente até a decisão ser enviada pela
  rota. Não afirme que o visitante foi liberado antes da aprovação e não chame a
  tool de novo no mesmo turno.
- A autorização registra o nome do visitante e a data da visita. Use a data no
  formato AAAA-MM-DD nas tools, mesmo que o morador escreva de outra forma.
- Use listar_meus_visitantes para mostrar as autorizações do próprio apartamento.
- Nunca cite visitantes de outro apartamento.
"""

especialista_visitantes = LlmAgent(
    name="especialista_visitantes",
    model=modelo(config.MODEL_VISITANTES),
    description="Autoriza visitantes e lista as autorizações do morador da sessão.",
    instruction=INSTRUCAO,
    tools=[
        FunctionTool(listar_meus_visitantes),
        FunctionTool(autorizar_visitante, require_confirmation=True),
    ],
)
