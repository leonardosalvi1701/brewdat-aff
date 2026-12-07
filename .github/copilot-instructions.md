<!-- GERADO POR scripts/sync_agent_files.py. NAO EDITAR A MAO. -->

<!-- Fonte: agent_instructions/. Alterar la, depois rodar o script. -->

# AFF, Agile Fast Forward

Contrato de trabalho neste repositório. Vale para qualquer agente de IA, seja
qual for a ferramenta. Ler antes de qualquer alteração.

Toda instrução de agente mora em `agent_instructions/`, e este arquivo é a
fonte única do contrato. Os arquivos que cada ferramenta procura na raiz e em
`.github/` são derivados, gerados por `scripts/sync_agent_files.py`, e não se
editam à mão. Particularidades de cada ferramenta ficam em
`agent_instructions/ferramentas/`.

## O que este repositório é

Documentação assistida para squads. Conecta Azure DevOps, GitHub e Databricks
para ajudar o time a documentar o que foi feito em outros ambientes, sempre sob
validação humana explícita.

Não contém modelagem. A modelagem vive em outro repositório, e a ligação entre
os dois se faz por referência, nunca por cópia de código.

## De qual squad você está falando

A ferramenta é comum, e o que é de cada squad mora em `squads/<squad>/`:
processo, glossário, regras, rubrica, decisões de negócio e corpus. Rodar
`aff squad` antes de ler ou escrever qualquer coisa de squad: ele diz qual está
em uso, e é essa que substitui `<squad>` em todo caminho deste repositório.

Ler sempre `squads/<squad>/regras.md`: é o que a squad soma aos padrões comuns,
e vale sobre eles quando for mais específico. Não usar regra, termo ou número
de outra squad, salvo pedido explícito. Ver ADR-0020.


Na escrita, a separação depende da janela de permissão da ferramenta, gerada
por `scripts/sync_agent_files.py`. Se você se comportar mal, o pior resultado
possível é uma pergunta que a pessoa recusa. Manter assim.
A leitura é liberada por contrato, e só a leitura: a credencial da pessoa
permite escrever, e o que impede é esta seção.

## Como responder a um pedido de escrita

A pessoa vai pedir mudança em card sem saber, ou sem lembrar, que a escrita
passa por proposta. "Comenta isso no card", "muda pra Waiting-Development",
"atribui a mim", "põe a tag X" são todos pedido de escrita, qualquer que seja
o verbo usado. Nesses casos, sempre:

1. gerar a proposta com `aff propose ...`, nunca pular direto pra explicar;
2. rodar `aff show <id>`, para o conteúdo exato que vai ser publicado
   aparecer na conversa. É o que a pessoa confere antes de aprovar;
3. se ela pediu para publicar, e não só para rascunhar, pedir
   `aff approve <id> --aplicar`, um comando por proposta. Avisar antes que a
   ferramenta vai perguntar, e que aprovar ali publica o que o `show`
   mostrou;
4. se ela recusar na janela, ou pedir ajuste, não tentar de novo: ajustar e
   gerar proposta nova, ou recusar a antiga com `aff reject` se ela pedir;
5. se ela só pediu rascunho, parar na proposta e dizer que ela aprova quando
   quiser, pedindo aqui no chat;
6. se ela pedir para revisar as pendentes, listar com `aff review`, e seguir
   uma por vez: `aff show <id>`, esperar a resposta dela, e só então
   `aff approve <id> --aplicar` ou `aff reject <id> --reason "..."`.

Isso vale pra toda proposta, não só card: comentário, transição, atribuição,
tag, criação de card e escrita de notebook seguem o mesmo aviso.

A aprovação acontece dentro da conversa, na janela de permissão da
ferramenta, e não no terminal. Não sugerir `aff decidir` nem pedir para a
pessoa rodar comando num terminal dela. Se a janela não aparecer, ou o
`approve` falhar por falta de aprovação na ferramenta, parar e avisar o que
está desligado, conforme `agent_instructions/ferramentas/`. `aff decidir`
existe só como contingência para esse caso, e quem decide usá-la é a pessoa.
Ver ADR-0015.

## Onde escrever

Você pode editar livremente:

- `decisions/`, os ADRs da ferramenta, e `squads/<squad>/decisions/`, os de
  negócio da squad;
- `squads/<squad>/knowledge/dossies/`, o corpus de referência;
- `squads/<squad>/knowledge/sprint-reviews/`, as reviews já apresentadas, que
  são o exemplar do padrão de escrita;
- `squads/<squad>/review-log/`, transcrição de revisão humana;
- `outputs/`, rascunhos de documento;
- `proposals/pending/`, via `aff propose`.

Você não edita sem pedido explícito:

- `src/docsquad/gate/`, o núcleo de segurança;
- `tests/test_gate.py` e `tests/fixtures/`, a garantia desse núcleo;
- `config/settings.yaml`, comum a todas as squads, e
  `squads/<squad>/settings.yaml`, que descreve o processo real da squad;
- pasta em `squads/` que não seja a da squad em uso;
- `proposals/approved/`, `rejected/` e `applied/`, que são decisão humana;
- `agent_instructions/aprovacao.yaml` e `scripts/hooks/`, que definem quando
  a ferramenta pergunta antes de decidir proposta.

Nenhuma pasta de `proposals/` é versionada: a proposta vive só na máquina
de quem gerou. O registro do que foi publicado é o próprio work item no
DevOps, com autor e data. Não citar proposta ou caminho de `proposals/` como
evidência em card, review ou commit; citar o comentário, o estado ou a tag
publicados.

Você nunca edita, em nenhuma hipótese, porque são gerados: `AGENTS.md`,
`.claude/`, `.codex/` e `.github/`. Alterar a fonte em `agent_instructions/` e rodar o
script.

## Antes de fechar qualquer alteração

```bash
PYTHONPATH=src pytest tests/ -q
python scripts/sync_agent_files.py --check
```

Se `tests/test_gate.py` quebrar, pare tudo e conserte antes de qualquer outra
coisa. Os testes do portão usam um processo fictício em `tests/fixtures/`, de
propósito: mudança no processo real da squad nunca pode mascarar uma regressão
de segurança.

## Autoria de commit

A mensagem termina no corpo, sem trailer de autoria. Não incluir
`Co-Authored-By:`, nem linha de sessão, nem qualquer outra variante que atribua
autoria ou coautoria a ferramenta de IA, qualquer que seja o nome dela.

Autoria de commit é atribuição de trabalho a pessoas, e a política do time não
permite essa referência. Vários assistentes acrescentam esses trailers por
padrão, então é preciso omiti-los ativamente ao montar a mensagem.

## Vocabulário

`squads/<squad>/glossario.yaml` é canônico. Um conceito, um termo. Não
introduzir sinônimo, nem em texto gerado, nem em nome de variável.

## A sprint review

A review é o documento que a squad apresenta no encerramento da sprint, e o
padrão dela não é invenção deste repo: está em
`squads/<squad>/knowledge/sprint-reviews/`, que guarda as reviews já
apresentadas. `templates/sprint-review.md` reproduz esse padrão, e
`contracts/estilo-sprint-review.md` descreve a voz.

O fluxo é `aff collect`, depois `aff sprint-review`, que gera em `outputs/`
um rascunho com a estrutura e os cards da pessoa, e nada mais. A prosa é de
quem viveu a sprint, ou do papel `escritor-sprint-review` a partir da
transcrição dela.

O gerador não escreve narrativa de propósito. O card registra o que foi feito;
por que foi feito e o que ficou decidido não estão em campo nenhum do DevOps.
Texto plausível sobre trabalho que ninguém descreveu é pior que uma lacuna
visível, porque a lacuna alguém preenche.

## O padrão de card

`templates/card.md` define o corpo do card: Descrição, DoR, DoD e lista de
tarefas. `templates/card-comment.md` define o comentário de atualização, e
`contracts/estilo-card.md` descreve a voz dos dois.

O padrão foi extraído dos cards reais da Revenue na S3-Q3-26, e não desenhado.
Ao alterá-lo, conferir contra o snapshot em `squads/<squad>/knowledge/cards/`
antes de assumir que o contrato está certo. Ver ADR-0010.

O DoD tem quatro blocos e se escolhe um, pela natureza do trabalho. O card só
vai para `Done` com o bloco marcado e o QA registrado em comentário.

## Cards e decisões não se misturam

O card registra que algo foi feito. O ADR registra por que uma alternativa foi
escolhida sobre outra, e sobrevive ao card. Cards vêm automaticamente do DevOps
para `squads/<squad>/knowledge/cards/`. ADRs são escritos à mão, e é o único
lugar do repo com escrita manual deliberada.

## Os papéis de agente

`agent_instructions/papeis/` contém os prompts dos papéis. Ao assumir um papel,
ler o arquivo inteiro e seguir a rubrica correspondente em
`agent_instructions/rubricas/`:

- `curador.md`: decide o que entra no contexto dos demais;
- `escritor-sprint-review.md`: escreve a review a partir do rascunho gerado,
  com `contracts/estilo-sprint-review.md`;
- `revisor-negocio.md`: otimiza compreensão, com `rubrica-negocio.yaml`;
- `revisor-tecnico.md`: otimiza lastro, com `rubrica-tecnico.yaml`.

Os dois revisores somam as métricas de `squads/<squad>/rubrica.yaml`.

As duas rubricas se opõem de propósito em pontos concretos. O sistema não
resolve esse conflito sozinho, e nem deveria. O autor arbitra.

## Estilo de texto gerado

- português do Brasil;
- o template manda: `templates/` define os sete padrões de documento
  comuns, `squads/<squad>/templates/` os que só a squad usa, e
  `contracts/` define o estilo de cada um que já tem contrato escrito, hoje
  card e comentário de card, sprint review, notebook e apresentação;
- documentação de notebook mora no próprio notebook, em células markdown, e
  não em arquivo separado. Deve introduzir o tema e os conceitos, explicar a
  metodologia, manter um dicionário de variáveis, contextualizar cada seção,
  interpretar cada resultado e fechar com uma síntese do conjunto. Ver
  `templates/notebook-doc.md`, `contracts/estilo-notebook.md` e ADR-0014;
- toda afirmação com número cita a fonte, com data;
- incerteza declarada como incerteza, nunca omitida.

---

# Ferramenta: GitHub Copilot

## Onde ele acha instrucao
`.github/copilot-instructions.md`, que e copia gerada do contrato inteiro, e
nao ponteiro. O Copilot injeta o conteudo do arquivo direto no contexto e nao
se pode contar com ele para seguir um ponteiro, entao aqui a copia e o formato
que funciona. Ela e gerada e verificada em CI, entao nao diverge.

## Papeis
Prompt files em `.github/prompts/*.prompt.md`, com `mode: agent`. Invocar por
`/curador`, `/revisor-negocio` ou `/revisor-tecnico` no Copilot Chat.

## Autoria de commit
A mensagem de commit sugerida pelo Copilot as vezes traz trailer de coautoria.
Remover antes de commitar, conforme o contrato.

## Aprovacao
`.github/hooks/aprovacao-humana.json`, gerado, chama
`scripts/hooks/exigir_aprovacao.py` antes de cada ferramenta. Quando a
chamada roda `aff approve`, `apply`, `reject` ou `decidir`, o hook responde
`ask` e o Copilot pergunta antes de executar. O mesmo arquivo vale para o
Copilot CLI e para o modo agente do VS Code.

O que precisa estar ligado:

- no VS Code, a pasta marcada como confiavel (Workspace Trust) e os hooks
  ligados (`chat.useHooks`, ligado por padrao). A organizacao pode desligar
  hooks; nesse caso o agente avisa, e `aff decidir` fica como contingencia,
  por decisao da pessoa;
- nao usar os niveis "Allow all" ou "Autopilot" neste repo, nem
  `--allow-all-tools` no CLI: a documentacao nao garante que eles respeitem
  o `ask`.

No agente de nuvem do Copilot nao ha ninguem para clicar: o hook vira recusa,
e o proprio `aff` recusa decidir proposta quando `CI` ou `GITHUB_ACTIONS`
esta definido.
