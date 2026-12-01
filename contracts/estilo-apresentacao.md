# Contrato de estilo: apresentacao

Carregado sempre no prompt de quem monta ou revisa uma apresentacao da squad.
Nao vai para o indice de busca, porque estilo e configuracao, nao
conhecimento.

O padrao foi extraido do deck "Experimento desconto out2026", apresentado a
area de negocio em 30/11/2026: 3 slides de conteudo, montados por script
sobre o template de apresentacao da Ambev Tech 2026, com 6 figuras geradas por notebook publicado executado. O deck, o
notebook das figuras e o script de montagem ficam no repositorio de
modelagem e nao sao copiados para ca. Quando este contrato e o exemplar
divergirem, o exemplar manda. Estrutura em `templates/apresentacao.md`.
Decisao em ADR-0019.

## Base: o template da Ambev Tech 2026
Toda apresentacao parte de `Template Apresentacao Ambev Tech 2026.pptx`,
slide 16:9 de 13,33 x 7,5 polegadas, no layout **Layout fundo claro**. Os 53
slides de exemplo do template saem do arquivo; ficam so os layouts e o
mestre.

O template nao vai para o git: e material da empresa, distribuido pela area,
e cada pessoa usa a copia que recebeu.

**Armadilha: o tema do template declara a paleta e a fonte padrao do
Office**, Aptos e azul `#156082`. A identidade da Ambev Tech mora nos slides
de exemplo, nao no tema. Texto ou forma que herda do tema sai em Aptos azul,
sem erro nenhum. Por isso toda cor e toda fonte se declaram explicitamente em
cada trecho de texto e em cada forma, e nunca se usa placeholder do layout.

## Paleta
As cores sao as que o template de fato usa, contadas nos slides de exemplo:
depois do branco, grafite, amarelo e roxo sao as tres mais usadas, e a
Avantt e a fonte de quase todo o texto.

| nome | hex | papel | como texto sobre branco |
|---|---|---|---|
| grafite | `#2D2A26` | texto principal; serie de destaque; caixa de alerta | sim, 14,3:1 |
| amarelo | `#FFC629` | caixa de solucao; serie secundaria | **nunca**, 1,6:1 |
| roxo | `#9658FF` | acento: seta e primeira parte do titulo, rotulo de bloco, serie do nosso modelo | so em 11 pt negrito ou maior, 4,1:1 |
| cinza claro | `#EAEAEA` | caixa de problema ou de dado neutro; grade dos graficos | nao |
| cinza | `#A3A3A3` | serie de referencia (o de costume, o grupo de controle); eixos | nao, 2,5:1 |
| cinza texto | `#77787B` | rotulo de chave, legenda, nota de fonte, ticks | sim, 4,4:1 |
| amarelo texto | `#8C6F1C` | texto que representa a serie amarela | sim, 4,8:1 |
| branco | `#FFFFFF` | fundo; texto dentro da caixa grafite | sobre grafite, 14,3:1 |

Amarelo e cinza sao cores de area, nao de texto. Quando o texto representa a
serie amarela, ele sai em amarelo texto; quando representa a serie cinza, em
cinza texto. Texto sobre caixa amarela e sempre grafite (9,1:1).

### A cor segue o trabalho que ela faz
Um papel, uma cor, em todos os slides e em todas as figuras do deck. No
exemplar:

| quem | cor |
|---|---|
| a referencia: grupo de controle, o desconto de costume | cinza |
| o que foi testado: grupo de tratamento | grafite |
| o nosso modelo, recompensa por faturamento | roxo |
| o nosso modelo, recompensa por volume | amarelo |

A mesma regra de `contracts/estilo-notebook.md` vale aqui: categoria e cor
categorica em ordem fixa, nunca tons de um matiz so; magnitude continua e
rampa de um matiz; polaridade e par de matizes com cinza no meio. Se o deck
precisar de uma quinta categoria, ela entra com nome e papel nesta tabela
antes de entrar no slide.

Fora da paleta, nada. O verde e o azul que aparecem no template sao de
slides de exemplo especificos, e nao entram em grafico nosso.

## Fontes
Familia **Avantt**, nos tres pesos do template. Fonte alternativa nao entra:
se a Avantt faltar, a montagem para.

| uso | fonte | tamanho |
|---|---|---|
| titulo do slide, caixa alta | Avantt negrito | 30 pt |
| seta `>` antes do titulo | Avantt negrito, roxo vazado | 44 pt |
| subtitulo, a frase que conclui o slide | Avantt Light | 16 pt |
| rotulo de bloco, caixa alta | Avantt negrito, roxo | 11 pt |
| titulo de caixa | Avantt negrito | 12,5 pt |
| corpo e marcadores | Avantt | 10,5 a 12 pt |
| tag de caixa (MELHORIA 1) e chave de fato (QUANDO) | Avantt negrito | 9 a 9,5 pt |
| numero de destaque | Avantt negrito | 15 a 22 pt |
| nota de fonte | Avantt, cinza texto | 8,5 pt |

Nenhum texto abaixo de 8,5 pt, nem na figura.

A Avantt nao vem no Databricks. Os arquivos `Avantt-*.ttf` do Windows
(`C:\Windows\Fonts`) vao para um volume, e o notebook de figuras registra a
fonte no matplotlib e falha com assert se ela nao carregar. Sem isso o
matplotlib cai na DejaVu calado.

## Grade do slide
Medidas em polegadas, a partir do canto superior esquerdo.

| elemento | x | y | largura |
|---|---|---|---|
| seta `>` | 0,22 | 0,12 | 0,5 |
| titulo | 0,72 | 0,27 | 10,6 |
| subtitulo | 0,72 | 0,84 | 11,9 |
| rotulo do primeiro bloco | 0,5 | 1,36 | |
| inicio do conteudo | 0,5 | 1,68 | 12,33 uteis |
| nota de fonte | 0,5 | 6,55 a 6,72 | da coluna |

Margem lateral de 0,5. Entre colunas, 0,15 a 0,2. Duas composicoes cobrem
os slides do exemplar:

- **contexto e grafico**: coluna estreita a esquerda (3,7), com os fatos, a
  caixa de alerta e a nota de fonte; coluna larga a direita (8,35), com os
  graficos e um rotulo em cima de cada um;
- **linhas de comparacao**: tres colunas com rotulo no topo (problema, o que
  implementamos, resultado), e uma linha por item, cada linha com a mesma
  altura.

## Componentes

### Titulo
Caixa alta, em duas cores: a primeira parte em roxo, o resto em grafite ("O
EXPERIMENTO" roxo, "DE OUTUBRO" grafite). Antes dele, a seta `>` do template:
contorno roxo de 1 pt, sem preenchimento. O titulo nomeia o assunto em duas
a cinco palavras.

### Subtitulo
A frase que o slide prova, em Avantt Light, com sujeito, verbo e numero
quando couber: "O tratamento converteu mais, mas gastou quase o dobro para
quase o mesmo faturamento". Quem le so o titulo e o subtitulo de cada slide
sai com a historia.

### Rotulo de bloco
Caixa alta, roxo, 11 pt negrito, em cima de cada bloco ou grafico. Diz o que
o bloco mostra e o recorte: "O QUE ACONTECEU NA CERVEJA: O TRATAMENTO EM
PROPORCAO AO CONTROLE".

### Caixas
Retangulo de canto arredondado (ajuste 0,06), sem contorno e sem sombra,
margem interna de 0,14 a 0,16. O preenchimento diz o papel:

| preenchimento | papel | texto |
|---|---|---|
| cinza claro | problema, dado neutro, opcao | grafite |
| amarelo | solucao, o que implementamos | grafite |
| grafite | o alerta do slide, uma por slide no maximo | branco, rotulo em amarelo |

### Fatos
Lista de pares chave e valor: a chave em caixa alta, 9 pt, cinza texto,
negrito; o valor embaixo, 12 pt. Serve para desenho de experimento, escopo,
periodo. Cinco fatos no maximo.

### Numero de destaque
O numero grande (22 pt negrito, na cor da serie) com a unidade em uma linha
curta embaixo (9,5 pt). Quando o numero tem uma metrica de eficiencia ao
lado, ela vai alinhada a direita na mesma caixa, com o nome em cinza texto
("ROI", 9,5 pt) e o valor em 15 pt.

### Nota de fonte
Todo slide com numero tem uma, em 8,5 pt cinza texto, no pe da coluna: o
recorte, a regua e a data de leitura. "Cerveja. Conversao, verba e desconto
ate 24/11/2026; uplifts e ROI do dashboard da leitura final de 06/11/2026."

## Figuras
Geradas por notebook, nunca por print de tela, e gravadas em PNG a 300 dpi.

**A figura sai do notebook no tamanho exato, em polegadas, do espaco que
ocupa no slide.** Assim o texto de 10 pt da figura aparece com 10 pt no
slide, e a figura nunca e esticada nem encolhida na montagem. O notebook
guarda os tamanhos num dicionario por nome de figura, e o script de montagem
so confere o aspecto.

Padrao do matplotlib:

```python
FUNDO, GRAFITE, AMARELO, CINZA_CLARO, ROXO = "#FFFFFF", "#2D2A26", "#FFC629", "#EAEAEA", "#9658FF"
CINZA, CINZA_TEXTO, AMARELO_TEXTO = "#A3A3A3", "#77787B", "#8C6F1C"
matplotlib.rcParams.update({
    "font.family": "Avantt", "font.size": 10,
    "figure.facecolor": FUNDO, "axes.facecolor": FUNDO, "savefig.facecolor": FUNDO,
    "text.color": GRAFITE, "axes.labelcolor": CINZA_TEXTO, "axes.edgecolor": CINZA,
    "xtick.color": CINZA_TEXTO, "ytick.color": CINZA_TEXTO, "axes.titlecolor": GRAFITE,
    "axes.titleweight": "semibold", "axes.titlesize": 11, "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": CINZA_CLARO, "grid.linewidth": .8,
    "legend.frameon": False,
})
```

- a figura nao tem titulo proprio: o rotulo de bloco no slide faz esse papel;
- rotulo direto na serie ou na barra, em vez de legenda. Legenda so quando
  nao ha onde rotular, sem moldura;
- o numero que a fala vai citar aparece escrito na figura, em 14 pt negrito;
- texto dentro de barra grafite sai em branco; dentro de barra amarela ou
  cinza, em grafite;
- eixo que nao carrega leitura sai, e a grade some quando ha rotulo em toda
  barra;
- marcacao de evento (fim de verba, inicio de vigencia) em roxo, 8,5 pt,
  com o texto ao lado da linha;
- toda figura tem texto alternativo no slide, com os numeros que ela mostra.
  Quem recebe o deck por e-mail e usa leitor de tela fica com o mesmo
  conteudo.

## Texto
- uma ideia por slide, dita no subtitulo;
- marcador com uma frase so, com numero quando ha numero. Tres marcadores por
  caixa, no maximo;
- a historia anda em tres tempos: o que aconteceu, o que mudamos, o que o
  negocio decide. O ultimo slide termina numa escolha ou num proximo passo
  com dono, nunca num resumo;
- cerveja primeiro. Quando o slide mostra um recorte so, o rotulo diz qual;
- ROI sempre com o nome de qual dos tres, conforme ADR-0016;
- dois numeros que parecem a mesma coisa e nao sao (o faturamento a mais pela
  regua de cenario e o uplift medido, por exemplo) se explicam na nota de
  fonte do slide em que aparecem, e de novo nas notas do apresentador;
- termos de `config/glossario.yaml`: grupo de tratamento e grupo de
  controle, nunca braco;
- numero em formato brasileiro, data em dd/mm/aaaa;
- sem travessao em prosa. Virgula, dois pontos ou parenteses.

## Notas do apresentador
Todo slide tem notas, escritas como roteiro de fala, com os numeros que o
slide mostra e os que ele nao coube mostrar. Fecham com o gancho para o
slide seguinte ("o gasto a mais nao trouxe retorno proporcional. E isso que
as melhorias atacam"). Quem apresenta no lugar do autor tem que conseguir
apresentar so com elas.

## Numeros e montagem
Nenhum numero e digitado no slide. O notebook de figuras grava, junto dos
PNGs, um `numeros.json` com todo numero que o deck cita; o script de
montagem le esse arquivo e escreve titulos, caixas, notas e textos
alternativos a partir dele. Mudou a leitura, roda o notebook de novo e remonta:
figura e texto mudam juntos.

O fluxo:

1. notebook de figuras publicado executado, com a data de leitura fixa no
   widget. Grava os PNGs e o `numeros.json` num volume;
2. baixar a pasta do volume;
3. script de montagem com `python-pptx`: abre o template, apaga os slides de
   exemplo, monta cada slide no Layout fundo claro e grava o `.pptx`;
4. conferir antes de entregar: abrir no PowerPoint, ou, sem ele, renderizar
   uma previa que mede estouro de texto em cada caixa. Texto que estoura a
   caixa no PowerPoint nao avisa; ele so passa por cima do bloco de baixo.

Toda forma recebe nome ("Problema melhoria 1", "Grafico de verba"). E o que
aparece no painel de selecao do PowerPoint e o que permite ajustar a mao sem
cacar caixa.

## Fonte do conteudo
O notebook de figuras, com as saidas do run que o deck cita, e o paper de
resultado quando ha um (`templates/paper-resultado-experimento.md`). O deck
nao traz numero que nao esteja num dos dois.
