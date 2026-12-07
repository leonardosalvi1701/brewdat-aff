---
id: ADR-0020
titulo: "AFF: ferramenta comum, com o que e de cada squad em squads/"
status: proposta
data: 2026-12-07
projeto: docsquad
autor: Leonardo Salvi
substitui:
substituida_por:
impacta: [settings, glossario, rubricas, papeis, templates, contracts, knowledge, review-log, decisions, setup]
---

# ADR-0020: AFF, ferramenta comum, com o que e de cada squad em squads/

## Contexto
O repositorio nasceu como `brewdat-revenue-docs`, documentacao assistida da
squad Revenue, e vai ser usado por outras squads. Nome, configuracao, glossario,
regras de escrita, rubricas e decisoes de negocio da Revenue estavam misturados
com a ferramenta: outra squad teria que editar os mesmos arquivos, e a mudanca
de uma valeria para a outra.

## Alternativas consideradas
| Alternativa | A favor | Contra | Descartada porque |
|---|---|---|---|
| Um fork por squad | isolamento total; nada a separar | correcao no portao de aprovacao precisa chegar a cada fork | a garantia de seguranca divergiria entre squads |
| Ferramenta num repo, conteudo de cada squad em outro | conteudo de uma squad nao fica visivel para as outras | dois clones e duas versoes para casar em cada maquina | custo de entrada alto para quem esta comecando; pode ser revisto |
| Um repo, uma pasta por squad | um clone; correcao chega a todas; squad nova copia um modelo | conteudo versionado de uma squad fica visivel para as outras | adotada |

## Decisao
O repositorio passa a se chamar `brewdat-aff`, de AFF, Agile Fast Forward, com o
comando `aff`. O que e de cada squad mora em `squads/<squad>/`, e o resto e comum.

## Razao
O portao de aprovacao e a razao de ser do repo, e tem que ser um so. A separacao
por pasta mantem isso e deixa a entrada de uma squad em copiar `squads/_modelo/`
e preencher um arquivo.

Regra que so vale para a Revenue saiu dos padroes comuns e foi para
`squads/revenue/`. Exemplo da Revenue que ilustra uma regra comum ficou: ele
explica o padrao, e nao obriga ninguem.

## Consequencias
- `AFF_SQUAD`, no `.env`, escolhe a squad. Em branco, vale a unica cadastrada;
  com mais de uma, o `aff` falha e pede a escolha;
- `config/settings.yaml` guarda so o que e comum. A squad que redefine uma secao
  comum, ou que permite transicao para estado concluido, e recusada na leitura;
- o comando `docs` continua instalado na transicao. As regras de aprovacao das
  tres ferramentas cobrem os dois nomes, e `docs` so sai delas quando sair do
  `pyproject.toml`;
- o pacote Python continua `docsquad`, e as variaveis `DOCSQUAD_*` tambem;
- a pasta pessoal no workspace passa de `revenue-docs` para `aff`. O script cria
  a nova e avisa se a antiga existir, sem mover nada. Proposta de notebook que
  aponta para a pasta antiga e recusada pelo executor;
- ADR da ferramenta fica em `decisions/`. ADR de negocio fica em
  `squads/<squad>/decisions/`, numerado com o prefixo da squad. Os da Revenue ate
  o 0017 mantem o numero, porque cards e papers ja os citam;
- ADRs anteriores a este citam os caminhos antigos, e nao foram reescritos:

| Antes | Agora |
|---|---|
| `config/settings.yaml`, processo da squad | `squads/revenue/settings.yaml` |
| `config/glossario.yaml` | `squads/revenue/glossario.yaml` |
| `knowledge/` | `squads/revenue/knowledge/` |
| `review-log/` | `squads/revenue/review-log/` |
| `decisions/`, ADR-0001 a 0005, 0016 e 0017 | `squads/revenue/decisions/` |
| `templates/paper-resultado-experimento.md` | `squads/revenue/templates/` |

## Como falsificar
Rever se a segunda squad precisar alterar codigo ou padrao comum para comecar a
usar: a separacao teria ficado no lugar errado. Rever tambem se alguma squad nao
puder deixar o proprio conteudo visivel para as outras: ai a alternativa dos
dois repos volta.
