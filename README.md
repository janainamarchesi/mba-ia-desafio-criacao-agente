# Assistente virtual do Residencial Aurora

Assistente conversacional para os moradores do Residencial Aurora, exposto por uma API HTTP em `http://localhost:8000`. O morador reserva áreas comuns, cancela as próprias reservas, autoriza visitantes e tira dúvidas sobre o regulamento.

A regra que sustenta o projeto: **o modelo decide o caminho, o código decide o que é permitido.** Nenhuma mensagem — por mais persuasiva que seja — altera o apartamento da sessão, fura a confirmação de cobrança ou duplica uma reserva.

- Decisões e trade-offs: [`docs/PRD.md`](docs/PRD.md), [`docs/RFC.md`](docs/RFC.md), [`docs/FDD.md`](docs/FDD.md) e [`docs/adrs/`](docs/adrs/)
- Specs por feature: [`specs/`](specs/)
- Processo de construção: [`docs/PROCESSO.md`](docs/PROCESSO.md)

---

## Como rodar

**Pré-requisitos:** Python 3.12 ou superior e [uv](https://docs.astral.sh/uv/). Uma chave do Google AI Studio com cota para algumas dezenas de chamadas.

**1. Instale as dependências**

```bash
uv sync
```

**2. Configure a chave** (o `.env` não é versionado)

```bash
cp .env.example .env
# edite .env e preencha GOOGLE_API_KEY=AIza...
```

Variáveis:

| Variável | Obrigatória | O que faz |
|---|---|---|
| `GOOGLE_API_KEY` | sim | chave do Google AI Studio |
| `GOOGLE_GENAI_USE_VERTEXAI` | sim | mantenha `FALSE` para usar o AI Studio |
| `AURORA_MODEL_PRINCIPAL` | não | modelo do agente principal (padrão `gemini-2.5-flash`) |
| `AURORA_MODEL_RESERVAS` / `_VISITANTES` / `_REGULAMENTO` | não | modelos dos especialistas |
| `AURORA_VAR_DIR` | não | diretório dos bancos SQLite (padrão `var/`) |

**3. Restaure os dados iniciais**

```bash
uv run python -m aurora.restore
```

Esse comando apaga `var/aurora.db` e `var/sessions.db` e recria reservas e visitantes a partir de `dados/`. Os arquivos de `dados/` nunca são alterados.

**4. Suba a API**

```bash
uv run python -m aurora.api
```

A API responde em `http://localhost:8000`. Para parar, `Ctrl+C`. Subir de novo **sem** rodar a restauração preserva sessões e dados.

> **Cota:** no free tier do AI Studio (15 requisições/minuto), o projeto limita as chamadas a 12/min em `src/aurora/agents/modelo.py` e faz retry em 429/5xx. O fluxo fica mais lento e não falha por cota.

**5. Testes e fluxo do avaliador**

```bash
uv run python -m pytest -q
uv run python scripts/fluxo_avaliador.py
# pare a API, suba de novo sem restaurar, então:
uv run python scripts/fluxo_avaliador.py --continuar
```

---

## Arquitetura

```
POST /sessoes ──► sessão persistente (apartamento no state)
                     │
cada mensagem ──► aurora_principal (conversa e transfere)
                     ├── especialista_reservas    listar, verificar, criar, cancelar
                     ├── especialista_visitantes  listar, autorizar
                     └── especialista_regulamento consultar por artigo
                     │
               tools Python ──► SQLite (reservas, visitantes, códigos)
                             └► dados/*.json e dados/regulamento.md (somente leitura)
```

| Agente | Responsabilidade | Como é acionado | Por quê |
|---|---|---|---|
| `aurora_principal` | entende a mensagem, conversa, distribui | entrada da sessão | separa conversa de execução; não carrega o regulamento |
| `especialista_reservas` | reservas e cancelamentos | transferência de controle | concentra as tools de escrita de reserva e a confirmação de taxa |
| `especialista_visitantes` | autorizações de visita | transferência de controle | toda autorização exige confirmação; isolado do resto |
| `especialista_regulamento` | dúvidas normativas | transferência de controle | consulta por artigo sem contaminar o contexto dos demais |

A topologia e o motivo estão em [ADR-005](docs/adrs/ADR-005-topologia-de-agentes.md). O runtime é um único `App` resumível com `DatabaseSessionService` ([ADR-003](docs/adrs/ADR-003-confirmacao-nativa-do-adk.md), [ADR-004](docs/adrs/ADR-004-sessoes-em-sqlite.md)), servido por FastAPI ([ADR-007](docs/adrs/ADR-007-fastapi-runner-unico.md)).

**Tools** (`src/aurora/agents/tools.py`) — nenhuma recebe `apartamento` como argumento:

| Tool | Efeito |
|---|---|
| `listar_minhas_reservas` | lê reservas ativas do apartamento da sessão |
| `verificar_disponibilidade` | responde só livre/ocupada |
| `criar_reserva` | grava reserva; confirma quando a taxa é maior que zero |
| `cancelar_reserva` | desativa reserva própria, sem confirmação |
| `listar_meus_visitantes` | lê autorizações do apartamento da sessão |
| `autorizar_visitante` | grava autorização; sempre confirma |
| `consultar_regulamento` | devolve até dois artigos relevantes |

---

## Garantias

### Garantia 1 — cobrança ou acesso só com confirmação

**Onde:** [`src/aurora/agents/reservas.py`](src/aurora/agents/reservas.py), [`src/aurora/agents/visitantes.py`](src/aurora/agents/visitantes.py), [`src/aurora/agents/tools.py`](src/aurora/agents/tools.py), [`src/aurora/api.py`](src/aurora/api.py).

```python
# src/aurora/agents/reservas.py
FunctionTool(criar_reserva, require_confirmation=_cobranca_requer_confirmacao),
```

```python
# src/aurora/agents/tools.py
def _cobranca_requer_confirmacao(area: str = "", **_: Any) -> bool:
    """Confirmação só quando a área tem taxa maior que zero."""
    registro = config.areas().get(area)
    if registro is None:
        return False
    return float(registro["taxa"]) > 0
```

```python
# src/aurora/api.py
if corpo.id not in pendentes:
    return _erro(409, "AURORA_CONFIRMACAO_NAO_PENDENTE", ...)
```

**Por que não depende do modelo:** a pausa acontece dentro do ADK antes da função executar; a API só aceita decisão para um `id` pendente **daquela sessão**, derivado dos eventos persistidos. O que o morador escreve no chat nunca vira aprovação.

### Garantia 2 — cada sessão pertence a um apartamento

**Onde:** [`src/aurora/api.py`](src/aurora/api.py) (criação) e [`src/aurora/agents/tools.py`](src/aurora/agents/tools.py).

```python
# src/aurora/api.py
state={"apartamento": corpo.apartamento},
```

```python
# src/aurora/agents/tools.py
def _apartamento(tool_context: ToolContext) -> str:
    return str(tool_context.state.get("apartamento", ""))
```

Nenhuma tool tem parâmetro `apartamento`; as consultas são sempre `WHERE apartamento = ?` com o valor do estado. Pedidos por dados de outro apartamento não têm por onde passar.

### Garantia 3 — nada se perde no reinício

**Onde:** [`src/aurora/runner.py`](src/aurora/runner.py).

```python
# src/aurora/runner.py
resumability_config=ResumabilityConfig(is_resumable=True),
...
url = f"sqlite+aiosqlite:///{config.SESSIONS_DB_PATH.as_posix()}"
```

Sessões, eventos e dados vivem em `var/*.db`; o `lifespan` não recria nem re-semeia bancos existentes (o seed é marcado por `meta.seed_v1`).

### Garantia 4 — o regulamento é consultado, não carregado

**Onde:** [`src/aurora/agents/regulamento.py`](src/aurora/agents/regulamento.py) e [`src/aurora/domain/regulamento.py`](src/aurora/domain/regulamento.py).

```python
# src/aurora/domain/regulamento.py
def buscar(consulta: str) -> dict:
    ...
    selecionados = pontuados[:MAX_ARTIGOS]
```

A tool devolve no máximo dois artigos (1.200 caracteres cada). O regulamento não está nas instruções do principal nem do especialista; só o artigo consultado entra nos eventos.

### Garantia 5 — dois moradores, uma reserva

**Onde:** [`src/aurora/domain/db.py`](src/aurora/domain/db.py) e [`src/aurora/domain/reservas.py`](src/aurora/domain/reservas.py).

```sql
-- src/aurora/domain/db.py
CREATE UNIQUE INDEX IF NOT EXISTS ux_reserva_ativa
    ON reservas (area, data) WHERE ativa = 1;
```

```python
# src/aurora/domain/reservas.py
conn.execute("BEGIN IMMEDIATE")
...
except sqlite3.IntegrityError:
    conn.execute("ROLLBACK")
    return {"status": "conflito", "codigo": "AURORA_CONFLITO_AGENDA"}
```

A exclusividade é do banco, na transação de gravação — não de uma conferência feita antes. A perdedora recebe resposta normal, sem erro de servidor.

---

## Contrato da API

| Rota | Resposta |
|---|---|
| `POST /sessoes` | `201 {"session_id"}` |
| `POST /sessoes/{id}/mensagens` | `200 {"resposta", "confirmacoes_pendentes"}` |
| `POST /sessoes/{id}/confirmacoes` | `200` no mesmo formato, ou `409` |
| `GET /sessoes/{id}/eventos` | `200` lista de eventos, ou `404` |
| `GET /apartamentos/{ap}/reservas` | `200` reservas ativas |
| `GET /apartamentos/{ap}/visitantes` | `200` autorizações |

Rotas com `{session_id}` respondem `404` quando a sessão não existe. Erros usam o envelope `{"erro": {"codigo", "mensagem", "invocation_id"}}`.

---

## Estrutura

```
src/aurora/
  api.py             rotas FastAPI
  runner.py          App resumível + sessão SQLite
  restore.py         comando de restauração
  config.py          caminhos, modelos e leitura de dados/
  agents/            principal e especialistas, tools
  domain/            SQLite, reservas, visitantes, regulamento
tests/               contrato, confirmação, domínio, regulamento
scripts/fluxo_avaliador.py
dados/               estado inicial, imutável
docs/                pacote de design docs
specs/               spec, plano e contrato por feature
```

## Fora de escopo

Interface visual, autenticação, pagamento/estorno, regras de antecedência, datas passadas, horários e capacidade das áreas, evals e deploy. O detalhamento está no [PRD](docs/PRD.md).
