# ADR-006 — Exclusividade garantida na gravação por índice único parcial

> **Pergunta que este documento responde:** por que decidimos exatamente assim?

---

## Status

`Accepted`

**Data:** extração do enunciado em 2026-12-16.

---

## Contexto

A Garantia 5 descreve a corrida mais difícil do desafio: dois moradores pedem a mesma área na mesma data, aprovam a cobrança ao mesmo tempo, e exatamente uma reserva pode vencer. O enunciado é explícito: "Conferir a agenda antes de gravar não resolve sozinho: entre a conferência e a gravação, a outra reserva pode entrar. A exclusividade precisa valer no instante em que a reserva é gravada" (`[§Req 6] Garantia 5`). As duas aprovações precisam responder 200; a perdedora recebe uma resposta normal, sem erro de servidor.

A regra de negócio é "cada área aceita no máximo uma reserva por data" (`[§RN] Regras de negócio`).

---

## Decisão

A exclusividade é uma **restrição do banco**, não uma verificação da aplicação:

- `CREATE UNIQUE INDEX ux_reserva_ativa ON reservas(area, data) WHERE ativa = 1;` — índice parcial que ignora reservas canceladas.
- A gravação acontece em `BEGIN IMMEDIATE`: a primeira transação a obter o lock de escrita insere; a segunda tenta inserir e recebe violação do índice único.
- A violação é traduzida em resultado de domínio (`conflito: data_já_ocupada`), devolvido como texto normal pela tool; o modelo responde "essa data já está ocupada" sem citar o código da reserva nem o apartamento que a detém.
- A conferência prévia (`verificar_disponibilidade`) continua existindo para a conversa, mas não é a garantia.

Códigos de reserva: `codigos_emitidos(codigo TEXT PRIMARY KEY)` recebe o código gerado na mesma transação; uma colisão gera novo código. Assim, nenhum código — ativo ou cancelado — é reemitido.

---

## Alternativas Consideradas

### Conferir a agenda e só depois gravar

**O que era:** a tool consulta `reservas` e, se livre, insere; dois pedidos simultâneos poderiam ambos ver "livre".

**Por que foi descartada:** é exatamente a janela que o enunciado nomeia. Sob concorrência real, uma checagem sem lock não garante nada.

**Trade-off:** ganharíamos uma mensagem de conflito mais cedo e igualmente simples, ao custo de a garantia ser falsa sob corrida.

---

### Lock em memória (`asyncio.Lock`) por (área, data)

**O que era:** serializar as gravações dentro do processo com um lock em memória.

**Por que foi descartada:** vale apenas para um processo; não protege contra outro processo ou reinício, e não é verificável por inspeção do banco. O avaliador confere a exclusividade estrutural (`[§Flow 15] Passo 15`).

**Trade-off:** ganharíamos simplicidade e zero mudança de schema, ao custo de a garantia depender de haver uma única instância e de um único processo.

---

## Consequências

### Positivas

- A garantia é atômica e sobrevive a qualquer reinício ou processo concorrente.
- A perdedora responde 200 com uma recusa de negócio — sem erro de servidor (`[§Flow 14] Passo 14`).
- Cancelar não bloqueia a data para sempre, porque o índice é parcial.

### Negativas

- SQLite serializa escritas: a segunda aprovação espera o lock (`busy_timeout`), adicionando latência à resposta.
- O erro de Integridade precisa ser capturado com precisão; qualquer outro erro do banco não pode virar resposta de conflito.
- O schema ganha um índice que precisa ser criado também na restauração.

### Trade-off explícito

> Aceitamos **latência de escrita serializada** em troca de **uma exclusividade que se prova no banco, não na esperança**.

---

## Referências

- Fonte: `[§Req 6] Garantia 5`, `[§RN] Regras de negócio`, `[§Flow 14] Passo 14`
- Código existente: `dados/reservas.json` — o estado inicial com três códigos que não podem ser reemitidos
- Relacionados: [ADR-002](ADR-002-dominio-em-sqlite.md), [ADR-003](ADR-003-confirmacao-nativa-do-adk.md)
