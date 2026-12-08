"""Coleta unificada: junta sprint, commits e notebooks num unico snapshot.

Esse snapshot e o insumo de todos os agentes. Ele e salvo no knowledge/ da squad para
que a geracao de documento seja reproduzivel: o mesmo snapshot gera o mesmo
texto, e da para auditar depois de onde cada afirmacao veio.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from . import evidencias
from .config import caminho_squad, path, settings, squad_ativa
from .connectors import (DatabricksClient, DevOpsClient, GitHubClient,
                         frente, responsavel)


def snapshot(janela_dias: int | None = None, com_databricks: bool = True,
             time: str | None = None, projeto: str | None = None,
             sprint: str | None = None, com_github: bool = True,
             com_prs: bool = True, databricks_notebooks=None,
             repos_referencia: list[str] | None = None) -> dict:
    """Snapshot da sprint de um time.

    `time` e `projeto` apontam para outra squad sem editar `settings.yaml`.
    `sprint` e o id da iteracao, ou `ultima-encerrada` para a sprint fechada
    mais recente; vazio continua sendo a corrente.
    """
    cfg = settings()
    devops = DevOpsClient(team=time, project=projeto)
    iteration_id = sprint
    if sprint == "ultima-encerrada":
        iteration_id = devops.ultima_encerrada()["id"]
    board = devops.sprint_board(iteration_id)

    # O DevOps e o unico insumo obrigatorio: sem ele nao ha sprint para
    # descrever. GitHub e Databricks sao evidencia, e boa parte da squad nao
    # tem token dos dois. Fazer o snapshot inteiro falhar por falta de um token
    # de leitura de commits deixaria essas pessoas sem acesso aos proprios
    # cards, entao a ausencia vira registro no snapshot, e nao excecao.
    por_card: dict[str, list[dict]] = {}
    commits_erro = None
    if not com_github:
        commits_erro = "coleta de commits desligada (--sem-github)"
    else:
        try:
            commits = GitHubClient().commits_all_repos(since_days=janela_dias)
            por_card = GitHubClient.group_by_card(commits)
        except Exception as exc:
            commits_erro = str(exc)

    notebooks = []
    notebooks_erro = None
    if com_databricks:
        try:
            notebooks = DatabricksClient().inventory()
        except Exception as exc:  # workspace pode estar indisponivel
            notebooks_erro = str(exc)

    # anexa responsavel, frente, commits e comentarios a cada card
    todos = (board["concluidos"] + board["aguardando_validacao"]
             + board["ativos"] + board["outros"])

    # A frente vem do card pai, entao os titulos dos pais sao resolvidos num
    # batch so. Um GET por card multiplicaria as chamadas pelo tamanho da
    # sprint sem nenhum ganho.
    pais = [wi["fields"]["System.Parent"] for wi in todos
            if wi.get("fields", {}).get("System.Parent")]
    try:
        titulos_pai = devops.titulos(pais) if pais else {}
    except Exception:
        titulos_pai = {}

    for wi in todos:
        cid = str(wi["id"])
        wi["_responsavel"] = responsavel(wi)
        wi["_frente"] = frente(wi, titulos_pai)
        wi["_commits"] = por_card.get(cid, [])
        try:
            wi["_comments"] = devops.comments(wi["id"])
        except Exception:
            wi["_comments"] = []
        # Sem historico, o tempo de desenvolvimento fica em branco no
        # rascunho, e nao estimado.
        try:
            wi["_estados"] = devops.historico_estado(wi["id"])
        except Exception:
            wi["_estados"] = None

    # PRs e notebooks citados nos proprios cards. Ver `evidencias`.
    evidencias_erro = None
    try:
        github = GitHubClient() if com_prs else None
    except Exception as exc:
        github, evidencias_erro = None, str(exc)
    ini_sprint, fim_sprint = _datas_sprint(board)
    contagem = evidencias.enriquecer(todos, github=github,
                                     databricks=databricks_notebooks,
                                     repos_referencia=repos_referencia,
                                     inicio_sprint=ini_sprint, fim_sprint=fim_sprint)

    return {
        "evidencias": contagem | {"erro": evidencias_erro},
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sprint": board["iteration"].get("name"),
        "iteration_id": board["iteration"].get("id"),
        "squad": time or cfg["squad"]["nome"],
        "time": devops.team,
        "projeto": devops.project,
        "board": board,
        "commits_sem_card": por_card.get("_sem_card", []),
        "commits_erro": commits_erro,
        "notebooks": notebooks,
        "notebooks_erro": notebooks_erro,
    }


def _mais_recente(candidatos: list[Path]) -> Path:
    """O ultimo coletado, pela data no fim do nome e, no mesmo dia, pela hora.

    A ordem do nome inteiro nao serve: ela compara a sprint antes da data, e
    S5-Q3-26 ficaria na frente de S4-Q4-26.
    """
    dia = max(p.stem[-10:] for p in candidatos)
    return max((p for p in candidatos if p.stem[-10:] == dia),
               key=lambda p: json.loads(p.read_text(encoding="utf-8"))["gerado_em"])


def carregar(caminho: str | None = None) -> dict:
    """Le um snapshot salvo. Sem caminho, o mais recente da squad.

    A sprint review se escreve a partir de um snapshot nomeado, e nao de uma
    consulta nova ao DevOps: duas pessoas escrevendo a review da mesma sprint
    precisam estar olhando o mesmo estado do board, e o texto precisa continuar
    auditavel depois que os cards andarem.
    """
    if caminho:
        alvo = Path(caminho)
    else:
        candidatos = list(caminho_squad("knowledge", "cards").glob("snapshot-*.json"))
        if not candidatos:
            raise FileNotFoundError(
                f"Nenhum snapshot em squads/{squad_ativa()}/knowledge/cards/. "
                "Rode antes: aff collect")
        alvo = _mais_recente(candidatos)
    snap = json.loads(alvo.read_text(encoding="utf-8"))
    # relativo a raiz do repo: o caminho vai para o frontmatter do rascunho, e
    # um caminho absoluto ali vaza o home de quem gerou e nao serve para mais
    # ninguem abrir.
    try:
        referencia = str(alvo.resolve().relative_to(path()))
    except ValueError:
        referencia = str(alvo)
    return snap | {"_arquivo": referencia}


def _datas_sprint(board: dict):
    attrs = (board.get("iteration") or {}).get("attributes") or {}
    return (evidencias._dia(attrs.get("startDate", "")),
            evidencias._dia(attrs.get("finishDate", "")))


def enriquecer_salvo(caminho: str | None, com_prs: bool = True,
                     databricks_notebooks=None,
                     repos_referencia: list[str] | None = None) -> tuple[str, dict]:
    """Le PRs e notebooks citados num snapshot ja salvo, e regrava o arquivo.

    O board nao e consultado de novo: o estado dos cards continua o do
    snapshot, e so a evidencia de codigo e acrescentada, com a data da leitura.
    """
    snap = carregar(caminho)
    arquivo = path(snap.pop("_arquivo"))
    b = snap["board"]
    todos = b["concluidos"] + b["aguardando_validacao"] + b["ativos"] + b["outros"]
    github = GitHubClient() if com_prs else None
    ini_sprint, fim_sprint = _datas_sprint(b)
    contagem = evidencias.enriquecer(todos, github=github,
                                     databricks=databricks_notebooks,
                                     repos_referencia=repos_referencia,
                                     inicio_sprint=ini_sprint, fim_sprint=fim_sprint)
    snap["evidencias"] = contagem | {
        "erro": None,
        "repos_referencia": repos_referencia or [],
        "lidas_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    arquivo.write_text(json.dumps(snap, ensure_ascii=False, indent=2, default=str),
                       encoding="utf-8")
    return str(arquivo), contagem


def gravar_kpis(caminho: str | None) -> tuple[str, dict]:
    """Calcula as metricas da sprint do snapshot e grava nele, em `kpis`."""
    from .kpis import coletar
    snap = carregar(caminho)
    arquivo = path(snap.pop("_arquivo"))
    devops = DevOpsClient(team=snap.get("time"), project=snap.get("projeto"))
    snap["kpis"] = coletar(snap, devops)
    arquivo.write_text(json.dumps(snap, ensure_ascii=False, indent=2, default=str),
                       encoding="utf-8")
    return str(arquivo), snap["kpis"]


def save(snap: dict) -> str:
    nome = f"snapshot-{snap.get('sprint', 'sprint')}-{snap['gerado_em'][:10]}.json"
    nome = nome.replace("/", "-").replace(" ", "_")
    destino = caminho_squad("knowledge", "cards", nome)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(snap, ensure_ascii=False, indent=2, default=str),
                       encoding="utf-8")
    return str(destino)
