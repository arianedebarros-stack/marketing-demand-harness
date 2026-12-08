# Registro de decisões

Decisões tomadas sobre pontos ambíguos ou ausentes da `SPEC.md` (v1.1). Todas foram aprovadas pela autora em 2026-11-16, antes da T01.
Quando uma decisão mudar, registre a nova entrada com data e indique qual ela substitui.

## Fluxo e estados

**D01 · Fluxo automático até a aprovação.** Quando o Briefing Score chega a 100%, o pipeline roda a triagem automaticamente e leva a demanda até `PENDING_APPROVAL` (como o caso 06 pressupõe). `POST /requests/{id}/validate` e `POST /requests/{id}/triage` apenas rodam essas etapas de novo.

**D02 · Rota de rejeição.** `REJECTED` existe nos estados (§7), mas a §9 não tem rota. Criamos `POST /requests/{id}/reject` (`PENDING_APPROVAL → REJECTED`).

**D03 · BLOCKED não é estado da demanda.** A demanda fica em `TASK_CREATED`; o bloqueio é só a flag `tasks.blocked`, que volta a `false` quando todas as dependências são resolvidas.

**D04 · Falha ao criar a tarefa externa** (ex.: Asana fora do ar). A demanda continua em `APPROVED`, o erro vai para o `audit_log` e `approve` pode ser chamado de novo. A demanda só vai para `ERROR` em caso de falha interna do harness.

**D05 · Estados finais.** `TASK_CREATED`, `CANCELLED`, `REJECTED` e `ERROR`. Nenhum deles aceita transição para `CANCELLED` ou `ERROR`.

## Dados e memória

**D06 · Merge entre mensagens (AC06).** Campo ausente na nova interpretação mantém o valor anterior. Um valor novo vindo da interpretação substitui valores com origem `llm`, `message` ou `rule`. Nunca substitui origem `manager`.

**D07 · Origem `message` vs. `llm`.** `message` quando o valor aparece literalmente no texto do solicitante (comparação sem acento e sem caixa); `llm` quando foi inferido. `requester` é usado para nome e departamento vindos do formulário.

**D08 · Tipos dos campos sem tipo na §6** (`duration`, `budget`, `quantity` etc.): todos `str | None`. Campos de data (`deadline`, `shoot_date`, `event_date`) são `date | None`, serializados em ISO `YYYY-MM-DD`.

**D09 · Dimensões normalizadas.** "1080x1350" é normalizado para "1080 × 1350 px", o mesmo formato usado em `config/`.

## Regras ambíguas

**D10 · Guardrail de preço e quantidade mais estrito.** "Exige dígito no texto" (§8.2) é fraco: no caso 02 o "1080x1350" já deixaria passar um preço inventado. Para `price`, `quantity`, `budget` e `participants_count`, os dígitos do valor precisam aparecer no texto do solicitante. A exceção para "planilha/anexo/tabela" em `price` continua.

**D11 · Datas relativas.** "sexta" (ou outro dia da semana) é a próxima ocorrência a partir de amanhã. "dd/mm" que já passou neste ano vai para o ano seguinte. A lista de expressões temporais aceitas pelo guardrail fica em `config/`.

**D12 · Duplicidade com campos nulos.** No critério `brand + task_type + (supplier ou campaign)`, `null == null` não conta como igual. No Jaccard de palavras do título, o separador "|" é ignorado.

**D13 · Conclusão de tarefa.** A tela 4 mostra "Concluída" e a carga usa "tarefas abertas", mas a §9 não tem rota para concluir. Criamos `POST /tasks/{id}/complete`.

**D14 · Prioridade Crítica e ação humana (§14).** O Priority Engine pode sugerir Crítica; a aprovação no Approval Gate conta como a ação humana exigida. Não há etapa extra.

**D15 · Template do briefing final.** A "seção 29 da spec original" (§8.9) não está disponível. O briefing usa uma linha `RÓTULO: valor` por campo, na ordem listada na §8.9; campos vazios não aparecem.

## Convenções e ambiente

**D16 · Idioma.** Identificadores de código em inglês (como na SPEC); textos da UI, perguntas ao usuário e commits em português do Brasil.

**D17 · Modelo padrão em `LLM_MODEL`.** Decidido na T16, consultando a documentação atual da API da Anthropic. Até lá, `.env.example` mantém o valor original (`claude-sonnet-5-5`).
- **Decisão (2026-11-23, T16):** `LLM_MODEL=claude-opus-5-5` (Claude Opus 5.5), no padrão de `Settings` e no `.env.example`.
- **Fonte:** página "Models overview" da documentação da Anthropic, consultada em 2026-11-23: https://platform.claude.com/docs/en/about-claude/models/overview.md. A página diz: "If you're unsure which model to use, start with Claude Opus 5.5 for most workloads." Pela mesma página: o id na API é `claude-opus-5-5`; o preço é US$ 4 por milhão de tokens de entrada e US$ 20 por milhão de saída; o pensamento adaptativo fica sempre ligado; o esforço padrão é `medium`; a retirada não acontece antes de 22/09/2027.
- **Alternativas da mesma página:** `claude-sonnet-5-5` ("the best combination of speed and intelligence", US$ 2 / US$ 10) e `claude-haiku-5-5` (para classificação e extração em alto volume, a partir de US$ 0,10 / US$ 0,50). Trocar de modelo é só mudar `LLM_MODEL`. Antes de baixar o custo, a recomendação é medir com a avaliação da T20 (`make eval-llm`).

**D18 · Driver do Postgres.** `psycopg` 3 (`psycopg[binary]`). Verificado na T01: instala sem erro no Python 3.14.

**D19 · Docker no WSL.** Verificado na T01: `docker compose up -d db` sobe o Postgres 16 neste ambiente.

**D20 · Horário fixo nos testes.** Os casos 02 e 06 dependem do horário ("amanhã" vira Crítica se o pedido chegar depois das 18h). Os testes fixam `now` pela manhã; assim o caso 02 dá 70,5 e o caso 06 dá 76,5, ambos Alta, como a SPEC espera.

## Decisões posteriores

**D21 · Next.js 15 em vez de 14** (2026-11-16, na revisão da T01; substitui "Next.js 14" do `CLAUDE.md`). O `npm audit` apontava uma vulnerabilidade crítica no `next@14.2.35`, sem correção na linha 14. O frontend passa para `next@15.5.29` com React 19 (exigido pelo App Router no Next 15) e `eslint-config-next@15.5.29`. A SPEC já aceita "Next.js 14+"; o `CLAUDE.md` foi atualizado para "Next.js 15". Depois da atualização restam 2 avisos (1 alto, 1 moderado), ambos no `postcss` embutido no próprio `next`, usado só no build. A correção só existe no Next 16, então eles ficam registrados aqui e serão reavaliados se houver patch na linha 15.

**D22 · Validação dos arquivos de `config/`** (2026-11-16, T02). Além dos tipos, `core/config.py` rejeita com `ConfigError` (mensagem com arquivo, campo e motivo): chaves desconhecidas em qualquer objeto (evita erro de digitação passar em silêncio); pesos de prioridade que não somam 1; `bands` fora de ordem decrescente ou sem faixa `min 0`; `urgency_by_hours` fora de ordem crescente ou sem um último item com `max_hours null`; `deadline_hour` fora de 0–23; `classification_threshold` fora de [0, 1]; `types` sem `"Outro"` (destino dos tipos desconhecidos no guardrail, §8.2); `skills` da equipe que não existem em `task_types.json`; ids de equipe duplicados. São checagens de consistência dos próprios JSONs, sem valor de negócio no código. A pasta de config pode ser trocada por `CONFIG_DIR` (padrão: `config/` na raiz do repositório).

**D23 · Formato de `questions[]` e campos editáveis no PATCH** (2026-11-16, T03). A §9 não define nenhum dos dois.
- Cada pergunta é `{fields: [..], text}`. Uma pergunta pode cobrir mais de um campo, como `channel + format` e `product + price` (§8.4).
- O `PATCH /requests/{id}` aceita os campos de conteúdo do briefing, mais `task_type`, `priority`, `assigned_to` e `approver`.
- Não são editáveis: estado, scores, travas (`*_locked`), `field_origin`, ids e listas calculadas pelo harness. Mandar um desses campos dá `422`.
- Só os campos enviados contam; mandar `null` limpa o campo.

**D24 · `published_error` faz parte da demanda** (2026-11-16, T03). A §8.5 usa `published_error` para impacto, risco e elevação para Crítica, mas a §6 não lista esse campo. Ele é guardado na demanda (padrão `false`) para que `POST /requests/{id}/triage` possa recalcular a prioridade sem chamar o LLM de novo.

**D25 · Schema do LLM só garante a forma** (2026-11-16, T03). Em `LLMInterpretation`:
- Os valores de `extracted` chegam como texto (números viram texto). Tipo, confiança e datas não são validados no schema. O guardrail (§8.2) cuida disso e registra cada descarte, para que um valor ruim não derrube a interpretação inteira.
- Chaves desconhecidas em `extracted` são guardadas, para o guardrail descartar e auditar. O `input_schema` da tool declara `additionalProperties: false`, para orientar o modelo.
- O `input_schema` é gerado do próprio modelo e não depende de outros schemas (sem `$ref`).
- No audit e no `link-existing`, ids de tarefa são inteiros e ids de demanda são UUID. A T14 pode rever isso quando criar as tabelas.

**D26 · Comportamento do FakeLLMClient onde a §12 não é explícita** (2026-11-16, T05).
- **Palavras-chave no código:** as palavras de tipo, canal e formato ficam em `llm/fake_client.py`. Elas simulam o que o LLM sabe e não são regras de negócio. Marcas e fornecedores vêm do contexto, que é montado a partir do `config/`.
- **Histórico inteiro:** os campos são extraídos mensagem por mensagem, e a mais recente vence. Classificação, `is_promotional` e o objetivo de reserva ("Divulgar promoção <fornecedor>") usam o histórico completo. Isso permite ao caso 06 chegar a 100% com informação espalhada em três mensagens.
- **Canais reconhecidos:** Instagram, WhatsApp, Facebook, LinkedIn, Site, App e E-mail. Formatos: Feed, Stories, Reels e Carrossel. Quando há mais de um, vale o primeiro da lista.
- **Vigência em ISO:** quando a data é resolvida, `validity` é gravada como `YYYY-MM-DD`, seguindo a convenção de datas internas.
- **"-feira" não é evento:** o sufixo "-feira" dos dias da semana é removido antes de classificar, para que "quarta-feira" não seja confundido com o tipo Evento ("feira").
- **Dono de dependência:** é o nome com inicial maiúscula depois de "por/pelo/pela/com/do/da" (ex.: "por Compras"). Sem esse nome, o dono é Compras quando o texto fala de preço e "Não informado" nos outros casos. "Ainda não aprovado o X" vira "Aprovação de X".
- **Campos que o Fake não preenche:** `published_error` é sempre `false` e `files` vem sempre vazio, porque a §12 não define regras para eles. Os arquivos obrigatórios vêm do Rule Engine (§8.3).
- **Consequência para os testes** (pedido da autora na revisão da T05): como o Fake nunca preenche `published_error`, os testes da T11 (e os guardrails/pipeline, quando aplicável) devem cobrir `published_error=true` montando a demanda ou a `LLMInterpretation` diretamente.

**D27 · Detalhes dos guardrails** (2026-11-16, T06).
- **Arquivo novo `config/guardrails.json`:** guarda as expressões temporais (D11), as palavras de anexo ("planilha/anexo/tabela", §8.2) e o tamanho mínimo de palavra para produto (4 letras, §8.2). O loader passa a ler 5 arquivos, e uma expressão temporal com sintaxe inválida gera `ConfigError`.
- **Números:** se o valor tem dígitos, cada grupo de dígitos precisa aparecer no texto do solicitante, mesmo que ele mencione planilha (D10). Se o valor não tem dígitos, só `price` passa, e apenas quando o texto menciona planilha, anexo ou tabela. `quantity`, `budget` e `participants_count` não têm essa exceção.
- **Datas:** `deadline`, `shoot_date` e `event_date` precisam estar em `YYYY-MM-DD` e ser datas reais. Todas elas, e também `validity`, exigem uma referência temporal no texto do solicitante.
- **Marca:** a marca do LLM é comparada sem acento e sem diferenciar maiúsculas. Quando é reconhecida, passa a ser grafada como em `brands.json`, e o ajuste vai para o audit (`brand_canonicalized`). O tipo também é comparado sem acento ("video" vira "Vídeo").
- **Eventos para o audit:** o engine devolve a interpretação já limpa, mais uma lista de eventos com campo, valor, motivo e substituto. Um evento sem substituto é um descarte (`guardrail_discard`); com substituto é um ajuste (`guardrail_adjust`: tipo, confiança, marca). É o pipeline quem grava esses eventos no `audit_log`.
- **Tipo definido pelo gestor:** o guardrail não muda a classificação nesse caso. A regra "campo do gestor nunca é sobrescrito" vale para os campos extraídos. A proteção do `task_type` definido pelo gestor (ou confirmado com `type_confirmed`) fica no merge do pipeline (T10).

**D28 · Detalhes do Rule Engine** (2026-11-17, T07; os dois primeiros pontos foram aprovados pela autora antes da implementação).
- **Push e E-mail só preenchem o canal vazio.** O canal do tipo (`Push → App`, `E-mail → E-mail`) é aplicado só quando o canal está vazio ou já veio de regra, como nos passos 1, 3 e 5. Ele nunca sobrescreve `message`, `llm` ou `manager`. Quando o tipo e o formato implicam canais diferentes, vale o do tipo (passo 2, que vem depois).
- **O CTA da marca prevalece.** Quando a regra se aplica, o `mandatory_cta` substitui valores de `llm` e `message`. Um CTA igual ao de outra marca (comparação sem acento e sem caixa) é sempre removido. Um CTA de regra que deixou de valer (marca trocada, marca sem CTA, regra que não se aplica mais) vira `null`. Um CTA que o próprio solicitante escreveu é mantido quando a marca não tem CTA obrigatório.
- **Campos de regra são recalculados.** Canal, público, tom e dimensões com origem `rule` são recalculados a cada execução. Se a regra deixa de valer (marca removida, formato trocado), o valor é apagado. Origem `manager` nunca é tocada.
- **Troca de formato e dimensão de `message`** (2026-11-17, revisão da T10, pedido da autora). O Rule Engine continua sem sobrescrever uma dimensão de `message`. Quem a apaga é o merge do pipeline (D31): quando o formato muda e a mensagem nova não traz dimensão, a dimensão antiga de origem `message` ou `llm` sai, e a regra do passo 5 a recalcula para o formato novo. Dimensão de `manager` nunca é tocada. A inclusão de `llm` foi pedida pela autora em 2026-11-17.
- **`is_promotional`.** O pipeline grava a flag do LLM na demanda antes de chamar o engine. Se a flag tem origem `rule`, o engine a recalcula do zero, para que ela não fique marcada depois que o fornecedor sai.
- **`required_files` guarda a origem de cada item** (revisto pela autora em 2026-11-17, na revisão da T07; substitui a versão anterior deste ponto, em que a lista só crescia). Cada item é `{name, origin}`, e não mais uma string, o que muda a §6. Os itens com origem `rule` são recalculados a cada execução: se o fornecedor muda, "Logo Krona" vira "Logo Tigre"; se a demanda deixa de ser promocional ou perde o fornecedor, os itens de regra saem. Os itens de `message`, `llm` e `manager` nunca são removidos. Se o arquivo já está na lista com outra origem (comparação sem acento e sem caixa), a regra não o duplica e o item fica com a origem que já tinha.
- **Parâmetros em `config/task_types.json` (`rules`).** Ficam lá `type_implies_channel`, `cta_types`, `supplier_promo_types` e `promo_supplier_files` (modelos com `{supplier}`). O loader rejeita tipos inexistentes e marcadores desconhecidos.
- **Comparações.** As chaves de `formats` e `format_implies_channel` são comparadas sem acento e sem caixa ("INSTAGRAM" + "stories" encontra `instagram|stories`).
- **Eventos para o audit.** O engine devolve uma lista de mudanças (`rule_applied`, com campo, valor anterior, regra e novo valor). Quem grava essas mudanças no `audit_log` é o pipeline.

**D29 · Detalhes do Validator e do Briefing Score** (2026-11-17, T08; o primeiro ponto foi aprovado pela autora antes da implementação).
- **Tipo incerto: só confirmar o tipo.** O tipo é incerto quando `task_type` está vazio, quando não existe em `task_types.json` ou quando a confiança fica abaixo de `classification_threshold` sem `type_confirmed` e sem origem `manager`. Nesse caso o Validator devolve `missing = ["task_type"]` e uma única pergunta, de confirmação do tipo. O score é calculado sobre `universal_required` + `task_type`, com o tipo contado como faltante, então nunca chega a 100%. Os campos do tipo só são cobrados depois da confirmação. Confiança igual ao limite (0,70) é aceita, porque a §7 fala em "< 0,70".
- **Faixas do score em `config/task_types.json` (`score_bands`).** As faixas são valor de negócio. O loader exige ordem decrescente de `min`, sem repetição, terminando em `min 0`, e só aceita os nomes da §8.4.
- **Arredondamento.** O score usa arredondamento comercial (meio para cima, 12,5 → 13), e não o arredondamento bancário do `round` do Python. 100% só com todos os obrigatórios preenchidos: 99,5% fica em 99 ("Quase pronto").
- **Preenchido** é valor diferente de `null` e, em texto, diferente de vazio ou só espaços.
- **Ordem.** `missing` segue a ordem dos obrigatórios (universais, depois os do tipo, depois os de promoção). As perguntas seguem a ordem de `validator.QUESTIONS`, com o prazo por último, como no caso 01.
- **Grupos.** `channel + format` e `product + price` viram uma pergunta só quando os dois faltam. Quando falta só um, a pergunta é só desse campo, com texto próprio. Assim nunca se pergunta um campo preenchido.
- **Marca faltante.** `audience` e `message_tone` continuam em `missing` (contam no score), mas não são perguntados enquanto a marca falta.
- **Resultado.** O engine devolve obrigatórios, faltantes, perguntas, score com faixa e `ready` (100% e tipo resolvido). Quem grava `missing_information` e `briefing_score` na demanda e muda o estado é o pipeline (T10).

**D30 · Detalhes do título e do briefing final** (2026-11-17, T09; o objetivo curto, os campos do tipo e o formato das datas foram aprovados pela autora antes da implementação). Complementa a D15.
- **Objetivo curto:** são as primeiras N palavras do objetivo, sem reticências. N fica em `config/task_types.json` (`title.objective_max_words`, valor 6).
- **"Promoção <fornecedor>":** o meio do título só usa o fornecedor quando a demanda é promocional. Um vídeo com fornecedor que não é promoção usa o objetivo curto. O modelo fica em `title.promo_template`, e o loader só aceita o marcador `{supplier}`. A ordem continua a da §8.9: campanha, depois promoção, depois objetivo curto.
- **Partes vazias:** são omitidas do título junto com o separador ("Arte | Ferjá").
- **Campos próprios do tipo:** os obrigatórios do tipo (`required`, e `promo_required` quando promocional) que não estão na lista da §8.9 entram depois do CTA e antes do PRAZO, na ordem de `task_types.json`, com rótulo em maiúsculas (`briefing.TYPE_FIELD_LABELS`). Campos de outros tipos não entram.
- **Datas:** PRAZO, data da gravação e data do evento aparecem como dd/mm/aaaa no texto. Uma VIGÊNCIA em ISO também é convertida; vigência em texto livre aparece como está. Os dados internos continuam em ISO.
- **Formato dos valores:**
  - RESPONSÁVEL mostra o nome do colaborador em `team.json`, e o id quando ele não está lá.
  - DEPENDÊNCIAS é escrita como `dependência (dono, status)`, com várias separadas por "; ".
  - ARQUIVOS são os nomes separados por "; ".
  - PRIORIDADE mostra só o nível.
  - BRIEFING SCORE vem como "N%" e sempre aparece.
  - RESPONSÁVEL vazio aparece como "a definir (<approver_default>)" (D33, 2026-11-23; substitui a omissão da linha).
  - APROVAÇÃO só aparece quando `approver` está preenchido. O padrão `approver_default` é aplicado na triagem, não aqui.
- **Título reaproveitável:** `build_briefing` aceita um título já calculado, para o pipeline não precisar recalculá-lo.

**D31 · Detalhes do pipeline** (2026-11-17, T10).
- **Sem persistência.** `services/pipeline.py` recebe a demanda e o histórico completo de mensagens do solicitante. Ele devolve a nova demanda, as perguntas, o `next_action`, a faixa do score e a lista de eventos de audit (`AuditEvent`). Quem grava a demanda e o `audit_log` são a T14 e a T15. A demanda de entrada não é alterada.
- **Para em `READY_FOR_TRIAGE`.** A triagem automática até `PENDING_APPROVAL` (D01) entra quando os engines da T11–T13 existirem. Até lá, `next_action` é `null` em `READY_FOR_TRIAGE`.
- **Estados de entrada.** Uma mensagem só é aceita em `RECEIVED` (passa por `PARSED`), `NEEDS_INFORMATION` ou `PENDING_APPROVAL` (volta a `VALIDATING` mantendo as travas, §7). Em qualquer outro estado, o pipeline levanta `InvalidTransition` antes de chamar o LLM, e quem chama grava `audit_payload()`.
- **Campos perguntados por último.** São recalculados com o Validator sobre a demanda anterior, quando ela está em `NEEDS_INFORMATION`. Assim não é preciso guardar mais nada.
- **Texto do solicitante para guardrails e origem.** É o histórico inteiro, juntado. Um valor que veio de uma mensagem anterior continua tendo respaldo.
- **Merge** (D06, D07, D27, D28):
  - Um valor em branco não apaga o anterior.
  - O `task_type` e a confiança só são atualizados se o tipo não é do gestor nem está confirmado. A classificação vai sempre para o audit, com `applied` indicando se foi aplicada.
  - `is_promotional` recebe a flag do LLM com origem `llm` antes das regras, a não ser que a origem seja `manager`.
  - `published_error` só muda quando a interpretação nova traz um valor explícito (`true` ou `false`). Se o valor vier vazio ou ausente, a flag anterior fica (revisto pela autora em 2026-11-17, na revisão da T10; substitui "segue a interpretação mais recente"). Para isso, `LLMInterpretation.published_error` passa a ser `bool | null`, com padrão `null`. O FakeLLMClient nunca preenche esse campo (D26), então não apaga a flag.
  - **Troca de formato** (revisão da T10). Quando o formato muda em relação ao valor anterior e a dimensão tem origem `message` ou `llm`, o merge verifica se a mensagem mais recente traz a dimensão: todos os grupos de dígitos dela precisam aparecer na mensagem. Se não traz, a dimensão é apagada (evento `field_cleared`, motivo `format_changed`) antes das regras, e o Rule Engine a recalcula ("troca para stories" vai de 1080 × 1350 para 1080 × 1920 px). Se a mensagem traz uma dimensão nova ou repete a antiga, ela fica. Formato preenchido pela primeira vez não conta como troca. Dimensão de `manager` nunca é tocada. A dimensão de origem `llm` entrou na regra a pedido da autora (2026-11-17), substituindo a versão que valia só para `message`. A de origem `rule` já é recalculada pelo próprio Rule Engine.
  - As dependências do LLM são acrescentadas sem duplicar (comparação sem acento e sem caixa), e as existentes ficam com o status que já tinham.
  - Os `files` do LLM entram em `required_files` com origem `llm`, sem duplicar.
  - Nem o merge nem uma nova interpretação removem dependências ou arquivos de outras origens.
- **Eventos de audit.**
  - `message_received` (user);
  - `interpretation` (llm, com provedor e saída);
  - `classification` (llm);
  - `guardrail_discard` e `guardrail_adjust`;
  - `field_registered`, só quando o valor ou a origem mudou;
  - `field_cleared` (dimensão apagada por troca de formato);
  - `rule_applied`;
  - `briefing_score`;
  - `status_transition`.
- **`revalidate`.** Roda regras, validação e estado sem chamar o LLM. Será usado por `POST /validate`, pelo PATCH e pela confirmação de tipo (T15).

**D32 · Detalhes do Priority Engine** (2026-11-17, T11; os dois primeiros pontos foram aprovados pela autora antes da implementação).
- **Risco 50 vale para qualquer demanda com fornecedor.** Os critérios são avaliados nesta ordem, e vale o primeiro que se aplicar:
  - `published_error` dá 100;
  - promocional com preço preenchido dá 70 (inclusive "Conforme planilha anexada", como no caso 02);
  - qualquer demanda com fornecedor dá 50, inclusive um vídeo não promocional;
  - o resto dá 30.
  
  Um preço numa demanda que não é promocional não conta.
- **Limites da urgência literais.** A primeira faixa é estrita (< 24 h) e as demais incluem o limite (≤ 48, ≤ 120, ≤ 240). Com o prazo em 24 h exatas, a urgência é 90 e não há elevação para Crítica. Um prazo vencido dá horas negativas, o que conta como < 24 h: urgência 100 e Crítica.
- **Valores em `config/priorities.json`.** Ficam lá `impact` (`promotional_min` 80, `published_error` 100), `risk` (100, 70, 50, 30) e `elevation` (`critical_under_hours` 24, `high_max_hours` 72). O loader exige `critical_under_hours ≤ high_max_hours`.
- **Impacto.** Vem de `types[t].impact`, e um tipo vazio ou desconhecido usa o de "Outro". `published_error` dá 100. Uma demanda promocional usa o maior valor entre o impacto do tipo e 80 (Evento continua 85).
- **Horas até o prazo.** O prazo conta às `deadline_hour` (18h) no fuso `APP_TIMEZONE`. Um "agora" com fuso é convertido; um "agora" sem fuso é tratado como horário local. As horas são arredondadas a 2 casas.
- **"Evento hoje"** é `event_date` igual à data local de hoje.
- **Elevação nunca rebaixa.** As regras de elevação só sobem a faixa calculada pela pontuação. O score é arredondado a 2 casas.
- **Trava do gestor.** Com `priority_locked`, o engine devolve a prioridade e o score atuais, sem fatores, com o motivo "Prioridade definida pelo gestor; não recalculada.", e `locked = true`.
- **Motivos.** Os motivos (`reasons`) vêm em pt-BR, com vírgula decimal. Há uma linha por fator, uma linha com a pontuação e a faixa, e uma linha para cada elevação aplicada. O evento de audit é `priority_calculated`, ou `priority_locked` quando o gestor travou a prioridade.
- **Integração com o pipeline.** O engine só devolve o resultado. Gravar `priority` e `priority_score` na demanda e rodar a triagem automática depois de `READY_FOR_TRIAGE` (D01) fica para quando a T12 e a T13 existirem.

**D33 · Detalhes do Assignment Engine** (2026-11-23, T12; o primeiro ponto foi definido pela autora).
- **Sem candidato, o responsável fica vazio.** Se a demanda não tem tipo ou se ninguém tem o tipo nas `skills`, `assigned_to` fica `null` e o resultado traz `employee_id = null`. O nome do `approver_default` e o motivo vêm só para exibição. No briefing final, um responsável vazio aparece como `RESPONSÁVEL: a definir (<approver_default>)`, em vez de a linha ser omitida. Isso altera a D30, que só mostrava a linha quando `assigned_to` estava preenchido.
- **Tarefas abertas como entrada.** O engine recebe a lista de tarefas abertas (`OpenTask`: `assigned_to` e `priority`), lida do banco por quem chama. As tarefas bloqueadas contam como abertas (D03). Tarefas sem responsável, ou de ids que não estão em `team.json`, são ignoradas.
- **Carga e desempate.**
  - A carga é calculada como fração exata, para que empates como 12/15 contra 12/15 sejam detectados sem erro de arredondamento.
  - O desempate conta as tarefas abertas com os níveis de `priorities.json` (`assignment_tiebreak_levels`: Crítica e Alta).
  - Se ainda houver empate, vale a ordem de `team.json`.
- **Resultado.**
  - `loads` lista só os candidatos, já ordenados, cada um com `employee_id`, nome, carga (fração com 4 casas no audit), tarefas abertas e tarefas Alta/Crítica abertas.
  - O motivo vem em pt-BR e diz a carga em % e qual critério decidiu: único candidato, menor carga, desempate por Alta/Crítica ou ordem da equipe.
  - O evento de audit é `assignment_calculated`, ou `assignment_locked` quando o gestor travou o responsável.
- **Trava do gestor.** Com `assignment_locked`, o engine devolve o responsável atual sem recalcular e sem cargas. O nome vem de `team.json`; quando o id não está lá, aparece o próprio id; quando não há responsável, aparece o `approver_default`.
- **Integração com o pipeline.** Como na D32, gravar `assigned_to` na demanda faz parte da triagem automática (D01), que entra depois da T13.

**D34 · Detalhes de dependências e duplicidade** (2026-11-23, T13).
- **Um só lugar para dependências.**
  - `engines/dependency.py` guarda a deduplicação (`merge_dependencies`), o bloqueio (`is_blocked`: há alguma `Pendente`) e a resolução (`resolve_dependency`).
  - O pipeline passa a usar `merge_dependencies` em vez da função própria da T10.
  - O texto normalizado ignora acento, caixa, pontuação e espaços extras ("APROVAÇÃO DE PREÇO!" é igual a "Aprovação de preço").
  - Duplicatas dentro da mesma lista também são removidas. Fica a primeira ocorrência, com o dono e o status dela.
- **Resolução.**
  - Resolver uma dependência já resolvida não muda nada (`changed = false`).
  - Um índice inexistente levanta `IndexError`, que a API (T15) converte em 404.
  - O resultado diz se a tarefa continua bloqueada.
  - O evento de audit é `dependency_resolved`.
  - Gravar `tasks.blocked` é da T14/T15.
- **Duplicidade só entre tarefas abertas.**
  - Tarefas fechadas nunca geram 409.
  - A janela de 30 dias vale só para o critério "marca + tipo + (fornecedor ou campanha)", como está escrito na §8.8, e inclui o limite (30 dias exatos ainda contam).
  - O critério de Jaccard ≥ 0,75 vale sozinho, sem janela. O limite também conta.
- **Comparações.**
  - Marca, tipo, fornecedor e campanha são comparados sem acento e sem caixa.
  - Valor vazio de um dos lados não conta como igual (D12).
  - As palavras do título ignoram "|" (D12) e incluem números, para "Black Friday 2025" não ser confundida com "Black Friday 2026".
- **Valores em `config/dedupe.json`.** O arquivo novo guarda `window_days` (30) e `title_jaccard_min` (0,75). O loader passa a ler 6 arquivos.
- **Várias candidatas.**
  - O resultado lista todas, cada uma com os critérios que casaram e o Jaccard.
  - A ordem é: primeiro quem casou no critério de marca/tipo, depois o maior Jaccard, depois a mais recente.
  - A primeira é a `duplicate` que vai no 409.
  - O evento de audit é `duplicate_found` ou `no_duplicate`.
- **Entrada.** O engine recebe a lista de tarefas existentes (`ExistingTask`), lida do banco por quem chama, e o título calculado por `build_title`.
- **Triagem automática na T15** (2026-11-23, revisão da T13, decidido pela autora). Os engines da T11–T13 ficam prontos sem rodar no pipeline, porque a triagem precisa das tarefas abertas, que vêm do banco (T14). A T15 liga a triagem automática depois de `READY_FOR_TRIAGE` (D01): prioridade, responsável, dependências e duplicidade são gravados na demanda, e a demanda segue para `TRIAGED` e `PENDING_APPROVAL`. O aceite da T15 inclui um teste de integração que vai da mensagem até `PENDING_APPROVAL`. Isso completa a D31 e as notas de integração da D32 e da D33.

**D35 · Banco, migração e auditoria** (2026-11-23, T14; o campo de duplicidade foi pedido pela autora).
- **`duplicate_of` na demanda.** O modelo da demanda (§6) ganha `duplicate_of: {task_id, title, criteria[], jaccard} | null`. É onde a triagem (T15) grava a tarefa aberta parecida encontrada pelo `dedupe` e o motivo:
  - `criteria` é o motivo, com os valores `same_brand_type_supplier`, `same_brand_type_campaign` e `similar_title`, e não pode vir vazio;
  - `jaccard` fica em [0, 1].
  
  A demanda inteira vive em `requests.demand` (JSONB), então o campo não exige migração. Ele não é editável pelo PATCH (D23); `force_new` e `link-existing` (T15) é que o tratam.
- **Tabelas (§10).**
  - A demanda inteira fica em `requests.demand`. As colunas `requester`, `department` e `status` são cópias para consulta, e `RequestRow.update_demand` as mantém em sincronia, recusando uma demanda com outro `request_id`.
  - Ids de demanda são UUID e ids de tarefa são inteiros (D25).
  - `tasks.status` aceita `Aberta` e `Concluída`. "Bloqueada" é a flag `blocked` (D03, D13).
  - `users` não tem colunas na §10. Ficou com `id`, `name`, `department`, `role` (`requester` ou `manager`) e `created_at`, e ainda não é usada.
  - As dependências da tarefa seguem a ordem do `id`, que é o índice `i` de `POST /tasks/{id}/dependencies/{i}/resolve`.
- **Restrições no banco.** As listas fechadas da SPEC viram `CHECK`: estado da demanda, ator do audit, papel da mensagem e do usuário, status e prioridade da tarefa e status da dependência. Os valores vêm dos próprios schemas (`RequestStatus`, `AuditActor`, `PriorityLevel`, `DependencyStatus`), sem lista duplicada.
- **Chaves e índices.**
  - Os nomes de restrições e índices seguem uma convenção fixa, para as migrações futuras ficarem estáveis.
  - `audit_log` aponta para `requests` e `tasks` sem cascata, para que o histórico nunca seja apagado junto. `messages` e `dependencies` são apagadas junto com a demanda ou a tarefa.
- **Migração.** `backend/alembic.ini` e `backend/migrations/` contêm uma revisão inicial (`0001`), gerada pelo autogenerate e revisada. A URL vem de `DATABASE_URL`, a não ser que quem chama defina `sqlalchemy.url`, como fazem os testes. O teste confirma três coisas:
  - a migração sobe do zero;
  - o autogenerate não encontra diferenças entre o banco migrado e os models;
  - `downgrade base` seguido de `upgrade head` funciona.
- **Testes com banco.**
  - Usam bancos próprios (`<banco>_test` e `<banco>_migration_test`), criados e apagados pelos testes. A origem é `DATABASE_URL` ou, se definida, `TEST_DATABASE_URL`.
  - Cada teste roda numa transação desfeita no fim.
  - **`make test` sobe o banco sozinho** (revisto pela autora em 2026-11-23, na revisão da T14; substitui "`make test` completo pressupõe `make db`"). O alvo `test` depende de `db`, e `make db` passou a usar `docker compose up -d --wait db`, que espera o healthcheck do Postgres.
  - Se mesmo assim o Postgres não estiver acessível (por exemplo, pytest rodado direto, sem o Makefile), os testes de banco são pulados com o motivo "rode `make db`".
  - O `make test` usa `pytest -rs`, que lista o motivo de cada teste pulado.
  - A última linha da saída é sempre `Testes pulados: N`, inclusive com N = 0, impressa por um hook em `tests/conftest.py` depois do resultado final do pytest. Ela fica em destaque vermelho quando N > 0, para não confundir teste pulado com teste passado.
- **`services/audit.py`.**
  - `record` grava uma linha.
  - `record_events` grava os `AuditEvent` do pipeline, em ordem.
  - `record_payload` grava o `audit_payload()` de qualquer engine.
  - `entries_for_request` e `entries_for_task` leem as linhas como `AuditEntry` (§9).
  - O horário vem sempre de quem chama e precisa ter fuso.
  - Um ator fora da lista dá `ValueError`.
  - Os valores são convertidos para JSON (datas e UUIDs viram texto), e um payload vazio vira `NULL`.
  - O serviço não faz commit; quem chama decide a transação.
- **`AuditEvent`** saiu de `services/pipeline.py` e foi para `schemas/audit.py`, para ser usado pelo pipeline e pelo serviço de audit sem dependência circular.

**D36 · Detalhes da API e da triagem automática** (2026-11-23, T15).
- **Triagem automática ligada** (D01, D34).
  - Quando o pipeline termina em `READY_FOR_TRIAGE`, o serviço da API roda `services/triage.py`, que é puro, e leva a demanda a `TRIAGED` e `PENDING_APPROVAL`.
  - Ficam gravados na demanda:
    - `priority` e `priority_score`;
    - `assigned_to`, vazio quando não há candidato (D33);
    - `approver`, com o `approver_default` quando estava vazio;
    - `duplicate_of` (D35).
  - Esses campos ganham origem `harness`. As travas do gestor são respeitadas.
  - As dependências já vêm do merge. A triagem só registra `dependencies_checked`, com o número de pendências e se a tarefa vai nascer bloqueada.
  - `POST /triage` exige 100%. Em `PENDING_APPROVAL`, recalcula sem mudar o estado; em outros estados, responde 409.
  - O serviço lê do banco as tarefas abertas, para a carga e a duplicidade.
- **Uma transação por requisição.** A demanda, as mensagens e o audit são gravados juntos.
  - Numa transição inválida, o que a requisição mudou é desfeito, a recusa é gravada no audit (`invalid_transition`) e a API responde 409.
  - A linha da demanda é lida com `SELECT ... FOR UPDATE`.
- **Mensagens.** A mensagem do solicitante é gravada como `requester`. Quando há perguntas, o texto delas é gravado como `assistant`. O histórico enviado ao LLM usa só as mensagens `requester` (§8.1).
- **`RequestView` derivado da demanda gravada.** Perguntas, `next_action` e faixa do score são recalculados a partir da demanda, então o GET devolve o mesmo que a operação que gravou. O `next_action` segue esta tabela:

  | Estado | `next_action` |
  |---|---|
  | `NEEDS_INFORMATION` | `CONFIRM_TYPE` (tipo incerto) ou `REQUEST_INFORMATION` |
  | `READY_FOR_TRIAGE`, `TRIAGED`, `PENDING_APPROVAL`, `APPROVED` | `AWAIT_APPROVAL` (`APPROVED` só existe quando a criação da tarefa falhou, D04) |
  | `TASK_CREATED` | `DONE` |
  | `CANCELLED`, `REJECTED`, `ERROR` | `CANCELLED` |
  
  As perguntas só aparecem em `NEEDS_INFORMATION`.
- **`confirm-type`.**
  - O tipo é comparado sem acento e sem caixa com `task_types.json`; um tipo desconhecido dá 422.
  - O tipo confirmado ganha `type_confirmed = true` e origem `requester`, porque vem do chip do solicitante (§13).
  - Depois, a demanda é revalidada e, se chegar a 100%, triada.
- **PATCH (D23).**
  - Só é aceito em `NEEDS_INFORMATION` e `PENDING_APPROVAL`; nos outros estados, responde 409.
  - Cada campo enviado gera um `human_edit` com o valor antes e depois, e ganha origem `manager`. Enviar `null` limpa o campo e remove a origem.
  - `priority` trava a prioridade (`priority_locked`) e limpa o `priority_score`; `null` destrava e a triagem recalcula.
  - `assigned_to` precisa ser um id de `team.json` (senão 422) e trava o responsável; `null` destrava.
  - Depois da edição, a demanda é revalidada e triada.
- **`approve`.**
  - Em `PENDING_APPROVAL`, a duplicidade é verificada de novo, com as tarefas abertas do momento. Se houver duplicata sem `force_new`, a API responde 409 com `{detail, duplicate, task}` e grava `duplicate_found`. Com `force_new`, grava `duplicate_overridden`.
  - Em seguida grava `approved` (ator `manager`), muda para `APPROVED`, cria a tarefa, grava `task_created` (com `task_id`) e muda para `TASK_CREATED`.
  - A tarefa nasce com título, briefing (D30, D33), `blocked` (D03) e as linhas de `dependencies`.
  - Se o conector falhar, nada da tarefa fica gravado, a demanda fica em `APPROVED`, o erro vai para o audit como `task_creation_failed` e a API responde 502. Chamar `approve` de novo em `APPROVED` tenta só criar a tarefa (D04).
- **`link-existing`.** Só em `PENDING_APPROVAL`. A tarefa precisa existir (senão 404) e estar aberta (senão 409). A demanda recebe o `external_task_id` da tarefa existente e vai para `CANCELLED`, com `linked_to_existing` no audit.
- **`cancel` e `reject`.** `cancel` vale em qualquer estado não final, com ator `user`. `reject` vale só em `PENDING_APPROVAL`, com ator `manager` (D02).
- **Tarefas.**
  - `GET /tasks` lista as tarefas com as dependências. O `index` de cada dependência é o usado em `.../dependencies/{index}/resolve`; um índice inexistente dá 404.
  - `POST /tasks/{id}/complete` (D13) responde 409 se a tarefa já está concluída.
  - `GET /config` é só leitura.
- **Conector local adiantado da T17.** `integrations/base.py` (interface) e `integrations/local.py` (`MKT-<id>`) entram na T15, porque o `approve` precisa criar a tarefa. A T17 fica com o `AsanaTaskManager`, a escolha por `TASK_MANAGER` e o AC14.
- **LLM até a T16.**
  - `llm/factory.py` escolhe o cliente pelas settings, e `llm/fallback.py` (`FallbackLLMClient`) tenta o principal e, se ele falhar, usa o Fake.
  - O fallback é registrado como `llm_fallback` (provedor que falhou, provedor usado e erro), e a interpretação registra o provedor que de fato respondeu.
  - Sem fallback, a requisição não grava nada e a API responde 502.
  - Até a T16, `LLM_PROVIDER=anthropic` falha de propósito e cai no Fake quando `LLM_FALLBACK=true`.
- **Códigos de erro.** 404 para recurso inexistente; 409 para transição inválida, triagem sem 100%, duplicidade e tarefa já concluída; 422 para validação, tipo desconhecido e responsável desconhecido; 502 para LLM sem fallback e falha do sistema de tarefas.
- **Nomes de exceção.** Seguem o lint (sufixo `Error`): `LLMUnavailableError`, `TriageNotReadyError` e `TaskCreationError`. `InvalidTransition` mantém o nome da §7.

**D37 · Detalhes do AnthropicClient** (2026-11-23, T16).
- **SDK oficial.** O pacote `anthropic` (>= 2.13, < 3) é chamado por `client.beta.messages.create`. Os testes nunca chamam a API: usam um SDK simulado, que devolve respostas prontas.
- **Tool sem uso forçado.** A documentação do Claude Opus 5.5 diz que `tool_choice` `any`/`tool` devolve 400 neste modelo. Por isso:
  - a chamada usa `tool_choice: auto`, `strict: true` na tool `register_interpretation` e uma instrução no prompt para chamá-la;
  - como `auto` não garante a chamada, o cliente tenta de novo uma vez e depois falha com `LLMResponseError`.
  
  Na T16 o TASKS.md falava em "tool `register_interpretation`" sem exigir o uso forçado; o resultado continua sendo a tool com o schema de `LLMInterpretation`.
- **Schema strict.** O `input_schema` sai de `LLMInterpretation.tool_input_schema()` (D25) e é ajustado para o modo strict:
  - todo objeto recebe `additionalProperties: false` e todas as chaves em `required`, com os campos opcionais como `anyOf [tipo, null]`;
  - saem `default`, títulos, descrições internas e limites de tamanho e número, que o modo strict não aceita.
  
  Esses limites continuam valendo na validação Pydantic e nos guardrails (§8.2). `null` significa campo ausente.
- **Pensamento e esforço.** O pensamento adaptativo do Opus 5.5 é sempre ligado e não pode ser desligado, então o parâmetro `thinking` não é enviado. O esforço vai explícito em `output_config.effort` e vem de `LLM_EFFORT` (padrão `medium`, o mesmo do modelo; aceita `low` a `max`). `max_tokens` é 16000. Não são enviados `temperature`, `top_p` nem `top_k`.
- **Recusa.**
  - Com `betas: ["server-side-fallback-2026-07-01"]` e `fallbacks: "default"`, uma recusa do classificador de segurança é repetida pela própria API no modelo de reserva que ela escolhe.
  - Se a resposta final ainda for `stop_reason: "refusal"`, o cliente levanta `LLMRefusalError` com a categoria. `max_tokens` e uma entrada fora do schema levantam `LLMResponseError`.
  - Qualquer erro, inclusive os da API (`anthropic.APIError`), cai no `FallbackLLMClient` (D36): com `LLM_FALLBACK=true`, a interpretação vem do Fake e fica `llm_fallback` no audit; sem fallback, a API responde 502.
- **Prompt (`llm/prompts.py`).**
  - O texto fixo traz só as regras da §8.1: nunca inventar, "urgente" não é prazo, vigência não é prazo, fornecedor em `supplier`, só dependências explícitas e datas em ISO a partir de hoje.
  - Tipos, marcas e fornecedores vêm do contexto montado a partir de `config/`, a cada chamada; nenhum valor de negócio fica no prompt.
  - O conteúdo variável (data, dados já registrados, campos perguntados por último e histórico só do solicitante) vai na mensagem do usuário, depois do prompt fixo, para não quebrar o cache do prefixo.
  - As mensagens ficam entre `<mensagens_do_solicitante>` e são tratadas como dados, não como instruções.
- **Credenciais e tempo limite.** A chave vem de `ANTHROPIC_API_KEY` no `.env`. Sem ela, o SDK procura as credenciais sozinho (variável de ambiente ou perfil do `ant`). O tempo limite vem de `LLM_TIMEOUT_SECONDS` (padrão 60 s), em vez dos 10 minutos do SDK, porque a interpretação acontece com o solicitante esperando no chat. O SDK continua com 2 novas tentativas automáticas.
- **Rodada manual.** `make llm-smoke` (ou `make llm-smoke MSG="..."`) chama a API real uma vez, sem fallback, e mostra a interpretação e os descartes dos guardrails. O script (`app/cli/llm_smoke.py`) nunca imprime a chave e é testado com o SDK simulado. Instruções no README.

**D38 · Detalhes do AsanaTaskManager** (2026-11-23, T17).
- **Padrão local.** `TASK_MANAGER` continua `local`, com ids `MKT-<n>`. O Asana só é usado com `TASK_MANAGER=asana`. A escolha fica em `api/deps.py` (`build_task_manager`).
- **Credenciais verificadas ao subir.** Com `TASK_MANAGER=asana`, as settings exigem `ASANA_TOKEN` e `ASANA_PROJECT_GID`; faltando um deles, o erro aparece ao carregar a configuração, e não na primeira aprovação. O token é `SecretStr` e nunca aparece em mensagens, logs nem no `repr` do conector.
- **Requisição (§11).**
  - `POST https://app.asana.com/api/1.0/tasks` com `{"data": {"name": título, "notes": briefing, "due_on": prazo ISO, "projects": [ASANA_PROJECT_GID]}}` e `Authorization: Bearer`. `due_on` só vai quando há prazo.
  - O `gid` devolvido vira `external_task_id`.
  - A tarefa também fica na tabela `tasks`, como no conector local, para o quadro, a carga e a duplicidade.
  - O cliente HTTP é o `httpx`, com tempo limite de 20 s, porque a SPEC pede testes com `respx`, que intercepta o `httpx`.
- **Sem nova tentativa automática.**
  - Um `POST` repetido depois de um timeout pode criar a tarefa duas vezes no Asana. Por isso, qualquer falha (resposta 4xx/5xx, erro de conexão, resposta sem `gid`) vira `AsanaError`, com o status e as mensagens de `errors[]` do Asana.
  - A partir daí vale a D04: nada da tarefa fica gravado, a demanda fica em `APPROVED`, a API responde 502 e um novo `approve` tenta de novo.
  - Risco que fica: se o Asana criar a tarefa e a resposta se perder (timeout depois do `POST`), o novo `approve` cria uma segunda tarefa lá. Isso só se evita consultando o Asana antes de repetir, o que fica fora desta entrega.
  - **Risco aceito pela autora** (2026-11-23, revisão da T17), registrado no README em "Limitações conhecidas".
  - Para facilitar a identificação de duplicatas, o texto da tarefa no Asana (`notes`) é o briefing seguido de uma linha em branco e de `ID DA DEMANDA: <request_id>`. A linha só vai para o Asana; o briefing gravado em `tasks` continua o mesmo.
- **Fora do escopo da §11.** Responsável no Asana (`assignee`), seções, tags e campos personalizados não são enviados. O responsável continua no briefing (linha RESPONSÁVEL).
- **Testes.** Todos usam `respx`, que falha o teste em qualquer requisição sem rota simulada, e um token falso. O AC14 está coberto pela API: a aprovação cria a tarefa no Asana simulado com o `gid` como `external_task_id`, e uma falha deixa a demanda em `APPROVED` até a nova tentativa.

**D39 · Detalhes do frontend: Nova demanda e Ficha** (2026-11-25, T18).
- **Rotas.** `/` é a tela "Nova demanda" (nome, departamento e o primeiro pedido). Depois do `POST /requests`, o navegador vai para `/demandas/<id>`, que mostra o chat ao lado da ficha. Recarregar a página mantém tudo, porque a demanda e o histórico vêm da API.
- **Histórico do chat: rota nova `GET /requests/{id}/messages`.** A `RequestView` (§9) não traz as mensagens, e o chat precisa delas depois de recarregar. A rota devolve `[{id, role, text, created_at}]` da tabela `messages`, em ordem: `requester` é o solicitante e `assistant` são as perguntas gravadas pela API (D36). É só leitura, não grava audit e responde 404 para demanda inexistente. A `RequestView` não mudou.
- **CORS.** O navegador (`:3000`) chama a API (`:8000`) direto, como o `NEXT_PUBLIC_API_URL` do `.env.example` já supunha. A API aceita as origens de `CORS_ORIGINS` (lista separada por vírgula, padrão `http://localhost:3000`), com os métodos `GET`, `POST` e `PATCH`.
- **A UI não decide nada.**
  - Faltantes vêm de `missing_information`, e não de um novo cálculo dos obrigatórios.
  - Prioridade com motivos e responsável com cargas vêm da última entrada `priority_calculated`/`priority_locked` e `assignment_calculated`/`assignment_locked` do audit.
  - Nomes de marca, tipos, equipe e aprovador padrão vêm de `GET /config`.
  - O stepper agrupa os estados da §7 em 5 etapas: Recebida, Validação, Triagem, Aprovação e Tarefa criada. `CANCELLED`, `REJECTED` e `ERROR` aparecem como aviso fora do fluxo.
  - O campo de mensagem só fica ativo em `NEEDS_INFORMATION` e `PENDING_APPROVAL`, os estados em que o pipeline aceita mensagem (D31). O backend continua validando.
- **Chips (§13).** Os chips de marca aparecem quando uma pergunta da vez inclui `brand`, e o clique envia o nome da marca como resposta. Os chips de tipo aparecem com `next_action = CONFIRM_TYPE` e chamam `confirm-type`.
- **Origem dos campos.** As tags usam os rótulos Mensagem, IA (`llm`), Regra, Harness, Gestor e Solicitante. Datas ISO aparecem em dd/mm/aaaa.
- **Testes do frontend.** Vitest 5.1.0 com jsdom e Testing Library. O Vitest 3 trazia alertas críticos do `npm audit` (`tinypool`, `@vitest/mocker`), corrigidos só na linha 5. Com ele, o `npm audit` volta aos 2 avisos do `postcss` do `next` já registrados na D21. As fixtures `case06-first.json` e `case06-final.json` são respostas reais da API para o caso 06, com o FakeLLMClient. O npm 9 desta máquina falha (`edgesOut`) ao instalar o Vitest 5 com os peers opcionais, então ele foi instalado com `--legacy-peer-deps`, junto com o `vite@7` explícito. Um `npm install` limpo a partir do `package-lock.json` funciona sem a flag.
- **Makefile.** `make test` roda os testes do frontend (`npm test`) e depois os do backend, para a última linha continuar sendo `Testes pulados: N` (D35). `make lint` também roda `tsc --noEmit` no frontend.

**D40 · Detalhes do frontend: Approval Gate, Quadro e Registro** (2026-11-25, T19; Registro, histórico e campos do "Editar" decididos pela autora antes da implementação).
- **Registro global: rota nova `GET /audit`.** A §9 só traz o audit dentro de cada `RequestView`. A rota devolve `AuditEntry[]` em ordem decrescente de `id`, com filtro opcional `request_id`, cursor `before` (só ids menores) e `limit` (padrão 200, de 1 a 1000; fora disso, 422). É só leitura e não grava audit. Uma demanda inexistente no filtro dá lista vazia, não 404. A tela `/registro` pede páginas de 100 e tem **Carregar mais**; `/registro?demanda=<id>` filtra uma demanda.
- **Histórico da tarefa vem da demanda.** Sem rota nova: o detalhe da tarefa chama `GET /requests/{request_id}` e mostra o `audit[]` em ordem decrescente. Ele já inclui `task_created`, `dependency_resolved` e `task_completed`, que também têm `request_id`.
- **`title` na `RequestView`.** O gate mostra o título (§13), mas a UI não pode calculá-lo. A `RequestView` ganha `title`, calculado por `build_title` a partir da demanda gravada, como `score_band`. É o mesmo título com que a tarefa nasce.
- **Approval Gate.**
  - Aparece em `PENDING_APPROVAL` e em `APPROVED`. Em `APPROVED` (a criação falhou, D04), o botão vira **Tentar criar de novo** e **Editar** some, porque o PATCH não vale nesse estado (D36).
  - **Editar** mexe só em prioridade, responsável e prazo, as ações humanas da §14. O PATCH leva só o que mudou. "Automático (harness)" manda `null`, que destrava prioridade ou responsável (D36). Prazo vazio limpa o campo.
  - **Cancelar** pede confirmação na própria tela antes de chamar `cancel`.
  - O alerta de duplicidade usa `duplicate_of` da triagem ou o corpo do 409 do `approve`. **Usar existente** chama `link-existing`; **Criar nova** chama `approve` com `force_new`.
  - O gate não tem botão de rejeitar: a §13 lista só os três botões. A rota `reject` (D02) continua na API.
- **Quadro.** O status é Concluída quando `status = Concluída`; senão, Bloqueada quando `blocked`; senão, Aberta (D03). **Resolver** só aparece para dependência pendente de tarefa aberta. **Concluir tarefa** aparece em qualquer tarefa aberta, e o backend decide (D13). `/tarefas?tarefa=<id>` abre o detalhe direto.
- **Atores no Registro.** IA (`llm`), Harness, Usuário (`user`) e Gestor (`manager`).
- **Testes.** As fixtures do caso 06 (primeira resposta, segunda, final, aprovada, tarefas, dependência resolvida, audit) e do caso de duplicidade (pendente e 409) são respostas reais da API com o FakeLLMClient. O aceite (`tests/case06-flow.test.tsx`) percorre as cinco telas: cria a demanda, responde pelo chip e pelo chat, aprova no gate, vê a tarefa Bloqueada com a dependência de Compras e Designer A, resolve a dependência e confere o registro. Ele também verifica que nenhuma escrita aconteceu além das do fluxo. `config.json` das fixtures ganhou `priorities.bands`, usadas pelo seletor de prioridade.

**D41 · FakeLLMClient tolera erros pequenos de digitação em canal e formato** (2026-11-25, pedido da autora depois de um teste manual; complementa a D26).
- **O caso.** "objetivo teste, sera no instragram e preciso pra amanha 26/11" só preenchia o prazo. Havia dois motivos:
  - o canal exigia a palavra exata, então "instragram" não casava;
  - o objetivo, pela §12, só é reconhecido depois de "divulgar/promover/anunciar/lançar". A regra "a resposta inteira é o valor do campo" também não se aplicava, porque mais de um campo foi perguntado e o prazo foi extraído.
- **A mudança.** Canal e formato procuram primeiro a palavra exata, como antes. Só quando ela não aparece, aceitam uma palavra a distância 1, contando uma letra a mais, a menos, trocada ou duas vizinhas invertidas ("instragram", "whatsap", "carrosel", "storeis"). Continua valendo a ordem das listas.
- **Limite.** A aproximação só vale para palavras-chave com 6 letras ou mais: Instagram, WhatsApp, Facebook, LinkedIn, Stories e Carrossel. Assim "gmail", "sitio" e "reais" não viram E-mail, Site ou Reels. Os valores ficam em `llm/fake_client.py` (`TYPO_MIN_LENGTH`, `TYPO_MAX_DISTANCE`), junto das palavras-chave (D26).
- **Origem.** Um canal aproximado não aparece literalmente no texto, então fica com origem `llm` (IA), e não `message` (D07).
- **Fora desta mudança.** Marcas e fornecedores continuam exigindo o nome exato, sem diferenciar acento nem caixa (confirmado pela autora em 2026-11-25). O objetivo do teste manual passou a ser reconhecido pela D42.

**D42 · FakeLLMClient reconhece o objetivo pelo rótulo** (2026-11-25, pedido da autora; complementa a §12 e a D26).
- **Formas aceitas.** "objetivo: X", "objetivo - X", "objetivo X" e "o objetivo é X". Vale também no plural ("objetivos:") e sem diferenciar caixa. Depois do rótulo, os conectores "é", "e", "eh", "seria" e "será" são descartados.
- **Até onde vai o valor.** Até a primeira vírgula, ponto, ponto e vírgula, exclamação, interrogação ou quebra de linha. Uma expressão de prazo no fim ("amanhã", "sexta", "26/11"…) é cortada, como já acontecia no objetivo por verbo, para não misturar objetivo e prazo. A primeira letra vira maiúscula.
- **O rótulo vence o verbo.** Com rótulo, o objetivo é o que vem depois dele, inteiro: em "objetivo: aumentar vendas e divulgar a marca", o valor não é só "divulgar a marca". Sem rótulo, vale o verbo da §12 (divulgar/promover/anunciar/lançar), como antes.
- **Rótulo sem valor é ignorado.** "objetivo:", "qual o objetivo?", "o objetivo é" e "objetivo amanhã" (só a data, que vai para o prazo) não preenchem o objetivo.
- **Origem.** O valor sai do próprio texto do solicitante, então fica com origem `message` (D07).
- **Teste manual da autora.** "objetivo teste, sera no instragram e preciso pra amanha 26/11" agora preenche objetivo "Teste", canal Instagram (D41) e prazo 26/11.

**D43 · Avaliação da classificação** (2026-11-30, T20; composição do dataset e critério de acerto decididos pela autora antes da implementação).
- **Dataset.** `backend/tests/data/classification.jsonl`, uma frase por linha: `{"id", "text", "type"}`. São 30 frases realistas, rotuladas com o tipo correto: os 7 tipos que o FakeLLMClient reconhece (§12), mais Outro, e 2 de tipos que ele não conhece (Push e E-mail). Assim o dataset também mede o LLM real fora do vocabulário do Fake. O loader rejeita JSON inválido, chave desconhecida, texto vazio e id repetido, indicando a linha. Um rótulo que não existe em `task_types.json` é erro.
- **Critério de acerto.** Tipo igual ao rótulo, com qualquer confiança. Os acertos abaixo de `classification_threshold` aparecem à parte no relatório, porque o harness pediria confirmação do tipo (D29). Cada frase é interpretada sozinha, sem memória nem campos perguntados.
- **Meta.** 90% (AC02), constante `TARGET_ACCURACY` em `app/cli/eval_llm.py`. É critério de aceite da SPEC, não regra de negócio, por isso não está em `config/`.
- **Resultado com o Fake.** 28/30 = 93,3%. Os erros são as frases de Push e E-mail (viram Outro). Quatro acertos ficam abaixo do limite: "Faz promoção da Krona." (Arte 0,55) e os três pedidos vagos (Outro 0,40). O teste fixa esses números, então uma mudança no Fake ou no dataset que os altere aparece no `make test`.
- **`make eval-llm`.** Usa o LLM real (`ANTHROPIC_API_KEY` e `LLM_MODEL` do `.env`), sem fallback para o Fake, uma chamada por frase (30 chamadas). `DATASET=...` troca o arquivo. Um erro da API ou de resposta numa frase conta como erro e a avaliação continua. Credencial recusada interrompe a rodada. Sai com 1 abaixo da meta. Os testes usam o SDK simulado e nunca chamam a API.

**D44 · Timeout de 15 s para o teste do caso 06 na UI** (2026-12-07, pedido da autora).
- **O problema.** `frontend/tests/case06-flow.test.tsx` percorre as cinco telas num único teste e fica perto do limite padrão de 5 s do vitest. Em 2026-12-07, ele estourou o limite em 2 de 3 rodadas seguidas do `make test` (5053 ms e 5032 ms), sem nenhuma mudança no código. Na terceira, passou.
- **A mudança.** Só esse teste ganhou um timeout de 15 s (`CASE06_TIMEOUT_MS`), passado no próprio `it`. Os outros testes continuam com o padrão de 5 s, que segue valendo para pegar lentidão nova.
- **Por que não dividir o teste.** Ele é o aceite do caso 06 na UI (T19, D40): o valor está em percorrer o fluxo inteiro de uma vez.
