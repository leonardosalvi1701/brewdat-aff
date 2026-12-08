"""Montagem de url do Azure DevOps.

O time da squad se chama "Squad Revenue DI", com espacos, e o nome vai no
caminho da url. Interpolado cru, o resultado e um 404 generico, que se parece
com time inexistente e manda quem esta depurando para o lado errado.
"""
import pytest

from docsquad.connectors import DevOpsClient

ORG = "https://dev.azure.com/AMBEV-SA"
PROJETO = "AMBEV-ANALYTICS-DATA-CHAPTER-SALES"
TIME = "Squad Revenue DI"


@pytest.fixture
def client():
    return DevOpsClient(org_url=ORG, project=PROJETO, team=TIME, pat="fake")


def test_espaco_no_nome_do_time_e_codificado(client):
    assert client._team == "Squad%20Revenue%20DI"
    assert " " not in f"{client.org_url}/{client._project}/{client._team}"


def test_nome_cru_continua_disponivel_para_exibicao(client):
    """A url e codificada; o que aparece para a pessoa nao."""
    assert client.team == TIME


def test_barra_no_segmento_nao_inventa_caminho(client):
    """`safe=''` garante que um nome com barra nao vire dois segmentos de url."""
    c = DevOpsClient(org_url=ORG, project=PROJETO, team="A/B", pat="fake")
    assert c._team == "A%2FB"


def test_org_url_sem_barra_final():
    c = DevOpsClient(org_url=ORG + "/", project=PROJETO, team=TIME, pat="fake")
    assert c.org_url == ORG


def test_time_ausente_cai_para_o_projeto():
    c = DevOpsClient(org_url=ORG, project=PROJETO, team=None, pat="fake")
    assert c.team == PROJETO


def test_comentario_e_publicado_como_markdown(client, monkeypatch):
    """Sem `format=0` o DevOps grava HTML, e a tabela sai como texto corrido."""
    chamadas = []

    class Resposta:
        def raise_for_status(self):
            pass

        def json(self):
            return {"id": 1}

    def post(url, **kwargs):
        chamadas.append((url, kwargs))
        return Resposta()

    monkeypatch.setattr(client.s, "post", post)
    client.add_comment(123, "**Status:** ok")

    url, kwargs = chamadas[0]
    assert url.endswith("/workItems/123/comments")
    assert kwargs["json"] == {"text": "**Status:** ok"}
    assert kwargs["params"] == {"format": 0, "api-version": "7.2-preview.4"}


def test_descricao_de_card_novo_e_markdown(client, monkeypatch):
    enviados = []
    monkeypatch.setattr(client, "_patch", lambda url, body: enviados.append(body) or {})
    client.create_work_item("Bug", "Tema | acao", description="## Descricao")
    client.create_work_item("Bug", "Tema | acao")

    formato = {"op": "add", "path": "/multilineFieldsFormat/System.Description",
               "value": "Markdown"}
    assert formato in enviados[0]
    assert formato not in enviados[1]


def test_identidade_vem_da_conta_do_card(client, monkeypatch):
    """`connectionData` so responde em preview; sem isso vinha o email de contato."""
    def get(url, **params):
        assert url.endswith("/_apis/connectionData") and "preview" in params["api-version"]
        return {"authenticatedUser": {
            "id": "id-1", "providerDisplayName": "Ana Souza",
            "properties": {"Account": {"$value": "MAT123@x.com"}}}}
    monkeypatch.setattr(client, "_get", get)
    assert client.me() == {"id": "id-1", "nome": "Ana Souza", "email": "MAT123@x.com"}


@pytest.mark.parametrize("config, passa", [
    ({"devops_email": "mat123@x.com"}, True),
    ({"devops_email": "ana.souza@x.com", "devops_nome": "ana souza"}, True),
    ({"devops_email": "ana.souza@x.com"}, False),
    ({"devops_nome": "Ana"}, False),
    ({}, True),
])
def test_conta_de_outra_pessoa_continua_barrada(monkeypatch, config, passa):
    from docsquad.connectors import devops as mod
    monkeypatch.setattr(mod, "usuario", lambda campo: config.get(campo, ""))
    monkeypatch.setattr(DevOpsClient, "_ler_me", lambda _: {
        "id": "id-1", "nome": "Ana Souza", "email": "MAT123@x.com"})

    def criar():
        return DevOpsClient(org_url=ORG, project=PROJETO, team=TIME, pat="fake")
    if passa:
        criar()
    else:
        with pytest.raises(RuntimeError, match="MAT123@x.com"):
            criar()
