# ADR-004 — Sessões persistidas em SQLite (`DatabaseSessionService`)

> **Pergunta que este documento responde:** por que decidimos exatamente assim?

---

## Status

`Accepted`

**Data:** extração do enunciado em 2026-12-16.

---

## Contexto

A Garantia 3 exige que reiniciar a API não apague conversas nem dados: a mesma sessão continua, os eventos anteriores estão lá e novas mensagens funcionam (`[§Req 4] Garantia 3`). O avaliador anota a quantidade de eventos antes do reinício e confere depois (`[§Flow 13] Passo 13`). A Garantia 2 exige que o apartamento venha do estado da sessão, e a Garantia 1 exige que uma confirmação pendente continue válida depois do reinício.

O ADK oferece serviços de sessão em memória e persistentes. O enunciado alerta que, nos testes do time, "uma combinação que funcionava em memória falhou com a sessão persistida", e que a confirmação funcionou com sessão persistida em SQLite quando a resposta chegou ao agente certo (`[§Tips] Dicas finais`).

---

## Decisão

Adotamos `DatabaseSessionService` do ADK com SQLite (`sqlite+aiosqlite:///var/sessions.db`) como serviço único de sessão, configurado no `Runner`, com `App` resumível (ADR-003).

- O apartamento é gravado no `state` da sessão no momento da criação (`create_session(state={"apartamento": ...})`) e nunca é alterado por tool.
- Os eventos são lidos pela rota `GET /sessoes/{id}/eventos` diretamente do serviço de sessão.
- O comando de restauração apaga `var/sessions.db` junto com `var/aurora.db` — decisão registrada aqui (o enunciado deixa livre, `[§Base] Ponto de partida`).

---

## Alternativas Consideradas

### `InMemorySessionService` + serialização própria para disco

**O que era:** manter sessões em memória e salvar um snapshot em JSON no desligamento, recarregando na subida.

**Por que foi descartada:** não sobrevive a `Ctrl+C` abrupto (o avaliador para com `Ctrl+C`, `[§Flow 13] Passo 13`), não preserva a unicidade de eventos sob concorrência e não é o caminho que o enunciado diz ter funcionado com confirmação persistida.

**Trade-off:** ganharíamos zero dependência de banco de sessão, ao custo de perder eventos entre a última escrita e o desligamento — exatamente o que a garantia mede.

---

### Serviço de sessão externo (Vertex AI Session Service)

**O que era:** usar o serviço gerenciado de sessões do Google, que persiste fora do processo.

**Por que foi descartada:** exige credenciais e infraestrutura de nuvem além da chave do AI Studio, e o avaliador precisa rodar tudo localmente a partir de um `.env` com uma única chave.

**Trade-off:** ganharíamos durabilidade gerenciada e compartilhamento entre réplicas, ao custo de um pré-requisito de nuvem que o fluxo de avaliação não prevê.

---

## Consequências

### Positivas

- Reinício sem perda de eventos; a contagem do passo 13 se mantém.
- Confirmações pendentes sobrevivem ao reinício e podem ser decididas depois.
- Um único lugar (o banco de sessões) explica o histórico que o avaliador lê.

### Negativas

- Toda leitura de eventos é uma consulta ao banco antes de cada mensagem, o que adiciona latência.
- Dois arquivos SQLite precisam ser tratados como um par no backup e na restauração.
- O ADK grava eventos internos (checkpoints de resumibilidade) que aparecem na rota de eventos e precisam ser serializados sem quebrar o JSON.

### Trade-off explícito

> Aceitamos **latência de persistência a cada turno e dois bancos para restaurar** em troca de **uma conversa que não se perde no `Ctrl+C`**.

---

## Referências

- Fonte: `[§Req 4] Garantia 3`, `[§Flow 13] Passo 13`, `[§Base] Ponto de partida`
- Código existente: `dados/apartamentos.json` — fornece o `numero` gravado no state
- Relacionados: [ADR-002](ADR-002-dominio-em-sqlite.md), [ADR-003](ADR-003-confirmacao-nativa-do-adk.md)
