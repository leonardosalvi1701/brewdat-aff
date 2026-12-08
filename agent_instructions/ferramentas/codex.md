# Ferramenta: Codex

## Onde ele acha instrucao
`AGENTS.md`, na raiz. Aquele arquivo e um ponteiro gerado, curto de proposito.
O contrato inteiro esta em `agent_instructions/contrato.md`, e abri-lo e
obrigatorio antes de alterar qualquer coisa. Um ponteiro lido e ignorado
equivale a nao ter contrato.

## Papeis
Nao ha slash command. Para assumir um papel, ler
`agent_instructions/papeis/<papel>.md` inteiro, mais a rubrica correspondente
em `agent_instructions/rubricas/`.

## Autoria de commit
O Codex nao acrescenta trailer de autoria por padrao. A regra do contrato vale
do mesmo jeito: nenhuma linha de coautoria de IA na mensagem.

## Sandbox e az
O `az` grava log e cache em `~/.azure` a cada comando. Com essa pasta bloqueada
pelo sandbox ele quebra mesmo com o login valido, e o `aff` responde que o `az`
nao conseguiu gravar na pasta dele. Nao pedir novo `az login` nesse caso: pedir
a pessoa permissao para rodar o comando fora do sandbox.

## Aprovacao
`.codex/rules/docsquad.rules`, gerado, tem `prefix_rule` com
`decision = "prompt"` para `aff approve`, `apply`, `reject` e `decidir`, em
cada forma de chamar o `aff`. O Codex para e pergunta antes de cada um.

Duas condicoes, sem as quais a pergunta nao acontece:

- o projeto precisa estar marcado como confiavel. Regra de projeto so carrega
  assim: responder que sim quando o Codex perguntar na primeira vez;
- nao rodar com aprovacao desligada (`--yolo`, ou `approval_policy = "never"`).
  Nesses modos, comando com `prompt` e recusado, e nao executado: o
  `approve` falha. O agente para e avisa, e a pessoa religa a aprovacao;
  `aff decidir` e so contingencia, por decisao dela.
