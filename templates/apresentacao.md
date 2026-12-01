---
tipo: apresentacao
projeto:
audiencia: negocio          # negocio | tecnica
status: rascunho            # rascunho | em-revisao | apresentada
autor:
data:                       # data da apresentacao
data_de_leitura:            # data fixa dos numeros do deck
notebook_de_figuras:        # caminho no workspace do notebook publicado executado
paper:                      # paper de resultado de origem, quando houver
adrs_relacionadas: [ADR-0016, ADR-0019]
---

<!--
Padrao de apresentacao. O deck parte do template da Ambev Tech 2026, no
Layout fundo claro, e e montado por script a partir das figuras e do
numeros.json de um notebook publicado executado.

Exemplar: deck "Experimento desconto out2026", apresentado em 30/11/2026,
3 slides de conteudo. Voz, paleta, fontes e grade
em contracts/estilo-apresentacao.md. Decisao em ADR-0019.

Este arquivo e o roteiro: um bloco por slide, preenchido antes de abrir o
script de montagem. Ele nao vai para o deck; e o que a pessoa revisa antes
de qualquer figura.
-->

# {Titulo do deck}

## Para quem e o que decide
{Quem assiste, e a decisao ou a informacao que essa pessoa precisa levar ao
sair. Uma frase cada.}

## A historia em uma linha por slide
{Os subtitulos, em ordem. Lidos em sequencia, contam a historia inteira sem
os slides. Tres tempos: o que aconteceu, o que mudamos, o que o negocio
decide.}

1. {subtitulo do slide 1}
2. {subtitulo do slide 2}
3. {subtitulo do slide 3}

---

<!-- Um bloco destes por slide de conteudo. -->

## Slide {n}

**Titulo:** {PARTE ROXA} {parte grafite}, caixa alta, duas a cinco palavras.

**Subtitulo:** {a frase que o slide prova, com o numero quando couber}

**Composicao:** {contexto e grafico | linhas de comparacao | outra, descrita}

**Blocos**, na ordem da fala:

| ordem | bloco | rotulo | conteudo | fonte do numero |
|---|---|---|---|---|
| 1 | {fatos, grafico, caixa} | {ROTULO EM CAIXA ALTA} | {o que o bloco mostra} | {chave no numeros.json} |
| 2 | | | | |
| 3 | | | | |

**Cores dos papeis neste slide:** {so se o slide introduz papel novo; senao,
"as do deck"}

**Figuras:**

| nome do PNG | tamanho no slide (pol.) | o que mostra | texto alternativo |
|---|---|---|---|
| `{slide1_resultados}.png` | {8,35 x 2,3} | {} | {com os numeros} |

**Nota de fonte:** {recorte, regua e data de leitura}

**Notas do apresentador:**

{Roteiro de fala. Os numeros do slide e os que nao couberam nele. Fecha
com o gancho para o slide seguinte.}

---

## Paleta de papeis do deck

| quem | cor |
|---|---|
| {referencia, grupo de controle} | cinza `#A3A3A3` |
| {o que foi testado} | grafite `#2D2A26` |
| {o nosso modelo, variante 1} | roxo `#9658FF` |
| {o nosso modelo, variante 2} | amarelo `#FFC629` |

## Antes de entregar

- [ ] numeros do deck conferidos contra o `numeros.json` do run citado
- [ ] nenhuma caixa com texto estourado (PowerPoint ou previa)
- [ ] toda figura com texto alternativo, toda forma com nome
- [ ] todo slide com numero tem nota de fonte com data de leitura
- [ ] notas do apresentador em todos os slides
- [ ] ROI nomeado, grupo de tratamento e grupo de controle, sem travessao
