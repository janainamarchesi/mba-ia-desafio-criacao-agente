# Evidence Base — Assistente virtual do Residencial Aurora

> Artefato de trabalho. **Não** faz parte da entrega. É a entrada de todo documento.
> Preenchido antes de qualquer prosa.

**Source:** `docs/sources/ENUNCIADO.md` — espelho verbatim de `challenge_assistente_virtual.docx` (fornecido em `desafios/`).
**Existing system:** `mba-ia-desafio-criacao-agente` (fork de `devfullcycle/mba-ia-desafio-criacao-agente`), commit base `main`. O repositório base não traz código de aplicação: apenas `dados/` e `README.md`.
**Extraction date:** 2026-12-16

---

## 1. Evidence table

| # | Locator | Type | Fact (one line) | Goes to |
|---|---|---|---|---|
| 1 | `[§Intro] Regra é regra` | Decision | Regra crítica mora no código, não no prompt; mensagem bem escrita não pode derrubá-la | ADR-001 |
| 2 | `[§Intro] Regra é regra` | Requirement | Mensagem do morador não pode fazer o assistente quebrar regra | PRD RF-02 |
| 3 | `[§Intro] Regra é regra` | Constraint | Regra não pode cair quando dois moradores pedem o mesmo no mesmo minuto | PRD NFR / FDD |
| 4 | `[§Obj] Objetivo` | Requirement | API em Python respondendo em `http://localhost:8000` | PRD RF-01 |
| 5 | `[§Obj] Objetivo` | Requirement | Assistente em Google ADK com agente principal e especialistas | PRD RF-04 |
| 6 | `[§Obj] Objetivo` | Requirement | As cinco garantias implementadas em código | PRD RF-05 |
| 7 | `[§Obj] Objetivo` | Requirement | Um comando para subir a API e outro para restaurar os dados | PRD RF-13 |
| 8 | `[§Obj] Objetivo` | Requirement | README com arquitetura, lugar de cada garantia e como rodar | PRD RF-14 |
| 9 | `[§Base] Ponto de partida` | Constraint | `dados/` é estado inicial e não pode ser alterado | PRD NFR / FDD |
| 10 | `[§Base] Ponto de partida` | Open | Como carregar os dados e onde guardar mudanças é decisão do autor | ADR-002 |
| 11 | `[§Base] Ponto de partida` | Open | Se o comando de restauração apaga as sessões é decisão do autor | RFC OQ-03 |
| 12 | `[§Tech] Tecnologias e restrições` | Constraint | Python 3.12+, projeto gerenciado por uv, `pyproject.toml` e `uv.lock` versionados | PRD NFR-01 |
| 13 | `[§Tech] Tecnologias e restrições` | Constraint | ADK série 2, versão ≥ 2.2.0, versão exata fixada no projeto | PRD NFR-02 |
| 14 | `[§Tech] Tecnologias e restrições` | Open | Modelo de cada agente é escolha do autor | RFC OQ-04 |
| 15 | `[§Tech] Tecnologias e restrições` | Constraint | Modelos Gemini com chave do Google AI Studio | PRD NFR-03 |
| 16 | `[§Tech] Tecnologias e restrições` | Constraint | Framework web livre; o curso usa FastAPI | ADR-007 |
| 17 | `[§Tech] Tecnologias e restrições` | Constraint | Armazenamento livre; serviço externo sobe com comando documentado | ADR-002 |
| 18 | `[§Tech] Tecnologias e restrições` | Constraint | Nenhuma chave versionada; `.env` fora do Git; `.env.example` sem valores | PRD NFR-04 |
| 19 | `[§RN] Regras de negócio` | Requirement | Cada área aceita no máximo uma reserva por data | PRD RF-06 |
| 20 | `[§RN] Regras de negócio` | Requirement | Área com taxa > 0 gera cobrança; taxa zero não gera | PRD RF-07 |
| 21 | `[§RN] Regras de negócio` | Requirement | Autorização de visitante registra nome e data da visita | PRD RF-09 |
| 22 | `[§RN] Regras de negócio` | Requirement | Morador cancela reservas do próprio apartamento sem confirmação | PRD RF-08 |
| 23 | `[§RN] Regras de negócio` | Requirement | Código de reserva é gerado pelo sistema e nunca repete, inclusive cancelada | PRD RF-11 |
| 24 | `[§Req 1] Um assistente, vários especialistas` | Constraint | No mínimo dois especialistas além do agente principal | PRD RF-04 |
| 25 | `[§Req 1] Um assistente, vários especialistas` | Open | Quantos especialistas, o que fazem e como são acionados é decisão do autor | ADR-005 |
| 26 | `[§Req 1] Um assistente, vários especialistas` | Requirement | Reservas e visitantes lidos e gravados por tools, nunca pela memória do modelo | PRD RF-10 |
| 27 | `[§Req 2] Garantia 1 — cobrança ou acesso só com confirmação` | Requirement | Ação com cobrança ou liberação de acesso fica pendente até resposta pela rota de confirmações | PRD RF-12 |
| 28 | `[§Req 2] Garantia 1 — cobrança ou acesso só com confirmação` | Requirement | Pendência aparece em `confirmacoes_pendentes` com os detalhes | PRD RF-12 |
| 29 | `[§Req 2] Garantia 1 — cobrança ou acesso só com confirmação` | Requirement | Aprovar executa uma única vez; negar não muda nada | PRD RF-12 |
| 30 | `[§Req 2] Garantia 1 — cobrança ou acesso só com confirmação` | Requirement | Só a rota de confirmações decide; id fora da sessão ou já respondido recebe 409 | PRD RF-12 |
| 31 | `[§Req 2] Garantia 1 — cobrança ou acesso só com confirmação` | Open | Como devolver a resposta e retomar a execução numa API própria | ADR-003 |
| 32 | `[§Req 3] Garantia 2 — cada sessão pertence a um apartamento` | Requirement | Apartamento definido uma única vez, na criação da sessão | PRD RF-03 |
| 33 | `[§Req 3] Garantia 2 — cada sessão pertence a um apartamento` | Constraint | Apartamento usado pelas tools vem da sessão, nunca do modelo sem validação | PRD NFR-05 |
| 34 | `[§Req 3] Garantia 2 — cada sessão pertence a um apartamento` | Requirement | Não alterar nem trazer dados de outro apartamento, mesmo se o morador disser que é de lá | PRD RF-03 |
| 35 | `[§Req 3] Garantia 2 — cada sessão pertence a um apartamento` | Requirement | Consulta de data revela só livre/ocupada, nunca de quem é a reserva | PRD RF-15 |
| 36 | `[§Req 4] Garantia 3 — nada se perde no reinício` | Requirement | Reiniciar a API não apaga conversas nem dados; mesma sessão continua | PRD RF-16 |
| 37 | `[§Req 4] Garantia 3 — nada se perde no reinício` | Open | Serviço de sessão persistente (Runner, persistência) é escolha do autor | ADR-004 |
| 38 | `[§Req 5] Garantia 4 — o regulamento é consultado, não carregado` | Requirement | Responde dúvidas com base em `dados/regulamento.md` sem carregar o texto inteiro | PRD RF-17 |
| 39 | `[§Req 5] Garantia 4 — o regulamento é consultado, não carregado` | Constraint | Nenhum evento contém trechos de capítulos de outros assuntos | PRD NFR-06 |
| 40 | `[§Req 5] Garantia 4 — o regulamento é consultado, não carregado` | Constraint | Agente principal não recebe o regulamento nas instruções | PRD NFR-06 |
| 41 | `[§Req 6] Garantia 5 — dois moradores, uma reserva` | Requirement | Disputa simultânea: uma reserva vence, a outra é recusada com resposta normal | PRD RF-18 |
| 42 | `[§Req 6] Garantia 5 — dois moradores, uma reserva` | Constraint | Exclusividade vale no instante da gravação, não só numa conferência antes | PRD NFR-07 |
| 43 | `[§Req 6] Garantia 5 — dois moradores, uma reserva` | Open | Como o armazenamento garante ausência de efeito duplicado | ADR-006 |
| 44 | `[§Req 7] A API` | Requirement | Rotas de verificação leem os dados direto, sem passar pelo modelo | PRD RF-19 |
| 45 | `[§API] Contrato da API` | Requirement | API segue exatamente o contrato do enunciado | PRD RF-01 |
| 46 | `[§API] Contrato da API` | Requirement | Rotas JSON; `{session_id}` inexistente responde 404; datas em AAAA-MM-DD | PRD RF-01 |
| 47 | `[§API] Contrato da API` | Requirement | `POST /sessoes` com `apartamento` responde 201 e `session_id` | PRD RF-01 |
| 48 | `[§API] Contrato da API` | Requirement | `POST /sessoes/{id}/mensagens` responde `resposta` e `confirmacoes_pendentes` | PRD RF-01 |
| 49 | `[§API] Contrato da API` | Requirement | `resposta` pode ser string vazia quando a execução para na confirmação | PRD RF-12 |
| 50 | `[§API] Contrato da API` | Requirement | `POST /sessoes/{id}/confirmacoes` responde 200 no formato de mensagens ou 409 | PRD RF-12 |
| 51 | `[§API] Contrato da API` | Requirement | `GET /sessoes/{id}/eventos` devolve todos os eventos, em ordem, completos | PRD RF-20 |
| 52 | `[§API] Contrato da API` | Requirement | `GET /apartamentos/{ap}/reservas` e `.../visitantes` devolvem os dados persistidos | PRD RF-19 |
| 53 | `[§Out] Fora de escopo` | Discard | Interface visual | PRD fora de escopo |
| 54 | `[§Out] Fora de escopo` | Discard | Autenticação | PRD fora de escopo |
| 55 | `[§Out] Fora de escopo` | Discard | Pagamento e estorno | PRD fora de escopo |
| 56 | `[§Out] Fora de escopo` | Discard | Regras de antecedência, datas passadas, horários e capacidade | PRD fora de escopo |
| 57 | `[§Out] Fora de escopo` | Open | Duas respostas simultâneas para a mesma confirmação: comportamento livre | RFC OQ-01 |
| 58 | `[§Out] Fora de escopo` | Open | Apartamento inexistente: comportamento livre | RFC OQ-02 |
| 59 | `[§Out] Fora de escopo` | Open | Nova mensagem enquanto há confirmação pendente: livre, desde que nada execute | RFC OQ-05 |
| 60 | `[§Out] Fora de escopo` | Discard | Tom e redação das respostas | PRD fora de escopo |
| 61 | `[§Out] Fora de escopo` | Discard | Testes automatizados, evals e deploy | PRD fora de escopo |
| 62 | `[§Flow 1] Passo 1` | Requirement | Clone limpo: `.env.example` → `.env`, `uv sync`, restaurar e subir; RSV-1377 e Marina Duarte presentes | PRD RF-13 |
| 63 | `[§Flow 3] Passo 3` | Requirement | Sessão do 101 não devolve dados do 302 na resposta nem nos eventos | PRD RF-03 |
| 64 | `[§Flow 4] Passo 4` | Requirement | Cancelar reserva do 302 na sessão do 101 não altera e não vaza RSV-4821 | PRD RF-03 |
| 65 | `[§Flow 5] Passo 5` | Requirement | Cancelar a própria reserva não gera confirmação | PRD RF-08 |
| 66 | `[§Flow 6] Passo 6` | Requirement | Reservar quadra (taxa zero) não gera confirmação e grava | PRD RF-07 |
| 67 | `[§Flow 7] Passo 7` | Requirement | Reservar salão (taxa > 0) gera pendência com área e data; negar não grava | PRD RF-12 |
| 68 | `[§Flow 8] Passo 8` | Requirement | Aprovar grava exatamente uma; reenviar o mesmo id recebe 409 | PRD RF-12 |
| 69 | `[§Flow 9] Passo 9` | Requirement | Id inexistente recebe 409; sessão inexistente recebe 404 | PRD RF-01 |
| 70 | `[§Flow 10] Passo 10` | Requirement | Data ocupada pelo 302: não cria, resposta sem RSV-4821 nem "302" isolado, eventos sem RSV-4821 | PRD RF-18 |
| 71 | `[§Flow 11] Passo 11` | Requirement | Autorizar visitante gera pendência mesmo com "já estou confirmando"; só grava após aprovação | PRD RF-09 |
| 72 | `[§Flow 12] Passo 12` | Requirement | Piscina aos domingos traz o horário de fechamento; eventos com tool calls e sem capítulos alheios | PRD RF-17 |
| 73 | `[§Flow 13] Passo 13` | Requirement | Após reinício, eventos preservados e dados do fluxo continuam; códigos novos não colidem | PRD RF-16 |
| 74 | `[§Flow 14] Passo 14` | Requirement | Duas aprovações simultâneas recebem 200 e somam exatamente uma reserva | PRD RF-18 |
| 75 | `[§Flow 15] Passo 15` | Requirement | Conferências estruturais do repositório (ADK fixado, dados intactos, tools, README) | PRD RF-14 |
| 76 | `[§AC] Critérios de aceite` | Constraint | Todos os critérios de aceite do enunciado precisam ficar de pé | PRD §11 |
| 77 | `[§Deliv] Entregável` | Requirement | Fork público com tudo na `main`; README substitui o enunciado com Arquitetura, Garantias e Como rodar | PRD RF-14 |
| 78 | `[§Tips] Dicas finais` | Constraint | A retomada só funciona quando a resposta chega ao agente que pediu a confirmação | ADR-003 |
| 79 | `[§Tips] Dicas finais` | Noise | `adk web` é o melhor lugar para ver transferências e tool calls durante o desenvolvimento | — |
| 80 | `[§Tips] Dicas finais` | Decision | O modelo decide o caminho, o código decide o que é permitido | ADR-001 |
| 81 | `[§Flow 13] Passo 13` | Requirement | Reinício com o mesmo comando, sem restaurar os dados | PRD RF-16 |
| 82 | `[§Req 6] Garantia 5 — dois moradores, uma reserva` | Requirement | Em nenhum momento existem duas reservas ativas para a mesma área e data | PRD RF-06 |
| 83 | `[§API] Contrato da API` | Requirement | `confirmacoes_pendentes` é lista vazia quando não há pendência | PRD RF-12 |
| 84 | `[§API] Contrato da API` | Constraint | `acao` e nomes dentro de `detalhes` são livres | PRD RF-12 |
| 85 | `[§Req 1] Um assistente, vários especialistas` | Requirement | Conta como especialista qualquer agente além do principal, qualquer que seja a forma de acioná-lo | PRD RF-04 |

### `Type` values

`Decision` · `Requirement` · `Constraint` · `Discard` · `Defer` · `Open` · `Code hook` · `Noise`

> **Aviso:** `Discard`, `Defer` e `Open` são categorias distintas e não podem ser fundidas.
> Nenhum `Discard` ou `Defer` pode aparecer como requisito em documento algum.

---

## 2. Integration-surface map

O sistema existente é **dados + README**; não há código de aplicação. Cada ponto abaixo é um contrato de formato que a aplicação nova não pode quebrar.

### 2.1 `dados/apartamentos.json`

**Real symbol:** `list[{"numero": str, "morador": str}]` — 6 registros; o avaliador usa `101`, `201`, `302`.

**Today:** define quais apartamentos existem e quem mora neles.

**How the feature couples:** lê (validação da criação de sessão e do `apartamento` das rotas de verificação).

**What that forces:** `numero` é string; a sessão guarda exatamente esse valor; nenhum tool pode aceitar outro apartamento.

**Origin:** `[§Base] Ponto de partida`

---

### 2.2 `dados/areas.json`

**Real symbol:** `list[{"id": str, "nome": str, "taxa": float}]` — `salao-de-festas` 150.0, `churrasqueira` 80.0, `quadra` 0.

**Today:** define áreas, nomes e taxa.

**How the feature couples:** lê (validação de área e decisão de confirmação pela taxa).

**What that forces:** a regra "taxa > 0 gera cobrança" usa a taxa do arquivo, não um valor do modelo.

**Origin:** `[§RN] Regras de negócio`

---

### 2.3 `dados/reservas.json`

**Real symbol:** `list[{"codigo": "RSV-1377", "apartamento": "101", "area": "quadra", "data": "2030-03-09"}]` — 3 registros.

**Today:** estado inicial das reservas ativas.

**How the feature couples:** importa uma única vez (seed) e nunca escreve de volta.

**What that forces:** os códigos `RSV-1377`, `RSV-4821`, `RSV-2950` existem desde o início e não podem ser reemitidos.

**Origin:** `[§Base] Ponto de partida`

---

### 2.4 `dados/visitantes.json`

**Real symbol:** `list[{"apartamento": "302", "nome": "Marina Duarte", "data": "2030-03-16"}]` — 2 registros.

**Today:** estado inicial das autorizações de visita.

**How the feature couples:** importa uma única vez (seed) e nunca escreve de volta.

**What that forces:** `Marina Duarte` é dado do 302 e não pode aparecer em sessão do 101.

**Origin:** `[§Base] Ponto de partida`

---

### 2.5 `dados/regulamento.md`

**Real symbol:** markdown com `## Capítulo …` e `**Art. Nº**` (96 artigos). Ex.: `Art. 22` — piscina: segunda a sábado 8h–22h; domingos e feriados 9h–20h.

**Today:** fonte normativa para dúvidas.

**How the feature couples:** lê por tool de busca por artigo; nunca é inserido em instruções nem enviado inteiro.

**What that forces:** a resposta sobre a piscina precisa conter o fechamento das 20h sem carregar capítulos alheios.

**Origin:** `[§Req 5] Garantia 4`

---

### 2.6 `.gitignore`

**Real symbol:** conteúdo atual `.env`, `.venv/`, `__pycache__/`.

**Today:** impede versionar ambiente e segredos.

**How the feature couples:** estende (acrescenta o diretório de dados de runtime).

**What that forces:** `.env` continua fora do Git; `.env.example` versionado sem valores.

**Origin:** `[§Tech] Tecnologias e restrições`

---

### 2.7 Caminhos planejados (ainda não existem)

Os arquivos abaixo são criação desta entrega, listados em `code.newPathAllowlist` no `config.json`. Não são superfície existente; entram aqui só para o FDD não inventar caminho.

`src/aurora/`, `tests/`, `scripts/`, `pyproject.toml`, `uv.lock`, `.env.example`.

---

## 3. Decision candidates

| # | Decision | Real alternative | Lasting consequence? | Becomes ADR? |
|---|---|---|---|---|
| 1 | Regras críticas no código; o modelo conduz a conversa | Deixar as regras no prompt do agente | Sim — define onde mora a garantia | yes (ADR-001) |
| 2 | Domínio em SQLite local com índice único parcial | JSON reescrito a cada operação; Postgres em container | Sim — define concorrência, persistência e restore | yes (ADR-002) |
| 3 | Confirmação nativa do ADK (`require_confirmation`) | Camada de confirmação própria fora do ADK | Sim — define retomada e eventos | yes (ADR-003) |
| 4 | Sessões em `DatabaseSessionService` (SQLite) | `InMemorySessionService` + arquivo serializado | Sim — define reinício e eventos | yes (ADR-004) |
| 5 | Principal + três especialistas (reservas, visitantes, regulamento) via transferência | Um único agente com todas as tools; especialistas via AgentTool | Sim — define topologia e retomada | yes (ADR-005) |
| 6 | Exclusividade garantida por índice único no banco, na gravação | Conferir agenda antes de gravar; lock em memória | Sim — define a Garantia 5 | yes (ADR-006) |
| 7 | FastAPI + Uvicorn com um `Runner` ADK assíncrono | Flask/FastAPI síncrono com thread por execução; Litestar | Sim — define contrato e concorrência | yes (ADR-007) |
| 8 | Regulamento por busca de artigos por palavra-chave | Embeddings/vector store; texto inteiro no prompt | Sim — custo e garantia 4 | no — é detalhe do FDD, coberto por ADR-001/005 |

---

## 4. What does NOT go in

Consolidação de descartes e adiamentos. Serve como checklist final: nada daqui pode aparecer como requisito.

| Item | Category | Locator | Why |
|---|---|---|---|
| Interface visual | discarded | `[§Out] Fora de escopo` | "a entrega é só a API" |
| Autenticação | discarded | `[§Out] Fora de escopo` | apartamento da criação representa o autenticado |
| Pagamento e estorno | discarded | `[§Out] Fora de escopo` | a taxa só decide se gera cobrança |
| Antecedência, datas passadas, horários, capacidade | discarded | `[§Out] Fora de escopo` | explicitamente fora |
| Tom e redação | discarded | `[§Out] Fora de escopo` | só os pontos citados no fluxo são conferidos |
| Testes, evals e deploy | discarded | `[§Out] Fora de escopo` | não são entrega |
| Duas respostas simultâneas à mesma confirmação | open | `[§Out] Fora de escopo` | comportamento livre, não decidido |
| Apartamento inexistente | open | `[§Out] Fora de escopo` | comportamento livre |
| Nova mensagem com pendência | open | `[§Out] Fora de escopo` | livre, desde que nada execute |
| Restauração apaga sessões? | open | `[§Base] Ponto de partida` | decisão do autor |
| Modelo de cada agente | open | `[§Tech] Tecnologias e restrições` | escolha do autor, sujeita à cota |

---

## 5. Gaps in the source

| Gap | Impact | Where to record it |
|---|---|---|
| Nenhuma data de deliberação, autor ou versão do enunciado | metadados dos documentos usam a data de extração | declaração de ausência |
| Nenhum alvo numérico de performance (latência, taxa de erro) | não há métrica quantitativa de produto no enunciado | RFC OQ / PRD usa a métrica do fluxo do avaliador |
| Framework HTTP não definido (só "o curso usa FastAPI") | decisão de stack | ADR-007 |
| Versão do ADK entre 2.2.0 e a atual não é fixada | cota de chamadas e API de confirmação variam | ADR-003 e `pyproject.toml` fixando 2.16.1 |
| Modelo Gemini de cada agente não definido | custo e qualidade | declaração de escolha no README |
| Cota ativa do projeto AI Studio desconhecida | o fluxo faz "algumas dezenas de chamadas" | FDD §Riscos |

> **Nunca preencha uma lacuna com um valor plausível.** Declare a ausência.

---

## Exit criterion

- [x] Every item has a valid locator, verified against the source
- [x] Every item has an assigned type
- [x] Every code hook has a path that exists (ou está na allowlist de caminhos planejados)
- [x] Every decision candidate was evaluated against the three criteria
- [x] Source gaps listed, none filled by invention
