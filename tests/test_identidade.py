"""Achar a pessoa no board quando o email digitado nao e o da conta."""
import pytest
import typer

from docsquad import cli, identidade


def card(n, id_, nome, email):
    return {"id": n, "fields": {"System.AssignedTo": {
        "id": id_, "displayName": nome, "uniqueName": email}}}


CARDS = [card(1, "a", "Ána Paula Souza", "MAT111@x.com"),
         card(2, "b", "Ana Lima", "ana.lima@x.com"),
         card(3, "c", "João Pedro Silva", "MAT333@x.com"),
         card(4, "a", "Ána Paula Souza", "MAT111@x.com"),
         {"id": 5, "fields": {}}]
PESSOAS = identidade.responsaveis(CARDS)


def ids(achadas):
    return sorted(p["id"] for p in achadas)


def test_responsaveis_sem_repetir_e_sem_card_vazio():
    assert ids(PESSOAS) == ["a", "b", "c"]


@pytest.mark.parametrize("termo, esperado", [
    ("mat111@X.com", ["a"]),
    ("ana paula souza", ["a"]),
    ("souza", ["a"]),
    ("Joao Silva", ["c"]),
    ("joao.silva@empresa.com", ["c"]),
    ("ana", ["a", "b"]),
    ("An", []),
    ("MAT999@x.com", []),
    ("ana@empresa.com", []),
    ("", []),
])
def test_busca_por_nome_parte_do_nome_ou_email(termo, esperado):
    assert ids(identidade.procurar(PESSOAS, termo)) == esperado


def test_eu_pelo_id_mesmo_com_email_configurado_errado():
    conta = {"id": "a", "nome": "Outro Nome", "email": "contato@x.com"}
    assert ids(identidade.procurar_eu(PESSOAS, conta, email="ana.lima@x.com")) == ["a"]


def test_eu_com_segunda_conta_e_achado_pelo_nome():
    conta = {"id": "outra-conta", "nome": "João Pedro Silva", "email": "joao@y.com"}
    assert ids(identidade.procurar_eu(PESSOAS, conta)) == ["c"]


def test_eu_nao_vira_quase_homonimo_deduzido_do_email():
    conta = {"id": "z", "nome": "João Silva", "email": "joao.silva@x.com"}
    assert identidade.procurar_eu(PESSOAS, conta, email="joao.silva@x.com") == []


def test_mais_de_uma_pessoa_para_e_lista():
    with pytest.raises(typer.BadParameter, match="ana.lima@x.com") as exc:
        cli._resolver_de(CARDS, "ana")
    assert "MAT111@x.com" in str(exc.value)


def test_quem_nao_tem_card_segue_com_o_termo():
    assert cli._resolver_de(CARDS, "Maria")["email"] == "Maria"
