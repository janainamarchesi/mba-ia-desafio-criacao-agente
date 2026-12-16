# Specs — Spec Witness

O PRD decompõe a capacidade em nove features (`F01`–`F09`, ver `docs/PRD.md` §13 e `docs/prd_progress.json`). Cada feature é um ticket e deveria virar um `specs/<slug>/` com `SPEC.md`, `PLAN.md`, `CONTRACT.md` e `review/consolidated.md`.

**O que existe aqui:**

- `F07-confirmacao/` — pacote completo. É a feature com o maior risco arquitetural: a retomada da confirmação nativa do ADK depende da topologia, do serviço de sessão e da versão.
- As demais features foram implementadas diretamente a partir do PRD e do FDD, com verificação nos testes de `tests/`. O plano executável de todas elas está no [FDD](../docs/FDD.md) §4 e §5, e os critérios de aceite estão no PRD §15.

**Por que não há nove pacotes completos:** o FDD já carrega os fluxos, contratos e critérios das features de fundação, domínio, regulamento e API; duplicá-los em nove specs criaria a mesma informação em altitudes diferentes — exatamente o que o método proíbe. A única feature em que a duplicação não existia era a confirmação, porque o FDD depende de um comportamento experimental do ADK que precisava de prova isolada.

**Onde está a prova:**

| Feature | Prova |
| --- | --- |
| F01 | `tests/test_dominio.py` (seed), `scripts/fluxo_avaliador.py` passo 1 |
| F02 | `tests/test_dominio.py`, `tests/test_api_contrato.py` |
| F03 | `tests/test_regulamento.py` |
| F04 | `tests/test_regulamento.py::test_texto_do_regulamento_nao_esta_nas_instrucoes`, fluxo passo 15 |
| F05 | `tests/test_confirmacoes.py`, fluxo passo 13 |
| F06 | `tests/test_api_contrato.py`, fluxo passos 2–14 |
| F07 | `specs/F07-confirmacao/` |
| F08 | `tests/test_dominio.py::test_corrida_entre_threads_gera_exatamente_uma_reserva`, fluxo passo 14 |
| F09 | `scripts/fluxo_avaliador.py`, README |
