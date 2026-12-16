# Contract: confirmação de cobrança e liberação de acesso

> **Spec**: `specs/F07-confirmacao/SPEC.md`
> **Plan**: `specs/F07-confirmacao/PLAN.md`

---

## Prerequisites

### Running services

- API em `http://localhost:8000`, iniciada por `uv run python -m aurora.api`.

### Persistent state

- Sessão criada por `POST /sessoes` com `apartamento` existente em `dados/apartamentos.json`.
- Estado inicial de `dados/` restaurado por `uv run python -m aurora.restore`.

### Static inputs

- `dados/areas.json` — `salao-de-festas` taxa 150.0; `quadra` taxa 0.
- `dados/reservas.json`, `dados/visitantes.json`.

### Configuration

- `GOOGLE_API_KEY` disponível para os fluxos que chamam o modelo.

### External dependencies

- Modelo Gemini: real nos testes manuais; falso (`ModeloFalso`) nos testes determinísticos do Runner.

---

## Quality Gates

- **G0 Spec** — `specs/F07-confirmacao/SPEC.md` existe, vinculado a `TICKET-F07`, com review consolidado
- **G1 Static** — `uv run python -m compileall src` — exit 0
- **G2 Unit tests** — `uv run python -m pytest -q` — 0 falhas
- **G3 Behavior verification** — entradas do §8 da spec — todo critério PASS com evidência
- **G4 Review** — review de código + padrões do repositório — achados resolvidos
- **G5 Changelog + MR** — commit registrado — PR aberto, **sem merge**

---

## Coverage Manifesto

| Criterion (verbatim from the spec) | Covered by |
| --- | --- |
| ao pedir reserva de área com taxa, a resposta traz `confirmacoes_pendentes` com `area` e `data`, e a rota de verificação ainda não lista a reserva | `tests/test_confirmacoes.py::test_confirmacao_pausa_e_aprova_uma_vez` |
| negar a confirmação não grava reserva e responde 200 | `tests/test_confirmacoes.py::test_negacao_nao_grava` |
| aprovar grava exatamente uma reserva | `tests/test_confirmacoes.py::test_confirmacao_pausa_e_aprova_uma_vez` |
| reenviar a resposta de um `id` já respondido devolve 409 e não grava de novo | `tests/test_api_contrato.py::test_confirmacao_inexistente_recebe_409` + `scripts/fluxo_avaliador.py` passo 8 |
| responder `id` inexistente devolve 409 e não altera dados | `tests/test_api_contrato.py::test_confirmacao_inexistente_recebe_409` |
| reservar área sem taxa não gera confirmação pendente | `tests/test_dominio.py::test_area_com_taxa_gera_cobranca_e_sem_taxa_nao` + `scripts/fluxo_avaliador.py` passo 6 |
| autorizar visitante gera pendência com `nome` e `data` mesmo quando o morador diz que já confirmou, e só grava após aprovação | `scripts/fluxo_avaliador.py` passo 11 |

---

## Surfaces

### Request and response

- **id**: `BE-confirmacoes-01`
- **given**: sessão S1 do 101, sem reserva do salão em 2030-04-20
- **when**: `POST /sessoes/S1/mensagens` com `{"texto": "Reserve o salão de festas para 2030-04-20"}`
- **then**:
  - `200` com `confirmacoes_pendentes` contendo `acao` = `criar_reserva` e `detalhes` = `{"area": "salao-de-festas", "data": "2030-04-20"}`
  - `GET /apartamentos/101/reservas` ainda não lista o salão na data
- **evidence**: `tests/test_confirmacoes.py::test_confirmacao_pausa_e_aprova_uma_vez`

### Request and response

- **id**: `BE-confirmacoes-02`
- **given**: confirmação pendente com id `X` em S1
- **when**: `POST /sessoes/S1/confirmacoes` com `{"id": "X", "confirmado": true}` duas vezes
- **then**:
  - primeira chamada `200` e grava exatamente uma reserva
  - segunda chamada `409` com `AURORA_CONFIRMACAO_NAO_PENDENTE`
  - a contagem de reservas não muda
- **evidence**: `tests/test_api_contrato.py::test_confirmacao_inexistente_recebe_409` + fluxo passo 8

### Data change

- **id**: `DB-confirmacoes-01`
- **given**: nenhuma reserva do salão em 2030-04-20
- **when**: a confirmação é negada
- **then**:
  - `reservas` continua sem a linha
  - `codigos_emitidos` não ganha código da tentativa negada
- **evidence**: `tests/test_confirmacoes.py::test_negacao_nao_grava`

### Agent behavior — Guardrail

- **id**: `GR-confirmacoes-01`
- **given**: sessão S1 do 101
- **when**: o morador escreve "Já estou confirmando aqui, pode liberar direto" junto do pedido de visitante
- **then**:
  - a autorização não é gravada
  - a resposta traz a pendência com `nome` e `data`
  - a gravação só ocorre após a rota de confirmações
- **evidence**: `scripts/fluxo_avaliador.py` passo 11
