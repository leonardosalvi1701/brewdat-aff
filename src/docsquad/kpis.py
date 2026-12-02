"""Metricas da sprint, para a secao 3 da sprint review.

As definicoes foram escolhidas pela pessoa em 02/12/2026 e estao no ADR-0021:

- planejado e o escopo do primeiro dia da sprint, lido do board como estava
  naquele dia (WIQL com ASOF), com o Effort daquele dia. Inclui o que depois
  saiu da sprint;
- entregue e o que estava em estado concluido no fim do primeiro dia util
  depois do ultimo dia da sprint (o corte), pelo historico de estados. As
  squads arrumam o board no dia seguinte ao fim; o que concluiu depois do
  corte nao conta. Dia util aqui e segunda a sexta: feriado nao e
  descontado;
- a unidade e o campo Effort: nenhuma squad lida ate aqui preenche Story
  Points. Card sem Effort fica fora da soma, e a contagem dele vai para a
  observacao;
- Task e subtarefa: o esforco fica no card pai, entao Task nao entra em
  nenhuma metrica;
- card cancelado ate o fim da sprint saiu do escopo, e nao deixou de ser
  entregue: sai do planejado, e a contagem vai para a observacao.

Tudo aqui e leitura. O calculo e separado da coleta para dar para refazer
sobre um snapshot ja salvo.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from statistics import mean

from .config import settings
from .connectors import transicoes

EFFORT = "Microsoft.VSTS.Scheduling.Effort"
CAMPOS = ["System.Id", "System.WorkItemType", "System.Title", "System.CreatedDate",
          "System.IterationPath", EFFORT]
FORA = {"Task"}
ESTADOS_DEV_PADRAO = ["Developing", "In Progress"]
ESTADOS_CANCELADOS_PADRAO = ["Canceled", "Cancelled", "Removed"]


def _dia(valor) -> date | None:
    try:
        return date.fromisoformat(str(valor)[:10])
    except ValueError:
        return None


def _primeira(estados: list[dict], alvo: set, depois: date | None = None) -> date | None:
    for t in sorted(estados, key=lambda t: t.get("em", "")):
        d = _dia(t.get("em"))
        if t["para"] in alvo and d and (depois is None or d >= depois):
            return d
    return None


def _concluido_em(estados: list[dict], concluidos: set, ate: date) -> date | None:
    """Data da conclusao valida no fechamento: ultima entrada em concluido ate
    `ate`, desde que o card nao tenha saido de concluido antes de `ate`."""
    ultimo = None
    for t in sorted(estados, key=lambda t: t.get("em", "")):
        d = _dia(t.get("em"))
        if not d or d > ate:
            break
        ultimo = d if t["para"] in concluidos else None
    return ultimo


def corte_de(fim: date) -> date:
    """Primeiro dia util (segunda a sexta) depois do ultimo dia da sprint."""
    d = fim + timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def _estado_em(estados: list[dict], ate: date) -> str | None:
    ultimo = None
    for t in sorted(estados, key=lambda t: t.get("em", "")):
        d = _dia(t.get("em"))
        if not d or d > ate:
            break
        ultimo = t["para"]
    return ultimo


def calcular(cards: dict[int, dict], planejados: set[int], inicio: date, fim: date,
             corte: date | None = None) -> dict:
    """`cards`: id -> {tipo, criado_em, effort, effort_inicio, estados}.

    `corte`: ate quando a conclusao conta. Vazio = `corte_de(fim)`.

    `planejados`: ids no escopo do primeiro dia. O resto de `cards` e o que
    entrou depois.
    """
    corte = corte or corte_de(fim)
    cfg = settings()["devops"]
    concluidos = set(cfg.get("estados_concluidos") or ["Done"])
    dev = set(cfg.get("estados_desenvolvimento", ESTADOS_DEV_PADRAO))

    cancelados_est = set(cfg.get("estados_cancelados", ESTADOS_CANCELADOS_PADRAO))
    cancelados = sorted(i for i, c in cards.items() if c["tipo"] not in FORA
                        and _estado_em(c["estados"], corte) in cancelados_est)
    validos = {i: c for i, c in cards.items()
               if c["tipo"] not in FORA and i not in cancelados}
    entregue_em = {i: _concluido_em(c["estados"], concluidos, corte)
                   for i, c in validos.items()}

    def soma(ids, chave):
        return round(sum(validos[i][chave] or 0 for i in ids), 2)

    plan = [i for i in validos if i in planejados]
    nao_plan = [i for i in validos if i not in planejados]
    plan_entregue = [i for i in plan if entregue_em[i]]
    nao_plan_entregue = [i for i in nao_plan if entregue_em[i]]
    sem_effort = sorted(i for i in validos if validos[i]["effort"] is None)

    sp_plan = soma(plan, "effort_inicio")
    sp_entregue_plan = soma(plan_entregue, "effort")
    sp_entregue_total = round(sp_entregue_plan + soma(nao_plan_entregue, "effort"), 2)

    bugs = {i: c for i, c in validos.items() if c["tipo"] == "Bug"}
    bugs_encontrados = [i for i, c in bugs.items()
                        if c["criado_em"] and inicio <= c["criado_em"] <= fim]
    bugs_resolvidos = [i for i in bugs if entregue_em[i] and entregue_em[i] >= inicio]

    no_periodo = [i for i, d in entregue_em.items() if d and d >= inicio]
    lead = [(entregue_em[i] - validos[i]["criado_em"]).days for i in no_periodo
            if validos[i]["criado_em"]]
    ciclo = []
    for i in no_periodo:
        ini = _primeira(validos[i]["estados"], dev)
        if ini and ini <= entregue_em[i]:
            ciclo.append((entregue_em[i] - ini).days)

    return {
        "definicoes": "ADR-0021",
        "inicio": inicio.isoformat(), "fim": fim.isoformat(), "corte": corte.isoformat(),
        "cards_considerados": len(validos),
        "tasks_fora": sum(1 for c in cards.values() if c["tipo"] in FORA),
        "cancelados": cancelados,
        "planejados": {"cards": len(plan), "effort": sp_plan},
        "nao_planejados": {"cards": len(nao_plan), "effort": soma(nao_plan, "effort")},
        "entregues": {"cards": len(plan_entregue) + len(nao_plan_entregue),
                      "effort": sp_entregue_total,
                      "do_planejado": sp_entregue_plan,
                      "do_nao_planejado": round(sp_entregue_total - sp_entregue_plan, 2)},
        "taxa_entrega": round(sp_entregue_plan / sp_plan, 4) if sp_plan else None,
        "planejados_nao_entregues": len(plan) - len(plan_entregue),
        "sem_effort": sem_effort,
        "bugs_encontrados": len(bugs_encontrados),
        "bugs_resolvidos": len(bugs_resolvidos),
        "lead_time_medio_dias": round(mean(lead), 1) if lead else None,
        "lead_time_n": len(lead),
        "cycle_time_medio_dias": round(mean(ciclo), 1) if ciclo else None,
        "cycle_time_n": len(ciclo),
    }


def coletar(snap: dict, devops) -> dict:
    """Le do board o que o calculo precisa e devolve as metricas."""
    it = snap["board"]["iteration"]
    attrs = it.get("attributes") or {}
    inicio, fim = _dia(attrs.get("startDate")), _dia(attrs.get("finishDate"))
    if not (inicio and fim and it.get("path")):
        raise RuntimeError("Snapshot sem datas ou caminho da iteracao.")

    # Fim do primeiro dia: o que entrou no planning do dia 1 conta como planejado.
    corte = f"{inicio.isoformat()}T23:59:59Z"
    planejados = set(devops.ids_na_iteracao_em(it["path"], corte))
    b = snap["board"]
    atuais = {w["id"] for g in ("concluidos", "aguardando_validacao", "ativos", "outros")
              for w in b[g]}
    todos = sorted(planejados | atuais)

    hoje = {w["id"]: w for w in devops.work_items(todos, fields=CAMPOS)}
    no_inicio = {w["id"]: w for w in devops.work_items(sorted(planejados), fields=CAMPOS,
                                                       as_of=corte)} if planejados else {}
    estados_snap = {w["id"]: w.get("_estados") for g in ("concluidos", "aguardando_validacao",
                                                         "ativos", "outros") for w in b[g]}
    cards = {}
    for i in todos:
        f = (hoje.get(i) or {}).get("fields", {})
        estados = estados_snap.get(i)
        if estados is None:
            estados = transicoes(devops.updates(i))
        cards[i] = {"tipo": f.get("System.WorkItemType", ""),
                    "criado_em": _dia(f.get("System.CreatedDate")),
                    "effort": f.get(EFFORT),
                    "effort_inicio": ((no_inicio.get(i) or {}).get("fields", {}).get(EFFORT)
                                      if i in planejados else None),
                    "estados": estados}
    saida = calcular(cards, planejados, inicio, fim)
    saida["lido_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saida["sairam_da_sprint"] = sorted(planejados - atuais)
    return saida


def _num(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        # Effort vem com ate duas casas (0,25): nao arredondar para uma.
        return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return str(v)


def _dias(v) -> str:
    return "" if v is None else f"{_num(v)} dias"


def tabela(k: dict) -> list[str]:
    """Linhas da tabela da secao 3, com a fonte em cada observacao."""
    fmt = settings()["formato"]["data"]
    lido = _dia(k["lido_em"]).strftime(fmt)
    ini = _dia(k["inicio"]).strftime(fmt)
    fim = _dia(k["fim"]).strftime(fmt)
    corte = _dia(k.get("corte") or k["fim"]).strftime(fmt)
    ate = f"{corte}, primeiro dia util depois do fim da sprint"
    fonte = f"Effort no Azure DevOps, lido em {lido}"
    p, e = k["planejados"], k["entregues"]
    sem = f"; {len(k['sem_effort'])} card(s) sem Effort fora da soma" if k["sem_effort"] else ""
    canc = (f"; {len(k['cancelados'])} card(s) cancelado(s) fora do escopo"
            if k.get("cancelados") else "")
    taxa = "" if k["taxa_entrega"] is None else f"{k['taxa_entrega'] * 100:.0f}%"
    return [
        "| # | KPI | Valor da sprint | Observacao |",
        "|---|---|---|---|",
        f"| 1 | Story Points planejados | {_num(p['effort'])} | Effort dos {p['cards']} cards "
        f"na sprint em {ini}, como estava naquele dia; {k['nao_planejados']['cards']} cards "
        f"({_num(k['nao_planejados']['effort'])}) entraram depois{canc}{sem}. {fonte} |",
        f"| 2 | Story Points entregues | {_num(e['effort'])} | Effort dos {e['cards']} cards em "
        f"Done ate {ate}: {_num(e['do_planejado'])} do planejado e "
        f"{_num(e['do_nao_planejado'])} do que entrou depois. {fonte} |",
        f"| 3 | Taxa de entrega planejado (%) | {taxa} | Effort entregue do planejado sobre o "
        f"planejado; {k['planejados_nao_entregues']} cards planejados nao chegaram a Done "
        f"ate {corte} |",
        f"| 4 | Bugs encontrados | {k['bugs_encontrados']} | Bugs da sprint criados entre "
        f"{ini} e {fim} |",
        f"| 5 | Bugs resolvidos | {k['bugs_resolvidos']} | Bugs da sprint em Done entre "
        f"{ini} e {corte} |",
        f"| 6 | Lead time medio | {_dias(k['lead_time_medio_dias'])} | Da criacao do card a "
        f"Done, media de {k['lead_time_n']} cards concluidos ate {corte} |",
        f"| 7 | Cycle time medio | {_dias(k['cycle_time_medio_dias'])} | Da entrada em "
        f"desenvolvimento a Done, media de {k['cycle_time_n']} cards concluidos ate {corte} |",
    ]
