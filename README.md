# Marketing Demand Harness

AI Agent Harness que transforma pedidos informais ao Marketing em demandas completas, validadas, priorizadas, atribuídas e aprovadas antes de virar tarefa.

**Princípio:** o LLM só interpreta; o harness decide (estados, regras, validação, guardrails, aprovação humana e auditoria).

## Documentos

- [`SPEC.md`](SPEC.md) — especificação completa.
- [`CLAUDE.md`](CLAUDE.md) — instruções para o agente de código.
- [`TASKS.md`](TASKS.md) — plano de implementação e progresso.
- [`config/`](config) — regras de marca, tipos de demanda, equipe, prioridade e guardrails.

## Requisitos

- Python 3.12+ (testado em 3.14)
- Node.js 20+ e npm
- Docker com `docker compose` (para o PostgreSQL 16)
- `make`

## Como rodar

```bash
cp .env.example .env        # sem chave da Anthropic, troque para LLM_PROVIDER=fake
make setup                  # cria backend/.venv e instala as deps do backend e do frontend
make db                     # sobe o Postgres (docker compose)
make migrate                # alembic upgrade head
make dev                    # API em http://localhost:8000 e UI em http://localhost:3000
```

### Comandos

| Comando | O que faz |
|---|---|
| `make setup` | Cria o venv em `backend/.venv` e instala as dependências do backend (`pip install -e ".[dev]"`) e do frontend (`npm install`). |
| `make db` | Sobe o PostgreSQL 16 com `docker compose up -d --wait db`. |
| `make migrate` | Aplica as migrações (`alembic upgrade head`). |
| `make dev` | Sobe o backend (uvicorn, porta 8000) e o frontend (Next.js, porta 3000) juntos. |
| `make test` | Testes do frontend (vitest) e depois do backend (pytest com cobertura). Sobe o banco antes. |
| `make lint` | `ruff check`, `ruff format --check` e `mypy` no backend; `eslint` e `tsc --noEmit` no frontend. |
| `make llm-smoke` | Uma chamada real ao LLM, sem fallback (veja abaixo). |
| `make eval-llm` | Mede a acurácia da classificação com o LLM real (AC02, meta ≥ 90%). |

## Arquitetura

O LLM só **interpreta** a mensagem. Tudo o que é decisão (estado, score, prioridade, responsável, criação de tarefa) sai de código determinístico e das regras em `config/`.

```
Navegador (Next.js, frontend/)
      │  HTTP/JSON
      ▼
API FastAPI (app/api/routes.py)
      │
      ▼
services/pipeline.py ── orquestra a demanda pela state machine (core/state_machine.py)
      │
      ├─ llm/ ............ interpreta o texto: anthropic_client (real) ou fake_client;
      │                    fallback.py cai no Fake se a API falhar
      │                    → saída validada pelo schema LLMInterpretation (schemas/llm.py)
      │
      ├─ engines/ ........ funções puras, sem I/O, sem LLM e sem banco
      │    guardrails → rules → validator → score → priority → assignment
      │    → dependency → dedupe → briefing
      │
      ├─ Approval Gate ... nenhuma tarefa é criada sem APPROVED pelo gestor
      │
      ├─ integrations/ ... local (MKT-<n>, padrão) ou asana
      │
      └─ services/audit.py → tabela audit_log (toda ação relevante)

config/*.json ── marcas, tipos de demanda, equipe, prioridades e guardrails
PostgreSQL ───── demandas, mensagens, tarefas e audit_log (SQLAlchemy 2 + Alembic)
```

| Pasta | Papel |
|---|---|
| `config/` | Regras de negócio editáveis sem mexer no código. |
| `backend/app/core/` | Settings (`.env`), loader de `config/*.json`, banco e state machine. |
| `backend/app/schemas/` | Modelos Pydantic da demanda, da interpretação do LLM e da API. |
| `backend/app/llm/` | Interface `LLMClient`, cliente Anthropic, `FakeLLMClient`, prompts e fallback. |
| `backend/app/engines/` | Guardrails, Rule Engine, validação, Briefing Score, prioridade, atribuição, dependências, duplicidade e briefing final. |
| `backend/app/services/` | Pipeline, triagem, auditoria e casos de uso da API. |
| `backend/app/integrations/` | Gerenciador de tarefas: local ou Asana. |
| `backend/app/cli/` | `llm_smoke` e `eval_llm`. |
| `frontend/` | Next.js 15 + React 19 + Tailwind: Nova demanda, Demanda, Quadro de tarefas e Registro. |

Decisões de projeto em [`docs/decisions.md`](docs/decisions.md).

## Fluxo na tela (caso 06)

Pedido: *"Preciso de uma arte da Krona para amanhã."*, feito com `LLM_PROVIDER=fake` e o gerenciador de tarefas local.

**1. Nova demanda.** A pessoa descreve o pedido do jeito dela.

![Tela Nova demanda com o pedido preenchido](docs/img/01-nova-demanda.png)

**2. Perguntas e chips.** O harness pergunta só o que falta para o briefing e oferece as marcas válidas como chips. O Briefing Score começa em 18%.

![Chat com as perguntas do harness e os chips de marca](docs/img/02-perguntas-chips.png)

**3. Ficha completa e Approval Gate.** Com o briefing em 100%, a demanda espera a aprovação. O gestor vê título, responsável, prioridade e prazo, cada um com a origem (Harness, IA ou Gestor).

![Approval Gate com o briefing completo](docs/img/03-ficha-completa.png)

**4. Tarefa bloqueada.** Depois da aprovação, a tarefa `MKT-1` nasce bloqueada pela dependência "Aprovação de preço" (Compras).

![Quadro de tarefas com a tarefa bloqueada](docs/img/05-tarefa-bloqueada.png)

**5. Tarefa desbloqueada.** Com a dependência resolvida, a tarefa fica Aberta.

![Quadro de tarefas com a tarefa aberta](docs/img/06-tarefa-desbloqueada.png)

**6. Registro.** O audit log mostra cada passo, com o ator (Usuário, Harness ou Gestor) e os valores antes e depois.

![Registro da demanda no audit log](docs/img/07-registro.png)

**7. Alerta de duplicidade.** Um segundo pedido igual mostra a tarefa aberta parecida e deixa o gestor escolher **Usar existente** ou **Criar nova**.

![Approval Gate com alerta de tarefa duplicada](docs/img/08-alerta-duplicidade.png)

### Telas

Com `make dev` rodando, abra <http://localhost:3000>:

- **Nova demanda** (`/`): nome, departamento e o pedido em texto livre.
- **Demanda** (`/demandas/<id>`): o chat à esquerda (com chips de marca e de confirmação de tipo) e a ficha ao lado (estado, Briefing Score, campos com a origem, faltantes e triagem). Quando a demanda chega à aprovação, aparece o **Approval Gate** (título, responsável, prioridade, prazo e score) com **Aprovar e criar**, **Editar** (prioridade, responsável e prazo, com origem Gestor) e **Cancelar**. Se houver tarefa aberta parecida, o alerta oferece **Usar existente** ou **Criar nova**.
- **Quadro de tarefas** (`/tarefas`): tarefas com status Aberta, Bloqueada ou Concluída. O detalhe mostra o briefing, as dependências (com **Resolver**), **Concluir tarefa** e o histórico da demanda.
- **Registro** (`/registro`): o audit log inteiro, do mais recente ao mais antigo. `/registro?demanda=<id>` mostra só uma demanda.

O frontend chama a API em `http://localhost:8000` (mude com `NEXT_PUBLIC_API_URL` em `frontend/.env.local`). A API aceita o navegador vindo de `CORS_ORIGINS` (padrão `http://localhost:3000`). Para testar sem gastar com o LLM, use `LLM_PROVIDER=fake` no `.env`.

## Resultado do `make test`

Rodada de 2026-12-07, Python 3.14.4, com o Postgres do `docker compose` e `LLM_PROVIDER=fake`. Nenhum teste chama a API da Anthropic nem a do Asana.

```
# frontend (vitest)
 Test Files  9 passed (9)
      Tests  94 passed (94)

# backend (pytest --cov), trecho da cobertura
app/engines/assignment.py         75      0   100%
app/engines/briefing.py           71      0   100%
app/engines/dedupe.py             69      0   100%
app/engines/dependency.py         43      0   100%
app/engines/guardrails.py        106      0   100%
app/engines/priority.py           93      0   100%
app/engines/rules.py             132      0   100%
app/engines/score.py              22      0   100%
app/engines/validator.py          66      0   100%
------------------------------------------------------------
TOTAL                           2686     15    99%
============================= 716 passed in 38.71s =============================
============================== Testes pulados: 0 ===============================
```

- **Frontend:** 94 testes em 9 arquivos, incluindo o fluxo do caso 06 na UI (`frontend/tests/case06-flow.test.tsx`).
- **Backend:** 716 testes, 0 pulados, cobertura total de 99% e de 100% em `app/engines` (a SPEC §19 pede ≥ 80%). Os casos 01–06 rodam de ponta a ponta em `tests/test_e2e_cases.py`.
- `tests/test_readme.py` falha se este README apontar para uma imagem que não existe.

## LLM real da Anthropic (opcional)

O sistema funciona sem chave da API da Anthropic: a interpretação usa o `FakeLLMClient`, que segue regras fixas, e os testes automáticos nunca chamam a API. Sem chave, deixe no `.env`:

```
LLM_PROVIDER=fake
```

Com `LLM_PROVIDER=anthropic` e sem chave, o sistema também funciona. Mas cada mensagem tenta a API, falha e cai no Fake, e isso fica registrado como `llm_fallback` no audit.

### Rodada manual com o LLM real (T16)

Quando houver uma chave, para testar com o modelo de verdade:

1. No `.env`, preencha a sua chave e confira o modelo:

   ```
   ANTHROPIC_API_KEY=sk-ant-...
   LLM_MODEL=claude-opus-5-5
   ```

2. Rode:

   ```bash
   make llm-smoke
   # ou com outra mensagem:
   make llm-smoke MSG="Faz uma arte da Ferjá para sexta com os preços da planilha"
   ```

O comando faz **uma** chamada à API (com custo), sem fallback para o Fake. Ele mostra o modelo, a interpretação validada pelo schema e o que os guardrails descartariam. A chave nunca é impressa. Se a API recusar a credencial, a mensagem pede para conferir `ANTHROPIC_API_KEY`. Detalhes em `docs/decisions.md` (D17, D37).

## Asana (opcional)

Por padrão (`TASK_MANAGER=local`), as tarefas aprovadas ficam só no próprio sistema, com ids `MKT-<n>`. Os testes nunca chamam o Asana: usam respostas simuladas (respx) e um token falso.

Para criar as tarefas aprovadas também no Asana, ponha no `.env`:

```
TASK_MANAGER=asana
ASANA_TOKEN=<Personal Access Token do Asana>
ASANA_PROJECT_GID=<gid do projeto>
```

- **Token:** crie um Personal Access Token no Asana (Meu perfil → Configurações → Apps → Console do desenvolvedor). A conta dona do token precisa ter acesso ao projeto.
- **`gid` do projeto:** é o número longo que aparece na URL do projeto no Asana.
- **Sem uma das duas variáveis:** com `TASK_MANAGER=asana`, a aplicação não sobe e mostra um erro claro.
- **Se o Asana falhar:** a demanda fica em `APPROVED`, a API responde 502 e basta aprovar de novo (D04, D38).

## Limitações conhecidas

- **Tarefa duplicada no Asana (D38, risco aceito).** O sistema não repete sozinho uma criação que falhou no Asana. Mas se o Asana criar a tarefa e a resposta se perder no caminho (por exemplo, um timeout depois do envio), a demanda fica em `APPROVED`, e a nova aprovação cria uma segunda tarefa lá. Para reconhecer a duplicata, o texto de cada tarefa no Asana termina com `ID DA DEMANDA: <id>`. Duas tarefas com o mesmo id são a mesma demanda, e uma delas pode ser apagada no Asana.

## Status

Acompanhe o progresso em [`TASKS.md`](TASKS.md).
