# Tracker — rastreabilidade do pacote

> **Pergunta que este documento responde:** de onde veio cada coisa?
> Varredura dos documentos prontos. Toda linha `ENUNCIADO` tem um localizador que resolve em `docs/sources/ENUNCIADO.md`; toda linha `CODIGO` aponta para um caminho que existe.

**Cobertura declarada (calculada pelo validador):** 78 de 78 = 100.0% dos localizadores de fonte resolvem; 5 de 5 = 100.0% dos caminhos de código existem.

---

## 1. PRD — requisitos funcionais

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| RF-01 | PRD §6 | Requisito | API segue exatamente o contrato, JSON, 404 e 409 | ENUNCIADO | [§API] Contrato da API |
| RF-02 | PRD §6 | Requisito | Regras críticas validadas em código antes da escrita | ENUNCIADO | [§Intro] Regra é regra |
| RF-03 | PRD §6 | Requisito | Apartamento definido na sessão; isolamento entre apartamentos | ENUNCIADO | [§Req 3] Garantia 2 — cada sessão pertence a um apartamento |
| RF-04 | PRD §6 | Requisito | Principal com no mínimo dois especialistas | ENUNCIADO | [§Req 1] Um assistente, vários especialistas |
| RF-05 | PRD §6 | Requisito | Cinco garantias implementadas em código | ENUNCIADO | [§Obj] Objetivo |
| RF-06 | PRD §6 | Requisito | No máximo uma reserva ativa por área e data | ENUNCIADO | [§RN] Regras de negócio |
| RF-07 | PRD §6 | Requisito | Taxa maior que zero gera cobrança | ENUNCIADO | [§RN] Regras de negócio |
| RF-08 | PRD §6 | Requisito | Cancelamento próprio sem confirmação | ENUNCIADO | [§RN] Regras de negócio |
| RF-09 | PRD §6 | Requisito | Autorização de visitante registra nome e data | ENUNCIADO | [§RN] Regras de negócio |
| RF-10 | PRD §6 | Requisito | Reservas e visitantes só lidos e gravados por tools | ENUNCIADO | [§Req 1] Um assistente, vários especialistas |
| RF-11 | PRD §6 | Requisito | Código de reserva novo, nunca reemitido | ENUNCIADO | [§RN] Regras de negócio |
| RF-12 | PRD §6 | Requisito | Confirmação de cobrança e acesso pela rota própria | ENUNCIADO | [§Req 2] Garantia 1 — cobrança ou acesso só com confirmação |
| RF-13 | PRD §6 | Requisito | Um comando de subida e um de restauração | ENUNCIADO | [§Obj] Objetivo |
| RF-14 | PRD §6 | Requisito | README com Arquitetura, Garantias e Como rodar | ENUNCIADO | [§Deliv] Entregável |
| RF-15 | PRD §6 | Requisito | Disponibilidade revela só livre/ocupada | ENUNCIADO | [§Req 3] Garantia 2 — cada sessão pertence a um apartamento |
| RF-16 | PRD §6 | Requisito | Reinício preserva sessão, eventos e dados | ENUNCIADO | [§Req 4] Garantia 3 — nada se perde no reinício |
| RF-17 | PRD §6 | Requisito | Regulamento respondido por consulta, não carregado | ENUNCIADO | [§Req 5] Garantia 4 — o regulamento é consultado, não carregado |
| RF-18 | PRD §6 | Requisito | Disputa simultânea termina com uma reserva | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| RF-19 | PRD §6 | Requisito | Rotas de verificação leem direto, sem modelo | ENUNCIADO | [§Req 7] A API |
| RF-20 | PRD §6 | Requisito | Eventos da sessão expostos completos e em ordem | ENUNCIADO | [§API] Contrato da API |

---

## 2. PRD — requisitos não funcionais

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| NFR-01 | PRD §7 | Restrição | Python 3.12+, uv, pyproject e uv.lock versionados | ENUNCIADO | [§Tech] Tecnologias e restrições |
| NFR-02 | PRD §7 | Restrição | ADK série 2, versão exata fixada, ≥ 2.2.0 | ENUNCIADO | [§Tech] Tecnologias e restrições |
| NFR-03 | PRD §7 | Restrição | Gemini com chave do Google AI Studio | ENUNCIADO | [§Tech] Tecnologias e restrições |
| NFR-04 | PRD §7 | Restrição | Nenhuma chave versionada | ENUNCIADO | [§Tech] Tecnologias e restrições |
| NFR-05 | PRD §7 | Restrição | Apartamento das tools vem da sessão, nunca do modelo | ENUNCIADO | [§Req 3] Garantia 2 — cada sessão pertence a um apartamento |
| NFR-06 | PRD §7 | Restrição | Eventos sem capítulos alheios; principal sem o regulamento | ENUNCIADO | [§Req 5] Garantia 4 — o regulamento é consultado, não carregado |
| NFR-07 | PRD §7 | Restrição | Exclusividade no instante da gravação | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| NFR-08 | PRD §7 | Restrição | dados/ imutável | ENUNCIADO | [§Base] Ponto de partida |
| NFR-09 | PRD §7 | Restrição | Respostas e eventos sem dado de outro apartamento | ENUNCIADO | [§Flow 3] Passo 3 |
| NFR-10 | PRD §7 | Restrição | A mesma sessão continua após o reinício, com os eventos anteriores | ENUNCIADO | [§Req 4] Garantia 3 — nada se perde no reinício |

---

## 3. PRD — escopo e métricas

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| SCOPE-01 | PRD §5.2 | Descarte | Interface visual fora de escopo | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-02 | PRD §5.2 | Descarte | Autenticação fora de escopo | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-03 | PRD §5.2 | Descarte | Pagamento e estorno fora de escopo | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-04 | PRD §5.2 | Descarte | Regras de antecedência, datas, horários e capacidade fora | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-05 | PRD §5.2 | Descarte | Tom e redação não avaliados | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-06 | PRD §5.2 | Descarte | Testes, evals e deploy fora da entrega | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-07 | PRD §5.2 | Em aberto | Duas respostas simultâneas à mesma confirmação | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-08 | PRD §5.2 | Em aberto | Apartamento inexistente | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-09 | PRD §5.2 | Em aberto | Mensagem nova com confirmação pendente | ENUNCIADO | [§Out] Fora de escopo |
| SCOPE-10 | PRD §5.2 | Em aberto | Restauração apaga sessões | ENUNCIADO | [§Base] Ponto de partida |
| MET-01 | PRD §4 | Requisito | 15 de 15 passos do fluxo do avaliador | ENUNCIADO | [§Flow] Fluxo do avaliador |
| MET-02 | PRD §4 | Requisito | Zero ocorrências de RSV-4821 em sessão do 101 | ENUNCIADO | [§Flow 3] Passo 3 |
| MET-03 | PRD §4 | Requisito | Exatamente uma reserva na disputa concorrente | ENUNCIADO | [§Flow 14] Passo 14 |

---

## 4. RFC — alternativas e questões em aberto

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| ALT-01 | RFC §5.1 | Descarte | Regras no prompt foram descartadas | ENUNCIADO | [§Intro] Regra é regra |
| ALT-02 | RFC §5.2 | Descarte | Confirmação própria fora do ADK foi descartada | ENUNCIADO | [§Req 2] Garantia 1 — cobrança ou acesso só com confirmação |
| ALT-03 | RFC §5.3 | Descarte | Conferir agenda antes de gravar foi descartado | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| OQ-01 | RFC §6 | Em aberto | Segunda resposta simultânea à mesma confirmação | ENUNCIADO | [§Out] Fora de escopo |
| OQ-02 | RFC §6 | Em aberto | Apartamento inexistente na criação e na verificação | ENUNCIADO | [§Out] Fora de escopo |
| OQ-03 | RFC §6 | Em aberto | Restauração apaga sessões | ENUNCIADO | [§Base] Ponto de partida |
| OQ-04 | RFC §6 | Em aberto | Modelo Gemini por agente | ENUNCIADO | [§Tech] Tecnologias e restrições |
| OQ-05 | RFC §6 | Em aberto | Nova mensagem com pendência | ENUNCIADO | [§Out] Fora de escopo |

---

## 5. FDD — fluxos, contratos e erros

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| FDD-4.1 | FDD §4.1 | Requisito | Criação de sessão devolve session_id a partir de {"apartamento"} | ENUNCIADO | [§API] Contrato da API |
| FDD-4.2 | FDD §4.2 | Requisito | Mensagem sem confirmação devolve resposta e pendências | ENUNCIADO | [§API] Contrato da API |
| FDD-4.3 | FDD §4.3 | Requisito | Tool com confirmação pausa antes de executar | ENUNCIADO | [§Req 2] Garantia 1 — cobrança ou acesso só com confirmação |
| FDD-4.4 | FDD §4.4 | Requisito | Decisão devolvida ao agente que pausou | ENUNCIADO | [§Tips] Dicas finais |
| FDD-4.5 | FDD §4.5 | Restrição | Exclusividade garantida na transação | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| FDD-4.6 | FDD §4.6 | Requisito | Reinício preserva contagem de eventos | ENUNCIADO | [§Flow 13] Passo 13 |
| FDD-4.7 | FDD §4.7 | Requisito | Regulamento devolve só artigos relevantes | ENUNCIADO | [§Req 5] Garantia 4 — o regulamento é consultado, não carregado |
| CTR-01 | FDD §5.1 | Contrato | POST /sessoes | ENUNCIADO | [§API] Contrato da API |
| CTR-02 | FDD §5.2 | Contrato | POST /sessoes/{id}/mensagens | ENUNCIADO | [§API] Contrato da API |
| CTR-03 | FDD §5.3 | Contrato | POST /sessoes/{id}/confirmacoes | ENUNCIADO | [§API] Contrato da API |
| CTR-04 | FDD §5.4 | Contrato | GET /sessoes/{id}/eventos | ENUNCIADO | [§API] Contrato da API |
| CTR-05 | FDD §5.5 | Contrato | GET /apartamentos/{ap}/reservas e /visitantes | ENUNCIADO | [§API] Contrato da API |
| ERR-01 | FDD §6.1 | Requisito | 404 para sessão inexistente | ENUNCIADO | [§API] Contrato da API |
| ERR-02 | FDD §6.1 | Requisito | 409 para confirmação não pendente | ENUNCIADO | [§Flow 9] Passo 9 |
| ERR-03 | FDD §6.2 | Restrição | Conflito de agenda é resultado de domínio | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |

---

## 6. ADRs — decisões

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| ADR-001 | ADR-001 | Decisão | Regras no código, modelo conduz | ENUNCIADO | [§Tips] Dicas finais |
| ADR-002 | ADR-002 | Decisão | Onde guardar as mudanças é decisão do autor | ENUNCIADO | [§Base] Ponto de partida |
| ADR-003 | ADR-003 | Decisão | Confirmação nativa do ADK | ENUNCIADO | [§Req 2] Garantia 1 — cobrança ou acesso só com confirmação |
| ADR-004 | ADR-004 | Decisão | Sessões em SQLite | ENUNCIADO | [§Req 4] Garantia 3 — nada se perde no reinício |
| ADR-005 | ADR-005 | Decisão | Principal distribui trabalho para especialistas (mínimo dois) | ENUNCIADO | [§Req 1] Um assistente, vários especialistas |
| ADR-006 | ADR-006 | Decisão | Exclusividade válida no instante da gravação | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| ADR-007 | ADR-007 | Decisão | FastAPI com Runner único | ENUNCIADO | [§Tech] Tecnologias e restrições |

---

## 7. PRD — riscos

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| RISK-1 | PRD §10 | Restrição | Retomada da confirmação com sessão persistida | ENUNCIADO | [§Tips] Dicas finais |
| RISK-2 | PRD §10 | Restrição | O fluxo do avaliador faz algumas dezenas de chamadas ao modelo | ENUNCIADO | [§Tech] Tecnologias e restrições |
| RISK-3 | PRD §10 | Restrição | Vazamento de dado alheio na resposta | ENUNCIADO | [§Flow 3] Passo 3 |

---

## 8. Código e dados existentes

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| CODE-01 | FDD §10.1 | Restrição | Formato de apartamentos | CODIGO | dados/apartamentos.json |
| CODE-02 | FDD §10.2 | Restrição | Formato de áreas e taxa | CODIGO | dados/areas.json |
| CODE-03 | FDD §10.3 | Restrição | Estado inicial das reservas | CODIGO | dados/reservas.json |
| CODE-04 | FDD §10.4 | Restrição | Estado inicial dos visitantes | CODIGO | dados/visitantes.json |
| CODE-05 | FDD §10.5 | Restrição | Artigos do regulamento | CODIGO | dados/regulamento.md |

---

## 9. Features do PRD

| ID | Documento | Tipo | Conteúdo (resumo) | Fonte | Localização |
|---|---|---|---|---|---|
| F01 | PRD §13 | Requisito | Fundação, SQLite, seed e restauração | ENUNCIADO | [§Obj] Objetivo |
| F02 | PRD §13 | Requisito | Domínio de reservas e visitantes | ENUNCIADO | [§RN] Regras de negócio |
| F03 | PRD §13 | Requisito | Regulamento consultável | ENUNCIADO | [§Req 5] Garantia 4 — o regulamento é consultado, não carregado |
| F04 | PRD §13 | Requisito | Agentes e tools | ENUNCIADO | [§Req 1] Um assistente, vários especialistas |
| F05 | PRD §13 | Requisito | Sessão persistente e Runner | ENUNCIADO | [§Req 4] Garantia 3 — nada se perde no reinício |
| F06 | PRD §13 | Requisito | API do contrato | ENUNCIADO | [§API] Contrato da API |
| F07 | PRD §13 | Requisito | Confirmação de cobrança e acesso | ENUNCIADO | [§Req 2] Garantia 1 — cobrança ou acesso só com confirmação |
| F08 | PRD §13 | Requisito | Concorrência de reserva | ENUNCIADO | [§Req 6] Garantia 5 — dois moradores, uma reserva |
| F09 | PRD §13 | Requisito | README, fluxo do avaliador e verificação | ENUNCIADO | [§Deliv] Entregável |

---

## 10. Derivações (fora da tabela)

Itens elaborados pelo autor, sem origem literal no enunciado. Ficam aqui para que a tabela principal não os apresente como fato.

| Item | Onde aparece | Por que é derivação |
|---|---|---|
| Biblioteca de validação Pydantic | FDD §5 | o enunciado não nomeia biblioteca |
| `busy_timeout` de 5 s | FDD §7 | parâmetro técnico escolhido, não ditado |
| Métricas `aurora_*` | FDD §8 | observabilidade proposta, não exigida |
| Estrutura de diretórios `src/aurora/` | FDD §10 | organização do autor |
| 10 tentativas de regeneração de código | FDD §7 | valor escolhido |
| Script `scripts/fluxo_avaliador.py` | PRD §12 | ferramenta de prova criada pelo autor |
| SQLite como armazenamento de domínio | ADR-002 | a fonte deixa o armazenamento livre |
| Índice único parcial como mecanismo de exclusividade | ADR-006 | a fonte exige o efeito, não nomeia o mecanismo |
| Três especialistas (a fonte exige no mínimo dois) | ADR-005 | número escolhido pelo autor |
| Validação do apartamento na criação da sessão | FDD §4.1 | a fonte deixa o comportamento livre |
| Cota do modelo como risco | PRD §10 | a fonte só informa a ordem de grandeza das chamadas |
| `gemini-2.5-flash` como modelo padrão | RFC §6, FDD §9 | a fonte deixa o modelo a cargo do autor |
