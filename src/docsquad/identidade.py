"""Quem e a pessoa, quando o email digitado nao e o da conta do DevOps.

Parte das contas do DevOps tem como email a matricula, e nao nome.sobrenome.
Comparar so o email digitado deixa essas pessoas sem os proprios cards. Aqui a
ordem e: id da conta, email exato, nome completo e, so para busca, parte do
nome. Nada aqui escolhe entre duas pessoas: quem chama recebe todas.
"""
from __future__ import annotations

import re
import unicodedata


def normalizar(texto: str) -> str:
    """Sem acento, sem caixa e com espaco simples."""
    plano = unicodedata.normalize("NFKD", texto or "")
    plano = "".join(c for c in plano if not unicodedata.combining(c))
    return " ".join(plano.casefold().split())


def exibir(pessoa: dict) -> str:
    nome, email = pessoa.get("nome", ""), pessoa.get("email", "")
    return f"{nome} <{email}>" if nome and email else nome or email or "desconhecido"


def confere(conta: dict, email: str, nome: str) -> bool:
    """Se a conta autenticada e a declarada: email igual, ou nome completo igual.

    Parte do nome nao basta: esta conferencia protege a escrita.
    """
    iguais = [(conta.get("email", ""), email), (conta.get("nome", ""), nome)]
    return any(b and normalizar(a) == normalizar(b) for a, b in iguais)


def responsaveis(items: list[dict]) -> list[dict]:
    """Pessoas distintas com card em `items`, com id, nome e email."""
    achadas = {}
    for wi in items:
        p = wi.get("fields", {}).get("System.AssignedTo") or {}
        chave = p.get("uniqueName", "").casefold()
        if chave:
            achadas.setdefault(chave, {"id": p.get("id", ""),
                                       "nome": p.get("displayName", ""),
                                       "email": p["uniqueName"]})
    return sorted(achadas.values(), key=lambda p: normalizar(p["nome"]))


def _palavras(termo: str) -> set[str]:
    """Palavras para casar com o nome. De email, so o formato nome.sobrenome."""
    if "@" not in termo:
        return set(normalizar(termo).split())
    partes = [p for p in re.split(r"[._-]", normalizar(termo.split("@")[0])) if p]
    return set(partes) if len(partes) > 1 and all(p.isalpha() for p in partes) else set()


def _exatas(pessoas: list[dict], termo: str) -> list[dict]:
    alvo = normalizar(termo)
    return [p for p in pessoas
            if alvo and alvo in (normalizar(p["email"]), normalizar(p["nome"]))]


def procurar(pessoas: list[dict], termo: str) -> list[dict]:
    """Quem casa com `termo`, um nome, parte do nome ou email."""
    exatas = _exatas(pessoas, termo)
    if exatas:
        return exatas
    palavras = _palavras(termo)
    return [p for p in pessoas if palavras and palavras <= set(normalizar(p["nome"]).split())]


def procurar_eu(pessoas: list[dict], conta: dict, email: str = "",
                nome: str = "") -> list[dict]:
    """A conta autenticada entre `pessoas`: pelo id e, sem ele, email ou nome.

    Parte do nome so vale para `nome`, que a propria pessoa configurou. Deduzir
    do email mostraria como seus os cards de um quase homonimo.
    """
    if conta.get("id"):
        pelo_id = [p for p in pessoas if p["id"] == conta["id"]]
        if pelo_id:
            return pelo_id
    for termo in (conta.get("email", ""), email, conta.get("nome", "")):
        achadas = _exatas(pessoas, termo)
        if achadas:
            return achadas
    return procurar(pessoas, nome)
