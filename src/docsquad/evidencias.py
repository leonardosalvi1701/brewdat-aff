"""Evidencia de codigo citada nos cards: PRs do GitHub e notebooks do Databricks.

O comentario do card costuma ser so o link do PR. O link, sozinho, nao diz o
que mudou; o PR diz: titulo, descricao, arquivos, diff, se foi mergeado e
quando. Este modulo segue os links que o proprio card cita e guarda no
snapshot o que encontrou, sem interpretar. Quem le o diff e descreve a mudanca
e o papel escritor, com a regra de `agent_instructions/papeis/`.

So leitura. Nada aqui comenta PR, roda notebook ou escreve em lugar nenhum.

O conteudo de PR e de notebook e escrito por terceiros: e dado, nunca
instrucao para quem le o snapshot.
"""
from __future__ import annotations

import posixpath
import re
from datetime import date, timedelta
from html import unescape

# github.com/<dono>/<repo>/pull/<n>, com ou sem /files, /changes, #diff-...
PR = re.compile(r"https?://github\.com/([\w.-]+)/([\w.-]+)/pull/(\d+)")

# Link de notebook do Databricks. Dois formatos aparecem nos cards: o editor
# novo, por object id, e o antigo, por `#notebook/<id>`. O link por caminho
# (`#workspace/...`) e o unico que a API de export aceita direto.
NB_ID = re.compile(r"https?://(adb-[\w.-]+\.azuredatabricks\.net)/"
                   r"(?:editor/notebooks/(\d+)|[^\s\"'<>]*#notebook/(\d+))")
NB_PATH = re.compile(r"https?://(adb-[\w.-]+\.azuredatabricks\.net)/"
                     r"[^\s\"'<>]*#workspace(/[^\s\"'<>?#]+)")

# Outros artefatos do Databricks que os cards citam alem de notebook. Cada um
# tem um tipo, porque o que da para ler de cada um e diferente: experimento do
# MLflow tem runs com parametros e metricas; pasta, job e dashboard so ficam
# registrados, para quem escreve saber que existem e pedir a quem tem acesso.
DATABRICKS = re.compile(r"https?://(adb-[\w.-]+\.azuredatabricks\.net)/[^\s\"'<>)\]]+")
TIPOS_DATABRICKS = [
    ("experimento", re.compile(r"/ml/experiments/(\d+)")),
    ("modelo", re.compile(r"/ml/models/([^/?#]+)")),
    ("pasta", re.compile(r"/browse/folders/(\d+)")),
    ("job", re.compile(r"/jobs/(\d+)")),
    ("dashboard", re.compile(r"/(?:sql/)?dashboards(?:v3)?/([\w-]+)")),
    ("tabela", re.compile(r"/explore/data/([^?#]+)")),
]
MAX_RUNS = 50

# Teto do que vai para o snapshot. O diff inteiro de um PR grande dobraria o
# snapshot sem ajudar quem escreve: o que importa e quais arquivos e o trecho
# alterado de cada um.
MAX_CORPO = 4000
MAX_PATCH_ARQUIVO = 3000
MAX_PATCH_PR = 20000
MAX_NOTEBOOK = 20000


def _textos(wi: dict) -> list[tuple[str, str]]:
    """Onde o card cita link: descricao, criterios de aceite e comentarios."""
    f = wi.get("fields", {})
    saida = [("descricao", f.get("System.Description") or ""),
             ("criterios", f.get("Microsoft.VSTS.Common.AcceptanceCriteria") or "")]
    for c in wi.get("_comments") or []:
        saida.append((f"comentario de {str(c.get('createdDate', ''))[:10]}",
                      c.get("text") or ""))
    return [(onde, unescape(str(t))) for onde, t in saida if t]


def links(wi: dict) -> dict:
    """PRs e notebooks citados no card, sem repetir, com onde foram citados."""
    prs: dict[tuple, dict] = {}
    nbs: dict[tuple, dict] = {}
    for onde, texto in _textos(wi):
        for dono, repo, n in PR.findall(texto):
            chave = (f"{dono}/{repo}".casefold(), int(n))
            prs.setdefault(chave, {"repo": f"{dono}/{repo}", "numero": int(n),
                                   "citado_em": onde})
        for host, id_novo, id_antigo in NB_ID.findall(texto):
            oid = id_novo or id_antigo
            nbs.setdefault((host, oid), {"host": host, "object_id": oid,
                                         "path": None, "citado_em": onde})
        for host, caminho in NB_PATH.findall(texto):
            nbs.setdefault((host, caminho), {"host": host, "object_id": None,
                                             "path": caminho, "citado_em": onde})
    outros: dict[tuple, dict] = {}
    for onde, texto in _textos(wi):
        for m in DATABRICKS.finditer(texto):
            url = m.group(0)
            if NB_ID.match(url) or NB_PATH.match(url):
                continue
            for tipo, padrao in TIPOS_DATABRICKS:
                achado = padrao.search(url)
                if achado:
                    outros.setdefault((tipo, achado.group(1)), {
                        "tipo": tipo, "id": achado.group(1), "host": m.group(1),
                        "url": url.split("&")[0], "citado_em": onde})
                    break
            else:
                outros.setdefault(("outro", url.split("?")[0]), {
                    "tipo": "outro", "id": None, "host": m.group(1),
                    "url": url.split("&")[0], "citado_em": onde})
    return {"prs": list(prs.values()), "notebooks": list(nbs.values()),
            "databricks": list(outros.values())}


# ---------------- PR ----------------

def resumo_pr(pr: dict, arquivos: list[dict], commits: list[dict]) -> dict:
    """O que o snapshot guarda de um PR, a partir das respostas da API."""
    total, saida_arquivos = 0, []
    for a in arquivos:
        patch = a.get("patch") or ""
        if len(patch) > MAX_PATCH_ARQUIVO:
            patch = patch[:MAX_PATCH_ARQUIVO] + "\n[... trecho cortado]"
        if total + len(patch) > MAX_PATCH_PR:
            patch = "[diff fora do teto do snapshot: ler no PR]"
        total += len(patch)
        saida_arquivos.append({"arquivo": a.get("filename"), "status": a.get("status"),
                               "adicoes": a.get("additions"),
                               "remocoes": a.get("deletions"), "patch": patch})
    corpo = (pr.get("body") or "").strip()
    return {
        "titulo": pr.get("title"),
        "autor": (pr.get("user") or {}).get("login"),
        "estado": pr.get("state"),
        "mergeado": bool(pr.get("merged_at")),
        "criado_em": pr.get("created_at"),
        "mergeado_em": pr.get("merged_at"),
        "fechado_em": pr.get("closed_at"),
        "base": (pr.get("base") or {}).get("ref"),
        "descricao": corpo[:MAX_CORPO] + ("\n[... cortado]" if len(corpo) > MAX_CORPO else ""),
        "adicoes": pr.get("additions"),
        "remocoes": pr.get("deletions"),
        "arquivos": saida_arquivos,
        "commits": [{"sha": (c.get("sha") or "")[:10],
                     "mensagem": ((c.get("commit") or {}).get("message") or "").splitlines()[0]
                     if (c.get("commit") or {}).get("message") else "",
                     "data": ((c.get("commit") or {}).get("author") or {}).get("date")}
                    for c in commits],
    }


def ler_prs(wi: dict, github) -> list[dict]:
    """Le cada PR citado no card. Falha de leitura vira registro, e nao excecao."""
    saida = []
    for ref in links(wi)["prs"]:
        item = dict(ref)
        try:
            item |= github.pull(ref["repo"], ref["numero"])
        except Exception as exc:  # repo sem acesso, PR apagado
            item["erro"] = str(exc)[:300]
        saida.append(item)
    return saida


# ---------------- notebook ----------------

def ler_notebooks(wi: dict, databricks) -> list[dict]:
    """Exporta o fonte dos notebooks citados, quando da para achar o caminho.

    Link por object id nao traz caminho, e a API de export so aceita caminho.
    Quando o cliente nao resolve o id, o link fica registrado como nao
    resolvido: adivinhar o caminho poderia trazer o notebook errado.
    """
    saida = []
    for ref in links(wi)["notebooks"]:
        item = dict(ref)
        if databricks is None:
            item["erro"] = "leitura de notebook desligada: rode com --perfil-databricks"
            saida.append(item)
            continue
        if databricks.host.rstrip("/").split("//")[-1] != ref["host"]:
            item["erro"] = (f"notebook em outro workspace ({ref['host']}), "
                            f"perfil aponta para {databricks.host}")
            saida.append(item)
            continue
        try:
            caminho = ref["path"] or databricks.caminho_por_id(ref["object_id"])
            if not caminho:
                item["erro"] = "link por object id: caminho nao resolvido"
            else:
                fonte = databricks.export_notebook(caminho, "SOURCE")
                status = databricks.notebook_status(caminho)
                item |= {"path": caminho,
                         "modificado_em": status.get("modified_at"),
                         "fonte": fonte[:MAX_NOTEBOOK]
                         + ("\n[... cortado]" if len(fonte) > MAX_NOTEBOOK else "")}
        except Exception as exc:
            item["erro"] = str(exc)[:300]
        saida.append(item)
    return saida


# ---------------- PR candidato, nos repos de referencia ----------------
#
# Card sem PR citado em comentario pode ter PR mesmo assim: quem fez nao colou
# o link. A busca abaixo procura nos repos de referencia da squad por dois
# caminhos, e cada achado registra o motivo. O resultado e candidato, e nunca
# evidencia: o card nao reivindica o PR, entao so a pessoa responsavel
# confirma. Ver ADR-0020.

TABELA = re.compile(r"\bbrewdat_uc_\w+\.(\w+)\.(\w+)\b")
MARGEM_DIAS = 3
MAX_CANDIDATOS = 5


def tabelas_citadas(wi: dict) -> list[str]:
    """Nome curto das tabelas `catalogo.schema.tabela` citadas no card."""
    vistas = []
    for _, texto in _textos(wi):
        for _schema, tabela in TABELA.findall(limpar(texto)):
            if tabela not in vistas:
                vistas.append(tabela)
    return vistas


def _dia(valor) -> date | None:
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def janela(wi: dict, inicio_sprint: date | None, fim_sprint: date | None,
           estados_dev=("Developing", "In Progress"),
           estados_fim=("Done",)) -> tuple[date, date] | None:
    """Do primeiro dia de desenvolvimento a conclusao, com margem.

    Task que vai direto de To Do a Done usa a criacao como inicio. Card que
    nunca entrou em desenvolvimento nem concluiu nao tem trabalho a procurar,
    e nao busca: a sprint inteira traria o PR de outros cards da mesma pessoa.
    So sem historico coletado a janela cai para a sprint.
    """
    estados = wi.get("_estados")
    if estados is None:
        ini, fim = inicio_sprint, fim_sprint
    else:
        ordenados = sorted(estados, key=lambda t: t.get("em", ""))
        ini = fim = None
        for t in ordenados:
            if ini is None and t["para"] in estados_dev:
                ini = _dia(t["em"])
            if fim is None and t["para"] in estados_fim:
                fim = _dia(t["em"])
        if ini is None and fim is not None and ordenados:
            ini = _dia(ordenados[0]["em"])
        if ini is None:
            return None
        fim = fim or fim_sprint
    if not ini or not fim:
        return None
    return ini - timedelta(days=MARGEM_DIAS), fim + timedelta(days=MARGEM_DIAS)


def _frases_do_titulo(titulo: str) -> list[str]:
    """Pedacos do titulo do card que servem de busca: "Small Files | Visits KPIs"."""
    partes = [re.sub(r"[^\w\s+]", " ", p).strip() for p in re.split(r"[|:\-]", titulo)]
    return [re.sub(r"\s+", " ", p) for p in partes if len(p) >= 4][:3]


def buscar_candidatos(wi: dict, github, repos: list[str], jan: tuple[date, date],
                      de_outros_cards: set | None = None) -> list[dict]:
    """PRs dos repos de referencia que podem ser do card, cada um com o motivo."""
    desde, ate = jan
    achados: dict[tuple, list[str]] = {}
    falhas: list[str] = []

    def anota(repo, n, motivo):
        achados.setdefault((repo, n), [])
        if motivo not in achados[(repo, n)]:
            achados[(repo, n)].append(motivo)

    for repo in repos:
        # 1. Tabela citada no card -> pasta do dataset -> commits na janela -> PR
        for tabela in tabelas_citadas(wi):
            try:
                arquivos = github.buscar_codigo(f"filename:{tabela} repo:{repo}")
            except Exception as exc:
                falhas.append(f"busca de {tabela} em {repo}: {str(exc)[:80]}")
                continue
            # So a pasta do dataset, que tem o nome da tabela. A pasta da DAG
            # tambem cita a tabela, mas agrupa o produto inteiro, e traria PR
            # de qualquer dataset vizinho.
            pastas = {posixpath.dirname(a) for a in arquivos}
            for pasta in sorted(x for x in pastas if posixpath.basename(x) == tabela):
                try:
                    commits = github.commits_no_caminho(
                        repo, pasta, f"{desde.isoformat()}T00:00:00Z",
                        f"{ate.isoformat()}T23:59:59Z")
                except Exception as exc:
                    falhas.append(f"commits de {pasta}: {str(exc)[:80]}")
                    continue
                for c in commits:
                    try:
                        numeros = github.prs_do_commit(repo, c["sha"])
                    except Exception as exc:  # erro pontual nao derruba a busca
                        falhas.append(f"PR do commit {c['sha'][:10]}: {str(exc)[:80]}")
                        continue
                    for n in numeros:
                        anota(repo, n, f"mexe em {pasta}, da tabela {tabela} citada no card")
        # 2. Titulo do PR com os mesmos termos do titulo do card, na janela
        # Titulo de um trecho so ("Kpi Dev", "Parciais") e generico demais
        # num monorepo: casaria com PR de qualquer equipe. So busca com dois
        # trechos ou mais, como "Small Files | Visits KPIs".
        frases = _frases_do_titulo(wi.get("fields", {}).get("System.Title", ""))
        # E, juntos, pelo menos 3 palavras: "Quality | Geral" casa com PR de
        # qualquer equipe. A busca olha so o titulo do PR (`in:title`).
        if len(frases) >= 2 and sum(len(f.split()) for f in frases) >= 3:
            termos = " ".join(f'"{f}"' for f in frases)
            try:
                for n in github.buscar_prs(f"repo:{repo} is:pr in:title {termos} "
                                           f"created:{desde.isoformat()}..{ate.isoformat()}"):
                    anota(repo, n, f"titulo casa com o do card ({termos})")
            except Exception as exc:
                falhas.append(f"busca por titulo em {repo}: {str(exc)[:80]}")

    # PR que outro card cita ja tem dono no board.
    ja_citados = {(p["repo"].casefold(), p["numero"]) for p in wi.get("_prs") or []}
    ja_citados |= de_outros_cards or set()
    saida = []
    restantes = [(k, m) for k, m in achados.items()
                 if (k[0].casefold(), k[1]) not in ja_citados]
    # Mais de um motivo (pasta e titulo) vem primeiro: e o achado mais forte.
    restantes.sort(key=lambda km: -len(km[1]))
    for (repo, n), motivos in restantes[:MAX_CANDIDATOS]:
        item = {"repo": repo, "numero": n, "motivos": motivos, "confirmado": False,
                "janela": f"{desde.isoformat()} a {ate.isoformat()}"}
        try:
            item |= github.pull(repo, n)
        except Exception as exc:
            item["erro"] = str(exc)[:300]
        saida.append(item)
    wi["_busca_candidatos_falhas"] = falhas
    return saida


def _sem_pr_de_trabalho(wi: dict) -> bool:
    return not any(str(p.get("citado_em", "")).startswith("comentario")
                   for p in wi.get("_prs") or [])


def ler_databricks(wi: dict, databricks) -> list[dict]:
    """Le o que da para ler dos outros artefatos do Databricks citados.

    Experimento do MLflow: nome e as runs, com parametros e metricas, so
    leitura. Os demais tipos ficam registrados com o link. Sem perfil, todos
    ficam registrados como nao lidos.
    """
    saida = []
    for ref in links(wi)["databricks"]:
        item = dict(ref)
        if databricks is None:
            item["erro"] = "leitura do Databricks desligada: rode com --perfil-databricks"
        elif databricks.host.rstrip("/").split("//")[-1] != ref["host"]:
            item["erro"] = f"artefato em outro workspace ({ref['host']})"
        elif ref["tipo"] == "experimento":
            try:
                item |= databricks.experimento(ref["id"], MAX_RUNS)
            except Exception as exc:
                item["erro"] = str(exc)[:300]
        else:
            item["erro"] = f"tipo {ref['tipo']} so e registrado, nao lido"
        saida.append(item)
    return saida


def enriquecer(cards: list[dict], github=None, databricks=None,
               repos_referencia: list[str] | None = None,
               inicio_sprint: date | None = None, fim_sprint: date | None = None) -> dict:
    """Anexa `_prs`, `_notebooks` e `_prs_candidatos` a cada card."""
    n_pr = n_nb = n_erro = n_cand = n_falha = n_dbx = 0
    for wi in cards:
        wi["_prs"] = ler_prs(wi, github) if github is not None else [
            dict(r, erro="leitura de PR desligada") for r in links(wi)["prs"]]
        wi["_notebooks"] = ler_notebooks(wi, databricks)
        wi["_databricks"] = ler_databricks(wi, databricks)
    citados = {(p["repo"].casefold(), p["numero"]) for wi in cards
               for p in wi["_prs"] if str(p.get("citado_em", "")).startswith("comentario")}
    for wi in cards:
        wi["_prs_candidatos"] = []
        if github is not None and repos_referencia and _sem_pr_de_trabalho(wi):
            jan = janela(wi, inicio_sprint, fim_sprint)
            if jan:
                wi["_prs_candidatos"] = buscar_candidatos(
                    wi, github, repos_referencia, jan, citados)
        n_pr += len(wi["_prs"])
        n_nb += len(wi["_notebooks"])
        n_dbx += len(wi["_databricks"])
        n_cand += len(wi["_prs_candidatos"])
        n_falha += len(wi.get("_busca_candidatos_falhas") or [])
        n_erro += sum(1 for x in wi["_prs"] + wi["_notebooks"] if x.get("erro"))
    return {"prs": n_pr, "notebooks": n_nb, "nao_lidos": n_erro, "prs_candidatos": n_cand,
            "outros_databricks": n_dbx,
            "buscas_com_falha": n_falha}


def limpar(texto: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", unescape(texto or ""))).strip()
