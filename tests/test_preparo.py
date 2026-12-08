"""Setup: reaproveita conta e perfil que ja existem, e nunca decide pela pessoa."""
import pytest

from docsquad import auth, config, preparo

HOST = "https://adb-1.azuredatabricks.net"
SSO = {"host": HOST, "tipo": "databricks-cli"}
OUTRO_HOST = {"host": "https://adb-2.azuredatabricks.net", "tipo": "databricks-cli"}
AZCLI = {"host": HOST, "tipo": "azure-cli"}
MODELO = '''# comentario que fica
usuarios:
  azure: "PREENCHER_EMAIL" # exemplo
  databricks: "eu@x.com"
  devops_email: "eu@x.com"
'''


@pytest.fixture
def local(tmp_path, monkeypatch):
    arquivo = tmp_path / "usuarios.local.yaml"
    arquivo.write_text(MODELO, encoding="utf-8")
    monkeypatch.setenv("DOCSQUAD_USUARIOS", str(arquivo))
    config._load_yaml.cache_clear()
    yield arquivo
    config._load_yaml.cache_clear()


@pytest.fixture
def cenario(local, monkeypatch):
    def montar(perfis, sessoes=None, resposta=None):
        monkeypatch.setattr(auth, "ler_perfis", lambda: perfis)
        monkeypatch.setattr(preparo, "sessao", lambda cli, p: (sessoes or {}).get(p))
        monkeypatch.setattr(preparo, "perguntar", lambda _: resposta)
    return montar


def escolher(pedido=""):
    return preparo.escolher_perfil(HOST, "revenue", pedido)


# ---------- perfil ----------

@pytest.mark.parametrize("perfis, esperado", [
    (None, "revenue"),
    ({"velho": OUTRO_HOST, "azcli": AZCLI}, "revenue"),
    ({"revenue": AZCLI}, "revenue-sso"),
    ({"revenue": OUTRO_HOST, "revenue-sso": AZCLI}, "revenue-sso-2"),
])
def test_so_cria_quando_nenhum_serve_e_sem_sobrescrever(cenario, perfis, esperado):
    cenario(perfis)
    assert escolher() == esperado


def test_perfil_unico_com_outro_nome_e_reaproveitado(cenario):
    cenario({"meu": SSO}, {"meu": "eu@x.com"}, resposta="")
    assert escolher() == "meu"


def test_sessao_expirada_reaproveita_o_mesmo_perfil(cenario):
    cenario({"meu": SSO}, resposta="")
    assert escolher() == "meu"


def test_sugere_a_sessao_valida_da_conta_certa(cenario):
    cenario({"revenue": SSO, "outra": SSO, "meu": SSO},
            {"outra": "outra@x.com", "meu": "EU@x.com"}, resposta="")
    assert escolher() == "meu"


@pytest.mark.parametrize("resposta, esperado", [("2", "revenue"), ("revenue", "revenue")])
def test_escolha_por_numero_ou_nome(cenario, resposta, esperado):
    cenario({"revenue": SSO, "meu": SSO}, {"meu": "eu@x.com"}, resposta=resposta)
    assert escolher() == esperado


def test_resposta_fora_da_lista_para(cenario):
    cenario({"meu": SSO}, resposta="9")
    with pytest.raises(preparo.Parar, match="nao esta na lista"):
        escolher()


def test_sem_terminal_nao_escolhe_perfil_pela_pessoa(cenario):
    cenario({"meu": SSO}, {"meu": "eu@x.com"}, resposta=None)
    with pytest.raises(preparo.Parar, match="--perfil"):
        escolher()


def test_perfil_ja_gravado_nao_pergunta_de_novo(cenario, monkeypatch):
    cenario({"revenue": SSO, "meu": SSO})
    config.salvar_usuario("databricks_perfil", "meu")
    monkeypatch.setattr(preparo, "perguntar", lambda _: pytest.fail("nao perguntar"))
    assert escolher() == "meu"


def test_perfil_pedido(cenario):
    cenario({"meu": SSO, "azcli": AZCLI, "velho": OUTRO_HOST})
    assert escolher("meu") == "meu"
    assert escolher("novo") == "novo"
    with pytest.raises(preparo.Parar, match="azure-cli.*Servem para este workspace: meu"):
        escolher("azcli")
    with pytest.raises(preparo.Parar, match="adb-2"):
        escolher("velho")


# ---------- contas ----------

def test_conta_igual_nao_pergunta(cenario):
    cenario({})
    assert preparo.confirmar_conta("databricks", "Databricks", "EU@x.com", "") == "EU@x.com"


def test_conta_descoberta_e_gravada_quando_confirmada(cenario, local):
    cenario({}, resposta="s")
    preparo.confirmar_conta("azure", "Azure", "eu@x.com", "")
    assert config.usuario("azure") == "eu@x.com"
    assert "# comentario que fica" in local.read_text(encoding="utf-8")


@pytest.mark.parametrize("resposta", ["", "n", None])
def test_conta_diferente_sem_confirmacao_para_e_nao_grava(cenario, local, resposta):
    cenario({}, {"meu": "outra@x.com"}, resposta=resposta)
    with pytest.raises(preparo.Parar, match="nao confirmada"):
        preparo.conta_databricks("meu", "databricks")
    assert local.read_text(encoding="utf-8") == MODELO


def test_perfil_so_e_gravado_depois_da_conta(cenario):
    cenario({}, {"meu": "eu@x.com"})
    preparo.conta_databricks("meu", "databricks")
    assert config.perfil_databricks() == ("meu", config.USUARIOS_LOCAL)


def _devops(monkeypatch, conta):
    class Falso:
        def __init__(self, conferir):
            assert conferir is False

        def me(self):
            return conta
    monkeypatch.setattr("docsquad.connectors.DevOpsClient", Falso)


def test_devops_grava_nome_e_email_da_conta_confirmada(cenario, monkeypatch):
    cenario({}, resposta="sim")
    _devops(monkeypatch, {"id": "1", "nome": "Ana D'Ávila", "email": "MAT1@x.com"})
    assert preparo.devops() == "MAT1@x.com"
    assert config.usuario("devops_nome") == "Ana D'Ávila"
    assert config.usuario("devops_email") == "MAT1@x.com"


def test_devops_sem_confirmacao_nao_grava(cenario, local, monkeypatch):
    cenario({}, resposta=None)
    _devops(monkeypatch, {"id": "1", "nome": "Ana", "email": "MAT1@x.com"})
    with pytest.raises(preparo.Parar):
        preparo.devops()
    assert local.read_text(encoding="utf-8") == MODELO


def test_falta_de_login_tem_codigo_proprio(monkeypatch, capsys):
    def falha(erro):
        def conta():
            raise erro
        monkeypatch.setattr(auth, "conta_azure", conta)
    falha(auth.SemLoginAzure("sem sessao"))
    assert preparo.main(["azure"]) == preparo.SEM_LOGIN
    falha(auth.SemCredencial("pasta sem escrita"))
    assert preparo.main(["azure"]) == 1
    assert "pasta sem escrita" in capsys.readouterr().err
