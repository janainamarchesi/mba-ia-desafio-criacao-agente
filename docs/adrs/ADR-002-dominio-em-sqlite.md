# ADR-002 — Domínio em SQLite local, semeado a partir de `dados/`

> **Pergunta que este documento responde:** por que decidimos exatamente assim?

---

## Status

`Accepted`

**Data:** extração do enunciado em 2026-12-16.

---

## Contexto

O repositório base traz o estado inicial do condomínio em arquivos JSON e um regulamento em markdown, e diz que esses arquivos "não podem ser alterados" (`[§Base] Ponto de partida`). As mudanças feitas pelo assistente precisam sobreviver ao reinício, aparecer nas rotas de verificação e não violar a exclusividade de reserva sob concorrência. O enunciado deixa o armazenamento livre, desde que um serviço externo, se houver, suba com um comando documentado.

Há duas responsabilidades distintas: estado inicial imutável (os arquivos) e estado mutável (reservas, visitantes, códigos emitidos).

---

## Decisão

Adotamos **SQLite local**, em dois bancos separados por responsabilidade:

- `var/aurora.db` — domínio: `reservas`, `visitantes`, `codigos_emitidos`. Semeado a partir de `dados/*.json` apenas quando o banco ainda não existe.
- `var/sessions.db` — sessões e eventos do ADK (ADR-004).

Os arquivos de `dados/` são lidos para validação (apartamentos, áreas) e para seed uma única vez; nunca são reescritos. O comando de restauração apaga os dois bancos e re-semeia.

O banco de domínio usa transações `BEGIN IMMEDIATE` e um índice único parcial (ADR-006).

---

## Alternativas Consideradas

### JSON reescrito a cada operação

**O que era:** manter reservas e visitantes nos próprios arquivos JSON, com escrita atômica (arquivo temporário + rename).

**Por que foi descartada:** o enunciado proíbe alterar `dados/` — a entrega precisa provar que os arquivos continuam idênticos ao repositório base (`[§Flow 15] Passo 15`). Além disso, a exclusividade sob concorrência exigiria um lock de arquivo fora do processo, frágil e difícil de provar.

**Trade-off:** ganharíamos zero dependências de banco, ao custo de violar a imutabilidade do estado inicial e de não ter garantia atômica de exclusividade.

---

### PostgreSQL em container

**O que era:** subir um Postgres via `docker compose` e usar `SELECT ... FOR UPDATE` ou restrição de exclusão.

**Por que foi descartada:** exige que o avaliador tenha Docker e suba um serviço antes de restaurar; o ganho de concorrência não é necessário para o volume do desafio. SQLite já oferece serialização de escrita e índice único.

**Trade-off:** ganharíamos escalabilidade e concorrência de múltiplos processos, ao custo de uma dependência operacional que o avaliador precisa cumprir antes de qualquer teste.

---

## Consequências

### Positivas

- O estado inicial permanece intocável e verificável por `git status`.
- Um único comando de restauração devolve o condomínio ao estado dos arquivos.
- A exclusividade é uma propriedade do banco, não da aplicação.

### Negativas

- Um único escritor por vez no SQLite: aprovações concorrentes esperam na fila (`busy_timeout`).
- O banco é local ao processo/máquina; não há compartilhamento entre réplicas.
- Dois bancos (domínio e sessões) precisam ser restaurados juntos para um estado limpo coerente.

### Trade-off explícito

> Aceitamos **serialização de escrita e ausência de escala horizontal** em troca de **imutabilidade do estado inicial e exclusividade provada sem serviço externo**.

---

## Referências

- Fonte: `[§Base] Ponto de partida`, `[§Tech] Tecnologias e restrições`
- Código existente: `dados/reservas.json`, `dados/visitantes.json`, `dados/apartamentos.json`, `dados/areas.json`
- Relacionados: [ADR-004](ADR-004-sessoes-em-sqlite.md), [ADR-006](ADR-006-exclusividade-na-gravacao.md)
