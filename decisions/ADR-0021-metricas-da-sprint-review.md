# ADR-0021: Metricas da sprint review calculadas do board, com escopo do primeiro dia

- Status: proposta
- Data: 2026-12-02
- Projeto: docsquad

## Contexto
A secao 3 da sprint review tem sete KPIs: story points planejados e
entregues, taxa de entrega, bugs encontrados e resolvidos, lead time e cycle
time medios. Ate aqui ela ficava em branco, porque nenhum numero estava no
snapshot. Conferindo as squads RTM DI e Frontline On em 02/12/2026: nenhuma
preenche Story Points, as duas usam Effort; 17 e 14 cards, respectivamente,
entraram na sprint depois do primeiro dia; e o board de hoje ja nao mostra os
cards que sairam da sprint.

## Decisao
`docs kpis` calcula as metricas e grava no snapshot. As definicoes foram
escolhidas pela pessoa em 02/12/2026:

- unidade: o campo Effort. Card sem Effort fica fora da soma, contado na
  observacao;
- planejado: os cards na iteracao no fim do primeiro dia, lidos por WIQL com
  ASOF, com o Effort daquele dia. Inclui o que depois saiu da sprint. O que
  entrou depois aparece como nao planejado;
- entregue: card em estado concluido no fim do primeiro dia util depois do
  ultimo dia da sprint (o corte), pelo historico de estados. Concluido depois
  do corte nao conta, e reaberto antes do corte tambem nao. Dia util e de
  segunda a sexta; feriado nao e descontado. O mesmo corte vale para bug
  resolvido, cancelamento, lead time e cycle time;
- taxa de entrega: Effort entregue do planejado sobre o Effort planejado;
- bugs encontrados: Bugs da sprint criados no periodo; resolvidos: Bugs da
  sprint concluidos no periodo;
- lead time: da criacao a conclusao; cycle time: da entrada em
  desenvolvimento a conclusao; media dos cards concluidos no periodo;
- Task fica fora de tudo, porque o esforco esta no card pai. Card cancelado
  ate o fim da sprint sai do escopo.

## Alternativas consideradas
- Escopo final como planejado: mais simples, mas infla a taxa com o que
  entrou no meio e esconde o transbordo.
- Contar como entregue o que estava em validacao, ou o estado de hoje: o
  primeiro mistura trabalho da squad com aceite de terceiro; o segundo conta
  como da sprint o que concluiu depois dela.

## Por que o corte e o dia util seguinte
A primeira versao desta decisao cortava no ultimo dia da sprint. Nas duas
squads, muitos cards vao para Done ou Canceled no primeiro dia da sprint
seguinte, que e quando o board e arrumado: na S04 da Frontline On foram 13
para Done e 3 para Canceled em 25/11, e na RTM 12 para Done em 01/12. Com o
corte no ultimo dia, a taxa da Frontline On era 24% e a da RTM 38%; o numero
media quando o card foi fechado, e nao quando o trabalho terminou. A pessoa
decidiu, em 02/12/2026, estender o corte ate o fim do primeiro dia util
seguinte.

## Consequencias
Trabalho feito no dia do corte conta como da sprint, mesmo que tenha sido
feito ja na sprint seguinte; o paper continua dizendo, atividade a atividade,
quando o card concluiu depois do encerramento. Feriado no dia seguinte ao fim
nao e pulado: se acontecer, o corte cai no feriado. Mudar a regra de novo e
decisao humana.
