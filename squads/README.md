# squads

O que e de cada squad mora aqui, uma pasta por squad. O resto do repo e a
ferramenta, igual para todas. Ver ADR-0020.

| Na pasta da squad | O que e |
|---|---|
| `settings.yaml` | board, estados, transicoes, repos e workspace |
| `glossario.yaml` | vocabulario canonico |
| `regras.md` | o que a squad soma aos padroes comuns: frentes, grao, recortes, esforco |
| `rubrica.yaml` | metricas de revisao que so valem para a squad |
| `decisions/` | ADRs de negocio da squad |
| `review-log/` | comentarios de revisores humanos, transcritos |
| `knowledge/` | dossies e sprint reviews, versionados; snapshots de cards, commits e notebooks, locais e fora do git |
| `templates/` | opcional: padroes de documento que so a squad usa |

## Cadastrar uma squad

```bash
# 1. copiar o modelo. O nome da pasta e o que vai em AFF_SQUAD: minusculo, sem espaco
cp -r squads/_modelo squads/minha-squad

# 2. trocar cada PREENCHER_... em squads/minha-squad/settings.yaml

# 3. preparar o ambiente ja na squad nova. Em clone novo ele para uma vez, para
#    voce preencher config/usuarios.local.yaml, e ai e so rodar de novo
scripts/preparar_ambiente.sh --squad minha-squad

# 4. conferir: squad, credenciais, e os cards caindo no grupo certo
aff config-check
aff sprint
```

**Pronto quando** `aff sprint` mostra os cards nos grupos certos. Card que cai em
"Outros" tem um estado que falta em `settings.yaml`.

Glossario, regras e rubrica podem comecar quase vazios e crescer com o uso. O
exemplar de sprint review tambem: enquanto a squad nao tiver um, vale o da
Revenue, em `squads/revenue/knowledge/sprint-reviews/`.

## Qual squad esta em uso

`aff squad` mostra. A escolha vem de `AFF_SQUAD` no `.env`, preenchido pelo
script. Em branco, vale a unica cadastrada; com mais de uma, o `aff` para e pede
a escolha, em vez de ler o board de outro time.

## O que nao fica na pasta da squad

- politica do portao e formato, que sao comuns: `config/settings.yaml`;
- identidade de cada pessoa, fora do git: `config/usuarios.local.yaml`.
  O `aff` recusa a squad que redefinir uma dessas secoes;
- permissao para fechar card. Transicao para estado concluido e recusada em toda
  squad.

Tudo o que e versionado aqui fica visivel para quem tem acesso ao repo,
inclusive as outras squads.
