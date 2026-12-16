# Processo — como este pacote foi produzido

> Este arquivo responde **como** o trabalho foi feito. O produto está no [PRD](PRD.md); a arquitetura, no [RFC](RFC.md) e no [FDD](FDD.md).

---

## 1. Sobre o desafio

O desafio pede um assistente virtual para o Residencial Aurora: reservas, cancelamentos, autorização de visitantes e dúvidas sobre o regulamento, expostos por uma API Python em `http://localhost:8000`, com cinco garantias implementadas em código. O enunciado está espelhado em [sources/ENUNCIADO.md](sources/ENUNCIADO.md), com um localizador por seção.

Este repositório é um fork de `devfullcycle/mba-ia-desafio-criacao-agente`. Os arquivos de `dados/` são os do repositório base e não foram alterados.

---

## 2. Ferramentas de IA usadas

| Ferramenta | Papel |
|---|---|
| Claude Code | sessão Elephant: leitura da fonte, base de evidências, escrita dos documentos, implementação e verificação |
| Chain of Custody (`repos/chain-of-custody`) | método e skills `design-docs`, `design-docs-evidence`, `design-docs-write`, `design-docs-validate`; validador mecânico `verify.mjs` |
| Spec Witness (`repos/spec-witness`) | método e skills `witness-prd`, `witness-spec`, `witness-spec-review`, `witness-plan`, `witness-implement`, `witness-verify` |
| Subagentes Goldfish | revisão em contexto limpo, somente leitura |

Nenhuma pessoa além da autora participou das decisões; quando uma decisão tinha mais de uma resposta defensável, ela foi registrada como ADR com a alternativa descartada.

---

## 3. Fluxo adotado

```
F0  fonte e escopo        docx → ENUNCIADO.md com localizadores
F1  base de evidências    EVIDENCE.md: 85 fatos classificados + mapa de integração
F2  decisões              7 ADRs
F3  proposta              RFC com alternativas e questões em aberto
F4  implementação         FDD com fluxos, contratos, erros e observabilidade
F5  produto               PRD com métricas, requisitos e escopo
F6  rastreabilidade       TRACKER.md
F7  processo              este arquivo
F8  validação             validador mecânico + protocolo Goldfish
```

A ordem não foi arbitrária: os ADRs vieram antes do RFC para que a proposta não reabrisse decisões; o PRD veio por último entre os grandes porque consolida o que já estava decidido.

---

## 4. Prompts usados

Foram usados prompts de operação, não de geração livre. Os dois que mais mudaram o resultado:

**1. Extração com localizador obrigatório**

```
Leia o enunciado inteiro e produza a tabela de evidências.
Cada linha precisa de: localizador [§...], tipo (Decision, Requirement,
Constraint, Discard, Defer, Open, Code hook, Noise) e destino.
Se uma frase não puder receber localizador, ela não entra.
Discard, Defer e Open são categorias diferentes; não funda.
```

**2. Crítica antagonista em contexto limpo**

```
Você não participou da conversa. Leia apenas este documento.
Liste contradições, decisões ausentes, casos de borda não tratados
e afirmações sem suporte. Não elogie. Aponte o que falta.
Para cada achado: severidade, localização e pergunta.
```

---

## 5. Iterações e correções

1. **A extração inicial do `.docx` perdia acentuação** ao ser lida com a codificação padrão do terminal. A correção foi converter o `document.xml` para UTF-8 explícito e escrever o markdown com `fs.writeFileSync(..., 'utf8')`, depois conferir o arquivo com um leitor UTF-8, não com `Get-Content`.

2. **O primeiro `ENUNCIADO.md` não tinha localizadores por seção**, o que impediria o tracker de fechar. A correção foi gerar o espelho com um localizador `[§...]` por seção e um índice de linhas, mantendo o texto verbatim.

3. **O FDD citava `ResumabilityConfig(is_required=True)`**, um parâmetro que não existe. O erro veio de memória, não da documentação; foi corrigido para `is_resumable=True` depois de conferir a documentação oficial do ADK.

4. **A primeira configuração do validador apontava `README.md` como documento de processo**, mas o entregável exige que o README seja o manual do produto. A correção foi separar: `docs/PROCESSO.md` para o processo e `README.md` para Arquitetura, Garantias e Como rodar.

5. **O teste de confirmação assumia que o `id` da pendência era o `id` da chamada original** (`call-salao`). O ADK gera um `id` próprio para a chamada `adk_request_confirmation` (`adk-<uuid>`); o teste falhou e a API já usava o id correto do evento. A correção foi capturar o id real da pendência no teste — e a lição entrou no FDD §4.4.

6. **A revisão de procedência mostrou derivação vestida de fonte** em seis linhas do tracker (SQLite, índice único, três especialistas, "em disco", cota). A correção foi reescrever os resumos para o que a fonte realmente diz e mover o mecanismo para o apêndice de derivações.

7. **O ambiente local em Python 3.12 bloqueia a DLL do SQLAlchemy** por uma política de Controle de Aplicativo do Windows; o mesmo projeto roda em 3.15. É um limite da máquina, não do projeto, e ficou registrado como *não verificado* no ambiente 3.12.

8. **A primeira execução real do fluxo expôs quatro defeitos que os testes determinísticos não pegariam.** O modelo enviava `"salão de festas"` em vez de `salao-de-festas`; a data vinha como `20/04/2030`; em um turno ele chamava a tool de confirmação duas vezes, deixando uma pendência não retomável; e um turno voltou vazio, sem evento nenhum. As correções foram: resolução de área e data na borda da tool, canonização dos `detalhes` da pendência, exposição apenas da pendência mais recente por ação e repetição de turno vazio. Depois disso, os 15 passos passaram em sequência, incluindo reinício e aprovações simultâneas.

9. **A cota do free tier (15/min) derrubava turnos com 429.** Além do retry do ADK, o projeto passou a limitar as chamadas a 12/min em `src/aurora/agents/modelo.py`. O fluxo ficou mais lento e estável — exatamente o trade-off que o ADR-005 já previa.

10. **A revisão da entrega apontou que o corte do artigo parava só no próximo `Art.`.** O Art. 20 carregava o título "Capítulo IV: Piscina" e a busca completava a lista com artigos de outros capítulos, levando assunto alheio aos eventos. A correção corta o texto também no próximo título `##` e restringe a resposta ao capítulo mais relevante. Verificado ao vivo: a pergunta sobre a piscina devolveu 9h–20h e nenhum trecho de "sinos de vento" ou do Capítulo III.

---

## 6. Como navegar

- [PRD](PRD.md) — por quê e o quê.
- [RFC](RFC.md) — a proposta e o que está em aberto.
- [FDD](FDD.md) — como construir.
- [ADRs](adrs/) — por que exatamente assim.
- [TRACKER](TRACKER.md) — de onde veio cada item.
- [EVIDENCE](EVIDENCE.md) — a tabela de fatos que originou tudo.
- `specs/` — spec, plano e contrato de cada feature.
