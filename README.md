# AFF, Agile Fast Forward

Documentacao assistida para squads: a IA rascunha, voce aprova. Cada pessoa do
time liga as proprias credenciais e o agente de IA que ja usa, e
passa a interagir com os proprios cards de forma automatica e dinamica. O
agente le Azure DevOps, GitHub e Databricks, e ajuda a automatizar etapas de
documentacao e de validacao de tarefas, como escrever o rascunho da sprint
review ou o comentario de um card a partir do que de fato mudou. Sempre sob
validacao humana explicita: o agente nunca escreve nada sozinho, so propoe.

A ferramenta e uma so, e o que e de cada squad (board, glossario, regras,
decisoes) mora em `squads/<squad>/`. A Revenue e a primeira. Para cadastrar a
sua, ver [squads/README.md](squads/README.md).

> **Depois de clonar, rode `scripts/preparar_ambiente.sh` antes de usar
> qualquer comando `aff`.** Na primeira vez ele cria
> `config/usuarios.local.yaml` e para, para voce preencher a sua identidade;
> na segunda, instala o que falta, exige o login no Azure e cria o seu perfil
> SSO do Databricks. Sem ele o `aff` nao autentica. Ver
> [Preparacao do ambiente](#preparacao-do-ambiente).

---

## O principio que organiza tudo

Nenhum agente escreve em sistema externo. Agentes produzem **propostas**, que
sao arquivos JSON em `proposals/pending/`. Um humano aprova. Um executor
separado aplica apenas o que esta em `proposals/approved/`.

As propostas vivem so na maquina de quem gerou: nenhuma pasta de
`proposals/` e versionada. O registro do que foi publicado e o proprio work
item no DevOps, onde o comentario, o estado e a tag ficam com autor e data.

A separacao e fisica, nao contratual: o codigo dos agentes nao importa o
`Executor`. Se um agente se comportar mal, o pior resultado possivel e um
arquivo JSON que ninguem aprovou.

O executor revalida a politica no momento de aplicar, nao so na geracao. Uma
transicao para `Done` continua bloqueada mesmo que tenha sido aprovada por
engano, porque fechar card e decisao humana feita na interface do DevOps.

---

## Como comecar

Passo a passo, do clone ao primeiro comentario publicado num card.

### 1. Clonar, informar sua identidade e preparar o ambiente (obrigatorio)

Antes de comecar:

- **no Windows, tudo roda dentro do WSL**, inclusive o clone. O `aff` so
  enxerga as CLIs instaladas no mesmo ambiente em que ele roda: um `az`
  instalado no Windows nao serve para o `aff` do WSL;
- **Python 3.12 instalado.** O script instala as CLIs, mas nao o Python, e o
  projeto exige a serie 3.12 (`requires-python = "==3.12.*"`).

Sao cinco passos:

```bash
# 1. clonar
git clone https://github.com/leonardosalvi1701/brewdat-aff.git
cd brewdat-aff

# 2. rodar o script uma vez: ele cria config/usuarios.local.yaml e para.
#    --squad e o nome da sua pasta em squads/
scripts/preparar_ambiente.sh --squad revenue

# 3. editar config/usuarios.local.yaml: preencher github e git_email
#    pelos seus dados

# 4. rodar o script de novo: instala, faz os logins e confere tudo
scripts/preparar_ambiente.sh --squad revenue

# 5. ativar o ambiente, em todo terminal novo
source .venv/bin/activate
```

O que vai em cada campo do passo 3 esta na tabela de
[Primeiro passo](#primeiro-passo-informar-sua-identidade-depois-rodar-o-script-obrigatorio).
So identificadores: nada de token, senha ou chave. O arquivo fica fora do git,
entao seus dados nao vao para commit. O script para antes de instalar
qualquer coisa se algum campo continuar vazio ou com `PREENCHER_...`.

**Pronto quando** o script termina com `ok Azure DevOps` e `ok Databricks`, e
`aff quem-sou-eu` mostra voce. O que o script faz, as opcoes e o caminho
manual estao em [Preparacao do ambiente](#preparacao-do-ambiente).

### 2. Autenticar nas fontes de dado

O script ja deixa DevOps e Databricks autenticados. Esta secao explica cada
fonte, e o que fazer para o GitHub, que o script nao configura.

#### 2.1 Azure DevOps (obrigatorio)

Pelo `az login` interativo. O script mostra `usuarios.azure` para orientar a
escolha no navegador e compara o valor com a conta autenticada. Nao precisa de
nada no `.env`. Quando a sessao expira, rode
`scripts/preparar_ambiente.sh` de novo (no WSL, com `--device-code`).

`az login` interativo nao recebe o e-mail como argumento. O parâmetro
`--username` e usado junto com senha e nao atende ao fluxo corporativo com MFA;
por isso, o script verifica a conta retornada e para se ela diferir de
`usuarios.azure`. Consulte a [documentacao de login interativo do Azure CLI](https://learn.microsoft.com/en-us/cli/azure/authenticate-azure-cli-interactively).

`AZDO_USER_EMAIL` e preenchido a partir de `usuarios.devops_email` e usado pelo
`--meus`; `aff config-check` confirma o e-mail que o Azure DevOps devolve.
`AZDO_PAT` no `.env` fica so para execucao sem sessao interativa. Preenchido,
ele tem precedencia sobre o `az login`, e a identidade devolvida pelo DevOps
continua sendo comparada com o campo configurado.

```bash
aff config-check       # valida credenciais sem escrever nada
aff quem-sou-eu        # confirma como o DevOps te identifica
aff squad              # qual squad esta em uso
```

#### 2.2 GitHub (opcional: evidencia de commit)

Sem isso, o snapshot sai sem evidencia de commit e registra a ausencia em
vez de falhar. Com isso, `aff collect` traz os commits de cada repo
configurado e os correlaciona ao card pela mensagem (`AB#2680725`,
`#2680725` ou `[2680725]`), e essa correlacao vira materia-prima para a
sprint review e para o comentario de card.

1. Gere um Personal Access Token no GitHub (Settings > Developer settings >
   Personal access tokens), com escopo de leitura de conteudo dos repos que
   voce quer acompanhar (`repo`, no classico; `Contents: Read-only`, no
   fine-grained). Se a org `BrewDat` usa SSO, autorize o token para ela logo
   depois de criar.
2. Preencha `GITHUB_TOKEN` no `.env`. `aff config-check` consulta a identidade
   associada ao token e compara o login com `usuarios.github`.
3. Confira se o repo que voce quer acompanhar esta em
   `squads/<squad>/settings.yaml`, em `github.repos`. E uma lista, nao um campo
   unico: se voce trabalha em mais de um repo (por exemplo o
   `BrewDat/brewtiful`, alem do repo do modelo de volume ja configurado),
   acrescente uma linha por repo:

   ```yaml
   github:
     repos:
       - BrewDat/brewdat-saz-saz-sales-revenue-promophoenix-volume-mlp
       - BrewDat/brewtiful
   ```

   Essa lista e compartilhada pela squad inteira, entao editar
   esse arquivo e igual a editar `estados_validacao` ou qualquer
   outro pedaco do processo real: vale para todo mundo, confira com o time
   antes de mudar.
4. Referencie o numero do card na mensagem de commit (`AB#2680725` ou
   `#2680725`) para a correlacao funcionar. Commit sem referencia cai em
   `commits_sem_card` no snapshot, visivel mas nao associado a nenhum card.

#### 2.3 Databricks (opcional: inventario de notebook)

Sem isso, o snapshot sai sem inventario de notebook. Com isso, o agente
sabe quais notebooks mudaram e quais ainda nao tem cabecalho documentado
(`aff notebooks`), o que tambem vira materia-prima para documentacao e
comentario de card.

O workspace nao permite gerar token pessoal: o acesso e por perfil SSO. O
comando SSO abre o fluxo do navegador e nao aceita o e-mail como argumento; o
script consulta `databricks current-user me` depois do login e para se a conta
nao corresponder a `usuarios.databricks`.

1. O script reaproveita um perfil SSO que voce ja tenha para o workspace da
   squad e grava o nome em `usuarios.databricks_perfil`. So cria outro se
   nenhum servir. Para criar a mao, trocar ou recriar, ver
   [Criar o perfil do Databricks](#criar-o-perfil-do-databricks).
2. O workspace e `databricks.host`, no mesmo arquivo. `DATABRICKS_HOST` no
   `.env`, se preenchido, tem precedencia.
3. A pasta do produto no workspace e `/Workspace/Users/<seu login>/aff`,
   e cada pessoa tem a sua. E dela que o inventario le, e so nela que uma
   proposta aprovada pode escrever notebook. O script cria a pasta se ela
   nao existir. A mao:
   ```bash
   databricks workspace mkdirs "/Workspace/Users/<seu login>/aff" --profile revenue
   ```
   Troque `revenue` pelo nome do seu perfil, que aparece em `aff config-check`.
   Em `squads/<squad>/settings.yaml` o caminho aparece como
   `/Workspace/Users/{usuario}/aff`: o `{usuario}` e trocado pelo
   login de quem esta autenticado, entao a mesma linha serve para a squad
   inteira.

```bash
aff config-check       # valida DevOps e Databricks, nao checa GitHub
aff collect            # se o GitHub estiver certo, sai sem commits_erro
```

### 3. Ligar ao agente de IA que voce usa

O repo roda em qualquer agente que leia instrucao de arquivo. Os arquivos que
cada ferramenta procura (`AGENTS.md`, `.claude/`, `.codex/`, `.github/`) ja
vem no clone: abrir o agente na pasta do repo basta para ele enxergar o
contrato e os papeis (`/curador`, `/escritor-sprint-review`,
`/revisor-negocio`, `/revisor-tecnico`, ou o equivalente da ferramenta).

A aprovacao de proposta acontece no proprio chat, pela janela de permissao da
ferramenta (ver o passo 5). Para a janela aparecer, cada ferramenta tem uma
condicao, descrita em `agent_instructions/ferramentas/`:

| Ferramenta | O que precisa estar ligado |
|---|---|
| Claude Code | nada: a regra vem em `.claude/settings.json` |
| Codex | marcar o projeto como confiavel na primeira abertura, e nao rodar com aprovacao desligada (`--yolo`) |
| Copilot | pasta confiavel no VS Code, hooks ligados, e sem "Allow all", "Autopilot" ou `--allow-all-tools` |

So quem altera `agent_instructions/` precisa regenerar os derivados:

```bash
python scripts/sync_agent_files.py           # regenera os derivados
python scripts/sync_agent_files.py --check   # falha se algum estiver atrasado
```

### 4. Puxar a sprint e gerar o paper da review

```bash
aff collect                       # snapshot: cards + commits + notebooks
aff sprint --meus                 # conferir os seus cards, nos grupos da review
aff sprint-review                 # rascunho da sua parte, em outputs/
```

Dai em diante e trabalho do papel `/escritor-sprint-review` (ver "A sprint
review" abaixo): ele le o rascunho e escreve a prosa a partir dele, nunca
inventando o que o board nao registra.

### 5. Comentar num card, sem escrever direto no DevOps

Nenhum agente chama a API do DevOps para comentar, por mais autonomia que a
ferramenta permita configurar: e a regra que nao se negocia deste repo, ver
acima. O caminho e sempre proposta, aprovacao, execucao, e so o ultimo passo
escreve de fato.

`rascunho.md`, abaixo, e onde a automacao acontece: e o agente que escreve
esse arquivo, no formato de `templates/card-comment.md` e no estilo de
`contracts/estilo-card.md`, usando como fonte o card, os commits que
referenciaram o card (se o GitHub estiver conectado) e o notebook que mudou
(se o Databricks estiver conectado). Voce so aponta o arquivo:

Pelo chat, o caminho normal, voce so pede: "comenta isso no card 2680725".
O agente gera a proposta, mostra o texto exato com `aff show`, e pede para
rodar `aff approve <id> --aplicar`. A ferramenta para e pergunta se pode
executar: aprovar ali e a sua aprovacao, e publica. Recusar ali nao publica
nada, e a proposta continua pendente.

```bash
aff propose comment 2680725 --file rascunho.md   # agente: proposals/pending/*.json
aff show a3f9c210                                # agente: o texto exato, na conversa
aff approve a3f9c210 --aplicar                   # a ferramenta pergunta; voce aprova
```

A pergunta e garantida pela configuracao de cada ferramenta, gerada de
`agent_instructions/aprovacao.yaml` por `scripts/sync_agent_files.py`: regra
`ask` no Claude Code, regra `prompt` no Codex e hook no Copilot, no CLI e no
VS Code. O que precisa estar ligado em cada uma esta em
`agent_instructions/ferramentas/`. Ver ADR-0015.

Para revisar varias de uma vez, tambem pelo chat: "revisa as propostas
pendentes". O agente lista com `aff review` e segue uma por vez, `aff show`
e depois `approve` ou `reject` conforme a sua resposta, com a janela
perguntando a cada uma.

A identidade de quem aprova sai do `az login`; `--by` sobrescreve. Nenhum dos
comandos de decisao roda em CI.

`aff propose` e o unico comando de escrita que um agente roda sem perguntar.
Decidir e sempre seu, na janela de permissao, dentro da conversa.

`aff decidir`, o caminho interativo do terminal, fica so como contingencia
para quando a janela de uma ferramenta nao funcionar (hooks desligados pela
organizacao, Codex com aprovacao desligada). Nao e o fluxo da squad.

---

## Preparacao do ambiente

### Primeiro passo: informar sua identidade; depois rodar o script (obrigatorio)

A sua identidade mora em `config/usuarios.local.yaml`, que fica fora do git.
Na primeira execucao, `scripts/preparar_ambiente.sh` cria esse arquivo a
partir de `config/usuarios.example.yaml` e para. Preencha `github` e
`git_email` e rode o script de novo. Os demais campos ele le das contas que ja
estao autenticadas na sua maquina, pergunta se sao suas e grava:

| Campo | Quem preenche | O que e |
|---|---|---|
| `usuarios.github` | voce | Seu login do GitHub, sem `@`. |
| `usuarios.git_email` | voce | Valor de `git config user.email`, usado nos seus commits. |
| `usuarios.azure` | o script | Conta do `az login`. |
| `usuarios.devops_nome` | o script | Seu nome como aparece nos cards. |
| `usuarios.devops_email` | o script | E-mail da sua conta no Azure DevOps. Em parte das contas e a matricula, e nao nome.sobrenome. |
| `usuarios.databricks` | o script | Conta autenticada no perfil do Databricks. |
| `usuarios.databricks_perfil` | o script | Nome do seu perfil em `~/.databrickscfg`. Vazio, vale o padrao da squad. |

Use identificadores, nao tokens, senhas ou chaves. Conta diferente da que esta
no arquivo so e aceita com a sua resposta no terminal. Rodado por um agente,
sem terminal, o script para e diz o que fazer.

`config/settings.yaml` e comum a todas as squads e e versionado: nao coloque
dado pessoal nele. `databricks.perfil`, em `squads/<squad>/settings.yaml`, e so
o nome padrao para quem ainda nao tem perfil; na Revenue e `revenue`.

**Clone anterior ao arquivo local**, com a identidade preenchida no
`config/settings.yaml`: o `git pull` recusa sobrescrever o arquivo alterado.
Guarde os cinco valores (`git diff config/settings.yaml` mostra), descarte com
`git checkout config/settings.yaml`, faca o `git pull` e rode o script, que
cria o arquivo local para voce preencher. Se os valores continuarem no
settings, o script os copia para o arquivo local e avisa para descartar.

Para que serve cada campo, alem de identificar voce:

- `usuarios.azure` e mostrado antes do login e comparado com a conta
  autenticada;
- `usuarios.devops_nome` e `usuarios.devops_email` sao comparados com a conta
  do DevOps, e basta um dos dois bater. O `--meus` procura pelo id da conta, e
  so recorre a eles se o id nao estiver em nenhum card;
- `usuarios.git_email` configura o `user.email` local deste clone;
- `usuarios.github` seleciona a conta na CLI `gh`, quando ela ja estiver
  autenticada, e e comparado com o dono do `GITHUB_TOKEN`;
- `usuarios.databricks` e conferido por `databricks current-user me` depois
  do login SSO, que nao aceita e-mail como argumento: no navegador, entre com
  essa conta.

Para ver os cards de outra pessoa, `aff sprint --de` aceita nome, parte do nome
ou e-mail, sem diferenciar acento. Se o termo servir para mais de uma pessoa,
ele lista todas e nao escolhe.

`aff config-check` repete todas as conferencias.

Depois de preencher, rode `scripts/preparar_ambiente.sh`. Depois da validacao
de identidade, ele faz, nesta ordem:

1. cria o `.venv` e instala `requirements.txt`;
2. cria o `.env` a partir do `.env.example`, se ainda nao existir, e preenche
   `AFF_SQUAD`;
3. instala o Azure CLI, ou atualiza se estiver abaixo do minimo;
4. **usa a sessao do `az` que ja existe**, ou faz o `az login`, e confirma a
   conta do Azure e a do DevOps;
5. instala ou atualiza a CLI do Databricks;
6. **reaproveita um perfil SSO que ja aponte para o workspace da squad**, e so
   cria outro se nenhum servir (ver
   [Criar o perfil do Databricks](#criar-o-perfil-do-databricks));
7. termina com `aff config-check`, que deve mostrar `ok Azure DevOps` e
   `ok Databricks`.

O `.env` nao precisa de mais nada para o fluxo normal:

| Variavel | O que fazer |
|---|---|
| `AFF_SQUAD` | o script preenche com a squad de `--squad`, ou com a unica cadastrada |
| `DATABRICKS_HOST` | deixar de fora: o workspace vem do `settings.yaml` da squad |
| `AZDO_USER_EMAIL` | o script preenche |
| `AZDO_PAT` | deixar vazio: preenchido, ele passa na frente do `az login` |
| `GITHUB_TOKEN` | opcional, para evidencia de commit (ver 2.2) |

Pede `sudo` apenas para instalar ou atualizar CLI, e abre o navegador para os
dois logins. Pode ser rodado de novo sem estrago. **Rode de novo sempre que:**

- o `aff` reclamar de sessao expirada ou de credencial ausente;
- quiser trocar ou recriar o perfil do Databricks;
- quiser atualizar as CLIs (`--atualizar`);
- o `.venv` for apagado ou o `requirements.txt` mudar.

Em cada terminal novo, antes de usar o `aff`: `source .venv/bin/activate`.

| Opcao | Efeito |
|---|---|
| `--squad revenue` | escolhe a squad, pelo nome da pasta em `squads/`, e grava em `AFF_SQUAD` |
| `--perfil revenue` | escolhe o perfil do Databricks sem perguntar, e grava em `usuarios.databricks_perfil`. Se o nome nao existir, cria |
| `--atualizar` | forca atualizar `az` e `databricks` mesmo acima do minimo |
| `--device-code` | login por codigo, sem abrir navegador. Padrao no WSL |
| `--sem-databricks` | pula a instalacao e o login do Databricks durante o setup. A conferencia final ainda exige CLI e perfil Databricks validos; use se eles ja estiverem prontos. |

### Requisitos

O script instala e confere as CLIs e os logins. O Python precisa estar
instalado antes. A tabela serve para conferir ou para quem prepara a maquina
a mao.

| Requisito | Versao | Para que serve |
|---|---|---|
| Python | 3.12.x | exigido pelo projeto (`requires-python = "==3.12.*"`) e usado pelo `aff`. O script procura um Python da serie 3.12, para com o comando de instalacao se nao achar, e recria o `.venv` se ele tiver sido criado com outra versao |
| Azure CLI (`az`) | 2.60.0 | login no Azure, que autentica a leitura do Azure DevOps. **Obrigatorio** |
| CLI do Databricks (`databricks`) | 1.0.0 | login SSO no workspace, que autentica a leitura de notebooks |
| Sessao `az login` | valida | sem ela o `aff` nao le o board |
| Perfil SSO do Databricks | valido, para o workspace da squad, com qualquer nome | sem ele o snapshot sai sem inventario de notebook |

Nenhum dos dois logins usa segredo no `.env`. As CLIs guardam a sessao no
proprio cache e renovam o token sozinhas; quando a sessao expira, a mensagem de
erro diz qual login refazer.

### Criar o perfil do Databricks

O workspace nao permite gerar token pessoal, entao o `aff` acessa o
Databricks por um **perfil SSO**: uma entrada com nome no arquivo
`~/.databrickscfg`, autenticada com a sua conta corporativa. O nome e seu, e
fica em `usuarios.databricks_perfil`. Os exemplos abaixo usam os valores da
Revenue. Ver ADR-0023.

**Pelo script (recomendado).** Rode `scripts/preparar_ambiente.sh`. Ele lista os
perfis SSO que voce ja tem para o workspace da squad, com a sessao e a conta de
cada um, e pergunta qual usar:

- sessao valida: usa o perfil como esta, sem novo login;
- sessao expirada: refaz o login no mesmo perfil;
- nenhum perfil serve: cria um com o nome padrao da squad. Se o nome ja for de
  um perfil de outro tipo ou de outro workspace, usa `<nome>-sso` e nao mexe no
  seu.

A escolha fica gravada, e o script nao pergunta de novo.

**A mao.** Um comando cria o perfil, se ele nao existe, ou refaz o login, se
ele ja existe:

```bash
databricks auth login \
  --host https://adb-1820723078635205.5.azuredatabricks.net \
  --profile revenue
```

1. O navegador abre na tela de login da Microsoft. Entre com a conta
   corporativa. No WSL, se nao abrir, copie a URL que aparecer no terminal
   para o navegador do Windows; o login termina sozinho.
2. A CLI grava o perfil em `~/.databrickscfg`:
   ```ini
   [revenue]
   host      = https://adb-1820723078635205.5.azuredatabricks.net
   auth_type = databricks-cli
   ```
   O token nao vai para esse arquivo. Fica no cache da CLI, que o renova.
3. Confira: `databricks auth profiles` deve listar `revenue` com
   `Valid: YES`.
4. Aponte o repo para ele em `config/usuarios.local.yaml`:
   ```yaml
   usuarios:
     databricks_perfil: "revenue"
   ```
5. Confira no repo: `aff config-check` deve mostrar `ok Databricks`.

**Sessao expirada.** Rode o mesmo
`databricks auth login --host <DATABRICKS_HOST> --profile revenue`, ou o script
de novo.

**Trocar ou apagar.** Para usar outro perfil, rode
`scripts/preparar_ambiente.sh --perfil <nome>`. Nao mude `databricks.perfil` no
`settings.yaml` da squad, que e versionado e vale para todos. Para
apagar uma entrada antiga, remova o bloco `[nome]` do `~/.databrickscfg`.

A extensao do Databricks no VS Code usa o mesmo `~/.databrickscfg`, mas nem
todo perfil dela serve para o `aff`: so o de login SSO, com
`auth_type = databricks-cli`. Perfil `azure-cli` ou de PAT aparece como valido
em `databricks auth profiles`, mas nao atende a autenticacao SSO usada pelo
repo. O script deixa esses perfis como estao.

O terminal integrado pode exportar `DATABRICKS_CONFIG_PROFILE`. O código do
repo continua usando o seu perfil e passa `--profile` explicitamente. Ja
`DATABRICKS_HOST` e `DATABRICKS_TOKEN` passam na frente, e o `aff config-check`
avisa quando estao definidos e mudam o destino. Para comandos `databricks` digitados manualmente sem
`--profile`, essa variável ainda pode selecionar outro perfil.

### Passo a passo manual

O que o script faz, para quem prefere rodar cada etapa.

**1. Python e dependencias**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt     # inclui o proprio repo, e cria o comando `aff`
cp .env.example .env
```

Em cada terminal novo: `source .venv/bin/activate`.

**2. Instalar o Azure CLI**

```bash
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash    # Ubuntu, Debian e WSL
brew install azure-cli                                    # macOS
```

**3. Atualizar o Azure CLI**

```bash
az version          # confere a versao
az upgrade --yes    # atualiza pelo mesmo gerenciador que instalou
```

**4. Login no Azure (obrigatorio)**

```bash
az login                      # no navegador, escolha usuarios.azure
az login --use-device-code    # no WSL; escolha usuarios.azure no navegador
az account show               # confere quem esta logado
```

No login por codigo, abrir `https://microsoft.com/devicelogin` no navegador do
Windows e digitar o codigo que aparecer. Se a conta tiver mais de um tenant e o
login cair no errado: `az login --tenant <tenant>`.

O `aff` usa essa sessao direto, sem extensao `az devops`. Deixe `AZDO_PAT`
vazio no `.env`: preenchido, ele tem precedencia sobre o `az login`.

**5. Instalar a CLI do Databricks**

```bash
curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sudo sh   # Linux e WSL
brew tap databricks/tap && brew install databricks                                           # macOS
```

**6. Atualizar a CLI do Databricks**

```bash
databricks -v                                   # confere a versao
sudo rm /usr/local/bin/databricks               # o instalador nao sobrescreve,
curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sudo sh   # entao remove e instala de novo
brew upgrade databricks                         # macOS
```

**7. Perfil SSO do Databricks**

Seguir [Criar o perfil do Databricks](#criar-o-perfil-do-databricks), na
parte "A mao".

**8. Conferir**

```bash
aff config-check     # uma linha por item: repo, .env, DevOps, CLI, host, perfil, login, pasta
aff quem-sou-eu      # como o DevOps te identifica
```

### Quando algo falha

Primeiro rode `aff config-check`, e cole a saida inteira em qualquer pedido de
ajuda. Ele confere, em ordem, o repo contra o GitHub, o `.env`, o DevOps, a CLI
do Databricks, o host, o perfil e de onde veio o nome dele, o login e a pasta
pessoal. Cada falha diz o que fazer, e o comando sai com codigo 1 se houver
alguma. Rodar o script de novo corrige a maior parte sozinho.

| Sintoma | O que fazer |
|---|---|
| `O projeto exige Python 3.12.x` | instale o Python 3.12 com o comando da mensagem e rode o script de novo |
| `config/usuarios.local.yaml nao existe` | rode `scripts/preparar_ambiente.sh`, que cria o arquivo a partir do modelo |
| `preencha usuarios.X em config/usuarios.local.yaml` | troque o `PREENCHER_...` daquele campo pelo seu dado |
| `aff: command not found` | `source .venv/bin/activate`; se nao existir `.venv`, rodar o script |
| `Sem sessao valida no Azure` | sessao expirou: rode `scripts/preparar_ambiente.sh`, que refaz o `az login` |
| `O az nao conseguiu gravar na pasta dele` | nao e falta de login. Num agente com sandbox, libere a escrita em `~/.azure` ou rode fora do sandbox |
| `autenticado como X, mas ... espera Y` | se a conta X e sua, rode o script num terminal e confirme; se nao e, troque o login |
| `casa com mais de uma pessoa` | repita o `--de` com o e-mail de uma das pessoas listadas |
| `O perfil X nao existe` | a mensagem lista os que servem: `scripts/preparar_ambiente.sh --perfil <nome>` |
| `O perfil X usa auth_type=azure-cli` | perfil que nao e SSO. Rode o script, que usa outro perfil seu ou cria um |
| `A CLI do Databricks nao devolveu token` | perfil SSO com sessao expirada: o comando de login sai na mensagem |
| `CLI legada do Databricks` | pacote `databricks-cli` do pip, 0.x. O script remove do `.venv`; fora dele, `pip uninstall databricks-cli`. Depois `hash -r` |
| `bash: .../databricks: No such file or directory` | o shell lembrava de uma CLI removida: `hash -r` ou terminal novo |
| `401 Credential was not sent` | `DATABRICKS_HOST` com `http://`, `?o=` ou caminho: deixar so `https://<workspace>.azuredatabricks.net` |
| `pasta ... nao existe` | rodar o script, que cria a pasta pessoal; se o caminho for fixo, sem seu login, `git pull` |
| `repo N commit(s) atras` | `git pull` |
| `Defina a sua squad em AFF_SQUAD` | ha mais de uma squad cadastrada: `scripts/preparar_ambiente.sh --squad <nome>` |
| `databricks.perfil nao esta definido` | defina o nome em `squads/<squad>/settings.yaml` e rode `scripts/preparar_ambiente.sh` |
| `autenticacao: PAT (AZDO_PAT)` sem querer | apagar o valor de `AZDO_PAT` no `.env` |
| navegador nao abre no WSL | `scripts/preparar_ambiente.sh --device-code`; no Databricks, copiar a URL |

O token de GitHub continua opcional: sem ele o snapshot sai sem evidencia de
commit, e registra a ausencia em vez de falhar. O mesmo vale para o Databricks
sem perfil.

---

## Roda em qualquer agente de IA

Toda instrucao de agente mora em `agent_instructions/`, e nada de instrucao
fica solto na raiz. O contrato esta em `agent_instructions/contrato.md`, fonte
unica.

Cada ferramenta procura instrucao num caminho fixo, que ela nao deixa
configurar. Esses caminhos existem, mas sao gerados e nao se editam:

| Ferramenta | Caminho que ela procura | O que tem la |
|---|---|---|
| Codex | `AGENTS.md` | ponteiro |
| Claude Code | `.claude/CLAUDE.md`, `.claude/commands/` | ponteiro e wrappers |
| Copilot | `.github/copilot-instructions.md`, `.github/prompts/` | copia e wrappers |

O Copilot recebe copia, e nao ponteiro, porque injeta o conteudo do arquivo
direto no contexto e nao se pode contar com ele para abrir o alvo de um
ponteiro. A copia e gerada e verificada em CI, entao nao diverge. Como
regenerar e o passo 3 de "Como comecar", acima.

Os papeis de `agent_instructions/papeis/` viram slash command nas duas
ferramentas que suportam: `/curador`, `/escritor-sprint-review`,
`/revisor-negocio`, `/revisor-tecnico`.
Os wrappers nao contem instrucao propria, so apontam para o arquivo do papel,
para nao divergir. O que muda de uma ferramenta para outra, e so isso, esta em
`agent_instructions/ferramentas/`.

O comando antigo, `docs`, continua funcionando na transicao, com a mesma
aprovacao. Use `aff`.

Alem de `aff collect`, `aff sprint` e `aff notebooks` (inventario de quais
notebooks nao tem cabecalho documentado) tambem ajudam a olhar o board antes
de escrever.

---

## A sprint review

O padrao nao e invencao deste repo. Ele vem do paper que a Revenue ja
apresenta, guardado em `squads/revenue/knowledge/sprint-reviews/`: cinco
secoes, atividades organizadas por frente de trabalho e nao por card, prosa
corrida em voz impessoal. `templates/sprint-review.md` reproduz a estrutura e
`contracts/estilo-sprint-review.md` descreve a voz.

`aff sprint-review` monta o esqueleto da sua parte: pega os seus cards do
snapshot, agrupa por frente e abre um bloco por atividade, com os commits e o
ultimo comentario de cada card em comentario HTML, como materia-prima.

Ele nao escreve nenhuma frase de narrativa, e isso e deliberado. O card diz o
que foi feito; por que foi feito e o que ficou decidido nao estao em campo
nenhum do DevOps, e sao as duas coisas que fazem a review valer a leitura.
Onde falta material, o rascunho deixa a lacuna a vista. Ver ADR-0009.

---

## Estrutura

| Pasta/arquivo | Papel |
|---|---|
| `src/docsquad/connectors/` | leitura dos tres sistemas. Escrita so via Executor |
| `src/docsquad/gate/` | propostas e executor. O nucleo de seguranca |
| `scripts/` | preparacao do ambiente, sincronizacao das instrucoes e hooks |
| `tests/` | testes automatizados e configuracao ficticia em `tests/fixtures/` |
| `config/settings.yaml` | o que e comum a todas as squads: politica do portao e formato |
| `config/usuarios.local.yaml` | a sua identidade, fora do git. Modelo em `config/usuarios.example.yaml` |
| `squads/<squad>/` | o que e de cada squad: processo, glossario, regras, rubrica, decisoes de negocio, review-log e knowledge. Ver `squads/README.md` |
| `squads/_modelo/` | ponto de partida de uma squad nova |
| `decisions/` | ADRs da ferramenta. A fonte da verdade do "por que" |
| `contracts/` | contratos de estilo. Nao vao para o indice de busca |
| `templates/` | os sete padroes de documento comuns |
| `agent_instructions/` | contrato, papeis, rubricas e notas por ferramenta |
| `outputs/` | rascunhos gerados para revisao e edicao humana |
| `proposals/` | propostas por estado (`pending`, `approved`, `rejected`, `applied`), locais e fora do git. O registro do que foi publicado e o work item no DevOps |

---

## Os sete padroes de documento

1. **Paper tecnico** (`templates/paper-tecnico.md`) - engenharia ou ciencia de dados
2. **Paper de negocio** (`templates/paper-negocio.md`) - teto de 10 paginas
3. **Card** (`templates/card.md`) - Descricao, DoR, DoD e lista de tarefas
4. **Comentario de card** (`templates/card-comment.md`) - formato 📌
5. **Documentacao de notebook** (`templates/notebook-doc.md`) - dentro do proprio notebook
6. **Sprint review** (`templates/sprint-review.md`)
7. **Apresentacao** (`templates/apresentacao.md`) - deck no template da Ambev
   Tech 2026, montado por script

Uma squad pode ter padroes so dela em `squads/<squad>/templates/`. A Revenue tem
um, o paper de resultado de experimento, extraido do paper do experimento de
desconto de outubro de 2026. A regua de leitura que ele usa esta no ADR-0016.

Os padroes 3 e 4 foram extraidos dos 43 cards e 170 comentarios da Revenue na
S3-Q3-26, e nao desenhados: cada item do DoD e um item que a squad ja usava. Ver
ADR-0010, que registra tambem as duas excecoes, o DoR e o portao de
`Waiting-QA`.

O padrao 5 foi extraido do notebook 30, do repositorio de modelagem, e a voz
esta em `contracts/estilo-notebook.md`. A documentacao apresenta o contexto e
os conceitos, descreve metodologia e variaveis, contextualiza cada secao,
interpreta as saidas e fecha com uma sintese. Ver ADR-0014.

O padrao 7 foi extraido do deck do mesmo experimento de desconto, apresentado a
area de negocio em 30/11/2026. Paleta, fontes, grade, componentes e o fluxo de
montagem estao em `contracts/estilo-apresentacao.md`. Ver ADR-0019.

---

## Os dois revisores

Separados por objetivo e por custo do erro, nao por profundidade.

**Revisor de negocios** otimiza compreensao. Falha quando o leitor trava.
Prefere cortar precisao a manter o leitor perdido.

**Revisor tecnico** otimiza lastro. Falha quando algo e afirmado sem base ou
contradiz decisao vigente. Prefere manter precisao a facilitar leitura.

As duas rubricas se opoem de proposito em pontos concretos: um quer cortar a
formula, o outro exige. O sistema nao resolve esse conflito sozinho, e nem
deveria. O mesmo conteudo existe nas duas versoes com profundidade diferente,
e o autor arbitra o resto.

---

## Cards versus decisoes

Sao artefatos distintos e nao devem se misturar. O card registra que algo foi
feito. O ADR registra por que uma alternativa foi escolhida sobre outra, e
sobrevive ao card. Cards vem automaticamente do DevOps para
`squads/<squad>/knowledge/cards/`.
ADRs sao escritos por voce. E o unico lugar do repo com escrita manual
deliberada, e e assim de proposito.

---

## Testes

```bash
PYTHONPATH=src pytest tests/ -q
python scripts/sync_agent_files.py --check
```

Os testes do portao sao a garantia central do repo. Se `tests/test_gate.py`
quebrar, pare tudo e conserte antes de qualquer outra coisa.

Eles rodam contra um processo ficticio em `tests/fixtures/settings.yaml`, nao
contra a configuracao real. E de proposito: mudanca no processo real da squad
nunca pode mascarar uma regressao de seguranca. Ver ADR-0006.
