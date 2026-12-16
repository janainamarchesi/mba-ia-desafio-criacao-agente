# Consolidated review — pacote de design docs do assistente Aurora

## Resumo

🔴 7 · 🟡 15 · 🟢 4

Revisores: `comprehension` (PRD), `impl-readiness` (FDD/RFC/ADR-003), `provenance` (TRACKER × ENUNCIADO).
Não executados: `design` e `structural`.

## 🔴 Bloqueadores

### B1 — [comprehension] As cinco garantias nunca são enumeradas
O PRD cita "as cinco garantias" sem listá-las; um leitor sem o enunciado não sabe quais são.
**Classificação:** PROPOSE FIX — enumeração com localizador.

### B2 — [comprehension] "Cobrança" é um artefato sem definição
A taxa "gera cobrança", mas não há entidade, campo ou rota. Pagamento está fora de escopo.
**Classificação:** PROPOSE FIX — definir cobrança como campo `valor_cobranca` na reserva, sem entidade de pagamento.

### B3 — [comprehension] 503 e 200 para o mesmo cenário de disputa
§7 prevê 503 no `busy_timeout`; RF-18/F08 exigem 200 na disputa.
**Classificação:** PROPOSE FIX — o 503 é exceção de infraestrutura (lock além de 5 s), não o desfecho normal da corrida.

### B4 — [impl-readiness] Corpo JSON dos erros não especificado
**Classificação:** PROPOSE FIX — schema único `{"erro": {"codigo", "mensagem", "invocation_id"}}`.

### B5 — [impl-readiness] Modelo Gemini e timeout não decididos
**Classificação:** PROPOSE FIX — default `gemini-2.5-flash` por variável de ambiente; timeout no cliente do modelo (60 s).

### B6 — [impl-readiness] Cancelamento não tem fluxo
Só aparece como código de erro.
**Classificação:** PROPOSE FIX — fluxo 4.8, tool `cancelar_reserva(area, data)`, sem confirmação.

### B7 — [provenance] Derivações apresentadas como fonte
NFR-10 ("em disco"), ADR-002 ("SQLite"), ADR-005 ("três especialistas"), ADR-006 ("índice único"), RISK-2 ("cota"), FDD-4.1 ("apartamento validado").
**Classificação:** PROPOSE FIX — resumos alinhados ao que a fonte diz; mecanismo movido para o apêndice de derivações.

## 🟡 Maiores

### M1 — [comprehension] Testes fora de escopo × critério de saída
**PROPOSE FIX** — declarar que testes são prova local, não entregável avaliado.

### M2 — [comprehension] Número de especialistas 2 vs 3
**PROPOSE FIX** — fonte exige mínimo 2; a entrega tem 3, declarado como escolha.

### M3 — [comprehension] Quem aprova a confirmação
**PROPOSE FIX** — o próprio morador solicitante; não há aprovação de terceiro.

### M4 — [comprehension] Os 15 passos não estão listados
**PROPOSE FIX** — link para `docs/sources/ENUNCIADO.md`, localizadores `§Flow 1..15`.

### M5 — [comprehension] Fixtures não definidas
**PROPOSE FIX** — apontar `dados/reservas.json` e `dados/visitantes.json`.

### M6 — [comprehension] "No máximo quatro chamadas" sem suporte
**PROPOSE FIX** — reclassificar como orçamento de projeto, não número da fonte.

### M7 — [comprehension] Apartamento inexistente com três respostas
**PROPOSE FIX** — 422 na criação, 404 nas leituras.

### M8 — [comprehension] Status `Approved` sem evidência
**PROPOSE FIX** — referenciar este relatório e a data.

### M9 — [readiness] Nova mensagem com pendência
**PROPOSE FIX** — a mensagem é processada normalmente e a pendência continua listada; nada executa sem decisão.

### M10 — [readiness] Aprovações concorrentes do mesmo id
**PROPOSE FIX** — lock `asyncio` por sessão na API; a segunda recebe 409.

### M11 — [readiness] Dois formatos de conflito
**PROPOSE FIX** — shape canônico `{"status": "conflito", "codigo": "AURORA_CONFLITO_AGENDA"}`.

### M12 — [readiness] Regulamento sem algoritmo nem limiar
**PROPOSE FIX** — tokens ≥3, limiar 1, top 2 artigos, `{"encontrado": false}` quando zero.

### M13 — [readiness] "Nada é gravado" em 503
**PROPOSE FIX** — "nenhum efeito de domínio"; o evento do usuário pode permanecer na sessão.

### M14 — [readiness] Serialização de eventos indefinida
**PROPOSE FIX** — `model_dump(mode="json")`; function calls e respostas preservados.

### M15 — [readiness] Versões de dependências e comando de restauração
**PROPOSE FIX** — versões de `uv.lock` e `uv run python -m aurora.restore`.

## 🟢 Menores

### N1 — [provenance] RF-01 generaliza o 404
**PROPOSE FIX** — resumo restrito às rotas com `{session_id}`.

### N2 — [readiness] 10 tentativas de código sem desfecho
**PROPOSE FIX** — erro `AURORA_CODIGO_INDISPONIVEL` e 503.

### N3 — [readiness] Seed de visitantes condicionado a reservas
**PROPOSE FIX** — seed por marcador `meta.seed_v1`, não por tabela vazia.

### N4 — [readiness] Validação de área antes do predicado de confirmação
**PROPOSE FIX** — validar na tool; o predicado trata área desconhecida como "sem confirmação" e a tool responde o erro.

## Contestados

### C1 — [comprehension] "Autenticação fora de escopo enfraquece o isolamento"
**CONTESTADO.** O enunciado define o apartamento da criação como o morador autenticado (`[§Out] Fora de escopo`). O modelo de ameaça é: dentro da sessão, nada do texto muda a identidade. Criar sessão para outro apartamento é o ato de autenticação, deliberadamente fora de escopo.

### C2 — [comprehension] "Cenário 1 sugere aprovação por terceiro"
**CONTESTADO.** "Aprovação pela rota de confirmações" é o morador respondendo `confirmado: true`; não há entidade síndica na rota.

## Traceability

| Achado | Revisor(es) |
|---|---|
| B1–B3, M1–M8 | comprehension |
| B4–B6, M9–M15, N2–N4 | impl-readiness |
| B7, N1 | provenance |
| C1, C2 | comprehension (contestados) |
