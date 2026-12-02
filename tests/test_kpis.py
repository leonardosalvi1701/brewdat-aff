"""Metricas da sprint: as definicoes do ADR-0021, sem rede."""
from datetime import date

import pytest

from docsquad import kpis as K


@pytest.fixture(autouse=True)
def processo(monkeypatch):
    base = K.settings()
    cfg = {**base, "devops": {**base["devops"], "estados_concluidos": ["Done"],
                              "estados_desenvolvimento": ["Developing"]}}
    monkeypatch.setattr(K, "settings", lambda: cfg)


def c(tipo="Technical Story", criado="2026-11-01", effort=2.0, inicio=None, *estados):
    return {"tipo": tipo, "criado_em": date.fromisoformat(criado), "effort": effort,
            "effort_inicio": effort if inicio is None else inicio,
            "estados": [{"de": "", "para": p, "em": e} for p, e in estados]}


INI, FIM = date(2026, 11, 17), date(2026, 11, 30)


def test_planejado_e_o_escopo_do_primeiro_dia_e_taxa_so_do_planejado():
    cards = {1: c("Technical Story", "2026-11-01", 2.0, None,
                  ("Developing", "2026-11-18"), ("Done", "2026-11-20")),
             2: c("Technical Story", "2026-11-01", 2.0, None, ("Developing", "2026-11-18")),
             3: c("Technical Story", "2026-11-20", 3.0, None,
                  ("Developing", "2026-11-21"), ("Done", "2026-11-22"))}
    k = K.calcular(cards, {1, 2}, INI, FIM)
    assert k["planejados"] == {"cards": 2, "effort": 4.0}
    assert k["entregues"]["effort"] == 5.0 and k["entregues"]["do_planejado"] == 2.0
    assert k["taxa_entrega"] == 0.5


def test_corte_e_o_primeiro_dia_util_depois_do_fim():
    assert K.corte_de(date(2026, 11, 24)) == date(2026, 11, 25)  # terca -> quarta
    assert K.corte_de(date(2026, 11, 27)) == date(2026, 11, 30)  # sexta -> segunda
    assert K.corte_de(date(2026, 11, 28)) == date(2026, 11, 30)  # sabado -> segunda


def test_done_no_dia_do_corte_conta_e_depois_nao():
    no_corte = {1: c("Bug", "2026-11-18", 1.0, None, ("Developing", "2026-11-18"),
                     ("Done", "2026-12-01"))}
    k = K.calcular(no_corte, {1}, INI, FIM)  # FIM 30/11, segunda: corte 01/12
    assert k["entregues"]["cards"] == 1 and k["bugs_resolvidos"] == 1
    depois = {1: c("Bug", "2026-11-18", 1.0, None, ("Developing", "2026-11-18"),
                   ("Done", "2026-12-02"))}
    k = K.calcular(depois, {1}, INI, FIM)
    assert k["entregues"]["cards"] == 0 and k["bugs_resolvidos"] == 0
    assert k["bugs_encontrados"] == 1


def test_reaberto_antes_do_fim_nao_e_entregue():
    cards = {1: c("Technical Story", "2026-11-01", 1.0, None, ("Developing", "2026-11-18"),
                  ("Done", "2026-11-20"), ("Developing", "2026-12-01"))}
    assert K.calcular(cards, {1}, INI, FIM)["entregues"]["cards"] == 0


def test_task_e_cancelado_ficam_fora():
    cards = {1: c("Task", "2026-11-01", None, None, ("Done", "2026-11-20")),
             2: c("Technical Story", "2026-11-01", 2.0, None, ("Canceled", "2026-11-25"))}
    k = K.calcular(cards, {1, 2}, INI, FIM)
    assert k["planejados"]["cards"] == 0 and k["cancelados"] == [2] and k["tasks_fora"] == 1


def test_planejado_usa_o_effort_do_primeiro_dia():
    cards = {1: c("Technical Story", "2026-11-01", 5.0, 2.0, ("Developing", "2026-11-18"),
                  ("Done", "2026-11-20"))}
    k = K.calcular(cards, {1}, INI, FIM)
    assert k["planejados"]["effort"] == 2.0 and k["entregues"]["effort"] == 5.0


def test_lead_e_cycle_time():
    cards = {1: c("Technical Story", "2026-11-10", 1.0, None, ("Developing", "2026-11-18"),
                  ("Done", "2026-11-20"))}
    k = K.calcular(cards, {1}, INI, FIM)
    assert k["lead_time_medio_dias"] == 10 and k["cycle_time_medio_dias"] == 2


def test_tabela_vazia_quando_nao_ha_valor():
    k = K.calcular({}, set(), INI, FIM) | {"lido_em": "2026-12-02T00:00:00+00:00"}
    linhas = K.tabela(k)
    assert "| 6 | Lead time medio |  |" in linhas[7]


def test_effort_com_duas_casas_nao_e_arredondado():
    assert K._num(8.25) == "8,25" and K._num(56.0) == "56" and K._num(15.2) == "15,2"
