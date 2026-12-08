# Regras da squad Revenue

O que a Revenue soma aos padroes comuns de `templates/`, `contracts/` e
`agent_instructions/`. Onde este arquivo for mais especifico que o padrao
comum, vale este. Vocabulario em `glossario.yaml`, metricas de revisao em
`rubrica.yaml`, decisoes em `decisions/`.

## Frentes de trabalho
Os nomes que o leitor reconhece na sprint review: Modelo de Volume, Promo
Removal, Otimizador de Cobertura.

## Sistemas que ja foram confundidos
- "Otimizador de Volume" e "Otimizador de Cobertura" sao sistemas diferentes.
  Ver `review-log/2026-09-09-sprint-review-S4-Q3-26-REVENUE-DI-alice.md`.
- O modelo de quantidade, que ja existia, e o modelo de desconto sao produtos
  diferentes, mesmo quando os dois passam pelo mesmo framework.

## Grao canonico
`cod_unb x cod_pdv x cod_abrev_prod x id_menu`. Ver ADR-0001.

## Recortes
Total e quebra por categoria lado a lado, na ordem fixa BEER, NAB, MATCH.
Cerveja vem primeiro em todo documento, slide e notebook: e a linha que decide,
e a leitura comeca por ela quando ela diverge do total.

## Experimento de desconto
- paper de resultado em `templates/paper-resultado-experimento.md`, desta pasta;
- ROI sempre com o nome de qual dos tres, conforme ADR-0016;
- "grupo de tratamento" e "grupo de controle", nunca "braco".

## Esforco de card
1 ponto = 1 turno = meio dia, 2 pontos por dia util.
