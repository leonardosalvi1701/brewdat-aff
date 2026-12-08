"""Decisoes do scripts/preparar_ambiente.sh: reaproveitar o que a pessoa ja tem.

O script instala e faz login. O que exige comparar contas e perfis mora aqui,
onde da para testar. Cada comando escreve so o resultado em stdout, que o
script captura, e conversa com a pessoa por stderr.

Conta diferente da configurada so e aceita com resposta da pessoa no terminal.
Sem terminal, como num agente, o comando para e diz o que rodar.
"""
from __future__ import annotations

import json
import subprocess
import sys

from . import auth
from .config import (USUARIOS_LOCAL, arquivo_da_squad, host_databricks, salvar_usuario,
                     settings, usuario)
from .identidade import confere, exibir

SEM_LOGIN = 3


class Parar(RuntimeError):
    """O setup nao pode seguir, e a mensagem diz o que fazer."""


def avisar(texto: str) -> None:
    print(f"    {texto}", file=sys.stderr)


def perguntar(texto: str) -> str | None:
    """Resposta da pessoa, ou None quando nao ha terminal para perguntar."""
    if not sys.stdin.isatty():
        return None
    print(f"    {texto} ", end="", file=sys.stderr, flush=True)
    return sys.stdin.readline().strip()


def _aceitou(resposta: str | None) -> bool:
    return (resposta or "").casefold() in ("s", "sim")


# ---------- contas ----------

def confirmar_conta(campo: str, servico: str, atual: str, como_trocar: str) -> str:
    """Aceita a conta ja autenticada: igual a configurada, ou confirmada agora."""
    esperado = usuario(campo)
    if atual and atual.casefold() == esperado.casefold():
        return atual
    if not atual:
        raise Parar(f"{servico} nao informou a conta autenticada.")
    avisar(f"{servico} ja esta autenticado como {atual}."
           + (f" {USUARIOS_LOCAL} espera {esperado}." if esperado else ""))
    if _aceitou(perguntar("Esta conta e sua e deve ser usada pelo aff? [s/N]")):
        salvar_usuario(campo, atual)
        return atual
    raise Parar(f"Conta de {servico} nao confirmada. Se ela e sua, rode "
                f"scripts/preparar_ambiente.sh num terminal e confirme, ou preencha "
                f"usuarios.{campo} em {USUARIOS_LOCAL}. {como_trocar}")


def azure() -> str:
    return confirmar_conta("azure", "Azure", auth.conta_azure(),
                           "Para trocar de conta: az logout, e rode o script de novo.")


def devops() -> str:
    """Confirma a conta do DevOps e grava o nome e o email que ele usa nos cards."""
    from .connectors import DevOpsClient
    conta = DevOpsClient(conferir=False).me()
    email, nome = usuario("devops_email"), usuario("devops_nome")
    if not confere(conta, email, nome):
        avisar(f"O DevOps reconhece voce como {exibir(conta)}."
               + (f" {USUARIOS_LOCAL} espera {exibir({'nome': nome, 'email': email})}."
                  if email or nome else ""))
        if not _aceitou(perguntar("Esta conta e sua e deve ser usada pelo aff? [s/N]")):
            raise Parar("Conta do DevOps nao confirmada. Se ela e sua, rode "
                        "scripts/preparar_ambiente.sh num terminal e confirme. Se nao "
                        "e, confira AZDO_PAT no .env e a conta do az login.")
    if conta.get("nome") and conta["nome"] != nome:
        salvar_usuario("devops_nome", conta["nome"])
    # Sem id, o email e o de contato, e nao troca o que a pessoa ja informou.
    if conta.get("email") and conta["email"] != email and (conta.get("id") or not email):
        salvar_usuario("devops_email", conta["email"])
        email = conta["email"]
    return email


# ---------- perfil do Databricks ----------

def sessao(cli: str, perfil: str, timeout: int = 60) -> str | None:
    """Login da sessao do perfil, ou None se ela nao vale. So leitura."""
    try:
        r = subprocess.run([cli, "current-user", "me", "--profile", perfil, "-o", "json"],
                           capture_output=True, text=True, timeout=timeout, check=False)
        return json.loads(r.stdout)["userName"] if r.returncode == 0 else None
    except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError):
        return None


def _nome_livre(padrao: str, perfis: dict) -> str:
    """Nome para perfil novo que nao sobrescreve um que a pessoa ja usa."""
    if padrao not in perfis:
        return padrao
    nome, n = f"{padrao}-sso", 2
    while nome in perfis:
        nome, n = f"{padrao}-sso-{n}", n + 1
    return nome


def _conferir_pedido(pedido: str, perfis: dict, servem: list[str], host: str) -> str:
    if pedido in servem or pedido not in perfis:
        return pedido
    p = perfis[pedido]
    motivo = (f"usa auth_type={p['tipo']}, e o aff precisa de login SSO"
              if p["tipo"] not in auth.TIPOS_SSO
              else f"aponta para {p['host']}, e o workspace da squad e {host}")
    raise Parar(f"O perfil '{pedido}' {motivo}. " + auth.como_trocar_perfil(perfis, host))


def escolher_perfil(host: str, padrao: str, pedido: str = "", cli: str = "databricks") -> str:
    """Nome do perfil a usar. So devolve nome novo quando nenhum existente serve.

    Nao cria, nao altera e nao faz login: isso e do script, com o nome daqui.
    """
    perfis = auth.ler_perfis() or {}
    servem = auth.perfis_que_servem(perfis, host)
    if pedido:
        return _conferir_pedido(pedido, perfis, servem, host)
    salvo = usuario("databricks_perfil")
    if salvo in servem:
        return salvo
    if not servem:
        novo = _nome_livre(padrao, perfis)
        avisar(f"nenhum perfil SSO para {host}; o script vai criar '{novo}'")
        return novo

    logins = {nome: sessao(cli, nome) for nome in servem}
    esperado = usuario("databricks").casefold()
    # Sugestao: sessao valida da conta certa, sessao valida, e o padrao da squad.
    servem.sort(key=lambda n: (not (logins[n] and logins[n].casefold() == esperado),
                               not logins[n], n != padrao))
    avisar(f"voce ja tem perfil para {host}:")
    for i, nome in enumerate(servem, 1):
        estado = f"sessao valida, {logins[nome]}" if logins[nome] else "sessao expirada"
        avisar(f"  {i}. {nome} ({estado})")
    resposta = perguntar(f"Qual usar? [Enter = {servem[0]}]")
    if resposta is None:
        if padrao in servem:
            return padrao
        raise Parar("Sem terminal para perguntar. Escolha com "
                    "scripts/preparar_ambiente.sh --perfil <nome>.")
    if not resposta:
        return servem[0]
    if resposta.isdigit() and 1 <= int(resposta) <= len(servem):
        return servem[int(resposta) - 1]
    if resposta in servem:
        return resposta
    raise Parar(f"'{resposta}' nao esta na lista. Rode o script de novo e escolha um numero.")


def conta_databricks(perfil: str, cli: str) -> str:
    """Confirma a conta do perfil e, so entao, grava o perfil como o da pessoa."""
    login = confirmar_conta("databricks", "Databricks", sessao(cli, perfil) or "",
                            "Para entrar com outra conta neste perfil: databricks auth "
                            f"login --host {host_databricks()} --profile {perfil}. Para "
                            "usar outro perfil: scripts/preparar_ambiente.sh --perfil <nome>.")
    if usuario("databricks_perfil") != perfil:
        salvar_usuario("databricks_perfil", perfil)
    return login


def main(args: list[str]) -> int:
    comando, resto = args[0], args[1:]
    try:
        if comando == "azure":
            print(azure())
        elif comando == "devops":
            print(devops())
        elif comando == "host":
            print(host_databricks())
        elif comando == "perfil":
            cli, pedido = resto
            padrao = (settings().get("databricks", {}).get("perfil") or "").strip()
            if not padrao and not pedido:
                raise Parar(f"Defina databricks.perfil em {arquivo_da_squad()}.")
            print(escolher_perfil(host_databricks(), padrao, pedido, cli))
        elif comando == "conta-databricks":
            cli, perfil = resto
            print(conta_databricks(perfil, cli))
        else:
            raise Parar(f"Comando desconhecido: {comando}")
    except (RuntimeError, OSError) as exc:
        if comando == "azure" and isinstance(exc, auth.SemLoginAzure):
            return SEM_LOGIN  # o script faz o login e chama de novo
        print(f"\n{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
