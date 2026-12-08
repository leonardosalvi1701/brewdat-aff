---
id: ADR-0023
titulo: "Conta e perfil de cada pessoa saem do que ja esta autenticado"
status: proposta
data: 2026-12-08
projeto: docsquad
autor: Leonardo Salvi
substitui:
substituida_por:
impacta: [setup, usuarios, auth, config-check, sprint]
---

# ADR-0023: Conta e perfil de cada pessoa saem do que ja esta autenticado

## Contexto
O setup exigia identificadores digitados e um perfil do Databricks com o nome
definido pela squad. Tres problemas travaram pessoas das squads:

- quem ja tinha perfil no workspace, com outro nome, ganhava um segundo;
- qualquer falha do `az`, inclusive sandbox sem escrita em `~/.azure`, aparecia
  como conta "desconhecida", e a orientacao era refazer um login que estava
  valido;
- o email digitado nao era o da conta do DevOps. Em 08/12/2026, 15 dos 31
  responsaveis por card nas seis ultimas sprints cadastradas de cada uma das
  quatro squads tinham matricula no email (soma por squad, lida do board). A leitura da
  identidade tambem falhava, por versao da API, e caia no email de contato.

## Alternativas consideradas
| Alternativa | A favor | Contra | Descartada porque |
|---|---|---|---|
| Manter o perfil no settings da squad | um nome so para documentar | o nome e da maquina de cada pessoa | obriga a duplicar perfil ou a editar arquivo versionado |
| Escolher o perfil sozinho, sem perguntar | nenhum passo a mais | pode usar a conta errada | a conta define onde se escreve e quem assina |
| Remover a conferencia de conta | ninguem trava | publica com o login de outra pessoa | a conferencia protege a escrita |
| Descobrir, confirmar e gravar | reaproveita o que existe | uma pergunta na primeira vez | adotada |

## Decisao
O setup le as contas e os perfis que ja existem, a pessoa confirma no terminal, e
a escolha fica em `config/usuarios.local.yaml`. `databricks.perfil`, no settings
da squad, passa a ser o nome padrao para quem nao tem perfil.

O `--meus` procura pelo id da conta autenticada. O `--de` aceita nome, parte do
nome ou email.

## Razao
O que esta autenticado e fato, e o que a pessoa digita e uma copia dele. Pedir
confirmacao custa uma resposta e mantem a garantia de que ninguem escreve com a
conta errada.

## Consequencias
- sem terminal, como num agente, conta diferente da configurada nunca e aceita;
- na conferencia que protege a escrita vale o email ou o nome completo, e nunca
  parte do nome;
- busca que acha mais de uma pessoa lista todas e para;
- perfil `azure-cli` ou de token continua sem servir para o `aff`, e nao e
  alterado;
- `DATABRICKS_HOST` e `DATABRICKS_TOKEN` continuam passando na frente, agora com
  aviso no `aff config-check`.

## Como falsificar
Rever se o time tiver workspaces diferentes por squad e a mesma pessoa trabalhar em mais
de uma: `usuarios.databricks_perfil` guarda um perfil so.
