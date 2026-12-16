# ADR-005 — Agente principal com três especialistas por transferência

> **Pergunta que este documento responde:** por que decidimos exatamente assim?

---

## Status

`Accepted`

**Data:** extração do enunciado em 2026-12-16.

---

## Contexto

O enunciado exige um agente principal que distribui o trabalho entre no mínimo dois especialistas, contando como especialista qualquer agente além do principal, qualquer que seja a forma de acioná-lo (`[§Req 1] Um assistente, vários especialistas`). Quantos especialistas criar, o que cada um faz e como cada um é acionado são decisões do autor, que devem estar justificadas no README.

Três domínios aparecem com força no fluxo do avaliador: reservas (listar, criar com e sem taxa, cancelar), visitantes (autorizar) e regulamento (dúvidas). O regulamento não pode entrar nas instruções do agente principal nem no histórico da conversa (`[§Req 5] Garantia 4`), o que já sugere isolá-lo em um especialista com tool própria.

A topologia também afeta a retomada da confirmação: o Runner precisa devolver a resposta ao agente que pediu (`[§Tips] Dicas finais`).

---

## Decisão

Adotamos **um agente principal + três especialistas**, acionados por transferência de controle (`sub_agents` com `transfer_to_agent`):

1. **Principal (`aurora_principal`)** — entende a mensagem, conversa, decide a quem transferir e responde dúvidas gerais. Não possui o regulamento nas instruções nem tools de escrita.
2. **Reservas (`especialista_reservas`)** — tools `listar_minhas_reservas`, `verificar_disponibilidade`, `criar_reserva` (confirmação condicional pela taxa) e `cancelar_reserva` (sem confirmação).
3. **Visitantes (`especialista_visitantes`)** — tools `listar_meus_visitantes` e `autorizar_visitante` (sempre com confirmação).
4. **Regulamento (`especialista_regulamento`)** — tool `consultar_regulamento` que devolve apenas os artigos relevantes à pergunta.

Todas as tools leem o apartamento do `ToolContext.state`, nunca de um argumento.

---

## Alternativas Consideradas

### Um único agente com todas as tools

**O que era:** um só `LlmAgent` com as seis tools e sem especialistas.

**Por que foi descartada:** viola diretamente o requisito de no mínimo dois especialistas (`[§Req 1] Um assistente, vários especialistas`) e empurraria o regulamento para o mesmo contexto das reservas, contrariando a Garantia 4.

**Trade-off:** ganharíamos simplicidade de retomada (sem transferências), ao custo de não atender o critério estrutural mais explícito do enunciado.

---

### Especialistas como `AgentTool` (chamada de função a partir do principal)

**O que era:** o principal chama cada especialista como uma tool, recebendo a resposta e devolvendo ao morador.

**Por que foi descartada:** também conta como especialista (`[§Req 1] Um assistente, vários especialistas`), mas a confirmação pendente nasce dentro de um agente chamado como tool, e a retomada teria de atravessar duas camadas de agente. A transferência direta deixa o agente que pediu a confirmação como autor da sessão no momento da pausa, o que o próprio enunciado associa à retomada correta.

**Trade-off:** ganharíamos um único ponto de resposta ao morador, ao custo de uma retomada mais longa e mais frágil exatamente no mecanismo que o desafio cobra.

---

## Consequências

### Positivas

- Cada especialista tem um contexto pequeno e uma responsabilidade clara.
- O regulamento só entra nos eventos via tool, no artigo consultado.
- A confirmação nasce no especialista que executará a ação, e a resposta volta para ele.

### Negativas

- O principal pode transferir errado ou não transferir; exige instruções explícitas e teste dos fluxos.
- A retomada depende de o Runner escolher o agente correto após a pausa; a topologia precisa ser validada com sessão persistida e após reinício.
- Mais agentes significam mais chamadas ao modelo por turno (custo e cota).

### Trade-off explícito

> Aceitamos **mais chamadas ao modelo e uma retomada dependente da topologia** em troca de **especialistas com contexto isolado e um regulamento que não contamina a conversa**.

---

## Referências

- Fonte: `[§Req 1] Um assistente, vários especialistas`, `[§Req 5] Garantia 4`, `[§Tips] Dicas finais`
- Código existente: `dados/regulamento.md` — os artigos consultados pelo especialista
- Relacionados: [ADR-001](ADR-001-regras-no-codigo.md), [ADR-003](ADR-003-confirmacao-nativa-do-adk.md)
