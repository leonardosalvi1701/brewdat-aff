---
id: ADR-0019
titulo: Padrao de apresentacao sobre o template da Ambev Tech 2026, montado por script
status: proposta
data: 2026-12-01
projeto: docsquad
autor: Leonardo Salvi
substitui:
substituida_por:
impacta: [apresentacao, paper-resultado-experimento, notebooks-de-figuras]
---

# ADR-0019: Padrao de apresentacao sobre o template da Ambev Tech 2026, montado por script

## Contexto
Em 30/11/2026 a squad apresentou a area de negocio o resultado do
experimento de desconto de outubro e as melhorias da sprint, num deck de 3
slides de conteudo sobre o template de apresentacao da Ambev Tech 2026. E o
primeiro deck da squad montado inteiro por codigo, e o exemplar deste padrao: um
notebook publicado executado gera as figuras no tamanho do slide e um
`numeros.json`, e um script com `python-pptx` monta os slides a partir dos
dois.

Ate entao nao havia padrao de apresentacao no repo. Os sete padroes de
documento cobriam papers, cards, notebook e sprint review, e cada deck saia
com cores, fontes e estrutura proprias.

Na montagem apareceu uma armadilha: o tema do template declara a fonte e a
paleta padrao do Office (Aptos e azul `#156082`). A identidade da Ambev Tech
so existe nos slides de exemplo, onde grafite `#2D2A26`, amarelo `#FFC629` e
roxo `#9658FF` sao as cores mais usadas depois do branco, e a Avantt e a
fonte de quase todo o texto. Texto que herda do tema sai fora da identidade,
sem aviso.

## Alternativas consideradas
| Alternativa | A favor | Contra | Descartada porque |
|---|---|---|---|
| Deck montado a mao no PowerPoint, so com guia de estilo | ninguem precisa de codigo; ajuste fino direto | numero digitado diverge do notebook na primeira releitura; figura colada perde tamanho e fonte | a aderencia recebe notas atrasadas e os numeros mudam entre execucoes |
| Slides do Loop ou do Databricks | sem arquivo para circular | sem o template da empresa; nao serve para apresentacao fora da squad | a audiencia e a area de negocio, que espera o template |
| Template proprio da squad | controle total das cores | segunda identidade visual concorrendo com a da empresa | o template da Ambev Tech ja existe e e o que a area reconhece |
| Template da Ambev Tech, montado por script a partir do notebook | numero e figura vem do mesmo run; remontar e um comando | exige notebook de figuras e script por deck | adotada |

## Decisao
Adotamos o template da Ambev Tech 2026 no Layout fundo claro, com cor e fonte
declaradas explicitamente em cada elemento, figuras geradas por notebook no
tamanho do espaco no slide e numeros lidos de um `numeros.json` do mesmo
run. O padrao esta em
`templates/apresentacao.md` e `contracts/estilo-apresentacao.md`.

## Razao
A aderencia recebe notas atrasadas, e os numeros de um experimento mudam
entre execucoes do notebook. Com o deck montado do `numeros.json`, uma nova
leitura muda texto, notas do apresentador, textos alternativos e figuras
juntos, com um comando. No deck de 30/11/2026 o mesmo conteudo foi remontado
sobre o template da empresa sem redigitar nenhum numero.

A figura no tamanho do espaco no slide mantem o texto do grafico no mesmo
corpo do texto do slide, o que nenhum redimensionamento a mao reproduz.

## Consequencias
- `templates/` passa a ter oito padroes de documento;
- deck com numero tem notebook de figuras e script de montagem no repositorio
  de modelagem, referenciados no cabecalho do roteiro, nunca copiados para ca;
- o template e a fonte Avantt nao entram no git; a fonte vai para um volume
  do Databricks para o notebook de figuras;
- cor nova so entra no deck com papel declarado na paleta de papeis.

## Como falsificar
Rever se um deck montado por script exigir mais retrabalho a mao depois da
montagem do que levaria para montar a mao, ou se a area de negocio pedir um
formato que o template nao atende. Rever tambem se o template da empresa
mudar de versao: a paleta e a fonte deste padrao sao as do template de 2026.
