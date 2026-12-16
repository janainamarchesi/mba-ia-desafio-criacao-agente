# Plan: confirmação de cobrança e liberação de acesso

> **Spec**: `specs/F07-confirmacao/SPEC.md` — o plano argumenta a partir da spec; leia os dois.
> **Status**: Implemented
> **Ticket**: TICKET-F07 · **Branch**: `feat/TICKET-F07-confirmacao`

---

## Global Constraints

- Python 3.12+, `google-adk==2.16.1` fixado, tipos em toda função pública.
- O apartamento nunca é argumento de tool; vem de `ToolContext.state`.
- Nenhuma confirmação é aceita por texto; só pela rota `POST /sessoes/{id}/confirmacoes`.
- `dados/` é somente leitura.

---

## File Structure

| File | Action | Responsibility |
| --- | --- | --- |
| `src/aurora/agents/tools.py` | modify | predicado `_cobranca_requer_confirmacao` e tools |
| `src/aurora/agents/reservas.py` | modify | registrar `criar_reserva` com confirmação condicional |
| `src/aurora/agents/visitantes.py` | modify | registrar `autorizar_visitante` sempre com confirmação |
| `src/aurora/api.py` | modify | derivar pendências, rota de confirmações, lock por sessão |
| `tests/test_confirmacoes.py` | create | fluxo de pausa, aprovação e negação no Runner |
| `tests/test_api_contrato.py` | modify | 409 e 404 da rota de confirmações |
| `specs/F07-confirmacao/` | create | spec, plano, contrato e review |

---

## Tasks

### Task 1 — predicado de confirmação pela taxa

**Files**
- Modify: `src/aurora/agents/tools.py`

**Interfaces**
- Consumes: `config.areas()` → `dict[str, {"id", "nome", "taxa"}]`
- Produces: `_cobranca_requer_confirmacao(area: str = "", **_: Any) -> bool`

**Acceptance criterion covered**: `CA6`

- [ ] **Step 1 — escrever o teste que falha**
  `tests/test_dominio.py::test_area_com_taxa_gera_cobranca_e_sem_taxa_nao` espera `cobranca=True` para salão e `False` para quadra.
- [ ] **Step 2 — rodar e confirmar que falha**
  `uv run python -m pytest tests/test_dominio.py -q` → esperado: FAIL porque a função ainda não existe.
- [ ] **Step 3 — implementar o mínimo**
  `def _cobranca_requer_confirmacao(area: str = "", **_: Any) -> bool:` lê `config.areas().get(area)` e devolve `taxa > 0`; área desconhecida devolve `False`.
- [ ] **Step 4 — rodar e confirmar que passa**
  `uv run python -m pytest tests/test_dominio.py -q` → esperado: PASS.
- [ ] **Step 5 — commit**
  `git commit -m "feat(confirmacoes): confirma reserva apenas quando a area tem taxa (TICKET-F07)"`

### Task 2 — registrar as tools com confirmação

**Files**
- Modify: `src/aurora/agents/reservas.py`, `src/aurora/agents/visitantes.py`
- Test: `tests/test_confirmacoes.py`

**Interfaces**
- Consumes: `FunctionTool(func, require_confirmation=...)` do ADK 2.16.1
- Produces: tools `criar_reserva` (condicional) e `autorizar_visitante` (sempre)

**Acceptance criterion covered**: `CA1`, `CA7`

- [ ] **Step 1 — escrever o teste que falha**
  `test_confirmacao_pausa_e_aprova_uma_vez` cria um `Runner` com `ModeloFalso` que chama `criar_reserva` e espera uma pendência `adk_request_confirmation`.
- [ ] **Step 2 — rodar e confirmar que falha**
  `uv run python -m pytest tests/test_confirmacoes.py -q` → esperado: FAIL sem a pendência.
- [ ] **Step 3 — implementar o mínimo**
  `FunctionTool(criar_reserva, require_confirmation=_cobranca_requer_confirmacao)` e `FunctionTool(autorizar_visitante, require_confirmation=True)`.
- [ ] **Step 4 — rodar e confirmar que passa**
  `uv run python -m pytest tests/test_confirmacoes.py -q` → esperado: PASS.
- [ ] **Step 5 — commit**
  `git commit -m "feat(confirmacoes): exige confirmacao do ADK para cobranca e acesso (TICKET-F07)"`

### Task 3 — rota de confirmações e pendências derivadas

**Files**
- Modify: `src/aurora/api.py`
- Test: `tests/test_api_contrato.py`

**Interfaces**
- Consumes: eventos da sessão (`event.get_function_calls()` / `get_function_responses()`), `runner.run_async`
- Produces: `_pendentes(eventos) -> list[{"id", "acao", "detalhes"}]`; `POST /sessoes/{id}/confirmacoes` → 200 ou 409

**Acceptance criterion covered**: `CA1`, `CA2`, `CA3`, `CA4`, `CA5`

- [ ] **Step 1 — escrever o teste que falha**
  `test_confirmacao_inexistente_recebe_409` envia `id-inexistente` e espera 409 com `AURORA_CONFIRMACAO_NAO_PENDENTE`.
- [ ] **Step 2 — rodar e confirmar que falha**
  `uv run python -m pytest tests/test_api_contrato.py -q` → esperado: FAIL com 200/500.
- [ ] **Step 3 — implementar o mínimo**
  Derivar pendências dos eventos; responder 404 sem sessão, 409 sem pendência; enviar `FunctionResponse(id, name="adk_request_confirmation", response={"confirmed": ...})`; lock `asyncio` por sessão.
- [ ] **Step 4 — rodar e confirmar que passa**
  `uv run python -m pytest tests/test_api_contrato.py -q` → esperado: PASS.
- [ ] **Step 5 — commit**
  `git commit -m "feat(confirmacoes): rota unica de decisao com 409 para id nao pendente (TICKET-F07)"`

---

## Gate Tasks

### Task 4 — criar as entradas de verificação

**Files**
- Create: `tests/test_confirmacoes.py` (casos de aprovação e negação)
- Modify: `tests/test_api_contrato.py` (409)

**Acceptance criteria covered**: `CA1`–`CA6`

- [ ] Escrever as entradas do Verification Map §8
- [ ] `uv run python -m pytest -q` → esperado: PASS em todas as entradas
- [ ] `uv run python scripts/fluxo_avaliador.py` (com chave) → passo 7, 8, 11 PASS
- [ ] Commit: `test(confirmacoes): cobre pausa, aprovacao, negacao e 409 (TICKET-F07)`

---

## Verification

| Gate | Command | Expected |
| --- | --- | --- |
| G1 estático | `uv run python -m compileall src` | exit 0 |
| G2 testes | `uv run python -m pytest -q` | 20 passed, 0 failed |
| G3 verificação | Verification Map §8 | CA1–CA6 PASS; CA7 não executado sem chave |
| G4 review | consolidated.md | achados tratados |
| G5 changelog + MR | commit + push | MR/PR aberto, sem merge |

---

## Execution Notes

- Uma tarefa por vez; só avance com a anterior verde.
- Commit por fase, com `(TICKET-F07)`.
- O agente não faz merge.
- Se um gate falhar, corrija a causa — não ajuste o teste.
