"""Separacao entre a ferramenta e o que e de cada squad (ADR-0020).

O que se garante: ninguem le o board de outro time por engano, e nenhuma squad
afrouxa pela configuracao dela o que e comum a todas.
"""
import shutil
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from docsquad import collect, config, diagnostico as diag
from docsquad.cli import app

RAIZ = Path(__file__).resolve().parents[1]
COMUM = {"gate": {"exigir_aprovacao": True}, "formato": {"data": "%d/%m/%Y"}}


def squad_yaml(nome="X", **devops):
    return {"squad": {"nome": nome},
            "devops": {"estados_concluidos": ["Done"], **devops}}


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Repo vazio, com a configuracao comum. Devolve quem cadastra squad nele."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.delenv("DOCSQUAD_SETTINGS")
    monkeypatch.delenv("AFF_SQUAD", raising=False)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "settings.yaml").write_text(yaml.safe_dump(COMUM))

    def cadastrar(pasta, conteudo=None):
        destino = tmp_path / "squads" / pasta
        destino.mkdir(parents=True)
        (destino / "settings.yaml").write_text(yaml.safe_dump(conteudo or squad_yaml(pasta)))
    return cadastrar


# ---------- qual squad ----------

def test_squad_unica_dispensa_escolha_e_o_modelo_nao_conta(repo):
    repo("revenue")
    repo("_modelo")
    assert config.squad_ativa() == "revenue"


def test_com_duas_squads_exige_escolha(repo, monkeypatch):
    repo("a")
    repo("b")
    with pytest.raises(RuntimeError, match="AFF_SQUAD.*a, b"):
        config.settings()
    monkeypatch.setenv("AFF_SQUAD", "b")
    assert config.settings()["squad"]["nome"] == "b"
    monkeypatch.setenv("AFF_SQUAD", "a")
    assert config.settings()["squad"]["nome"] == "a"


@pytest.mark.parametrize("nome", ["nao-existe", "_modelo", "../config"])
def test_squad_invalida_falha_em_vez_de_cair_em_outra(repo, monkeypatch, nome):
    repo("revenue")
    repo("_modelo")
    monkeypatch.setenv("AFF_SQUAD", nome)
    with pytest.raises(RuntimeError, match="nao existe em squads/"):
        config.settings()


def test_snapshot_de_uma_squad_nao_aparece_na_outra(repo, monkeypatch):
    repo("a")
    repo("b")
    monkeypatch.setenv("AFF_SQUAD", "a")
    collect.save({"sprint": "S1", "gerado_em": "2026-12-07T00:00:00"})
    assert collect.carregar()["sprint"] == "S1"
    monkeypatch.setenv("AFF_SQUAD", "b")
    with pytest.raises(FileNotFoundError, match="squads/b/"):
        collect.carregar()


def test_snapshot_mais_recente_e_pela_coleta_e_nao_pelo_nome_da_sprint(repo):
    repo("a")
    collect.save({"sprint": "S5-Q3-26", "gerado_em": "2026-10-13T13:06:59+00:00"})
    collect.save({"sprint": "S4-Q4-26", "gerado_em": "2026-12-07T09:00:00+00:00"})
    assert collect.carregar()["sprint"] == "S4-Q4-26"
    collect.save({"sprint": "S1-Q1-27", "gerado_em": "2026-12-07T10:00:00+00:00"})
    assert collect.carregar()["sprint"] == "S1-Q1-27"


# ---------- o que a squad nao decide ----------

def test_squad_nao_redefine_a_politica_comum(repo):
    repo("x", {**squad_yaml(), "gate": {"exigir_aprovacao": False}})
    with pytest.raises(RuntimeError, match="redefine gate"):
        config.settings()


def test_nenhuma_squad_permite_fechar_card(repo):
    repo("x", squad_yaml(transicoes_permitidas=[["Developing", "Done"]]))
    with pytest.raises(RuntimeError, match="fecha card"):
        config.settings()


def test_transicao_sem_estado_concluido_declarado_e_recusada(repo):
    """Sem saber o que e concluido, a regra acima passaria calada."""
    repo("x", squad_yaml(estados_concluidos=[], transicoes_permitidas=[["A", "Done"]]))
    with pytest.raises(RuntimeError, match="estados_concluidos"):
        config.settings()


def test_squad_nao_guarda_identidade_de_ninguem(repo):
    """O settings da squad e versionado, e as outras squads tambem leem."""
    repo("x", {**squad_yaml(), "usuarios": {"azure": "a@x.com"}})
    with pytest.raises(RuntimeError, match="usuarios.local.yaml"):
        config.settings()


def test_identidade_local_entra_sem_mexer_no_resto(repo, tmp_path, monkeypatch):
    """So `usuarios` e lido do arquivo local: ele nao serve para afrouxar o portao."""
    monkeypatch.delenv("DOCSQUAD_USUARIOS", raising=False)
    repo("x")
    (tmp_path / "config" / "usuarios.local.yaml").write_text(yaml.safe_dump(
        {"usuarios": {"azure": "a@x.com"}, "gate": {"exigir_aprovacao": False}}))
    cfg = config.settings()
    assert cfg["usuarios"] == {"azure": "a@x.com"}
    assert cfg["gate"] == COMUM["gate"]
    assert cfg["squad"]["nome"] == "x"


# ---------- arquivos do repo ----------

def test_squads_do_repo_carregam(monkeypatch):
    monkeypatch.delenv("DOCSQUAD_SETTINGS")
    for nome in config.squads():
        monkeypatch.setenv("AFF_SQUAD", nome)
        cfg = config.settings()
        assert {"squad", "devops", "github", "databricks", "gate", "formato"} <= set(cfg)
        assert "termos" in config.glossario()
        assert [a.nivel for a in diag.checar_squad(cfg)] == [diag.OK]


def test_modelo_copiado_carrega_e_aponta_o_que_falta(repo, tmp_path, monkeypatch):
    shutil.copytree(RAIZ / "squads" / "_modelo", tmp_path / "squads" / "nova")
    monkeypatch.setenv("AFF_SQUAD", "nova")
    achado, = diag.checar_squad(config.settings())
    assert achado.nivel == diag.FALHA
    for campo in ("squad.nome", "devops.project", "devops.tipos", "databricks.host"):
        assert campo in achado.texto


def test_comando_squad_mostra_a_pasta(repo):
    repo("revenue")
    saida = CliRunner().invoke(app, ["squad"])
    assert saida.exit_code == 0
    assert "squads/revenue/" in saida.output


def test_indices_de_decisao_nao_repetem_id():
    ids = [d["id"] for indice in [RAIZ / "decisions" / "_index.yaml",
                                  *(RAIZ / "squads").glob("*/decisions/_index.yaml")]
           for d in yaml.safe_load(indice.read_text(encoding="utf-8"))["decisoes"]]
    assert len(ids) == len(set(ids))
