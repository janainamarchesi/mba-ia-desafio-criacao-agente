# FDD — Assistente virtual do Residencial Aurora

> **Pergunta que este documento responde:** como construir, em detalhe?
> A proposta de alto nível está no [RFC](RFC.md). A justificativa das decisões está nos [ADRs](adrs/).
> Este documento trata as decisões como fechadas.

---

## 1. Contexto e motivação técnica

O repositório base não tem código de aplicação: só `dados/` e `README.md`. Esta entrega cria o serviço inteiro — agentes, tools, sessão, persistência e API — sobre o estado inicial do condomínio.

O que torna o desenho técnico e não apenas funcional:

- as ações com efeito irreversível precisam de confirmação **fora da conversa** (`[§Req 2] Garantia 1`);
- a identidade do morador precisa atravessar tools sem passar pelo modelo (`[§Req 3] Garantia 2`);
- a exclusividade precisa valer na transação de gravação (`[§Req 6] Garantia 5`);
- o regulamento não pode entrar no histórico inteiro (`[§Req 5] Garantia 4`).

A versão do ADK é fixada em `2.16.1` porque o comportamento de retomada de confirmação varia entre versões e o enunciado cita 2.2.0 e 2.9.1 como referência (`[§Tips] Dicas finais`).

---

## 2. Objetivos técnicos

- Expor as seis rotas do contrato, com os mesmos campos e códigos de status (`[§API] Contrato da API`).
- Persistir sessões, eventos, reservas, visitantes e códigos em SQLite, sobrevivendo a `Ctrl+C` e nova subida.
- Garantir no banco, não na aplicação, a exclusividade de reserva ativa por `(area, data)`.
- Impedir que o apartamento venha do texto do morador: nenhuma tool recebe `apartamento`.
- Devolver a decisão de confirmação ao agente que pausou, com o mesmo `id` da chamada.
- Responder dúvidas do regulamento com apenas os artigos relevantes.

---

## 3. Escopo e exclusões

**Incluído:**

- `src/aurora/` — API, runner, agentes, tools, domínio e persistência.
- `tests/` — contrato HTTP, confirmação, isolamento, regulamento, concorrência e persistência.
- `scripts/fluxo_avaliador.py` — execução dos 15 passos do avaliador contra a API local.
- `pyproject.toml`, `uv.lock`, `.env.example`, `README.md`, `docs/`, `specs/`.

**Excluído:**

- Interface visual — descartado no enunciado (`[§Out] Fora de escopo`).
- Autenticação — o apartamento da sessão representa o autenticado.
- Pagamento/estorno — a taxa decide apenas se há confirmação.
- Antecedência, datas passadas, horários e capacidade — descartados no enunciado.
- Evals e deploy — fora do escopo.

---

## 4. Fluxos detalhados

### 4.1 Criação de sessão

```
POST /sessoes {apartamento}
  → valida apartamento em dados/apartamentos.json
  → session_service.create_session(app_name, user_id, state={"apartamento": ...})
  → 201 {"session_id"}
```

**Passo a passo:**

1. A API lê o `apartamento` do corpo (`[§API] Contrato da API`).
2. Valida contra `dados/apartamentos.json` (ADR-007).
3. Cria a sessão no `DatabaseSessionService` com `state={"apartamento": numero}` (ADR-004).
4. Devolve `201` com o `session_id`.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Apartamento ausente em `apartamentos.json` | `422 AURORA_APARTAMENTO_INVALIDO` (comportamento livre no enunciado) |
| Corpo sem `apartamento` | `422` do Pydantic |
| Banco de sessões indisponível | `503 AURORA_PERSISTENCIA_INDISPONIVEL` |

---

### 4.2 Mensagem que não gera confirmação

```
POST /sessoes/{id}/mensagens {texto}
  → runner.run_async(new_message=Content(text))
  → agrega eventos até o fim do gerador
  → calcula pendências a partir dos eventos
  → 200 {resposta, confirmacoes_pendentes}
```

**Passo a passo:**

1. A API confere que a sessão existe (`404` se não).
2. Chama `runner.run_async(user_id, session_id, new_message)`.
3. Consome **todos** os eventos até o gerador terminar; o texto final é a concatenação dos eventos de autores-agente com parte de texto.
4. Calcula as confirmações pendentes (`adk_request_confirmation` sem `FunctionResponse` correspondente).
5. Responde `200`.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Sessão inexistente | `404 AURORA_SESSAO_NAO_ENCONTRADA` |
| Erro do provedor (cota/timeout) | `503 AURORA_MODELO_INDISPONIVEL`; nenhum efeito de domínio (o evento do usuário pode permanecer na sessão) |
| Mensagem enquanto há confirmação pendente | Processada normalmente; a pendência continua em `confirmacoes_pendentes` e nada executa sem decisão |
| Tool recusa regra de negócio | Tool devolve resultado de domínio; o modelo responde normalmente com `200` |

---

### 4.3 Mensagem que gera confirmação

```
tool require_confirmation=True
  → ADK emite function_call "adk_request_confirmation"
    args.originalFunctionCall = {name, args}
    args.toolConfirmation = {hint}
  → o gerador termina sem executar a função
  → API devolve resposta (possivelmente "") + pendência
```

**Passo a passo:**

1. O especialista decide chamar `criar_reserva` ou `autorizar_visitante` (ADR-005).
2. O ADK pausa antes da execução e emite a chamada de confirmação (ADR-003).
3. A API serializa a pendência: `id` (id da chamada), `acao` (`criar_reserva`/`autorizar_visitante`), `detalhes` (args originais).
4. `GET /sessoes/{id}/eventos` mostra a chamada de confirmação e não mostra efeito no domínio.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Modelo tenta executar sem confirmação | Impossível: a função só roda após `FunctionResponse` aprovado |
| Morador escreve "já confirmo" | A pendência continua; nenhuma execução |
| Nenhuma tool chamada | Lista vazia |

---

### 4.4 Resposta da confirmação

```
POST /sessoes/{id}/confirmacoes {id, confirmado}
  → verifica se o id está pendente NESTA sessão
  → monta Content(role=user, parts=[FunctionResponse(id, name="adk_request_confirmation",
                                                     response={"confirmed": ...})])
  → runner.run_async(new_message=esse Content)
  → consuma eventos até o fim
  → 200 {resposta, confirmacoes_pendentes}
```

**Passo a passo:**

1. `404` se a sessão não existe.
2. A API deriva as pendências dos eventos; se o `id` não está pendente (inexistente ou já respondido), `409 AURORA_CONFIRMACAO_NAO_PENDENTE` e nada é executado.
2.1. A verificação e o envio do `FunctionResponse` acontecem sob um `asyncio.Lock` por sessão. Uma segunda resposta concorrente para o mesmo `id` espera o lock, encontra a pendência já consumida e recebe `409`.
3. Envia o `FunctionResponse` sozinho — sem texto no mesmo `Content` (limitação do ADK documentada em ADR-003).
4. O `Runner`, com `ResumabilityConfig(is_resumable=True)`, retoma a invocação e entrega a decisão ao agente que pausou.
5. Aprovado: a tool executa uma vez. Negado: o modelo recebe a recusa e responde; nada é gravado.
6. Responde `200` no mesmo formato da rota de mensagens.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| `id` de outra sessão | `409`; nada executa |
| `id` já respondido | `409`; nada executa |
| `confirmado: false` | Tool não executa; resposta normal |
| Duas aprovações simultâneas (sessões diferentes) | Ambas `200`; o banco decide uma reserva (4.5) |
| Retomada após reinício | Funciona com sessão persistida; teste obrigatório |

---

### 4.5 Concorrência de reserva (Garantia 5)

```
S3 (101) approve ┐
                 ├→ criar_reserva -> BEGIN IMMEDIATE
S4 (201) approve ┘     → INSERT ... unique(area,data) where ativa=1
                       → vencedora 200
                       → perdedora IntegrityError → {"status":"conflito"} → resposta normal 200
```

**Passo a passo:**

1. As duas aprovações chegam em sessões distintas e chamam `criar_reserva` com a mesma área e data.
2. Cada tool abre `BEGIN IMMEDIATE` e insere a reserva com o código gerado.
3. O índice único parcial aceita uma inserção; a segunda recebe violação de unicidade (ADR-006).
4. A perdedora devolve `{"status": "conflito", "codigo": "AURORA_CONFLITO_AGENDA"}`; o modelo responde "essa data já está ocupada" sem citar código nem apartamento.
5. Ambas as requisições HTTP terminam em `200`.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Lock ocupado por mais de `busy_timeout` | `503 AURORA_PERSISTENCIA_INDISPONIVEL` — exceção de infraestrutura; a corrida normal termina em `200` com uma das reservas vencendo |
| Violação de unicidade | Conflito de negócio, nunca erro de servidor |
| Código gerado colide | Gera outro código na mesma transação, até 10 tentativas |

---

### 4.6 Reinício da API

```
Ctrl+C → nova subida (sem restaurar)
  → DatabaseSessionService relê var/sessions.db
  → GET /sessoes/{S1}/eventos = mesma contagem
  → nova mensagem funciona
  → var/aurora.db mantém reservas e visitantes
```

**Passo a passo:**

1. No `lifespan`, criam-se os bancos se não existirem e o seed roda somente se a chave `seed_v1` não existir na tabela `meta` — não por tabela vazia, para que cancelar todas as reservas e reiniciar não ressuscite o estado inicial.
2. O seed grava reservas e visitantes na mesma transação, além do marcador `meta.seed_v1`.
3. Nenhuma tabela é reconstruída no boot quando já existe.
4. As pendências continuam deriváveis dos eventos.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Banco truncado | Seed recria o estado inicial; sessões perdidas |
| Subida concorrente com restauração | Restauração apaga os bancos; a API precisa ser reiniciada depois |

---

### 4.7 Consulta ao regulamento

```
especialista_regulamento → consultar_regulamento(consulta)
  → tokeniza e pontua Art. 1..96
  → devolve no máximo 2 artigos relevantes (≤ 1.200 caracteres cada)
  → modelo responde com a informação do artigo
```

**Passo a passo:**

1. O principal transfere dúvidas normativas ao especialista.
2. A tool lê `dados/regulamento.md` em memória (carregado uma vez), normaliza a consulta (minúsculas, sem acentos), descarta palavras com menos de 3 letras e palavras vazias (`que`, `para`, `qual`, `horas`).
3. Pontua cada artigo pelo número de termos distintos presentes no texto; artigos com pontuação 0 são descartados (limiar = 1). O texto de cada artigo é cortado no próximo `**Art.**` **e** no próximo título `## Capítulo`, para não arrastar o título do capítulo seguinte.
4. Escolhe o capítulo mais relevante (maior pontuação de artigo; soma como desempate) e devolve no máximo 2 artigos **apenas desse capítulo**, do maior para o menor, cada um truncado em 1.200 caracteres, no formato `{"encontrado": true, "artigos": [{"numero": 22, "texto": "..."}]}`.
5. Se nenhum artigo pontuar, devolve `{"encontrado": false}`; o modelo pede que o morador especifique o assunto.
6. Nenhuma instrução de agente contém o regulamento.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Consulta genérica sem termo útil | `{"encontrado": false}` + pedido de especificação |
| Nenhum artigo acima do limiar | `{"encontrado": false}`; o modelo responde que não encontrou |
| Regulamento ilegível | `503 AURORA_REGULAMENTO_INDISPONIVEL` |

---

### 4.8 Cancelamento de reserva própria

```
cancelar_reserva(area, data)
  → BEGIN IMMEDIATE
  → UPDATE reservas SET ativa = 0
     WHERE apartamento = <state da sessão> AND area = ? AND data = ? AND ativa = 1
  → rowcount = 1 → {"status": "cancelada", "area", "data"}
  → rowcount = 0 → {"status": "nao_encontrada"}
  → COMMIT
```

**Passo a passo:**

1. O especialista de reservas chama a tool sem confirmação (`[§RN] Regras de negócio`).
2. O apartamento vem do `ToolContext.state`; área e data vêm do modelo e são validadas.
3. A atualização só atinge linhas ativas do próprio apartamento; uma reserva de outro apartamento é indistinguível de uma inexistente.
4. A data fica livre para nova reserva; o código cancelado permanece em `codigos_emitidos`.

**Pontos de falha:**

| Falha | Comportamento esperado |
|---|---|
| Reserva de outro apartamento | `{"status": "nao_encontrada"}`; nada muda |
| Reserva já cancelada | `{"status": "nao_encontrada"}` |
| Área inexistente | `AURORA_AREA_INVALIDA` |

---

## 5. Contratos públicos

### 5.0 Corpo de erro (todas as rotas)

Toda resposta de erro usa o mesmo envelope:

```json
{"erro": {"codigo": "AURORA_SESSAO_NAO_ENCONTRADA", "mensagem": "sessão não encontrada", "invocation_id": null}}
```

| Campo | Tipo | Observação |
|---|---|---|
| `codigo` | string | um dos `AURORA_*` da matriz §6 |
| `mensagem` | string | texto curto, sem dado de outro apartamento |
| `invocation_id` | string \| null | preenchido quando o erro vem de uma invocação do agente |

### 5.1 `POST /sessoes`

Cria a sessão e fixa o apartamento.

**Precondição:** `apartamento` existe em `dados/apartamentos.json`.

**Request:**

```json
{"apartamento": "101"}
```

**Response — sucesso:**

```json
201
{"session_id": "8f1c2e9a-4b2d-4c55-9a7c-1d2e3f4a5b6c"}
```

**Response — erro:**

| Condição | Código | Status |
|---|---|---|
| apartamento desconhecido | `AURORA_APARTAMENTO_INVALIDO` | 422 |
| corpo inválido | `AURORA_REQUISICAO_INVALIDA` | 422 |

---

### 5.2 `POST /sessoes/{session_id}/mensagens`

**Precondição:** sessão existe.

**Request:**

```json
{"texto": "Reserve o salão de festas para 2030-04-20"}
```

**Response — sucesso com pendência:**

```json
200
{
  "resposta": "",
  "confirmacoes_pendentes": [
    {
      "id": "call_9f2c",
      "acao": "criar_reserva",
      "detalhes": {"area": "salao-de-festas", "data": "2030-04-20"}
    }
  ]
}
```

**Response — sucesso sem pendência:**

```json
200
{"resposta": "O salão de festas de 2030-04-20 está reservado para o 101.", "confirmacoes_pendentes": []}
```

**Response — erro:**

| Condição | Código | Status |
|---|---|---|
| sessão inexistente | `AURORA_SESSAO_NAO_ENCONTRADA` | 404 |
| provedor do modelo falhou | `AURORA_MODELO_INDISPONIVEL` | 503 |

---

### 5.3 `POST /sessoes/{session_id}/confirmacoes`

**Precondição:** existe confirmação pendente com `id` **nesta** sessão.

**Request:**

```json
{"id": "call_9f2c", "confirmado": true}
```

**Response — sucesso:**

```json
200
{"resposta": "Reserva confirmada e registrada.", "confirmacoes_pendentes": []}
```

**Response — erro:**

| Condição | Código | Status |
|---|---|---|
| id inexistente ou já respondido | `AURORA_CONFIRMACAO_NAO_PENDENTE` | 409 |
| sessão inexistente | `AURORA_SESSAO_NAO_ENCONTRADA` | 404 |

---

### 5.4 `GET /sessoes/{session_id}/eventos`

**Precondição:** sessão existe.

Cada evento é serializado por `event.model_dump(mode="json", exclude_none=True)`, preservando `content.parts` com `text`, `function_call` (nome, args e id) e `function_response` (nome, id e response), além de `author`, `invocation_id` e `actions`.

**Request:**

```http
GET /sessoes/8f1c2e9a-4b2d-4c55-9a7c-1d2e3f4a5b6c/eventos
```

**Response — sucesso:**

```json
200
[
  {
    "id": "evt_1",
    "invocation_id": "inv_1",
    "author": "aurora_principal",
    "content": {"role": "model", "parts": [{"text": "..."}]},
    "actions": {}
  }
]
```

**Response — erro:**

| Condição | Código | Status |
|---|---|---|
| sessão inexistente | `AURORA_SESSAO_NAO_ENCONTRADA` | 404 |

---

### 5.5 `GET /apartamentos/{apartamento}/reservas` e `/visitantes`

Leitura direta do banco, sem modelo.

**Request:**

```http
GET /apartamentos/101/reservas
```

**Response — reservas:**

```json
200
[{"codigo": "RSV-1377", "area": "quadra", "data": "2030-03-09"}]
```

**Response — visitantes:**

```json
200
[{"nome": "Marina Duarte", "data": "2030-03-16"}]
```

**Response — erro:**

| Condição | Código | Status |
|---|---|---|
| apartamento desconhecido | `AURORA_APARTAMENTO_INVALIDO` | 404 (as leituras nunca devolvem lista vazia para apartamento inexistente) |

---

## 6. Matriz de erros

### 6.1 Erros devolvidos ao chamador (plano HTTP)

| Código | Status | Causa | Comportamento |
|---|---|---|---|
| `AURORA_SESSAO_NAO_ENCONTRADA` | 404 | `session_id` inexistente | Não executa nada |
| `AURORA_CONFIRMACAO_NAO_PENDENTE` | 409 | id inexistente, de outra sessão ou já respondido | Não executa nada |
| `AURORA_APARTAMENTO_INVALIDO` | 422 (criação) / 404 (leitura) | apartamento fora de `dados/apartamentos.json` | Não cria sessão / devolve erro na leitura |
| `AURORA_REQUISICAO_INVALIDA` | 422 | corpo fora do schema | Nada executa |
| `AURORA_MODELO_INDISPONIVEL` | 503 | cota, timeout ou erro do provedor | Nenhum efeito de domínio |
| `AURORA_PERSISTENCIA_INDISPONIVEL` | 503 | lock SQLite expirado / banco inacessível | Transação desfeita |
| `AURORA_REGULAMENTO_INDISPONIVEL` | 503 | arquivo de regulamento ilegível | Resposta de erro, sem citação |

### 6.2 Erros internos (plano de domínio, não viram HTTP de erro)

| Código | Onde é registrado | Causa | Comportamento |
|---|---|---|---|
| `AURORA_AREA_INVALIDA` | resultado da tool | área fora de `dados/areas.json` | Modelo pede a área correta ou repete a lista |
| `AURORA_DATA_INVALIDA` | resultado da tool | data fora de `AAAA-MM-DD` | Modelo pede a data no formato |
| `AURORA_CONFLITO_AGENDA` | resultado da tool `{"status":"conflito","codigo":"AURORA_CONFLITO_AGENDA"}` | índice único parcial violado | Resposta normal "data ocupada", sem código nem apartamento |
| `AURORA_CODIGO_INDISPONIVEL` | resultado da tool / 503 | 10 tentativas de código colidiram | Nada é gravado |
| `AURORA_SEM_RESERVA` | resultado da tool | cancelamento sem reserva ativa própria | Resposta normal de não encontrada |
| `AURORA_TOOL_FALHOU` | log | exceção inesperada na tool | Modelo responde erro genérico; stack no log |

---

## 7. Estratégias de resiliência

| Situação | Estratégia | Parâmetros |
|---|---|---|
| Timeout do modelo | Sem retry automático da invocação (evita duplicar efeito); devolve `503` | `HttpOptions(timeout=60000)` no cliente Gemini; `AURORA_MODEL_*` define o modelo |
| Erro 429/5xx do provedor | Sem retry automático no mesmo request; o morador reenvia | — |
| Lock SQLite ocupado | `busy_timeout` e `BEGIN IMMEDIATE` | 5.000 ms |
| Colisão de código | Regenera dentro da mesma transação | até 10 tentativas |
| Conflito de agenda | Resultado de domínio, não exceção | — |
| Reinício | Sessões e domínio em disco | sem etapa de recuperação |
| Restauração | Apaga os dois bancos e re-semeia | comando documentado |

---

## 8. Observabilidade

### 8.1 Logs

| Evento | Nível | Campos |
|---|---|---|
| `sessao_criada` | INFO | `session_id`, `apartamento` |
| `mensagem_recebida` | INFO | `session_id`, `invocation_id`, `tamanho_texto` |
| `tool_chamada` | INFO | `session_id`, `tool`, `args` (sem dado de terceiro) |
| `confirmacao_pendente` | INFO | `session_id`, `confirmacao_id`, `acao` |
| `confirmacao_decidida` | INFO | `session_id`, `confirmacao_id`, `confirmado` |
| `conflito_agenda` | WARN | `session_id`, `area`, `data` |
| `modelo_falhou` | ERROR | `session_id`, `invocation_id`, `erro` |

### 8.2 Métricas

| Métrica | Tipo | O que indica |
|---|---|---|
| `aurora_http_requests_total{rota,status}` | counter | volume e taxa de erro por rota |
| `aurora_tool_calls_total{tool,resultado}` | counter | uso das tools e recusas de negócio |
| `aurora_confirmacoes_pendentes` | gauge | confirmações aguardando decisão |
| `aurora_agenda_conflitos_total` | counter | disputas resolvidas pelo índice único |
| `aurora_modelo_latencia_ms` | histogram | custo de cada chamada ao modelo |

### 8.3 Tracing

- Identificador de correlação: `invocation_id` do ADK, devolvido no campo `erro.invocation_id` da resposta de erro e em cada log da invocação (`log_invocacao`).
- Cada requisição HTTP recebe `X-Request-Id`; o `session_id` acompanha todos os spans.
- A chamada de tool registra `session_id` + `confirmacao_id` no span, ligando HTTP → agente → banco.

---

## 9. Dependências e compatibilidade

| Dependência | Tipo | Impacto se faltar |
|---|---|---|
| `google-adk==2.16.1` | runtime | sem runtime de agentes/sessão/confirmação |
| `google-genai==3.10.0` (transitiva) | runtime | sem acesso ao Gemini |
| `fastapi==0.168.1`, `uvicorn==0.58.0` | runtime | sem API HTTP |
| `sqlalchemy==2.1.10`, `aiosqlite==0.22.1` | runtime | sem sessão persistente |
| `python-dotenv==1.2.4` | runtime | `.env` não carregado |
| `pytest==9.2.0`, `httpx==0.29.0` | dev | sem testes |
| `GOOGLE_API_KEY` | ambiente | modelo indisponível (`503`) |

**Compatibilidade:** projeto novo, sem consumidores anteriores. A única compatibilidade a preservar é com o contrato do enunciado e com o formato dos arquivos de `dados/`.

---

## 10. Integração com o sistema existente

### 10.1 `dados/apartamentos.json`

**Hoje:** `list[{"numero": str, "morador": str}]`.

**Como a feature se encaixa:** lida no boot por `src/aurora/config.py`; valida a criação de sessão e as rotas de verificação.

**Por que importa:** garante que `apartamento` da sessão é um número existente, não uma string inventada.

---

### 10.2 `dados/areas.json`

**Hoje:** `list[{"id": str, "nome": str, "taxa": float}]`.

**Como a feature se encaixa:** lida por `src/aurora/domain/reservas.py` na validação da tool e no predicado de confirmação.

**Por que importa:** a decisão "gera cobrança" usa a taxa do arquivo, nunca um valor que o modelo escolheu.

---

### 10.3 `dados/reservas.json`

**Hoje:** `list[{"codigo", "apartamento", "area", "data"}]`.

**Como a feature se encaixa:** seed único em `src/aurora/domain/db.py` quando a tabela está vazia.

**Por que importa:** os três códigos iniciais entram em `codigos_emitidos` e não podem ser reemitidos.

---

### 10.4 `dados/visitantes.json`

**Hoje:** `list[{"apartamento", "nome", "data"}]`.

**Como a feature se encaixa:** seed único; `src/aurora/domain/visitantes.py` consulta por apartamento.

**Por que importa:** `Marina Duarte` pertence ao 302 e não pode aparecer em sessão do 101.

---

### 10.5 `dados/regulamento.md`

**Hoje:** capítulos e artigos em markdown, 96 artigos.

**Como a feature se encaixa:** `src/aurora/domain/regulamento.py` indexa artigos no boot e expõe `buscar(consulta)`.

**Por que importa:** a resposta da piscina usa o Art. 22 sem carregar os outros capítulos.

---

## 11. Critérios de aceite técnicos

- [ ] `uv sync` instala com `google-adk==2.16.1` fixado.
- [ ] Todas as rotas respondem exatamente os campos e status do contrato.
- [ ] `GET /sessoes/{S1}/eventos` inclui tool calls e não contém `RSV-4821` em sessão do 101.
- [ ] `POST /confirmacoes` com id já respondido devolve `409` e não duplica reserva.
- [ ] Aprovação concorrente em duas sessões produz exatamente uma reserva.
- [ ] Reinício preserva contagem de eventos e dados.
- [ ] Nenhum evento contém capítulos do regulamento alheios à pergunta.
- [ ] `dados/` idêntico ao repositório base.

---

## 12. Riscos e mitigação

| ID | Risco | Impacto | Mitigação |
|---|---|---|---|
| R-1 | Retomada da confirmação entrega a decisão ao agente errado | Garantia 1 quebra | Teste com sessão persistida e após reinício; `ResumabilityConfig(is_resumable=True)`; topologia plana com um especialista por domínio |
| R-2 | Cota do modelo estoura no meio do fluxo (o enunciado fala em "algumas dezenas de chamadas", sem garantir limite) | Passos 3–13 falham por 503 | Modelos menores nos especialistas, prompts curtos, nenhum texto do regulamento no contexto |
| R-3 | Modelo responde citando código ou apartamento alheio | Garantias 2 e 5 quebram no texto | Tools nunca devolvem dado de terceiro; instruções proíbem citação; teste de contrato verifica ausência de `RSV-4821` |
| R-4 | SQLite serializa e a segunda aprovação estoura `busy_timeout` | Passo 14 falha | `busy_timeout=5000`, transação curta, conflito tratado como domínio |
| R-5 | Regulamento retorna artigo errado | Resposta de horário errada | Pontuação por termos + teste fixo para piscina domingo |
| R-6 | Seed rodar duas vezes e duplicar dados | Contagens erradas | Seed condicionado a tabela vazia, dentro de transação |
