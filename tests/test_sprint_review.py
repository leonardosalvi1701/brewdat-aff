"""O rascunho da review nao pode afirmar nada que o snapshot nao diga.

Esses testes cobrem o compromisso do ADR-0009. Eles nao substituem
`test_gate.py`, que continua sendo a garantia estrutural do repo: aqui o pior
resultado possivel e um arquivo em `outputs/` mal montado, e nao uma escrita
externa indevida.
"""
import pytest

from docsquad import sprint_review as sr
from docsquad.connectors import FRENTE_INDEFINIDA, e_de, filtrar_por_pessoa, frente

EU = "leonardo.salvi@ab-inbev.com"
OUTRO = "nicolas.braga@ab-inbev.com"


def card(cid, titulo="Titulo", estado="Done", email=EU, nome="Leonardo Salvi",
         grupo="pai:99", commits=(), comments=(), **fields):
    return {
        "id": cid,
        "fields": {"System.Title": titulo, "System.WorkItemType": "Technical Story",
                   "System.State": estado,
                   "System.AssignedTo": {"displayName": nome, "uniqueName": email},
                   **fields},
        "_responsavel": {"nome": nome, "email": email},
        "_frente": {"chave": grupo, "dica": f"card pai de {grupo}"},
        "_commits": [{"sha": s, "message": m} for s, m in commits],
        "_comments": [{"text": c} for c in comments],
    }


def snapshot(concluidos=(), validacao=(), ativos=(), outros=(), commits_erro=None):
    return {"sprint": "S3-Q3-2026", "squad": "Revenue",
            "_arquivo": "knowledge/cards/snap.json", "commits_erro": commits_erro,
            "board": {"iteration": {"name": "S3-Q3-2026"},
                      "concluidos": list(concluidos),
                      "aguardando_validacao": list(validacao),
                      "ativos": list(ativos), "outros": list(outros)}}


# ---------- identidade ----------

def test_casa_por_email_e_por_nome():
    wi = card(1)
    assert e_de(wi, EU)
    assert e_de(wi, "leonardo salvi")      # nome, caixa diferente
    assert not e_de(wi, OUTRO)


def test_pessoa_vazia_nao_casa_com_ninguem():
    """Senao um `--de ''` traria o board inteiro como se fosse de uma pessoa."""
    assert filtrar_por_pessoa([card(1), card(2)], "") == []


def test_card_sem_responsavel_nao_vaza_para_ninguem():
    wi = card(1)
    wi["fields"]["System.AssignedTo"] = None
    assert not e_de(wi, EU)


# ---------- frente ----------

def test_card_pai_agrupa_mas_nao_nomeia():
    """O pai da squad e um OKR do trimestre. Ele agrupa bem e batiza mal."""
    wi = card(1, **{"System.Parent": 2613936})
    f = frente(wi, {2613936: "Ter ate 7% de NP no Q3-26"})
    assert f["chave"] == "pai:2613936"
    assert "Ter ate 7% de NP no Q3-26" in f["dica"]


def test_cards_do_mesmo_pai_caem_no_mesmo_grupo():
    a = frente(card(1, **{"System.Parent": 42}), {})
    b = frente(card(2, **{"System.Parent": 42}), {})
    assert a["chave"] == b["chave"]


def test_sem_pai_agrupa_pela_area():
    f = frente(card(1, **{"System.AreaPath": "AMBEV\\Squad Revenue"}))
    assert f["chave"] == "area:Squad Revenue"


def test_sem_pai_e_sem_area_ainda_tem_chave():
    assert frente(card(1))["chave"] == "sem-grupo"


def test_nenhuma_secao_e_batizada_pelo_board():
    """Nenhum titulo de frente sai do board: todos saem em branco, para nomear."""
    snap = snapshot(concluidos=[card(1, "A", grupo="pai:2613936")])
    texto = sr.rascunho(snap, EU)
    assert f"### 4.1 {FRENTE_INDEFINIDA}" in texto
    assert "card pai de pai:2613936" in texto   # a dica, em comentario


# ---------- o rascunho ----------

def test_so_traz_os_cards_da_pessoa():
    snap = snapshot(concluidos=[card(111, "Meu card"),
                                card(222, "Card do outro", email=OUTRO,
                                     nome="Nicolas Braga")])
    texto = sr.rascunho(snap, EU)
    assert "Meu card" in texto
    assert "Card do outro" not in texto
    assert "222" not in texto


def test_agrupa_por_frente_e_nao_por_estado():
    """Um card em validacao entra na frente dele, e nao numa secao de status."""
    snap = snapshot(concluidos=[card(1, "Card A", grupo="pai:10"),
                                card(2, "Card B", grupo="pai:20")],
                    validacao=[card(3, "Card C", estado="Waiting-QA",
                                    grupo="pai:10")])
    texto = sr.rascunho(snap, EU)
    grupo_maior = texto.split("### 4.1")[1].split("### 4.2")[0]
    assert "Card A" in grupo_maior and "Card C" in grupo_maior
    assert "Card B" not in grupo_maior


def test_nao_inventa_narrativa():
    """O bloco vem com o pedido, nunca com a resposta ja escrita."""
    snap = snapshot(concluidos=[card(1, "Evolucao das regras de contorno",
                                     commits=[("a3f9c21", "fix: regra de qmin")])])
    texto = sr.rascunho(snap, EU)
    assert "O que foi feito, por que foi feito e o que ficou decidido." in texto
    # o commit e materia-prima em comentario, nao afirmacao no corpo
    linha = next(l for l in texto.splitlines() if "a3f9c21" in l)
    assert linha.strip().startswith(("<!--", "a3f9c21"))
    assert "fix: regra de qmin" not in texto.split("<!--")[0]


def test_ausencia_de_commit_distingue_nao_coletado_de_inexistente():
    """A diferenca importa: uma e falta de credencial, a outra e falta de codigo."""
    sem_token = sr.rascunho(snapshot(concluidos=[card(1)],
                                     commits_erro="GITHUB_TOKEN ausente"), EU)
    assert "nao coletados neste snapshot" in sem_token
    assert "GITHUB_TOKEN ausente" in sem_token

    com_token = sr.rascunho(snapshot(concluidos=[card(1)]), EU)
    assert "nenhum commit referencia este card" in com_token


def test_card_em_aberto_nao_entra_como_entrega():
    snap = snapshot(concluidos=[card(1, "Entregue")],
                    ativos=[card(2, "Ainda andando", estado="Developing")])
    texto = sr.rascunho(snap, EU)
    assert "#### Entregue" in texto
    assert "#### Ainda andando" not in texto
    assert "Ainda andando" in texto  # aparece no lembrete do que ficou em aberto


def test_assina_com_o_nome_e_nao_com_o_email():
    texto = sr.rascunho(snapshot(concluidos=[card(1)]), EU)
    assert "autor: Leonardo Salvi" in texto
    assert "Responsavel: Leonardo Salvi" in texto


def test_estrutura_do_paper_sobrevive_a_um_rascunho_vazio():
    """Quem nao teve card na sprint recebe o padrao, e nao um arquivo quebrado."""
    texto = sr.rascunho(snapshot(), EU)
    for secao in ("## 1. Objetivo do paper", "## 2. Descricao da sprint",
                  "## 3. Metricas da sprint", "## 4. Atividades desenvolvidas",
                  "## 5. Reconhecimentos"):
        assert secao in texto


def test_salvar_nomeia_por_sprint_e_pessoa(tmp_path, monkeypatch):
    monkeypatch.setattr(sr, "path", lambda *p: tmp_path.joinpath(*p[1:]))
    snap = snapshot()
    destino = sr.salvar("conteudo", snap, EU)
    assert destino.endswith("sprint-review-S3-Q3-2026-leonardo-salvi.md")


# ---------- review da squad inteira ----------

LONGO = ("Foi concluida a migracao da DAG de features para o Monorepo, com o "
         "treino validado contra a versao anterior e sem divergencia nas metricas "
         "de erro. Proximo passo e publicar o predict em producao.")


@pytest.fixture
def processo(monkeypatch):
    """Estados de desenvolvimento e de saida, sem tocar a fixture do portao."""
    base = sr.settings()
    cfg = {**base, "devops": {**base["devops"],
                              "estados_desenvolvimento": ["Developing"],
                              "estados_concluidos": ["Done"],
                              "estados_validacao": ["Waiting-QA"]}}
    monkeypatch.setattr(sr, "settings", lambda: cfg)


def com_estados(wi, *transicoes):
    wi["_estados"] = [{"de": d, "para": p, "em": e} for d, p, e in transicoes]
    return wi


def test_card_sem_comentario_suficiente_fica_so_com_o_tempo(processo):
    wi = com_estados(card(1, comments=["ok"]),
                     ("Waiting-Development", "Developing", "2026-11-10T09:00:00Z"),
                     ("Developing", "Done", "2026-11-14T18:00:00Z"))
    texto = sr.rascunho_squad(snapshot(concluidos=[wi]), [])
    assert not sr.comentarios_suficientes(wi)
    assert "nao descrevem o andamento" in texto
    assert "4 dias" in texto
    assert "O que foi feito, por que foi feito" not in texto


def test_espera_intermediaria_conta_ate_a_conclusao(processo):
    wi = com_estados(card(1),
                     ("Waiting-Development", "Developing", "2026-11-09T09:00:00Z"),
                     ("Developing", "Waiting-QA", "2026-11-16T09:00:00Z"),
                     ("Waiting-QA", "Done", "2026-11-17T09:00:00Z"))
    assert sr.tempo_de_desenvolvimento(wi)["dias"] == 8


def test_conclusao_depois_do_encerramento_e_sinalizada(processo):
    from datetime import date
    wi = com_estados(card(1),
                     ("Waiting-Development", "Developing", "2026-11-16T09:00:00Z"),
                     ("Developing", "Done", "2026-11-26T09:00:00Z"))
    assert "depois do encerramento" in sr.frase_de_tempo(wi, date(2026, 11, 24))
    assert "depois do encerramento" not in sr.frase_de_tempo(wi, date(2026, 11, 30))


def test_card_com_comentario_suficiente_pede_narrativa_e_traz_todos(processo):
    wi = com_estados(card(1, comments=["primeiro registro", LONGO]),
                     ("Waiting-Development", "Developing", "2026-11-10T09:00:00Z"),
                     ("Developing", "Done", "2026-11-12T09:00:00Z"))
    texto = sr.rascunho_squad(snapshot(concluidos=[wi]), [])
    assert sr.comentarios_suficientes(wi)
    assert "primeiro registro" in texto and "Monorepo" in texto
    assert "2 dias" in texto


def test_tempo_nao_e_estimado_sem_historico():
    wi = card(1)
    assert sr.tempo_de_desenvolvimento(wi) is None
    assert "nao apurado" in sr.frase_de_tempo(wi)


def test_tempo_sem_entrada_em_desenvolvimento_nao_e_inventado(processo):
    wi = com_estados(card(1), ("In-Refinement", "Done", "2026-11-12T09:00:00Z"))
    assert sr.tempo_de_desenvolvimento(wi)["dias"] is None


def test_squad_junta_varias_pessoas_num_documento():
    a, b = card(1, titulo="Atividade A"), card(2, titulo="Atividade B",
                                               email=OUTRO, nome="Nicolas Braga")
    c = card(3, titulo="Atividade C", email="x@y", nome="Fora da Squad")
    texto = sr.rascunho_squad(snapshot(concluidos=[a, b, c]), [EU, OUTRO, "ninguem@z"])
    assert "Atividade A" in texto and "Atividade B" in texto
    assert "Atividade C" not in texto
    assert "ninguem@z" in texto  # pessoa sem card fica sinalizada



# ---------- evidencia de codigo ----------

from docsquad import evidencias as ev


def com_comentario_link(cid, texto):
    wi = card(cid)
    wi["_comments"] = [{"text": texto, "createdDate": "2026-11-18T10:00:00Z"}]
    return wi


def test_extrai_pr_e_notebook_sem_repetir():
    wi = com_comentario_link(1, "PR https://github.com/BrewDat/brewtiful/pull/40023 "
                                "e de novo https://github.com/BrewDat/brewtiful/pull/40023/changes")
    wi["fields"]["System.Description"] = (
        'Notebook: <a href="https://adb-1.5.azuredatabricks.net/editor/notebooks/94?o=1#command/6">x</a>')
    achados = ev.links(wi)
    assert [(p["repo"], p["numero"]) for p in achados["prs"]] == [("BrewDat/brewtiful", 40023)]
    assert achados["notebooks"][0]["object_id"] == "94"
    assert achados["notebooks"][0]["citado_em"] == "descricao"


def pr_lido(citado_em="comentario de 2026-11-18", merge="2026-11-26T10:00:00Z"):
    return {"repo": "BrewDat/brewtiful", "numero": 1, "citado_em": citado_em,
            "titulo": "Ajuste", "autor": "x", "estado": "closed",
            "mergeado": bool(merge), "mergeado_em": merge, "descricao": "",
            "adicoes": 1, "remocoes": 0,
            "arquivos": [{"arquivo": "a.py", "adicoes": 1, "remocoes": 0}]}


def test_pr_citado_em_comentario_vira_material():
    wi = card(1, comments=["link"])
    wi["_prs"] = [pr_lido()]
    assert not sr.comentarios_suficientes(wi)
    assert sr.material_suficiente(wi)


def test_pr_da_descricao_e_referencia_e_nao_material():
    wi = card(1)
    wi["_prs"] = [pr_lido(citado_em="descricao")]
    assert not sr.material_suficiente(wi)
    assert "referencia do refinamento" in "\n".join(sr._materia_prs(wi))


def test_pr_nao_lido_nao_vira_material():
    wi = card(1)
    wi["_prs"] = [dict(pr_lido(), erro="404")]
    assert not sr.material_suficiente(wi)


def test_merge_depois_do_encerramento_e_marcado():
    from datetime import date
    wi = card(1)
    wi["_prs"] = [pr_lido()]
    assert "depois do encerramento" in "\n".join(sr._materia_prs(wi, date(2026, 11, 24)))


def test_notebook_sem_perfil_fica_registrado_e_nao_lido():
    wi = card(1)
    wi["fields"]["System.Description"] = "https://adb-1.5.azuredatabricks.net/editor/notebooks/94"
    [nb] = ev.ler_notebooks(wi, None)
    assert "perfil-databricks" in nb["erro"]


def test_resumo_pr_respeita_o_teto_do_diff():
    arquivos = [{"filename": f"f{i}.py", "status": "modified", "additions": 1,
                 "deletions": 0, "patch": "x" * 5000} for i in range(10)]
    r = ev.resumo_pr({"title": "t", "body": "b"}, arquivos, [])
    assert sum(len(a["patch"]) for a in r["arquivos"]) < ev.MAX_PATCH_PR + 2000



# ---------- PR candidato ----------

class GitHubFalso:
    def __init__(self):
        self.consultas = []

    def buscar_codigo(self, q):
        self.consultas.append(q)
        return ["src/x/visits/dataset/br_visits_kpis/br_visits_kpis_metadata.yaml",
                "src/x/visits/dag/visits_dag.yaml"]

    def commits_no_caminho(self, repo, caminho, desde, ate):
        return [{"sha": "abc"}]

    def prs_do_commit(self, repo, sha):
        return [39296]

    def buscar_prs(self, q):
        self.consultas.append(q)
        return [39296]

    def pull(self, repo, n):
        return {"titulo": "Visits Kpis Small Files Fix", "autor": "a",
                "mergeado": True, "mergeado_em": "2026-11-25T17:00:00Z", "arquivos": []}


def card_small_files():
    wi = com_estados(card(1, titulo="Small Files | Visits KPIs"),
                     ("Waiting-Development", "Developing", "2026-11-12T09:00:00Z"),
                     ("Developing", "Done", "2026-11-25T09:00:00Z"))
    wi["fields"]["System.Description"] = (
        "Tabela : brewdat_uc_saz_prod.gld_saz_sales_frontline_on_visits_kpis.br_visits_kpis")
    return wi


def test_tabela_citada_vira_nome_curto():
    assert ev.tabelas_citadas(card_small_files()) == ["br_visits_kpis"]


def test_candidato_junta_os_dois_motivos_e_nao_e_material():
    wi = card_small_files()
    gh = GitHubFalso()
    ev.enriquecer([wi], github=gh, repos_referencia=["BrewDat/brewtiful"])
    [c] = wi["_prs_candidatos"]
    assert c["numero"] == 39296 and not c["confirmado"]
    assert len(c["motivos"]) == 2
    assert any("2026-11-09..2026-11-28" in q for q in gh.consultas)  # janela com margem
    assert not sr.material_suficiente(wi)
    assert "NAO citado no card" in "\n".join(sr._materia_prs(wi))


def test_card_com_pr_citado_nao_busca_candidato():
    wi = card_small_files()
    wi["_comments"] = [{"text": "https://github.com/BrewDat/brewtiful/pull/1",
                        "createdDate": "2026-11-20"}]
    gh = GitHubFalso()
    ev.enriquecer([wi], github=gh, repos_referencia=["BrewDat/brewtiful"])
    assert wi["_prs_candidatos"] == [] and gh.consultas == []


def test_sem_janela_nao_busca():
    assert ev.janela(card(1), None, None) is None


def test_pasta_da_dag_nao_entra_so_a_do_dataset():
    wi = card_small_files()
    gh = GitHubFalso()
    pastas = []
    original = gh.commits_no_caminho
    gh.commits_no_caminho = lambda r, c, d, a: pastas.append(c) or original(r, c, d, a)
    ev.enriquecer([wi], github=gh, repos_referencia=["BrewDat/brewtiful"])
    assert pastas == ["src/x/visits/dataset/br_visits_kpis"]


def test_card_que_nunca_comecou_nao_busca():
    wi = com_estados(card_small_files(), ("In-Refinement", "Waiting-Development",
                                          "2026-11-11T09:00:00Z"))
    wi["_estados"] = wi["_estados"][-1:]
    assert ev.janela(wi, None, None) is None


def test_pr_citado_por_outro_card_nao_vira_candidato():
    outro = card(2)
    outro["_comments"] = [{"text": "https://github.com/BrewDat/brewtiful/pull/39296",
                           "createdDate": "2026-11-20"}]
    wi = card_small_files()
    ev.enriquecer([outro, wi], github=GitHubFalso(), repos_referencia=["BrewDat/brewtiful"])
    assert wi["_prs_candidatos"] == []


def test_titulo_de_um_trecho_nao_busca_por_titulo():
    wi = com_estados(card(1, titulo="Kpi Dev"),
                     ("To Do", "Done", "2026-11-17T09:00:00Z"))
    gh = GitHubFalso()
    ev.enriquecer([wi], github=gh, repos_referencia=["BrewDat/brewtiful"])
    assert not any("is:pr" in q for q in gh.consultas)


def test_titulo_de_duas_palavras_soltas_nao_busca_por_titulo():
    wi = com_estados(card(1, titulo="Quality | Geral"),
                     ("Waiting-Development", "Developing", "2026-11-24T09:00:00Z"))
    gh = GitHubFalso()
    ev.enriquecer([wi], github=gh, repos_referencia=["BrewDat/brewtiful"])
    assert not any("is:pr" in q for q in gh.consultas)



# ---------- outros artefatos do Databricks ----------

def test_classifica_pasta_e_experimento_sem_confundir_com_notebook():
    wi = card(1)
    wi["_comments"] = [{"createdDate": "2026-11-30", "text":
        "nb https://adb-1.5.azuredatabricks.net/editor/notebooks/42?o=1 "
        "exp https://adb-1.5.azuredatabricks.net/ml/experiments/77/runs?o=1&x=2 "
        "pasta https://adb-1.5.azuredatabricks.net/browse/folders/99?o=1"}]
    achados = ev.links(wi)
    assert [n["object_id"] for n in achados["notebooks"]] == ["42"]
    assert sorted((d["tipo"], d["id"]) for d in achados["databricks"]) == [
        ("experimento", "77"), ("pasta", "99")]


def test_sem_perfil_artefato_fica_registrado_e_nao_lido():
    wi = card(1)
    wi["_comments"] = [{"createdDate": "2026-11-30",
                        "text": "https://adb-1.5.azuredatabricks.net/ml/experiments/77/runs"}]
    [d] = ev.ler_databricks(wi, None)
    assert "perfil-databricks" in d["erro"]
