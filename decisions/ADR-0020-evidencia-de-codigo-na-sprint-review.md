# ADR-0020: PRs e notebooks citados no card entram como evidencia da sprint review

- Status: proposta
- Data: 2026-12-02
- Projeto: docsquad

## Contexto
Na review da S04-26Q4 da Squad Frontline On, 34 dos 41 cards ficaram so com o
tempo de desenvolvimento, porque o comentario nao contava o andamento. Em boa
parte deles o comentario era so o link de um PR. O PR diz o que o comentario
nao diz: titulo, descricao no padrao As is / To be, arquivos, diff, se houve
merge e quando. Na mesma sprint, a leitura dos 20 PRs citados mostrou um PR
substituido sem merge, merges um dia antes da conclusao do card e um merge
anterior ao inicio da sprint, nada disso visivel no board.

## Decisao
A coleta segue os links de PR do GitHub e de notebook do Databricks que o
proprio card cita, e grava o conteudo no snapshot (`_prs`, `_notebooks`). So
leitura. PR citado em comentario conta como material da atividade; citado so
na descricao ou nos criterios de aceite e referencia do refinamento.

O gerador nao interpreta o diff. Quem descreve a mudanca e o papel escritor,
com a regra de `agent_instructions/papeis/escritor-sprint-review.md`: o diff
diz o que mudou, e o porque so vem de texto escrito por pessoa.

Notebook so e lido com perfil do Databricks escolhido pela pessoa
(`--perfil-databricks`), conforme o contrato. Link por object id sem caminho
resolvido fica registrado como nao lido, e nao adivinhado.

### PR candidato nos repos de referencia
Card sem PR citado pode ter PR mesmo assim. Na mesma sprint, o card de Small
Files da `br_visits_kpis` nao tinha comentario, e o PR que fez a migracao para
Liquid Clustering (brewtiful #39296) foi aberto no dia em que o card entrou em
desenvolvimento e mergeado no dia da conclusao. A coleta, com
`--repo-referencia`, procura PRs assim na janela do card, pela pasta do dataset
das tabelas citadas e pelo titulo, e grava em `_prs_candidatos`, com o motivo.
O candidato nunca e material: so entra no texto depois que o responsavel
confirma, porque o card nao o reivindica.

## Alternativas consideradas
- Continuar so com comentario: mantem a review honesta, mas joga fora a
  evidencia que o proprio card aponta.
- Buscar commits por janela de data nos repos do settings: ja existe, mas
  depende de a mensagem citar o card, o que a Frontline On nao faz, e traz
  trabalho que o card nao reivindica.

## Consequencias
O snapshot cresce, com teto por PR e por notebook. Texto de PR e notebook e
escrito por terceiros e entra no contexto do agente: o papel escritor trata
como dado. A leitura de PR usa `GITHUB_TOKEN` ou a sessao do `gh`.
