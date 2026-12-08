"""Carregamento de configuracao e segredos.

A configuracao tem duas partes. `config/settings.yaml` e comum a todas as
squads. `squads/<squad>/settings.yaml` descreve o processo real de uma squad, e
muda quando o processo muda. As duas sao juntadas na leitura, sem secao
repetida: uma squad nao redefine a politica comum do portao. Ver ADR-0022.

Os testes do portao nao podem depender desses arquivos: se dependessem, uma
mudanca legitima de processo quebraria a garantia central do repo, e a tentacao
seria afrouxar o teste. Por isso o caminho e sobrescrivel por
`DOCSQUAD_SETTINGS`, um arquivo unico. Producao usa o padrao; os testes apontam
para uma fixture propria com um processo estavel e ficticio.

A identidade de cada pessoa (`usuarios`) nao fica em nenhum dos dois, que
sao versionados. Ela mora em `config/usuarios.local.yaml`, fora do
git, e e juntada ao settings na leitura. Com `DOCSQUAD_SETTINGS` definido, o
arquivo local so entra se `DOCSQUAD_USUARIOS` apontar para ele: assim os
testes nao dependem da maquina de quem roda.
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")


@lru_cache(maxsize=8)
def _load_yaml(caminho: str) -> dict:
    with open(caminho, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def squads() -> list[str]:
    """Squads cadastradas: pasta em `squads/` com settings.yaml.

    Pasta com `_` na frente, como `_modelo`, nao e squad.
    """
    return sorted(p.parent.name for p in (ROOT / "squads").glob("*/settings.yaml")
                  if not p.parent.name.startswith("_"))


def squad_ativa() -> str:
    """A squad de quem esta usando: `AFF_SQUAD`, ou a unica cadastrada.

    Com mais de uma squad e nenhuma escolhida, falha. Escolher por conta
    propria leria o board de outro time e aplicaria a politica dele.
    """
    existentes = squads()
    nome = os.getenv("AFF_SQUAD", "").strip()
    if nome:
        if nome not in existentes:
            raise RuntimeError(
                f"AFF_SQUAD={nome} nao existe em squads/. "
                f"Cadastradas: {', '.join(existentes) or 'nenhuma'}.")
        return nome
    if len(existentes) == 1:
        return existentes[0]
    raise RuntimeError(
        "Defina a sua squad em AFF_SQUAD no .env, ou rode "
        "scripts/preparar_ambiente.sh --squad <nome>. "
        f"Cadastradas: {', '.join(existentes) or 'nenhuma'}.")


def caminho_squad(*parts: str) -> Path:
    return ROOT.joinpath("squads", squad_ativa(), *parts)


def arquivo_da_squad() -> str:
    """Nome do settings da squad, para mensagem. Nunca falha."""
    try:
        return f"squads/{squad_ativa()}/settings.yaml"
    except RuntimeError:
        return "squads/<squad>/settings.yaml"


def juntar(comum: dict, da_squad: dict, origem: str) -> dict:
    """Junta as duas partes e recusa o que uma squad nao pode decidir sozinha."""
    repetidas = sorted(set(comum) & set(da_squad))
    if repetidas:
        raise RuntimeError(
            f"{origem} redefine {', '.join(repetidas)}, que e comum a todas as "
            "squads e so muda em config/settings.yaml.")
    if "usuarios" in da_squad:
        raise RuntimeError(
            f"{origem} traz usuarios, que e dado pessoal e nao vai para arquivo "
            f"versionado. Cada pessoa preenche os seus em {USUARIOS_LOCAL}.")
    devops = da_squad.get("devops") or {}
    concluidos = set(devops.get("estados_concluidos") or [])
    if devops.get("transicoes_permitidas") and not concluidos:
        raise RuntimeError(
            f"{origem} permite transicao sem declarar devops.estados_concluidos. "
            "Sem eles nao da para garantir que nenhuma fecha card.")
    fecham = [t for t in devops.get("transicoes_permitidas") or [] if t[1] in concluidos]
    if fecham:
        raise RuntimeError(
            f"{origem} permite transicao que fecha card: {fecham}. Fechar card e "
            "decisao humana, feita na interface do DevOps, em toda squad.")
    return {**comum, **da_squad}


@lru_cache(maxsize=8)
def _settings_da_squad(raiz: Path, squad: str) -> dict:
    origem = f"squads/{squad}/settings.yaml"
    return juntar(_load_yaml(str(raiz / "config" / "settings.yaml")) or {},
                  _load_yaml(str(raiz / origem)) or {}, origem)


USUARIOS_LOCAL = "config/usuarios.local.yaml"
USUARIOS_EXEMPLO = "config/usuarios.example.yaml"


def _caminho_usuarios() -> str | None:
    if os.getenv("DOCSQUAD_USUARIOS"):
        return os.getenv("DOCSQUAD_USUARIOS")
    if os.getenv("DOCSQUAD_SETTINGS"):
        return None
    padrao = ROOT / USUARIOS_LOCAL
    return str(padrao) if padrao.exists() else None


def settings() -> dict:
    unico = os.getenv("DOCSQUAD_SETTINGS")
    base = _load_yaml(unico) if unico else _settings_da_squad(ROOT, squad_ativa())
    arquivo = _caminho_usuarios()
    if not arquivo:
        return base
    locais = (_load_yaml(arquivo) or {}).get("usuarios") or {}
    return {**base, "usuarios": {**(base.get("usuarios") or {}), **locais}}


def preenchido(valor: str | None) -> bool:
    """Se o campo tem valor de verdade, e nao o marcador do modelo."""
    valor = (valor or "").strip()
    return bool(valor) and not valor.startswith(("PREENCHER", "<"))


def usuario(campo: str) -> str:
    """Campo de `usuarios`, ou vazio quando ainda nao foi preenchido."""
    valor = (settings().get("usuarios") or {}).get(campo) or ""
    return valor.strip() if preenchido(valor) else ""


def salvar_usuario(campo: str, valor: str, arquivo: Path | None = None) -> None:
    """Grava um campo no arquivo local de identidade, sem mexer nos demais."""
    arquivo = arquivo or Path(_caminho_usuarios() or ROOT / USUARIOS_LOCAL)
    texto = arquivo.read_text(encoding="utf-8")
    # Aspas de JSON sao aspas duplas validas em YAML.
    linha = f"  {campo}: {json.dumps(valor, ensure_ascii=False)}"
    texto, trocas = re.subn(rf"^[ \t]+{campo}:.*$", lambda _: linha, texto,
                            count=1, flags=re.M)
    if not trocas:
        texto, trocas = re.subn(r"^usuarios:.*$", lambda m: f"{m.group(0)}\n{linha}",
                                texto, count=1, flags=re.M)
    if not trocas:
        raise RuntimeError(f"{arquivo} nao tem a secao usuarios. Compare com {USUARIOS_EXEMPLO}.")
    arquivo.write_text(texto, encoding="utf-8")
    _load_yaml.cache_clear()


def glossario() -> dict:
    return _load_yaml(
        os.getenv("DOCSQUAD_GLOSSARIO") or str(caminho_squad("glossario.yaml"))
    )


def env(key: str, required: bool = True) -> str:
    value = os.getenv(key, "")
    if required and not value:
        raise RuntimeError(
            f"Variavel {key} ausente. Copie .env.example para .env e preencha."
        )
    return value


def perfil_databricks() -> tuple[str, str]:
    """Perfil SSO e de onde veio: o da pessoa primeiro, o padrao da squad depois.

    Quem ja tem perfil no workspace usa o que tem. O nome e da maquina de cada
    um, e por isso nao precisa ser o do arquivo versionado. Ver ADR-0023.
    """
    pessoal = usuario("databricks_perfil")
    if pessoal:
        return pessoal, USUARIOS_LOCAL
    nome = (settings().get("databricks", {}).get("perfil") or "").strip()
    return nome, arquivo_da_squad() if nome else ""


def host_databricks() -> str:
    """Workspace: `DATABRICKS_HOST` primeiro, `databricks.host` da squad depois."""
    return (os.getenv("DATABRICKS_HOST", "").strip()
            or (settings().get("databricks", {}).get("host") or "").strip())


def path(*parts: str) -> Path:
    return ROOT.joinpath(*parts)
