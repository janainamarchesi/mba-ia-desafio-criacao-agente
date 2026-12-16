# ADR-007 — FastAPI com um `Runner` ADK assíncrono por processo

> **Pergunta que este documento responde:** por que decidimos exatamente assim?

---

## Status

`Accepted`

**Data:** extração do enunciado em 2026-12-16.

---

## Contexto

O contrato da API é assíncrono por natureza: criar sessão, enviar mensagem, responder confirmação, ler eventos. Cada chamada ao `Runner` é um gerador assíncrono que produz eventos; a confirmação precisa ser enviada como `new_message` em outra invocação sobre a mesma sessão. O enunciado deixa o framework web livre e diz que o curso usa FastAPI.

O runtime do ADK precisa ser único e durável pelo processo: criar um `Runner` por requisição perderia o vínculo entre a sessão e o agente que pausou, além de abrir conexões repetidas ao banco de sessões.

---

## Decisão

Adotamos **FastAPI + Uvicorn**, com um único `Runner` (e um único `App` resumível) criado no `lifespan` da aplicação e reaproveitado por todas as requisições.

- As rotas são `async def` e consomem `runner.run_async(...)` até o fim do gerador antes de responder.
- Endpoints:
  - `POST /sessoes`
  - `POST /sessoes/{session_id}/mensagens`
  - `POST /sessoes/{session_id}/confirmacoes`
  - `GET /sessoes/{session_id}/eventos`
  - `GET /apartamentos/{apartamento}/reservas`
  - `GET /apartamentos/{apartamento}/visitantes`
- Os modelos de request/response são Pydantic, mas o JSON segue exatamente o contrato do enunciado.
- O processo é iniciado por `uv run python -m aurora.api` na porta 8000.

---

## Alternativas Consideradas

### FastAPI com `Runner` por requisição

**O que era:** instanciar `Runner` e `App` dentro de cada endpoint, sempre com o mesmo serviço de sessão.

**Por que foi descartada:** o custo de construir o runtime a cada chamada é desnecessário, e o vínculo de resumibilidade fica dependente de o `App` ser equivalente entre chamadas. Um único runtime elimina uma variável na retomada da confirmação.

**Trade-off:** ganharíamos isolamento entre requisições, ao custo de repetir inicialização e de introduzir uma diferença entre a invocação que pausou e a que retoma.

---

### Flask ou FastAPI síncrono com `asyncio.run` por request

**O que era:** endpoints síncronos que executam o gerador assíncrono com `asyncio.run`.

**Por que foi descartada:** rodar um loop novo por requisição quebra o cliente assíncrono do SQLAlchemy/aiosqlite usado pelo serviço de sessão e dificulta o tratamento de duas aprovações concorrentes no mesmo processo.

**Trade-off:** ganharíamos familiaridade do framework, ao custo de um bug de loop de eventos exatamente no caminho de concorrência que a Garantia 5 mede.

---

## Consequências

### Positivas

- Um runtime, um serviço de sessão, um comportamento de retomada previsível.
- As rotas de verificação leem o banco diretamente, sem passar pelo modelo (`[§Req 7] A API`).
- Substituir o framework depois é barato: a lógica de domínio não conhece HTTP.

### Negativas

- Um processo único determina a concorrência máxima; não há escala horizontal.
- O `lifespan` precisa criar o schema e o seed com cuidado para não correr com o comando de restauração.
- Erros do modelo (cota, timeout) viram 5xx da API; a rota não tem fallback textual.

### Trade-off explícito

> Aceitamos **processo único e acoplamento ao ciclo de vida do FastAPI** em troca de **um runtime ADK único e uma retomada sem variáveis escondidas**.

---

## Referências

- Fonte: `[§Req 7] A API`, `[§Tech] Tecnologias e restrições`, `[§API] Contrato da API`
- Código existente: `dados/apartamentos.json` — validação do `apartamento` recebido em `POST /sessoes`
- Relacionados: [ADR-003](ADR-003-confirmacao-nativa-do-adk.md), [ADR-004](ADR-004-sessoes-em-sqlite.md)
