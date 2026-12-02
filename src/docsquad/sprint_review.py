"""Rascunho de sprint review a partir de um snapshot.

O padrao e o de `templates/sprint-review.md`, que reproduz o paper real da
squad. O exemplar vive em `knowledge/sprint-reviews/`.

Este modulo faz so o trabalho mecanico: descobrir quais cards sao da pessoa,
agrupa-los por frente e montar o esqueleto da secao 4 com um bloco por
atividade, ja com a materia-prima de cada bloco em comentario. Prosa nenhuma
sai daqui.

A escolha e deliberada. Um gerador que escrevesse a narrativa produziria texto
plausivel sobre trabalho que ele nao viu, e a review e justamente o lugar onde
a squad afirma o que fez. O rascunho entrega estrutura e evidencia; a
afirmacao continua sendo de quem viveu a sprint.
"""
from __future__ import annotations

import re
from datetime import date
from html import unescape

from .config import path, settings
from .connectors import FRENTE_INDEFINIDA, filtrar_por_pessoa

# Cabecalho do bloco de uma atividade. O titulo do card vira titulo da
# atividade porque e o que a pessoa reconhece; o id fica ao lado para auditoria.
ATIVIDADE = "#### {titulo}"


def _campo(wi: dict, nome: str, padrao: str = "") -> str:
    return wi.get("fields", {}).get(nome, padrao) or padrao


def _materia_prima(wi: dict, commits_disponiveis: bool) -> list[str]:
    """O que o snapshot sabe sobre o card, em comentario HTML.

    Fica em comentario, e nao no corpo, para nao virar texto por inercia:
    quem escreve le, usa e apaga. Se virasse prosa, a review passaria a
    afirmar o que o board registrou, e nao o que a pessoa fez.
    """
    linhas = [f"<!-- Card {wi['id']} | {_campo(wi, 'System.WorkItemType')} "
              f"| {_campo(wi, 'System.State')}"]

    commits = wi.get("_commits") or []
    if commits:
        linhas.append("     Commits:")
        linhas += [f"       {c['sha']} {c['message']}" for c in commits]
    elif commits_disponiveis:
        linhas.append("     Commits: nenhum commit referencia este card.")
    else:
        linhas.append("     Commits: nao coletados neste snapshot.")

    comentarios = wi.get("_comments") or []
    if comentarios:
        linhas.append(f"     Comentarios no card: {len(comentarios)}. "
                      "O ultimo costuma trazer o desfecho.")
        # O comentario vem como html do editor do DevOps: tag para tirar, e
        # entidade para converter, senao o emoji do padrao 📌 da squad chega
        # aqui como `&#128204;` e polui a materia-prima.
        ultimo = re.sub(r"<[^>]+>", " ", str(comentarios[-1].get("text", "")))
        ultimo = re.sub(r"\s+", " ", unescape(ultimo)).strip()
        if ultimo:
            linhas.append(f"       {ultimo[:400]}")
    linhas.append("-->")
    return linhas


def _bloco(wi: dict, commits_disponiveis: bool) -> list[str]:
    return ([ATIVIDADE.format(titulo=_campo(wi, "System.Title", f"Card {wi['id']}")),
             ""]
            + _materia_prima(wi, commits_disponiveis)
            + ["",
               "O que foi feito, por que foi feito e o que ficou decidido.",
               ""])


def _validados() -> list[str]:
    """Esqueleto de "Cards validados", que o gerador nao tem como preencher.

    O QA que uma pessoa faz no card de outra nao fica em campo nenhum do work
    item: o card continua atribuido a quem desenvolveu. Da para adivinhar pelo
    autor dos comentarios, mas comentar um card nao e valida-lo, e a review
    passaria a creditar validacao que nao houve. Entao o bloco vem vazio e
    nomeado, que e o pedido honesto.
    """
    return ["#### Cards validados", "",
            "<!-- O board nao registra quem validou o card de quem: preencher a mao.",
            "     Um bullet por entrega validada, com quem conduziu e o que a",
            "     validacao apontou. Sem validacao na sprint, apagar o bloco. -->",
            "",
            "- {entrega validada}",
            "  Responsavel: {quem conduziu}. {o que a validacao apontou}.",
            ""]


def _secao_4(cards: list[dict], pessoa: str, commits_disponiveis: bool) -> list[str]:
    """Secao 4 agrupada, mas nao batizada.

    O grupo vem do board; o nome da frente vem da pessoa. Ver o comentario de
    `connectors.devops.frente`: o campo que agrupa nao e o campo que nomeia, e
    escrever um titulo plausivel aqui seria o mesmo erro que o ADR-0009 evita
    no corpo do texto, so que no cabecalho.
    """
    por_grupo: dict[str, list[dict]] = {}
    dicas: dict[str, str] = {}
    for wi in cards:
        f = wi.get("_frente") or {}
        chave = f.get("chave", "sem-grupo")
        por_grupo.setdefault(chave, []).append(wi)
        dicas.setdefault(chave, f.get("dica", ""))

    ordem = sorted(por_grupo, key=lambda c: (-len(por_grupo[c]), c))

    linhas: list[str] = []
    for i, chave in enumerate(ordem, 1):
        linhas += [f"### 4.{i} {FRENTE_INDEFINIDA}", f"Responsavel: {pessoa}", ""]
        if dicas.get(chave):
            linhas += [f"<!-- Estes {len(por_grupo[chave])} cards andam juntos no "
                       f"board: {dicas[chave]}.",
                       "     Isso agrupa, mas nao nomeia: o card pai da squad e um OKR "
                       "do trimestre.",
                       "     De o nome da frente como ela aparece no paper, por exemplo "
                       '"Modelo de Volume",',
                       '     "Promo Removal" ou "Otimizador de Cobertura". -->',
                       ""]
        for wi in por_grupo[chave]:
            linhas += _bloco(wi, commits_disponiveis)
    return linhas


def _fatiar(texto: str) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Separa frontmatter e secoes `## `, preservando o corpo de cada uma."""
    linhas = texto.splitlines()
    frontmatter: list[str] = []
    if linhas and linhas[0].strip() == "---":
        fim = linhas.index("---", 1)
        frontmatter, linhas = linhas[:fim + 1], linhas[fim + 1:]

    secoes: list[tuple[str, list[str]]] = []
    titulo, atual = "", []
    for linha in linhas:
        if linha.startswith("## "):
            secoes.append((titulo, atual))
            titulo, atual = linha, []
        else:
            atual.append(linha)
    secoes.append((titulo, atual))
    return frontmatter, secoes


def _secao_3(corpo: list[str], snap: dict) -> list[str]:
    """Troca a tabela vazia de metricas pela calculada, quando o snapshot tem.

    Sem `docs kpis`, a tabela fica vazia: celula vazia e leitura honesta.
    """
    if not snap.get("kpis"):
        return corpo
    from .kpis import tabela
    sem_tabela = [l for l in corpo if not l.startswith("|")]
    while sem_tabela and not sem_tabela[-1].strip():
        sem_tabela.pop()
    return sem_tabela + [""] + tabela(snap["kpis"]) + [""]


def _preencher_frontmatter(linhas: list[str], valores: dict) -> list[str]:
    saida = list(linhas)
    for i, linha in enumerate(saida):
        chave = linha.split(":", 1)[0].strip()
        if chave in valores and linha.rstrip().endswith(":"):
            saida[i] = f"{chave}: {valores[chave]}"
    return saida


def _periodo(snap: dict) -> tuple[str, str]:
    """Inicio e fim da iteracao, como o DevOps informa. Vazio quando nao informa."""
    attrs = (snap.get("board", {}).get("iteration", {}) or {}).get("attributes", {})
    fmt = settings()["formato"]["data"]

    def dia(valor: str) -> str:
        if not valor:
            return ""
        try:
            return date.fromisoformat(valor[:10]).strftime(fmt)
        except ValueError:
            return ""

    return dia(attrs.get("startDate", "")), dia(attrs.get("finishDate", ""))


def _nome_de(pessoa: str, cards: list[dict]) -> str:
    """Nome de exibicao da pessoa, quando algum card dela souber dizer.

    `--meus` resolve a identidade pelo email do PAT, mas o paper assina com
    nome. Puxar do proprio card evita uma segunda tabela de nomes para manter.
    """
    for wi in cards:
        nome = (wi.get("_responsavel") or {}).get("nome")
        if nome:
            return nome
    return pessoa


def rascunho(snap: dict, pessoa: str) -> str:
    """Monta o rascunho da parte de `pessoa` na review da sprint do snapshot."""
    board = snap["board"]
    commits_disponiveis = snap.get("commits_erro") is None

    meus = filtrar_por_pessoa(board.get("concluidos", []), pessoa)
    meus += filtrar_por_pessoa(board.get("aguardando_validacao", []), pessoa)
    em_aberto = (filtrar_por_pessoa(board.get("ativos", []), pessoa)
                 + filtrar_por_pessoa(board.get("outros", []), pessoa))

    nome = _nome_de(pessoa, meus + em_aberto)
    sprint = str(snap.get("sprint", ""))
    inicio, fim = _periodo(snap)

    frontmatter, secoes = _fatiar(
        path("templates", "sprint-review.md").read_text(encoding="utf-8"))
    frontmatter = _preencher_frontmatter(frontmatter, {
        "sprint": sprint,
        "periodo": f"{inicio} a {fim}" if inicio and fim else "",
        "squad": snap.get("squad", settings()["squad"]["nome"]),
        "autor": nome,
        "data": date.today().strftime(settings()["formato"]["data"]),
        "snapshot": snap.get("_arquivo", ""),
    })

    partes = ["\n".join(frontmatter)]
    for titulo, corpo in secoes:
        if titulo.startswith("## 3."):
            corpo = _secao_3(corpo, snap)
        if titulo.startswith("## 4."):
            corpo = ([""] + _secao_4(meus, nome, commits_disponiveis)
                     + _validados() + _em_aberto(em_aberto))
        partes.append("\n".join(([titulo] if titulo else []) + corpo))

    texto = "\n".join(partes).rstrip() + "\n"

    # Os marcadores do template so viram texto quando o snapshot sabe o valor.
    # Deixar `{inicio}` visivel e melhor que inventar uma data: quem le o
    # rascunho enxerga o buraco em vez de confiar num numero inventado.
    for marcador, valor in (("{sprint}", sprint), ("{inicio}", inicio),
                            ("{fim}", fim)):
        if valor:
            texto = texto.replace(marcador, valor)
    if not commits_disponiveis:
        texto += (f"\n<!-- Commits nao coletados neste snapshot: "
                  f"{snap['commits_erro']}. Nenhum bloco cita evidencia de "
                  f"codigo, e isso e ausencia de coleta, nao ausencia de "
                  f"trabalho. -->\n")
    return texto


def _em_aberto(cards: list[dict]) -> list[str]:
    """O que ficou em aberto. No paper isso vira interferencia ou proximo passo.

    Nao aparece como secao propria de status: o padrao da squad nao tem uma.
    Aparece como lembrete, para quem escreve decidir onde cada um entra.
    """
    if not cards:
        return []
    linhas = ["<!-- Ainda em aberto no fim da sprint, seus:"]
    for wi in cards:
        linhas.append(f"     {wi['id']} [{_campo(wi, 'System.State')}] "
                      f"{_campo(wi, 'System.Title')}")
    linhas += ["     O que atrasou entra em 'Demais atividades e interferencias';",
               "     o que continua entra em 'Proximos Passos' da frente. -->", ""]
    return linhas


def salvar(texto: str, snap: dict, pessoa: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", pessoa.split("@")[0].casefold()).strip("-")
    sprint = re.sub(r"[^A-Za-z0-9]+", "-", str(snap.get("sprint", "sprint"))).strip("-")
    destino = path("outputs", f"sprint-review-{sprint}-{slug}.md")
    destino.write_text(texto, encoding="utf-8")
    return str(destino)


# ---------------- review da squad inteira ----------------
#
# Usado para squads que nao escrevem a propria review por pessoa: um documento
# so, com os cards de todas as pessoas indicadas e todos os comentarios de
# cada card como materia-prima. A regra que segura a invencao continua a
# mesma, e fica mais visivel: card sem comentario suficiente para contar o
# andamento nao ganha narrativa. Ganha so o tempo que levou, que e fato do
# board.

# Abaixo disso o comentario nao conta andamento: "ok", "feito", uma mencao.
# O numero e heuristico de proposito baixo. Ele so decide o que o rascunho
# sinaliza; quem escreve ainda le os comentarios e pode discordar.
MIN_CARACTERES_COMENTARIOS = 150
# `In Progress` e o estado de desenvolvimento do work item Task.
ESTADOS_DESENVOLVIMENTO_PADRAO = ["Developing", "In Progress"]


def _texto_limpo(comentario: dict) -> str:
    texto = re.sub(r"<[^>]+>", " ", str(comentario.get("text", "")))
    texto = re.sub(r"@<[0-9A-Fa-f-]+>", "", unescape(texto))
    return re.sub(r"\s+", " ", texto).strip()


def comentarios_suficientes(wi: dict) -> bool:
    """Se os comentarios do card, juntos, contam alguma coisa do andamento."""
    total = sum(len(_texto_limpo(c)) for c in (wi.get("_comments") or []))
    return total >= MIN_CARACTERES_COMENTARIOS


def prs_do_trabalho(wi: dict) -> list[dict]:
    """PRs lidos que o card cita em comentario, e portanto como trabalho feito.

    PR citado so na descricao ou nos criterios de aceite e referencia do
    refinamento ("feature exemplo"), e nao entrega do card: entra na
    materia-prima, mas nao conta como material da atividade.
    """
    return [p for p in (wi.get("_prs") or [])
            if not p.get("erro") and str(p.get("citado_em", "")).startswith("comentario")]


def material_suficiente(wi: dict) -> bool:
    """Comentario que conta o andamento, ou PR lido que mostra o que mudou."""
    return comentarios_suficientes(wi) or bool(prs_do_trabalho(wi))


def _materia_prs(wi: dict, fim_sprint=None) -> list[str]:
    fmt = settings()["formato"]["data"]
    linhas = []
    for p in wi.get("_prs") or []:
        ref = f"{p['repo']}#{p['numero']}"
        if p.get("erro"):
            linhas.append(f"     PR {ref} ({p.get('citado_em')}): nao lido, {p['erro'][:120]}")
            continue
        if p.get("mergeado"):
            quando = _data(p.get("mergeado_em", ""))
            situacao = f"mergeado em {quando.strftime(fmt)}" if quando else "mergeado"
            if fim_sprint and quando and quando > fim_sprint:
                situacao += ", depois do encerramento da sprint"
        else:
            situacao = f"{p.get('estado')}, sem merge"
        papel = ("referencia do refinamento, nao entrega do card"
                 if not str(p.get("citado_em", "")).startswith("comentario") else
                 f"citado no {p.get('citado_em')}")
        linhas.append(f"     PR {ref} [{situacao}; autor {p.get('autor')}; {papel}]")
        linhas.append(f"       Titulo: {p.get('titulo')}")
        desc = _texto_limpo({"text": p.get("descricao", "")}).replace("--", "- -")
        if desc:
            linhas.append(f"       Descricao: {desc[:800]}")
        arquivos = ", ".join(f"{a['arquivo']} (+{a['adicoes']}/-{a['remocoes']})"
                             for a in p.get("arquivos") or [])
        linhas.append(f"       Arquivos: {arquivos or 'nenhum'}")
    for n in wi.get("_notebooks") or []:
        alvo = n.get("path") or f"object id {n.get('object_id')}"
        estado = n.get("erro") or f"lido, modificado em {n.get('modificado_em')}"
        linhas.append(f"     Notebook {alvo} ({n.get('citado_em')}): {estado}")
    for d in wi.get("_databricks") or []:
        estado = d.get("erro") or f"lido: {d.get('nome')}, {len(d.get('runs') or [])} runs"
        linhas.append(f"     Databricks {d['tipo']} {d.get('id') or ''} ({d.get('citado_em')}): "
                      f"{estado}")
        linhas.append(f"       {d.get('url')}")
    for c in wi.get("_prs_candidatos") or []:
        ref = f"{c['repo']}#{c['numero']}"
        if c.get("erro"):
            linhas.append(f"     PR CANDIDATO {ref}: nao lido, {c['erro'][:120]}")
            continue
        merge = str(c.get("mergeado_em") or "sem merge")[:10]
        linhas.append(f"     PR CANDIDATO {ref}, NAO citado no card [{merge}; autor "
                      f"{c.get('autor')}]: {c.get('titulo')}")
        linhas.append(f"       Achado porque: {'; '.join(c.get('motivos') or [])}.")
        linhas.append("       Confirmar com o responsavel antes de usar. Nao e material.")
    if linhas:
        linhas.insert(0, "     Evidencia de codigo (o diff e o fonte completos estao no "
                         "snapshot, em _prs e _notebooks):")
    return linhas


def _data(valor: str):
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def tempo_de_desenvolvimento(wi: dict) -> dict | None:
    """De quando o card entrou em desenvolvimento ate quando chegou a solucao.

    Inicio: a primeira entrada num estado de desenvolvimento. Fim: a primeira
    entrada, depois disso, num estado concluido. Esperas intermediarias (QA,
    revisao de negocio, producao) contam dentro do tempo, porque o card so
    chega a solucao quando conclui. `None` quando o historico nao foi
    coletado. Sem inicio ou sem fim, a chave fica vazia, e nada se estima.
    """
    estados = wi.get("_estados")
    if estados is None:
        return None
    cfg = settings()["devops"]
    dev = set(cfg.get("estados_desenvolvimento", ESTADOS_DESENVOLVIMENTO_PADRAO))
    concluido = set(cfg.get("estados_concluidos") or ["Done"])

    inicio = fim = conclusao = None
    for t in sorted(estados, key=lambda t: t.get("em", "")):
        if inicio is None and t["para"] in dev:
            inicio = _data(t["em"])
        elif inicio is not None and fim is None and t["para"] in concluido:
            fim = _data(t["em"])
        if conclusao is None and t["para"] in concluido:
            conclusao = _data(t["em"])
    dias = (fim - inicio).days if inicio and fim else None
    return {"inicio": inicio, "fim": fim, "dias": dias, "conclusao": conclusao}


def frase_de_tempo(wi: dict, fim_sprint=None) -> str:
    """O unico texto que o gerador escreve: tempo, com a data de cada ponta.

    `fim_sprint` marca a conclusao que aconteceu depois do encerramento: o
    snapshot pode ser tirado dias depois, e o estado de hoje nao e o estado
    do fechamento.
    """
    fmt = settings()["formato"]["data"]
    t = tempo_de_desenvolvimento(wi)
    if t is None:
        return "Historico de estados nao coletado: tempo de desenvolvimento nao apurado."

    def apos(d):
        if fim_sprint and d and d > fim_sprint:
            return f", depois do encerramento da sprint em {fim_sprint.strftime(fmt)}"
        return ""

    if t["inicio"] and t["fim"]:
        dias = "1 dia" if t["dias"] == 1 else f"{t['dias']} dias"
        if t["dias"] == 0:
            dias = "menos de 1 dia"
        return (f"Tempo de desenvolvimento: {dias}, da entrada em desenvolvimento em "
                f"{t['inicio'].strftime(fmt)} a conclusao em {t['fim'].strftime(fmt)}"
                f"{apos(t['fim'])}, segundo o historico do card.")
    if t["inicio"]:
        return (f"Em desenvolvimento desde {t['inicio'].strftime(fmt)}, sem conclusao "
                f"registrada no historico do card.")
    if t["conclusao"]:
        return (f"O historico do card nao registra entrada em desenvolvimento, so a "
                f"conclusao em {t['conclusao'].strftime(fmt)}{apos(t['conclusao'])}: "
                f"tempo de desenvolvimento nao apurado.")
    return ("O historico do card nao registra entrada em desenvolvimento: "
            "tempo de desenvolvimento nao apurado.")


def _todos_os_comentarios(wi: dict) -> list[str]:
    linhas = []
    comentarios = sorted(wi.get("_comments") or [],
                         key=lambda c: str(c.get("createdDate", "")))
    for c in comentarios:
        texto = _texto_limpo(c)
        if not texto:
            continue
        quando = str(c.get("createdDate", ""))[:10]
        autor = (c.get("createdBy") or {}).get("displayName", "") \
            if isinstance(c.get("createdBy"), dict) else ""
        cabeca = " | ".join(x for x in (quando, autor) if x)
        texto = texto.replace("--", "- -")  # nao fechar o comentario html
        linhas.append(f"       [{cabeca}] {texto[:1500]}")
    return linhas


def _bloco_squad(wi: dict, fim_sprint=None) -> list[str]:
    titulo = _campo(wi, "System.Title", f"Card {wi['id']}")
    nome = (wi.get("_responsavel") or {}).get("nome") or "sem responsavel"
    cabeca = [ATIVIDADE.format(titulo=titulo), "",
              f"<!-- Card {wi['id']} | {_campo(wi, 'System.WorkItemType')} | "
              f"{_campo(wi, 'System.State')} | {nome}"]
    comentarios = _todos_os_comentarios(wi)
    if comentarios:
        cabeca.append(f"     Comentarios ({len(comentarios)}), do mais antigo ao mais recente:")
        cabeca += comentarios
    else:
        cabeca.append("     Nenhum comentario no card.")
    cabeca += _materia_prs(wi, fim_sprint)
    cabeca += ["-->", ""]

    if material_suficiente(wi):
        return cabeca + [f"Responsavel: {nome}.", "",
                         "O que foi feito, por que foi feito e o que ficou decidido, "
                         "a partir dos comentarios e dos PRs acima.", "",
                         frase_de_tempo(wi, fim_sprint), ""]
    # Sem comentario suficiente, o bloco fica so com o que o board prova.
    return cabeca + [f"Responsavel: {nome}.", "",
                     "Os comentarios e os PRs do card nao descrevem o andamento da "
                     "atividade. " + frase_de_tempo(wi, fim_sprint), ""]


def _secao_4_squad(cards: list[dict], fim_sprint=None) -> list[str]:
    por_grupo: dict[str, list[dict]] = {}
    dicas: dict[str, str] = {}
    for wi in cards:
        f = wi.get("_frente") or {}
        chave = f.get("chave", "sem-grupo")
        por_grupo.setdefault(chave, []).append(wi)
        dicas.setdefault(chave, f.get("dica", ""))

    linhas: list[str] = []
    ordem = sorted(por_grupo, key=lambda c: (-len(por_grupo[c]), c))
    for i, chave in enumerate(ordem, 1):
        nomes = sorted({(w.get("_responsavel") or {}).get("nome") or "sem responsavel"
                        for w in por_grupo[chave]})
        linhas += [f"### 4.{i} {FRENTE_INDEFINIDA}",
                   f"Responsavel: {', '.join(nomes)}", ""]
        if dicas.get(chave):
            linhas += [f"<!-- Agrupamento do board: {dicas[chave]}. Agrupa, mas nao "
                       "nomeia: de o nome da frente. -->", ""]
        for wi in por_grupo[chave]:
            linhas += _bloco_squad(wi, fim_sprint)
    return linhas


def _da_squad(items: list[dict], pessoas: list[str]) -> list[dict]:
    if not pessoas:
        return list(items)
    vistos, saida = set(), []
    for p in pessoas:
        for wi in filtrar_por_pessoa(items, p):
            if wi["id"] not in vistos:
                vistos.add(wi["id"])
                saida.append(wi)
    return saida


def rascunho_squad(snap: dict, pessoas: list[str]) -> str:
    """Rascunho unico da review da squad, com os cards de todas as `pessoas`.

    Sem `pessoas`, entram todos os cards da sprint.
    """
    board = snap["board"]
    entregues = _da_squad(board.get("concluidos", []) + board.get("aguardando_validacao", []),
                          pessoas)
    em_aberto = _da_squad(board.get("ativos", []) + board.get("outros", []), pessoas)
    nomes = sorted({(w.get("_responsavel") or {}).get("nome") or "" for w in
                    entregues + em_aberto} - {""})
    nao_achados = [p for p in pessoas if not _da_squad(
        entregues + em_aberto, [p])]

    sprint = str(snap.get("sprint", ""))
    inicio, fim = _periodo(snap)
    attrs = (board.get("iteration", {}) or {}).get("attributes", {}) or {}
    fim_sprint = _data(attrs.get("finishDate", "")) if attrs.get("finishDate") else None
    frontmatter, secoes = _fatiar(
        path("templates", "sprint-review.md").read_text(encoding="utf-8"))
    frontmatter = _preencher_frontmatter(frontmatter, {
        "sprint": sprint,
        "periodo": f"{inicio} a {fim}" if inicio and fim else "",
        "autor": ", ".join(nomes),
        "data": date.today().strftime(settings()["formato"]["data"]),
        "snapshot": snap.get("_arquivo", ""),
    })
    frontmatter = [f"squad: {snap.get('squad', '')}" if l.startswith("squad:") else l
                   for l in frontmatter]

    partes = ["\n".join(frontmatter)]
    for titulo, corpo in secoes:
        if titulo.startswith("## 3."):
            corpo = _secao_3(corpo, snap)
        if titulo.startswith("## 4."):
            corpo = [""] + _secao_4_squad(entregues, fim_sprint)
            if em_aberto:
                corpo += ["### Atividades nao concluidas na sprint", ""]
                for wi in em_aberto:
                    corpo += _bloco_squad(wi, fim_sprint)
        partes.append("\n".join(([titulo] if titulo else []) + corpo))

    texto = "\n".join(partes).rstrip() + "\n"
    for marcador, valor in (("{sprint}", sprint), ("{inicio}", inicio), ("{fim}", fim)):
        if valor:
            texto = texto.replace(marcador, valor)
    if nao_achados:
        texto += ("\n<!-- Pessoas sem nenhum card nesta sprint: "
                  + ", ".join(nao_achados) + ". Conferir o identificador. -->\n")
    return texto


def salvar_squad(texto: str, snap: dict) -> str:
    sprint = re.sub(r"[^A-Za-z0-9]+", "-", str(snap.get("sprint", "sprint"))).strip("-")
    destino = path("outputs", f"sprint-review-{sprint}-squad.md")
    destino.write_text(texto, encoding="utf-8")
    return str(destino)
